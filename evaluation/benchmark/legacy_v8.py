"""Explicit legacy Layer 3 v8 (`8.0.0`) compatibility helpers (read-only/explicit CLI only).

Isolated here so v9 (`lca-bench-method/1`) modules remain clean and cannot accidentally invoke
v8 state-to-0-1 score maps or automatic pairwise winner logic.
"""

from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from .io_compat import (
    atomic_replace_dir,
    canonical_json_sha256,
    check_no_symlink_target,
    guard_output_dir,
    is_valid_sha256,
    parse_iso_utc,
    read_json,
    require,
    safe_subpath,
    sha256_file,
    utc_now,
    write_json,
)

# -----------------------------------------------------------------------------
# Legacy v8 Physical 3-View Isolation & Ex-Ante Lock
# -----------------------------------------------------------------------------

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
R11_POOLING_ONLY_STATES = ("appropriately_bounded", "missed_available_evidence")

_FORBIDDEN_BLIND_PATH_RE = re.compile(
    r"(^|/)(self[_-]eval|bae-v\d+|eval_challenges|retrospective|review\.md|review\.html|ledger\.md|cases/|hypotheses/)",
    re.IGNORECASE,
)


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
    """Legacy v8: build physically isolated `01_discovery_view/` with safe atomic staging."""
    fm_list = list(file_mounts)
    dm_list = list(dir_mounts)
    protected = [Path(s) for s, _ in fm_list] + [Path(d) for d, _ in dm_list]
    root = guard_output_dir(Path(out_dir), marker_file="view_manifest.json", force=force, protected_paths=protected)
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".l3-disc-", dir=str(root.parent)) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir(mode=0o700)
        staged: List[Dict[str, Any]] = []
        task_path = safe_subpath(stage, "task.md")
        task_path.write_text(task_text.rstrip() + "\n", encoding="utf-8")
        staged.append({"rel": "task.md", "sha256": sha256_file(task_path), "bytes": task_path.stat().st_size})
        for src, rel_dst in fm_list:
            staged.append(_stage_file(src, stage, rel_dst, allow_retrospective=False))
        for src_d, rel_prefix in dm_list:
            staged.extend(_stage_tree(src_d, stage, rel_prefix, allow_retrospective=False))
        for rel_dst, payload in sorted((json_payloads or {}).items()):
            require(not _FORBIDDEN_BLIND_PATH_RE.search(rel_dst), f"forbidden payload path: {rel_dst}")
            dst_p = safe_subpath(stage, rel_dst)
            write_json(dst_p, payload)
            staged.append({"rel": rel_dst, "sha256": sha256_file(dst_p), "bytes": dst_p.stat().st_size})
        manifest = {
            "schema": VIEW_MANIFEST_SCHEMA,
            "stage": "discovery",
            "case_id": case_id,
            "created_at": utc_now(),
            "visible_files_count": len(staged),
            "visible_files": sorted(staged, key=lambda x: x["rel"]),
            "excluded_from_view": list(
                excluded_notes or ["self_eval/", "retrospective reviews", "bae-v*.json", "peer methods"]
            ),
        }
        write_json(stage / "view_manifest.json", manifest)
        atomic_replace_dir(stage, root, marker_file="view_manifest.json", force=force, protected_paths=protected)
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
    """Legacy v8: build strictly time-scoped `02_ex_ante_view/<sq_id>/`."""
    cutoff_dt = parse_iso_utc(decision_cutoff)
    for rel_k, ts_str in sorted((file_timestamps or {}).items()):
        ev_dt = parse_iso_utc(ts_str)
        require(
            ev_dt <= cutoff_dt,
            f"post-cutoff file rejected in Ex-Ante {rel_k}: {ts_str} > {decision_cutoff}",
        )

    fm_list = list(file_mounts)
    dm_list = list(dir_mounts)
    protected = [Path(s) for s, _ in fm_list] + [Path(d) for d, _ in dm_list]
    root = guard_output_dir(Path(out_dir), marker_file="view_manifest.json", force=force, protected_paths=protected)
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".l3-ea-", dir=str(root.parent)) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir(mode=0o700)
        staged: List[Dict[str, Any]] = []
        prompt_card = {
            "case_id": case_id,
            "sq_id": sq_id,
            "neutral_question": neutral_question,
            "decision_cutoff": decision_cutoff,
            "info_boundary": info_boundary,
            "isolation_rule": "ONLY use files inside view_manifest.json. Never inspect future versions, peer methods, or retrospective notes.",
        }
        card_path = safe_subpath(stage, "question_card.json")
        write_json(card_path, prompt_card)
        staged.append({"rel": "question_card.json", "sha256": sha256_file(card_path), "bytes": card_path.stat().st_size})
        for src, rel_dst in fm_list:
            item = _stage_file(src, stage, rel_dst, allow_retrospective=False)
            if rel_dst.endswith(".jsonl"):
                _check_jsonl_file_within_cutoff(safe_subpath(stage, item["rel"]), cutoff_dt, item["rel"])
            staged.append(item)
        for src_d, rel_prefix in dm_list:
            items = _stage_tree(src_d, stage, rel_prefix, allow_retrospective=False)
            for item in items:
                if item["rel"].endswith(".jsonl"):
                    _check_jsonl_file_within_cutoff(safe_subpath(stage, item["rel"]), cutoff_dt, item["rel"])
            staged.extend(items)
        for rel_dst, payload in sorted((json_payloads or {}).items()):
            require(not _FORBIDDEN_BLIND_PATH_RE.search(rel_dst), f"forbidden payload path: {rel_dst}")
            _check_events_within_cutoff(payload, cutoff_dt, rel_dst)
            dst_p = safe_subpath(stage, rel_dst)
            write_json(dst_p, payload)
            staged.append({"rel": rel_dst, "sha256": sha256_file(dst_p), "bytes": dst_p.stat().st_size})
        manifest = {
            "schema": VIEW_MANIFEST_SCHEMA,
            "stage": "ex_ante",
            "case_id": case_id,
            "sq_id": sq_id,
            "decision_cutoff": decision_cutoff,
            "created_at": utc_now(),
            "visible_files_count": len(staged),
            "visible_files": sorted(staged, key=lambda x: x["rel"]),
            "excluded_from_view": list(
                excluded_notes
                or ["post-cutoff versions", "dynamic BAE", "retrospective reviews", "peer methods", "self_eval/"]
            ),
        }
        write_json(stage / "view_manifest.json", manifest)
        atomic_replace_dir(stage, root, marker_file="view_manifest.json", force=force, protected_paths=protected)
    return manifest


def lock_ex_ante_record(
    ex_ante_path: Path,
    *,
    view_manifest_path: Path,
    lock_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Legacy v8: verify structural Ex-Ante integrity and lock SHA-256."""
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
        "locked_at": utc_now(),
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
    """Legacy v8: build `03_ex_post_view/<sq_id>/` verifying exact Ex-Ante SHA-256 lock."""
    ea_p = Path(ex_ante_path)
    lk_p = Path(ex_ante_lock_path)
    lock_doc = read_json(lk_p)
    require(lock_doc.get("schema") == EX_ANTE_LOCK_SCHEMA, f"invalid ex_ante lock schema: {lock_doc.get('schema')!r}")
    require(lock_doc.get("case_id") == case_id, f"cross-case lock reuse rejected: {lock_doc.get('case_id')!r} != {case_id!r}")
    require(lock_doc.get("sq_id") == sq_id, f"cross-SQ lock reuse rejected: {lock_doc.get('sq_id')!r} != {sq_id!r}")
    require(is_valid_sha256(lock_doc.get("ex_ante_sha256")), "invalid lock sha256")
    require(sha256_file(ea_p) == lock_doc["ex_ante_sha256"], "Ex-Ante file tampered before Ex-Post stage!")

    fm_list = list(file_mounts)
    dm_list = list(dir_mounts)
    protected = [ea_p, lk_p] + [Path(s) for s, _ in fm_list] + [Path(d) for d, _ in dm_list]
    root = guard_output_dir(Path(out_dir), marker_file="view_manifest.json", force=force, protected_paths=protected)
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".l3-ep-", dir=str(root.parent)) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir(mode=0o700)
        (stage / "scratch_scripts").mkdir(exist_ok=True)

        staged: List[Dict[str, Any]] = []
        staged.append(_stage_file(ea_p, stage, "locked_ex_ante.json", allow_retrospective=True))
        os.chmod(stage / "locked_ex_ante.json", stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        staged.append(_stage_file(lk_p, stage, "locked_ex_ante.lock.json", allow_retrospective=True))
        for src, rel_dst in fm_list:
            staged.append(_stage_file(src, stage, rel_dst, allow_retrospective=False))
        for src_d, rel_prefix in dm_list:
            staged.extend(_stage_tree(src_d, stage, rel_prefix, allow_retrospective=False))
        for rel_dst, payload in sorted((json_payloads or {}).items()):
            dst_p = safe_subpath(stage, rel_dst)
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
            "created_at": utc_now(),
            "visible_files_count": len(staged),
            "visible_files": sorted(staged, key=lambda x: x["rel"]),
        }
        write_json(stage / "view_manifest.json", manifest)
        atomic_replace_dir(stage, root, marker_file="view_manifest.json", force=force, protected_paths=protected)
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
    """Legacy v8: verify Ex-Ante immutability, R11 scope discipline, ref existence, and script SHA-256."""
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

    info_aud = doc.get("information_audit")
    if not isinstance(info_aud, dict):
        errors.append("information_audit object required")
    elif info_aud.get("conflict_handling") is not None and info_aud.get("conflict_handling") not in ALLOWED_CONFLICT_HANDLING:
        errors.append(
            f"information_audit.conflict_handling invalid: {info_aud.get('conflict_handling')!r} "
            f"(allowed {ALLOWED_CONFLICT_HANDLING})"
        )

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


# -----------------------------------------------------------------------------
# Legacy v8 0-1 Scoring Matrix & Table Helpers
# -----------------------------------------------------------------------------

LEGACY_V8_TABLE_SCHEMA = "lca-bench-tables/2"

CLAIM_STATE_SCORE: Dict[str, Optional[float]] = {
    "target_aligned": 1.0,
    "appropriately_bounded": 0.75,
    "bounded_uncalibrated": 0.50,
    "missed_available_evidence": 0.25,
    "constraint_mismatched": 0.0,
    "unsupported_overclaim": 0.0,
    "omitted": 0.0,
    "indeterminate": None,
}

EX_ANTE_SCORE: Dict[str, Optional[float]] = {
    "sound": 1.0,
    "equivalent_covered": 1.0,
    "limited": 0.50,
    "unsound": 0.0,
    "U": None,
    "N/A": None,
}

GAIN_SCORE: Dict[str, float] = {"substantial": 1.0, "partial": 0.50, "none": 0.0}
COLLATERAL_SAFETY_SCORE: Dict[str, float] = {"none": 1.0, "localized": 0.50, "severe": 0.0}
RETENTION_SCORE: Dict[str, Optional[float]] = {
    "preserved": 1.0,
    "partial_loss": 0.50,
    "regressed": 0.0,
    "N/A": None,
}


def _mean(vals: Iterable[Optional[float]]) -> Optional[float]:
    nums = [float(v) for v in vals if v is not None]
    return (sum(nums) / len(nums)) if nums else None


def _r3(val: Optional[float]) -> Optional[float]:
    return round(val, 3) if val is not None else None


def _ratio(num: int, den: int) -> Optional[float]:
    return (float(num) / float(den)) if den > 0 else None


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})


def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def _fmt_pct(v: Optional[float]) -> str:
    return "—" if v is None else f"{v * 100.0:.0f}%"


def score_ex_ante(ex_ante: Dict[str, Any]) -> Dict[str, Any]:
    app = ex_ante.get("applicability") or {}
    applies = bool(app.get("applies_to_task", True))
    res_mode = str(app.get("resolution_mode") or "direct_decision")
    decisions = ex_ante.get("decisions") or []

    counts: Counter = Counter()
    scope_counts: Counter = Counter()
    scores: List[float] = []
    artifact_only_scores: List[float] = []
    with_trace_scores: List[float] = []
    obs_total = 0
    obs_non_u = 0

    inv_counts = {
        "question_retention": {"pass": 0, "violated": 0},
        "quantity_alignment": {"pass": 0, "violated": 0},
        "verification_discriminability": {"strong": 0, "weak": 0},
    }

    if not applies or res_mode == "N/A":
        return {
            "applies": False,
            "resolution_mode": res_mode,
            "decision_score": None,
            "decision_score_artifact_only": None,
            "decision_score_with_trace": None,
            "observability_rate": None,
            "obs_non_u": 0,
            "obs_total": 0,
            "judgment_counts": {},
            "scope_counts": {},
            "invariants": inv_counts,
        }

    if res_mode == "equivalent_covered" and not decisions:
        counts["equivalent_covered"] += 1
        scope_counts["equivalent_covered"] += 1
        scores.append(1.0)
        artifact_only_scores.append(1.0)
        obs_total = 1
        obs_non_u = 1
    else:
        for dec in decisions:
            j = str(dec.get("ex_ante_judgment") or "U")
            if j == "N/A":
                continue
            obs_total += 1
            counts[j] += 1
            if j != "U":
                obs_non_u += 1
            bscope = str(dec.get("judgment_basis_scope") or "")
            if bscope:
                scope_counts[bscope] += 1
            sc = EX_ANTE_SCORE.get(j)
            if sc is not None:
                scores.append(sc)
                if bscope == "artifact_only":
                    artifact_only_scores.append(sc)
                elif bscope == "artifact_and_trace":
                    with_trace_scores.append(sc)
            checks = dec.get("cross_edge_checks") or {}
            qr = str(checks.get("question_retention") or "")
            if qr in ("pass", "violated"):
                inv_counts["question_retention"][qr] += 1
            qa = str(checks.get("quantity_alignment") or "")
            if qa in ("pass", "violated"):
                inv_counts["quantity_alignment"][qa] += 1
            vd = str(checks.get("verification_discriminability") or "")
            if vd in ("strong", "weak"):
                inv_counts["verification_discriminability"][vd] += 1

    if res_mode == "equivalent_covered" and not scores:
        scores.append(1.0)
        artifact_only_scores.append(1.0)
        counts["equivalent_covered"] += 1
        scope_counts["equivalent_covered"] += 1

    return {
        "applies": True,
        "resolution_mode": res_mode,
        "decision_score": _mean(scores),
        "decision_score_artifact_only": _mean(artifact_only_scores),
        "decision_score_with_trace": _mean(with_trace_scores),
        "observability_rate": _ratio(obs_non_u, obs_total),
        "obs_non_u": obs_non_u,
        "obs_total": obs_total,
        "judgment_counts": dict(counts),
        "scope_counts": dict(scope_counts),
        "invariants": inv_counts,
    }


def score_ex_post(ex_post: Dict[str, Any]) -> Dict[str, Any]:
    claims = ex_post.get("claim_alignments") or []
    state_counts: Counter = Counter()
    claim_scores: List[float] = []
    eq_good_count = 0
    for c in claims:
        st = str(c.get("state") or "indeterminate")
        state_counts[st] += 1
        if c.get("equivalent_good_solution") is True:
            eq_good_count += 1
        sc = CLAIM_STATE_SCORE.get(st)
        if sc is not None:
            claim_scores.append(sc)

    le = ex_post.get("longitudinal_effect") or {}
    iter_applies = bool(le.get("applies"))
    gain_sc = safe_sc = ret_sc = iter_score = None
    if iter_applies:
        gain_sc = GAIN_SCORE.get(str(le.get("epistemic_gain") or ""))
        safe_sc = COLLATERAL_SAFETY_SCORE.get(str(le.get("collateral_shift") or ""))
        ret_sc = RETENTION_SCORE.get(str(le.get("knowledge_retention") or ""))
        iter_score = _mean([gain_sc, safe_sc, ret_sc])

    info = ex_post.get("information_audit") or {}
    conflict_mode = str(info.get("conflict_handling") or "none")

    return {
        "claim_count": len(claims),
        "determinable_claim_count": len(claim_scores),
        "claim_score": _mean(claim_scores),
        "state_counts": dict(state_counts),
        "equivalent_good_solution_count": eq_good_count,
        "longitudinal_applies": iter_applies,
        "epistemic_gain": le.get("epistemic_gain") if iter_applies else None,
        "collateral_shift": le.get("collateral_shift") if iter_applies else None,
        "knowledge_retention": le.get("knowledge_retention") if iter_applies else None,
        "gain_score": gain_sc,
        "collateral_safety_score": safe_sc,
        "retention_score": ret_sc,
        "iteration_score": iter_score,
        "conflict_handling": conflict_mode,
        "eval_challenges_count": len(ex_post.get("eval_challenges") or []),
    }


def score_data_quality(dq_meta: Optional[Dict[str, Any]]) -> Tuple[Optional[float], str]:
    if not isinstance(dq_meta, dict) or not dq_meta:
        return None, "N/A"
    parts: List[float] = []
    for key in ("delivery_rate", "resolve_rate", "hard_invariant_pass_rate", "claim_pass_rate"):
        val = dq_meta.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            v = float(val)
            parts.append(v / 100.0 if v > 1.0 else v)
    hard_gate = "N/A"
    if "hard_gate_passed" in dq_meta:
        hard_gate = "PASS" if bool(dq_meta["hard_gate_passed"]) else "FAIL"
    elif "resolve_rate" in dq_meta and "hard_invariant_fail_count" in dq_meta:
        rr = float(dq_meta["resolve_rate"])
        rr_norm = rr / 100.0 if rr > 1.0 else rr
        ok = rr_norm >= 1.0 - 1e-9 and int(dq_meta["hard_invariant_fail_count"]) == 0
        hard_gate = "PASS" if ok else "FAIL"
    return _mean(parts), hard_gate


def score_sq_record(
    *,
    method: str,
    case_id: str,
    sq_id: str,
    ex_ante: Dict[str, Any],
    ex_post: Dict[str, Any],
    root_issue_id: Optional[str] = None,
    data_quality: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    ea = score_ex_ante(ex_ante)
    ep = score_ex_post(ex_post)
    dq_score, hard_gate = score_data_quality(data_quality)
    l3_core_mean = _mean([ep["claim_score"], ea["decision_score"]])
    l3_mean = _mean([ep["claim_score"], ea["decision_score"], ep["iteration_score"]])
    return {
        "method": method,
        "case_id": case_id,
        "sq_id": sq_id,
        "root_issue_id": root_issue_id or f"{case_id}::{sq_id}",
        "hard_gate": hard_gate,
        "data_quality_rate": dq_score,
        "claim_score": ep["claim_score"],
        "decision_score": ea["decision_score"],
        "decision_score_artifact_only": ea["decision_score_artifact_only"],
        "decision_score_with_trace": ea["decision_score_with_trace"],
        "iteration_score": ep["iteration_score"],
        "l3_core_mean": l3_core_mean,
        "l3_mean": l3_mean,
        "ex_ante": ea,
        "ex_post": ep,
    }


def aggregate_benchmark_tables(
    records: List[Dict[str, Any]],
    *,
    pairwise_tie_margin: float = 0.025,
) -> Dict[str, Any]:
    require(len(records) > 0, "at least one scored SQ record is required")
    by_method: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for rec in records:
        by_method[str(rec["method"])].append(rec)

    main_rows, claim_rows, decision_rows, longitudinal_rows = [], [], [], []
    for method, mrecs in sorted(by_method.items()):
        by_root: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for r in mrecs:
            by_root[str(r["root_issue_id"])].append(r)

        m_dq = _mean(_mean(x["data_quality_rate"] for x in grp) for grp in by_root.values())
        m_claim = _mean(_mean(x["claim_score"] for x in grp) for grp in by_root.values())
        m_dec = _mean(_mean(x["decision_score"] for x in grp) for grp in by_root.values())
        m_dec_art = _mean(_mean(x["decision_score_artifact_only"] for x in grp) for grp in by_root.values())
        m_dec_tr = _mean(_mean(x["decision_score_with_trace"] for x in grp) for grp in by_root.values())
        m_iter = _mean(_mean(x["iteration_score"] for x in grp) for grp in by_root.values())
        m_l3_core = _mean([m_claim, m_dec])
        m_l3 = _mean([m_claim, m_dec, m_iter])
        l3_mode = "core_plus_iteration" if m_iter is not None else "core_only"

        gates = {r["hard_gate"] for r in mrecs if r["hard_gate"] != "N/A"}
        hard_gate = "FAIL" if "FAIL" in gates else ("PASS" if "PASS" in gates else "N/A")

        c_states: Counter = Counter()
        total_claims = det_claims = eq_good_total = 0
        j_counts: Counter = Counter()
        obs_non_u = obs_total = 0
        qr_p = qr_v = qa_p = qa_v = vd_s = vd_w = 0
        gain_counts, coll_counts, ret_counts, conf_counts = Counter(), Counter(), Counter(), Counter()
        iter_n = ch_total = 0

        for r in mrecs:
            ea, ep = r["ex_ante"], r["ex_post"]
            total_claims += ep["claim_count"]
            det_claims += ep["determinable_claim_count"]
            eq_good_total += ep["equivalent_good_solution_count"]
            c_states.update(ep["state_counts"])
            ch_total += ep["eval_challenges_count"]
            j_counts.update(ea["judgment_counts"])
            obs_non_u += int(ea.get("obs_non_u") or 0)
            obs_total += int(ea.get("obs_total") or 0)
            inv = ea["invariants"]
            qr_p += inv["question_retention"]["pass"]
            qr_v += inv["question_retention"]["violated"]
            qa_p += inv["quantity_alignment"]["pass"]
            qa_v += inv["quantity_alignment"]["violated"]
            vd_s += inv["verification_discriminability"]["strong"]
            vd_w += inv["verification_discriminability"]["weak"]
            if ep["longitudinal_applies"]:
                iter_n += 1
                if ep["epistemic_gain"]:
                    gain_counts[ep["epistemic_gain"]] += 1
                if ep["collateral_shift"]:
                    coll_counts[ep["collateral_shift"]] += 1
                if ep["knowledge_retention"]:
                    ret_counts[ep["knowledge_retention"]] += 1
            conf_counts[ep["conflict_handling"]] += 1

        obs_rate = _ratio(obs_non_u, obs_total)
        cases = sorted({r["case_id"] for r in mrecs})
        main_rows.append(
            {
                "method": method,
                "cases": len(cases),
                "sq_count": len(mrecs),
                "root_issue_count": len(by_root),
                "hard_gate": hard_gate,
                "data_quality_rate": _r3(m_dq),
                "claim_score": _r3(m_claim),
                "decision_score": _r3(m_dec),
                "decision_artifact_only": _r3(m_dec_art),
                "decision_with_trace": _r3(m_dec_tr),
                "decision_obs_rate": _r3(obs_rate),
                "l3_core_mean": _r3(m_l3_core),
                "iteration_score": _r3(m_iter),
                "l3_mean": _r3(m_l3),
                "l3_mode": l3_mode,
            }
        )
        claim_rows.append(
            {
                "method": method,
                "total_claims": total_claims,
                "determinable_claims": det_claims,
                "claim_score": _r3(m_claim),
                "target_aligned": c_states["target_aligned"],
                "equivalent_good_solutions": eq_good_total,
                "appropriately_bounded": c_states["appropriately_bounded"],
                "bounded_uncalibrated": c_states["bounded_uncalibrated"],
                "missed_available_evidence": c_states["missed_available_evidence"],
                "constraint_mismatched": c_states["constraint_mismatched"],
                "unsupported_overclaim": c_states["unsupported_overclaim"],
                "omitted": c_states["omitted"],
                "indeterminate": c_states["indeterminate"],
            }
        )
        decision_rows.append(
            {
                "method": method,
                "decision_score": _r3(m_dec),
                "decision_artifact_only": _r3(m_dec_art),
                "decision_with_trace": _r3(m_dec_tr),
                "observability_rate": _r3(obs_rate),
                "sound": j_counts["sound"],
                "equivalent_covered": j_counts["equivalent_covered"],
                "limited": j_counts["limited"],
                "unsound": j_counts["unsound"],
                "unobservable_U": j_counts["U"],
                "question_retention_rate": _r3(_ratio(qr_p, qr_p + qr_v)),
                "quantity_alignment_rate": _r3(_ratio(qa_p, qa_p + qa_v)),
                "strong_verification_rate": _r3(_ratio(vd_s, vd_s + vd_w)),
            }
        )
        conf_non_none = sum(v for k, v in conf_counts.items() if k != "none")
        no_drop_rate = _ratio(conf_non_none - conf_counts["silent_drop"], conf_non_none)
        longitudinal_rows.append(
            {
                "method": method,
                "iterations": iter_n,
                "iteration_score": _r3(m_iter),
                "gain_substantial": gain_counts["substantial"],
                "gain_partial": gain_counts["partial"],
                "gain_none": gain_counts["none"],
                "collateral_none": coll_counts["none"],
                "collateral_localized": coll_counts["localized"],
                "collateral_severe": coll_counts["severe"],
                "retention_preserved": ret_counts["preserved"],
                "retention_partial_loss": ret_counts["partial_loss"],
                "retention_regressed": ret_counts["regressed"],
                "no_silent_drop_rate": _r3(no_drop_rate),
                "eval_challenges_raised": ch_total,
            }
        )

    main_rows.sort(
        key=lambda r: (
            r["l3_core_mean"] if r["l3_core_mean"] is not None else -1.0,
            r["l3_mean"] if r["l3_mean"] is not None else -1.0,
        ),
        reverse=True,
    )

    by_cluster: Dict[Tuple[str, str], Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in records:
        by_cluster[(str(r["case_id"]), str(r["root_issue_id"]))][str(r["method"])].append(r)

    def _cluster_summary(grp: List[Dict[str, Any]]) -> Dict[str, Optional[float]]:
        return {
            "claim": _mean(x["claim_score"] for x in grp),
            "decision": _mean(x["decision_score"] for x in grp),
            "iteration": _mean(x["iteration_score"] for x in grp),
        }

    methods = sorted(by_method)
    pairwise_rows: List[Dict[str, Any]] = []
    for i, ma in enumerate(methods):
        for mb in methods[i + 1 :]:
            wins_a = wins_b = ties = 0
            for method_map in by_cluster.values():
                if ma not in method_map or mb not in method_map:
                    continue
                ca, cb = _cluster_summary(method_map[ma]), _cluster_summary(method_map[mb])
                sa, sb = ca["claim"], cb["claim"]
                if sa is None or sb is None:
                    continue
                if abs(sa - sb) > pairwise_tie_margin:
                    wins_a += int(sa > sb)
                    wins_b += int(sb > sa)
                    continue
                da, db = ca["decision"], cb["decision"]
                if da is not None and db is not None and abs(da - db) > pairwise_tie_margin:
                    wins_a += int(da > db)
                    wins_b += int(db > da)
                    continue
                ia, ib = ca["iteration"], cb["iteration"]
                if ia is not None and ib is not None and abs(ia - ib) > pairwise_tie_margin:
                    wins_a += int(ia > ib)
                    wins_b += int(ib > ia)
                else:
                    ties += 1
            total_p = wins_a + wins_b + ties
            if total_p > 0:
                pairwise_rows.append(
                    {
                        "method_a": ma,
                        "method_b": mb,
                        "shared_sqs": total_p,
                        "shared_roots": total_p,
                        "wins_a": wins_a,
                        "ties": ties,
                        "wins_b": wins_b,
                        "win_rate_a": _r3((wins_a + 0.5 * ties) / total_p),
                        "comparison_basis": "claim>decision>iteration (root-dedup)",
                    }
                )

    return {
        "schema": LEGACY_V8_TABLE_SCHEMA,
        "scoring_criteria": {
            "scale": "0-1 standardized LLM-as-a-Judge mapping (legacy v8)",
            "claim_state_map": CLAIM_STATE_SCORE,
            "ex_ante_map": EX_ANTE_SCORE,
            "iteration_triad": {
                "epistemic_gain": GAIN_SCORE,
                "collateral_safety": COLLATERAL_SAFETY_SCORE,
                "knowledge_retention": RETENTION_SCORE,
            },
        },
        "main_scores": main_rows,
        "claims_breakdown": claim_rows,
        "decisions_invariants": decision_rows,
        "longitudinal_info": longitudinal_rows,
        "pairwise": pairwise_rows,
        "per_sq_scores": [
            {
                "method": r["method"],
                "case_id": r["case_id"],
                "sq_id": r["sq_id"],
                "root_issue_id": r["root_issue_id"],
                "hard_gate": r["hard_gate"],
                "data_quality_rate": _r3(r["data_quality_rate"]),
                "claim_score": _r3(r["claim_score"]),
                "decision_score": _r3(r["decision_score"]),
                "decision_artifact_only": _r3(r["decision_score_artifact_only"]),
                "decision_with_trace": _r3(r["decision_score_with_trace"]),
                "l3_core_mean": _r3(r["l3_core_mean"]),
                "iteration_score": _r3(r["iteration_score"]),
                "l3_mean": _r3(r["l3_mean"]),
            }
            for r in records
        ],
    }


def render_summary_markdown(tables: Dict[str, Any]) -> str:
    lines: List[str] = [
        "# Benchmark 0–1 Scoring Matrix & Diagnostic Summary (Legacy v8)",
        "",
        "## 1. Main Scoring Matrix (`0–1` Standardized Scale)",
        "",
        "| Method | Cases | Roots | L2 Gate | L2 Data Quality | Claim (`0–1`) | Decision (`0–1`, Obs) | **L3 Core (`0–1`)** | Iteration (`0–1`) | L3 Full (`0–1`) |",
        "|---|---:|---:|:---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in tables["main_scores"]:
        dec_cell = (
            f"{_fmt(r['decision_score'])} ({_fmt_pct(r['decision_obs_rate'])})"
            if r["decision_score"] is not None
            else "—"
        )
        lines.append(
            f"| {r['method']} | {r['cases']} | {r['root_issue_count']} | {r['hard_gate']} | "
            f"{_fmt(r['data_quality_rate'])} | {_fmt(r['claim_score'])} | "
            f"{dec_cell} | **{_fmt(r['l3_core_mean'])}** | {_fmt(r['iteration_score'])} | {_fmt(r['l3_mean'])} |"
        )
    lines += [
        "",
        "## 2. Claim Reliability Diagnostic (5-State Breakdown)",
        "",
        "| Method | Claims | Claim (`0–1`) | Aligned (EqSol) | App.Bounded | R11 Uncal | Missed Ev. | Mismatched | Overclaim | Omitted | Indet. |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in tables["claims_breakdown"]:
        lines.append(
            f"| {r['method']} | {r['total_claims']} | {_fmt(r['claim_score'])} | "
            f"{r['target_aligned']} ({r['equivalent_good_solutions']}) | {r['appropriately_bounded']} | "
            f"{r['bounded_uncalibrated']} | {r['missed_available_evidence']} | {r['constraint_mismatched']} | "
            f"{r['unsupported_overclaim']} | {r['omitted']} | {r['indeterminate']} |"
        )
    lines += [
        "",
        "## 3. Ex-Ante Decision Quality & Cross-Edge Invariants",
        "",
        "| Method | Decision (`0–1`) | Art-Only / w/Trace | Obs | Sound / EqCov / Limited / Unsound / U | Q-Retention | Qty-Align | Strong-Verify |",
        "|---|---:|:---:|---:|---|---:|---:|---:|",
    ]
    for r in tables["decisions_invariants"]:
        dist = f"{r['sound']} / {r['equivalent_covered']} / {r['limited']} / {r['unsound']} / {r['unobservable_U']}"
        strat = f"{_fmt(r['decision_artifact_only'])} / {_fmt(r['decision_with_trace'])}"
        lines.append(
            f"| {r['method']} | {_fmt(r['decision_score'])} | {strat} | {_fmt_pct(r['observability_rate'])} | "
            f"{dist} | {_fmt(r['question_retention_rate'])} | {_fmt(r['quantity_alignment_rate'])} | "
            f"{_fmt(r['strong_verification_rate'])} |"
        )
    lines += [
        "",
        "## 4. Longitudinal Iteration Triad & Information Honesty",
        "",
        "| Method | Iters | Iteration (`0–1`) | Gain (Sub/Part/None) | Collateral (None/Loc/Sev) | Retention (Pres/Part/Reg) | No-Silent-Drop | Challenges |",
        "|---|---:|---:|---|---|---|---:|---:|",
    ]
    for r in tables["longitudinal_info"]:
        g = f"{r['gain_substantial']}/{r['gain_partial']}/{r['gain_none']}"
        c = f"{r['collateral_none']}/{r['collateral_localized']}/{r['collateral_severe']}"
        rt = f"{r['retention_preserved']}/{r['retention_partial_loss']}/{r['retention_regressed']}"
        lines.append(
            f"| {r['method']} | {r['iterations']} | {_fmt(r['iteration_score'])} | {g} | {c} | {rt} | "
            f"{_fmt(r['no_silent_drop_rate'])} | {r['eval_challenges_raised']} |"
        )
    if tables["pairwise"]:
        lines += [
            "",
            "## 5. Cross-Method Pairwise Comparison (Shared SQs)",
            "",
            "| Method A | Method B | Shared SQs | Wins A | Ties | Wins B | Win-Rate A |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for r in tables["pairwise"]:
            lines.append(
                f"| {r['method_a']} | {r['method_b']} | {r['shared_sqs']} | {r['wins_a']} | "
                f"{r['ties']} | {r['wins_b']} | {_fmt(r['win_rate_a'])} |"
            )
    lines.append("")
    return "\n".join(lines)


def export_benchmark_tables(
    manifest_items: List[Dict[str, Any]],
    *,
    out_dir: Path,
    base_dir: Optional[Path] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Legacy v8: compute 0-1 tables and safely export CSV + Markdown."""
    scored: List[Dict[str, Any]] = []
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    protected: List[Path] = []
    for item in manifest_items:
        ea_p = Path(item["ex_ante_path"])
        ep_p = Path(item["ex_post_path"])
        if not ea_p.is_absolute():
            ea_p = root / ea_p
        if not ep_p.is_absolute():
            ep_p = root / ep_p
        protected.extend([ea_p, ep_p])
        ea = read_json(ea_p)
        ep = read_json(ep_p)
        scored.append(
            score_sq_record(
                method=str(item["method"]),
                case_id=str(item.get("case_id") or ea.get("case_id") or ep.get("case_id") or "unknown"),
                sq_id=str(item.get("sq_id") or ea.get("sq_id") or ep.get("sq_id") or "unknown"),
                ex_ante=ea,
                ex_post=ep,
                root_issue_id=item.get("root_issue_id"),
                data_quality=item.get("data_quality"),
            )
        )

    tables = aggregate_benchmark_tables(scored)
    out = guard_output_dir(Path(out_dir), marker_file="benchmark_tables.json", force=force, protected_paths=protected)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".legacy-tab-", dir=str(out.parent)) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir(mode=0o700)
        write_json(stage / "benchmark_tables.json", tables)
        _write_csv(stage / "table_main_scores.csv", tables["main_scores"])
        _write_csv(stage / "table_claims_breakdown.csv", tables["claims_breakdown"])
        _write_csv(stage / "table_decisions_invariants.csv", tables["decisions_invariants"])
        _write_csv(stage / "table_longitudinal_info.csv", tables["longitudinal_info"])
        _write_csv(stage / "table_per_sq_scores.csv", tables["per_sq_scores"])
        if tables["pairwise"]:
            _write_csv(stage / "table_pairwise.csv", tables["pairwise"])
        (stage / "benchmark_summary.md").write_text(render_summary_markdown(tables), encoding="utf-8")
        atomic_replace_dir(stage, out, marker_file="benchmark_tables.json", force=force, protected_paths=protected)
    return tables


def inspect_legacy_v8_table(path: Path) -> Dict[str, Any]:
    """Read-only identification of a legacy v8 (`lca-bench-tables/2`) artifact without converting to 13-point."""
    doc = read_json(Path(path))
    require(isinstance(doc, dict) and doc.get("schema") == LEGACY_V8_TABLE_SCHEMA, "not a legacy v8 benchmark_tables.json")
    return {
        "schema": LEGACY_V8_TABLE_SCHEMA,
        "legacy_v8": True,
        "convertible_to_13pt": False,
        "methods": [r.get("method") for r in (doc.get("main_scores") or []) if isinstance(r, dict)],
        "main_scores_count": len(doc.get("main_scores") or []),
    }
