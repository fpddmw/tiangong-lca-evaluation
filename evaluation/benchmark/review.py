"""Layer 3 (lca-bench-method/1 & lca-bench-method/2) basis lock, structural check, atomic seal, and independent verification.

Checks ONLY objective structural invariants (anchors, SHA-256 locks, 13-point/missing enums, prose-vs-JSON
score/status alignment, substantive rationale beyond bare score lines, L2 coverage IDs, UTC ordering,
3-state independence honesty, mandatory denominators, and R11 cutoff boundaries). Never uses word-count
or keyword policing on scientific prose, never derives/overrides scores or winners, never coerces U/N/A.
"""

import math
import os
import re
import shutil
import stat
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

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
from .views import _HOST_PATH_RE, ALLOWED_SCOPE_STATUSES, METHOD_VIEW_SCHEMA, verify_view_files_on_disk

BENCHMARK_PROTOCOL = "lca-bench-method/1"
BENCHMARK_PROTOCOL_V2 = "lca-bench-method/2"
ALLOWED_PROTOCOLS: Tuple[str, ...] = (BENCHMARK_PROTOCOL, BENCHMARK_PROTOCOL_V2)
RUBRIC_VERSION = "lca-method-rubric/1.0"
RUBRIC_VERSION_V2 = "lca-method-rubric/2.0"

BASIS_LOCK_SCHEMA = "lca-bench-basis-lock/1"
JUDGE_HANDOFF_SCHEMA = "lca-bench-judge-handoff/1"
SCORES_SCHEMA = "lca-bench-scores/1"
METHOD_MANIFEST_SCHEMA = "lca-bench-method/1"
COMPARISON_SCHEMA = "lca-bench-comparison/1"
COMPARISON_MANIFEST_SCHEMA = "lca-bench-comparison-manifest/1"
CALIBRATION_SCHEMA = "lca-bench-calibration/1"
SYNTHESIS_SCHEMA = "lca-bench-synthesis/1"
BAE_CANDIDATE_SCHEMA = "lca-bench-bae-candidate/1"

REQUIRED_ASPECTS: Tuple[str, ...] = ("M1", "M2", "M3", "M4", "M5", "M6", "overall")
REQUIRED_ASPECTS_V2: Tuple[str, ...] = ("overall",)
CAPABILITY_ASPECTS: Tuple[str, ...] = ("M1", "M2", "M3", "M4", "M5", "M6")
CAPABILITY_DIAGNOSTIC_KEYS: Tuple[str, ...] = (
    "information_discovery_use",
    "physical_modeling_linking",
    "enterprise_multi_product",
    "verification_feedback",
    "epistemic_boundaries_claims",
)
ALLOWED_DIAGNOSTIC_STATES: Tuple[str, ...] = ("solid", "bounded_gap", "decisive_flaw", "U", "N/A")
ALLOWED_OBSERVATION_RELATIONS: Dict[str, Tuple[str, ...]] = {
    "question_retention": ("supported", "violated", "pass", "U", "N/A"),
    "quantity_alignment": ("supported", "violated", "pass", "U", "N/A"),
    "verification_discriminability": ("supported", "violated", "strong", "weak", "U", "N/A"),
    "claim_support": (
        "target_aligned",
        "appropriately_bounded",
        "bounded_uncalibrated",
        "missed_available_evidence",
        "constraint_mismatched",
        "unsupported_overclaim",
        "omitted",
        "indeterminate",
    ),
    "enterprise_linkage": ("supported", "violated", "partial", "U", "N/A"),
    "conflict_handling": ("preserved_in_range", "resolved_with_basis", "silent_drop", "none", "U", "N/A"),
    "longitudinal_gain": ("substantial", "partial", "none", "N/A", "U"),
    "longitudinal_collateral": ("none", "localized", "severe", "N/A", "U"),
    "longitudinal_retention": ("preserved", "partial_loss", "regressed", "N/A", "U"),
}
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
VALID_SCORES: Tuple[float, ...] = (0.0, 0.3, 0.7, 1.0, 1.3, 1.7, 2.0, 2.3, 2.7, 3.0, 3.3, 3.7, 4.0)
_VALID_SCORE_SET = frozenset(VALID_SCORES)
VALID_ANCHORS: Tuple[int, ...] = (0, 1, 2, 3, 4)

ALLOWED_RATING_STATUSES = ("rated", "U", "N/A", "unreviewed")
ALLOWED_CONFIDENCES = ("high", "medium", "low")
ALLOWED_INDEPENDENCE_MODES = ("clean_context", "same_context", "heterogeneous_judge")
ALLOWED_INDEPENDENCE_STATUSES = ("same_context", "declared_independent", "verifiably_independent")
_INDEPENDENCE_RANK = {"same_context": 0, "declared_independent": 1, "verifiably_independent": 2}
_MANUAL_PROOF_TYPES = frozenset({"manual", "self_declared", "self_reported", "unverified", "none"})
ALLOWED_RECORD_KINDS = ("original", "r11_calibrated", "evidence_revised")
ALLOWED_TRACE_OBS = ("full", "partial", "none")
ALLOWED_COVERAGE_DISPOSITIONS = (
    "investigated", "merged_root_cause", "external_limit_confirmed",
    "not_applicable_explained", "l2_challenged", "unobservable_attribution", "unreviewed",
)
ALLOWED_COMPARISON_CONCLUSIONS = (
    "method_a_clear_advantage", "method_a_limited_advantage",
    "method_b_clear_advantage", "method_b_limited_advantage",
    "comparable", "mixed_no_unified_ranking", "insufficient_evidence", "not_comparable",
)
ALLOWED_BAE_CANDIDATE_STATUSES = ("candidate", "confirmed", "challenged", "superseded")
ALLOWED_BAE_ORIGINS = ("method_discovery", "judge_new_discovery", "comparative_pooling")

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_EXPLICIT_ANCHOR_RE = re.compile(r"\{#([A-Za-z0-9_.:-]+)\}\s*$")
_HTML_ANCHOR_RE = re.compile(r'<a\s+(?:id|name)=["\']([A-Za-z0-9_.:-]+)["\']\s*>\s*</a>', re.I)
_FINDING_ID_RE = re.compile(r"\b(F\d{2,4}[A-Za-z0-9_-]*)\b")
_PROSE_SCORE_RE = re.compile(r"(?:最终评分|评定分数|最终档位|Final\s+Score|Score)\s*(?:\*\*)?\s*[:：]\s*[`*]?\s*(-?\d+(?:\.\d+)?)\s*[`*]?", re.I)
_PROSE_STATUS_RE = re.compile(r"(?:评定状态|评分状态|状态|Status)\s*(?:\*\*)?\s*[:：]\s*[`*]?\s*(U|N/A|unreviewed|rated)(?![A-Za-z0-9_/])", re.I)
_PROSE_ADJ_LOWER_RE = re.compile(r"(?:相邻低档|Adjacent\s+lower)\s*(?:\*\*)?\s*(?:[:：]|[（(])\s*(?:\*\*)?\s*[`*]*\s*(-?\d+(?:\.\d+)?)", re.I)
_PROSE_ADJ_HIGHER_RE = re.compile(r"(?:相邻高档|Adjacent\s+higher)\s*(?:\*\*)?\s*(?:[:：]|[（(])\s*(?:\*\*)?\s*[`*]*\s*(-?\d+(?:\.\d+)?)", re.I)
# Compare explicitly labelled values only. No inference from the surrounding argument.
_PROSE_CONFIDENCE_RE = re.compile(r"(?:置信度|confidence)\s*\**\s*[:：]\s*\**\s*[`*]*(high|medium|low)\b", re.I)
_PROSE_ANCHOR_RE = re.compile(r"(?:锚点|anchor)\s*\**\s*[:：]\s*\**\s*[`*]*(\d+(?:\.\d+)?)", re.I)
_PROSE_DIAG_RE = re.compile(r"^\s*(?:[-*•]\s*)?\**\s*(?:定性态|diagnostic state)\s*\**\s*[:：]\s*\**\s*[`*]*([a-z_/]+)", re.I | re.M)
_META_LEAD_CONF_RE = re.compile(r"^\s*(?:[-*•]\s*)?\**\s*(?:置信度|confidence)\s*\**\s*[:：]\s*\**\s*[`*]*(high|medium|low)\b", re.I)
_META_LEAD_ANCHOR_RE = re.compile(r"^\s*(?:[-*•]\s*)?\**\s*(?:锚点|anchor)\s*\**\s*[:：]\s*\**\s*[`*]*(\d+(?:\.\d+)?)", re.I)
_BARE_META_LINE_RE = re.compile(r"^\s*(?:[-*•]\s*)?(?:\*\*)?\s*(?:锚点|anchor|置信度|confidence|相邻低档|相邻高档|adjacent\s+lower|adjacent\s+higher)\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*[`*]*(?:-?\d+(?:\.\d+)?|high|medium|low|无|none|null)[`*]*\s*$", re.I)
_DECL_META_RE = re.compile(r"[（(]\s*(?:锚点|anchor|置信度|confidence|无数值评分|no\s+numeric)[^）)]*[）)]", re.I)
_PUNCT_ONLY_RE = re.compile(r"^[\s\-*•:：—–·`*_|\[\]()（）,，。.;；]+$")
_NEGATION_RE = re.compile(r"(?:不含|不包含|不得|禁止|严禁|无任何|切勿|does\s+not\s+contain|without\s+any|no\s+recommended)", re.I)
_PRESCORING_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:建议|推荐|应|拟|预计|预期)(?:给[^。\n]{0,16})?(?:打|给|评为?|得分|评分)\s*[:：]?\s*[`*]?\d(?:\.\d)?\s*分?", re.I),
    re.compile(r"(?:建议评分|推荐评分|建议档位|推荐档位|最终评分|评定分数|recommended\s+score|suggested\s+score)\s*[:：]\s*[`*]?\d(?:\.\d)?", re.I),
    re.compile(r"(?:预期|建议|判定|结论为?)\s*(?:优胜|胜出|夺冠|第一名|胜过|优于他法)", re.I),
)


def _err(errors: List[Dict[str, str]], code: str, loc: str, msg: str) -> None:
    errors.append({"code": code, "location": loc, "message": msg})


def _resolve(root: Path, raw: str) -> Path:
    return Path(raw) if Path(raw).is_absolute() else (root / raw).resolve()


def _try_ts(raw: Any, errors: List[Dict[str, str]], code: str, loc: str) -> Optional[datetime]:
    try:
        return parse_iso_utc(str(raw))
    except ValueError as exc:
        _err(errors, code, loc, str(exc))
        return None


VERIFICATION_POLICY = "lca-bench-check/2"
VERIFICATION_POLICY_V2 = "lca-bench-check/3"
_DEFAULT_RUBRIC_PATH = Path(__file__).resolve().parents[2] / ".agents" / "skills" / "lca-benchmark" / "references" / "rubric.md"


def _protocol_spec(protocol: str) -> Tuple[str, str, Tuple[str, ...]]:
    if protocol == BENCHMARK_PROTOCOL:
        return RUBRIC_VERSION, VERIFICATION_POLICY, REQUIRED_ASPECTS
    if protocol == BENCHMARK_PROTOCOL_V2:
        return RUBRIC_VERSION_V2, VERIFICATION_POLICY_V2, REQUIRED_ASPECTS_V2
    raise ValueError(f"unsupported protocol: {protocol!r}")


def _dict_contains_key(obj: Any, key: str) -> bool:
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(_dict_contains_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_dict_contains_key(x, key) for x in obj)
    return False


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


def expected_anchor_for_score(score: float) -> int:
    return 4 if score == 4.0 else int(math.floor(score))


def is_valid_13pt_score(val: Any) -> bool:
    return not isinstance(val, bool) and isinstance(val, (int, float)) and math.isfinite(val) and float(val) in _VALID_SCORE_SET


def expected_adjacent_scores(score: float) -> Tuple[Optional[float], Optional[float]]:
    if not is_valid_13pt_score(score):
        raise ValueError(f"score {score!r} is not on the 13-point scale")
    idx = VALID_SCORES.index(float(score))
    lower = VALID_SCORES[idx - 1] if idx > 0 else None
    higher = VALID_SCORES[idx + 1] if idx + 1 < len(VALID_SCORES) else None
    return lower, higher


def parse_markdown_sections(md_text: str) -> Dict[str, str]:
    lines = md_text.splitlines()
    headings: List[Tuple[int, int, List[str]]] = []
    for idx, line in enumerate(lines):
        if not (m := _HEADING_RE.match(line.strip())):
            continue
        lvl, title, keys = len(m.group(1)), m.group(2).strip(), []
        for pat in (_EXPLICIT_ANCHOR_RE, _HTML_ANCHOR_RE):
            if am := pat.search(title):
                keys.append(am.group(1))
                title = pat.sub("", title).strip()
        if lead := re.match(r"^(M[1-6]|overall|F\d{2,4}[A-Za-z0-9_-]*|CH\d{2,4}|coverage)\b", title):
            keys.append(lead.group(1))
        if idx > 0 and (phm := _HTML_ANCHOR_RE.search(lines[idx - 1])):
            keys.append(phm.group(1))
        if keys:
            headings.append((idx, lvl, list(dict.fromkeys(keys))))
    sections: Dict[str, str] = {}
    for i, (start, lvl, keys) in enumerate(headings):
        end = next((nxt for nxt, nlvl, _ in headings[i + 1 :] if nlvl <= lvl), len(lines))
        body = "\n".join(lines[start:end]).strip()
        for k in keys:
            # Ambiguous anchors cannot serve as a citation.
            sections[k] = "" if k in sections else body
    return sections


def _section_body(sec_text: str) -> str:
    lines = sec_text.splitlines()
    return "\n".join(lines[1:]).strip() if len(lines) > 1 else ""


def _section_rationale(sec_text: str) -> str:
    kept: List[str] = []
    for raw in _section_body(sec_text).splitlines():
        if _BARE_META_LINE_RE.match(raw):
            continue
        line = _DECL_META_RE.sub("", _PROSE_STATUS_RE.sub("", _PROSE_SCORE_RE.sub("", raw))).strip()
        if line and not _PUNCT_ONLY_RE.match(line):
            kept.append(line)
    return "\n".join(kept).strip()


def _find_prescoring_leaks(basis_text: str) -> List[str]:
    hits: List[str] = []
    for ln, raw in enumerate(basis_text.splitlines(), 1):
        line = raw.strip()
        if line and not _NEGATION_RE.search(line) and any(p.search(line) for p in _PRESCORING_PATTERNS):
            hits.append(f"L{ln}")
    return hits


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


def _validate_handoff_structure(handoff: Any, *, lock_sha: Optional[str] = None, basis_sha: Optional[str] = None) -> Tuple[Optional[datetime], List[str]]:
    if not isinstance(handoff, dict) or not handoff:
        return None, ["empty handoff_record"]
    errs: List[str] = []
    h_dt: Optional[datetime] = None
    if not handoff.get("handed_off_at"):
        errs.append("missing handed_off_at")
    else:
        try:
            h_dt = parse_iso_utc(str(handoff["handed_off_at"]))
        except ValueError as exc:
            errs.append(str(exc))
    src, dst = str(handoff.get("source_context") or "").strip(), str(handoff.get("target_context") or "").strip()
    if not src or not dst or src == dst:
        errs.append("handoff requires distinct non-empty source_context and target_context")
    if not str(handoff.get("proof_type") or "").strip():
        errs.append("handoff requires proof_type")
    if lock_sha and handoff.get("basis_lock_sha256") and handoff["basis_lock_sha256"] != lock_sha:
        errs.append("handoff basis_lock_sha256 mismatch")
    if basis_sha and handoff.get("basis_sha256") and handoff["basis_sha256"] != basis_sha:
        errs.append("handoff basis_sha256 mismatch")
    return h_dt, errs


def _verify_handoff_artifact(
    handoff: Dict[str, Any], *, wdir: Path, vdir: Optional[Path], lock: Dict[str, Any], lock_sha: str, handed_off_dt: datetime, locked_dt: datetime
) -> Tuple[bool, List[str]]:
    proof_type = str(handoff.get("proof_type") or "").strip().lower()
    art_rel, art_sha = str(handoff.get("handoff_artifact") or "").strip(), str(handoff.get("handoff_artifact_sha256") or "").strip()
    if (not art_rel and not art_sha) or proof_type in _MANUAL_PROOF_TYPES:
        return False, []
    if not art_rel or not is_valid_sha256(art_sha):
        return False, ["handoff_artifact requires valid relative path and 64-hex handoff_artifact_sha256"]
    try:
        art_p = safe_subpath(wdir, art_rel)
    except ValueError as exc:
        return False, [f"unsafe handoff_artifact path: {exc}"]
    if not art_p.is_file():
        return False, [f"missing handoff_artifact on disk: {art_rel}"]
    if sha256_file(art_p) != art_sha:
        return False, [f"handoff_artifact SHA-256 mismatch: {art_rel}"]
    try:
        adoc = read_json(art_p)
    except Exception as exc:
        return False, [f"unreadable handoff_artifact JSON: {exc}"]
    if not isinstance(adoc, dict) or adoc.get("schema") != JUDGE_HANDOFF_SCHEMA:
        return False, ["invalid handoff_artifact schema"]
    fields = ("case_id", "run_id", "method_alias", "basis_version", "basis_sha256", "research_sha256",
              "view_manifest_sha256", "rubric_version", "mode", "locked_at")
    expected = {k: lock.get(k) for k in fields}
    if lock.get("protocol") == BENCHMARK_PROTOCOL_V2:
        expected["protocol"] = BENCHMARK_PROTOCOL_V2
    if lock.get("rubric_sha256") is not None:
        expected["rubric_sha256"] = lock["rubric_sha256"]
    expected["basis_lock_sha256"] = lock_sha
    files = dict(lock.get("research_files") or {})
    files.update({"assessment_basis.md": lock["basis_sha256"], "research.md": lock["research_sha256"],
                  "basis.lock.json": lock_sha})
    if vdir and (vdir / "commission.json").is_file():
        files["commission.json"] = sha256_file(vdir / "commission.json")
    expected["package_files"] = files
    errs = [f"handoff_artifact {k} mismatch" for k, value in expected.items() if adoc.get(k) != value]
    try:
        if parse_iso_utc(str(adoc.get("handed_off_at") or "")) != handed_off_dt:
            errs.append("handoff_artifact handed_off_at mismatch")
        if adoc.get("locked_at") and parse_iso_utc(str(adoc["locked_at"])) != locked_dt:
            errs.append("handoff_artifact locked_at mismatch")
    except ValueError as exc:
        errs.append(f"invalid timestamp in handoff_artifact: {exc}")
    return (not errs), errs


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
    protocol = str(vman.get("protocol") or BENCHMARK_PROTOCOL)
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
            and str(pl.get("protocol") or BENCHMARK_PROTOCOL) == protocol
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


def _validate_scores_doc(
    sdoc: Dict[str, Any], *, rel: str, wdir: Path, vdir: Optional[Path], lock: Dict[str, Any], lock_sha: str,
    basis_secs: Dict[str, str], research_secs: Dict[str, str], formal: bool,
    errors: List[Dict[str, str]], warnings: List[Dict[str, str]], unreviewed: List[str],
) -> Dict[str, Any]:
    lock_proto = str(lock.get("protocol") or BENCHMARK_PROTOCOL)
    is_v2 = lock_proto == BENCHMARK_PROTOCOL_V2
    req_aspects = REQUIRED_ASPECTS_V2 if is_v2 else REQUIRED_ASPECTS

    for k, exp, code in (
        ("schema", SCORES_SCHEMA, "invalid_scores_schema"), ("protocol", lock_proto, "invalid_protocol"),
        ("rubric_version", lock.get("rubric_version"), "rubric_version_mismatch"), ("case_id", lock.get("case_id"), "case_id_mismatch"),
        ("run_id", lock.get("run_id"), "run_id_mismatch"), ("basis_version", lock.get("basis_version"), "basis_version_mismatch"),
        ("basis_lock_sha256", lock_sha, "basis_lock_sha256_mismatch"), ("basis_file_sha256", lock.get("basis_sha256"), "basis_file_sha256_mismatch"),
    ):
        if sdoc.get(k) != exp:
            _err(errors, code, rel, f"{k} mismatch: got {sdoc.get(k)!r}, expected {exp!r}")

    ind_mode, lock_mode = sdoc.get("independence_mode"), lock.get("mode")
    if ind_mode not in ALLOWED_INDEPENDENCE_MODES:
        _err(errors, "invalid_independence_mode", rel, f"invalid independence_mode: {ind_mode!r}")
    elif lock_mode == "same_context" and ind_mode != "same_context":
        _err(errors, "independence_mode_exceeds_lock", rel, f"cannot claim {ind_mode!r} on basis locked with mode='same_context'")
    elif lock_mode in ("clean_context", "heterogeneous_judge") and ind_mode == "same_context":
        _err(warnings, "independence_downgraded_to_same_context", rel, "评分模式降级为 same_context（低于锁内声明）。")
    if sdoc.get("record_kind", "original") not in ALLOWED_RECORD_KINDS:
        _err(errors, "invalid_record_kind", rel, f"invalid record_kind: {sdoc.get('record_kind')!r}")
    if sdoc.get("trace_observability", "none") not in ALLOWED_TRACE_OBS:
        _err(errors, "invalid_trace_observability", rel, f"invalid trace_observability: {sdoc.get('trace_observability')!r}")

    locked_dt = _try_ts(lock["locked_at"], errors, "invalid_locked_at", "evidence/basis.lock.json") if lock.get("locked_at") else None
    scored_dt = _try_ts(sdoc["scored_at"], errors, "invalid_scored_at", rel) if sdoc.get("scored_at") else (_err(errors, "missing_scored_at", rel, "scored_at UTC timestamp required") or None)
    if scored_dt is not None and locked_dt is not None and scored_dt < locked_dt:
        _err(errors, "scoring_preceded_basis_lock", rel, f"scored_at ({sdoc.get('scored_at')}) precedes basis lock ({lock.get('locked_at')})")

    lock_h, sdoc_h = lock.get("handoff_record"), sdoc.get("handoff_record")
    if lock_h is not None and sdoc_h is not None and canonical_json_sha256(lock_h) != canonical_json_sha256(sdoc_h):
        _err(errors, "handoff_record_mismatch_with_lock", rel, "scores.json handoff_record cannot override locked handoff_record")
    handoff = lock_h if lock_h is not None else sdoc_h

    ind_status, order_verified, art_ok = "same_context", False, False
    if handoff is not None:
        h_dt, h_errs = _validate_handoff_structure(handoff, lock_sha=lock_sha, basis_sha=lock.get("basis_sha256"))
        if h_errs or h_dt is None:
            _err(errors, "invalid_handoff_record", rel, "; ".join(h_errs))
        else:
            ts_ok = True
            if locked_dt is not None and h_dt < locked_dt:
                _err(errors, "handoff_preceded_basis_lock", rel, "handoff handed_off_at precedes basis lock")
                ts_ok = False
            if scored_dt is not None and scored_dt < h_dt:
                _err(errors, "scoring_preceded_basis_handoff", rel, "scored_at precedes basis handoff")
                ts_ok = False
            if ind_mode in ("clean_context", "heterogeneous_judge") and ts_ok and locked_dt is not None and scored_dt is not None:
                art_ok, art_errs = _verify_handoff_artifact(handoff, wdir=wdir, vdir=vdir, lock=lock, lock_sha=lock_sha, handed_off_dt=h_dt, locked_dt=locked_dt)
                if art_errs:
                    _err(errors, "invalid_handoff_artifact", rel, "; ".join(art_errs))
                elif art_ok:
                    # The package authenticates bytes, not the receiving session.
                    ind_status = "declared_independent"
                else:
                    ind_status = "declared_independent"
                    _err(warnings, "independence_declared_not_verified", rel, "仅有自述交接记录（缺少可核验交接制品 SHA-256），归类为 declared_independent，不可宣称已独立核验盲评。")
    elif ind_mode in ("clean_context", "heterogeneous_judge"):
        _err(errors, "unverified_independent_scoring_claim", rel, f"{ind_mode!r} cannot be claimed without handoff_record")
    if sdoc.get("simulation") and ind_mode != "same_context":
        _err(errors, "simulation_independence", rel, "simulation cannot claim independent scoring")
    if ind_mode == "same_context":
        _err(warnings, "order_not_independently_verified", rel, "同上下文评分（same_context），先后顺序与上下文隔离未独立核验，按探索性研究披露。")

    rep_rel, rep_secs = str(sdoc.get("report_file") or "method_review.md").strip(), {}
    try:
        rep_p = safe_subpath(wdir, rep_rel)
        if not rep_p.is_file() or not rep_p.read_text(encoding="utf-8").strip():
            _err(errors, "missing_method_review", rep_rel, f"missing or empty report: {rep_rel}")
        else:
            rep_secs = parse_markdown_sections(rep_p.read_text(encoding="utf-8"))
    except ValueError as exc:
        _err(errors, "unsafe_report_path", rel, str(exc))

    meta = {"judge_id": str(sdoc.get("judge_id") or "default"), "report_file": rep_rel, "independence_mode": ind_mode, "independence_status": ind_status, "order_independently_verified": order_verified, "handoff_integrity_verified": art_ok, "simulation": bool(sdoc.get("simulation"))}
    ratings = sdoc.get("ratings")
    if not isinstance(ratings, list) or not ratings:
        _err(errors, "missing_ratings", rel, "ratings must be a non-empty list")
        return meta

    seen: Set[str] = set()
    for idx, r in enumerate(ratings):
        rloc = f"{rel}#ratings[{idx}]"
        if not isinstance(r, dict):
            _err(errors, "invalid_rating_entry", rloc, "rating must be object")
            continue
        asp, st = r.get("aspect"), r.get("status")
        if asp not in req_aspects:
            _err(errors, "unknown_aspect", rloc, f"unknown aspect: {asp!r}")
            continue
        if asp in seen:
            _err(errors, "duplicate_aspect", rloc, f"duplicate aspect: {asp!r}")
            continue
        seen.add(asp)
        if st not in ALLOWED_RATING_STATUSES:
            _err(errors, "invalid_rating_status", rloc, f"{asp}: invalid status {st!r}")
            continue

        bref, rref = str(r.get("basis_ref") or "").strip(), str(r.get("report_ref") or "").strip()
        if "#" not in bref:
            _err(errors, "missing_basis_ref", rloc, f"{asp}: missing basis_ref#anchor")
        else:
            bf, ba = bref.split("#", 1)
            if bf != lock.get("basis_file") or ba != asp or ba not in basis_secs:
                _err(errors, "broken_basis_anchor", rloc, f"{asp}: invalid basis_ref {bref!r}")
            elif not _section_body(basis_secs[ba]):
                _err(errors, "empty_basis_section", f"{bf}#{ba}", f"{asp}: basis section has heading only")

        sec_txt = ""
        if "#" not in rref:
            _err(errors, "missing_report_ref", rloc, f"{asp}: missing report_ref#anchor")
        else:
            rf, ra = rref.split("#", 1)
            if rf != rep_rel or ra != asp or ra not in rep_secs:
                _err(errors, "broken_report_anchor", rloc, f"{asp}: invalid report_ref {rref!r}")
            else:
                sec_txt = rep_secs[ra]
                if not _section_rationale(sec_txt):
                    _err(errors, "empty_rating_rationale", f"{rep_rel}#{ra}", f"{asp}: report section must include substantive rationale beyond score/status line")

        dec_ev, cnt_ev = r.get("decisive_evidence"), r.get("counter_evidence")
        if not isinstance(dec_ev, list) or not isinstance(cnt_ev, list):
            _err(errors, "invalid_evidence_lists", rloc, f"{asp}: decisive_evidence and counter_evidence must be lists")
            dec_ev, cnt_ev = [], []
        for fid in dec_ev + cnt_ev:
            if not isinstance(fid, str) or fid not in research_secs:
                _err(errors, "broken_finding_ref", rloc, f"{asp}: finding {fid!r} not anchored in research.md")
            elif not _section_body(research_secs[fid]):
                _err(errors, "empty_finding_body", f"{lock.get('research_file')}#{fid}", f"{asp}: cited finding {fid!r} has heading only")

        sc, anc, conf = r.get("score"), r.get("anchor"), r.get("confidence")
        if st == "rated":
            if not is_valid_13pt_score(sc):
                _err(errors, "invalid_13pt_score", rloc, f"{asp}: score {sc!r} not in 13-point scale")
                continue
            sc_f = float(sc)
            if isinstance(anc, bool) or not isinstance(anc, int) or anc != expected_anchor_for_score(sc_f):
                _err(errors, "invalid_anchor", rloc, f"{asp}: anchor {anc!r} != {expected_anchor_for_score(sc_f)}")
            if conf not in ALLOWED_CONFIDENCES:
                _err(errors, "invalid_confidence", rloc, f"{asp}: invalid confidence {conf!r}")
            if not dec_ev:
                _err(errors, "missing_decisive_evidence", rloc, f"{asp}: rated score requires decisive_evidence")
            if is_v2:
                exp_low, exp_high = expected_adjacent_scores(sc_f)
                for adj_k, exp_adj in (("adjacent_lower", exp_low), ("adjacent_higher", exp_high)):
                    got_adj = r.get(adj_k)
                    if adj_k not in r and not formal:
                        continue
                    if adj_k not in r or isinstance(got_adj, bool) or got_adj != exp_adj:
                        _err(errors, "adjacent_tier_mismatch", rloc, f"{asp}: {adj_k} must be {exp_adj!r} for score={sc_f}")
            if sec_txt:
                sm = _PROSE_SCORE_RE.search(sec_txt)
                if not sm:
                    _err(errors, "missing_score_in_prose", f"{rep_rel}#{asp}", f"{asp}: report section must state score {sc_f}")
                elif not math.isclose(float(sm.group(1)), sc_f, abs_tol=1e-9):
                    _err(errors, "prose_json_score_mismatch", f"{rep_rel}#{asp}", f"{asp}: prose={sm.group(1)} vs json={sc_f}")
                if (stm := _PROSE_STATUS_RE.search(sec_txt)) and stm.group(1).lower() != "rated":
                    _err(errors, "prose_json_status_mismatch", f"{rep_rel}#{asp}", f"{asp}: prose status={stm.group(1)!r} vs json='rated'")
                if is_v2:
                    # Ignore discussion of confidence in individual sources or alternative explanations.
                    score_lines = "\n".join(line for line in sec_txt.splitlines() if _PROSE_SCORE_RE.search(line))
                    lead_confs = [m.group(1) for line in sec_txt.splitlines() if (m := _META_LEAD_CONF_RE.match(line))]
                    lead_ancs = [m.group(1) for line in sec_txt.splitlines() if (m := _META_LEAD_ANCHOR_RE.match(line))]
                    if any(v.lower() != conf for v in _PROSE_CONFIDENCE_RE.findall(score_lines) + lead_confs):
                        _err(errors, "prose_json_confidence_mismatch", rref, f"expected confidence {conf!r}")
                    if any(float(v) != anc for v in _PROSE_ANCHOR_RE.findall(score_lines) + lead_ancs):
                        _err(errors, "prose_json_anchor_mismatch", rref, f"expected anchor {anc!r}")
                    for pat, exp_adj, lbl in ((_PROSE_ADJ_LOWER_RE, exp_low, "adjacent_lower"), (_PROSE_ADJ_HIGHER_RE, exp_high, "adjacent_higher")):
                        for am in pat.finditer(sec_txt):
                            got_v = float(am.group(1))
                            if exp_adj is None or not math.isclose(got_v, exp_adj, abs_tol=1e-9):
                                _err(errors, "adjacent_tier_mismatch", f"{rep_rel}#{asp}", f"{asp}: prose {lbl}={am.group(1)} != expected {exp_adj} for score={sc_f}")
        else:
            adj_set = is_v2 and (r.get("adjacent_lower") is not None or r.get("adjacent_higher") is not None)
            if sc is not None or anc is not None or conf is not None or adj_set:
                _err(errors, "values_forbidden_for_missing_status", rloc, f"{asp}: status={st!r} forbids score/anchor/confidence" + ("/adjacent_*" if is_v2 else ""))
            if not str(r.get("status_basis") or "").strip():
                _err(errors, "missing_status_basis", rloc, f"{asp}: status={st!r} requires status_basis")
            if st == "unreviewed":
                unreviewed.append(f"{rel}:{asp}")
                if formal:
                    _err(errors, "formal_unreviewed_aspect", rloc, f"{asp}: formal output forbids unreviewed aspects")
            if sec_txt:
                if _PROSE_SCORE_RE.search(sec_txt):
                    _err(errors, "prose_score_on_missing_status", f"{rep_rel}#{asp}", f"{asp}: status={st!r} must not state numeric score in prose")
                if not _PROSE_STATUS_RE.search(sec_txt) and f"({st})" not in sec_txt:
                    _err(errors, "missing_status_in_prose", f"{rep_rel}#{asp}", "missing explicit status")
                elif (stm := _PROSE_STATUS_RE.search(sec_txt)) and stm.group(1).lower() != st.lower():
                    _err(errors, "prose_json_status_mismatch", f"{rep_rel}#{asp}", f"{asp}: prose status={stm.group(1)!r} vs json={st!r}")

    if miss := [a for a in req_aspects if a not in seen]:
        _err(errors, "missing_required_aspects", rel, f"missing aspects: {miss}")

    if is_v2:
        _validate_v2_scores_extras(sdoc, rel=rel, rep_rel=rep_rel, rep_secs=rep_secs, research_secs=research_secs, lock=lock, errors=errors)
    return meta


def _validate_v2_scores_extras(
    sdoc: Dict[str, Any], *, rel: str, rep_rel: str, rep_secs: Dict[str, str],
    research_secs: Dict[str, str], lock: Dict[str, Any], errors: List[Dict[str, str]],
) -> None:
    """Validate v2 qualitative capability_diagnostics, orthogonal observations, and optional execution_hygiene.
    Never constrains or derives the `overall` numeric score from diagnostic or observation states.
    """
    diags = sdoc.get("capability_diagnostics")
    if not isinstance(diags, list):
        _err(errors, "missing_capability_diagnostics", rel, "capability_diagnostics must be a list covering all 5 capabilities")
    else:
        seen_caps: Set[str] = set()
        for idx, d in enumerate(diags):
            dloc = f"{rel}#capability_diagnostics[{idx}]"
            if not isinstance(d, dict):
                _err(errors, "invalid_capability_diagnostic", dloc, "capability diagnostic must be object")
                continue
            if "score" in d:
                _err(errors, "forbidden_diagnostic_score", dloc, "capability_diagnostics must not contain numeric score field")
            cap = d.get("capability") if "capability" in d else d.get("key")
            if cap not in CAPABILITY_DIAGNOSTIC_KEYS:
                _err(errors, "unknown_capability_diagnostic", dloc, f"unknown capability key: {cap!r}")
                continue
            if cap in seen_caps:
                _err(errors, "duplicate_capability_diagnostic", dloc, f"duplicate capability key: {cap!r}")
                continue
            seen_caps.add(cap)
            if d.get("state") not in ALLOWED_DIAGNOSTIC_STATES:
                _err(errors, "invalid_diagnostic_state", dloc, f"{cap}: invalid state {d.get('state')!r}")
            if not isinstance(d.get("summary"), str) or not d["summary"].strip():
                _err(errors, "empty_diagnostic_summary", dloc, f"{cap}: summary must be a non-empty string")
            dfinds = d.get("findings")
            if not isinstance(dfinds, list):
                _err(errors, "invalid_diagnostic_findings", dloc, f"{cap}: findings must be a list")
            else:
                for fid in dfinds:
                    if not isinstance(fid, str) or not fid.strip() or fid not in research_secs:
                        _err(errors, "broken_finding_ref", dloc, f"{cap}: finding {fid!r} not anchored in research.md")
                    elif not _section_body(research_secs[fid]):
                        _err(errors, "empty_finding_body", f"{lock.get('research_file')}#{fid}", f"{cap}: cited finding {fid!r} has heading only")
            drref = str(d.get("report_ref") or "").strip()
            if "#" not in drref:
                _err(errors, "missing_report_ref", dloc, f"{cap}: missing report_ref#anchor")
            else:
                rf, ra = drref.split("#", 1)
                if rf != rep_rel or not ra or ra not in rep_secs:
                    _err(errors, "broken_report_anchor", dloc, f"{cap}: invalid report_ref {drref!r}")
                elif not _section_body(rep_secs[ra]):
                    _err(errors, "empty_report_section", f"{rep_rel}#{ra}", f"{cap}: report_ref section has heading only")
                elif any(v.lower() != str(d.get("state")).lower() for v in _PROSE_DIAG_RE.findall(rep_secs[ra])):
                    _err(errors, "prose_json_diagnostic_mismatch", drref, f"{cap}: expected {d.get('state')!r}")
        if miss_caps := [c for c in CAPABILITY_DIAGNOSTIC_KEYS if c not in seen_caps]:
            _err(errors, "missing_capability_diagnostics", rel, f"missing capability_diagnostics: {miss_caps}")

    obs_list = sdoc.get("observations")
    if not isinstance(obs_list, list):
        _err(errors, "missing_observations", rel, "observations must be a list (empty list allowed)")
    else:
        for idx, obs in enumerate(obs_list):
            oloc = f"{rel}#observations[{idx}]"
            if not isinstance(obs, dict):
                _err(errors, "invalid_observation", oloc, "observation must be object")
                continue
            if "score" in obs or "weight" in obs:
                _err(errors, "forbidden_observation_numeric", oloc, "observations must not contain score or weight fields")
            if not isinstance(obs.get("unit"), str) or not obs["unit"].strip():
                _err(errors, "invalid_observation_unit", oloc, "observation requires non-empty string unit")
            if not isinstance(obs.get("root"), str) or not obs["root"].strip():
                _err(errors, "invalid_observation_root", oloc, "observation requires non-empty string root")
            orel, ost = obs.get("relation"), obs.get("state")
            if orel not in ALLOWED_OBSERVATION_RELATIONS:
                _err(errors, "invalid_observation_relation", oloc, f"unknown observation relation: {orel!r}")
            elif ost not in ALLOWED_OBSERVATION_RELATIONS[orel]:
                _err(errors, "invalid_observation_state", oloc, f"invalid state {ost!r} for relation {orel!r}")
            oref = str(obs.get("ref") or "").strip()
            if "#" not in oref:
                _err(errors, "missing_observation_ref", oloc, "observation requires ref#anchor")
            else:
                rf, ra = oref.split("#", 1)
                if rf != rep_rel or not ra or ra not in rep_secs:
                    _err(errors, "broken_report_anchor", oloc, f"invalid observation ref {oref!r}")
                elif not _section_body(rep_secs[ra]):
                    _err(errors, "empty_report_section", f"{rep_rel}#{ra}", "observation ref section has heading only")
            ofinds = obs.get("findings")
            if not isinstance(ofinds, list):
                _err(errors, "invalid_observation_findings", oloc, "observation findings must be a list")
            else:
                for fid in ofinds:
                    if not isinstance(fid, str) or not fid.strip() or fid not in research_secs:
                        _err(errors, "broken_finding_ref", oloc, f"observation finding {fid!r} not anchored in research.md")
                    elif not _section_body(research_secs[fid]):
                        _err(errors, "empty_finding_body", f"{lock.get('research_file')}#{fid}", f"cited finding {fid!r} has heading only")

    if "execution_hygiene" in sdoc and sdoc["execution_hygiene"] is not None:
        eh = sdoc["execution_hygiene"]
        if not isinstance(eh, dict):
            _err(errors, "invalid_execution_hygiene", rel, "execution_hygiene must be an object")
        elif _dict_contains_key(eh, "score"):
            _err(errors, "forbidden_execution_hygiene_score", rel, "execution_hygiene must not contain score field")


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
    lock_proto = str(lock.get("protocol") or BENCHMARK_PROTOCOL)
    if lock_proto not in ALLOWED_PROTOCOLS:
        _err(errors, "invalid_protocol", "evidence/basis.lock.json", f"unsupported protocol: {lock_proto!r}")
        exp_rubric, exp_policy, req_aspects = RUBRIC_VERSION, VERIFICATION_POLICY, REQUIRED_ASPECTS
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
            if sha256_file(vman_p) != lock.get("view_manifest_sha256") or vman.get("run_id") != lock.get("run_id") or vman.get("case_id") != lock.get("case_id") or str(vman.get("protocol") or BENCHMARK_PROTOCOL) != lock_proto:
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
        protocol = str(lock.get("protocol") or BENCHMARK_PROTOCOL)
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
    _, _, req_aspects = _protocol_spec(str(man.get("protocol") or BENCHMARK_PROTOCOL))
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
    if vman and man.get("protocol") != str(vman.get("protocol") or BENCHMARK_PROTOCOL):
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
        "schema": COMPARISON_MANIFEST_SCHEMA, "protocol": ver.get("protocol", BENCHMARK_PROTOCOL), "case_id": ver.get("case_id"), "sealed_at": utc_now(),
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
    if doc.get("schema") != COMPARISON_SCHEMA or comp_proto not in ALLOWED_PROTOCOLS:
        errors.append("invalid comparison schema/protocol")
    if cman is not None and cman.get("protocol") is not None and cman.get("protocol") != comp_proto:
        errors.append(f"comparison.manifest.json protocol ({cman.get('protocol')!r}) mismatches comparison.json ({comp_proto!r})")
    is_v2 = comp_proto == BENCHMARK_PROTOCOL_V2
    req_aspects = REQUIRED_ASPECTS_V2 if is_v2 else REQUIRED_ASPECTS

    if doc.get("conclusion") not in ALLOWED_COMPARISON_CONCLUSIONS:
        errors.append(f"invalid conclusion: {doc.get('conclusion')!r}")
    if not str(doc.get("conclusion_summary") or "").strip():
        errors.append("missing conclusion_summary")

    comm = doc.get("common_commission")
    mand_prods, ev_prods = [], []
    if not isinstance(comm, dict):
        errors.append("missing common_commission")
    elif not is_v2:
        for mk, ek in (("mandatory_products", "evaluated_denominator_products"), ("mandatory_claims", "evaluated_denominator_claims")):
            mand = comm.get(mk)
            if not isinstance(mand, list) or not mand:
                errors.append(f"common_commission.{mk} must be a non-empty list")
                continue
            if ek in comm:
                ev = comm.get(ek)
                if not isinstance(ev, list) or not ev:
                    errors.append(f"common_commission.{ek} cannot be empty")
                elif dropped := [x for x in mand if x not in ev]:
                    errors.append(f"mandatory original items dropped ({mk}): {dropped}")
                if mk == "mandatory_products" and isinstance(ev, list):
                    ev_prods = [str(x) for x in ev]
            elif mk == "mandatory_products":
                ev_prods = [str(x) for x in mand]
            if mk == "mandatory_products":
                mand_prods = [str(x) for x in mand]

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
    v2_ed_commissions: List[Tuple[int, Dict[str, Any], Dict[str, str]]] = []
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
        if comp_proto in ALLOWED_PROTOCOLS and man.get("protocol") != comp_proto:
            errors.append(f"compared_editions[{idx}] protocol {man.get('protocol')!r} mismatches comparison protocol {comp_proto!r}")
        for fld, got in (("manifest_sha256", man_sha), ("run_id", man.get("run_id")), ("edition_id", man.get("edition_id"))):
            if ed.get(fld) and got != ed[fld]:
                errors.append(f"compared_editions[{idx}] {fld} mismatch")
        rkey, eid, rpath = (str(man["case_id"]), str(man["run_id"])), str(man["edition_id"]), str(ep.resolve())
        if rkey in seen_runs or eid in seen_ed_ids or rpath in seen_paths or man_sha in seen_shas:
            errors.append(f"compared_editions[{idx}]: self-comparison or duplicate edition rejected ({man['run_id']}/{eid})")
            continue
        seen_runs.add(rkey); seen_ed_ids.add(eid); seen_paths.add(rpath); seen_shas.add(man_sha); case_ids.add(str(man["case_id"]))
        if is_v2:
            if (ep / "view" / "commission.json").is_file():
                frozen = read_json(ep / "view/commission.json")
                v2_ed_commissions.append((idx, frozen, _edition_scope_status(frozen)))
            else:
                errors.append(f"compared_editions[{idx}] missing frozen commission")
        elif (ep / "view" / "commission.json").is_file() and mand_prods:
            frozen = read_json(ep / "view/commission.json")
            ed_req, claim_ids, indicators = _responsibilities(frozen)
            limited = doc.get("conclusion") in {"not_comparable", "insufficient_evidence"}
            if not limited and not all((ed_req, claim_ids, indicators)):
                errors.append(f"compared_editions[{idx}] missing frozen comparison responsibilities")
            for items, key, actual, aliases in (
                (claim_ids, "mandatory_claims", "evaluated_denominator_claims", "claim_mapping"),
                (indicators, "required_indicators", "evaluated_denominator_indicators", "indicator_mapping"),
            ):
                declared = comm.get(key) or []
                evaluated = comm.get(actual, declared)
                mapping = comm.get(aliases, {})
                if not isinstance(declared, list) or not isinstance(evaluated, list) or not isinstance(mapping, dict):
                    errors.append(f"invalid comparison denominator: {key}")
                    continue
                for item in items:
                    if mapping.get(item, item) not in declared or mapping.get(item, item) not in evaluated:
                        errors.append(f"compared_editions[{idx}] frozen {key} dropped: {item}")
            pmap = comm.get("product_mapping") if isinstance(comm, dict) and isinstance(comm.get("product_mapping"), dict) else {}
            mapped = [str(pmap.get(p, p)) for p in ed_req]
            if miss := [p for p in mapped if p not in mand_prods]:
                errors.append(f"compared_editions[{idx}] frozen required_products missing from common_commission: {miss}")
            if ev_prods and (miss_ev := [p for p in mapped if p not in ev_prods]):
                errors.append(f"compared_editions[{idx}] frozen required_products missing from evaluated_denominator_products: {miss_ev}")
        verified.append({"case_id": man["case_id"], "run_id": man["run_id"], "edition_id": eid, "path": str(ep)})
        by_ed_id[eid] = (ep, man)
        edition_digests[eid] = man_sha
        if man.get("sealed_at"):
            try:
                ed_sealed_dts.append((eid, parse_iso_utc(str(man["sealed_at"]))))
            except ValueError:
                errors.append(f"compared_editions[{idx}] invalid sealed_at in edition manifest")

    if is_v2 and isinstance(comm, dict):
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
            scopes = {scope[dim] for _, _, scope in v2_ed_commissions}
            needs_compared_questions |= scopes != {"specified"}
            if dim in common_scope and (len(scopes) != 1 or common_scope[dim] != next(iter(scopes))):
                errors.append(f"common_commission.scope_status.{dim} differs from frozen scopes")
            required = set()
            for idx, frozen, scope in v2_ed_commissions:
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
    if not is_v2:  # /1 historically checked the anchor only, when present.
        rref = "#" + rref.split("#", 1)[1] if "#" in rref else ""
    if rref and not _local_report_ref(rref, "comparison.md", csecs):
        errors.append(f"broken or empty comparison report_ref: {rref!r}")

    for idx, cal in enumerate(doc.get("calibrations") or []):
        if not isinstance(cal, dict) or cal.get("schema") != CALIBRATION_SCHEMA:
            errors.append(f"calibrations[{idx}] invalid schema")
            continue
        for k in ("original_edition_id", "witness_source", "witness_published_at", "rationale"):
            if not str(cal.get(k) or "").strip():
                errors.append(f"calibrations[{idx}] missing {k}")
        aff = cal.get("affected_aspects")
        if not isinstance(aff, list) or not aff or not all(a in req_aspects for a in aff):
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
                    if comp_proto in ALLOWED_PROTOCOLS and rman.get("protocol") != comp_proto:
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
    doc_proto = doc.get("protocol")
    if doc_proto is not None and doc_proto not in ALLOWED_PROTOCOLS:
        errors.append(f"invalid synthesis protocol: {doc_proto!r}")
    declared = {str(c.get("case_id") or "") for c in (doc.get("cases") or []) if isinstance(c, dict) and c.get("case_id")}
    if len(declared) < 2:
        errors.append("cross-case synthesis requires at least 2 distinct cases")
    ed_refs = doc.get("edition_refs")
    if not isinstance(ed_refs, list) or len(ed_refs) < 2:
        errors.append("cross-case synthesis requires at least 2 verified edition_refs")
        ed_refs = []
    root, verified_cases, seen_protocols = Path(base_dir) if base_dir is not None else sdir, set(), set()
    verified_by_eid: Dict[str, Dict[str, Any]] = {}
    verified_by_path: Dict[str, Dict[str, Any]] = {}
    ref_mkey_by_eid: Dict[str, str] = {}
    top_mkey = doc.get("cross_case_method_key")
    if doc_proto == BENCHMARK_PROTOCOL_V2 and top_mkey is None:
        top_mkey = doc.get("method_group_key")
    if doc_proto == BENCHMARK_PROTOCOL_V2 and doc.get("method_group_key", top_mkey) != top_mkey:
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
            errors.append(f"edition_refs[{idx}] failed verify")
        elif ver.get("case_id"):
            verified_cases.add(str(ver["case_id"]))
            ed_man = read_json(edition / "manifest.json")
            ed_proto = str(ed_man.get("protocol") or BENCHMARK_PROTOCOL)
            seen_protocols.add(ed_proto)
            if doc_proto in ALLOWED_PROTOCOLS and ed_proto != doc_proto:
                errors.append(f"edition_refs[{idx}] protocol {ed_proto!r} mismatches synthesis protocol {doc_proto!r}")
            eid = str(ver.get("edition_id") or "")
            entry = {"edition_id": eid, "ver": ver, "manifest": ed_man, "path": str(edition.resolve())}
            if eid:
                if eid in verified_by_eid and ed_proto == BENCHMARK_PROTOCOL_V2:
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
    if len(seen_protocols) > 1:
        errors.append(f"cross-case synthesis mixes protocols: {sorted(seen_protocols)}")

    if BENCHMARK_PROTOCOL_V2 in seen_protocols:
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
                if BENCHMARK_PROTOCOL_V2 in seen_protocols and top_mkey and gkey != top_mkey:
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
    resolved_proto = next(iter(seen_protocols)) if len(seen_protocols) == 1 else doc_proto
    return {"ok": not errors, "schema": SYNTHESIS_SCHEMA, "protocol": resolved_proto, "case_count": len(verified_cases), "errors": errors}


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
