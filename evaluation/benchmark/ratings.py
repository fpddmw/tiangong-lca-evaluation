"""Validate judge handoff, score anchors and alignment with the supplied review text. Never infer scores."""

import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from ..versions import BENCHMARK_PROTOCOL_V1, BENCHMARK_PROTOCOL_V2, REQUIRED_ASPECTS, REQUIRED_ASPECTS_V2
from .io_compat import (
    canonical_json_sha256,
    is_valid_sha256,
    parse_iso_utc,
    read_json,
    safe_subpath,
    sha256_file,
)

JUDGE_HANDOFF_SCHEMA = "lca-bench-judge-handoff/1"
SCORES_SCHEMA = "lca-bench-scores/1"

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


def _try_ts(raw: Any, errors: List[Dict[str, str]], code: str, loc: str) -> Optional[datetime]:
    try:
        return parse_iso_utc(str(raw))
    except ValueError as exc:
        _err(errors, code, loc, str(exc))
        return None


def _dict_contains_key(obj: Any, key: str) -> bool:
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(_dict_contains_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_dict_contains_key(x, key) for x in obj)
    return False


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


def _validate_scores_doc(
    sdoc: Dict[str, Any], *, rel: str, wdir: Path, vdir: Optional[Path], lock: Dict[str, Any], lock_sha: str,
    basis_secs: Dict[str, str], research_secs: Dict[str, str], formal: bool,
    errors: List[Dict[str, str]], warnings: List[Dict[str, str]], unreviewed: List[str],
) -> Dict[str, Any]:
    lock_proto = str(lock.get("protocol") or BENCHMARK_PROTOCOL_V1)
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
