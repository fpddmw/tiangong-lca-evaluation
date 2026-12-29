"""Cross-method comparison, synthesis and BAE verification. Preserve the public review SDK."""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..versions import (  # noqa: F401 -- current protocol exports
    BENCHMARK_PROTOCOL,
    CURRENT_PROTOCOL,
    REQUIRED_ASPECTS,
    RUBRIC_VERSION,
    VERIFICATION_POLICY,
)
from .io import parse_iso_utc, read_json, require, safe_subpath, sha256_file, utc_now, write_json
from .method import (  # noqa: F401 -- existing public review API
    ALLOWED_COVERAGE_DISPOSITIONS,
    BASIS_LOCK_SCHEMA,
    CALIBRATION_SCHEMA,
    METHOD_MANIFEST_SCHEMA,
    _available_at_cutoff,
    _discover_scores_files,
    _responsibilities,
    check_method_evaluation,
    lock_assessment_basis,
    seal_method_evaluation,
    verify_method_bundle,
)
from .ratings import (  # noqa: F401 -- existing public review API
    ALLOWED_CONFIDENCES,
    ALLOWED_DIAGNOSTIC_STATES,
    ALLOWED_INDEPENDENCE_MODES,
    ALLOWED_INDEPENDENCE_STATUSES,
    ALLOWED_OBSERVATION_RELATIONS,
    ALLOWED_RATING_STATUSES,
    ALLOWED_RECORD_KINDS,
    ALLOWED_TRACE_OBS,
    CAPABILITY_DIAGNOSTIC_KEYS,
    JUDGE_HANDOFF_SCHEMA,
    SCORES_SCHEMA,
    VALID_ANCHORS,
    VALID_SCORES,
    _section_body,
    expected_anchor_for_score,
    is_valid_5pt_score,
    parse_markdown_sections,
)
from .views import _HOST_PATH_RE, ALLOWED_SCOPE_STATUSES

COMPARISON_SCHEMA = "lca-bench-comparison/1"
COMPARISON_MANIFEST_SCHEMA = "lca-bench-comparison-manifest/1"
SYNTHESIS_SCHEMA = "lca-bench-synthesis/1"
BAE_CANDIDATE_SCHEMA = "lca-bench-bae-candidate/1"

ALLOWED_QUESTION_PROVENANCES: Tuple[str, ...] = (
    "commission",
    "method_a",
    "method_b",
    "both",
    "method_discovery",
    "enterprise_physics",
    "cross_method_conflict",
    "reviewer",
    "reviewer_probe",
)
ALLOWED_COMPARISON_CONCLUSIONS = (
    "method_a_clear_advantage", "method_a_limited_advantage",
    "method_b_clear_advantage", "method_b_limited_advantage",
    "comparable", "mixed_no_unified_ranking", "insufficient_evidence", "not_comparable",
)
ALLOWED_PAIRWISE_OUTCOMES: Tuple[str, ...] = (
    "run_a_better",
    "run_b_better",
    "substantially_equivalent",
    "mixed_strengths",
    "insufficient_evidence",
)
ALLOWED_R11_DISCOVERY_TYPES: Tuple[str, ...] = (
    "new_fact",
    "shared_blind_spot",
    "missed_evidence",
    "disputed_evidence",
)
ALLOWED_BAE_CANDIDATE_STATUSES = ("candidate", "confirmed", "challenged", "superseded")
ALLOWED_BAE_ORIGINS = ("method_discovery", "judge_new_discovery", "comparative_pooling")

def _resolve(root: Path, raw: str) -> Path:
    return Path(raw) if Path(raw).is_absolute() else (root / raw).resolve()


def _edition_scope_status(frozen: Dict[str, Any]) -> Dict[str, str]:
    raw_ss = frozen.get("scope_status") if isinstance(frozen.get("scope_status"), dict) else {}
    ed_req, claim_ids, indicators = _responsibilities(frozen)
    items_by_dim = {"products": ed_req, "claims": claim_ids, "indicators": indicators}
    out: Dict[str, str] = {}
    for dim, lst in items_by_dim.items():
        if dim in raw_ss and raw_ss[dim] in ALLOWED_SCOPE_STATUSES:
            out[dim] = raw_ss[dim]
        else:
            out[dim] = "specified" if lst else "unknown"
    return out


def _local_report_ref(ref: str, filename: str, sections: Dict[str, str]) -> bool:
    path, _, anchor = ref.partition("#")
    return path in ("", filename) and bool(_section_body(sections.get(anchor, "")))


def seal_comparison_bundle(comp_dir: Path, *, base_dir: Optional[Path] = None) -> Dict[str, Any]:
    cdir = Path(comp_dir)
    ver = verify_comparison_bundle(cdir, base_dir=base_dir)
    require(ver["ok"], "cannot seal comparison bundle: " + "; ".join(ver["errors"][:6]))
    manifest = {
        "schema": COMPARISON_MANIFEST_SCHEMA, "protocol": ver["protocol"], "case_id": ver.get("case_id"), "sealed_at": utc_now(),
        "edition_digests": ver["edition_digests"],
        "files": {"comparison.json": sha256_file(cdir / "comparison.json"), "comparison.md": sha256_file(cdir / "comparison.md")},
    }
    write_json(cdir / "comparison.manifest.json", manifest)
    return manifest


def verify_comparison_bundle(comp_dir: Path, *, base_dir: Optional[Path] = None, require_seal: bool = False) -> Dict[str, Any]:
    """Verify comparison index + report, distinct verified editions, frozen denominators, and R11 cutoff bounds."""
    cdir = Path(comp_dir)
    if cdir.is_symlink() or not cdir.is_dir() or not (cdir / "comparison.json").is_file():
        return {"ok": False, "schema": COMPARISON_SCHEMA, "errors": ["missing comparison.json"]}
    doc, cm_p, errors = read_json(cdir / "comparison.json"), cdir / "comparison.md", []
    csecs: Dict[str, str] = {}
    if not cm_p.is_file() or not cm_p.read_text(encoding="utf-8").strip():
        errors.append("missing or empty comparison.md")
    else:
        csecs = parse_markdown_sections(cm_p.read_text(encoding="utf-8"))
    if require_seal and not (cdir / "comparison.manifest.json").is_file():
        errors.append("tabulate requires sealed comparison")
    cman: Optional[Dict[str, Any]] = None
    if (cdir / "comparison.manifest.json").is_file():
        cman = read_json(cdir / "comparison.manifest.json")
        if set(cman.get("files", {})) != {"comparison.json", "comparison.md"}:
            errors.append("comparison manifest missing bound files")
        if cman.get("schema") != COMPARISON_MANIFEST_SCHEMA:
            errors.append("invalid comparison.manifest.json schema")
        else:
            for fn, exp_sha in (cman.get("files") or {}).items():
                fp = safe_subpath(cdir, fn)
                if not fp.is_file() or sha256_file(fp) != exp_sha:
                    errors.append(f"comparison file tampered after seal: {fn}")

    comp_proto = doc.get("protocol")
    if doc.get("schema") != COMPARISON_SCHEMA or comp_proto != CURRENT_PROTOCOL:
        errors.append("invalid comparison schema/protocol")
    if cman is not None and cman.get("protocol") != comp_proto:
        errors.append(f"comparison.manifest.json protocol ({cman.get('protocol')!r}) mismatches comparison.json ({comp_proto!r})")

    if doc.get("conclusion") not in ALLOWED_COMPARISON_CONCLUSIONS:
        errors.append(f"invalid conclusion: {doc.get('conclusion')!r}")
    if not str(doc.get("conclusion_summary") or "").strip():
        errors.append("missing conclusion_summary")

    comm = doc.get("common_commission")
    if not isinstance(comm, dict):
        errors.append("missing common_commission")

    editions = doc.get("compared_editions") or []
    if not isinstance(editions, list) or len(editions) < 2:
        errors.append("compared_editions requires at least 2 sealed editions")

    root = Path(base_dir) if base_dir is not None else cdir
    def _resolve_comp_ref(raw: str) -> Path:
        cand = _resolve(root, raw)
        if not cand.exists() and root != cdir:
            alt = _resolve(cdir, raw)
            if alt.exists():
                return alt
        return cand
    verified, by_ed_id, edition_digests = [], {}, {}
    seen_runs, seen_ed_ids, seen_paths, seen_shas, case_ids = set(), set(), set(), set(), set()
    frozen_commissions: List[Tuple[int, Dict[str, Any], Dict[str, str]]] = []
    ed_sealed_dts: List[Tuple[str, datetime]] = []
    for idx, ed in enumerate(editions if isinstance(editions, list) else []):
        ep_raw = ed.get("edition_path") if isinstance(ed, dict) else None
        if not ep_raw:
            errors.append(f"compared_editions[{idx}] missing edition_path")
            continue
        ep = _resolve_comp_ref(ep_raw)
        ver = verify_method_bundle(ep)
        if not ver["ok"]:
            errors.append(f"compared_editions[{idx}] failed verify: {'; '.join(ver['errors'][:3])}")
            continue
        man, man_sha = read_json(ep / "manifest.json"), sha256_file(ep / "manifest.json")
        if man.get("protocol") != comp_proto:
            errors.append(f"compared_editions[{idx}] protocol {man.get('protocol')!r} mismatches comparison protocol {comp_proto!r}")
        for fld, got in (("manifest_sha256", man_sha), ("run_id", man.get("run_id")), ("edition_id", man.get("edition_id"))):
            if ed.get(fld) and got != ed[fld]:
                errors.append(f"compared_editions[{idx}] {fld} mismatch")
        rkey, eid, rpath = (str(man["case_id"]), str(man["run_id"])), str(man["edition_id"]), str(ep.resolve())
        if rkey in seen_runs or eid in seen_ed_ids or rpath in seen_paths or man_sha in seen_shas:
            errors.append(f"compared_editions[{idx}]: self-comparison or duplicate edition rejected ({man['run_id']}/{eid})")
            continue
        seen_runs.add(rkey); seen_ed_ids.add(eid); seen_paths.add(rpath); seen_shas.add(man_sha); case_ids.add(str(man["case_id"]))
        if (ep / "view" / "commission.json").is_file():
            frozen = read_json(ep / "view/commission.json")
            frozen_commissions.append((idx, frozen, _edition_scope_status(frozen)))
        else:
            errors.append(f"compared_editions[{idx}] missing frozen commission")
        verified.append({"case_id": man["case_id"], "run_id": man["run_id"], "edition_id": eid, "path": str(ep)})
        by_ed_id[eid] = (ep, man)
        edition_digests[eid] = man_sha
        if man.get("sealed_at"):
            try:
                ed_sealed_dts.append((eid, parse_iso_utc(str(man["sealed_at"]))))
            except ValueError:
                errors.append(f"compared_editions[{idx}] invalid sealed_at in edition manifest")

    if isinstance(comm, dict):
        # The frozen commissions determine the denominator. An author cannot turn a
        # discovered question into a requirement by filling an otherwise open list.
        needs_compared_questions = False
        common_scope = comm.get("scope_status", {})
        if not isinstance(common_scope, dict):
            errors.append("invalid common_commission.scope_status")
            common_scope = {}
        for pos, (dim, key, aliases) in enumerate((
            ("products", "mandatory_products", "product_mapping"),
            ("claims", "mandatory_claims", "claim_mapping"),
            ("indicators", "required_indicators", "indicator_mapping"),
        )):
            declared = comm.get(key, [])
            evaluated = comm.get(f"evaluated_denominator_{dim}", declared)
            mapping = comm.get(aliases, {})
            if not isinstance(mapping, dict) or not all(
                isinstance(items, list) and all(isinstance(i, str) and i.strip() for i in items)
                for items in (declared, evaluated)
            ):
                errors.append(f"invalid comparison denominator: {key}")
                continue
            scopes = {scope[dim] for _, _, scope in frozen_commissions}
            needs_compared_questions |= scopes != {"specified"}
            if dim in common_scope and (len(scopes) != 1 or common_scope[dim] != next(iter(scopes))):
                errors.append(f"common_commission.scope_status.{dim} differs from frozen scopes")
            required = set()
            for idx, frozen, scope in frozen_commissions:
                items = _responsibilities(frozen)[pos]
                if scope[dim] != "specified":
                    if items:
                        errors.append(f"compared_editions[{idx}] has {key} in {scope[dim]} scope")
                    continue
                mapped = [mapping.get(item, item) for item in items]
                if not items or not all(isinstance(i, str) and i.strip() for i in mapped) or len(set(mapped)) != len(items):
                    errors.append(f"compared_editions[{idx}] invalid or collapsed {key} mapping")
                    continue
                required.update(mapped)
                for item, alias in zip(items, mapped):
                    if alias not in declared or alias not in evaluated:
                        errors.append(f"compared_editions[{idx}] frozen {key} dropped: {item}")
            if extra := (set(declared) | set(evaluated)) - required:
                errors.append(f"{key} not in frozen commission: {sorted(extra)} (use compared_questions)")

        cqs = doc.get("compared_questions")
        if needs_compared_questions and (not isinstance(cqs, list) or not cqs):
            errors.append("open-scope comparison requires non-empty compared_questions list")
        elif cqs is not None:
            if not isinstance(cqs, list):
                errors.append("compared_questions must be a list")
            else:
                for qidx, q in enumerate(cqs):
                    qloc = f"compared_questions[{qidx}]"
                    if not isinstance(q, dict):
                        errors.append(f"{qloc} must be object")
                        continue
                    if not isinstance(q.get("id"), str) or not q["id"].strip():
                        errors.append(f"{qloc} missing non-empty id")
                    if not isinstance(q.get("question"), str) or not q["question"].strip():
                        errors.append(f"{qloc} missing non-empty question")
                    if q.get("provenance") not in ALLOWED_QUESTION_PROVENANCES:
                        errors.append(f"{qloc} invalid provenance: {q.get('provenance')!r}")
                    qref = str(q.get("report_ref") or "").strip()
                    if not _local_report_ref(qref, "comparison.md", csecs):
                        errors.append(f"{qloc} broken or empty report_ref: {qref!r}")

    if len(verified) < 2:
        errors.append("compared_editions requires at least 2 distinct verified runs")
    if len(case_ids) > 1:
        errors.append(f"same-case comparison mixes multiple case_ids: {sorted(case_ids)}")
    elif len(case_ids) == 1 and doc.get("case_id") and next(iter(case_ids)) != doc.get("case_id"):
        errors.append(f"comparison case_id ({doc.get('case_id')!r}) mismatches editions ({next(iter(case_ids))!r})")

    rref = str(doc.get("report_ref") or "").strip()
    if rref and not _local_report_ref(rref, "comparison.md", csecs):
        errors.append(f"broken or empty comparison report_ref: {rref!r}")

    verified_run_ids = {str(v["run_id"]) for v in verified}
    if "pairwise_outcomes" in doc and doc["pairwise_outcomes"] is not None:
        pw_list = doc["pairwise_outcomes"]
        if not isinstance(pw_list, list):
            errors.append("pairwise_outcomes must be a list")
        else:
            seen_pairs = set()
            for pidx, pw in enumerate(pw_list):
                ploc = f"pairwise_outcomes[{pidx}]"
                if not isinstance(pw, dict):
                    errors.append(f"{ploc} must be object")
                    continue
                ra = str(pw.get("run_a") or "").strip()
                rb = str(pw.get("run_b") or "").strip()
                if not ra or not rb or ra == rb:
                    errors.append(f"{ploc} requires two distinct non-empty run_a and run_b")
                    continue
                if verified_run_ids and (ra not in verified_run_ids or rb not in verified_run_ids):
                    errors.append(f"{ploc} references run outside verified compared_editions: ({ra!r}, {rb!r})")
                pkey = tuple(sorted((ra, rb)))
                if pkey in seen_pairs:
                    errors.append(f"{ploc} duplicate pairwise entry for runs {pkey}")
                seen_pairs.add(pkey)
                if pw.get("outcome") not in ALLOWED_PAIRWISE_OUTCOMES:
                    errors.append(f"{ploc} invalid outcome: {pw.get('outcome')!r}")
                if not isinstance(pw.get("summary"), str) or not pw["summary"].strip():
                    errors.append(f"{ploc} missing non-empty summary")
                pref = str(pw.get("report_ref") or "").strip()
                if pref and not _local_report_ref(pref, "comparison.md", csecs):
                    errors.append(f"{ploc} broken or empty report_ref: {pref!r}")

    if "r11_discoveries" in doc and doc["r11_discoveries"] is not None:
        disc_list = doc["r11_discoveries"]
        if not isinstance(disc_list, list):
            errors.append("r11_discoveries must be a list")
        else:
            for didx, disc in enumerate(disc_list):
                dloc = f"r11_discoveries[{didx}]"
                if not isinstance(disc, dict):
                    errors.append(f"{dloc} must be object")
                    continue
                if any(k in disc for k in ("score", "fault_count", "error_count", "penalty")):
                    errors.append(f"{dloc} must record scientific facts or blind spots, not fault counts or scores")
                kind = disc.get("kind", "new_fact")
                if kind not in ALLOWED_R11_DISCOVERY_TYPES:
                    errors.append(f"{dloc} invalid kind: {kind!r}")
                if not isinstance(disc.get("summary"), str) or not disc["summary"].strip():
                    errors.append(f"{dloc} missing non-empty summary")
                dref = str(disc.get("report_ref") or "").strip()
                if dref and not _local_report_ref(dref, "comparison.md", csecs):
                    errors.append(f"{dloc} broken or empty report_ref: {dref!r}")

    if "shared_blind_spots" in doc and doc["shared_blind_spots"] is not None:
        sbs = doc["shared_blind_spots"]
        if not isinstance(sbs, list):
            errors.append("shared_blind_spots must be a list")
        else:
            for sidx, item in enumerate(sbs):
                if isinstance(item, str):
                    if not item.strip():
                        errors.append(f"shared_blind_spots[{sidx}] cannot be empty")
                elif isinstance(item, dict):
                    if not isinstance(item.get("summary"), str) or not item["summary"].strip():
                        errors.append(f"shared_blind_spots[{sidx}] missing non-empty summary")
                else:
                    errors.append(f"shared_blind_spots[{sidx}] must be string or object")

    for idx, cal in enumerate(doc.get("calibrations") or []):
        if not isinstance(cal, dict) or cal.get("schema") != CALIBRATION_SCHEMA:
            errors.append(f"calibrations[{idx}] invalid schema")
            continue
        for k in ("original_edition_id", "witness_source", "witness_published_at", "rationale"):
            if not str(cal.get(k) or "").strip():
                errors.append(f"calibrations[{idx}] missing {k}")
        aff = cal.get("affected_aspects")
        if aff != ["overall"]:
            errors.append(f"calibrations[{idx}] requires non-empty valid affected_aspects")

        orig_id = str(cal.get("original_edition_id") or "").strip()
        orig_entry = by_ed_id.get(orig_id)
        if orig_entry is None:
            errors.append(f"calibrations[{idx}]: original_edition_id {orig_id!r} not found among verified sealed editions")

        witness_dt: Optional[datetime] = None
        if str(cal.get("witness_published_at") or "").strip():
            try:
                witness_dt = parse_iso_utc(str(cal["witness_published_at"]))
            except ValueError as exc:
                errors.append(f"calibrations[{idx}] invalid witness_published_at: {exc}")

        avail = cal.get("available_in_original_boundary")
        if not isinstance(avail, bool):
            errors.append(f"calibrations[{idx}] requires boolean available_in_original_boundary")
        elif not avail:
            if cal.get("revised_edition_id") or cal.get("revised_edition_path"):
                errors.append(f"calibrations[{idx}]: post-hoc witness cannot revise original method score")
        else:
            if not str(cal.get("availability_verification_basis") or cal.get("boundary_verification") or "").strip():
                errors.append(f"calibrations[{idx}]: available_in_original_boundary=True requires availability_verification_basis")
            if orig_entry is not None and witness_dt is not None:
                orig_ep, orig_man = orig_entry
                orig_comm = read_json(orig_ep / "view" / "commission.json") if (orig_ep / "view" / "commission.json").is_file() else {}
                try:
                    _available_at_cutoff(cal, orig_comm, orig_man)
                except ValueError as exc:
                    errors.append(f"calibrations[{idx}] invalid cutoff/sealed_at: {exc}")

        rev_id, rev_path = str(cal.get("revised_edition_id") or "").strip(), str(cal.get("revised_edition_path") or "").strip()
        if rev_id or rev_path:
            if not rev_id or not rev_path:
                errors.append(f"calibrations[{idx}]: revised_edition_id and revised_edition_path must both be provided")
            else:
                rp = _resolve_comp_ref(rev_path)
                if not verify_method_bundle(rp)["ok"]:
                    errors.append(f"calibrations[{idx}] revised edition failed verify")
                elif orig_entry is not None:
                    _, orig_man = orig_entry
                    revision_sha = sha256_file(rp / "manifest.json")
                    if edition_digests.setdefault(rev_id, revision_sha) != revision_sha:
                        errors.append(f"calibrations[{idx}] conflicting edition ID")
                    rman, rlock = read_json(rp / "manifest.json"), read_json(rp / "evidence" / "basis.lock.json")
                    if rman.get("protocol") != comp_proto:
                        errors.append(f"calibrations[{idx}] revised edition protocol {rman.get('protocol')!r} mismatches comparison protocol {comp_proto!r}")
                    if rman.get("edition_id") != rev_id:
                        errors.append(f"calibrations[{idx}] revised_edition_id mismatch")
                    if rman.get("case_id") != orig_man.get("case_id") or rman.get("run_id") != orig_man.get("run_id"):
                        errors.append(f"calibrations[{idx}] revised edition case_id/run_id mismatch with original")
                    if (rlock.get("parent_revision") or {}).get("parent_basis_lock_sha256") != orig_man.get("basis_lock_sha256"):
                        errors.append(f"calibrations[{idx}] revised edition parent_basis_lock_sha256 does not link to original")
                    if (rp / "evidence/calibration.json").is_file():
                        witness = read_json(rp / "evidence/calibration.json")
                        for key in ("original_edition_id", "witness_source", "witness_published_at", "availability_verification_basis"):
                            if witness.get(key) != cal.get(key):
                                errors.append(f"calibrations[{idx}] revision witness mismatch: {key}")
                    rscores = [read_json(sp) for sp in _discover_scores_files(rp)]
                    if not any(s.get("record_kind") == "r11_calibrated" for s in rscores):
                        errors.append(f"calibrations[{idx}] revised edition must have record_kind='r11_calibrated'")
                    if not any(s.get("parent_edition_id") == orig_man.get("edition_id") for s in rscores):
                        errors.append(f"calibrations[{idx}] revised edition parent_edition_id must match original_edition_id")

    if ed_sealed_dts:
        latest_ed_id, latest_ed_dt = max(ed_sealed_dts, key=lambda x: x[1])
        if doc.get("compared_at") is not None:
            try:
                if parse_iso_utc(str(doc["compared_at"])) < latest_ed_dt:
                    errors.append(f"comparison compared_at ({doc['compared_at']}) precedes compared edition seal ({latest_ed_id})")
            except ValueError as exc:
                errors.append(f"invalid comparison compared_at: {exc}")
        if cman is not None and cman.get("sealed_at") is not None:
            try:
                if parse_iso_utc(str(cman["sealed_at"])) < latest_ed_dt:
                    errors.append(f"comparison.manifest.json sealed_at ({cman['sealed_at']}) precedes compared edition seal ({latest_ed_id})")
            except ValueError as exc:
                errors.append(f"invalid comparison.manifest.json sealed_at: {exc}")

    if cman is not None:
        if cman.get("case_id") != doc.get("case_id") or cman.get("edition_digests") != edition_digests:
            errors.append("comparison case or sealed edition digest mismatch")
    return {"ok": not errors, "schema": COMPARISON_SCHEMA, "protocol": comp_proto, "case_id": doc.get("case_id"),
            "conclusion": doc.get("conclusion"), "verified_editions": verified,
            "edition_digests": edition_digests, "errors": errors}


def verify_synthesis_bundle(synth_dir: Path, *, base_dir: Optional[Path] = None) -> Dict[str, Any]:
    sdir = Path(synth_dir)
    if sdir.is_symlink() or not sdir.is_dir() or not (sdir / "synthesis.json").is_file():
        return {"ok": False, "schema": SYNTHESIS_SCHEMA, "errors": ["missing synthesis.json"]}
    doc, sm_p, errors = read_json(sdir / "synthesis.json"), sdir / "synthesis.md", []
    if not sm_p.is_file() or not sm_p.read_text(encoding="utf-8").strip():
        errors.append("missing or empty synthesis.md")
    if doc.get("schema") != SYNTHESIS_SCHEMA:
        errors.append("invalid synthesis schema")
    doc_proto = doc.get("protocol", CURRENT_PROTOCOL)
    if doc_proto != CURRENT_PROTOCOL:
        errors.append(f"invalid synthesis protocol: {doc_proto!r}")
    declared = {str(c.get("case_id") or "") for c in (doc.get("cases") or []) if isinstance(c, dict) and c.get("case_id")}
    if len(declared) < 2:
        errors.append("cross-case synthesis requires at least 2 distinct cases")
    ed_refs = doc.get("edition_refs")
    if not isinstance(ed_refs, list) or len(ed_refs) < 2:
        errors.append("cross-case synthesis requires at least 2 verified edition_refs")
        ed_refs = []
    root, verified_cases = Path(base_dir) if base_dir is not None else sdir, set()
    verified_by_eid: Dict[str, Dict[str, Any]] = {}
    verified_by_path: Dict[str, Dict[str, Any]] = {}
    ref_mkey_by_eid: Dict[str, str] = {}
    top_mkey = doc.get("cross_case_method_key")
    if top_mkey is None:
        top_mkey = doc.get("method_group_key")
    if doc.get("method_group_key", top_mkey) != top_mkey:
        errors.append("conflicting method_group_key and cross_case_method_key")
    if top_mkey is not None:
        if not isinstance(top_mkey, str) or not top_mkey.strip():
            errors.append("synthesis cross_case_method_key must be a non-empty string")
            top_mkey = None
    for idx, ref in enumerate(ed_refs):
        ep_raw = ref.get("edition_path") if isinstance(ref, dict) else (str(ref) if isinstance(ref, str) else "")
        if not ep_raw or not ep_raw.strip():
            errors.append(f"edition_refs[{idx}] missing edition_path")
            continue
        edition = _resolve(root, ep_raw)
        ver = verify_method_bundle(edition)
        if not ver["ok"]:
            errors.append(f"edition_refs[{idx}] failed verify: {'; '.join(ver['errors'][:3])}")
        elif ver.get("case_id"):
            verified_cases.add(str(ver["case_id"]))
            ed_man = read_json(edition / "manifest.json")
            eid = str(ver.get("edition_id") or "")
            entry = {"edition_id": eid, "ver": ver, "manifest": ed_man, "path": str(edition.resolve())}
            if eid:
                if eid in verified_by_eid:
                    errors.append(f"edition_refs[{idx}] duplicate edition_id: {eid!r}")
                verified_by_eid[eid] = entry
            verified_by_path[str(edition.resolve())] = entry
            if isinstance(ref, dict):
                for key in ("case_id", "run_id", "edition_id"):
                    if key in ref and ref[key] != ver.get(key):
                        errors.append(f"edition_refs[{idx}] {key} mismatch")
                if "manifest_sha256" in ref and ref["manifest_sha256"] != sha256_file(edition / "manifest.json"):
                    errors.append(f"edition_refs[{idx}] manifest digest mismatch")
                if "cross_case_method_key" in ref and ref["cross_case_method_key"] is not None:
                    rmk = ref["cross_case_method_key"]
                    if not isinstance(rmk, str) or not rmk.strip():
                        errors.append(f"edition_refs[{idx}] cross_case_method_key must be non-empty string")
                    else:
                        if top_mkey is not None and rmk != top_mkey:
                            errors.append(f"edition_refs[{idx}] cross_case_method_key ({rmk!r}) mismatches synthesis ({top_mkey!r})")
                        if eid and eid in ref_mkey_by_eid and ref_mkey_by_eid[eid] != rmk:
                            errors.append(f"edition_refs[{idx}] conflicting cross_case_method_key for edition {eid!r}")
                        elif eid:
                            ref_mkey_by_eid[eid] = rmk

    sections = parse_markdown_sections(sm_p.read_text(encoding="utf-8")) if sm_p.is_file() else {}
    if "report_ref" in doc and not _local_report_ref(str(doc["report_ref"]), "synthesis.md", sections):
        errors.append("broken synthesis report_ref")
    for idx, item in enumerate(doc.get("cases") or []):
        loc = f"cases[{idx}]"
        if not isinstance(item, dict) or not item.get("case_id"):
            errors.append(f"{loc} missing case_id")
            continue
        if "report_ref" in item and not _local_report_ref(str(item["report_ref"]), "synthesis.md", sections):
            errors.append(f"{loc} broken synthesis report_ref")
        # Edition-only references avoid hand-entered ratings. Resolve any copied
        # status or score against its own judge, never the first judge in the file.
        cited = {"judge_id", "overall_score", "overall_status"}.intersection(item)
        if not cited and not {"edition_id", "run_id", "record_kind"}.intersection(item):
            continue
        ed = verified_by_eid.get(str(item.get("edition_id") or ""))
        if not ed or any(item[k] != ed["ver"][k] for k in ("case_id", "run_id") if k in item):
            errors.append(f"{loc} edition_id does not identify this case/run")
            continue
        if not cited and "record_kind" not in item:
            continue
        docs = [read_json(s) for s in _discover_scores_files(Path(ed["path"]))]
        if "judge_id" in item:
            docs = [d for d in docs if d.get("judge_id", "default") == item["judge_id"]]
        if cited and len(docs) != 1:
            errors.append(f"{loc} rating requires one identifiable judge_id")
            continue
        for rating_doc in docs:
            if "record_kind" in item and rating_doc.get("record_kind", "original") != item["record_kind"]:
                errors.append(f"{loc} record_kind mismatch")
            rating = rating_doc["ratings"][0]
            for key in ("score", "status"):
                field = f"overall_{key}"
                if field in item and (isinstance(item[field], bool) or item[field] != rating.get(key)):
                    errors.append(f"{loc} {field} mismatch with sealed judgment")

    if "method_groups" in doc and doc["method_groups"] is not None:
        mg = doc["method_groups"]
        assigned_group: Dict[str, str] = {}
        def _check_group_items(glabel: str, gkey: str, items: Any) -> None:
            if not isinstance(items, list) or not items:
                errors.append(f"{glabel} requires non-empty edition list")
                return
            for item in items:
                eid_cand: Optional[str] = None
                if isinstance(item, dict):
                    if item.get("edition_id") and str(item["edition_id"]) in verified_by_eid:
                        eid_cand = str(item["edition_id"])
                    elif item.get("edition_path"):
                        ep_res = str(_resolve(root, str(item["edition_path"])).resolve())
                        if ep_res in verified_by_path:
                            eid_cand = verified_by_path[ep_res]["edition_id"]
                elif isinstance(item, str) and item.strip():
                    if item in verified_by_eid:
                        eid_cand = item
                    else:
                        ep_res = str(_resolve(root, item).resolve())
                        if ep_res in verified_by_path:
                            eid_cand = verified_by_path[ep_res]["edition_id"]
                if not eid_cand:
                    errors.append(f"{glabel} references unverified or unlisted edition: {item!r}")
                    continue
                if top_mkey and gkey != top_mkey:
                    errors.append(f"{glabel} method group differs from synthesis cross_case_method_key")
                if eid_cand in ref_mkey_by_eid and ref_mkey_by_eid[eid_cand] != gkey:
                    errors.append(f"{glabel} edition {eid_cand!r} cross_case_method_key mismatch ({ref_mkey_by_eid[eid_cand]!r} != {gkey!r})")
                if eid_cand in assigned_group and assigned_group[eid_cand] != gkey:
                    errors.append(f"{glabel} edition {eid_cand!r} assigned to conflicting method groups ({assigned_group[eid_cand]!r} vs {gkey!r})")
                else:
                    assigned_group[eid_cand] = gkey

        if isinstance(mg, dict):
            for gkey, gval in mg.items():
                if not isinstance(gkey, str) or not gkey.strip():
                    errors.append("method_groups key must be non-empty string")
                    continue
                gitems = gval if isinstance(gval, list) else (gval.get("edition_ids") if isinstance(gval, dict) and "edition_ids" in gval else (gval.get("editions") if isinstance(gval, dict) and "editions" in gval else (gval.get("edition_refs") if isinstance(gval, dict) else None)))
                _check_group_items(f"method_groups[{gkey!r}]", gkey, gitems)
        elif isinstance(mg, list):
            for gidx, grp in enumerate(mg):
                if not isinstance(grp, dict):
                    errors.append(f"method_groups[{gidx}] must be object")
                    continue
                gkey = str(grp.get("cross_case_method_key") or grp.get("method_key") or grp.get("key") or "").strip()
                if not gkey:
                    errors.append(f"method_groups[{gidx}] missing cross_case_method_key")
                    continue
                gitems = grp.get("edition_ids") if "edition_ids" in grp else (grp.get("editions") if "editions" in grp else grp.get("edition_refs"))
                _check_group_items(f"method_groups[{gidx}]", gkey, gitems)
        else:
            errors.append("method_groups must be a list or dict")

    if verified_cases - declared:
        errors.append("verified editions include undeclared cases")
    if missing_cases := sorted(declared - verified_cases):
        errors.append(f"declared cases lack verified sealed edition_refs: {missing_cases}")
    if len(verified_cases) < 2:
        errors.append("verified edition_refs must cover at least 2 distinct cases")
    return {"ok": not errors, "schema": SYNTHESIS_SCHEMA, "protocol": doc_proto, "case_count": len(verified_cases), "errors": errors}


def verify_bae_candidate(candidate_path: Path, *, base_dir: Optional[Path] = None) -> Dict[str, Any]:
    cp = Path(candidate_path)
    if cp.is_symlink() or not cp.is_file():
        return {"ok": False, "schema": BAE_CANDIDATE_SCHEMA, "errors": ["missing BAE candidate file"]}
    doc, errors = read_json(cp), []
    if doc.get("schema") != BAE_CANDIDATE_SCHEMA:
        errors.append("invalid BAE candidate schema")
    if doc.get("status") not in ALLOWED_BAE_CANDIDATE_STATUSES:
        errors.append(f"invalid status: {doc.get('status')!r}")
    if doc.get("knowledge_origin") not in ALLOWED_BAE_ORIGINS:
        errors.append(f"invalid knowledge_origin: {doc.get('knowledge_origin')!r}")
    if doc.get("pre_fed_to_blind_judge") is True:
        errors.append("BAE candidate must never be pre_fed_to_blind_judge")
    for k in ("candidate_id", "problem", "allowed_information_boundary", "key_constraints"):
        if not doc.get(k) or (isinstance(doc[k], str) and not doc[k].strip()):
            errors.append(f"missing {k}")
    ev_refs = doc.get("evidence_refs")
    if not isinstance(ev_refs, list) or not ev_refs:
        errors.append("evidence_refs must be a non-empty list")
    else:
        for idx, ref in enumerate(ev_refs):
            s = str(ref or "").strip()
            if not s or ".." in s or _HOST_PATH_RE.search(s):
                errors.append(f"evidence_refs[{idx}] invalid or exposes host/traversal path: {ref!r}")
                continue
            try:
                evidence = safe_subpath(base_dir or cp.parent, s.split("#", 1)[0])
                require(evidence.is_file(), "missing evidence file")
            except ValueError as exc:
                errors.append(f"evidence_refs[{idx}]: {exc}")
    if doc.get("status") == "confirmed":
        hc = doc.get("human_confirmation")
        if not isinstance(hc, dict) or not str(hc.get("confirmed_by") or "").strip() or not str(hc.get("basis") or "").strip():
            errors.append("confirmed BAE requires human_confirmation object with confirmed_by, confirmed_at, and basis")
        else:
            try:
                parse_iso_utc(str(hc.get("confirmed_at") or ""))
            except ValueError as exc:
                errors.append(f"human_confirmation.confirmed_at invalid: {exc}")
    return {"ok": not errors, "schema": BAE_CANDIDATE_SCHEMA, "candidate_id": doc.get("candidate_id"), "status": doc.get("status"), "knowledge_origin": doc.get("knowledge_origin"), "errors": errors}
