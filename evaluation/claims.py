"""Verify declared claims, including comparison scope, eligible calculations and the original 7.0/7.1 rule."""

import re

from .analysis.uncertainty import classify
from .frozen import require
from .inputs import COMPARISON_FIELDS
from .standards_eval import ASPECTS_META, reconcile_fact_evidence_levels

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


def check_declared_claims(ev, inv, base, valid_products, standards_res, all_findings, calc_results,
                          norm_facts, check_ref, errors, warnings):
    """Reconcile the frozen denominator and each submitted answer, keeping unanswered claims visible."""
    valid_std_codes = set(standards_res["registry"].keys())
    frozen_claims = {c["id"]: c for c in inv.get("declared_claims", [])}
    raw_claims = ev.get("declared_claims") or []
    require(isinstance(raw_claims, list), "evaluation.declared_claims must be a list")

    answered_frozen = set()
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
            answered_frozen.add(cid)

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
            check_ref(src_ref, f"claim:{cid}:source_ref")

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
            check_ref(ref, f"claim:{cid}")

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
    denominator = dict(
        expected=len(frozen_claims), answered=len(answered_frozen),
        unanswered=[c["id"] for c in unanswered_claims], unanswered_details=unanswered_claims,
        total_claims=len(enriched_claims),
    )
    return enriched_claims, denominator
