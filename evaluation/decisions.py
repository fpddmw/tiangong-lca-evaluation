"""Lightweight modeling decision-chain organizer & read-only history navigator.

Subject-neutral: works identically whether a dataset was built by a human LCA team
(meeting notes, versioned spreadsheets, revision logs) or by AI agents (session logs).
Zero causal-attribution scoring or VI17-26 bureaucracy — focused strictly on clear,
readable, verifiable modeling decisions with instant jump-back to original sources.
"""

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from difflib import unified_diff
from pathlib import PurePosixPath

from .frozen import Snapshot, checked, infer_actor, is_human_event, require, sha
from .locators import lookup, safe_resolve
from .materials import HISTORY, OPINION, classify
from .native import number
from .standards_eval import ASPECTS_META
from .versions import require_current_evaluator

TEXT_EXTS = {".txt", ".md", ".csv", ".py", ".js", ".mjs", ".json", ".sh", ".yaml", ".toml", ".ts"}
CODE_EXTS = {".py", ".js", ".mjs", ".ts", ".sh"}
DISPOSITIONS = {"adopted", "rejected", "deferred", "unconfirmed"}
IMPL_STATUSES = {"model_updated", "document_only", "discussed_only", "reverted", "partially_landed", "unconfirmed"}
EVENT_RANGE_RE = re.compile(r"([A-Za-z0-9_.-]+)\.e([1-9]\d*)-([1-9]\d*)")
MAX_DIFF_BYTES = 4_000_000


def _parse_iso_date(value):
    t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    require(t.tzinfo is not None, f"time zone required in timestamp {value!r}")
    return t


def _timestamp_bounds(timestamps):
    if not timestamps:
        return None, None
    parsed = []
    for raw in timestamps:
        s = str(raw)
        try:
            dt = _parse_iso_date(s)
            parsed.append((dt.astimezone(timezone.utc), s))
        except ValueError:
            return min(timestamps), max(timestamps)
    parsed.sort(key=lambda item: item[0])
    return parsed[0][1], parsed[-1][1]


def _decode_text(raw):
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _eligible_handle_path(snap, path):
    """Strict isolation guard matching trajectory.eligible_path."""
    name = PurePosixPath(path)
    parts = name.parts
    require(
        len(parts) >= 3
        and not name.is_absolute()
        and name.as_posix() == path
        and ".." not in parts
        and not any(x.startswith(".") for x in parts)
        and not HISTORY.search(path)
        and not any(k in parts for k in ("evaluation", "trajectory", "reviews", "distillation")),
        f"unauthorized history path {path}",
    )
    require(
        parts[:2] == ("enterprise", "sources")
        or (
            len(parts) >= 4
            and parts[0] == "runs"
            and parts[2] in ("work", "sources")
            and parts[1] in snap._m.get("tasks", [])
        ),
        f"history handle outside authorized run/sources scope: {path}",
    )
    ext = name.suffix.lower()
    require(ext in TEXT_EXTS | {".pdf", ".xlsx"} and path in snap.files, f"unarchived or unsupported handle {path}")
    return ext


def _within_selector(selector, granted, suffix):
    if selector == granted:
        return True
    if suffix == ".json" and granted.startswith("/"):
        return selector.startswith(granted + "/")
    if suffix not in TEXT_EXTS:
        return False

    def bounds(s):
        m = re.fullmatch(r"L?([1-9]\d*)(?:-L?([1-9]\d*))?", s)
        return (int(m[1]), int(m[2] or m[1])) if m else None

    scope, asked = bounds(granted), bounds(selector)
    return bool(scope and asked and scope[0] <= asked[0] <= asked[1] <= scope[1])


class HistoryView:
    """Clean read-only navigator over an isolated study history packet (long logs, dedup aliases, diffs)."""

    def __init__(self, store, intake, packet):
        self.store = store
        self.intake = intake
        self.packet = packet
        self.events = packet.get("events", {})
        self.statements = packet.get("statements", {})
        self.handles = packet.get("handles", {})
        self.aliases = dict(packet.get("aliases", {}))
        self.streams = defaultdict(dict)
        self.calls = defaultdict(list)
        self.turns = defaultdict(list)

        def index_loc(loc, canonical):
            if ".e" in loc:
                lbl, num = loc.rsplit(".e", 1)
                if num.isdigit():
                    self.streams[lbl][int(num)] = canonical

        for canonical, ev in self.events.items():
            index_loc(canonical, canonical)
            for loc in ev.get("duplicates", []):
                if loc != canonical:
                    self.aliases[loc] = canonical
                index_loc(loc, canonical)
            for field, table in (("call", self.calls), ("turn", self.turns)):
                if ev.get(field) is not None and ev.get("session"):
                    table[(ev["session"], ev[field])].append(canonical)
        for alias, canonical in list(self.aliases.items()):
            if canonical in self.events:
                index_loc(alias, canonical)

    def canonical(self, ref):
        return self.aliases.get(ref, ref)

    def has_ref(self, ref):
        if not isinstance(ref, str) or not ref.strip():
            return False
        alias, sep, _ = ref.partition("#")
        if not sep:
            m = EVENT_RANGE_RE.fullmatch(ref)
            if m:
                lbl, a, b = m[1], int(m[2]), int(m[3])
                return lbl in self.streams and a <= b and any(i in self.streams[lbl] for i in range(a, b + 1))
            c = self.canonical(ref)
            return c in self.events or ref in self.statements or ref in self.handles
        return alias in self.handles

    def _ordered_labels(self):
        return list(
            dict.fromkeys([*(self.intake.get("timeline") or []), *self.packet.get("coverage", {}), *self.streams])
        )

    def _ordered_distinct_events(self):
        """Yield (ref, canonical, label, ev) strictly from earliest snapshot/row to latest."""
        seen = set()
        for lbl in self._ordered_labels():
            for idx, canon in sorted(self.streams.get(lbl, {}).items()):
                if canon in seen:
                    continue
                seen.add(canon)
                yield f"{lbl}.e{idx}", canon, lbl, self.events[canon]

    def overview(self, *, include_changes=False):
        p = self.packet
        raw_cov = p.get("coverage", {})
        if include_changes:
            cov = raw_cov
            sessions = p.get("sessions", {})
            changes = p.get("changes", [])
        else:
            cov = {}
            for lbl, info in raw_cov.items():
                if isinstance(info, dict):
                    slim = {k: v for k, v in info.items() if k != "changes"}
                    if "changes" in info:
                        slim["changes_count"] = len(info["changes"])
                    cov[lbl] = slim
                else:
                    cov[lbl] = info
            raw_sess = p.get("sessions", {})
            flat_sids = sorted(
                {
                    sid
                    for per_lbl in raw_sess.values()
                    if isinstance(per_lbl, dict)
                    for sid in per_lbl
                }
            ) if raw_sess and all(isinstance(v, dict) for v in raw_sess.values()) else sorted(raw_sess)
            sessions = dict(
                count=len(flat_sids),
                names=flat_sids[:20],
                by_label={lbl: len(v) for lbl, v in raw_sess.items() if isinstance(v, dict)},
            )
            changes = dict(count=len(p.get("changes", [])))

        kind_counts = defaultdict(int)
        actor_counts = defaultdict(int)
        human_refs = []
        human_by_label = defaultdict(int)
        timestamps = []
        event_versions = []
        for ref, _, lbl, ev in self._ordered_distinct_events():
            kind_counts[str(ev.get("kind") or "note")] += 1
            actor_counts[infer_actor(ev)] += 1
            if is_human_event(ev):
                human_refs.append(ref)
                human_by_label[lbl] += 1
            if ev.get("at"):
                timestamps.append(str(ev["at"]))
            if ev.get("version") and ev["version"] not in event_versions:
                event_versions.append(ev["version"])

        versions_meta = p.get("versions")
        if not versions_meta and event_versions:
            versions_meta = [dict(version=v, status="tagged_in_events") for v in event_versions]

        earliest_ts, latest_ts = _timestamp_bounds(timestamps)
        return dict(
            timeline_order=self._ordered_labels(),
            versions=versions_meta or [],
            history_gaps=list(p.get("history_gaps") or []),
            time_span=dict(
                earliest=earliest_ts,
                latest=latest_ts,
            ),
            coverage=cov,
            distinct_events=len(self.events),
            duplicate_aliases=len(self.aliases),
            kind_counts=dict(kind_counts),
            actor_counts=dict(actor_counts),
            human_interventions=dict(
                count=len(human_refs),
                by_label=dict(human_by_label),
                refs=human_refs[:50],
                truncated=len(human_refs) > 50,
            ),
            statements=len(self.statements),
            handles=list(self.handles),
            sessions=sessions,
            changes=changes,
            limitation=p.get("limitation") or self.intake.get("timeline_limitation"),
        )

    def _read_handle_bytes(self, alias):
        desc = self.handles[alias]
        if self.intake.get("source_mode") == "directory":
            local_file = desc.get("local_file")
            require(
                isinstance(local_file, str)
                and local_file.startswith("handle-")
                and "/" not in local_file
                and "\\" not in local_file
                and PurePosixPath(local_file).name == local_file,
                f"history handle {alias} invalid local_file in directory mode",
            )
            require(isinstance(desc.get("sha256"), str) and desc["sha256"], f"history handle {alias} missing sha256")
            fp = safe_resolve(self.store.history_dir, local_file)
            ext = fp.suffix.lower()
            path_ext = PurePosixPath(desc.get("path", "")).suffix.lower()
            require(ext in TEXT_EXTS and ext == path_ext, f"unsupported or mismatched local history handle {alias}")
            raw = checked(fp, desc["sha256"])
            require(classify(dict(path=desc.get("path", local_file)), raw) != "deferred", f"opinion file blocked in history: {alias}")
            require(not OPINION.search(_decode_text(raw)), f"opinion prose blocked in history: {alias}")
            return raw
        require(self.intake.get("source_mode") == "release", f"history handle {alias} requires release snapshot")
        merged_lock = {**(self.intake.get("lock") or {}), **(self.intake.get("history_lock") or {})}
        cfg = dict(project=self.intake["project_root"], lock=merged_lock)
        snap = Snapshot(cfg, desc["label"], timeline=True)
        path = desc["path"]
        ext = _eligible_handle_path(snap, path)
        digest_hex = snap.files[path]
        require(digest_hex == desc["sha256"], f"history handle digest changed {alias}")
        raw = checked(snap.base / "_files" / digest_hex, digest_hex)
        require(classify(dict(path=path), raw) != "deferred", f"opinion file blocked in history: {alias}")
        if ext in TEXT_EXTS:
            require(not OPINION.search(_decode_text(raw)), f"opinion prose blocked in history: {alias}")
        return raw

    def recall(self, ref):
        """Safely retrieve an event (including duplicate alias), event range, statement, or authorized handle slice."""
        require(isinstance(ref, str) and ref.strip(), "empty history locator")
        alias, sep, selector = ref.partition("#")
        if not sep:
            m_range = EVENT_RANGE_RE.fullmatch(ref)
            if m_range:
                lbl, a, b = m_range[1], int(m_range[2]), int(m_range[3])
                require(lbl in self.streams and a <= b and b - a <= 200, f"invalid event range {ref}")
                items = {}
                for i in range(a, b + 1):
                    if i in self.streams[lbl]:
                        canon = self.streams[lbl][i]
                        items[f"{lbl}.e{i}"] = self.events[canon]
                require(items, f"no visible events in range {ref}")
                return dict(kind="event_range", ref=ref, events=items)
            c = self.canonical(ref)
            if c in self.events:
                return dict(kind="event", ref=ref, canonical=c, entry=self.events[c])
            if ref in self.statements:
                return dict(kind="statement", ref=ref, statement=self.statements[ref])
            if ref in self.handles:
                return dict(kind="handle_meta", ref=ref, meta=self.handles[ref])
            raise ValueError(f"unknown history locator {ref}")

        require(alias in self.handles and selector, f"unknown history handle {ref}")
        desc = self.handles[alias]
        suffix = PurePosixPath(desc["path"]).suffix.lower()
        if "selectors" in desc:
            require(
                any(_within_selector(selector, g, suffix) for g in desc["selectors"]),
                f"locator outside authorized handle scope: {ref}",
            )
        raw = self._read_handle_bytes(alias)
        if suffix == ".json" and selector.startswith("/"):
            return dict(kind="handle_json", ref=ref, value=lookup(json.loads(raw), "#" + selector))
        require(suffix in TEXT_EXTS, f"unsupported selector {selector} for {suffix}")
        m = re.fullmatch(r"L?([1-9]\d*)(?:-L?([1-9]\d*))?", selector)
        require(m, f"invalid line selector {ref}")
        start, end = int(m[1]), int(m[2] or m[1])
        require(start <= end and end - start <= 500, f"invalid or oversized line range {ref}")
        lines = _decode_text(raw).splitlines()
        require(end <= len(lines), f"line outside handle {ref}")
        text = lines[start - 1] if start == end else "\n".join(lines[start - 1 : end])
        return dict(kind="handle_text", ref=ref, value=text)

    def around(self, ref, radius=3):
        """Expand neighboring turns/events in-place around any event locator (supports duplicate aliases)."""
        require(type(radius) is int and 0 <= radius <= 100, "radius must be 0..100")
        canon = self.canonical(ref)
        if canon not in self.events:
            return self.recall(ref)
        anchor = ref if ".e" in ref else canon
        lbl, r_str = anchor.rsplit(".e", 1)
        pos = int(r_str)
        cur = self.events[canon]
        stream = self.streams[lbl]
        start, end = pos - radius, pos + radius
        visible = {f"{lbl}.e{i}": self.events[stream[i]] for i in range(start, end + 1) if i in stream}

        def same_group(table, field):
            return {k: self.events[k] for k in table.get((cur.get("session"), cur.get(field)), []) if k != canon}

        return dict(
            position=anchor,
            canonical=canon,
            context=visible,
            same_call=same_group(self.calls, "call"),
            same_turn=same_group(self.turns, "turn"),
            previous=f"{lbl}.e{start - 1}" if (start - 1) in stream else None,
            next=f"{lbl}.e{end + 1}" if (end + 1) in stream else None,
        )

    def search(
        self,
        text="",
        *,
        session=None,
        label=None,
        call=None,
        turn=None,
        kind=None,
        actor=None,
        human_only=False,
        start=None,
        end=None,
        since=None,
        until=None,
        offset=0,
        limit=50,
    ):
        require(type(limit) is int and 1 <= limit <= 500 and type(offset) is int and offset >= 0, "invalid pagination")
        require(start is None or type(start) is int, "start must be int")
        require(end is None or type(end) is int, "end must be int")
        want = str(text or "").casefold()
        want_actor = str(actor).casefold() if actor is not None else None
        t_since = _parse_iso_date(since) if since else None
        t_until = _parse_iso_date(until) if until else None
        order = self._ordered_labels()

        hits = []
        seen = set()
        for lbl in order:
            if label and lbl != label:
                continue
            for idx, canon in sorted(self.streams.get(lbl, {}).items()):
                if (start is not None and idx < start) or (end is not None and idx > end) or canon in seen:
                    continue
                ev = self.events[canon]
                if any(
                    v is not None and str(v) != str(ev.get(k))
                    for k, v in (("session", session), ("call", call), ("turn", turn), ("kind", kind))
                ):
                    continue
                if human_only and not is_human_event(ev):
                    continue
                if want_actor is not None:
                    ev_actor = infer_actor(ev).casefold()
                    if want_actor != ev_actor and want_actor not in ev_actor:
                        if not (want_actor in ("human", "user", "用户", "人工") and is_human_event(ev)):
                            continue
                if t_since or t_until:
                    if not ev.get("at"):
                        continue
                    try:
                        when = _parse_iso_date(ev["at"])
                    except ValueError:
                        continue
                    if (t_since and when < t_since) or (t_until and when > t_until):
                        continue
                if want:
                    ev_meta = ev.get("evidence") if isinstance(ev.get("evidence"), dict) else {}
                    haystack = "\n".join(
                        str(x)
                        for x in (
                            ev.get("text") or "",
                            ev.get("tool") or "",
                            ev.get("call") or "",
                            ev.get("kind") or "",
                            infer_actor(ev),
                            ev.get("version") or "",
                            ev.get("stage") or "",
                            ev.get("session") or "",
                            ev_meta.get("command") or "",
                            ev_meta.get("path") or "",
                            json.dumps(ev_meta.get("output"), ensure_ascii=False) if ev_meta.get("output") is not None else "",
                            json.dumps(ev_meta.get("parameters"), ensure_ascii=False) if ev_meta.get("parameters") is not None else "",
                        )
                        if x
                    ).casefold()
                    if want not in haystack:
                        continue
                seen.add(canon)
                hits.append(dict(ref=f"{lbl}.e{idx}", canonical=canon, entry=ev))
            if not human_only and not any(v is not None for v in (session, call, turn, kind, actor, start, end, since, until)):
                for s_key, st in self.statements.items():
                    if s_key.startswith(lbl + ".h") and (not want or want in json.dumps(st, ensure_ascii=False).casefold()):
                        hits.append(dict(ref=s_key, statement=st))

        return dict(
            total=len(hits),
            offset=offset,
            limit=limit,
            next=offset + limit if offset + limit < len(hits) else None,
            results=hits[offset : offset + limit],
        )

    def diff(self, before_ref, after_ref, *, limit=200):
        """Unified diff between two authorized text/JSON excerpts or full unrestricted handles."""
        require(type(limit) is int and 1 <= limit <= 500, "invalid diff limit")

        def load_lines(ref):
            require(isinstance(ref, str) and ref.strip(), "empty diff ref")
            alias, sep, _ = ref.partition("#")
            docs = self.intake.get("documents", {})
            if sep and alias in docs:
                val = self.store.read_evidence(ref, intake=self.intake)
                return val.splitlines() if isinstance(val, str) else json.dumps(val, ensure_ascii=False, indent=2).splitlines()
            if not sep and alias in docs:
                doc = docs[alias]
                fp = safe_resolve(self.store.evidence_dir, doc["file"])
                require(fp.suffix.lower() in TEXT_EXTS, f"non-text document {alias}")
                require(doc.get("bytes", 0) <= MAX_DIFF_BYTES and fp.stat().st_size <= MAX_DIFF_BYTES, f"document {alias} exceeds diff size cap")
                raw = checked(fp, doc["sha256"]) if doc.get("sha256") else fp.read_bytes()
                require(len(raw) <= MAX_DIFF_BYTES, f"document {alias} exceeds diff size cap")
                return _decode_text(raw).splitlines()
            if not sep and alias in self.handles:
                desc = self.handles[alias]
                require("selectors" not in desc, f"handle {alias} is restricted to specific selectors; specify #selector")
                require(desc.get("bytes", 0) <= MAX_DIFF_BYTES, f"handle {alias} exceeds diff size cap")
                require(PurePosixPath(desc["path"]).suffix.lower() in TEXT_EXTS, f"non-text handle {alias}")
                raw = self._read_handle_bytes(alias)
                require(len(raw) <= MAX_DIFF_BYTES, f"handle {alias} exceeds diff size cap")
                return _decode_text(raw).splitlines()
            recalled = self.recall(ref)
            require(recalled["kind"] in ("handle_text", "handle_json"), f"diff requires text/JSON excerpts, got {recalled['kind']} for {ref}")
            val = recalled["value"]
            return val.splitlines() if isinstance(val, str) else json.dumps(val, ensure_ascii=False, indent=2).splitlines()

        lines = list(unified_diff(load_lines(before_ref), load_lines(after_ref), before_ref, after_ref, n=2, lineterm=""))
        return dict(before=before_ref, after=after_ref, total=len(lines), diff=lines[:limit])


def open_history(store, *, intake=None):
    inv = store.load_intake() if intake is None else require_current_evaluator(intake)
    packet = store.load_history_packet()
    if packet is None:
        return None
    return HistoryView(store, inv, packet)


def _is_verified_execution_event(ev):
    """True only when an event carries positive execution/output evidence (not pointer-only, read/write, or failed)."""
    if not isinstance(ev, dict):
        return False
    if not (ev.get("tool") or ev.get("call")):
        return True  # Plain note/message event is not a tool-pointer
    meta = ev.get("evidence")
    if not isinstance(meta, dict) or not meta:
        return False
    if meta.get("status") in ("failed", "error", "cancelled"):
        return False
    if meta.get("exit_code") not in (None, 0):
        return False
    action = meta.get("action")
    if action in ("read", "write", "copy", "search"):
        return False
    return bool(action in ("execute", "solve") and meta.get("output"))


def _is_model_structure_ref(alias, pos):
    """Explicit structural whitelist for model/process/exchange refs (not top-level LCIA outputs or plain metadata)."""
    segs = [s for s in pos.split("/") if s]
    if alias == "native":
        return len(segs) >= 2 and segs[1] in ("detail", "graph_summary", "demand")
    if alias == "baseline":
        if pos.startswith(("/processes/", "/process_exchanges/")):
            return True
        return len(segs) >= 3 and segs[0] == "models" and segs[2] in ("detail", "graph_summary", "demand")
    return False


def _is_output_panel_ref(alias, pos):
    if alias == "baseline" and not pos.startswith("/models/"):
        return False
    if alias not in ("baseline", "native"):
        return False
    segs = [s for s in pos.split("/") if s]
    return "panels" in segs or "declarations" in segs


def check_decisions(store, decisions_draft, *, intake=None, baseline=None, scripts=None):
    """Validate lightweight modeling decision chains (decisions.json) against evidence, baseline, scripts & history."""
    inv = store.load_intake() if intake is None else require_current_evaluator(intake)
    if baseline is not None:
        require_current_evaluator(baseline)
    base = store.load_baseline() if baseline is None and store.has_baseline() else baseline
    scr = store.load_scripts() if scripts is None else scripts
    hist = open_history(store, intake=inv)
    doc = decisions_draft or {}
    require(isinstance(doc, dict), "decisions.json must be a JSON object")
    if "evaluator_version" in doc:
        require_current_evaluator(doc)

    errors = []
    warnings = []
    cache = {}
    valid_products = {p["id"] for p in inv["products"]}

    scope = doc.get("scope", {})
    if not isinstance(scope, dict):
        errors.append(dict(code="invalid_scope", target="scope", message="decisions.scope 必须为对象"))
        scope = {}

    def _cstr(val):
        return "" if val is None else str(val).replace("\r\n", "\n").replace("\r", "\n")

    def _resolve_one_ref(ref, target_id):
        """Validate a single evidence/baseline/native/script/history locator."""
        alias, sep, pos = ref.partition("#") if isinstance(ref, str) else ("", "", "")
        if sep and alias in inv["documents"]:
            try:
                store.validate_evidence_ref(ref, cache, intake=inv)
                return dict(ref=ref, source="evidence", exec_proof=False), False, False
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=target_id, message=str(exc)))
                return None, False, False
        if sep and alias in ("baseline", "native") and base is not None:
            try:
                root_obj = base if alias == "baseline" else base.get("models", {})
                lookup(root_obj, "#" + pos)
                exec_ok = _is_model_structure_ref(alias, pos)
                return (
                    dict(ref=ref, source=alias, exec_proof=exec_ok),
                    exec_ok,
                    _is_output_panel_ref(alias, pos),
                )
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=target_id, message=str(exc)))
                return None, False, False
        if sep and alias.startswith("script:"):
            sid = alias.split(":", 1)[1]
            if sid not in scr:
                errors.append(dict(code="bad_ref", target=target_id, message=f"未知脚本引用 {ref!r}"))
                return None, False, False
            try:
                lookup(scr[sid]["outputs"], "#" + pos)
                return dict(ref=ref, source="script", exec_proof=True), True, False
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=target_id, message=str(exc)))
                return None, False, False
        if hist is not None and isinstance(ref, str) and hist.has_ref(ref):
            try:
                recalled = hist.recall(ref)
                kind = recalled["kind"]
                exec_ok = False
                out_only = False
                if kind in ("handle_text", "handle_json"):
                    h_meta = hist.handles.get(alias, {})
                    if h_meta.get("kind") in ("prepared", "code"):
                        exec_ok = True
                    elif h_meta.get("kind") == "result":
                        out_only = True
                elif kind == "event" and _is_verified_execution_event(recalled.get("entry")):
                    if recalled["entry"].get("tool") or recalled["entry"].get("call"):
                        exec_ok = True
                elif kind == "event_range":
                    if any(
                        (ev.get("tool") or ev.get("call")) and _is_verified_execution_event(ev)
                        for ev in recalled.get("events", {}).values()
                    ):
                        exec_ok = True
                return dict(ref=ref, source="history", kind=kind, exec_proof=exec_ok), exec_ok, out_only
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=target_id, message=str(exc)))
                return None, False, False
        errors.append(dict(code="bad_ref", target=target_id, message=f"决策链 {target_id} 引用无法定位: {ref!r}"))
        return None, False, False

    hist_ov = hist.overview() if hist is not None else None

    chains = doc.get("chains", [])
    require(isinstance(chains, list), "decisions.chains must be a list")
    seen_ids = set()
    normalized = []

    for item in chains:
        require(isinstance(item, dict), "each decision chain must be an object")
        cid = item.get("id")
        if not isinstance(cid, str) or not cid.strip() or " · " in cid or "\n" in cid or "\r" in cid:
            errors.append(dict(code="missing_id", target="chain", message="每条决策链必须有唯一且不含分隔符/换行的 id"))
            continue
        cid = cid.strip()
        if cid in seen_ids:
            errors.append(dict(code="duplicate_id", target=cid, message=f"重复的决策链编号 {cid}"))
            continue
        seen_ids.add(cid)

        for req_field in ("topic", "context", "decision"):
            if not isinstance(item.get(req_field), str) or not item[req_field].strip():
                errors.append(dict(code="missing_field", target=cid, message=f"决策链 {cid} 缺少 {req_field}"))

        raw_aid = item.get("aspect_id") if item.get("aspect_id") is not None else item.get("aspect")
        aspect_id = None
        if raw_aid is not None:
            if isinstance(raw_aid, str) and raw_aid in ASPECTS_META:
                aspect_id = raw_aid
            else:
                errors.append(
                    dict(
                        code="invalid_aspect_id",
                        target=cid,
                        message=f"决策链 {cid} aspect_id 无效: {raw_aid!r}（须为六大评价方面编号之一）",
                    )
                )

        prods = item.get("products", [])
        if not isinstance(prods, list) or not all(isinstance(p, str) for p in prods) or not set(prods) <= valid_products:
            errors.append(dict(code="unknown_product", target=cid, message=f"决策链 {cid} 引用了未声明产品"))
            prods = []

        alts = item.get("alternatives", [])
        if not isinstance(alts, list):
            errors.append(dict(code="invalid_alternatives", target=cid, message=f"决策链 {cid} alternatives 必须为数组"))
            alts = []
        for a in alts:
            disp = a.get("disposition", "rejected") if isinstance(a, dict) else None
            if (
                not isinstance(a, dict)
                or not (isinstance(a.get("option"), str) and a["option"].strip())
                or not (isinstance(disp, str) and disp in DISPOSITIONS)
            ):
                errors.append(dict(code="invalid_alternative", target=cid, message=f"决策链 {cid} 备选方案格式无效"))

        impl = item.get("implementation") or {}
        if not isinstance(impl, dict):
            errors.append(dict(code="invalid_implementation", target=cid, message=f"决策链 {cid} implementation 必须为对象"))
            impl = {}
        impl_status = impl.get("status", "unconfirmed")
        if not (isinstance(impl_status, str) and impl_status in IMPL_STATUSES):
            errors.append(dict(code="invalid_impl_status", target=cid, message=f"决策链 {cid} 未知落地状态 {impl_status!r}"))
            impl_status = "unconfirmed"
        for num_field in ("before_value", "after_value"):
            if impl.get(num_field) is not None:
                try:
                    number(impl[num_field])
                except ValueError:
                    errors.append(dict(code="invalid_number", target=cid, message=f"决策链 {cid} {num_field} 必须为有限数值"))
        if (impl.get("before_value") is not None or impl.get("after_value") is not None) and not (
            isinstance(impl.get("unit"), str) and impl["unit"].strip()
        ):
            warnings.append(dict(code="missing_unit", target=cid, message=f"决策链 {cid} 给出了前后数值但缺少单位 unit"))
        if impl_status == "model_updated" and not (isinstance(impl.get("target"), str) and impl["target"].strip()):
            warnings.append(dict(code="missing_target", target=cid, message=f"决策链 {cid} 声明 model_updated 建议指明具体落地模型/版本 target"))

        refs = item.get("refs", [])
        if not isinstance(refs, list) or not refs:
            errors.append(dict(code="missing_refs", target=cid, message=f"决策链 {cid} 至少需提供一条原件或历史定位 refs"))
            refs = []

        resolved_refs = []
        has_execution_proof = False
        has_output_only_ref = False
        for ref in refs:
            res_r, exec_ok, out_only = _resolve_one_ref(ref, cid)
            if res_r is not None:
                resolved_refs.append(res_r)
                if exec_ok:
                    has_execution_proof = True
                elif out_only:
                    has_output_only_ref = True

        if impl_status == "model_updated" and not has_execution_proof:
            if has_output_only_ref:
                warnings.append(
                    dict(
                        code="output_only_execution_ref",
                        target=cid,
                        message=f"决策链 {cid} 声明 model_updated，但仅引用顶层汇总输出面板（panels/declarations/result），不足以证实具体参数或交换变动已进入求解矩阵；建议补充过程/端口（detail/processes/prepared）、脚本或执行记录定位",
                    )
                )
            else:
                warnings.append(
                    dict(
                        code="weak_execution_evidence",
                        target=cid,
                        message=f"决策链 {cid} 声明 model_updated，但缺少模型结构/参数引用（detail/processes/prepared）、验证脚本、代码句柄或成功执行输出证据（仅凭原始输入表、会议纪要、讨论指针或交接自述不能证实进入求解矩阵）",
                    )
                )

        # Optional longitudinal evolution milestones (v1 -> ... -> vN)
        raw_evo = item.get("evolution") or []
        if not isinstance(raw_evo, list):
            errors.append(dict(code="invalid_evolution", target=cid, message=f"决策链 {cid} evolution 必须为数组"))
            raw_evo = []
        clean_evo = []
        for idx_e, step in enumerate(raw_evo, 1):
            if not isinstance(step, dict) or not (isinstance(step.get("summary"), str) and step["summary"].strip()):
                errors.append(dict(code="invalid_evolution_step", target=cid, message=f"决策链 {cid} evolution[{idx_e}] 缺少 summary"))
                continue
            s_refs = step.get("refs") or []
            if not isinstance(s_refs, list):
                errors.append(dict(code="invalid_evolution_refs", target=cid, message=f"决策链 {cid} evolution[{idx_e}].refs 必须为数组"))
                s_refs = []
            for r in s_refs:
                _resolve_one_ref(r, f"{cid}:evolution[{idx_e}]")
            clean_evo.append(
                dict(
                    version=_cstr(step.get("version")),
                    at=_cstr(step.get("at")),
                    actor=_cstr(step.get("actor")),
                    summary=_cstr(step.get("summary")),
                    refs=list(s_refs),
                )
            )

        # Optional Human-in-the-Loop interventions tied to this decision chain
        raw_hi = item.get("human_interventions") or []
        if not isinstance(raw_hi, list):
            errors.append(dict(code="invalid_human_interventions", target=cid, message=f"决策链 {cid} human_interventions 必须为数组"))
            raw_hi = []
        clean_hi = []
        for idx_h, hi in enumerate(raw_hi, 1):
            if not isinstance(hi, dict) or not (isinstance(hi.get("intervention"), str) and hi["intervention"].strip()):
                errors.append(dict(code="invalid_human_intervention", target=cid, message=f"决策链 {cid} human_interventions[{idx_h}] 缺少 intervention 内容"))
                continue
            landed = hi.get("landed") or impl_status
            if not (isinstance(landed, str) and landed in IMPL_STATUSES):
                errors.append(dict(code="invalid_human_landed", target=cid, message=f"决策链 {cid} human_interventions[{idx_h}] 未知落地状态 {landed!r}"))
                continue
            h_refs = hi.get("refs") or []
            if not isinstance(h_refs, list):
                errors.append(dict(code="invalid_human_refs", target=cid, message=f"决策链 {cid} human_interventions[{idx_h}].refs 必须为数组"))
                h_refs = []
            hi_exec_ok = False
            hi_resolved = []
            for r in h_refs:
                res_r, exec_ok, _ = _resolve_one_ref(r, f"{cid}:human[{idx_h}]")
                if res_r is not None:
                    hi_resolved.append(res_r)
                    if exec_ok:
                        hi_exec_ok = True
            if not h_refs:
                warnings.append(dict(code="missing_human_intervention_refs", target=cid, message=f"决策链 {cid} 人工介入 #{idx_h} 建议绑定原始事件或原件定位 refs"))
            hi_exec_verified = None
            if landed == "model_updated":
                # Only inherit parent chain execution proof when the parent chain ITSELF is model_updated
                # AND this intervention cites at least one ref (never leak proof from reverted/partial chains!).
                hi_exec_verified = bool(hi_exec_ok or (impl_status == "model_updated" and has_execution_proof and bool(hi_resolved)))
                if not hi_exec_verified:
                    warnings.append(
                        dict(
                            code="weak_human_intervention_proof",
                            target=cid,
                            message=f"决策链 {cid} 人工介入 #{idx_h} 声明 model_updated，但未见模型结构/脚本/执行证明引用",
                        )
                    )
            clean_hi.append(
                dict(
                    actor=_cstr(hi.get("actor") or "用户/人工介入"),
                    version=_cstr(hi.get("version")),
                    at=_cstr(hi.get("at")),
                    intervention=_cstr(hi.get("intervention")),
                    response=_cstr(hi.get("response")),
                    landed=landed,
                    execution_verified=hi_exec_verified,
                    notes=_cstr(hi.get("notes")),
                    refs=list(h_refs),
                    resolved_refs=hi_resolved,
                )
            )

        clean_alts = [
            dict(
                option=_cstr(a.get("option")),
                disposition=a.get("disposition") or "rejected",
                reason=_cstr(a.get("reason")),
            )
            for a in alts
            if isinstance(a, dict)
        ]
        normalized.append(
            dict(
                id=str(cid).strip(),
                topic=_cstr(item.get("topic")),
                aspect_id=aspect_id,
                products=prods,
                context=_cstr(item.get("context")),
                alternatives=clean_alts,
                decision=_cstr(item.get("decision")),
                evolution=clean_evo,
                human_interventions=clean_hi,
                implementation=dict(
                    status=impl_status,
                    execution_verified=(True if has_execution_proof else False) if impl_status == "model_updated" else None,
                    target=_cstr(impl.get("target")),
                    before_value=impl.get("before_value"),
                    after_value=impl.get("after_value"),
                    unit=_cstr(impl.get("unit")),
                    notes=_cstr(impl.get("notes")),
                ),
                refs=refs,
                resolved_refs=resolved_refs,
            )
        )

    all_hi = [hi for c in normalized for hi in c["human_interventions"]]
    raw_human_count = (hist_ov or {}).get("human_interventions", {}).get("count", 0)
    if raw_human_count > 0 and not all_hi:
        warnings.append(
            dict(
                code="unreferenced_human_interventions",
                target="scope",
                message=f"核准历史中包含 {raw_human_count} 条人类/用户介入事件，但决策链尚未填写 human_interventions 记录，建议核对关键人工纠偏及其最终落地状态",
            )
        )

    compact_hist_ov = (
        dict(
            timeline_order=hist_ov["timeline_order"],
            time_span=hist_ov["time_span"],
            raw_human_events_count=raw_human_count,
            history_gaps=hist_ov["history_gaps"],
        )
        if hist_ov is not None
        else None
    )

    status = "blocked" if errors else "ready"
    return dict(
        schema="lca-decisions-check/6",
        study_id=inv["id"],
        status=status,
        errors=errors,
        warnings=warnings,
        scope=dict(
            summary=_cstr(scope.get("summary")),
            starting_point=_cstr(scope.get("starting_point")),
            version_span=_cstr(scope.get("version_span")),
            limitation=_cstr(scope.get("limitation") or inv.get("timeline_limitation")),
            has_history_packet=hist is not None,
            history_overview=compact_hist_ov,
        ),
        chains=normalized,
        summary=dict(
            status=status,
            chains=len(normalized),
            model_updated=sum(1 for c in normalized if c["implementation"]["status"] == "model_updated"),
            verified_model_updates=sum(
                1
                for c in normalized
                if c["implementation"]["status"] == "model_updated" and c["implementation"].get("execution_verified")
            ),
            unverified_model_updates=sum(
                1
                for c in normalized
                if c["implementation"]["status"] == "model_updated" and not c["implementation"].get("execution_verified")
            ),
            document_only=sum(1 for c in normalized if c["implementation"]["status"] == "document_only"),
            discussed_only=sum(1 for c in normalized if c["implementation"]["status"] == "discussed_only"),
            reverted=sum(1 for c in normalized if c["implementation"]["status"] == "reverted"),
            partially_landed=sum(1 for c in normalized if c["implementation"]["status"] == "partially_landed"),
            unconfirmed=sum(1 for c in normalized if c["implementation"]["status"] == "unconfirmed"),
            evolution_steps=sum(len(c["evolution"]) for c in normalized),
            human_interventions=len(all_hi),
            human_interventions_landed=sum(1 for hi in all_hi if hi["landed"] == "model_updated" and hi.get("execution_verified")),
            human_interventions_unlanded=sum(1 for hi in all_hi if not (hi["landed"] == "model_updated" and hi.get("execution_verified"))),
            errors=len(errors),
            warnings=len(warnings),
        ),
    )


def extend_timeline(cfg, coverage, events, statements):
    """Build the isolated lca-visible/3 timeline packet for release mode with verified handles and change edges."""
    from .inputs import ident

    snaps = {}
    handles = {}
    tree = defaultdict(dict)
    for label in coverage:
        snap = snaps[label] = Snapshot(cfg, label, timeline=True)
        m = snap._m
        coverage[label].update(
            manifest=cfg["lock"][label],
            declared_predecessor=m.get("related_to"),
            parent_verified=bool(coverage[label].get("predecessor")),
            windows=cfg.get("timeline_windows", {}).get(label, []),
        )
        for child in m.get("children", []):
            tree[label][child["session"]] = dict(parent=child.get("parent", m.get("session")), task=child["task"])
    for ref, r in events.items():
        name = ref.rsplit(".e", 1)[0]
        session = r.get("session")
        if session:
            tree[name].setdefault(session, dict(parent=None, task=None))

    seen = defaultdict(list)
    grant = {}
    aliases = {alias: k for k, v in events.items() for alias in v.get("duplicates", [])}
    for item in cfg.get("trace_sources", []):
        alias = ident(item["alias"])
        label = item["label"]
        path = item["path"]
        selectors = item.get("selectors")
        require(label in snaps and (not coverage[label]["windows"] or selectors), "未授权的快照或时间窗口")
        if selectors is not None:
            require(
                isinstance(selectors, list)
                and selectors
                and all(isinstance(v, str) and v.strip() and not v.startswith("#") for v in selectors),
                "须逐一授权具体位置",
            )
            grant[alias] = list(dict.fromkeys(selectors))
        require(alias not in handles and alias not in events and alias not in statements, "重复的同期资料代号")
        when = item.get("seen_at")
        if when:
            require(
                aliases.get(when, when) in events and when.rsplit(".e", 1)[0] == label,
                "可见时间必须回到同一版本的事件",
            )
        snap = snaps[label]
        ext = _eligible_handle_path(snap, path)
        digest_hex = snap.files[path]
        raw = checked(snap.base / "_files" / digest_hex, digest_hex)
        require(classify(dict(path=path), raw) != "deferred", "禁止把旧评语交给索引作者")
        if ext in TEXT_EXTS:
            require(not OPINION.search(_decode_text(raw)), "不可读取历史意见")
        kind = (
            "code"
            if ext in CODE_EXTS
            else "prepared"
            if path.endswith("/prepared.json")
            else ("result" if path.endswith(("/result.json", "/calc_lcia.json")) else "source")
        )
        descriptor = dict(
            label=label,
            kind=kind,
            path=path,
            sha256=sha(raw),
            bytes=len(raw),
            seen_at=when,
            availability="event" if when else "checkpoint_only",
        )
        if ext in TEXT_EXTS:
            descriptor["lines"] = len(raw.splitlines())
        if selectors:
            descriptor["selectors"] = grant[alias]
        if item.get("series"):
            descriptor["series"] = ident(item["series"])
        handles[alias] = descriptor
        seen[("series", item["series"]) if item.get("series") else ("path", path)].append(alias)

    changes = []
    for path_key, versions in seen.items():
        versions.sort(key=lambda k: list(coverage).index(handles[k]["label"]))
        for a, b in zip(versions, versions[1:]):
            changes.append(
                dict(
                    before=a,
                    after=b,
                    path=handles[b]["path"],
                    previous_path=handles[a]["path"],
                    basis=path_key[0],
                    changed=handles[a]["sha256"] != handles[b]["sha256"],
                    proven_parent=coverage[handles[b]["label"]].get("predecessor") == handles[a]["label"],
                )
            )
    packet = dict(
        aliases=aliases,
        schema="lca-visible/3",
        coverage=coverage,
        events=events,
        statements=statements,
        handles=handles,
        sessions=dict(tree),
        changes=changes,
    )
    if grant:
        hv = HistoryView(None, dict(source_mode="release", project_root=cfg["project"], lock=cfg["lock"]), packet)
        for alias, selectors in grant.items():
            for loc in selectors:
                hv.recall(alias + "#" + loc)
    return packet
