"""v7 LCA evaluation auditor: 6-Aspect × Authoritative Standards & Hard Invariant 2 (Claim Integrity Guard).

Validates the v7 evaluation.json (`lca-eval/7`) contract:
  - Explicitly rejects legacy self-invented L1–L4 `verdicts` tables (`legacy_verdicts_removed`)
  - Runs embedded deterministic LCA calculators (balances, LP bounds, allocation, ledgers, etc.)
  - Runs all 5 authoritative international/national standards paths (Hard Invariant 1)
  - Organizes and validates findings across the 6 canonical LCA evaluation aspects (I–VI)
  - Verifies every evidence/baseline/script/calc reference and numeric source binding
  - Enforces Hard Invariant 2 on production-declared claims (`declared_claims`):
    no silent omission or weak rewriting of frozen claims, strict blocking of `met` on any
    S3/unresolved defect, premise/normative/calc conflict, reversible comparison, missing
    positive evidence, or `scope_only`-only standards — with ZERO exemption for `background_db_gap`
  - Builds deterministic 6-aspect profiles (`aspect_profiles`) and priority-sorted `remediation_backlog`
"""

import math
import re

from . import EVALUATOR_VERSION
from .analysis import CALCULATORS, calculator
from .analysis.uncertainty import classify
from .frozen import require
from .inputs import COMPARISON_FIELDS, ident
from .locators import lookup
from .native import number
from .standards_eval import (
    ASPECTS_META,
    ASPECTS_ORDER,
    ROOT_CAUSES,
    evaluate_standards,
    infer_tool_aspect,
    reconcile_fact_evidence_levels,
)
from .units import ALLOWED_ERRORS

LIFECYCLE_STAGES = {
    "raw_materials",
    "transport",
    "manufacturing",
    "packaging_distribution",
    "use_maintenance",
    "end_of_life",
    "enterprise_wide",
    "cross_stage",
}
FINDING_STATUSES = {
    "verified",
    "conditional",
    "omitted",
    "missing",
    "incomplete",
    "conflict",
    "unknown",
    "inapplicable",
}
SEVERITIES = {"S0", "S1", "S2", "S3", "SU"}
SEVERITY_RANK = {"S3": 0, "SU": 1, "S2": 2, "S1": 3, "S0": 4}
EVIDENCE_LEVELS = {"E1", "E2", "E3", "E4", "E5"}
CLAIM_STATUSES = {
    "met",
    "conditional",
    "not_met",
    "refuted",
    "unknown",
    "scope_only",
    "undelivered",
}
QUANT_FAMILY_BY_CODE = {
    "PEF": "pef",
    "EPA": "epa",
    "ILCD": "ilcd",
    "ECO": "ecoinvent",
}


def _norm_text(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _extract_products(item):
    """Unified product list extraction: None/[] means study-wide (affects all products)."""
    if item.get("products") is not None:
        return item["products"]
    if item.get("product") is not None:
        return [item["product"]]
    return []


def _validate_ref(ref, store, intake, baseline, scripts, calc_results, cache):
    """Validate a locator against evidence, baseline/native, registered script, or embedded calculation."""
    require(isinstance(ref, str) and "#" in ref, f"invalid locator format: {ref!r}")
    prefix, _, pos = ref.partition("#")
    require(prefix and pos, f"incomplete locator: {ref!r}")
    if prefix == "calc":
        lookup(calc_results, "#" + pos)
        return "calc"
    if prefix in ("baseline", "native"):
        root = baseline if prefix == "baseline" else baseline.get("models", {})
        lookup(root, "#" + pos)
        return prefix
    if prefix.startswith("script:"):
        sid = prefix.split(":", 1)[1]
        require(sid in scripts, f"unknown script id in locator {ref!r}")
        lookup(scripts[sid]["outputs"], "#" + pos)
        return "script"
    if prefix in intake["documents"]:
        store.validate_evidence_ref(ref, cache, intake=intake)
        return "evidence"
    raise ValueError(f"unknown locator prefix in {ref!r}")


def _clean_str(val):
    if val is None:
        return ""
    return str(val).replace("\r\n", "\n").replace("\r", "\n")


def _all_str_subset(prods, valid_products):
    return isinstance(prods, list) and all(isinstance(p, str) for p in prods) and set(prods) <= valid_products


COMPARISON_TOOLS = ("bounds", "scenarios", "flip", "simulate", "monte-carlo")


def _legacy_comparison_calc(prod_set, calc_results):
    """Only replay the original v7.0/7.1 comparison rule for sealed records."""
    for rec in calc_results.values():
        if rec.get("status") != "computed":
            continue
        tool = rec.get("tool")
        if tool not in COMPARISON_TOOLS:
            continue
        c_prods = rec.get("products") or []
        if c_prods and (not prod_set or not (prod_set <= set(c_prods))):
            continue
        res = rec.get("result") or {}
        if tool in ("simulate", "monte-carlo"):
            if not (isinstance(res.get("threshold"), dict) and res["threshold"]):
                continue
        elif tool == "bounds":
            layers = res.get("layers") or {}
            if not isinstance(layers.get("HE") or layers.get("H"), dict):
                continue
        return True
    return False


def _run_embedded_calculations(calcs, valid_products):
    """Deterministically execute any reviewer-supplied pure LCA calculator inputs."""
    results = {}
    errors = []
    if calcs is None:
        return results, errors
    require(isinstance(calcs, list), "evaluation.calculations must be a list")
    for item in calcs:
        require(isinstance(item, dict), "each calculation must be an object")
        cid = ident(item.get("id"))
        tool = item.get("tool")
        require(cid not in results, f"duplicate calc id {cid!r}")
        require(tool in CALCULATORS, f"unknown calculator {tool!r} in calc {cid}")
        prods = _extract_products(item)
        if not _all_str_subset(prods, valid_products):
            errors.append(dict(code="unknown_product", target=f"calc:{cid}", message=f"计算 {cid} 引用了未声明产品"))
            prods = []
        refs = item.get("refs") or []
        if not isinstance(refs, list):
            errors.append(dict(code="invalid_refs", target=f"calc:{cid}", message=f"计算 {cid} refs 必须为数组"))
            refs = []
        explicit_aspect = item.get("aspect")
        if explicit_aspect is not None:
            if explicit_aspect in ASPECTS_META:
                aspect = explicit_aspect
            else:
                errors.append(dict(code="invalid_aspect", target=f"calc:{cid}", message=f"计算 {cid} 方面编号无效: {explicit_aspect!r}"))
                aspect = infer_tool_aspect(tool)
        else:
            aspect = infer_tool_aspect(tool)

        fn, title, group = calculator(tool)
        try:
            res = fn(item["input"])
            results[cid] = dict(
                id=cid,
                tool=tool,
                aspect=aspect,
                title=_clean_str(item.get("title") or title),
                group=group,
                products=prods,
                unit=item.get("unit"),
                basis=_clean_str(item.get("basis")),
                refs=refs,
                result=res,
                status="computed",
            )
            if tool in COMPARISON_TOOLS:
                for key in ("comparison_scope", "direction"):
                    if key in item:
                        results[cid][key] = item[key]
        except ALLOWED_ERRORS as exc:
            errors.append(dict(code="calc_failed", target=cid, message=f"计算 {cid} ({tool}) 失败: {exc}"))
            results[cid] = dict(
                id=cid,
                tool=tool,
                aspect=aspect,
                title=_clean_str(item.get("title") or title),
                group=group,
                products=prods,
                unit=item.get("unit"),
                basis=_clean_str(item.get("basis")),
                refs=refs,
                result=None,
                status="failed",
                error=str(exc),
            )
    return results, errors


def _calc_conflict_reason(cid, rec):
    """Inspect tool-specific physical/mathematical conflict signals."""
    if rec["status"] == "failed":
        return f"关联计算 {cid} ({rec['tool']}) 执行失败"
    res = rec.get("result")
    if not isinstance(res, dict):
        return None
    tool = rec["tool"]
    if res.get("conflict") is True:
        return f"关联计算 {cid} ({tool}) 检出物理或对账冲突"
    if tool == "rights" and any(isinstance(v, dict) and v.get("conflict") is True for v in res.values()):
        return f"绿电/权益凭证对账 {cid} 存在重复分配或超配冲突"
    if tool == "balance" and res.get("zero_possible") is False:
        return f"物理守恒平衡 {cid} 残差区间不含零（物理不闭合）"
    if tool == "bounds":
        layers = res.get("layers", {})
        obs = layers.get("HE") or layers.get("H")
        if isinstance(obs, dict) and obs.get("status") == "infeasible":
            return f"联合约束 {cid} 在观测层不可行（冲突约束 {obs.get('conflict', [])}）"
    if tool == "evidence" and any(g.get("intersection") is None for g in res.get("groups", [])):
        return f"同源证据核对 {cid} 存在不相交区间冲突"
    return None


def _resolve_ref_value(ref, store, intake, baseline, scripts, calc_results, cache):
    """Read the actual value at a validated evidence/baseline/native/script/calc locator."""
    alias, sep, pos = ref.partition("#")
    require(sep and pos, f"invalid locator {ref!r}")
    if alias == "baseline":
        return lookup(baseline, "#" + pos)
    if alias == "native":
        return lookup(baseline.get("models", {}), "#" + pos)
    if alias == "calc":
        cid, _, sub = pos.lstrip("/").partition("/")
        return lookup(calc_results[cid], "#/" + sub) if sub else calc_results[cid]
    if alias.startswith("script:"):
        sid = alias.split(":", 1)[1]
        return lookup(scripts[sid]["outputs"], "#" + pos)
    return store.read_evidence(ref, cache, intake=intake)


def _as_finite_float(val, label):
    if isinstance(val, bool):
        raise ValueError(f"{label} 不能为布尔值")
    if isinstance(val, (int, float)):
        return number(val)
    if isinstance(val, str):
        cleaned = val.strip().replace(",", "")
        try:
            return number(float(cleaned))
        except ValueError as exc:
            raise ValueError(f"{label} 无法解析为数值: {val!r}") from exc
    raise ValueError(f"{label} 无法解析为数值: {val!r}")


def _comparison_reversible(claim, calc_results):
    """Detect indeterminate/reversible comparisons across BOTH cited refs AND all matching comparison calcs."""
    c_prods_set = set(claim.get("products", []))
    candidate_ids = []
    for ref in claim.get("evidence_refs", []):
        if isinstance(ref, str) and ref.startswith("calc#/"):
            cid = ref.removeprefix("calc#/").split("/", 1)[0]
            if cid in calc_results and cid not in candidate_ids:
                candidate_ids.append(cid)
    # Scan ALL comparison-relevant calculations covering this product set (prevents omission bypass)
    for cid, rec in calc_results.items():
        if cid in candidate_ids or rec["tool"] not in COMPARISON_TOOLS:
            continue
        r_prods = set(rec.get("products", []))
        if not r_prods or (c_prods_set and c_prods_set <= r_prods) or (r_prods and r_prods <= c_prods_set):
            candidate_ids.append(cid)

    reasons = []
    for cid in candidate_ids:
        rec = calc_results.get(cid)
        if not rec or rec["status"] != "computed" or not isinstance(rec.get("result"), dict):
            continue
        res = rec["result"]
        tool = rec["tool"]
        if tool == "bounds":
            layers = res.get("layers", {})
            obs = layers.get("HE") or layers.get("H")
            if isinstance(obs, dict):
                st = obs.get("status")
                if st == "bounded":
                    lo, hi = obs["lo"], obs["hi"]
                    if lo <= 0 <= hi:
                        reasons.append(f"联合可行域 {cid} 观测层区间 [{lo}, {hi}] 跨越零点，不支持无条件单向结论")
                elif st in ("unbounded", "infeasible"):
                    reasons.append(f"联合可行域 {cid} 观测层状态为 {st}，不支持无条件单向结论")
        elif tool == "scenarios":
            st = res.get("state")
            lo, hi = res.get("lo"), res.get("hi")
            if st in ("unresolved", "equivalent") or (lo is not None and hi is not None and lo <= 0 <= hi):
                reasons.append(f"多情景检验 {cid} 状态为 {st}（区间 [{lo}, {hi}]），方向未稳健锁定")
        elif tool == "flip":
            attainable = [r for r in res.get("roots", []) if isinstance(r, dict) and r.get("attainable")]
            if res.get("state") in ("unresolved", "equivalent") or attainable:
                reasons.append(f"翻转点分析 {cid} 检出可行翻转点或区间未定（state={res.get('state')}, attainable={len(attainable)}）")
        elif tool in ("simulate", "monte-carlo"):
            thr = res.get("threshold") or {}
            if isinstance(thr, dict) and thr:
                below = thr.get("below_zero", 0)
                above = thr.get("above_zero", 0)
                equiv = thr.get("equivalent", 0)
                lower = thr.get("lower")
                higher = thr.get("higher")
                crossed = below > 0 and above > 0
                has_ties = (below + above) < 1.0 - 1e-12
                has_equiv = equiv > 0
                not_unanimous = (
                    lower is not None
                    and higher is not None
                    and max(lower, higher) < 1.0 - 1e-12
                )
                if crossed or has_ties or has_equiv or not_unanimous:
                    reasons.append(
                        f"配对不确定性传播 {cid} 存在方向翻转、容差等价或零点平局 "
                        f"(below_zero={below}, above_zero={above}, equivalent={equiv})"
                    )
    return list(dict.fromkeys(reasons))


def _supports_relation(rec, pair, relation):
    """Compare left vs right, independent of product order and the calculator's subtraction order."""
    result = rec["result"]
    order = result.get("direction", rec.get("direction", "left-right"))
    if order not in ("left-right", "right-left") or rec.get("direction", order) != order:
        return False
    minuend = rec["products"][0 if order == "left-right" else 1]
    smaller = pair[0] if relation == "lower" else pair[1]
    negative = minuend == smaller
    if rec["tool"] in ("simulate", "monte-carlo"):
        return (result.get("threshold") or {}).get("lower" if negative else "higher") == 1
    if rec["tool"] == "bounds":
        interval = result["layers"].get("HE") or result["layers"]["H"]
        lo, hi = interval.get("lo"), interval.get("hi")
    elif rec["tool"] == "flip":
        lo, hi = result["range"]
    else:
        lo, hi = result["lo"], result["hi"]
    return lo is not None and hi is not None and (hi < 0 if negative else lo > 0)


def _comparison_blockers(claim, calculations):
    """Scope is supplied by the researcher, not inferred from keywords or matching products."""
    scope, unit = claim.get("comparison_scope"), claim.get("unit")
    require_support = claim.get("status") == "met"
    pair = [claim.get("left"), claim.get("right")]
    relation, ids = claim.get("relation"), claim.get("scenario_ids")
    reasons = []
    if not all(isinstance(v, str) and v.strip() for v in (scope, unit, *pair)) or relation not in ("lower", "higher"):
        reasons.append("须对照原文明确比较对象 left/right、范围 comparison_scope、单位 unit 及关系 relation (lower/higher)")
    elif pair[0] == pair[1] or sorted(claim["products"]) != sorted(pair):
        reasons.append("比较双方须与声明的两个产品一致")
    if ids is not None and not (
        isinstance(ids, list) and ids and all(isinstance(i, str) and i.strip() for i in ids)
        and len(set(ids)) == len(ids)
    ):
        reasons.append("指定情景 scenario_ids 须为不重复的非空情景编号")
        ids = None

    cited = {
        ref.split("/")[1] for ref in claim.get("evidence_refs", [])
        if isinstance(ref, str) and re.fullmatch(r"calc#/[^/]+(?:/result(?:/.*)?)?", ref)
    }
    matching = {}
    supported = False
    covered = set()
    for cid, rec in calculations.items():
        if rec["tool"] not in COMPARISON_TOOLS or rec["status"] != "computed":
            continue
        products = rec.get("products") or []
        if products and not set(claim["products"]) <= set(products):
            continue
        other = rec.get("comparison_scope")
        if not scope or not isinstance(other, str) or not other.strip():
            if require_support and scope:
                reasons.append(f"计算 {cid} 未标明 comparison_scope，无法区分总量和分项")
            if require_support:
                matching[cid] = rec
            continue
        if _norm_text(scope) != _norm_text(other):
            continue
        result = rec["result"]
        if ids and rec["tool"] == "scenarios":
            # Other scenarios remain in the report but do not widen a finite claim.
            rows = [b for b in result["branches"] if b["id"] in ids]
            if not rows:
                continue
            lo, hi = min(b["lo"] for b in rows), max(b["hi"] for b in rows)
            result = dict(result, branches=rows, lo=lo, hi=hi, state=classify(lo, hi, result["delta"]))
            rec = dict(rec, result=result)
        matching[cid] = rec
        if not require_support:
            continue
        if products != pair and products != pair[::-1]:
            reasons.append(f"计算 {cid} 须按左右输入顺序标明两个产品")
        elif (result.get("unit") or rec.get("unit")) != unit or rec.get("unit") not in (None, unit):
            reasons.append(f"计算 {cid} 与声明的比较单位不一致")
        elif not _supports_relation(rec, pair, relation):
            reasons.append(f"计算 {cid} 的差值方向不支持声明的大小关系 {relation}")
        elif cid in cited:
            supported = True
            covered.update(b["id"] for b in result.get("branches", []))
    reversals = _comparison_reversible(claim, matching)
    if not require_support:
        return reversals
    reasons.extend(reversals)
    if not supported:
        reasons.append("比较型主张缺少覆盖全部待比产品的定量稳健性复算引用，须核对范围和单位")
    elif ids and not set(ids) <= covered:
        reasons.append("引用的复算未覆盖全部指定情景")
    return reasons


def _is_substantive_normative(ns):
    """True only when a normative standard is applicable, backed by full text or public guide,
    and has at least one substantive (non-inapplicable) clause evaluation."""
    return bool(
        ns.get("applicable")
        and ns.get("depth") in ("full_text_verified", "public_guide")
        and any(cl.get("state") != "inapplicable" for cl in (ns.get("clauses") or []))
    )


def _claim_blockers(claim, baseline, all_findings, standards_res, calc_results, norm_facts, *, legacy=False):
    """Collect all deterministic blockers preventing status='met' on a declared claim.

    CRITICAL HARD RULE: root_cause=='background_db_gap' NEVER exempts, suppresses, or weakens any blocker.
    """
    blockers = []
    claim_prods = list(claim.get("products") or [])
    claim_prod_set = set(claim_prods)
    mapped_aspect_set = set(claim.get("mapped_aspects") or [])
    mapped_std_set = set(claim.get("mapped_standards") or [])
    undeliv_set = set(baseline["products"].get("undelivered", []))
    failed_set = set(baseline["products"].get("failed", [])) | set(baseline["products"].get("partial_failed", []))

    # 1. Baseline & product delivery integrity
    for p in claim_prods:
        if p in undeliv_set:
            blockers.append(f"产品 {p} 未交付计算模型")
        if p in failed_set:
            blockers.append(f"产品 {p} 存在原生模型复算失败")
        for ex in baseline.get("excluded_models", []):
            if p in ex.get("products", []):
                blockers.append(f"产品 {p} 存在缺件被排除模型 ({ex.get('directory', '')}: {ex.get('reason', '')})")
        for case, m in baseline.get("models", {}).items():
            if m["product"] == p and m.get("declaration_conflicts"):
                blockers.append(f"产品 {p} 模型 {case} 声明值与复算存在冲突: {', '.join(m['declaration_conflicts'])}")
    if baseline.get("reference_conflicts"):
        blockers.append(f"基线存在 {len(baseline['reference_conflicts'])} 项 TIDAS/过程版本引用冲突")
    if baseline.get("process_failures"):
        blockers.append(f"基线存在 {len(baseline['process_failures'])} 份 TIDAS 过程文件解析失败")

    # 2. Findings in mapped aspects OR enterprise-wide S3/SU (zero background_db_gap exemption)
    for f in all_findings:
        if f.get("status") == "inapplicable":
            continue
        f_prods = f.get("products") or []
        affects = (not f_prods) or bool(set(f_prods) & claim_prod_set)
        if not affects:
            continue
        in_mapped = f["aspect"] in mapped_aspect_set
        f_sev = f.get("severity")
        f_st = f.get("status")
        is_enterprise_severe = f_sev in ("S3", "SU") and (not f_prods or f.get("stage") == "enterprise_wide")
        if is_enterprise_severe:
            blockers.append(f"存在企业级 {f_sev} 严重/未知缺陷 [{f['id']}]: {f['summary']}")
        elif in_mapped and f_sev in ("S3", "SU"):
            blockers.append(f"关联方面 {f['aspect']} 存在 {f_sev} 严重/未知缺陷 [{f['id']}]: {f['summary']}")
        elif in_mapped and f_st in ("omitted", "missing", "incomplete", "conflict", "unknown"):
            blockers.append(f"关联方面 {f['aspect']} 存在未解决缺口/冲突/未知项 [{f['id']}] ({f_st}): {f['summary']}")

    # 3. Standards premise conflicts & normative conflicts (zero background_db_gap exemption)
    for family_key, std_code, list_key in (
        ("pef", "PEF", "datasets"),
        ("pef", "PEF", "study"),
        ("epa", "EPA", "flows"),
        ("epa", "EPA", "processes"),
        ("epa", "EPA", "reviews"),
        ("ilcd", "ILCD", "datasets"),
        ("ecoinvent", "ECO", "exchanges"),
    ):
        for rec in standards_res.get(family_key, {}).get(list_key, []):
            rp = rec.get("product")
            matches_prod = (rp is None) or (rp in claim_prod_set)
            if rec.get("premise_conflicts") and (matches_prod or (std_code in mapped_std_set and rp is None)):
                blockers.append(
                    f"在 {family_key.upper()} ({rec.get('id')}) 存在 {len(rec['premise_conflicts'])} 项事实前提冲突"
                )
    for st in standards_res.get("pef", {}).get("study", []):
        sp = st.get("product")
        if (sp is None or sp in claim_prod_set) and not st.get("unconditional_eligible", True):
            if st.get("scope_caveats") and ("PEF" in mapped_std_set or "III_data_quality" in mapped_aspect_set):
                blockers.append(f"PEF 研究 DQR ({st.get('id')}) 存在建模范围缺口限制")
    for nc in standards_res.get("normative_conflicts", []):
        nc_prods = nc.get("products") or []
        affects_nc = (not nc_prods) or bool(set(nc_prods) & claim_prod_set)
        if nc["family"] in mapped_std_set or (nc.get("aspect_id") in mapped_aspect_set and affects_nc):
            blockers.append(f"规范标准 {nc['family']} 条款 {nc['target']} 存在冲突: {nc.get('reason', '')}")

    fpc_list = standards_res.get("fact_provenance_conflicts")
    if fpc_list is None:
        fpc_list = reconcile_fact_evidence_levels(norm_facts)
    for fc in fpc_list:
        fc_prods = fc.get("products") or []
        affects_fc = (not fc_prods) or bool(set(fc_prods) & claim_prod_set)
        if "III_data_quality" in mapped_aspect_set and affects_fc:
            blockers.append(
                f"事实台账 [{fc['fact_id']}] 声称证据层级 {fc['claimed']} 与核实来源 {fc['fact_type']} 冲突"
            )

    # 4. Embedded calculation conflicts affecting covered products
    for cid, rec in calc_results.items():
        c_prods = rec.get("products", [])
        if (not c_prods) or bool(set(c_prods) & claim_prod_set):
            reason = _calc_conflict_reason(cid, rec)
            if reason:
                blockers.append(reason)

    # 5. Comparative claim robustness guard
    is_comparison = bool(claim.get("kind") == "compare" or claim.get("direction") or (claim.get("left") and claim.get("right")))
    if not legacy and (is_comparison or claim.get("comparison_scope")):
        blockers.extend(_comparison_blockers(claim, calc_results))
    elif is_comparison:  # Reproduce the original blocking reasons when reading sealed v7.0/7.1 reports.
        blockers.extend(_comparison_reversible(claim, calc_results))
        if not _legacy_comparison_calc(claim_prod_set, calc_results):
            blockers.append("比较型主张缺少覆盖全部待比产品的定量稳健性/可行域复算（bounds/scenarios/flip/simulate/monte-carlo），禁止直接判 met")

    # 6. Positive evidence guard for delivered products
    delivered_in_claim = [p for p in claim_prods if p not in undeliv_set]
    if delivered_in_claim:
        if not norm_facts:
            blockers.append("缺少原始凭证核实事实台账（facts），禁止无核实事实直接判 met")
        for p in delivered_in_claim:
            has_verified = any(
                f["status"] == "verified"
                and f["aspect"] in mapped_aspect_set
                and ((not f["products"]) or (p in f["products"]))
                for f in all_findings
            )
            if not has_verified:
                blockers.append(
                    f"产品 {p} 在关联方面 ({', '.join(sorted(mapped_aspect_set))}) 缺少已核实（verified）审计记录，禁止直接判 met"
                )

    # 7. Standard depth guard: mapped_standards ALL scope_only (or unevaluated) blocks 'met'
    st_cov = standards_res.get("coverage", {})
    norm_by_code = {s["code"]: s for s in standards_res.get("normative", [])}
    if claim.get("mapped_standards"):
        has_substantive = False
        for code in claim["mapped_standards"]:
            if code in QUANT_FAMILY_BY_CODE:
                if st_cov.get(QUANT_FAMILY_BY_CODE[code], {}).get("status") == "evaluated":
                    has_substantive = True
                    break
            elif code in norm_by_code:
                if _is_substantive_normative(norm_by_code[code]):
                    has_substantive = True
                    break
        if not has_substantive:
            blockers.append(
                f"关联标准 ({', '.join(claim['mapped_standards'])}) 均仅限范围核查（scope_only）或未完成实质标准评价，"
                "禁止判为 met，须判为 scope_only 或 conditional"
            )
    elif st_cov:
        any_quant_eval = any(st_cov.get(fam, {}).get("status") == "evaluated" for fam in QUANT_FAMILY_BY_CODE.values())
        any_substantive_norm = any(_is_substantive_normative(ns) for ns in standards_res.get("normative", []))
        if not (any_quant_eval or any_substantive_norm):
            if st_cov.get("normative", {}).get("status") == "evaluated":
                blockers.append(
                    "五类国际/国家标准均仅限范围核查（scope_only）或无实质条款评价，"
                    "禁止判为 met，须判为 scope_only 或 conditional"
                )
            else:
                blockers.append("五类国际/国家标准均无实质评价记录，禁止直接判 met")

    return list(dict.fromkeys(blockers))


def _collect_standard_items_by_aspect(standards_res):
    by_aspect = {aid: [] for aid in ASPECTS_ORDER}

    pef = standards_res.get("pef", {})
    dnm = pef.get("dnm")
    if isinstance(dnm, dict) and dnm.get("processes"):
        by_aspect["III_data_quality"].append(
            dict(family="PEF", kind="dnm", id="pef-dnm", count=len(dnm["processes"]))
        )
    for kind, rows in (
        ("dataset", pef.get("datasets", [])),
        ("study", pef.get("study", [])),
        ("hotspots", pef.get("hotspots", [])),
        ("cutoffs", pef.get("cutoffs", [])),
        ("cff", pef.get("cff", [])),
    ):
        for r in rows:
            aid = r.get("aspect_id", "III_data_quality")
            entry = dict(family="PEF", kind=kind, id=r.get("id"), product=r.get("product"))
            if "premise_status" in r:
                entry["premise_status"] = r["premise_status"]
            if kind == "study":
                entry["unconditional_eligible"] = r.get("unconditional_eligible", False)
            by_aspect[aid].append(entry)

    epa = standards_res.get("epa", {})
    for kind, rows in (
        ("flow", epa.get("flows", [])),
        ("process", epa.get("processes", [])),
        ("review", epa.get("reviews", [])),
    ):
        for r in rows:
            aid = r.get("aspect_id", "III_data_quality")
            by_aspect[aid].append(
                dict(
                    family="EPA",
                    kind=kind,
                    id=r.get("id"),
                    target=r.get("target"),
                    product=r.get("product"),
                    premise_status=r.get("premise_status"),
                )
            )

    for r in standards_res.get("ilcd", {}).get("datasets", []):
        by_aspect[r.get("aspect_id", "III_data_quality")].append(
            dict(
                family="ILCD",
                kind="dataset",
                id=r.get("id"),
                target=r.get("target"),
                product=r.get("product"),
                premise_status=r.get("premise_status"),
            )
        )

    for r in standards_res.get("ecoinvent", {}).get("exchanges", []):
        by_aspect[r.get("aspect_id", "V_uncertainty")].append(
            dict(
                family="ECO",
                kind="exchange",
                id=r.get("id"),
                target=r.get("target"),
                product=r.get("product"),
                propagated=r.get("propagated", False),
                premise_status=r.get("premise_status"),
            )
        )

    for ns in standards_res.get("normative", []):
        if not ns.get("applicable", True):
            continue
        for cl in ns.get("clauses", []):
            aid = cl.get("aspect_id", "II_completeness")
            by_aspect[aid].append(
                dict(
                    family=ns["code"],
                    kind="clause",
                    id=f"{ns['code']}:{cl['clause']}",
                    clause=cl["clause"],
                    topic=cl.get("topic", ""),
                    state=cl["state"],
                    depth=ns["depth"],
                )
            )
    return by_aspect


def _build_remediation_backlog(all_findings, standards_res, baseline, enriched_claims):
    """Build deterministic priority-sorted remediation backlog across all 6 aspects."""
    items = []

    # 1. Open or high-severity findings
    for f in all_findings:
        if f["status"] == "inapplicable":
            continue
        if f["status"] in ("omitted", "missing", "incomplete", "conflict", "unknown") or f["severity"] in ("S2", "S3", "SU"):
            items.append(
                dict(
                    id=f["id"],
                    aspect_id=f["aspect"],
                    standard_refs=list(f.get("standard_refs") or []),
                    products=list(f.get("products") or []),
                    severity=f["severity"],
                    impact_share_est=f.get("impact_share_est"),
                    root_cause=f.get("root_cause", "unspecified"),
                    issue_type=f"finding:{f['status']}",
                    summary=f["summary"],
                    remediation_action=f.get("remediation_action") or f.get("limitation") or "",
                    refs=list(f.get("refs") or []),
                )
            )

    # 2. Premise conflicts across PEF / EPA / ILCD / ecoinvent
    for idx, c in enumerate(standards_res.get("premise_conflicts", []), 1):
        sev = "S3" if c.get("fact_type") == "missing" else "S2"
        items.append(
            dict(
                id=f"premise:{c['family']}:{c.get('target', '')}:{c.get('field', '')}:{idx}",
                aspect_id=c.get("aspect_id", "III_data_quality"),
                standard_refs=[c["family"]],
                products=[c["product"]] if c.get("product") else [],
                severity=sev,
                impact_share_est=None,
                root_cause=c.get("root_cause", "unspecified"),
                issue_type="premise_conflict",
                summary=c.get("reason", ""),
                remediation_action=(
                    f"按核实事实修正 {c['family']} {c.get('target', '')}.{c.get('field', '')} 评级或补充原始实测与核验依据"
                ),
                refs=list(c.get("refs") or []),
            )
        )

    # 2b. Fact evidence-level provenance conflicts (E1-E5 vs fact_type)
    for fc in standards_res.get("fact_provenance_conflicts", []):
        sev = "S3" if fc.get("fact_type") == "missing" else "S2"
        items.append(
            dict(
                id=f"fact_provenance:{fc['fact_id']}",
                aspect_id="III_data_quality",
                standard_refs=["E1-E5"],
                products=list(fc.get("products") or []),
                severity=sev,
                impact_share_est=None,
                root_cause=fc.get("root_cause", "unspecified"),
                issue_type="fact_provenance_conflict",
                summary=fc.get("reason", ""),
                remediation_action=(
                    f"按原件核实事实（{fc.get('fact_type', '')}）下调证据层级 {fc.get('claimed', '')}，或补充原始计量/核验依据"
                ),
                refs=list(fc.get("refs") or []),
            )
        )

    # 3. Normative conflicts
    for nc in standards_res.get("normative_conflicts", []):
        items.append(
            dict(
                id=f"normative:{nc['family']}:{nc.get('target', '')}",
                aspect_id=nc.get("aspect_id", "II_completeness"),
                standard_refs=[f"{nc['family']}:{nc.get('target', '')}"],
                products=list(nc.get("products") or []),
                severity="S3",
                impact_share_est=None,
                root_cause=nc.get("root_cause", "unspecified"),
                issue_type="normative_conflict",
                summary=nc.get("reason", ""),
                remediation_action=f"按 {nc['family']} 条款 {nc.get('target', '')} 修正模型边界、分配或披露方法",
                refs=list(nc.get("refs") or []),
            )
        )

    # 4. Unpropagated ecoinvent exchanges
    for ex in standards_res.get("ecoinvent", {}).get("exchanges", []):
        if not ex.get("propagated"):
            items.append(
                dict(
                    id=f"unpropagated:{ex['id']}",
                    aspect_id="V_uncertainty",
                    standard_refs=["ECO"],
                    products=[ex["product"]] if ex.get("product") else [],
                    severity="S2",
                    impact_share_est=None,
                    root_cause=ex.get("root_cause", "unspecified"),
                    issue_type="ecoinvent_unpropagated",
                    summary=f"ecoinvent 谱系交换 {ex['id']} ({ex.get('target', '')}) 方差尚未接入全模型不确定性传播",
                    remediation_action="将该交换基础与谱系方差接入配对不确定性传播（monte-carlo/simulate）",
                    refs=list(ex.get("refs") or []),
                )
            )

    # 5. Failed / excluded / undelivered models
    for case, m in sorted(baseline.get("model_failures", {}).items()):
        items.append(
            dict(
                id=f"model_failed:{case}",
                aspect_id="II_completeness",
                standard_refs=["TIDAS"],
                products=[m["product"]] if m.get("product") else [],
                severity="S3",
                impact_share_est=None,
                root_cause="foreground_modeling_error",
                issue_type="model_failed",
                summary=f"模型 {case} 原生矩阵复算失败: {m.get('reason', '')}",
                remediation_action="修复模型矩阵求解输入与残差后重新冻结交付",
                refs=[f"baseline#/model_failures/{case}/reason"],
            )
        )
    for idx, ex in enumerate(baseline.get("excluded_models", []), 1):
        items.append(
            dict(
                id=f"model_excluded:{idx}:{ex.get('directory', '')}",
                aspect_id="II_completeness",
                standard_refs=["TIDAS"],
                products=list(ex.get("products") or []),
                severity="S3",
                impact_share_est=None,
                root_cause="foreground_evidence_gap",
                issue_type="model_excluded",
                summary=f"模型目录 {ex.get('directory', '')} 缺件被排除: {ex.get('reason', '')}",
                remediation_action="补齐缺失计算输入文件并重新冻结版本",
                refs=[],
            )
        )
    for p in baseline.get("products", {}).get("undelivered", []):
        items.append(
            dict(
                id=f"undelivered:{p}",
                aspect_id="II_completeness",
                standard_refs=["ISO", "GB"],
                products=[p],
                severity="S3",
                impact_share_est=None,
                root_cause="foreground_evidence_gap",
                issue_type="product_undelivered",
                summary=f"产品 {p} 未交付计算模型",
                remediation_action=f"完成产品 {p} 清单建模与矩阵计算并纳入冻结交付",
                refs=[],
            )
        )

    # 6. not_met / refuted declared claims
    for cl in enriched_claims:
        if cl.get("status") in ("not_met", "refuted"):
            items.append(
                dict(
                    id=f"claim:{cl['id']}",
                    aspect_id=cl["mapped_aspects"][0] if cl.get("mapped_aspects") else "I_significance",
                    standard_refs=list(cl.get("mapped_standards") or []),
                    products=list(cl.get("products") or []),
                    severity="S3",
                    impact_share_est=None,
                    root_cause="foreground_modeling_error" if cl["status"] == "refuted" else "unspecified",
                    issue_type=f"claim_{cl['status']}",
                    summary=f"生产自声明主张 {cl['id']} ({cl['status']}): {cl['summary']}",
                    remediation_action=cl.get("upgrade_condition") or "撤回或限定原自声明主张，并补齐阻断项所需核验与复算证据",
                    refs=list(cl.get("evidence_refs") or []),
                )
            )

    items.sort(
        key=lambda x: (
            SEVERITY_RANK.get(x["severity"], 9),
            0 if x["impact_share_est"] is not None else 1,
            -(x["impact_share_est"] if x["impact_share_est"] is not None else 0.0),
            x["id"],
        )
    )
    return items


def check_evaluation(store, evaluation, *, baseline=None, intake=None, scripts=None):
    """Audit v7 evaluation.json against intake, baseline, scripts, and Hard Invariants 1 & 2."""
    inv = store.load_intake() if intake is None else intake
    base = store.load_baseline() if baseline is None else baseline
    scr = store.load_scripts() if scripts is None else scripts
    ev = evaluation or {}
    require(isinstance(ev, dict), "evaluation.json must be a JSON object")

    errors = []
    warnings = []
    cache = {}
    valid_products = {p["id"] for p in inv["products"]}

    # 0. Reject legacy v6 constructs & check optional v7 schema tag
    if "verdicts" in ev:
        errors.append(
            dict(
                code="legacy_verdicts_removed",
                target="evaluation",
                message=(
                    "v7 已彻底废除自创 L1–L4 裁决表（verdicts）；请改用六方面（aspects）× 权威标准体系（standards）"
                    "与生产自声明主张核验（declared_claims）。"
                ),
            )
        )
    if "lifecycle_audit" in ev:
        errors.append(
            dict(
                code="legacy_lifecycle_audit_removed",
                target="evaluation",
                message="v7 请将审计发现写入 aspects.<aspect_id>.findings 或顶层 findings（附 aspect 字段），不再使用 lifecycle_audit。",
            )
        )
    if ev.get("schema") is not None and ev["schema"] != "lca-eval/7":
        errors.append(
            dict(
                code="invalid_schema",
                target="evaluation",
                message=f"evaluation.schema 须为 'lca-eval/7'，实际收到 {ev['schema']!r}",
            )
        )

    # 1. Execute embedded calculations first so facts/findings/claims can cite calc#/...
    raw_calcs = ev.get("calculations") or []
    calc_results, calc_errors = _run_embedded_calculations(raw_calcs, valid_products)
    errors.extend(calc_errors)
    raw_calc_by_id = {c.get("id"): c for c in raw_calcs if isinstance(c, dict) and c.get("id")}
    for cid, c in calc_results.items():
        for ref in c.get("refs", []):
            try:
                _validate_ref(ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"calc:{cid}", message=str(exc)))
        raw_c = raw_calc_by_id.get(cid, {})
        bindings = raw_c.get("source_bindings", [])
        if bindings is not None:
            if not isinstance(bindings, list):
                errors.append(dict(code="invalid_source_bindings", target=f"calc:{cid}", message="source_bindings 必须为数组"))
            else:
                for b in bindings:
                    if not isinstance(b, dict) or not b.get("ref"):
                        errors.append(dict(code="invalid_source_bindings", target=f"calc:{cid}", message="source_bindings 项缺少 ref"))
                        continue
                    b_ref = b["ref"]
                    try:
                        _validate_ref(b_ref, store, inv, base, scr, calc_results, cache)
                        actual = _as_finite_float(_resolve_ref_value(b_ref, store, inv, base, scr, calc_results, cache), b_ref)
                        scale = _as_finite_float(b.get("scale", 1.0), "scale")
                        scaled_actual = actual * scale
                        if "path" in b:
                            ptr = b["path"] if str(b["path"]).startswith("#") else "#" + str(b["path"])
                            used_val = _as_finite_float(lookup(raw_c.get("input", {}), ptr), f"{cid}:{b['path']}")
                        elif "expected" in b:
                            used_val = _as_finite_float(b["expected"], f"{cid}:expected")
                        else:
                            raise ValueError("source_binding 须提供 path 或 expected")
                        if not math.isclose(scaled_actual, used_val, rel_tol=1e-6, abs_tol=1e-9):
                            errors.append(
                                dict(
                                    code="source_value_mismatch",
                                    target=f"calc:{cid}",
                                    message=(
                                        f"计算 {cid} 输入值 ({used_val}) 与原件定位 {b_ref} 实值 ({scaled_actual}) 不一致"
                                    ),
                                )
                            )
                    except ALLOWED_ERRORS as exc:
                        errors.append(
                            dict(
                                code="source_value_mismatch",
                                target=f"calc:{cid}",
                                message=f"原件数值绑定核验失败 ({b_ref}): {exc}",
                            )
                        )
            if bindings:
                c["source_bindings"] = bindings
        if not bindings and any(
            isinstance(r, str) and ("!" in r or (r.partition("#")[0] in inv["documents"] and r.partition("#")[2].startswith("/")))
            for r in c.get("refs", [])
        ):
            warnings.append(
                dict(
                    code="unbound_structured_calc_refs",
                    target=f"calc:{cid}",
                    message=f"计算 {cid} 引用了结构化单元格/JSON 定位但未声明 source_bindings，原件数值漂移无法自动核对",
                )
            )

    # 2. Validate facts, source locators, evidence_level_claimed, root_cause & numeric value bindings
    raw_facts = ev.get("facts") or []
    require(isinstance(raw_facts, list), "evaluation.facts must be a list")
    norm_facts = []
    for raw_f in raw_facts:
        require(isinstance(raw_f, dict) and isinstance(raw_f.get("id"), str) and raw_f["id"].strip(), "each fact requires a non-empty string id")
        f = dict(raw_f)
        f["id"] = f["id"].strip()
        f["summary"] = _clean_str(f.get("summary"))
        ev_lvl = f.get("evidence_level_claimed")
        if ev_lvl is not None and ev_lvl not in EVIDENCE_LEVELS:
            errors.append(
                dict(
                    code="invalid_evidence_level",
                    target=f"fact:{f['id']}",
                    message=f"未知证据层级 evidence_level_claimed={ev_lvl!r}（限 E1–E5）",
                )
            )
        rc = f.get("root_cause")
        if rc is None:
            f["root_cause"] = "unspecified"
        elif rc not in ROOT_CAUSES:
            errors.append(
                dict(
                    code="invalid_root_cause",
                    target=f"fact:{f['id']}",
                    message=f"未知根因分类 root_cause={rc!r}",
                )
            )
            f["root_cause"] = "unspecified"

        f_refs = f.get("refs") or []
        if not isinstance(f_refs, list):
            errors.append(dict(code="invalid_refs", target=f"fact:{f['id']}", message="fact.refs 必须为数组"))
            f["refs"] = []
        else:
            for ref in f_refs:
                try:
                    _validate_ref(ref, store, inv, base, scr, calc_results, cache)
                except ValueError as exc:
                    errors.append(dict(code="bad_ref", target=f"fact:{f['id']}", message=str(exc)))
        if f.get("value_ref") is not None:
            v_ref = f["value_ref"]
            if f.get("value") is None:
                errors.append(
                    dict(
                        code="source_value_mismatch",
                        target=f"fact:{f['id']}",
                        message=f"事实 {f['id']} 提供了 value_ref ({v_ref}) 但缺少对应的 value 数值",
                    )
                )
            else:
                try:
                    _validate_ref(v_ref, store, inv, base, scr, calc_results, cache)
                    actual = _as_finite_float(_resolve_ref_value(v_ref, store, inv, base, scr, calc_results, cache), v_ref)
                    claimed_v = _as_finite_float(f["value"], f"fact:{f['id']}.value")
                    if not math.isclose(actual, claimed_v, rel_tol=1e-6, abs_tol=1e-9):
                        errors.append(
                            dict(
                                code="source_value_mismatch",
                                target=f"fact:{f['id']}",
                                message=f"事实 {f['id']} 记录数值 ({claimed_v}) 与原件定位 {v_ref} 实值 ({actual}) 不一致",
                            )
                        )
                except ALLOWED_ERRORS as exc:
                    errors.append(
                        dict(
                            code="source_value_mismatch",
                            target=f"fact:{f['id']}",
                            message=f"事实数值绑定核验失败 ({v_ref}): {exc}",
                        )
                    )
        elif f.get("value") is not None:
            warnings.append(
                dict(
                    code="unbound_fact_value",
                    target=f"fact:{f['id']}",
                    message=f"事实 {f['id']} 记录了数值 value={f['value']} 但未绑定 value_ref，无法自动核验原件数值漂移",
                )
            )
        norm_facts.append(f)

    # 3. Validate 6-aspect structure & findings (merging aspects[aid].findings and top-level findings)
    raw_aspects = ev.get("aspects")
    if raw_aspects is not None:
        require(isinstance(raw_aspects, dict), "evaluation.aspects must be a JSON object")
        for key in raw_aspects:
            if key not in ASPECTS_META:
                errors.append(dict(code="unknown_aspect", target=f"aspect:{key}", message=f"未知评价方面 {key!r}"))
    else:
        raw_aspects = {}

    raw_top_findings = ev.get("findings")
    top_findings_by_aspect = {aid: [] for aid in ASPECTS_ORDER}
    if raw_top_findings is not None:
        require(isinstance(raw_top_findings, list), "evaluation.findings must be a list")
        for item in raw_top_findings:
            require(isinstance(item, dict), "each finding must be an object")
            fa = item.get("aspect")
            if fa not in ASPECTS_META:
                errors.append(
                    dict(
                        code="invalid_aspect",
                        target=f"finding:{item.get('id', '?')}",
                        message=f"顶层审计发现缺少或包含无效 aspect={fa!r}",
                    )
                )
                continue
            top_findings_by_aspect[fa].append(item)

    aspect_inputs = {}
    findings_by_aspect = {aid: [] for aid in ASPECTS_ORDER}
    all_findings = []
    seen_finding_ids = set()

    for aid in ASPECTS_ORDER:
        raw_block = raw_aspects.get(aid)
        if raw_block is None:
            a_block = {}
        elif not isinstance(raw_block, dict):
            errors.append(dict(code="invalid_aspect_block", target=f"aspect:{aid}", message=f"方面 {aid} 必须为对象"))
            a_block = {}
        else:
            a_block = raw_block

        explicit_status = a_block.get("status")
        a_basis = _clean_str(a_block.get("basis"))
        a_summary = _clean_str(a_block.get("summary"))
        if explicit_status is not None:
            if explicit_status == "not_applicable":
                if not a_basis.strip():
                    errors.append(
                        dict(
                            code="missing_aspect_basis",
                            target=f"aspect:{aid}",
                            message=f"方面 {aid} 标为 not_applicable 必须填写非空 basis 依据",
                        )
                    )
            else:
                errors.append(
                    dict(
                        code="invalid_aspect_status",
                        target=f"aspect:{aid}",
                        message=f"方面 {aid} 状态由系统自动派生，仅允许显式声明 not_applicable，不得手填 {explicit_status!r}",
                    )
                )
        aspect_inputs[aid] = dict(explicit_status=explicit_status, basis=a_basis, summary=a_summary)

        block_findings = a_block.get("findings") or []
        if not isinstance(block_findings, list):
            errors.append(dict(code="invalid_findings", target=f"aspect:{aid}", message=f"方面 {aid}.findings 必须为数组"))
            block_findings = []

        combined = [
            *[(item, True) for item in block_findings],
            *[(item, False) for item in top_findings_by_aspect[aid]],
        ]
        for raw_item, from_block in combined:
            require(
                isinstance(raw_item, dict) and isinstance(raw_item.get("id"), str) and raw_item["id"].strip(),
                "each finding requires a non-empty string id",
            )
            fid = raw_item["id"].strip()
            if fid in seen_finding_ids:
                errors.append(dict(code="duplicate_finding", target=fid, message=f"重复的审计发现条目 {fid}"))
            seen_finding_ids.add(fid)

            if from_block and raw_item.get("aspect") is not None and raw_item.get("aspect") != aid:
                errors.append(
                    dict(
                        code="aspect_mismatch",
                        target=fid,
                        message=f"审计发现 {fid} 位于 {aid} 下，但字段 aspect={raw_item.get('aspect')!r} 不一致",
                    )
                )

            stage = raw_item.get("stage", "cross_stage")
            if stage not in LIFECYCLE_STAGES:
                errors.append(dict(code="invalid_stage", target=fid, message=f"未知生命周期阶段 {stage!r}"))

            f_status = raw_item.get("status", "unknown")
            if f_status not in FINDING_STATUSES:
                errors.append(dict(code="invalid_status", target=fid, message=f"未知审计状态 {f_status!r}"))

            severity = raw_item.get("severity", "S1")
            if severity not in SEVERITIES:
                errors.append(dict(code="invalid_severity", target=fid, message=f"未知严重度 {severity!r}"))

            f_prods = _extract_products(raw_item)
            if not _all_str_subset(f_prods, valid_products):
                errors.append(dict(code="unknown_product", target=fid, message=f"审计发现 {fid} 引用了未声明产品"))
                f_prods = []

            std_refs = raw_item.get("standard_refs")
            if std_refs is None:
                std_refs = []
            elif not (isinstance(std_refs, list) and all(isinstance(s, str) and s.strip() for s in std_refs)):
                errors.append(dict(code="invalid_standard_refs", target=fid, message=f"审计发现 {fid} standard_refs 必须为非空字符串数组"))
                std_refs = []
            else:
                std_refs = [s.strip() for s in std_refs]

            share = raw_item.get("impact_share_est")
            norm_share = None
            if share is not None:
                if isinstance(share, bool) or not isinstance(share, (int, float)) or not math.isfinite(share) or not (0.0 <= float(share) <= 1.0):
                    errors.append(
                        dict(
                            code="invalid_impact_share",
                            target=fid,
                            message=f"审计发现 {fid} impact_share_est 必须为 [0.0, 1.0] 有限数值，实际为 {share!r}",
                        )
                    )
                else:
                    norm_share = float(share)

            rc = raw_item.get("root_cause")
            if rc is None:
                norm_rc = "unspecified"
            elif rc not in ROOT_CAUSES:
                errors.append(dict(code="invalid_root_cause", target=fid, message=f"审计发现 {fid} 未知 root_cause={rc!r}"))
                norm_rc = "unspecified"
            else:
                norm_rc = rc

            f_refs = raw_item.get("refs", [])
            if not isinstance(f_refs, list):
                errors.append(dict(code="invalid_refs", target=f"finding:{fid}", message="finding.refs 必须为数组"))
                f_refs = []
            else:
                for ref in f_refs:
                    try:
                        _validate_ref(ref, store, inv, base, scr, calc_results, cache)
                    except ValueError as exc:
                        errors.append(dict(code="bad_ref", target=f"finding:{fid}", message=str(exc)))

            recomp = raw_item.get("recompute_ref")
            if recomp:
                try:
                    _validate_ref(recomp, store, inv, base, scr, calc_results, cache)
                except ValueError as exc:
                    errors.append(dict(code="bad_ref", target=f"finding:{fid}", message=str(exc)))

            norm_f = dict(
                id=fid,
                aspect=aid,
                stage=stage,
                products=list(f_prods),
                standard_refs=std_refs,
                status=f_status,
                severity=severity,
                impact_share_est=norm_share,
                root_cause=norm_rc,
                remediation_action=_clean_str(raw_item.get("remediation_action")),
                summary=_clean_str(raw_item.get("summary")),
                limitation=_clean_str(raw_item.get("limitation")),
                refs=list(f_refs),
                recompute_ref=recomp,
            )
            findings_by_aspect[aid].append(norm_f)
            all_findings.append(norm_f)

    # 4. Run 5-path authoritative standards evaluation (Hard Invariant 1) + validate product ids & refs
    modeled_axes_by_product = {}
    for m in base.get("models", {}).values():
        modeled_axes_by_product.setdefault(m["product"], set()).update(m.get("panels", {}).keys())
    standards_res = evaluate_standards(
        ev.get("standards"),
        facts=norm_facts,
        lifecycle_findings=all_findings,
        modeled_axes_by_product=modeled_axes_by_product,
        indicators=inv.get("indicators"),
        boundary=inv.get("boundary"),
    )
    for fam, cov in standards_res.get("coverage", {}).items():
        for ref in cov.get("refs", []):
            try:
                _validate_ref(ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"standards:{fam}", message=str(exc)))
    if standards_res["summary"]["missing_families"]:
        warnings.append(
            dict(
                code="missing_standard_family",
                message=(
                    "以下权威标准体系尚未提交评价记录或适用性/缺证说明（报告状态将保持 draft）："
                    + ", ".join(standards_res["summary"]["missing_families"])
                ),
            )
        )
    for family_key, list_key in (
        ("pef", "datasets"),
        ("pef", "study"),
        ("pef", "hotspots"),
        ("pef", "cutoffs"),
        ("pef", "cff"),
        ("epa", "flows"),
        ("epa", "processes"),
        ("epa", "reviews"),
        ("ilcd", "datasets"),
        ("ecoinvent", "exchanges"),
    ):
        for rec in standards_res.get(family_key, {}).get(list_key, []):
            rp = rec.get("product")
            if rp is not None and rp not in valid_products:
                errors.append(
                    dict(code="unknown_product", target=f"{family_key}:{rec.get('id')}", message=f"标准项引用了未声明产品 {rp!r}")
                )
            r_refs = rec.get("refs", [])
            if not isinstance(r_refs, list):
                errors.append(dict(code="invalid_refs", target=f"{family_key}:{rec.get('id')}", message="refs 必须为数组"))
                continue
            for ref in r_refs:
                try:
                    _validate_ref(ref, store, inv, base, scr, calc_results, cache)
                except ValueError as exc:
                    errors.append(dict(code="bad_ref", target=f"{family_key}:{rec.get('id')}", message=str(exc)))
    for st in standards_res.get("normative", []):
        for ref in st.get("authorized_text_refs", []):
            try:
                _validate_ref(ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"normative:{st['code']}", message=str(exc)))
        for cl in st.get("clauses", []):
            if cl.get("products") and not _all_str_subset(cl["products"], valid_products):
                errors.append(
                    dict(
                        code="unknown_product",
                        target=f"normative:{st['code']}:{cl['clause']}",
                        message="规范条款引用了未声明产品",
                    )
                )
            c_refs = cl.get("refs", [])
            if not isinstance(c_refs, list):
                errors.append(dict(code="invalid_refs", target=f"normative:{st['code']}:{cl['clause']}", message="refs 必须为数组"))
                continue
            for ref in c_refs:
                try:
                    _validate_ref(ref, store, inv, base, scr, calc_results, cache)
                except ValueError as exc:
                    errors.append(dict(code="bad_ref", target=f"normative:{st['code']}:{cl['clause']}", message=str(exc)))

    if standards_res["summary"]["ecoinvent"]["unpropagated"] > 0:
        warnings.append(
            dict(
                code="ecoinvent_unpropagated",
                message=f"有 {standards_res['summary']['ecoinvent']['unpropagated']} 条 ecoinvent 谱系交换方差尚未接入全模型不确定性传播",
            )
        )
    if base.get("formatting_duplicates"):
        warnings.append(
            dict(
                code="tidas_formatting_duplicates",
                message=(
                    f"基线发现 {len(base['formatting_duplicates'])} 项 TIDAS 过程存在仅空白/换行不同的冗余副本"
                    "（规范 JSON 内容一致，不构成语义冲突，建议入库前清理去重）"
                ),
            )
        )

    # 5. Deterministic 6-aspect profiles
    std_items_by_aspect = _collect_standard_items_by_aspect(standards_res)
    premise_by_aspect = {aid: [] for aid in ASPECTS_ORDER}
    for c in standards_res.get("premise_conflicts", []):
        premise_by_aspect[c.get("aspect_id", "III_data_quality")].append(c)
    for fc in standards_res.get("fact_provenance_conflicts", []):
        premise_by_aspect[fc.get("aspect_id", "III_data_quality")].append(fc)
    norm_conf_by_aspect = {aid: [] for aid in ASPECTS_ORDER}
    for nc in standards_res.get("normative_conflicts", []):
        norm_conf_by_aspect[nc.get("aspect_id", "II_completeness")].append(nc)

    inapplicable_norm = {s["code"] for s in standards_res.get("normative", []) if not s.get("applicable", True)}
    st_cov = standards_res.get("coverage", {})
    inapplicable_quant = {code for code, fam in QUANT_FAMILY_BY_CODE.items() if st_cov.get(fam, {}).get("status") == "not_applicable"}
    excluded_stds = inapplicable_norm | inapplicable_quant

    aspect_profiles = {}
    aspects_out = {}
    for aid in ASPECTS_ORDER:
        meta = ASPECTS_META[aid]
        a_in = aspect_inputs[aid]
        a_findings = findings_by_aspect[aid]
        a_std_items = std_items_by_aspect[aid]
        a_pconf = premise_by_aspect[aid]
        a_nconf = norm_conf_by_aspect[aid]
        a_calc_ids = sorted(cid for cid, rec in calc_results.items() if rec["aspect"] == aid)
        a_calc_conflicts = []
        for cid in a_calc_ids:
            reason = _calc_conflict_reason(cid, calc_results[cid])
            if reason:
                a_calc_conflicts.append(
                    dict(
                        calc_id=cid,
                        tool=calc_results[cid]["tool"],
                        products=calc_results[cid]["products"],
                        reason=reason,
                    )
                )

        if a_in["explicit_status"] == "not_applicable" and (a_findings or a_pconf or a_nconf or a_calc_conflicts):
            errors.append(
                dict(
                    code="inconsistent_not_applicable",
                    target=f"aspect:{aid}",
                    message=f"方面 {aid} 声明为 not_applicable，但同时存在审计发现或标准/计算冲突",
                )
            )

        open_gaps = [
            f["id"]
            for f in a_findings
            if f["status"] != "inapplicable"
            and (
                f["status"] in ("omitted", "missing", "incomplete", "conflict", "unknown")
                or f["severity"] in ("S2", "S3", "SU")
            )
        ]

        has_finding_conflict = any(f["status"] == "conflict" for f in a_findings)
        has_gap = any(
            f["status"] in ("omitted", "missing", "incomplete", "unknown")
            or (f["status"] != "inapplicable" and f["severity"] in ("S2", "S3", "SU"))
            for f in a_findings
        )
        has_conditional = (
            any(f["status"] == "conditional" for f in a_findings)
            or any(si.get("kind") == "clause" and si.get("state") in ("conditional", "scope_checked", "unknown") for si in a_std_items)
            or any(si.get("family") == "PEF" and si.get("kind") == "study" and not si.get("unconditional_eligible", True) for si in a_std_items)
            or any(si.get("family") == "ECO" and si.get("kind") == "exchange" and not si.get("propagated", False) for si in a_std_items)
        )
        has_eval_signal = bool(a_findings or a_std_items or a_calc_ids)

        if a_in["explicit_status"] == "not_applicable" and not (a_findings or a_pconf or a_nconf or a_calc_conflicts):
            a_status = "not_applicable"
        elif a_pconf or a_nconf or a_calc_conflicts or has_finding_conflict:
            a_status = "conflict"
        elif has_gap:
            a_status = "gaps_found"
        elif has_conditional:
            a_status = "conditional"
        elif has_eval_signal:
            a_status = "clear"
        else:
            a_status = "not_evaluated"

        profile = dict(
            code=meta["code"],
            id=aid,
            title=meta["title"],
            applicable_standards=[s for s in meta["standards"] if s not in excluded_stds],
            summary_text=a_in["summary"] or (a_in["basis"] if a_status == "not_applicable" else ""),
            basis=a_in["basis"],
            standard_items=a_std_items,
            premise_conflicts=a_pconf,
            normative_conflicts=a_nconf,
            calc_ids=a_calc_ids,
            calc_conflicts=a_calc_conflicts,
            findings_count=len(a_findings),
            findings_by_status={
                st: sum(1 for f in a_findings if f["status"] == st)
                for st in sorted(FINDING_STATUSES)
                if any(f["status"] == st for f in a_findings)
            },
            findings_by_severity={
                sev: sum(1 for f in a_findings if f["severity"] == sev)
                for sev in ("S3", "SU", "S2", "S1", "S0")
                if any(f["severity"] == sev for f in a_findings)
            },
            open_gaps=open_gaps,
            status=a_status,
        )
        aspect_profiles[aid] = profile
        aspects_out[aid] = dict(profile, findings=a_findings)

    # 6. Hard Invariant 2: Production-declared claims verification (`declared_claims`)
    valid_std_codes = set(standards_res["registry"].keys())
    frozen_claims = {c["id"]: c for c in inv.get("declared_claims", [])}
    raw_claims = ev.get("declared_claims") or []
    require(isinstance(raw_claims, list), "evaluation.declared_claims must be a list")

    answered_frozen = {}
    enriched_claims = []
    seen_claim_ids = set()

    for raw_c in raw_claims:
        require(isinstance(raw_c, dict), "each declared_claim must be an object")
        cid = raw_c.get("id")
        require(isinstance(cid, str) and cid.strip(), "each declared_claim requires a non-empty string id")
        cid = cid.strip()
        if cid in seen_claim_ids:
            errors.append(dict(code="duplicate_claim", target=cid, message=f"重复的自声明主张编号 {cid}"))
            continue
        seen_claim_ids.add(cid)

        frozen = frozen_claims.get(cid)
        if frozen is not None:
            answered_frozen[cid] = True

        claim_text = _clean_str(raw_c.get("claim_text")).strip()
        if not claim_text:
            errors.append(dict(code="missing_claim_text", target=cid, message=f"自声明主张 {cid} 缺少原文 claim_text"))
        elif frozen is not None and _norm_text(claim_text) != _norm_text(frozen["claim_text"]):
            errors.append(
                dict(
                    code="claim_text_mismatch",
                    target=cid,
                    message=f"自声明主张 {cid} 的 claim_text 与冻结原文不一致（禁止偷换弱命题）",
                )
            )

        # source_ref required unless matching a frozen intake claim without one
        src_ref = raw_c.get("source_ref")
        if src_ref is None and frozen is not None:
            src_ref = frozen.get("source_ref")
        if src_ref is None:
            if frozen is None:
                errors.append(
                    dict(
                        code="missing_source_ref",
                        target=cid,
                        message=f"自声明主张 {cid} 必须提供原件定位 source_ref",
                    )
                )
        else:
            try:
                _validate_ref(src_ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"claim:{cid}:source_ref", message=str(exc)))

        c_prods = raw_c.get("products")
        if c_prods is None and frozen is not None:
            c_prods = list(frozen["products"])
        if not (isinstance(c_prods, list) and c_prods and _all_str_subset(c_prods, valid_products)):
            errors.append(dict(code="invalid_products", target=cid, message=f"自声明主张 {cid} 产品范围无效"))
            c_prods = []
        elif frozen is not None:
            omitted_p = sorted(set(frozen["products"]) - set(c_prods))
            if omitted_p:
                errors.append(
                    dict(
                        code="claim_product_omitted",
                        target=cid,
                        message=f"自声明主张 {cid} 遗漏冻结产品范围 {omitted_p}",
                    )
                )

        kind = _clean_str(raw_c.get("kind") or (frozen.get("kind") if frozen else "claim")).strip() or "claim"
        direction = raw_c.get("direction") if raw_c.get("direction") is not None else (frozen.get("direction") if frozen else None)
        if frozen is not None and frozen.get("direction") and direction != frozen["direction"]:
            errors.append(
                dict(
                    code="direction_mismatch",
                    target=cid,
                    message=f"自声明主张 {cid} 比较方向 {raw_c['direction']} 与冻结方向 {frozen['direction']} 相反",
                )
            )
        left = raw_c.get("left") if raw_c.get("left") is not None else (frozen.get("left") if frozen else None)
        right = raw_c.get("right") if raw_c.get("right") is not None else (frozen.get("right") if frozen else None)

        mapped_aspects = raw_c.get("mapped_aspects")
        if mapped_aspects is None and frozen is not None and frozen.get("mapped_aspects"):
            mapped_aspects = list(frozen["mapped_aspects"])
        if not (isinstance(mapped_aspects, list) and mapped_aspects and all(a in ASPECTS_META for a in mapped_aspects)):
            errors.append(
                dict(
                    code="invalid_mapped_aspects",
                    target=cid,
                    message=f"自声明主张 {cid} 必须声明非空有效 mapped_aspects（六方面编号）",
                )
            )
            mapped_aspects = []
        else:
            mapped_aspects = list(dict.fromkeys(mapped_aspects))

        mapped_standards = raw_c.get("mapped_standards")
        if mapped_standards is None:
            mapped_standards = list(frozen.get("mapped_standards", [])) if frozen is not None else []
        if not (isinstance(mapped_standards, list) and all(isinstance(s, str) and s in valid_std_codes for s in mapped_standards)):
            errors.append(
                dict(
                    code="invalid_mapped_standards",
                    target=cid,
                    message=f"自声明主张 {cid} mapped_standards 包含未注册标准代码",
                )
            )
            mapped_standards = []
        else:
            mapped_standards = list(dict.fromkeys(mapped_standards))

        c_status = raw_c.get("status")
        if c_status not in CLAIM_STATUSES:
            errors.append(dict(code="invalid_claim_status", target=cid, message=f"未知主张状态 {c_status!r}"))

        c_summary = _clean_str(raw_c.get("summary"))
        c_conditions = _clean_str(raw_c.get("conditions"))
        c_counterexample = _clean_str(raw_c.get("counterexample"))
        c_upgrade = _clean_str(raw_c.get("upgrade_condition"))

        if c_status != "undelivered" and not c_summary.strip():
            errors.append(dict(code="missing_summary", target=cid, message=f"自声明主张 {cid} ({c_status}) 缺少核验结论 summary"))
        if c_status == "conditional" and not c_conditions.strip():
            errors.append(dict(code="missing_conditions", target=cid, message=f"自声明主张 {cid} 判为 conditional 必须明确成立前提 conditions"))
        if c_status == "refuted" and not c_counterexample.strip():
            errors.append(dict(code="missing_counterexample", target=cid, message=f"自声明主张 {cid} 判为 refuted 必须写出直接反证 counterexample"))

        ev_refs = raw_c.get("evidence_refs", [])
        if not isinstance(ev_refs, list):
            errors.append(dict(code="invalid_refs", target=f"claim:{cid}", message=f"自声明主张 {cid} evidence_refs 必须为数组"))
            ev_refs = []
        if c_status != "undelivered" and not ev_refs:
            errors.append(dict(code="missing_evidence", target=cid, message=f"自声明主张 {cid} ({c_status}) 缺少证据定位 evidence_refs"))
        for ref in ev_refs:
            try:
                _validate_ref(ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"claim:{cid}", message=str(exc)))

        if c_status == "undelivered":
            undeliv_set = set(base["products"].get("undelivered", []))
            not_undeliv = sorted(set(c_prods) - undeliv_set)
            if not_undeliv:
                errors.append(
                    dict(
                        code="invalid_undelivered",
                        target=cid,
                        message=f"自声明主张 {cid} 标为 undelivered，但产品 {not_undeliv} 已有交付模型（含复算失败模型不可标为未交付）",
                    )
                )

        claim_obj = dict(
            id=cid,
            claim_text=frozen["claim_text"] if frozen is not None else claim_text,
            submitted_claim_text=claim_text,
            source_ref=src_ref,
            products=list(c_prods),
            kind=kind,
            direction=direction,
            left=left,
            right=right,
            mapped_aspects=mapped_aspects,
            mapped_standards=mapped_standards,
            status=c_status,
            summary=c_summary,
            conditions=c_conditions,
            counterexample=c_counterexample,
            upgrade_condition=c_upgrade,
            evidence_refs=list(ev_refs),
        )
        original = frozen or {}
        if kind == "compare" or direction or (left and right) or "comparison_scope" in raw_c or "comparison_scope" in original:
            for key in COMPARISON_FIELDS:
                if key in raw_c or key in original:
                    claim_obj[key] = raw_c.get(key, original.get(key))
        if original.get("kind") == "compare" and kind != "compare":
            errors.append(dict(code="comparison_mismatch", target=cid, message=f"声明 {cid} 丢失冻结比较类型"))
        for key in ("left", "right", *COMPARISON_FIELDS):
            if key in original and claim_obj.get(key) != original[key]:
                errors.append(dict(code="comparison_mismatch", target=cid, message=f"声明 {cid} 的 {key} 与冻结内容不符"))
        blockers = _claim_blockers(claim_obj, base, all_findings, standards_res, calc_results, norm_facts)
        claim_obj["blockers"] = blockers

        if c_status == "met":
            if blockers:
                errors.append(
                    dict(
                        code="illegal_claim_met",
                        target=cid,
                        message=f"自声明主张 {cid} 存在未消除阻断项，禁止判为 met: {'; '.join(blockers)}",
                    )
                )
            if raw_c.get("counterexample_unresolved") or c_counterexample.strip():
                errors.append(dict(code="illegal_claim_met", target=cid, message=f"自声明主张 {cid} 存在有效反例，禁止判为 met"))

        enriched_claims.append(claim_obj)

    unanswered_claims = [c for cid, c in frozen_claims.items() if cid not in answered_frozen]
    if unanswered_claims:
        warnings.append(
            dict(
                code="unanswered_declared_claims",
                message=f"以下冻结自声明主张尚未在 evaluation.declared_claims 中作答: {', '.join(c['id'] for c in unanswered_claims)}",
            )
        )

    # 7. Deterministic priority-sorted remediation backlog
    remediation_backlog = _build_remediation_backlog(all_findings, standards_res, base, enriched_claims)

    missing_families = standards_res["summary"]["missing_families"]
    all_unevaluated = all(p["status"] in ("not_evaluated", "not_applicable") for p in aspect_profiles.values())
    if all_unevaluated:
        warnings.append(
            dict(
                code="no_evaluated_aspects",
                message="六大评价方面均无实质审计发现、标准评价或复算记录，报告将保持 draft 状态",
            )
        )

    status = "blocked" if errors else ("draft" if (unanswered_claims or missing_families or all_unevaluated) else "ready")

    return dict(
        schema="lca-check/7",
        evaluator_version=EVALUATOR_VERSION,
        study_id=inv["id"],
        status=status,
        errors=errors,
        warnings=warnings,
        production_meta=dict(
            company=inv.get("company", ""),
            version=inv.get("version", ""),
            source_mode=inv.get("source_mode", ""),
            branch=inv.get("branch", ""),
            boundary=inv.get("boundary", ""),
            indicators=list(inv.get("indicators", [])),
            background_db=dict(inv.get("background_db", {})),
            release_sha256=inv.get("release_sha256"),
        ),
        facts=norm_facts,
        fact_provenance_conflicts=standards_res.get("fact_provenance_conflicts", []),
        aspects=aspects_out,
        aspect_profiles=aspect_profiles,
        findings=all_findings,
        calculations=calc_results,
        standards=standards_res,
        declared_claims=enriched_claims,
        claims_denominator=dict(
            expected=len(frozen_claims),
            answered=len(answered_frozen),
            unanswered=[c["id"] for c in unanswered_claims],
            unanswered_details=unanswered_claims,
            total_claims=len(enriched_claims),
        ),
        remediation_backlog=remediation_backlog,
        summary=dict(
            status=status,
            evaluator_version=EVALUATOR_VERSION,
            errors=len(errors),
            warnings=len(warnings),
            facts=len(norm_facts),
            findings=len(all_findings),
            aspects_by_status={
                st: sum(1 for p in aspect_profiles.values() if p["status"] == st)
                for st in ("not_applicable", "conflict", "gaps_found", "conditional", "clear", "not_evaluated")
                if any(p["status"] == st for p in aspect_profiles.values())
            },
            premise_conflicts=standards_res["summary"]["total_premise_conflicts"],
            normative_conflicts=standards_res["summary"]["total_normative_conflicts"],
            fact_provenance_conflicts=len(standards_res.get("fact_provenance_conflicts", [])),
            claims_expected=len(frozen_claims),
            claims_answered=len(answered_frozen),
            claims_total=len(enriched_claims),
            claim_statuses={
                st: sum(1 for x in enriched_claims if x["status"] == st)
                for st in ("met", "conditional", "not_met", "refuted", "unknown", "scope_only", "undelivered")
                if any(x["status"] == st for x in enriched_claims)
            },
            remediation_backlog=len(remediation_backlog),
            remediation_by_severity={
                sev: sum(1 for x in remediation_backlog if x["severity"] == sev)
                for sev in ("S3", "SU", "S2", "S1", "S0")
                if any(x["severity"] == sev for x in remediation_backlog)
            },
            remediation_by_root_cause={
                rc: sum(1 for x in remediation_backlog if x["root_cause"] == rc)
                for rc in ("foreground_evidence_gap", "foreground_modeling_error", "background_db_gap", "unspecified")
                if any(x["root_cause"] == rc for x in remediation_backlog)
            },
        ),
    )
