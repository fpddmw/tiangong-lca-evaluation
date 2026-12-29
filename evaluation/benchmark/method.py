"""Lock, check, seal and verify a single run and its revision chain."""

import os
import re
import shutil
import stat
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from ..versions import ALLOWED_PROTOCOLS, BENCHMARK_PROTOCOL_V1, BENCHMARK_PROTOCOL_V2
from ..versions import protocol_spec as _protocol_spec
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
from .ratings import (
    _FINDING_ID_RE,
    _INDEPENDENCE_RANK,
    ALLOWED_INDEPENDENCE_MODES,
    JUDGE_HANDOFF_SCHEMA,
    _err,
    _find_prescoring_leaks,
    _section_body,
    _validate_handoff_structure,
    _validate_scores_doc,
    parse_markdown_sections,
)
from .views import _HOST_PATH_RE, METHOD_VIEW_SCHEMA, verify_view_files_on_disk

BASIS_LOCK_SCHEMA = "lca-bench-basis-lock/1"
METHOD_MANIFEST_SCHEMA = "lca-bench-method/1"
CALIBRATION_SCHEMA = "lca-bench-calibration/1"
ALLOWED_COVERAGE_DISPOSITIONS = (
    "investigated", "merged_root_cause", "external_limit_confirmed",
    "not_applicable_explained", "l2_challenged", "unobservable_attribution", "unreviewed",
)
_DEFAULT_RUBRIC_PATH = Path(__file__).resolve().parents[2] / ".agents" / "skills" / "lca-benchmark" / "references" / "rubric.md"


def _copy_files(root: Path, stage: Path, paths) -> None:
    for rel in sorted(paths):
        src, dst = safe_subpath(root, rel), safe_subpath(stage, rel)
        require(src.is_file() and not dst.exists(), "missing or conflicting delivery file")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _research_files(wdir, scripts):
    """Only registered evidence may accompany the research. Local inputs are digest-bound."""
    files = set()
    for name in ("scripts_manifest.json", "coverage_index.json", "calibration.json"):
        rel = "evidence/" + name
        if safe_subpath(wdir, rel).is_file():
            files.add(rel)
    for entry in scripts:
        files.update([entry["script"], entry["output"], *entry["local_inputs"]])
    for rel in files:
        require(rel.startswith("evidence/"), "research artifacts must be under evidence/")
    return {rel: sha256_file(safe_subpath(wdir, rel)) for rel in sorted(files)}


def _extract_coverage_entries(wdir: Path, basis_sections: Dict[str, str]) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]]]:
    entries: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, str]] = []
    by_id: Dict[str, Dict[str, Any]] = {}
    cov_p = wdir / "evidence" / "coverage_index.json"
    if cov_p.is_file():
        doc = read_json(cov_p)
        for it in (doc.get("items", doc) if isinstance(doc, dict) else doc) or []:
            if isinstance(it, dict) and it.get("item_id"):
                iid = str(it["item_id"]).strip()
                disp = str(it.get("disposition") or "").strip()
                ent = {
                    "item_id": iid,
                    "disposition": disp,
                    "finding_ids": [str(x).strip() for x in (it.get("finding_ids") or []) if str(x).strip()],
                    "merged_into": str(it.get("merged_into") or "").strip(),
                    "notes": str(it.get("notes") or it.get("explanation") or "").strip(),
                }
                if iid in by_id:
                    if by_id[iid]["disposition"] != disp:
                        conflicts.append({"item_id": iid, "json_disposition": by_id[iid]["disposition"], "markdown_disposition": disp})
                else:
                    by_id[iid] = ent
                    entries.append(ent)
    if cov_sec := basis_sections.get("coverage", ""):
        lines, i = cov_sec.splitlines(), 0
        while i + 1 < len(lines):
            if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:-]+(\|[\s:-]+)*\|?\s*$", lines[i + 1]):
                i += 2
                while i < len(lines) and lines[i].lstrip().startswith("|"):
                    cells = [c.strip().strip("`").strip() for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))]
                    if len(cells) >= 3 and cells[0]:
                        iid, disp, note = cells[0], cells[-2], cells[-1]
                        if iid in by_id:
                            if by_id[iid]["disposition"] != disp:
                                conflicts.append({"item_id": iid, "json_disposition": by_id[iid]["disposition"], "markdown_disposition": disp})
                        else:
                            fids = sorted(set(_FINDING_ID_RE.findall(note)))
                            ent = {"item_id": iid, "disposition": disp, "finding_ids": fids, "merged_into": fids[0] if disp == "merged_root_cause" and fids else "", "notes": note}
                            by_id[iid] = ent
                            entries.append(ent)
                    i += 1
            else:
                i += 1
    return entries, conflicts


def lock_assessment_basis(
    work_dir: Path,
    *,
    view_manifest_path: Path,
    basis_version: str = "b1",
    mode: str = "clean_context",
    rubric_version: Optional[str] = None,
    rubric_path: Optional[Path] = None,
    task_version: Optional[str] = None,
    basis_file: str = "assessment_basis.md",
    research_file: str = "research.md",
    parent_lock_path: Optional[Path] = None,
    revision_reason: Optional[str] = None,
    diff_summary: Optional[str] = None,
    affected_aspects: Sequence[str] = (),
    handoff_record: Optional[Dict[str, Any]] = None,
    judge_package_out: Optional[Path] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Bind & lock `assessment_basis.md` before scoring; verifies view files, non-empty anchors, and scoreless rule."""
    require(mode in ALLOWED_INDEPENDENCE_MODES, f"invalid mode: {mode!r}")
    wdir, vman_p = Path(work_dir), Path(view_manifest_path)
    check_no_symlink_target(wdir)
    check_no_symlink_target(vman_p)
    vman = read_json(vman_p)
    require(vman.get("schema") == METHOD_VIEW_SCHEMA and not vman.get("revoked"), "invalid or revoked method view")
    protocol = str(vman.get("protocol") or BENCHMARK_PROTOCOL_V1)
    exp_rubric, exp_policy, req_aspects = _protocol_spec(protocol)
    resolved_rubric = exp_rubric if rubric_version is None else str(rubric_version)
    require(resolved_rubric == exp_rubric, f"rubric_version {resolved_rubric!r} does not match protocol {protocol!r} (expected {exp_rubric!r})")

    rubric_sha: Optional[str] = None
    if protocol == BENCHMARK_PROTOCOL_V2:
        if rubric_path is not None:
            rp = Path(rubric_path)
            check_no_symlink_target(rp)
            require(rp.is_file(), f"rubric_path not found: {rp}")
            rubric_sha = sha256_file(rp)
        elif _DEFAULT_RUBRIC_PATH.is_file() and not _DEFAULT_RUBRIC_PATH.is_symlink():
            rubric_sha = sha256_file(_DEFAULT_RUBRIC_PATH)

    vfile_errs = verify_view_files_on_disk(vman_p.parent, vman)
    require(not vfile_errs, "view files failed integrity verification before basis lock: " + "; ".join(vfile_errs[:4]))

    b_p, r_p = safe_subpath(wdir, basis_file), safe_subpath(wdir, research_file)
    require(b_p.is_file() and r_p.is_file(), "missing assessment_basis.md or research.md")
    basis_text, research_text = b_p.read_text(encoding="utf-8"), r_p.read_text(encoding="utf-8")
    require(bool(basis_text.strip()), "assessment_basis.md cannot be empty")
    require(bool(research_text.strip()), "research.md cannot be empty")
    if leaks := _find_prescoring_leaks(research_text):
        raise ValueError(f"research.md violates scoreless rule at {leaks[:5]}")
    if leaks := _find_prescoring_leaks(basis_text):
        raise ValueError(f"assessment_basis.md violates scoreless rule (explicit pre-scoring hint at {', '.join(leaks[:5])})")

    sections, r_secs = parse_markdown_sections(basis_text), parse_markdown_sections(research_text)
    require(not (missing := [a for a in req_aspects if a not in sections]), f"assessment_basis.md missing required section anchors: {missing}")
    require(not (empty_a := [a for a in req_aspects if not _section_body(sections[a])]), f"assessment_basis.md has headings-only empty sections: {empty_a}")
    require(not (empty_f := [f for f, b in r_secs.items() if _FINDING_ID_RE.fullmatch(f) and not _section_body(b)]), f"research.md has headings-only empty findings: {empty_f}")
    if protocol == BENCHMARK_PROTOCOL_V2 and (wdir / "evidence" / "coverage_index.json").is_file():
        cov_entries, _ = _extract_coverage_entries(wdir, sections)
        for ce in cov_entries:
            if ce.get("disposition") == "merged_root_cause":
                tgt = ce.get("merged_into") or (ce["finding_ids"][0] if ce.get("finding_ids") else "")
                require(bool(tgt) and tgt in r_secs, f"coverage_index.json merged_root_cause item {ce['item_id']!r} must point merged_into to an anchored research.md finding (got {tgt!r})")

    parent_info: Optional[Dict[str, Any]] = None
    if parent_lock_path is not None:
        pl_p = Path(parent_lock_path)
        check_no_symlink_target(pl_p)
        pl, aff = read_json(pl_p), [str(a) for a in affected_aspects]
        require(
            pl.get("schema") == BASIS_LOCK_SCHEMA
            and str(pl.get("protocol") or BENCHMARK_PROTOCOL_V1) == protocol
            and pl.get("rubric_version") == resolved_rubric
            and pl.get("run_id") == vman.get("run_id")
            and pl.get("case_id") == vman.get("case_id")
            and pl.get("basis_version") != basis_version,
            "invalid parent basis lock",
        )
        require(bool(str(revision_reason or "").strip()) and bool(str(diff_summary or "").strip()) and bool(aff) and all(a in req_aspects for a in aff), "basis revision requires reason, diff_summary, and valid affected_aspects")
        parent_info = {
            "parent_basis_version": pl["basis_version"], "parent_basis_lock_sha256": sha256_file(pl_p),
            "parent_basis_sha256": pl["basis_sha256"], "revision_reason": str(revision_reason).strip(),
            "diff_summary": str(diff_summary).strip(), "affected_aspects": aff,
        }

    basis_sha, research_sha, locked_at = sha256_file(b_p), sha256_file(r_p), utc_now()
    locked_dt = parse_iso_utc(locked_at)
    if handoff_record is not None:
        h_dt, h_errs = _validate_handoff_structure(handoff_record, basis_sha=basis_sha)
        require(not h_errs and h_dt is not None, "invalid handoff_record: " + "; ".join(h_errs))
        require(h_dt >= locked_dt, f"handoff_record.handed_off_at ({handoff_record['handed_off_at']}) precedes basis lock ({locked_at})")

    comm_p = vman_p.parent / "commission.json"
    t_ver = task_version or (str(read_json(comm_p).get("task_version") or "v1") if comm_p.is_file() else "v1")
    sm_p = wdir / "evidence" / "scripts_manifest.json"
    sm_present = sm_p.is_file()
    lock_doc = {
        "schema": BASIS_LOCK_SCHEMA, "protocol": protocol, "rubric_version": resolved_rubric,
        "case_id": vman["case_id"], "run_id": vman["run_id"], "method_alias": vman.get("method_alias"),
        "task_version": t_ver, "basis_version": basis_version, "mode": mode, "view_revision": vman.get("view_revision", 1),
        "view_manifest_sha256": sha256_file(vman_p), "basis_file": basis_file, "basis_sha256": basis_sha,
        "research_file": research_file, "research_sha256": research_sha,
        "scripts_manifest_present": sm_present, "scripts_manifest_sha256": sha256_file(sm_p) if sm_present else None,
        "locked_at": locked_at, "parent_revision": parent_info, "handoff_record": handoff_record,
    }
    if rubric_sha is not None:
        lock_doc["rubric_sha256"] = rubric_sha
    script_errors = []
    scripts = _check_scripts(wdir, vman_p.parent, lock_doc, r_secs, script_errors)
    require(not script_errors, f"invalid research scripts: {script_errors[:3]}")
    lock_doc["verification_policy"] = exp_policy
    lock_doc["research_files"] = _research_files(wdir, scripts)
    for rel in lock_doc["research_files"]:
        if rel.endswith((".md", ".txt", ".json", ".csv", ".jsonl")):
            require(not _find_prescoring_leaks((wdir / rel).read_text(encoding="utf-8")), "pre-scoring hint in evidence")
    for note in (revision_reason, diff_summary):
        require(not _find_prescoring_leaks(str(note or "")), "pre-scoring hint in revision note")
    lock_out = safe_subpath(wdir, "evidence/basis.lock.json")
    require(not lock_out.exists(), "basis lock already exists, use a new work directory for revisions")
    # Invalid export targets must not strand an otherwise reusable work directory.
    if judge_package_out is not None:
        jp = guard_output_dir(Path(judge_package_out), marker_file="judge_handoff.json", force=force,
                              protected_paths=[wdir, vman_p.parent])
        jp.parent.mkdir(parents=True, exist_ok=True)
        safe_subpath(wdir, "evidence/judge_handoff.json")
        for fp in (b_p, r_p, comm_p, *(wdir / rel for rel in lock_doc["research_files"])):
            if fp.is_file():
                require(not _HOST_PATH_RE.search(fp.read_bytes().decode("utf-8", errors="ignore")),
                        f"host path leak blocked from judge_package_out: {fp.name}")
    write_json(lock_out, lock_doc)
    os.chmod(lock_out, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    lock_sha = sha256_file(lock_out)

    out: Dict[str, Any] = {"lock_path": str(lock_out), "basis_lock_sha256": lock_sha, "lock": lock_doc}
    if judge_package_out is not None:
        handed_off_at = utc_now()
        handoff_doc: Dict[str, Any] = {
            "schema": JUDGE_HANDOFF_SCHEMA, "case_id": vman["case_id"], "run_id": vman["run_id"],
            "method_alias": vman.get("method_alias"), "basis_version": basis_version, "basis_lock_sha256": lock_sha,
            "basis_sha256": basis_sha, "research_sha256": research_sha, "view_manifest_sha256": lock_doc["view_manifest_sha256"],
            "rubric_version": resolved_rubric, "mode": mode, "locked_at": locked_at, "handed_off_at": handed_off_at,
        }
        if protocol == BENCHMARK_PROTOCOL_V2:
            handoff_doc["protocol"] = protocol
        if rubric_sha is not None:
            handoff_doc["rubric_sha256"] = rubric_sha
        with tempfile.TemporaryDirectory(prefix=".l3-jpkg-", dir=str(jp.parent)) as tmp:
            stage = Path(tmp) / "pkg"
            stage.mkdir(mode=0o700)
            for src, name in ((b_p, "assessment_basis.md"), (r_p, "research.md"), (lock_out, "basis.lock.json")):
                shutil.copy2(src, stage / name)
            if comm_p.is_file():
                shutil.copy2(comm_p, stage / "commission.json")
            _copy_files(wdir, stage, lock_doc["research_files"])
            handoff_doc["package_files"] = {
                fp.relative_to(stage).as_posix(): sha256_file(fp) for fp in stage.rglob("*") if fp.is_file()
            }
            write_json(stage / "judge_handoff.json", handoff_doc)
            for name in ("basis.lock.json", "judge_handoff.json"):
                require(not _HOST_PATH_RE.search((stage / name).read_text(encoding="utf-8")),
                        f"host path leak blocked from judge_package_out: {name}")
            atomic_replace_dir(stage, jp, marker_file="judge_handoff.json", force=force, protected_paths=[wdir, vman_p.parent])
        ev_handoff = safe_subpath(wdir, "evidence/judge_handoff.json")
        if ev_handoff.exists():
            os.chmod(ev_handoff, stat.S_IRUSR | stat.S_IWUSR)
        write_json(ev_handoff, handoff_doc)
        os.chmod(ev_handoff, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        out.update({"judge_handoff_artifact": "evidence/judge_handoff.json", "judge_handoff_sha256": sha256_file(ev_handoff), "handed_off_at": handed_off_at})
    return out


def _check_scripts(wdir: Path, vdir: Optional[Path], lock: Dict[str, Any], research_secs: Dict[str, str], errors: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    sm_p, sm_rel = wdir / "evidence" / "scripts_manifest.json", "evidence/scripts_manifest.json"
    locked_sha = lock.get("scripts_manifest_sha256")
    locked_present = lock.get("scripts_manifest_present") if lock.get("scripts_manifest_present") is not None else (locked_sha is not None)
    if locked_present:
        if not sm_p.is_file():
            _err(errors, "locked_scripts_manifest_missing", sm_rel, "scripts_manifest.json was present at basis lock but is now missing")
            return []
        check_no_symlink_target(sm_p)
        if locked_sha and sha256_file(sm_p) != locked_sha:
            _err(errors, "scripts_manifest_tampered_after_lock", sm_rel, "scripts_manifest.json SHA-256 differs from basis lock")
    elif sm_p.is_file():
        _err(errors, "unlocked_scripts_manifest_added", sm_rel, "scripts_manifest.json was added after basis lock; lock a new basis revision")
    else:
        return []

    check_no_symlink_target(sm_p)
    doc = read_json(sm_p)
    entries = doc.get("scripts", doc) if isinstance(doc, dict) else doc
    if not isinstance(entries, list):
        _err(errors, "invalid_scripts_manifest", sm_rel, "scripts must be a list")
        return []
    vis = {f["rel"] for f in (read_json(vdir / "view_manifest.json").get("visible_files") or []) if isinstance(f, dict)} if (vdir and (vdir / "view_manifest.json").is_file()) else set()
    checked: List[Dict[str, Any]] = []
    for idx, sc in enumerate(entries):
        loc = f"{sm_rel}#scripts[{idx}]"
        if not isinstance(sc, dict):
            _err(errors, "invalid_script_entry", loc, "entry must be object")
            continue
        sid = str(sc.get("id") or f"script_{idx}")
        if not str(sc.get("method") or "").strip():
            _err(errors, "missing_recomputation_method", loc, f"{sid}: missing method")
        local_inputs = []
        inputs = sc.get("inputs") or []
        if not isinstance(inputs, list) or not inputs:
            _err(errors, "missing_recomputation_inputs", loc, f"{sid}: requires inputs")
        else:
            for inp in inputs:
                ir = str(inp).split("#", 1)[0].strip()
                try:
                    local = safe_subpath(wdir, ir)
                    if ir in vis:
                        require(not local.exists(), "ambiguous input shadows view")
                    else:
                        require(ir.startswith("evidence/") and local.is_file(), "input outside authorized files")
                        local_inputs.append(ir)
                except ValueError as exc:
                    _err(errors, "missing_script_input", loc, f"{sid}: {exc}")
        for key, sha_k, c_miss, c_sha in (("script", "script_sha256", "broken_script_link", "script_sha256_mismatch"), ("output", "output_sha256", "broken_output_link", "output_sha256_mismatch")):
            rel = str(sc.get(key) or "").strip()
            try:
                p = safe_subpath(wdir, rel) if rel else None
            except ValueError:
                p = None
            if p is None or not p.is_file():
                _err(errors, c_miss, loc, f"{sid}: missing {key}: {rel!r}")
            elif not is_valid_sha256(sc.get(sha_k)) or sha256_file(p) != sc.get(sha_k):
                _err(errors, c_sha, loc, f"{sid}: {key} SHA-256 mismatch")
        for fid in sc.get("finding_ids") or []:
            if str(fid) not in research_secs:
                _err(errors, "script_unknown_finding", loc, f"{sid}: unknown finding {fid!r}")
        checked.append({"id": sid, "local_inputs": local_inputs, "script": sc.get("script"), "output": sc.get("output")})
    return checked


def _discover_scores_files(wdir: Path) -> List[Path]:
    found = [wdir / "scores.json"] if (wdir / "scores.json").is_file() else []
    if (wdir / "judges").is_dir():
        found.extend(sorted(p for p in (wdir / "judges").glob("*/scores.json") if p.is_file()))
    return found


def check_method_evaluation(work_dir: Path, *, view_dir: Optional[Path] = None, formal: bool = False) -> Dict[str, Any]:
    """Check single-method work_dir (draft or formal). Never mutates files or derives scores."""
    wdir = Path(work_dir)
    check_no_symlink_target(wdir)
    require(wdir.is_dir(), f"work_dir not found: {wdir}")
    errors: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []
    unreviewed: List[str] = []

    lock_p = wdir / "evidence" / "basis.lock.json"
    if not lock_p.is_file():
        return {"ok": False, "mode": "formal" if formal else "draft", "errors": [{"code": "missing_basis_lock", "location": "evidence/basis.lock.json", "message": "basis lock required"}], "warnings": [], "coverage": {}, "unreviewed_items": [], "independence_status": "same_context", "order_independently_verified": False}

    check_no_symlink_target(lock_p)
    lock, lock_sha = read_json(lock_p), sha256_file(lock_p)
    lock_proto = str(lock.get("protocol") or BENCHMARK_PROTOCOL_V1)
    if lock_proto not in ALLOWED_PROTOCOLS:
        _err(errors, "invalid_protocol", "evidence/basis.lock.json", f"unsupported protocol: {lock_proto!r}")
        exp_rubric, exp_policy, req_aspects = _protocol_spec(BENCHMARK_PROTOCOL_V1)
    else:
        exp_rubric, exp_policy, req_aspects = _protocol_spec(lock_proto)
    if lock.get("verification_policy") != exp_policy:
        _err(errors, "legacy_lock", "evidence/basis.lock.json", "legacy v9 lock retained read-only")
    if lock.get("rubric_version") != exp_rubric:
        _err(errors, "rubric_version_mismatch", "evidence/basis.lock.json", f"lock rubric_version {lock.get('rubric_version')!r} != expected {exp_rubric!r}")
    if lock.get("schema") != BASIS_LOCK_SCHEMA:
        _err(errors, "invalid_basis_lock_schema", "evidence/basis.lock.json", f"unexpected schema: {lock.get('schema')!r}")

    b_rel, r_rel = str(lock.get("basis_file") or "assessment_basis.md"), str(lock.get("research_file") or "research.md")
    b_p, r_p = safe_subpath(wdir, b_rel), safe_subpath(wdir, r_rel)
    b_secs: Dict[str, str] = {}
    if not b_p.is_file() or sha256_file(b_p) != lock.get("basis_sha256"):
        _err(errors, "basis_tampered_after_lock", b_rel, "assessment_basis.md missing or SHA-256 differs from lock")
    else:
        b_txt = b_p.read_text(encoding="utf-8")
        if leaks := _find_prescoring_leaks(b_txt):
            _err(errors, "basis_contains_prescoring_hint", b_rel, f"explicit pre-scoring hint at {', '.join(leaks[:5])}")
        b_secs = parse_markdown_sections(b_txt)
        for asp in req_aspects:
            if asp not in b_secs or not _section_body(b_secs[asp]):
                _err(errors, "empty_basis_section", f"{b_rel}#{asp}", f"missing or headings-only basis section {asp}")

    r_secs: Dict[str, str] = {}
    if not r_p.is_file() or sha256_file(r_p) != lock.get("research_sha256"):
        _err(errors, "research_tampered_after_lock", r_rel, "research.md missing or SHA-256 differs from lock")
    else:
        r_text = r_p.read_text(encoding="utf-8")
        if _find_prescoring_leaks(r_text):
            _err(errors, "research_contains_prescoring_hint", r_rel, "explicit L3 score hint")
        r_secs = parse_markdown_sections(r_text)

    vdir = Path(view_dir) if view_dir is not None else ((wdir / "view") if (wdir / "view" / "view_manifest.json").is_file() else None)
    cov_rep: Dict[str, Any] = {"tracked_l2_items": 0, "covered_items": 0, "missing_items": [], "unreviewed_coverage": [], "merged_traceability": []}
    if vdir is None:
        _err(errors if formal else warnings, "missing_l2_view_for_formal" if formal else "view_not_attached_in_draft", "view/view_manifest.json", "formal check/seal/verify requires attached or provided anonymized L2 view" if formal else "草稿未附带匿名 L2 视图，跳过原件一致性与覆盖核对。")
    else:
        vman_p = safe_subpath(vdir, "view_manifest.json")
        if not vman_p.is_file():
            _err(errors, "missing_view_manifest", "view/view_manifest.json", "missing view_manifest.json")
        else:
            vman = read_json(vman_p)
            if vman.get("revoked"):
                _err(errors, "revoked_view_used", "view/view_manifest.json", "revoked view rejected")
            if sha256_file(vman_p) != lock.get("view_manifest_sha256") or vman.get("run_id") != lock.get("run_id") or vman.get("case_id") != lock.get("case_id") or str(vman.get("protocol") or BENCHMARK_PROTOCOL_V1) != lock_proto:
                _err(errors, "view_lock_mismatch", "view/view_manifest.json", "view manifest digest, protocol, or ID mismatch with basis lock")
            for ferr in verify_view_files_on_disk(vdir, vman):
                _err(errors, "view_file_tampered", "view/view_manifest.json", ferr)

        ov_p = vdir / "l2_overview.json"
        if not ov_p.is_file():
            _err(errors, "missing_l2_overview", "view/l2_overview.json", "missing l2_overview.json in view")
        else:
            af = read_json(ov_p).get("l2_audited_findings") or {}
            tracked = list(af.get("critical_items") or []) + list(af.get("verified_positives") or [])
            cov_entries, cov_conflicts = _extract_coverage_entries(wdir, b_secs)
            for conf in cov_conflicts:
                _err(
                    errors if lock_proto == BENCHMARK_PROTOCOL_V2 else warnings,
                    "coverage_disposition_conflict",
                    f"{b_rel}#coverage",
                    f"{conf['item_id']!r}: coverage_index.json ({conf['json_disposition']!r}) conflicts with {b_rel}#coverage ({conf['markdown_disposition']!r})",
                )
            cov_by_id = {e["item_id"]: e for e in cov_entries}
            cov_rep["tracked_l2_items"] = len(tracked)
            for item in tracked:
                iid = str(item.get("id") or "")
                if not iid:
                    continue
                if iid not in cov_by_id:
                    cov_rep["missing_items"].append({"id": iid, "category": item.get("category"), "products": item.get("products", [])})
                    _err(errors if formal else warnings, "formal_missing_l2_coverage" if formal else "missing_l2_coverage_disposition", f"{b_rel}#coverage", f"L2 item {iid!r} lacks disposition")
                    continue
                ce, disp = cov_by_id[iid], cov_by_id[iid]["disposition"]
                if disp not in ALLOWED_COVERAGE_DISPOSITIONS:
                    _err(errors, "invalid_coverage_disposition", f"{b_rel}#coverage", f"{iid!r}: invalid disposition {disp!r}")
                elif not ce["notes"] and not ce["finding_ids"]:
                    _err(errors, "empty_coverage_explanation", f"{b_rel}#coverage", f"{iid!r}: empty disposition explanation")
                else:
                    for fid in ce["finding_ids"]:
                        if fid not in r_secs:
                            _err(errors, "coverage_broken_finding_ref", f"{b_rel}#coverage", f"{iid!r}: missing finding {fid!r}")
                    if disp == "merged_root_cause":
                        tgt = ce["merged_into"] or (ce["finding_ids"][0] if ce["finding_ids"] else "")
                        if not tgt or tgt not in r_secs:
                            _err(errors, "merged_root_missing_target", f"{b_rel}#coverage", f"{iid!r}: merged item must trace to anchored finding")
                        else:
                            cov_rep["merged_traceability"].append({"item_id": iid, "merged_into": tgt, "products": item.get("products", [])})
                    if disp == "unreviewed":
                        cov_rep["unreviewed_coverage"].append(iid)
                        unreviewed.append(f"coverage:{iid}")
                        if formal:
                            _err(errors, "formal_unreviewed_coverage", f"{b_rel}#coverage", f"{iid!r}: unreviewed coverage blocks formal seal")
                    else:
                        cov_rep["covered_items"] += 1

    scripts, score_files, judges = _check_scripts(wdir, vdir, lock, r_secs, errors), _discover_scores_files(wdir), []
    if not errors and "research_files" in lock:
        if _research_files(wdir, scripts) != lock["research_files"]:
            _err(errors, "research_files_changed", "evidence", "registered inputs or evidence changed after lock")
    if not score_files:
        _err(errors, "missing_scores_json", "scores.json", "no scores.json found")
    else:
        seen_jids: Set[str] = set()
        for sp in score_files:
            rel_sp, sdoc = sp.relative_to(wdir).as_posix(), read_json(sp)
            jid = str(sdoc.get("judge_id") or "default")
            if jid in seen_jids:
                _err(errors, "duplicate_judge_id", rel_sp, f"duplicate judge_id {jid!r}")
            seen_jids.add(jid)
            if sdoc.get("trace_observability") == "none" and vdir and (vdir / "l2_overview.json").is_file():
                status = read_json(vdir / "l2_overview.json").get("l2_audit_status", {})
                if status.get("has_decisions") or status.get("has_history"):
                    _err(warnings, "review_trace_scope", rel_sp, "请解释轨迹可见范围，回查 l2/decisions.md 和原始定位")
            judges.append(_validate_scores_doc(sdoc, rel=rel_sp, wdir=wdir, vdir=vdir, lock=lock, lock_sha=lock_sha, basis_secs=b_secs, research_secs=r_secs, formal=formal, errors=errors, warnings=warnings, unreviewed=unreviewed))

    overall_ind = min((j["independence_status"] for j in judges), key=lambda st: _INDEPENDENCE_RANK.get(st, 0)) if judges else "same_context"
    return {
        "ok": not errors, "mode": "formal" if formal else "draft", "protocol": lock_proto, "case_id": lock.get("case_id"), "run_id": lock.get("run_id"),
        "basis_version": lock.get("basis_version"), "basis_lock_sha256": lock_sha, "judges": judges, "scripts_checked": scripts,
        "coverage": cov_rep, "unreviewed_items": sorted(set(unreviewed)), "independence_status": overall_ind,
        "order_independently_verified": bool(judges) and all(j["order_independently_verified"] for j in judges),
        "errors": errors, "warnings": warnings,
    }


def seal_method_evaluation(
    work_dir: Path, *, out_dir: Path, view_dir: Optional[Path] = None, edition_id: Optional[str] = None,
    parent_edition: Optional[Path] = None
) -> Dict[str, Any]:
    """Validate formal single-method artifacts (including L2 view), atomically publish immutable edition, and verify."""
    wdir, out_root = Path(work_dir), Path(out_dir)
    check_no_symlink_target(wdir)
    protected = [wdir] + ([Path(view_dir)] if view_dir is not None else [])
    guard_output_dir(out_root, marker_file="manifest.json", force=False, protected_paths=protected)
    require(not out_root.exists(), f"refusing to overwrite existing out_dir: {out_root}")

    effective_view = Path(view_dir) if view_dir is not None else ((wdir / "view") if (wdir / "view" / "view_manifest.json").is_file() else None)
    require(effective_view is not None, "formal seal requires view_dir or attached work_dir/view/")
    chk = check_method_evaluation(wdir, view_dir=effective_view, formal=True)
    if not chk["ok"]:
        raise ValueError("cannot seal formal method evaluation: " + "; ".join(f"[{e['code']}] {e['location']}: {e['message']}" for e in chk["errors"][:6]))

    declared_ed_ids = sorted({str(read_json(sp).get("edition_id") or "").strip() for sp in _discover_scores_files(wdir) if str(read_json(sp).get("edition_id") or "").strip()})
    require(len(declared_ed_ids) <= 1, f"inconsistent edition_id across judges in same edition: {declared_ed_ids}")
    if edition_id is not None and declared_ed_ids:
        require(declared_ed_ids[0] == edition_id, f"edition_id mismatch between seal argument ({edition_id!r}) and scores.json ({declared_ed_ids[0]!r})")

    out_root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".seal-l3-", dir=str(out_root.parent)) as tmp:
        stage = Path(tmp) / "edition"
        stage.mkdir(mode=0o755)
        lock = read_json(wdir / "evidence/basis.lock.json")
        files = {"evidence/basis.lock.json", lock["basis_file"], lock["research_file"], *lock.get("research_files", {})}
        for sp in _discover_scores_files(wdir):
            doc = read_json(sp)
            files.update([sp.relative_to(wdir).as_posix(), doc.get("report_file", "method_review.md")])
            artifact = (doc.get("handoff_record") or {}).get("handoff_artifact")
            if artifact:
                require(artifact == "evidence/judge_handoff.json", "unexpected handoff location")
                files.add(artifact)
        _copy_files(wdir, stage, files)
        vm = read_json(effective_view / "view_manifest.json")
        _copy_files(effective_view, stage / "view", {"view_manifest.json", *(f["rel"] for f in vm["visible_files"])})
        outputs = {p.relative_to(stage).as_posix(): sha256_file(p) for p in sorted(stage.rglob("*")) if p.is_file()}
        lock = read_json(stage / "evidence" / "basis.lock.json")
        protocol = str(lock.get("protocol") or BENCHMARK_PROTOCOL_V1)
        exp_rubric, exp_policy, _ = _protocol_spec(protocol)
        ed_id = edition_id or (declared_ed_ids[0] if declared_ed_ids else f"{lock['run_id']}-{lock['basis_version']}-{canonical_json_sha256(outputs)[:8]}")
        manifest = {
            "schema": METHOD_MANIFEST_SCHEMA, "protocol": protocol, "rubric_version": lock.get("rubric_version", exp_rubric),
            "edition_id": ed_id, "case_id": lock["case_id"], "run_id": lock["run_id"], "method_alias": lock.get("method_alias"),
            "task_version": lock.get("task_version"), "basis_version": lock["basis_version"],
            "basis_lock_sha256": outputs["evidence/basis.lock.json"], "basis_file_sha256": lock["basis_sha256"],
            "sealed_at": utc_now(), "independence_status": chk["independence_status"],
            "order_independently_verified": chk["order_independently_verified"], "judges": chk["judges"],
            "files_count": len(outputs), "outputs": outputs, "verification_policy": exp_policy,
        }
        if lock.get("rubric_sha256") is not None:
            manifest["rubric_sha256"] = lock["rubric_sha256"]
        if parent_edition is not None:
            parent = Path(parent_edition)
            require(parent.parent.resolve() == out_root.parent.resolve() and not parent.is_symlink(),
                    "keep parent and revision editions as siblings")
            manifest["parent"] = {"directory": parent.name, "manifest_sha256": sha256_file(parent / "manifest.json")}
        write_json(stage / "manifest.json", manifest)
        ver = verify_method_bundle(stage, _parent_root=out_root.parent)
        require(ver["ok"], "freshly sealed edition failed verify: " + "; ".join(ver["errors"]))
        os.rename(stage, out_root)

    return {
        "schema": METHOD_MANIFEST_SCHEMA, "protocol": protocol, "edition_id": ed_id, "directory": str(out_root),
        "manifest_sha256": sha256_file(out_root / "manifest.json"), "independence_status": manifest["independence_status"],
        "order_independently_verified": manifest["order_independently_verified"], "verified": True, "files_count": manifest["files_count"],
    }


def _responsibilities(comm):
    def ids(key):
        return [str(v.get("id", "") if isinstance(v, dict) else v) for v in (comm.get(key) or [])]
    return ids("required_products"), ids("mandatory_claims"), ids("required_indicators")


def _available_at_cutoff(cal, commission, edition):
    cutoff = parse_iso_utc(commission.get("info_cutoff") or "")
    if cal.get("original_info_cutoff"):
        require(parse_iso_utc(cal["original_info_cutoff"]) == cutoff, "original_info_cutoff differs from frozen commission")
    published = parse_iso_utc(cal.get("witness_published_at") or "")
    require(published <= min(cutoff, parse_iso_utc(edition["sealed_at"])), "witness exceeds frozen cutoff or seal")
    require(bool(str(cal.get("availability_verification_basis") or "").strip()), "missing availability_verification_basis")


def _verify_revision(sdir, man, lock, scores, parent_root, seen):
    kinds = {doc.get("record_kind", "original") for doc in scores}
    require(len(kinds) == 1, "edition mixes different record kinds")
    if kinds == {"original"}:
        require("parent" not in man and not lock.get("parent_revision") and not any(x.get("parent_edition_id") for x in scores),
                "original must not relabel an edition revision")
        return
    ref = man.get("parent") or {}
    name = ref.get("directory", "")
    require(name and Path(name).name == name and not name.startswith("."), "revision needs --parent-edition")
    parent = safe_subpath(parent_root, name)
    require(parent.resolve() not in seen, "cyclic revision")
    require(sha256_file(parent / "manifest.json") == ref.get("manifest_sha256"), "parent digest mismatch")
    result = verify_method_bundle(parent, _seen=seen)
    require(result["ok"], f"unverified parent: {result['errors'][:2]}")
    pm = read_json(parent / "manifest.json")
    for key in ("case_id", "run_id", "task_version", "protocol", "rubric_version"):
        require(pm.get(key) == man.get(key), f"parent mismatch: {key}")
    require(pm["edition_id"] != man["edition_id"] and all(d.get("parent_edition_id") == pm["edition_id"] for d in scores),
            "parent edition ID mismatch")
    pl = lock.get("parent_revision") or {}
    _, _, req_aspects = _protocol_spec(str(man.get("protocol") or BENCHMARK_PROTOCOL_V1))
    aff = pl.get("affected_aspects") or []
    require(bool(aff) and all(a in req_aspects for a in aff), "revision affected_aspects invalid for protocol")
    require(pl.get("parent_basis_lock_sha256") == pm["basis_lock_sha256"] and
            pl.get("parent_basis_version") == pm["basis_version"] != man["basis_version"] and
            pl.get("parent_basis_sha256") == pm["basis_file_sha256"], "revision parent lock mismatch")
    require(parse_iso_utc(pm["sealed_at"]) <= parse_iso_utc(lock["locked_at"]), "revision precedes parent")
    comm = read_json(parent / "view/commission.json")
    revised = read_json(sdir / "view/commission.json")
    require({k:v for k,v in comm.items() if k != "method_alias"} ==
            {k:v for k,v in revised.items() if k != "method_alias"}, "revision changed frozen commission")
    if kinds == {"r11_calibrated"}:
        cal = read_json(sdir / "evidence/calibration.json")
        require(cal.get("original_edition_id") == pm["edition_id"] and cal.get("available_in_original_boundary") is True,
                "missing R11 original or availability")
        _available_at_cutoff(cal, comm, pm)
        witness = cal.get("witness_source", "").split("#", 1)[0]
        require(witness.startswith("evidence/") and safe_subpath(sdir / "view", witness).is_file(),
                "missing R11 witness in authorized view")


def verify_method_bundle(sealed_dir: Path, *, _parent_root=None, _seen=frozenset()) -> Dict[str, Any]:
    """Independently read back and verify a sealed single-method edition from disk."""
    sdir = Path(sealed_dir)
    if sdir.is_symlink() or not sdir.is_dir() or not (sdir / "manifest.json").is_file() or (sdir / "manifest.json").is_symlink():
        return {"ok": False, "schema": METHOD_MANIFEST_SCHEMA, "errors": [f"invalid sealed edition or missing manifest.json: {sdir}"]}
    try:
        man = read_json(sdir / "manifest.json")
    except Exception as exc:
        return {"ok": False, "schema": METHOD_MANIFEST_SCHEMA, "errors": [f"unreadable manifest.json: {exc}"]}

    errors: List[str] = []
    man_proto = man.get("protocol")
    if man.get("schema") != METHOD_MANIFEST_SCHEMA or man_proto not in ALLOWED_PROTOCOLS:
        errors.append(f"unexpected manifest schema/protocol: {man.get('schema')!r}/{man_proto!r}")
    exp_out = man.get("outputs")
    if not isinstance(exp_out, dict) or not exp_out:
        return {"ok": False, "schema": METHOD_MANIFEST_SCHEMA, "errors": errors + ["manifest missing outputs"]}

    actual: Dict[str, Path] = {}
    for cur, dirs, files in os.walk(sdir):
        cp = Path(cur)
        for d in dirs:
            if (cp / d).is_symlink():
                errors.append(f"symlink dir rejected: {(cp / d).relative_to(sdir).as_posix()}")
        for fn in sorted(files):
            fp = cp / fn
            rel = fp.relative_to(sdir).as_posix()
            if rel == "manifest.json":
                continue
            if fp.is_symlink():
                errors.append(f"symlink file rejected: {rel}")
            else:
                actual[rel] = fp

    for rel, exp_sha in sorted(exp_out.items()):
        if rel not in actual:
            errors.append(f"missing sealed file: {rel}")
        elif sha256_file(actual[rel]) != exp_sha:
            errors.append(f"file tampered after seal: {rel}")
    for rel in sorted(actual):
        if rel not in exp_out:
            errors.append(f"unexpected extra file: {rel}")
    if errors:
        return {"ok": False, "schema": METHOD_MANIFEST_SCHEMA, "edition_id": man.get("edition_id"), "errors": errors}

    vdir = sdir / "view" if (sdir / "view" / "view_manifest.json").is_file() else None
    chk = check_method_evaluation(sdir, view_dir=vdir, formal=True)
    if not chk["ok"]:
        errors.extend(f"[{e['code']}] {e['location']}: {e['message']}" for e in chk["errors"])

    lock = read_json(sdir / "evidence" / "basis.lock.json") if (sdir / "evidence" / "basis.lock.json").is_file() else {}
    vman = read_json(sdir / "view" / "view_manifest.json") if vdir is not None else {}
    for k in ("case_id", "run_id", "method_alias", "basis_version", "protocol", "rubric_version"):
        if man.get(k) != lock.get(k):
            errors.append(f"manifest {k} mismatch with basis.lock.json: {man.get(k)!r} != {lock.get(k)!r}")
    for k in ("case_id", "run_id", "method_alias"):
        if vman and man.get(k) != vman.get(k):
            errors.append(f"manifest {k} mismatch with view_manifest.json: {man.get(k)!r} != {vman.get(k)!r}")
    if vman and man.get("protocol") != str(vman.get("protocol") or BENCHMARK_PROTOCOL_V1):
        errors.append(f"manifest protocol mismatch with view_manifest.json: {man.get('protocol')!r} != {vman.get('protocol')!r}")
    if lock.get("rubric_sha256") is not None or man.get("rubric_sha256") is not None:
        if man.get("rubric_sha256") != lock.get("rubric_sha256"):
            errors.append(f"manifest rubric_sha256 mismatch with basis.lock.json: {man.get('rubric_sha256')!r} != {lock.get('rubric_sha256')!r}")
    if man.get("basis_lock_sha256") != chk.get("basis_lock_sha256"):
        errors.append("manifest basis_lock_sha256 mismatch")
    if man.get("basis_file_sha256") is not None and man.get("basis_file_sha256") != lock.get("basis_sha256"):
        errors.append("manifest basis_file_sha256 mismatch")
    if man.get("order_independently_verified") != chk.get("order_independently_verified"):
        errors.append("manifest order_independently_verified mismatch with independent check")
    if man.get("independence_status") is not None and man.get("independence_status") != chk.get("independence_status"):
        errors.append("manifest independence_status mismatch with independent check")
    if man_proto in ALLOWED_PROTOCOLS:
        exp_rubric, exp_policy, _ = _protocol_spec(man_proto)
        if man.get("verification_policy") != exp_policy or lock.get("verification_policy") != exp_policy:
            errors.append("legacy v9 snapshot: retained read-only, not verified under current rules")
        if man.get("rubric_version") != exp_rubric:
            errors.append(f"manifest rubric_version {man.get('rubric_version')!r} != expected {exp_rubric!r}")
    else:
        errors.append("legacy v9 snapshot: retained read-only, not verified under current rules")
    if man.get("judges") != chk.get("judges"):
        errors.append("judge metadata mismatch on independent readback")
    if man.get("task_version") != lock.get("task_version"):
        errors.append("manifest task_version mismatch")
    for sp in _discover_scores_files(sdir):
        try:
            if parse_iso_utc(read_json(sp).get("scored_at", "")) > parse_iso_utc(man.get("sealed_at", "")):
                errors.append("scoring occurs after sealing")
        except (ValueError, TypeError):
            errors.append("invalid scoring or sealing timestamp")
        if (sed := str(read_json(sp).get("edition_id") or "").strip()) and man.get("edition_id") != sed:
            errors.append(f"manifest edition_id ({man.get('edition_id')!r}) mismatch with {sp.relative_to(sdir).as_posix()} ({sed!r})")

    if not errors:
        try:
            _verify_revision(sdir, man, lock, [read_json(p) for p in _discover_scores_files(sdir)],
                             _parent_root or sdir.parent, _seen | {sdir.resolve()})
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            errors.append(f"invalid revision: {exc}")
    return {
        "ok": not errors, "schema": METHOD_MANIFEST_SCHEMA, "protocol": man_proto, "edition_id": man.get("edition_id"), "case_id": man.get("case_id"),
        "run_id": man.get("run_id"), "basis_version": man.get("basis_version"), "files_checked": len(exp_out),
        "independence_status": chk["independence_status"], "order_independently_verified": chk["order_independently_verified"],
        "judges": chk.get("judges", []), "warnings": chk["warnings"], "errors": errors,
    }
