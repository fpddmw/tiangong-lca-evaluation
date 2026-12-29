"""Read authorised release timelines and local history separately from the audit evidence."""

import json
import re
from datetime import datetime, timezone

from .frozen import Snapshot, infer_actor, is_human_event, require
from .inputs import _check_safe_rel_path, _slug, ident, pinned, timeline
from .locators import safe_resolve
from .materials import is_self_eval_path


def _ordered_versions_up_to(versions, target_ver):
    """Return (ordered_versions, skipped_unsortable) from earliest up to target_ver."""
    if re.fullmatch(r"v(0|[1-9][0-9]{0,12})", target_ver):
        target_num = int(target_ver[1:])
        numeric = []
        skipped = []
        for v in versions:
            if re.fullmatch(r"v(0|[1-9][0-9]{0,12})", v):
                if int(v[1:]) <= target_num:
                    numeric.append(v)
            else:
                skipped.append(v)
        return sorted(numeric, key=lambda v: int(v[1:])), sorted(skipped)
    return [target_ver], sorted(v for v in versions if v != target_ver)


def _natural_label_key(name):
    return [(0, int(tok), "") if tok.isdigit() else (1, 0, tok.casefold()) for tok in re.split(r"(\d+)", str(name))]


def _timestamp_bounds(ts_list):
    """Return (earliest, latest) comparing timezone-aware ISO timestamps accurately when parseable."""
    if not ts_list:
        return None, None
    parsed = []
    for raw in ts_list:
        s = str(raw)
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                parsed.append((dt.astimezone(timezone.utc), s))
                continue
        except ValueError:
            pass
        return min(ts_list), max(ts_list)
    parsed.sort(key=lambda item: item[0])
    return parsed[0][1], parsed[-1][1]


def load_release_history(stage_store, d, proj_root, project_name, versions, root, ver, include_history):
    """Follow only verified version locks. Preserve any gaps or fallback to the target release."""
    plan = d["plan"]
    has_history = False
    timeline_labels = list(plan.get("timeline", []))
    history_lock = dict(d["lock"])
    history_versions = []
    history_gaps = []
    if include_history:
        ordered_vers, skipped_vers = _ordered_versions_up_to(versions, ver)
        if skipped_vers:
            history_gaps.append(f"存在非标准版本命名未纳入自动串联：{', '.join(skipped_vers)}。")
        merged_timeline = []
        merged_lock = {}
        label_version_map = {}
        target_tl_set = set(plan.get("timeline", []))
        for v_name in ordered_vers:
            if v_name == ver:
                v_d = d
                v_tl = list(plan.get("timeline", []))
                v_lock = d["lock"]
            else:
                v_entry = proj_root / project_name / "releases" / v_name / "delivery.json"
                try:
                    _, v_d = pinned(v_entry, versions[v_name])
                    raw_v_tl = v_d.get("plan", {}).get("timeline")
                    v_tl = list(raw_v_tl or [])
                    v_lock = v_d.get("lock") or {}
                    require(isinstance(v_lock, dict), "invalid lock map")
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    history_gaps.append(f"早期版本 {v_name} 交付清单不可用或校验未通过（{exc}），已跳过。")
                    history_versions.append(dict(version=v_name, timeline=[], status="unavailable", note=str(exc)))
                    continue
            if not v_tl:
                history_versions.append(dict(version=v_name, timeline=[], status="no_timeline"))
                continue
            loaded_labels = []
            for lbl in v_tl:
                lbl_sha = v_lock.get(lbl)
                if not lbl_sha:
                    if v_name == ver:
                        require(False, f"missing lock entry for timeline snapshot {lbl}")
                    history_gaps.append(f"早期版本 {v_name} 快照 {lbl} 缺少指纹锁定，已跳过。")
                    continue
                if v_name != ver and lbl not in target_tl_set and lbl in d["lock"] and d["lock"][lbl] != lbl_sha:
                    history_gaps.append(f"早期版本 {v_name} 快照 {lbl} 与目标版 {ver} 锁表存在同名指纹冲突，已跳过。")
                    continue
                if lbl in merged_lock:
                    if merged_lock[lbl] == lbl_sha:
                        loaded_labels.append(lbl)
                    elif v_name == ver:
                        # Target release explicitly locks this label with a newer manifest SHA
                        history_gaps.append(f"早期快照 {lbl} 指纹与目标版 {ver} 不一致，已改按目标版锁定加载。")
                        merged_lock[lbl] = lbl_sha
                        label_version_map[lbl] = ver
                        if lbl in merged_timeline:
                            merged_timeline.remove(lbl)
                        merged_timeline.append(lbl)
                        loaded_labels.append(lbl)
                    else:
                        history_gaps.append(f"早期版本 {v_name} 快照 {lbl} 与前序版本存在指纹冲突，已跳过。")
                    continue
                if v_name != ver:
                    try:
                        Snapshot(dict(project=str(root), lock={lbl: lbl_sha}), lbl, timeline=True).timeline_index()
                    except (ValueError, KeyError, TypeError, OSError) as exc:
                        history_gaps.append(f"早期版本 {v_name} 轨迹快照 {lbl} 不可读（{exc}），已跳过。")
                        continue
                merged_lock[lbl] = lbl_sha
                merged_timeline.append(lbl)
                label_version_map.setdefault(lbl, v_name)
                loaded_labels.append(lbl)
            history_versions.append(
                dict(
                    version=v_name,
                    timeline=loaded_labels,
                    status="loaded" if loaded_labels else "unavailable",
                )
            )
        if merged_timeline:
            # Never overwrite verified earlier timeline locks with unrelated target lock entries
            history_lock = dict(merged_lock)
            for k, v in d["lock"].items():
                if k not in history_lock:
                    history_lock[k] = v
            try:
                trace_cfg = dict(
                    project=str(root),
                    lock=history_lock,
                    timeline=merged_timeline,
                    trace_sources=[],
                )
                packet = timeline(trace_cfg)
                timeline_labels = merged_timeline
            except ValueError as exc:
                # If an earlier version's cross-snapshot version link is corrupt, fall back to target timeline cleanly
                if set(merged_timeline) != target_tl_set and plan.get("timeline"):
                    history_gaps.append(f"早期版本跨快照链接校验未通过（{exc}），已回退仅加载目标版 {ver} 轨迹。")
                    timeline_labels = list(plan.get("timeline", []))
                    history_lock = dict(d["lock"])
                    trace_cfg = dict(
                        project=str(root),
                        lock=history_lock,
                        timeline=timeline_labels,
                        trace_sources=[],
                    )
                    packet = timeline(trace_cfg)
                else:
                    raise
            for ev_ref, ev in packet.get("events", {}).items():
                ev_lbl = ev_ref.rsplit(".e", 1)[0]
                if not ev.get("version") and ev_lbl in label_version_map:
                    ev["version"] = label_version_map[ev_lbl]
            packet["versions"] = history_versions
            if history_gaps:
                packet["history_gaps"] = history_gaps
            lim_parts = [p for p in (plan.get("timeline_limitation"), *history_gaps) if p]
            if lim_parts:
                packet["limitation"] = "；".join(lim_parts)
            stage_store.save_history_packet(packet)
            has_history = True

    return has_history, timeline_labels, history_lock, history_versions, history_gaps


def read_local_history(src, manifest, all_files, include_history):
    """Read visible events before admitting other evidence, so the two inventories cannot overlap."""
    history_files = set()
    history_events = {}
    history_statements = {}
    history_coverage = {}
    history_versions = []
    timeline_labels = []
    raw_hist = manifest.get("history")
    if raw_hist is not None:
        require(isinstance(raw_hist, dict), "manifest.history must be a JSON object")
    else:
        raw_hist = {}

    def _alloc_hist_label(base_label):
        cand = ident(base_label)
        n = 2
        while cand in history_coverage:
            cand = ident(f"{base_label}-{n}")
            n += 1
        return cand

    def _ingest_local_stream(lbl, ev_path, notes_list=None, ver_tag=None):
        lbl = ident(lbl)
        require(lbl not in history_coverage, f"duplicate history version label {lbl}")
        timeline_labels.append(lbl)
        count = 0
        human_count = 0
        ts_list = []
        if ev_path is not None:
            history_files.add(ev_path.resolve())
            for row_num, line in enumerate(ev_path.read_text(encoding="utf-8-sig").splitlines(), 1):
                if not line.strip():
                    continue
                ev = json.loads(line)
                require(isinstance(ev, dict), f"history {lbl} line {row_num} must be a JSON object")
                ref = f"{lbl}.e{row_num}"
                raw_ev_meta = ev.get("evidence")
                ev_meta = {}
                if isinstance(raw_ev_meta, dict):
                    for ek in ("action", "status", "exit_code", "output", "command", "path", "targets", "files"):
                        if ek in raw_ev_meta:
                            ev_meta[ek] = raw_ev_meta[ek]
                elif (ev.get("tool") or ev.get("call")) and ev.get("output"):
                    ev_meta = {
                        k: v
                        for k, v in (
                            ("action", ev.get("action") or ("solve" if ev.get("tool") in ("solve", "run", "execute") else None)),
                            ("status", ev.get("status")),
                            ("exit_code", ev.get("exit_code")),
                            ("output", ev.get("output")),
                        )
                        if v is not None
                    }
                actor = infer_actor(ev)
                is_human = is_human_event(ev)
                if is_human:
                    human_count += 1
                at_val = ev.get("at")
                if at_val:
                    ts_list.append(str(at_val))
                ev_ver = ev.get("version") or ver_tag
                history_events[ref] = dict(
                    row=row_num,
                    at=at_val,
                    kind=ev.get("kind") or ev.get("event") or "note",
                    actor=actor,
                    human_in_the_loop=is_human,
                    version=ev_ver,
                    stage=ev.get("stage"),
                    session=ev.get("session") or "main",
                    text=ev.get("text") or "",
                    tool=ev.get("tool"),
                    call=ev.get("call"),
                    turn=ev.get("turn"),
                    evidence=ev_meta,
                    source_line=row_num,
                    duplicates=[],
                )
                count += 1
        for j, note in enumerate(notes_list or [], 1):
            history_statements[f"{lbl}.h{j}"] = (
                note if isinstance(note, dict) else dict(topic="note", statement=str(note), claimed_by_author=True)
            )
        earliest_at, latest_at = _timestamp_bounds(ts_list)
        history_coverage[lbl] = dict(
            type="local_history",
            version=ver_tag or lbl,
            recorded_events=count,
            visible_events=count,
            human_events=human_count,
        )
        history_versions.append(
            dict(
                version=ver_tag or lbl,
                timeline=[lbl],
                status="loaded",
                events=count,
                human_events=human_count,
                earliest=earliest_at,
                latest=latest_at,
            )
        )

    raw_versions = raw_hist.get("versions") if include_history else None
    if not include_history:
        pass
    elif raw_versions is not None:
        require("events" not in raw_hist, "manifest.history cannot specify both versions and events")
        require(isinstance(raw_versions, list) and raw_versions, "manifest.history.versions must be a non-empty list")
        for idx_v, vspec in enumerate(raw_versions, 1):
            require(isinstance(vspec, dict), "each manifest.history.versions entry must be an object")
            lbl = ident(vspec.get("label") or vspec.get("version") or f"v{idx_v}")
            v_ev_rel = vspec.get("events")
            if v_ev_rel is not None:
                _check_safe_rel_path(v_ev_rel, "history.versions.events")
                require(not is_self_eval_path(v_ev_rel), f"self_eval path rejected in history.versions.events: {v_ev_rel!r}")
            v_ev_path = safe_resolve(src, v_ev_rel) if v_ev_rel is not None else None
            v_notes = vspec.get("notes", [])
            require(isinstance(v_notes, list), f"manifest.history.versions[{lbl}].notes must be a list")
            require(v_ev_path is not None or bool(v_notes), f"manifest.history.versions[{lbl}] must provide events or notes")
            _ingest_local_stream(lbl, v_ev_path, v_notes, ver_tag=vspec.get("version") or lbl)
        if raw_hist.get("notes") is not None:
            require(isinstance(raw_hist["notes"], list), "manifest.history.notes must be a list")
            last_lbl = timeline_labels[-1]
            base_n = sum(1 for k in history_statements if k.startswith(last_lbl + ".h"))
            for j, note in enumerate(raw_hist["notes"], base_n + 1):
                history_statements[f"{last_lbl}.h{j}"] = (
                    note if isinstance(note, dict) else dict(topic="note", statement=str(note), claimed_by_author=True)
                )
    else:
        explicit_hist_rel = raw_hist.get("events")
        sub_event_files = []
        if explicit_hist_rel is None:
            for f in all_files:
                rp = f.relative_to(src).parts
                if is_self_eval_path(f.relative_to(src).as_posix()):
                    continue
                if len(rp) == 3 and rp[0] == "history" and rp[2] == "events.jsonl":
                    sub_event_files.append((rp[1], f))
            sub_event_files.sort(key=lambda item: _natural_label_key(item[0]))
        if sub_event_files:
            for sub_name, ev_f in sub_event_files:
                lbl = _alloc_hist_label(_slug(sub_name, "v", 40))
                _ingest_local_stream(lbl, ev_f, ver_tag=sub_name)
            raw_notes = raw_hist.get("notes", [])
            require(isinstance(raw_notes, list), "manifest.history.notes must be a list")
            if (src / "history" / "events.jsonl").exists():
                root_ev = safe_resolve(src, "history/events.jsonl")
                root_lbl = _alloc_hist_label("h_root" if "h1" in history_coverage else "h1")
                _ingest_local_stream(root_lbl, root_ev, notes_list=raw_notes)
            elif raw_notes:
                last_lbl = timeline_labels[-1]
                for j, note in enumerate(raw_notes, 1):
                    history_statements[f"{last_lbl}.h{j}"] = (
                        note if isinstance(note, dict) else dict(topic="note", statement=str(note), claimed_by_author=True)
                    )
        else:
            hist_path = None
            if explicit_hist_rel is not None:
                _check_safe_rel_path(explicit_hist_rel, "history.events")
                require(not is_self_eval_path(explicit_hist_rel), f"self_eval path rejected in history.events: {explicit_hist_rel!r}")
                hist_path = safe_resolve(src, explicit_hist_rel)
            elif (src / "history" / "events.jsonl").exists():
                hist_path = safe_resolve(src, "history/events.jsonl")
            raw_notes = raw_hist.get("notes", [])
            require(isinstance(raw_notes, list), "manifest.history.notes must be a list")
            if hist_path is not None or raw_notes:
                _ingest_local_stream("h1", hist_path, notes_list=raw_notes, ver_tag=None)

    packet = dict(
        schema="lca-visible/3", aliases={}, coverage=history_coverage, versions=history_versions,
        events=history_events, statements=history_statements, handles={}, sessions={}, changes=[],
    )
    return packet, history_files, raw_hist, timeline_labels


def save_local_history(stage_store, packet, raw_hist, timeline_labels, ver, include_history):
    """After local history handles have been archived, save the visible packet if one was supplied."""
    raw_session_sha = raw_hist.get("raw_session_sha256")
    if raw_session_sha is not None:
        if isinstance(raw_session_sha, str):
            require(
                bool(raw_session_sha.strip()),
                "manifest.history.raw_session_sha256 must be a non-empty string or non-empty mapping of strings",
            )
            raw_session_sha = raw_session_sha.strip()
        elif isinstance(raw_session_sha, dict):
            require(
                bool(raw_session_sha)
                and all(
                    isinstance(k, str) and bool(k.strip()) and isinstance(v, str) and bool(v.strip())
                    for k, v in raw_session_sha.items()
                ),
                "manifest.history.raw_session_sha256 must be a non-empty string or non-empty mapping of strings",
            )
            norm_sha_map = {k.strip(): v.strip() for k, v in raw_session_sha.items()}
            require(
                len(norm_sha_map) == len(raw_session_sha),
                "duplicate keys in manifest.history.raw_session_sha256",
            )
            raw_session_sha = norm_sha_map
        else:
            require(
                False,
                "manifest.history.raw_session_sha256 must be a non-empty string or non-empty mapping of strings",
            )

    if not include_history or not (packet["events"] or packet["statements"] or packet["handles"] or raw_session_sha):
        return False
    if not packet["coverage"]:
        timeline_labels.append("h1")
        packet["coverage"]["h1"] = dict(
            type="local_history", version=ver, recorded_events=0, visible_events=0, human_events=0
        )
    if raw_hist.get("limitation"):
        packet["limitation"] = raw_hist["limitation"]
    if raw_session_sha is not None:
        packet["raw_session_sha256"] = raw_session_sha
    stage_store.save_history_packet(packet)
    return True
