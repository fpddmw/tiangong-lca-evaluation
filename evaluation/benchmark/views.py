"""Physical 3-view isolation, UTC cutoff guards, and immutable Ex-Ante SHA-256 locking.

Pure engineering & protocol integrity boundary (zero domain-opinion or magic-threshold verdicts):
  1. `01_discovery_view/` : commission + target delivery/facts; blocks retrospective notes/BAE/self_eval.
  2. `02_ex_ante_view/`   : neutral SQ + strictly pre-cutoff materials/traces (rejects post-cutoff UTC events/files).
  3. `ex_ante.lock.json`  : verifies structural contract, ref existence inside view_manifest, observability
                            boundary (`U`/`N/A`), and case/sq/cutoff binding; locks SHA-256 + read-only mode.
  4. `03_ex_post_view/`   : refuses cross-case/cross-SQ lock reuse or Ex-Ante tampering; mounts locked Ex-Ante.
  5. `verify_ex_post_record`: verifies Ex-Ante immutability, R11 single-run scope discipline, ref existence,
                            and independent verification script SHA-256 hashes.
  6. Sealed views refuse silent overwrite unless `force=True` is explicitly passed.
"""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import stat
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from .io_compat import (
    canonical_json_sha256,
    check_no_symlink_target,
    is_valid_sha256,
    read_json,
    require,
    safe_subpath,
    sha256_file,
    write_json,
)

VIEW_MANIFEST_SCHEMA = "lca-bench-view/3"
EX_ANTE_LOCK_SCHEMA = "lca-bench-ex-ante-lock/3"

ALLOWED_TRACE_OBSERVABILITY = ("full", "partial", "none")
ALLOWED_RESOLUTION_MODES = ("direct_decision", "equivalent_covered", "omitted", "N/A")
ALLOWED_EX_ANTE_JUDGMENTS = ("sound", "limited", "unsound", "U", "N/A")
ALLOWED_CROSS_EDGE_BOOL = ("pass", "violated", "N/A", "U")
ALLOWED_VERIFY_DISCRIMINABILITY = ("strong", "weak", "N/A", "U")
ALLOWED_BASIS_SCOPES = ("artifact_and_trace", "artifact_only", "unobservable_deliberation")
ALLOWED_EP_GAIN = ("substantial", "partial", "none")
ALLOWED_COLLATERAL_SHIFT = ("none", "localized", "severe")
ALLOWED_KNOWLEDGE_RETENTION = ("preserved", "partial_loss", "regressed", "N/A")
ALLOWED_CONFLICT_HANDLING = ("preserved_in_range", "resolved_with_basis", "silent_drop", "none")
ALLOWED_CLAIM_KINDS = ("level", "abs_delta", "rel_delta", "ranking", "hotspot")
ALLOWED_SCOPES = ("single_run", "temporal", "comparative_pooling")
ALLOWED_CLAIM_STATES = (
    "target_aligned",
    "constraint_mismatched",
    "unsupported_overclaim",
    "bounded_uncalibrated",
    "appropriately_bounded",
    "missed_available_evidence",
    "omitted",
    "indeterminate",
)
# Rule R11: single_run without external counter-check / comparative pooling MUST NOT self-certify
# `appropriately_bounded` or `missed_available_evidence` (must fold to `bounded_uncalibrated`).
R11_POOLING_ONLY_STATES = ("appropriately_bounded", "missed_available_evidence")

_FORBIDDEN_BLIND_PATH_RE = re.compile(
    r"(^|/)(self[_-]eval|bae-v\d+|eval_challenges|retrospective|review\.md|review\.html|ledger\.md|cases/|hypotheses/)",
    re.IGNORECASE,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso_utc(ts: str) -> datetime:
    """Parse an ISO-8601 timestamp with explicit timezone into UTC datetime."""
    require(isinstance(ts, str) and bool(ts.strip()), f"invalid empty timestamp: {ts!r}")
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    require(dt.tzinfo is not None, f"timestamp must include timezone (UTC/offset): {ts!r}")
    return dt.astimezone(timezone.utc)


def _prepare_view_dir(root: Path, *, force: bool = False) -> None:
    if (root / "view_manifest.json").exists():
        require(force, f"refusing to overwrite sealed view {root} without force=True")
    if root.exists():
        for r, _, fs in os.walk(root):
            for fn in fs:
                os.chmod(Path(r) / fn, stat.S_IRUSR | stat.S_IWUSR)
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)


def _stage_file(src: Path, dst_root: Path, rel_dst: str, *, allow_retrospective: bool = False) -> Dict[str, Any]:
    src_p = Path(src)
    check_no_symlink_target(src_p)
    require(src_p.is_file(), f"missing source file: {src_p}")
    rel_norm = rel_dst.replace("\\", "/").lstrip("/")
    if not allow_retrospective:
        require(
            not _FORBIDDEN_BLIND_PATH_RE.search(src_p.as_posix())
            and not _FORBIDDEN_BLIND_PATH_RE.search(rel_norm),
            f"blocked retrospective/self_eval path from blind view: {src_p} -> {rel_norm}",
        )
    dst_p = safe_subpath(dst_root, rel_norm)
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_p, dst_p)
    return {"rel": rel_norm, "sha256": sha256_file(dst_p), "bytes": dst_p.stat().st_size}


def _stage_tree(
    src_dir: Path,
    dst_root: Path,
    rel_prefix: str,
    *,
    allow_retrospective: bool = False,
    skip_names: Tuple[str, ...] = (".DS_Store", "__pycache__", "self_eval", "self-eval"),
) -> List[Dict[str, Any]]:
    src_d = Path(src_dir)
    check_no_symlink_target(src_d)
    require(src_d.is_dir(), f"missing source directory: {src_d}")
    staged: List[Dict[str, Any]] = []
    for root, dirs, files in os.walk(src_d):
        cur = Path(root)
        dirs[:] = sorted(
            d for d in dirs if d not in skip_names and not d.startswith(".") and not (cur / d).is_symlink()
        )
        for fname in sorted(files):
            if fname in skip_names or fname.startswith("."):
                continue
            fp = cur / fname
            if fp.is_symlink():
                continue
            rel_sub = fp.relative_to(src_d).as_posix()
            rel_dst = f"{rel_prefix.rstrip('/')}/{rel_sub}" if rel_prefix else rel_sub
            if not allow_retrospective and _FORBIDDEN_BLIND_PATH_RE.search(rel_dst):
                continue
            staged.append(_stage_file(fp, dst_root, rel_dst, allow_retrospective=allow_retrospective))
    return staged


def _check_events_within_cutoff(obj: Any, cutoff_dt: datetime, label: str) -> None:
    """Reject any event record in a JSON list whose timestamp exceeds decision_cutoff."""
    if isinstance(obj, list):
        for idx, item in enumerate(obj):
            if isinstance(item, dict):
                for key in ("created_at", "timestamp", "ts", "at"):
                    val = item.get(key)
                    if isinstance(val, str) and val.strip():
                        try:
                            ev_dt = parse_iso_utc(val)
                        except ValueError:
                            continue
                        require(
                            ev_dt <= cutoff_dt,
                            f"post-cutoff event rejected in Ex-Ante {label}[{idx}]: {val} > {cutoff_dt.isoformat()}",
                        )


def _check_jsonl_file_within_cutoff(path: Path, cutoff_dt: datetime, label: str) -> None:
    for idx, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            for key in ("created_at", "timestamp", "ts", "at"):
                val = rec.get(key)
                if isinstance(val, str) and val.strip():
                    try:
                        ev_dt = parse_iso_utc(val)
                    except ValueError:
                        continue
                    require(
                        ev_dt <= cutoff_dt,
                        f"post-cutoff event rejected in Ex-Ante {label}#L{idx}: {val} > {cutoff_dt.isoformat()}",
                    )


def _extract_ref_path(ref: str) -> str:
    """Strip `#anchor` or `(comment)` suffix to check underlying file existence in view_manifest."""
    base = ref.strip().split("#", 1)[0].split(" (", 1)[0].strip()
    return base.lstrip("./")


def _validate_refs_in_manifest(refs: List[str], visible_rels: Set[str], label: str) -> None:
    for r in refs:
        require(isinstance(r, str) and bool(r.strip()), f"{label}: empty ref")
        rp = _extract_ref_path(r)
        matched = rp in visible_rels or any(v.startswith(rp.rstrip("/") + "/") for v in visible_rels)
        require(matched, f"{label}: cited ref not found in view_manifest: {r!r}")


def _non_empty_text_or_list(val: Any) -> bool:
    if isinstance(val, str):
        return bool(val.strip())
    if isinstance(val, list):
        return len(val) > 0 and all(isinstance(x, str) and bool(x.strip()) for x in val)
    return False


def build_discovery_view(
    out_dir: Path,
    *,
    case_id: str,
    task_text: str,
    file_mounts: Iterable[Tuple[Path, str]] = (),
    dir_mounts: Iterable[Tuple[Path, str]] = (),
    json_payloads: Optional[Dict[str, Any]] = None,
    excluded_notes: Optional[List[str]] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Build physically isolated `01_discovery_view/` with zero retrospective notes or answers."""
    root = Path(out_dir)
    _prepare_view_dir(root, force=force)

    staged: List[Dict[str, Any]] = []
    task_path = safe_subpath(root, "task.md")
    task_path.write_text(task_text.rstrip() + "\n", encoding="utf-8")
    staged.append({"rel": "task.md", "sha256": sha256_file(task_path), "bytes": task_path.stat().st_size})

    for src, rel_dst in file_mounts:
        staged.append(_stage_file(src, root, rel_dst, allow_retrospective=False))
    for src_d, rel_prefix in dir_mounts:
        staged.extend(_stage_tree(src_d, root, rel_prefix, allow_retrospective=False))
    for rel_dst, payload in sorted((json_payloads or {}).items()):
        require(not _FORBIDDEN_BLIND_PATH_RE.search(rel_dst), f"forbidden payload path: {rel_dst}")
        dst_p = safe_subpath(root, rel_dst)
        write_json(dst_p, payload)
        staged.append({"rel": rel_dst, "sha256": sha256_file(dst_p), "bytes": dst_p.stat().st_size})

    manifest = {
        "schema": VIEW_MANIFEST_SCHEMA,
        "stage": "discovery",
        "case_id": case_id,
        "created_at": _utc_now(),
        "visible_files_count": len(staged),
        "visible_files": sorted(staged, key=lambda x: x["rel"]),
        "excluded_from_view": list(
            excluded_notes or ["self_eval/", "retrospective reviews", "bae-v*.json", "peer methods"]
        ),
    }
    write_json(root / "view_manifest.json", manifest)
    return manifest


def build_ex_ante_view(
    out_dir: Path,
    *,
    case_id: str,
    sq_id: str,
    neutral_question: str,
    decision_cutoff: str,
    info_boundary: Dict[str, Any],
    file_mounts: Iterable[Tuple[Path, str]] = (),
    dir_mounts: Iterable[Tuple[Path, str]] = (),
    json_payloads: Optional[Dict[str, Any]] = None,
    file_timestamps: Optional[Dict[str, str]] = None,
    excluded_notes: Optional[List[str]] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Build strictly time-scoped `02_ex_ante_view/<sq_id>/` rejecting any post-cutoff event or file."""
    cutoff_dt = parse_iso_utc(decision_cutoff)
    for rel_k, ts_str in sorted((file_timestamps or {}).items()):
        ev_dt = parse_iso_utc(ts_str)
        require(
            ev_dt <= cutoff_dt,
            f"post-cutoff file rejected in Ex-Ante {rel_k}: {ts_str} > {decision_cutoff}",
        )

    root = Path(out_dir)
    _prepare_view_dir(root, force=force)

    staged: List[Dict[str, Any]] = []
    prompt_card = {
        "case_id": case_id,
        "sq_id": sq_id,
        "neutral_question": neutral_question,
        "decision_cutoff": decision_cutoff,
        "info_boundary": info_boundary,
        "isolation_rule": "ONLY use files inside view_manifest.json. Never inspect future versions, peer methods, or retrospective notes.",
    }
    card_path = safe_subpath(root, "question_card.json")
    write_json(card_path, prompt_card)
    staged.append({"rel": "question_card.json", "sha256": sha256_file(card_path), "bytes": card_path.stat().st_size})

    for src, rel_dst in file_mounts:
        item = _stage_file(src, root, rel_dst, allow_retrospective=False)
        if rel_dst.endswith(".jsonl"):
            _check_jsonl_file_within_cutoff(safe_subpath(root, item["rel"]), cutoff_dt, item["rel"])
        staged.append(item)
    for src_d, rel_prefix in dir_mounts:
        items = _stage_tree(src_d, root, rel_prefix, allow_retrospective=False)
        for item in items:
            if item["rel"].endswith(".jsonl"):
                _check_jsonl_file_within_cutoff(safe_subpath(root, item["rel"]), cutoff_dt, item["rel"])
        staged.extend(items)
    for rel_dst, payload in sorted((json_payloads or {}).items()):
        require(not _FORBIDDEN_BLIND_PATH_RE.search(rel_dst), f"forbidden payload path: {rel_dst}")
        _check_events_within_cutoff(payload, cutoff_dt, rel_dst)
        dst_p = safe_subpath(root, rel_dst)
        write_json(dst_p, payload)
        staged.append({"rel": rel_dst, "sha256": sha256_file(dst_p), "bytes": dst_p.stat().st_size})

    manifest = {
        "schema": VIEW_MANIFEST_SCHEMA,
        "stage": "ex_ante",
        "case_id": case_id,
        "sq_id": sq_id,
        "decision_cutoff": decision_cutoff,
        "created_at": _utc_now(),
        "visible_files_count": len(staged),
        "visible_files": sorted(staged, key=lambda x: x["rel"]),
        "excluded_from_view": list(
            excluded_notes
            or ["post-cutoff versions", "dynamic BAE", "retrospective reviews", "peer methods", "self_eval/"]
        ),
    }
    write_json(root / "view_manifest.json", manifest)
    return manifest


def lock_ex_ante_record(
    ex_ante_path: Path,
    *,
    view_manifest_path: Path,
    lock_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verify structural Ex-Ante integrity, ref existence, and observability guards; lock SHA-256."""
    p = Path(ex_ante_path)
    check_no_symlink_target(p)
    vman = read_json(Path(view_manifest_path))
    require(vman.get("stage") == "ex_ante", "view_manifest must have stage='ex_ante'")
    visible_rels = {f["rel"] for f in (vman.get("visible_files") or []) if isinstance(f, dict) and f.get("rel")}

    doc = read_json(p)
    require(isinstance(doc, dict), "ex_ante record must be a JSON object")
    require(doc.get("sq_id") == vman.get("sq_id"), f"sq_id mismatch with view_manifest: {doc.get('sq_id')!r}")
    if doc.get("case_id") is not None:
        require(doc.get("case_id") == vman.get("case_id"), "case_id mismatch with view_manifest")
    if doc.get("decision_cutoff") is not None:
        require(
            parse_iso_utc(str(doc["decision_cutoff"])) == parse_iso_utc(str(vman["decision_cutoff"])),
            "decision_cutoff mismatch with view_manifest",
        )

    app = doc.get("applicability")
    require(isinstance(app, dict), "applicability object required")
    require(isinstance(app.get("applies_to_task"), bool), "applicability.applies_to_task must be bool")
    trace_obs = app.get("trace_observability")
    res_mode = app.get("resolution_mode")
    require(trace_obs in ALLOWED_TRACE_OBSERVABILITY, f"invalid trace_observability: {trace_obs!r}")
    require(res_mode in ALLOWED_RESOLUTION_MODES, f"invalid resolution_mode: {res_mode!r}")

    decisions = doc.get("decisions")
    require(isinstance(decisions, list), "decisions must be a list")
    if app["applies_to_task"] and res_mode in ("direct_decision", "omitted"):
        require(len(decisions) >= 1, f"resolution_mode={res_mode!r} requires at least one decisions entry")

    for idx, dec in enumerate(decisions):
        lbl = f"decisions[{idx}]"
        require(isinstance(dec, dict), f"{lbl} must be an object")
        require(isinstance(dec.get("decision_id"), str) and dec["decision_id"].strip(), f"{lbl}.decision_id required")
        require(isinstance(dec.get("action_summary"), str) and dec["action_summary"].strip(), f"{lbl}.action_summary required")
        checks = dec.get("cross_edge_checks")
        require(isinstance(checks, dict), f"{lbl}.cross_edge_checks object required")
        for ck in ("question_retention", "quantity_alignment"):
            val = checks.get(ck)
            require(
                val in ALLOWED_CROSS_EDGE_BOOL,
                f"{lbl}.cross_edge_checks.{ck} must be in {ALLOWED_CROSS_EDGE_BOOL}, got {val!r}",
            )
        vd_val = checks.get("verification_discriminability")
        require(
            vd_val in ALLOWED_VERIFY_DISCRIMINABILITY,
            f"{lbl}.cross_edge_checks.verification_discriminability must be in {ALLOWED_VERIFY_DISCRIMINABILITY}, got {vd_val!r}",
        )

        j = dec.get("ex_ante_judgment")
        require(j in ALLOWED_EX_ANTE_JUDGMENTS, f"{lbl}.ex_ante_judgment {j!r} not in {ALLOWED_EX_ANTE_JUDGMENTS}")
        basis_scope = dec.get("judgment_basis_scope")
        require(
            basis_scope in ALLOWED_BASIS_SCOPES,
            f"{lbl}.judgment_basis_scope must be in {ALLOWED_BASIS_SCOPES}, got {basis_scope!r}",
        )
        note = dec.get("rationale") if dec.get("rationale") is not None else dec.get("reason")
        require(isinstance(note, str) and note.strip(), f"{lbl} requires non-empty rationale")

        # Pure engineering & observability boundary guards:
        if not app["applies_to_task"]:
            require(j == "N/A", f"{lbl}: applies_to_task=False forbids non-N/A judgment {j!r}")
        if trace_obs == "none":
            require(
                basis_scope != "artifact_and_trace",
                f"{lbl}: trace_observability='none' forbids judgment_basis_scope='artifact_and_trace'",
            )
        if basis_scope == "unobservable_deliberation":
            require(j == "U", f"{lbl}: judgment_basis_scope='unobservable_deliberation' requires ex_ante_judgment='U'")
        refs = dec.get("refs")
        if j not in ("U", "N/A"):
            require(isinstance(refs, list) and len(refs) >= 1, f"{lbl}: substantive judgment requires non-empty refs")
            _validate_refs_in_manifest(refs, visible_rels, lbl)
        elif isinstance(refs, list) and refs:
            _validate_refs_in_manifest(refs, visible_rels, lbl)

    require(_non_empty_text_or_list(doc.get("falsifiable_by")), "falsifiable_by required (non-empty string or list)")

    digest = sha256_file(p)
    os.chmod(p, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)

    lpath = Path(lock_path) if lock_path is not None else p.with_name("ex_ante.lock.json")
    lock_doc = {
        "schema": EX_ANTE_LOCK_SCHEMA,
        "case_id": vman["case_id"],
        "sq_id": vman["sq_id"],
        "decision_cutoff": vman["decision_cutoff"],
        "view_manifest_sha256": sha256_file(Path(view_manifest_path)),
        "ex_ante_file": p.name,
        "ex_ante_sha256": digest,
        "canonical_sha256": canonical_json_sha256(doc),
        "locked_at": _utc_now(),
    }
    write_json(lpath, lock_doc)
    os.chmod(lpath, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return lock_doc


def build_ex_post_view(
    out_dir: Path,
    *,
    case_id: str,
    sq_id: str,
    ex_ante_path: Path,
    ex_ante_lock_path: Path,
    file_mounts: Iterable[Tuple[Path, str]] = (),
    dir_mounts: Iterable[Tuple[Path, str]] = (),
    json_payloads: Optional[Dict[str, Any]] = None,
    investigation_budget: Optional[Dict[str, Any]] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Build `03_ex_post_view/<sq_id>/` verifying exact case_id, sq_id, and Ex-Ante SHA-256 lock."""
    ea_p = Path(ex_ante_path)
    lk_p = Path(ex_ante_lock_path)
    lock_doc = read_json(lk_p)
    require(lock_doc.get("schema") == EX_ANTE_LOCK_SCHEMA, f"invalid ex_ante lock schema: {lock_doc.get('schema')!r}")
    require(lock_doc.get("case_id") == case_id, f"cross-case lock reuse rejected: {lock_doc.get('case_id')!r} != {case_id!r}")
    require(lock_doc.get("sq_id") == sq_id, f"cross-SQ lock reuse rejected: {lock_doc.get('sq_id')!r} != {sq_id!r}")
    require(is_valid_sha256(lock_doc.get("ex_ante_sha256")), "invalid lock sha256")
    require(sha256_file(ea_p) == lock_doc["ex_ante_sha256"], "Ex-Ante file tampered before Ex-Post stage!")

    root = Path(out_dir)
    _prepare_view_dir(root, force=force)
    (root / "scratch_scripts").mkdir(exist_ok=True)

    staged: List[Dict[str, Any]] = []
    staged.append(_stage_file(ea_p, root, "locked_ex_ante.json", allow_retrospective=True))
    os.chmod(root / "locked_ex_ante.json", stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    staged.append(_stage_file(lk_p, root, "locked_ex_ante.lock.json", allow_retrospective=True))

    for src, rel_dst in file_mounts:
        staged.append(_stage_file(src, root, rel_dst, allow_retrospective=False))
    for src_d, rel_prefix in dir_mounts:
        staged.extend(_stage_tree(src_d, root, rel_prefix, allow_retrospective=False))
    for rel_dst, payload in sorted((json_payloads or {}).items()):
        dst_p = safe_subpath(root, rel_dst)
        write_json(dst_p, payload)
        staged.append({"rel": rel_dst, "sha256": sha256_file(dst_p), "bytes": dst_p.stat().st_size})

    manifest = {
        "schema": VIEW_MANIFEST_SCHEMA,
        "stage": "ex_post",
        "case_id": case_id,
        "sq_id": sq_id,
        "decision_cutoff": lock_doc["decision_cutoff"],
        "locked_ex_ante_sha256": lock_doc["ex_ante_sha256"],
        "investigation_budget": investigation_budget
        or {"max_external_queries": 5, "max_verification_scripts": 3, "respect_info_boundary_cutoff": True},
        "created_at": _utc_now(),
        "visible_files_count": len(staged),
        "visible_files": sorted(staged, key=lambda x: x["rel"]),
    }
    write_json(root / "view_manifest.json", manifest)
    return manifest


def verify_ex_post_record(
    ex_post_path: Path,
    *,
    ex_ante_path: Path,
    ex_ante_lock_path: Path,
    view_manifest_path: Optional[Path] = None,
    scripts_dir: Optional[Path] = None,
    allow_external_countercheck: bool = False,
) -> Dict[str, Any]:
    """Verify Ex-Ante immutability, R11 scope discipline, ref existence, and script SHA-256 hashes."""
    errors: List[str] = []
    lock_doc = read_json(Path(ex_ante_lock_path))
    actual_ea_sha = sha256_file(Path(ex_ante_path))
    if actual_ea_sha != lock_doc.get("ex_ante_sha256"):
        errors.append("ex_ante_tampered_after_lock")

    doc = read_json(Path(ex_post_path))
    if not isinstance(doc, dict):
        return {"ok": False, "errors": ["ex_post must be a JSON object"]}

    if doc.get("sq_id") != lock_doc.get("sq_id"):
        errors.append("sq_id_mismatch_with_ex_ante")
    if doc.get("case_id") is not None and doc.get("case_id") != lock_doc.get("case_id"):
        errors.append("case_id_mismatch_with_ex_ante")

    recorded_ea_sha = doc.get("ex_ante_sha256") or (
        doc.get("ex_ante_lock").get("ex_ante_sha256") if isinstance(doc.get("ex_ante_lock"), dict) else None
    )
    if recorded_ea_sha != lock_doc.get("ex_ante_sha256"):
        errors.append("ex_ante_sha256_binding_mismatch")

    scope = doc.get("scope")
    if scope not in ALLOWED_SCOPES:
        errors.append(f"invalid scope: {scope!r} (allowed {ALLOWED_SCOPES})")

    # Information layer lightweight audit presence
    info_aud = doc.get("information_audit")
    if not isinstance(info_aud, dict):
        errors.append("information_audit object required")
    elif info_aud.get("conflict_handling") is not None and info_aud.get("conflict_handling") not in ALLOWED_CONFLICT_HANDLING:
        errors.append(
            f"information_audit.conflict_handling invalid: {info_aud.get('conflict_handling')!r} "
            f"(allowed {ALLOWED_CONFLICT_HANDLING})"
        )

    # Longitudinal triplet presence & strict enum discipline (no squashed net scalar!)
    long_eff = doc.get("longitudinal_effect")
    if not isinstance(long_eff, dict) or not isinstance(long_eff.get("applies"), bool):
        errors.append("longitudinal_effect object with boolean 'applies' required")
    elif long_eff["applies"]:
        enum_checks = (
            ("epistemic_gain", ALLOWED_EP_GAIN),
            ("collateral_shift", ALLOWED_COLLATERAL_SHIFT),
            ("knowledge_retention", ALLOWED_KNOWLEDGE_RETENTION),
        )
        for k, allowed in enum_checks:
            val = long_eff.get(k)
            if val not in allowed:
                errors.append(f"longitudinal_effect.{k} invalid: {val!r} (allowed {allowed})")

    visible_rels: Optional[Set[str]] = None
    if view_manifest_path is not None:
        vman = read_json(Path(view_manifest_path))
        visible_rels = {f["rel"] for f in (vman.get("visible_files") or []) if isinstance(f, dict) and f.get("rel")}

    claims = doc.get("claim_alignments")
    if not isinstance(claims, list) or not claims:
        errors.append("claim_alignments must be a non-empty list")
    else:
        for idx, c in enumerate(claims):
            if not isinstance(c, dict):
                errors.append(f"claim_alignments[{idx}] must be object")
                continue
            st = c.get("state")
            if st not in ALLOWED_CLAIM_STATES:
                errors.append(f"claim_alignments[{idx}].state invalid: {st!r}")
            elif scope in ("single_run", "temporal") and not allow_external_countercheck and st in R11_POOLING_ONLY_STATES:
                errors.append(
                    f"R11 violation at claim_alignments[{idx}]: {scope} without external countercheck "
                    f"forbids {st!r} (must use 'bounded_uncalibrated')"
                )
            ckind = c.get("claim_kind")
            if ckind not in ALLOWED_CLAIM_KINDS:
                errors.append(
                    f"claim_alignments[{idx}].claim_kind invalid: {ckind!r} (allowed {ALLOWED_CLAIM_KINDS})"
                )
            if not str(c.get("rationale") or "").strip():
                errors.append(f"claim_alignments[{idx}].rationale required")
            refs = c.get("refs")
            if visible_rels is not None and isinstance(refs, list):
                for r in refs:
                    rp = _extract_ref_path(str(r))
                    if rp.startswith("scripts/") or rp.startswith("scratch_scripts/"):
                        continue
                    matched = rp in visible_rels or any(v.startswith(rp.rstrip("/") + "/") for v in visible_rels)
                    if not matched:
                        errors.append(f"claim_alignments[{idx}]: cited ref not found in ex_post view_manifest: {r!r}")

    for sc_entry in doc.get("verification_scripts") or []:
        if not isinstance(sc_entry, dict):
            errors.append("verification_scripts entries must be objects")
            continue
        fname = (
            sc_entry.get("file")
            or sc_entry.get("filename")
            or sc_entry.get("script")
            or sc_entry.get("path")
            or sc_entry.get("rel_path")
        )
        if scripts_dir is not None and fname:
            sp = safe_subpath(scripts_dir, Path(str(fname)).name)
            if not sp.is_file():
                errors.append(f"missing verification script: {fname}")
            elif sha256_file(sp) != sc_entry.get("sha256"):
                errors.append(f"verification script sha256 mismatch: {fname}")

    return {
        "ok": len(errors) == 0,
        "case_id": lock_doc.get("case_id"),
        "sq_id": doc.get("sq_id"),
        "ex_ante_sha256": actual_ea_sha,
        "errors": errors,
    }
