"""Hard Invariant 3: Independent v7 Report Readback Verification.

Independently parses emitted HTML (via stdlib HTMLParser), Markdown (GFM pipe tables),
all 6 standardized flat CSVs + optional detail CSVs (every header & column), standalone
remediation_backlog.json, AND evidence/record.json internal scientific invariants —
NEVER trusts manifest table lists or re-runs the renderer.

Catches both post-seal tampering AND pre-seal renderer corruption across:
  - manifest.json SHA-256 of EVERY file (rejects missing, tampered, extra, symlinked, or legacy files)
  - evidence/record.json internal invariants & edition digest
  - remediation_backlog.json triple-sync with record.json["audit"]["remediation_backlog"] and tables/gaps-backlog.csv
  - Hard Invariant 1 (fact-to-standard premise conflicts & conditional rescores, normative scope_only honesty)
  - Hard Invariant 2 (no illegal 'met' claim with blockers, no scope_only escalation, zero L1–L4 legacy leakage)
  - All 6 standardized flat CSV tables + populated standard/HITL detail CSVs (including exact band math laws)
  - All 3 HTML books & all 3 Markdown books (6-aspect headings, core tables, figures, findings, decisions prose)
  - All forward AND return HTML anchors + source file links + non-empty excerpts
"""

import json
import os
from pathlib import Path

from .. import EVALUATOR_VERSION
from ..audit_summary import _build_remediation_backlog
from ..claims import CLAIM_STATUSES, _claim_blockers, _norm_text
from ..frozen import sha
from ..inputs import COMPARISON_FIELDS, digest
from ..premises import (
    FACT_TO_ECO_RELIABILITY,
    _fact_years,
    _index_facts,
    _matched_facts,
    _reconcile_epa_flow,
    _reconcile_ilcd,
    reconcile_fact_evidence_levels,
)
from ..standards_eval import ASPECTS_ORDER, load_standards_registry
from ..versions import PRE_72_EVALUATORS as _PRE_72
from .locations import collect_cited_doc_aliases, collect_cited_refs
from .tables import build_aspects_standards_rows
from .verify_books import LEGACY_VERDICT_PHRASES as LEGACY_VERDICT_PHRASES
from .verify_books import verify_books
from .verify_tables import CSV_FIELD_CAP as CSV_FIELD_CAP
from .verify_tables import LEGACY_VERDICT_CELL_RE as LEGACY_VERDICT_CELL_RE
from .verify_tables import _close, verify_tables

REQUIRED_CORE_FILES = (
    "manifest.json",
    "style.css",
    "index.html",
    "aspects.html",
    "decisions.html",
    "report.md",
    "aspects.md",
    "decisions.md",
    "remediation_backlog.json",
    "evidence/record.json",
    "evidence/locations.html",
    "evidence/replay.html",
    "tables/aspects-standards.csv",
    "tables/recomputation.csv",
    "tables/gaps-backlog.csv",
    "tables/facts-premises.csv",
    "tables/declared-claims.csv",
    "tables/decisions-effort.csv",
)

FORBIDDEN_LEGACY_FILES = (
    "standards.html",
    "technical.html",
    "standards.md",
    "technical.md",
    "tables/use-matrix.csv",
    "tables/lifecycle-audit.csv",
    "tables/standards-summary.csv",
)

def _strict_json(path):
    def reject_const(tok):
        raise ValueError(f"non-finite JSON constant {tok}")

    return json.loads(Path(path).read_bytes(), parse_constant=reject_const)


def _reverify_hard_invariant_1(audit, st, errors):
    """Independently re-verify Hard Invariant 1 (fact-to-standard premise reconciliation & normative honesty)."""
    facts = audit.get("facts", [])
    known_fact_ids = {f["id"] for f in facts if isinstance(f, dict) and f.get("id")}
    try:
        by_id, by_object = _index_facts(facts)
    except ValueError as exc:
        errors.append(f"record.json facts 索引校验失败: {exc}")
        return

    # 1. PEF study unconditional eligibility, derivation chain & >10% proxy-cap guard
    ds_map = {ds.get("id"): ds for ds in st["pef"]["datasets"] if ds.get("id")}
    breach_prods = {
        ds.get("product")
        for ds in st["pef"]["datasets"]
        if ds.get("result", {}).get("state") == "limit_exceeded" and ds.get("result", {}).get("limit") == 0.10
    }
    for s in st["pef"]["study"]:
        s_res = s.get("result", {})
        s_state = s_res.get("state")
        if s.get("unconditional_eligible") and (
            s.get("scope_caveats") or s.get("premise_conflicts") or s_state != "computed"
        ):
            errors.append(f"record.json PEF study {s.get('id')} 存在缺口/冲突/未算却标为 unconditional_eligible=True")
        derived_ids = s.get("derived_from_datasets") or []
        if s_state == "computed":
            if not derived_ids or not all(
                did in ds_map and ds_map[did].get("result", {}).get("state") != "unresolved" and "dqr" in ds_map[did].get("result", {})
                for did in derived_ids
            ):
                errors.append(f"record.json PEF study {s.get('id')} 缺少有效的底层数据集派生链却输出 computed DQR")
            if any(
                str(c.get("id", "")).startswith(("unlinked-", "unresolved-ds-", "omitted-proxy-cap-"))
                for c in s.get("scope_caveats", [])
            ):
                errors.append(f"record.json PEF study {s.get('id')} 含未关联/未解/代理超限缺口却输出 computed DQR")
        elif s_res.get("dqr") is not None or s_res.get("band") is not None:
            errors.append(f"record.json PEF study {s.get('id')} 状态非 computed 却残留 DQR/band")
        sp = s.get("product")
        if (None in breach_prods or (sp is not None and sp in breach_prods)) and s_state == "computed":
            errors.append(f"record.json PEF study {s.get('id')} 同产品或全企业存在非 EF 代理超限 (>10%) 却输出 computed DQR")

    # 2. matched_facts_count / matched_fact_ids / premise_status across all quantitative families
    for fam, key in (
        ("pef", "datasets"),
        ("epa", "flows"),
        ("epa", "processes"),
        ("epa", "reviews"),
        ("ilcd", "datasets"),
        ("ecoinvent", "exchanges"),
    ):
        for rec in st[fam][key]:
            has_pc = bool(rec.get("premise_conflicts"))
            matched_n = rec.get("matched_facts_count")
            matched_ids = rec.get("matched_fact_ids")
            conflict_fids = {c["fact_id"] for c in rec.get("premise_conflicts", []) if c.get("fact_id")}
            if (
                type(matched_n) is not int
                or matched_n < 0
                or matched_n > len(known_fact_ids)
                or matched_n < len(conflict_fids)
            ):
                errors.append(f"record.json {fam}.{key} {rec.get('id')} matched_facts_count={matched_n!r} 无效或与 facts/conflicts 矛盾")
                continue
            if matched_ids is not None:
                if (
                    not isinstance(matched_ids, list)
                    or len(matched_ids) != matched_n
                    or len(set(matched_ids)) != matched_n
                    or not set(matched_ids) <= known_fact_ids
                    or not conflict_fids <= set(matched_ids)
                ):
                    errors.append(f"record.json {fam}.{key} {rec.get('id')} matched_fact_ids 与 facts 或 matched_facts_count 不符")
            want_ps = "conflict" if has_pc else ("no_conflict_found" if matched_n > 0 else "unverified")
            if rec.get("premise_status") != want_ps:
                errors.append(f"record.json {fam}.{key} {rec.get('id')} premise_status={rec.get('premise_status')} 与核实事实/冲突明细不符 (应为 {want_ps})")

    # 3. Direct re-reconciliation against facts (catches deleting premise_conflicts inside record.json!)
    for rec in st["epa"]["flows"]:
        entry_stub = dict(
            rec.get("card_input") or {},
            id=rec.get("id"),
            target=rec.get("target"),
            basis=rec.get("basis") or "reverify",
            fact_ids=list(rec.get("matched_fact_ids") or []),
            root_cause=rec.get("root_cause"),
        )
        matched = _matched_facts(entry_stub, by_id, by_object, rec.get("target"), rec.get("id"), rec.get("process"))
        exp_confs, exp_cond = _reconcile_epa_flow(entry_stub, rec.get("result") or {}, matched)
        if len(exp_confs) != len(rec.get("premise_conflicts") or []):
            errors.append(f"record.json EPA flow {rec.get('id')} 前提冲突数 ({len(rec.get('premise_conflicts') or [])}) 与事实重对账 ({len(exp_confs)}) 不符")
        if bool(exp_cond) != bool(rec.get("conditional_result")):
            errors.append(f"record.json EPA flow {rec.get('id')} 条件重算状态与事实重对账不符")
        elif exp_cond and rec.get("conditional_result"):
            if exp_cond["result"] != rec["conditional_result"].get("result"):
                errors.append(f"record.json EPA flow {rec.get('id')} 条件重算结果与事实重对账不符")

    for rec in st["ilcd"]["datasets"]:
        entry_stub = dict(
            id=rec.get("id"),
            target=rec.get("target"),
            ratings=rec.get("ratings") or {},
            basis=rec.get("basis") or {},
            fact_ids=list(rec.get("matched_fact_ids") or []),
            root_cause=rec.get("root_cause"),
        )
        matched = _matched_facts(entry_stub, by_id, by_object, rec.get("target"), rec.get("id"))
        exp_confs, exp_cond = _reconcile_ilcd(entry_stub, matched)
        if len(exp_confs) != len(rec.get("premise_conflicts") or []):
            errors.append(f"record.json ILCD dataset {rec.get('id')} 前提冲突数与事实重对账不符")
        if bool(exp_cond) != bool(rec.get("conditional_result")):
            errors.append(f"record.json ILCD dataset {rec.get('id')} 条件重算状态与事实重对账不符")
        elif exp_cond and rec.get("conditional_result"):
            if not _close(exp_cond["result"].get("dqr"), (rec["conditional_result"].get("result") or {}).get("dqr")):
                errors.append(f"record.json ILCD dataset {rec.get('id')} 条件重算 DQR 与事实重对账不符")

    for rec in st["ecoinvent"]["exchanges"]:
        entry_stub = dict(fact_ids=list(rec.get("matched_fact_ids") or []))
        matched = _matched_facts(entry_stub, by_id, by_object, rec.get("target"), rec.get("id"))
        ratings = rec.get("ratings") or {}
        orig_rel = ratings.get("reliability")
        orig_tech = ratings.get("technology")
        orig_geo = ratings.get("geographic")
        orig_temp = ratings.get("temporal")
        must_conflict = rec.get("exchange_type") == "reference_product"
        for fact in matched:
            ftype = fact.get("fact_type")
            if ftype == "missing" or (ftype == "unknown" and orig_rel == 1):
                must_conflict = True
            min_rel = FACT_TO_ECO_RELIABILITY.get(ftype)
            if ftype == "verified_calculation" and fact.get("independent_verified") is True:
                min_rel = 1
            elif ftype == "metered" and fact.get("independent_verified") is False:
                min_rel = 2
            elif min_rel == 2 and fact.get("independent_verified") is False:
                min_rel = 3
            if min_rel and orig_rel is not None and orig_rel < min_rel:
                must_conflict = True
            if ftype == "industry_proxy" and orig_tech == 1:
                must_conflict = True
            if fact.get("geography_match") in ("related2", "related_more", "different") and orig_geo == 1:
                must_conflict = True
            fy = _fact_years(fact)
            if fy is not None and fy > 3 and orig_temp == 1:
                must_conflict = True
        if must_conflict and not rec.get("premise_conflicts"):
            errors.append(f"record.json ecoinvent exchange {rec.get('id')} 与核实事实存在前提冲突但 premise_conflicts 被清空")

    # 3b. Direct re-reconciliation of fact evidence_level_claimed (E1-E5) vs fact_type
    exp_fpc = reconcile_fact_evidence_levels(facts)
    got_st_fpc = st.get("fact_provenance_conflicts")
    got_au_fpc = audit.get("fact_provenance_conflicts")
    if got_st_fpc != exp_fpc or (got_au_fpc is not None and got_au_fpc != exp_fpc):
        errors.append(
            f"record.json fact_provenance_conflicts ({len(got_st_fpc or [])}) 与事实证据层级重对账 ({len(exp_fpc)}) 不符"
        )

    # 4. Normative scope_only honesty against standards/sources.json
    reg = load_standards_registry()
    for ns in st.get("normative", []):
        meta_s = reg.get(ns.get("code"), {})
        if meta_s.get("class") == "仅范围" and ns.get("depth") == "full_text_verified" and not ns.get("authorized_text_refs"):
            errors.append(f"record.json 规范 {ns.get('code')} 缺少授权正文引用却标为 full_text_verified")
        for cl in ns.get("clauses", []):
            if ns.get("depth") == "scope_only" and cl.get("state") == "supported":
                errors.append(f"record.json 规范 {ns.get('code')}/{cl.get('clause')} 缺正文却标为 supported")


def _reverify_hard_invariant_2(record, audit, st, errors):
    """Independently re-verify Hard Invariant 2 (no illegal 'met', no scope_only escalation, zero legacy L1–L4)."""
    if "verdicts" in audit:
        errors.append("record.json 残留已废除的 L1–L4 verdicts 字段（违反 v7 契约）")
    if "lifecycle_audit" in audit:
        errors.append("record.json 残留已废除的 lifecycle_audit 字段（违反 v7 契约）")

    intake = record["intake"]
    baseline = record["baseline"]
    findings = audit.get("findings", [])
    calcs = audit.get("calculations", {})
    facts = audit.get("facts", [])
    legacy = audit.get("evaluator_version") in _PRE_72
    claims = audit.get("declared_claims", [])
    cdenom = audit.get("claims_denominator", {})

    frozen_claims = {c["id"]: c for c in intake.get("declared_claims", [])}
    answered_ids = [c["id"] for c in claims if c.get("id") in frozen_claims]
    exp_unanswered = [cid for cid in frozen_claims if cid not in set(answered_ids)]

    if cdenom.get("expected") != len(frozen_claims):
        errors.append("record.json claims_denominator.expected 与 intake.declared_claims 数量不符")
    if cdenom.get("answered") != len(answered_ids):
        errors.append("record.json claims_denominator.answered 与已作答冻结声明数不符")
    if sorted(cdenom.get("unanswered") or []) != sorted(exp_unanswered):
        errors.append("record.json claims_denominator.unanswered 与冻结声明核对不符")
    if cdenom.get("total_claims") != len(claims):
        errors.append("record.json claims_denominator.total_claims 与 declared_claims 数量不符")

    undeliv_set = set(baseline.get("products", {}).get("undelivered", []))
    for cl in claims:
        cid = cl.get("id")
        c_status = cl.get("status")
        if c_status not in CLAIM_STATUSES:
            errors.append(f"record.json 声明 {cid} 状态无效: {c_status!r}")
            continue
        if cid in frozen_claims:
            fc = frozen_claims[cid]
            if _norm_text(cl.get("claim_text")) != _norm_text(fc.get("claim_text")):
                errors.append(f"record.json 声明 {cid} 原文与冻结声明不一致")
            if set(fc.get("products") or []) - set(cl.get("products") or []):
                errors.append(f"record.json 声明 {cid} 遗漏冻结产品范围")
            if legacy and fc.get("direction") and cl.get("direction") and fc["direction"] != cl["direction"]:
                errors.append(f"record.json 声明 {cid} 比较方向与冻结方向相反")

            if not legacy:
                for field in ("left", "right", "direction", *COMPARISON_FIELDS):
                    if field in fc and fc[field] != cl.get(field):
                        errors.append(f"record.json 声明 {cid} 的 {field} 与冻结声明不一致")
                if fc.get("kind") == "compare" and cl.get("kind") != "compare":
                    errors.append(f"record.json 声明 {cid} 丢失比较类型")
        indep_blockers = _claim_blockers(cl, baseline, findings, st, calcs, facts, legacy=legacy)
        if set(cl.get("blockers") or []) != set(indep_blockers):
            errors.append(f"record.json 声明 {cid} blockers 列表与独立复核结果不符")
        if c_status == "met" and (
            cl.get("blockers")
            or indep_blockers
            or (isinstance(cl.get("counterexample"), str) and cl["counterexample"].strip())
        ):
            errors.append(f"record.json 声明 {cid} 存在未消除阻断项或反证，禁止判为 met")
        if c_status == "conditional" and not (isinstance(cl.get("conditions"), str) and cl["conditions"].strip()):
            errors.append(f"record.json 声明 {cid} 判为 conditional 但缺少 conditions")
        if c_status == "refuted" and not (isinstance(cl.get("counterexample"), str) and cl["counterexample"].strip()):
            errors.append(f"record.json 声明 {cid} 判为 refuted 但缺少 counterexample")
        if c_status == "undelivered" and (set(cl.get("products") or []) - undeliv_set):
            errors.append(f"record.json 声明 {cid} 判为 undelivered 但包含已交付产品")


def _verify_record_invariants(manifest, record, backlog_doc, errors):
    """Verify manifest, remediation_backlog.json, and evidence/record.json internal scientific invariants."""
    hi1_start = len(errors)
    if manifest.get("schema") != "lca-report-manifest/7":
        errors.append(f"manifest.schema 无效: {manifest.get('schema')}")
    if record.get("schema") != "lca-report-record/7":
        errors.append(f"record.schema 无效: {record.get('schema')}")
    if backlog_doc.get("schema") != "lca-remediation-backlog/1":
        errors.append(f"remediation_backlog.json schema 无效: {backlog_doc.get('schema')}")
    try:
        audit = record["audit"]
        meta = record["meta"]
        st = audit["standards"]
        intake = record["intake"]
        baseline = record["baseline"]
        profiles = audit["aspect_profiles"]
        aspects = audit["aspects"]
        record_core = {
            k: record[k]
            for k in ("schema", "evaluator_version", "intake", "baseline", "audit", "decisions", "scripts", "remediation_backlog")
        }
    except KeyError as exc:
        errors.append(f"evidence/record.json 缺少核心字段: {exc}")
        return False, False, False

    if audit.get("schema") != "lca-check/7":
        errors.append(f"audit.schema 无效: {audit.get('schema')}")
    ev_ver = record.get("evaluator_version")
    if not ev_ver or manifest.get("evaluator_version") != ev_ver or meta.get("evaluator_version") != ev_ver or audit.get("evaluator_version") != ev_ver:
        errors.append("evaluator_version 在 manifest / record / meta / audit 之间不一致")

    expected_edition = f"{audit['status']}-{digest(record_core)[:12]}"
    if manifest.get("edition") != expected_edition or meta.get("edition") != expected_edition:
        errors.append(f"edition 指纹不一致: manifest={manifest.get('edition')}, meta={meta.get('edition')}, expected={expected_edition}")
    if audit.get("status") == "blocked":
        errors.append("record.json 中 audit.status 为 blocked，禁止放行")
    if audit.get("errors"):
        errors.append(f"record.json 包含未解决的 audit.errors ({len(audit['errors'])} 条)")
    if manifest.get("status") != audit.get("status") or meta.get("status") != audit.get("status"):
        errors.append("manifest / meta / audit 状态不一致")

    # 5-family coverage & summary count verification
    pef_dnm_n = 1 if (isinstance(st["pef"].get("dnm"), dict) and st["pef"]["dnm"].get("processes")) else 0
    actual_counts = dict(
        pef=len(st["pef"]["datasets"]) + len(st["pef"]["study"]) + len(st["pef"]["hotspots"]) + len(st["pef"]["cutoffs"]) + len(st["pef"]["cff"]) + pef_dnm_n,
        epa=len(st["epa"]["flows"]) + len(st["epa"]["processes"]) + len(st["epa"]["reviews"]),
        ilcd=len(st["ilcd"]["datasets"]),
        ecoinvent=len(st["ecoinvent"]["exchanges"]),
        normative=len(st.get("normative", [])),
    )
    cov = st.get("coverage", {})
    recomp_missing = []
    recomp_insuff = []
    for fam, cnt in actual_counts.items():
        c_entry = cov.get(fam, {}) if isinstance(cov, dict) else {}
        c_st = c_entry.get("status")
        if cnt > 0:
            if c_st != "evaluated":
                errors.append(f"record.json standards.coverage.{fam} 有实质记录但状态为 {c_st}")
        elif c_st in ("not_applicable", "insufficient_evidence"):
            if not (isinstance(c_entry.get("basis"), str) and c_entry["basis"].strip()):
                errors.append(f"record.json standards.coverage.{fam} ({c_st}) 缺少 basis 说明")
            if c_st == "insufficient_evidence":
                recomp_insuff.append(fam)
        else:
            recomp_missing.append(fam)
    if sorted(st.get("summary", {}).get("missing_families", [])) != sorted(recomp_missing):
        errors.append(f"record.json missing_families={st.get('summary', {}).get('missing_families')} 与实际覆盖不符 ({recomp_missing})")
    if sorted(st.get("summary", {}).get("insufficient_families", [])) != sorted(recomp_insuff):
        errors.append(f"record.json insufficient_families={st.get('summary', {}).get('insufficient_families')} 与实际覆盖不符 ({recomp_insuff})")

    # 6-aspect completeness & status consistency
    if set(profiles.keys()) != set(ASPECTS_ORDER) or set(aspects.keys()) != set(ASPECTS_ORDER):
        errors.append("record.json aspect_profiles 或 aspects 缺少六大规范方面键")
    else:
        for aid in ASPECTS_ORDER:
            p = profiles[aid]
            af = aspects[aid].get("findings", [])
            if p.get("findings_count") != len(af):
                errors.append(f"record.json 方面 {aid} findings_count 与明细不符")
        all_uneval = all(profiles[aid].get("status") in ("not_evaluated", "not_applicable") for aid in ASPECTS_ORDER)
        unanswered = (audit.get("claims_denominator") or {}).get("unanswered") or []
        if audit.get("status") == "ready" and (unanswered or recomp_missing or all_uneval):
            errors.append(
                f"audit.status 宣称 ready 但仍有未答声明、缺失标准体系或六方面全未评 "
                f"(unanswered={unanswered}, missing_families={recomp_missing}, all_unevaluated={all_uneval})"
            )

    # Re-verify standards summary counts
    ss = st["summary"]
    if ss["pef"]["study"] != len(st["pef"]["study"]) or ss["pef"]["datasets"] != len(st["pef"]["datasets"]):
        errors.append("record.json standards.summary.pef 计数与明细不符")
    if ss["pef"].get("unconditional_studies") != sum(1 for x in st["pef"]["study"] if x.get("unconditional_eligible")):
        errors.append("record.json standards.summary.pef.unconditional_studies 与明细不符")
    if ss["pef"]["premise_conflicts"] != len(st["pef"]["premise_conflicts"]):
        errors.append("record.json standards.summary.pef.premise_conflicts 与明细不符")
    if ss["epa"]["flows"] != len(st["epa"]["flows"]) or ss["epa"]["processes"] != len(st["epa"]["processes"]) or ss["epa"]["reviews"] != len(st["epa"]["reviews"]):
        errors.append("record.json standards.summary.epa 计数与明细不符")
    if ss["epa"]["premise_conflicts"] != len(st["epa"]["premise_conflicts"]):
        errors.append("record.json standards.summary.epa.premise_conflicts 与明细不符")
    if ss["ilcd"]["datasets"] != len(st["ilcd"]["datasets"]) or ss["ilcd"]["premise_conflicts"] != len(st["ilcd"]["premise_conflicts"]):
        errors.append("record.json standards.summary.ilcd 计数与明细不符")
    if ss["ecoinvent"]["exchanges"] != len(st["ecoinvent"]["exchanges"]) or ss["ecoinvent"]["premise_conflicts"] != len(st["ecoinvent"]["premise_conflicts"]):
        errors.append("record.json standards.summary.ecoinvent 计数与明细不符")
    if ss["ecoinvent"].get("unpropagated") != sum(1 for x in st["ecoinvent"]["exchanges"] if not x.get("propagated")):
        errors.append("record.json standards.summary.ecoinvent.unpropagated 与明细不符")
    norm_list = st.get("normative", [])
    norm_clauses = sum(len(s.get("clauses", [])) for s in norm_list)
    norm_conflicts = sum(
        1 for s in norm_list if s.get("applicable") for cl in s.get("clauses", []) if cl.get("state") == "conflict"
    )
    norm_scope_only = sum(1 for s in norm_list if s.get("depth") == "scope_only")
    sn = ss.get("normative", {})
    if (
        sn.get("standards") != len(norm_list)
        or sn.get("clauses") != norm_clauses
        or sn.get("conflicts") != norm_conflicts
        or sn.get("scope_only") != norm_scope_only
        or ss.get("total_normative_conflicts") != norm_conflicts
    ):
        errors.append("record.json standards.summary.normative 或 total_normative_conflicts 与明细不符")
    total_pc = (
        len(st["pef"]["premise_conflicts"])
        + len(st["epa"]["premise_conflicts"])
        + len(st["ilcd"]["premise_conflicts"])
        + len(st["ecoinvent"]["premise_conflicts"])
    )
    if ss["total_premise_conflicts"] != total_pc or len(st["premise_conflicts"]) != total_pc:
        errors.append(f"record.json total_premise_conflicts={ss['total_premise_conflicts']} 与实际冲突数 {total_pc} 不符")

    # Hard Invariant 1
    hi1_before = len(errors)
    _reverify_hard_invariant_1(audit, st, errors)
    hi1_ok = len(errors) == hi1_before

    # Hard Invariant 2
    hi2_before = len(errors)
    _reverify_hard_invariant_2(record, audit, st, errors)
    hi2_ok = len(errors) == hi2_before

    # Remediation backlog recomputation & standalone JSON consistency
    bl_before = len(errors)
    exp_backlog = _build_remediation_backlog(audit.get("findings", []), st, baseline, audit.get("declared_claims", []))
    if audit.get("remediation_backlog") != exp_backlog:
        errors.append("record.json audit.remediation_backlog 与独立重算整改清单不符")
    if record.get("remediation_backlog") != exp_backlog:
        errors.append("record.json 顶层 remediation_backlog 与 audit.remediation_backlog 不符")
    if (
        backlog_doc.get("study_id") != intake.get("id")
        or backlog_doc.get("company") != intake.get("company", "")
        or backlog_doc.get("production_version") != intake.get("version", "")
        or backlog_doc.get("evaluator_version") != ev_ver
        or backlog_doc.get("items") != exp_backlog
    ):
        errors.append("remediation_backlog.json 元数据或条目内容与 evidence/record.json 不一致")
    bl_ok = len(errors) == bl_before

    # Decisions internal invariants (if present)
    from ..decisions import IMPL_STATUSES, _is_model_structure_ref

    dec = record.get("decisions")
    if isinstance(dec, dict):
        if dec.get("status") == "blocked" or dec.get("errors"):
            errors.append("record.json decisions 状态为 blocked 或含未解决错误")
        chains = dec.get("chains", [])
        ds = dec.get("summary", {})

        def _qualifies(rr):
            src = rr.get("source")
            ref_s = rr.get("ref", "")
            if src == "script":
                return True
            if src in ("native", "baseline"):
                alias, _, pos = ref_s.partition("#")
                return _is_model_structure_ref(alias, pos)
            if src == "history":
                if "exec_proof" in rr and rr["exec_proof"] is not True:
                    return False
                return rr.get("kind") in ("handle_text", "handle_json", "event", "event_range")
            return False

        for c in chains:
            impl = c.get("implementation", {})
            st_i = impl.get("status")
            if st_i not in IMPL_STATUSES:
                errors.append(f"record.json decisions 链 {c.get('id')} 落地状态无效: {st_i!r}")
            ev_flag = impl.get("execution_verified")
            chain_has_qual = any(_qualifies(rr) for rr in c.get("resolved_refs", []))
            if st_i == "model_updated":
                if type(ev_flag) is not bool:
                    errors.append(f"record.json decisions 链 {c.get('id')} execution_verified 类型无效: {ev_flag!r}")
                elif ev_flag is True and not chain_has_qual:
                    errors.append(f"record.json decisions 链 {c.get('id')} execution_verified=True 但无合格模型/执行引用")
            elif ev_flag is not None:
                errors.append(f"record.json decisions 链 {c.get('id')} 非 model_updated 却带 execution_verified={ev_flag!r}")
            for idx_h, hi in enumerate(c.get("human_interventions", []), 1):
                h_landed = hi.get("landed")
                h_ev = hi.get("execution_verified")
                if h_landed not in IMPL_STATUSES:
                    errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} landed 状态无效: {h_landed!r}")
                    continue
                if h_landed == "model_updated":
                    if type(h_ev) is not bool:
                        errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} execution_verified 类型无效: {h_ev!r}")
                    elif h_ev is True:
                        hi_qual = any(_qualifies(rr) for rr in hi.get("resolved_refs", []))
                        inherited_ok = st_i == "model_updated" and ev_flag is True and chain_has_qual and bool(hi.get("resolved_refs"))
                        if not (hi_qual or inherited_ok):
                            errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} execution_verified=True 但无合格模型/执行引用")
                elif h_ev is not None:
                    errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} 非 model_updated 却带 execution_verified={h_ev!r}")
        all_hi_rec = [hi for c in chains for hi in c.get("human_interventions", [])]
        if (
            ds.get("chains") != len(chains)
            or ds.get("model_updated") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "model_updated")
            or "verified_model_updates" not in ds
            or "unverified_model_updates" not in ds
            or ds.get("verified_model_updates")
            != sum(
                1
                for c in chains
                if c.get("implementation", {}).get("status") == "model_updated"
                and c.get("implementation", {}).get("execution_verified") is True
            )
            or ds.get("document_only") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "document_only")
            or ds.get("discussed_only") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "discussed_only")
            or ds.get("reverted", 0) != sum(1 for c in chains if c.get("implementation", {}).get("status") == "reverted")
            or ds.get("partially_landed", 0) != sum(1 for c in chains if c.get("implementation", {}).get("status") == "partially_landed")
            or ds.get("unconfirmed") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "unconfirmed")
            or ds.get("evolution_steps", 0) != sum(len(c.get("evolution", [])) for c in chains)
            or ds.get("human_interventions", 0) != len(all_hi_rec)
            or ds.get("human_interventions_landed", 0)
            != sum(1 for hi in all_hi_rec if hi.get("landed") == "model_updated" and hi.get("execution_verified") is True)
            or ds.get("human_interventions_unlanded", 0)
            != sum(1 for hi in all_hi_rec if not (hi.get("landed") == "model_updated" and hi.get("execution_verified") is True))
            or ds.get("unverified_model_updates")
            != sum(
                1
                for c in chains
                if c.get("implementation", {}).get("status") == "model_updated"
                and c.get("implementation", {}).get("execution_verified") is not True
            )
        ):
            errors.append("record.json decisions.summary 计数与 chains 明细不符")

    _ = hi1_start
    return hi1_ok, hi2_ok, bl_ok


def verify_report(report_dir):
    """Independently verify a sealed v7 report directory across manifest, record, backlog, CSV, HTML, Markdown & anchors."""
    root = Path(report_dir)
    errors = []
    checks = dict(
        manifest=False,
        record_invariants=False,
        remediation_backlog=False,
        hard_invariant_1=False,
        hard_invariant_2=False,
        evidence_copies=False,
        tables=[],
        html=False,
        markdown=False,
        anchors=False,
    )

    def _result(files_count=0, checked_tables=()):
        return dict(
            ok=not errors,
            schema="lca-verify/7",
            evaluator_version=EVALUATOR_VERSION,
            status="verified" if not errors else "failed",
            report_dir=str(root),
            files_checked=files_count,
            checked_tables=list(checked_tables),
            errors=errors,
            checks=checks,
        )

    if not root.is_dir() or root.is_symlink():
        errors.append(f"报告目录不存在或为符号链接: {report_dir}")
        return _result()

    # 1. Safe non-following filesystem walk (reject symlinks, non-regular entries, legacy files)
    actual_files = {}
    for cur_str, dirnames, filenames in os.walk(root, followlinks=False):
        cur = Path(cur_str)
        for d in list(dirnames):
            dp = cur / d
            if dp.is_symlink():
                errors.append(f"报告目录内禁止符号链接目录: {dp.relative_to(root)}")
                dirnames.remove(d)
        for f in sorted(filenames):
            fp = cur / f
            rel = fp.relative_to(root).as_posix()
            if fp.is_symlink():
                errors.append(f"报告目录内禁止符号链接文件: {rel}")
                continue
            if not fp.is_file():
                errors.append(f"报告目录内发现非常规文件: {rel}")
                continue
            if rel in FORBIDDEN_LEGACY_FILES:
                errors.append(f"报告目录残留已废除旧版文件: {rel}")
            if rel != "manifest.json":
                actual_files[rel] = sha(fp.read_bytes())

    for req_file in REQUIRED_CORE_FILES:
        if req_file != "manifest.json" and req_file not in actual_files:
            errors.append(f"缺少必要交付文件: {req_file}")
    if not (root / "manifest.json").is_file() or (root / "manifest.json").is_symlink():
        errors.append("缺少必要交付文件: manifest.json")
    if errors:
        return _result(len(actual_files))

    try:
        manifest = _strict_json(root / "manifest.json")
        record_raw = (root / "evidence" / "record.json").read_bytes()
        record = _strict_json(root / "evidence" / "record.json")
        backlog_raw = (root / "remediation_backlog.json").read_bytes()
        backlog_doc = _strict_json(root / "remediation_backlog.json")
    except (ValueError, KeyError, OSError) as exc:
        errors.append(f"JSON 解析或非有限数值错误: {exc}")
        return _result(len(actual_files))

    m_before = len(errors)
    if manifest.get("outputs") != actual_files:
        missing = sorted(set(manifest.get("outputs", {})) - set(actual_files))
        extra = sorted(set(actual_files) - set(manifest.get("outputs", {})))
        changed = sorted(k for k in actual_files.keys() & manifest.get("outputs", {}).keys() if actual_files[k] != manifest["outputs"][k])
        errors.append(f"交付清单 SHA-256 不一致 (缺失={missing}, 新增={extra}, 篡改={changed})")
    if sha(record_raw) != manifest.get("record_sha256"):
        errors.append("manifest.record_sha256 与 evidence/record.json 不一致")
    if sha(backlog_raw) != manifest.get("remediation_backlog_sha256"):
        errors.append("manifest.remediation_backlog_sha256 与 remediation_backlog.json 不一致")
    checks["manifest"] = len(errors) == m_before

    # 2. Internal record.json, manifest & remediation_backlog.json invariants
    rec_before = len(errors)
    hi1_ok, hi2_ok, bl_ok = _verify_record_invariants(manifest, record, backlog_doc, errors)
    checks["hard_invariant_1"] = hi1_ok
    checks["hard_invariant_2"] = hi2_ok
    checks["remediation_backlog"] = bl_ok
    checks["record_invariants"] = len(errors) == rec_before
    if any("缺少核心字段" in e for e in errors):
        return _result(len(actual_files))

    intake = record["intake"]
    baseline = record["baseline"]
    audit = record["audit"]
    dec = record.get("decisions")
    scripts = record.get("scripts", {})
    eval_ver = audit.get("evaluator_version") or record.get("evaluator_version") or EVALUATOR_VERSION

    # 3. Verify archived flat evidence copies for ALL cited documents
    ev_before = len(errors)
    ev_links, _ = collect_cited_refs(intake, baseline, audit, dec, scripts)
    cited_aliases = set(collect_cited_doc_aliases(ev_links, intake))
    fname_to_sha = {}
    for alias, doc in intake.get("documents", {}).items():
        fname = doc.get("file", "")
        if Path(fname).name != fname or "/" in fname or "\\" in fname:
            errors.append(f"原件文件名非扁平路径: {alias} -> {fname}")
            continue
        rel_src = f"evidence/source-{fname}"
        fname_to_sha[rel_src] = (alias, doc.get("sha256"))
        if alias in cited_aliases and actual_files.get(rel_src) != doc.get("sha256"):
            errors.append(f"已引用原件归档副本 {rel_src} 缺失或与接收指纹不符 ({alias})")
    for rel_src, actual_hash in actual_files.items():
        if rel_src.startswith("evidence/source-"):
            if rel_src not in fname_to_sha:
                errors.append(f"报告包含未在 intake 中登记的原件副本: {rel_src}")
            else:
                alias, want_hash = fname_to_sha[rel_src]
                if actual_hash != want_hash:
                    errors.append(f"原件归档副本 {rel_src} 与接收指纹不符 ({alias})")
    checks["evidence_copies"] = len(errors) == ev_before

    # Derive expectations from the archived record, independently of the emitted CSV and prose.
    aspects = build_aspects_standards_rows(record)
    interventions = [(c["id"], hi) for c in (dec or {}).get("chains", []) for hi in c.get("human_interventions", [])]
    checks["tables"] = verify_tables(root, actual_files, record, backlog_doc, eval_ver, aspects, interventions, errors)
    verify_books(root, actual_files, record, eval_ver, aspects, interventions, checks, errors)
    return _result(len(actual_files), checks["tables"])
