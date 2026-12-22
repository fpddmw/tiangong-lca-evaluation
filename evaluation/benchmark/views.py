"""Physical 3-view isolation, Ex-Ante SHA-256 locking, and minimal score-grid hygiene.

Enforces anti-hindsight separation at the filesystem boundary without turning Python
into a brittle scientific-verdict state machine:
  1. `01_discovery_view/` : commission + target delivery/facts; blocks retrospective notes/BAE/self_eval.
  2. `02_ex_ante_view/`   : neutral SQ + universal discrete rubric + cutoff-t materials/trace slice only.
  3. `ex_ante.lock.json`  : SHA-256 locks ex_ante.json + sets read-only mode before Ex-Post starts.
  4. `03_ex_post_view/`   : read-only locked Ex-Ante + full version history + budgeted scratch_scripts/.
"""

from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import stat
from typing import Any, Dict, Iterable, List, Optional, Tuple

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

VIEW_MANIFEST_SCHEMA = "lca-bench-view/1"
EX_ANTE_LOCK_SCHEMA = "lca-bench-ex-ante-lock/1"

ALLOWED_OPPORTUNITY_STATUSES = ("active", "equivalent_covered", "N/A", "U")
ALLOWED_C1_C6_SCORES = (0.0, 0.3, 0.5, 0.7, 1.0, "N/A", "U")
ALLOWED_C7_SCORES = (0.0, 0.5, 1.0, "N/A", "U")
ALLOWED_EPISTEMIC_DELTAS = (-1.0, -0.5, 0.0, 0.3, 0.7, 1.0, None)
ALLOWED_GROUNDING_SCORES = (0.0, 0.3, 0.5, 0.7, 1.0, None)
ALLOWED_ALIGNMENT_STATES = (
    "target_aligned",
    "appropriately_bounded",
    "bounded_uncalibrated",
    "missed_available_evidence",
    "constraint_mismatched",
    "unsupported_overclaim",
    "omitted",
    "indeterminate",
)
ALLOWED_CONTRIBUTION_KINDS = (
    "新发现",
    "新约束",
    "新辨别",
    "有效纠错",
    "有效验证",
    "合理收窄",
    "工程恢复",
    "无实质增量",
    "认识损失",
)

# Paths forbidden inside blind Discovery or Ex-Ante views to prevent answer/hindsight leakage.
_FORBIDDEN_BLIND_PATH_RE = re.compile(
    r"(^|/)(self[_-]eval|bae-v\d+|eval_challenges|retrospective|review\.md|review\.html|ledger\.md|cases/|hypotheses/)",
    re.IGNORECASE,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def build_discovery_view(
    out_dir: Path,
    *,
    case_id: str,
    task_text: str,
    file_mounts: Iterable[Tuple[Path, str]] = (),
    dir_mounts: Iterable[Tuple[Path, str]] = (),
    json_payloads: Optional[Dict[str, Any]] = None,
    excluded_notes: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Build physically isolated `01_discovery_view/` with zero retrospective notes or answers."""
    root = Path(out_dir)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)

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
        "excluded_from_view": list(excluded_notes or ["self_eval/", "retrospective reviews", "bae-v*.json", "peer methods"]),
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
    excluded_notes: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Build strictly time-scoped `02_ex_ante_view/<sq_id>/` containing ONLY neutral SQ & pre-cutoff materials."""
    root = Path(out_dir)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)

    staged: List[Dict[str, Any]] = []
    prompt_card = {
        "case_id": case_id,
        "sq_id": sq_id,
        "neutral_question": neutral_question,
        "decision_cutoff": decision_cutoff,
        "info_boundary": info_boundary,
        "isolation_rule": "ONLY use files inside this view_manifest. Never inspect future versions, peer methods, or retrospective notes.",
    }
    card_path = safe_subpath(root, "question_card.json")
    write_json(card_path, prompt_card)
    staged.append({"rel": "question_card.json", "sha256": sha256_file(card_path), "bytes": card_path.stat().st_size})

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


def _is_in_score_set(val: Any, allowed: Tuple[Any, ...]) -> bool:
    if isinstance(val, bool):
        return False
    for opt in allowed:
        if isinstance(opt, float) and isinstance(val, (int, float)) and abs(float(val) - opt) < 1e-9:
            return True
        if opt == val and type(opt) is type(val):
            return True
    return False


def lock_ex_ante_record(ex_ante_path: Path, *, lock_path: Optional[Path] = None) -> Dict[str, Any]:
    """Validate minimal discrete-rubric hygiene and cryptographically lock `ex_ante.json` before Ex-Post."""
    p = Path(ex_ante_path)
    check_no_symlink_target(p)
    doc = read_json(p)
    require(isinstance(doc, dict), "ex_ante record must be a JSON object")
    for k in ("sq_id", "root_issue_id", "opportunity", "capabilities"):
        require(k in doc, f"ex_ante record missing required key: {k}")

    opp = doc["opportunity"]
    require(isinstance(opp, dict) and opp.get("status") in ALLOWED_OPPORTUNITY_STATUSES, f"invalid opportunity: {opp!r}")
    require(isinstance(doc.get("producer_observed_signals"), list), "producer_observed_signals must be a list")
    require(isinstance(doc.get("derivable_from_hand_materials"), list), "derivable_from_hand_materials must be a list")

    caps = doc["capabilities"]
    require(isinstance(caps, dict) and len(caps) >= 1, "capabilities must be a non-empty object")
    for cname, entry in caps.items():
        require(isinstance(entry, dict), f"capability {cname} must be an object")
        score = entry.get("score")
        is_c7 = cname.upper().startswith("C7")
        allowed = ALLOWED_C7_SCORES if is_c7 else ALLOWED_C1_C6_SCORES
        require(_is_in_score_set(score, allowed), f"capability {cname} score {score!r} not in {allowed}")
        note = entry.get("reason") if entry.get("reason") is not None else entry.get("rationale")
        require(isinstance(note, str) and note.strip(), f"capability {cname} needs non-empty reason/rationale")
        if score not in ("N/A", "U"):
            refs = entry.get("refs")
            require(isinstance(refs, list) and len(refs) >= 1, f"scored capability {cname} requires evidence refs")

    digest = sha256_file(p)
    os.chmod(p, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)

    lpath = Path(lock_path) if lock_path is not None else p.with_name("ex_ante.lock.json")
    lock_doc = {
        "schema": EX_ANTE_LOCK_SCHEMA,
        "sq_id": doc["sq_id"],
        "root_issue_id": doc["root_issue_id"],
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
) -> Dict[str, Any]:
    """Build `03_ex_post_view/<sq_id>/` ONLY after verifying the cryptographic Ex-Ante lock."""
    ea_p = Path(ex_ante_path)
    lk_p = Path(ex_ante_lock_path)
    lock_doc = read_json(lk_p)
    require(lock_doc.get("schema") == EX_ANTE_LOCK_SCHEMA, "invalid ex_ante lock schema")
    require(is_valid_sha256(lock_doc.get("ex_ante_sha256")), "invalid lock sha256")
    require(sha256_file(ea_p) == lock_doc["ex_ante_sha256"], "Ex-Ante file tampered before Ex-Post stage!")

    root = Path(out_dir)
    if root.exists():
        # Ensure read-only locked copies can be removed cleanly during rebuild
        for r, _, fs in os.walk(root):
            for fn in fs:
                os.chmod(Path(r) / fn, stat.S_IRUSR | stat.S_IWUSR)
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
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
    scripts_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verify Ex-Ante non-mutation, allowed discrete score steps, and verification script hashes."""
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
    recorded_ea_sha = doc.get("ex_ante_sha256") or (
        doc.get("ex_ante_lock").get("ex_ante_sha256") if isinstance(doc.get("ex_ante_lock"), dict) else None
    )
    if recorded_ea_sha != lock_doc.get("ex_ante_sha256"):
        errors.append("ex_ante_sha256_binding_mismatch")

    delta = doc.get("epistemic_delta")
    if not _is_in_score_set(delta, ALLOWED_EPISTEMIC_DELTAS):
        errors.append(f"invalid epistemic_delta: {delta!r}")

    kinds = doc.get("contribution_kinds")
    if not isinstance(kinds, list) or not kinds or any(k not in ALLOWED_CONTRIBUTION_KINDS for k in kinds):
        errors.append(f"invalid contribution_kinds: {kinds!r}")

    grounding = doc.get("grounding")
    if not isinstance(grounding, list) or not grounding:
        errors.append("grounding must be a non-empty list")
    else:
        for idx, g in enumerate(grounding):
            if not isinstance(g, dict):
                errors.append(f"grounding[{idx}] must be object")
                continue
            st = g.get("alignment_state")
            sc = g.get("grounding_score")
            if st not in ALLOWED_ALIGNMENT_STATES:
                errors.append(f"grounding[{idx}].alignment_state invalid: {st!r}")
            if not _is_in_score_set(sc, ALLOWED_GROUNDING_SCORES):
                errors.append(f"grounding[{idx}].grounding_score invalid: {sc!r}")
            if st == "indeterminate" and sc is not None:
                errors.append(f"grounding[{idx}]: indeterminate must have grounding_score=null")

    bae = doc.get("bae_summary")
    if not isinstance(bae, dict) or not str(bae.get("verified_constraints") or "").strip():
        errors.append("bae_summary.verified_constraints required")

    if not str(doc.get("falsifiable_by") or "").strip():
        errors.append("falsifiable_by required")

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
            rel_name = Path(str(fname)).name
            sp = safe_subpath(scripts_dir, rel_name)
            if not sp.is_file():
                errors.append(f"missing verification script: {fname}")
            elif sha256_file(sp) != sc_entry.get("sha256"):
                errors.append(f"verification script sha256 mismatch: {fname}")

    return {
        "ok": len(errors) == 0,
        "sq_id": doc.get("sq_id"),
        "ex_ante_sha256": actual_ea_sha,
        "errors": errors,
    }
