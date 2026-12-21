"""Lean evaluation auditor enforcing Hard Invariant 2 (Claim/Use-to-Evidence Alignment & L1 Guard).

Validates the minimal evaluation.json contract:
  - Runs embedded deterministic LCA calculators (balances, LP bounds, allocation, ledgers, etc.)
  - Runs all 5 authoritative international/national standards paths (Hard Invariant 1)
  - Verifies every evidence/baseline/script/calc reference resolves cleanly
  - Preserves the frozen product x use + claim denominator
  - Enforces Hard Invariant 2: no unbound verdicts, no question/verdict mismatch,
    no weaker-claim overwrite, and strict programmatic blocking of L1 when fatal
    defects, normative/premise conflicts, or reversible comparison bounds exist.
"""

import math
import re

from .analysis import CALCULATORS, calculator
from .frozen import require
from .inputs import ident
from .locators import lookup
from .native import number
from .standards_eval import evaluate_standards
from .units import ALLOWED_ERRORS

VERDICT_LEVELS = {"L1", "L2", "L3", "L4", "U", "undelivered"}
ALT_LEVELS = {"L2", "L3", "L4", "U"}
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
FINDING_STATUSES = {"verified", "conditional", "omitted", "missing", "incomplete", "conflict", "unknown", "inapplicable"}
SEVERITIES = {"S0", "S1", "S2", "S3", "SU"}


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


def _has_valid_comparison_calc(v_prod_set, calc_results):
    """Positive quantitative robustness gate for comparative L1 verdicts (no point-only or single-product bypass)."""
    for rec in calc_results.values():
        if rec.get("status") != "computed":
            continue
        tool = rec.get("tool")
        if tool not in ("bounds", "scenarios", "flip", "simulate", "monte-carlo"):
            continue
        c_prods = rec.get("products") or []
        if c_prods and (not v_prod_set or not (v_prod_set <= set(c_prods))):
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
        fn, title, group = calculator(tool)
        try:
            res = fn(item["input"])
            results[cid] = dict(
                id=cid,
                tool=tool,
                title=_clean_str(item.get("title") or title),
                group=group,
                products=prods,
                unit=item.get("unit"),
                basis=_clean_str(item.get("basis")),
                refs=refs,
                result=res,
                status="computed",
            )
        except ALLOWED_ERRORS as exc:
            errors.append(dict(code="calc_failed", target=cid, message=f"计算 {cid} ({tool}) 失败: {exc}"))
            results[cid] = dict(
                id=cid,
                tool=tool,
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


def _frozen_questions(intake, evaluation, valid_uses, valid_products):
    """Build the immutable denominator of required product/use questions and commissioned claims."""
    questions = {}
    for use in intake.get("uses", []):
        uid = use["id"]
        compares = use.get("compare", [])
        for comp in compares:
            cid = comp["id"]
            require(cid not in questions, f"duplicate compare claim id {cid}")
            c_prods = list(comp.get("products") or [comp["left"], comp["right"]])
            questions[cid] = dict(
                id=cid,
                kind="compare",
                use=uid,
                products=c_prods,
                question=comp["question"],
                direction=comp.get("direction", "left-right"),
                left=comp.get("left"),
                right=comp.get("right"),
            )
        # Only suppress use-level question when a single compare item has the exact same question & product set
        single_identical = (
            len(compares) == 1
            and _norm_text(compares[0]["question"]) == _norm_text(use["question"])
            and set(compares[0].get("products") or [compares[0]["left"], compares[0]["right"]]) == set(use["products"])
        )
        if not single_identical:
            questions[uid] = dict(
                id=uid,
                kind="use",
                use=uid,
                products=list(use["products"]),
                question=use["question"],
            )

    scope_obj = evaluation.get("scope")
    extra_claims = scope_obj.get("claims", []) if isinstance(scope_obj, dict) else []
    require(isinstance(extra_claims, list), "evaluation.scope.claims must be a list")
    for source in (intake.get("claims", []), extra_claims):
        for c in source or []:
            require(isinstance(c, dict) and c.get("id"), "each claim must be an object with id")
            cid = c["id"]
            if cid in questions:
                require(
                    _norm_text(c.get("question", questions[cid]["question"])) == _norm_text(questions[cid]["question"]),
                    f"attempt to alter frozen question text for {cid}",
                )
                continue
            require(c.get("use") in valid_uses, f"claim {cid} references unknown use {c.get('use')!r}")
            c_prods = c.get("products", [])
            require(
                isinstance(c_prods, list) and c_prods and set(c_prods) <= valid_products,
                f"claim {cid} references invalid products",
            )
            require(isinstance(c.get("question"), str) and c["question"].strip(), f"claim {cid} missing question")
            questions[cid] = dict(
                id=cid,
                kind=c.get("kind", "claim"),
                use=c["use"],
                products=list(c_prods),
                question=c["question"],
                direction=c.get("direction"),
            )
    return questions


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


def _product_blockers(product, baseline, lifecycle_findings, standards_res, calc_results, *, facts=None):
    """Collect all deterministic blockers preventing an unconditional L1 verdict for a product."""
    blockers = []
    if product in baseline["products"].get("undelivered", []):
        blockers.append(f"产品 {product} 未交付计算模型")
    if product in baseline["products"].get("failed", []) or product in baseline["products"].get("partial_failed", []):
        blockers.append(f"产品 {product} 存在原生模型复算失败")
    for ex in baseline.get("excluded_models", []):
        if product in ex.get("products", []):
            blockers.append(f"产品 {product} 存在缺件被排除模型 ({ex.get('directory', '')}: {ex.get('reason', '')})")
    for case, m in baseline.get("models", {}).items():
        if m["product"] == product and m.get("declaration_conflicts"):
            blockers.append(f"产品 {product} 模型 {case} 声明值与复算存在冲突: {', '.join(m['declaration_conflicts'])}")
    if baseline.get("reference_conflicts"):
        blockers.append(f"基线存在 {len(baseline['reference_conflicts'])} 项 TIDAS/过程版本引用冲突")
    if baseline.get("process_failures"):
        blockers.append(f"基线存在 {len(baseline['process_failures'])} 份 TIDAS 过程文件解析失败")

    for f in lifecycle_findings:
        f_prods = _extract_products(f)
        # Unscoped findings (empty products / enterprise_wide) apply to ALL products
        if not f_prods or product in f_prods:
            if f.get("severity") == "S3":
                blockers.append(f"存在 S3 严重缺陷 [{f.get('id', '')}]: {f.get('summary', '')}")
            elif f.get("status") in ("omitted", "missing", "incomplete", "conflict"):
                blockers.append(f"存在未解决缺口/冲突 [{f.get('id', '')}] ({f['status']}): {f.get('summary', '')}")

    # Premise conflicts across PEF / EPA / ILCD / ecoinvent (unscoped product=None blocks all products!)
    for family_key, list_key in (
        ("pef", "datasets"),
        ("pef", "study"),
        ("epa", "flows"),
        ("epa", "processes"),
        ("epa", "reviews"),
        ("ilcd", "datasets"),
        ("ecoinvent", "exchanges"),
    ):
        for rec in standards_res.get(family_key, {}).get(list_key, []):
            rp = rec.get("product")
            if (rp is None or rp == product) and rec.get("premise_conflicts"):
                blockers.append(
                    f"在 {family_key.upper()} ({rec.get('id')}) 存在 {len(rec['premise_conflicts'])} 项事实前提冲突"
                )
    for st in standards_res.get("pef", {}).get("study", []):
        sp = st.get("product")
        if (sp is None or sp == product) and not st.get("unconditional_eligible", True):
            if st.get("scope_caveats"):
                blockers.append(f"产品 {product} PEF 研究 DQR 存在建模范围缺口限制")
    for nc in standards_res.get("normative_conflicts", []):
        blockers.append(f"规范标准 {nc['family']} 条款 {nc['target']} 存在冲突: {nc.get('reason', '')}")

    # Sufficiency guard: missing/insufficient standard families or zero evaluated families block L1!
    st_sum = standards_res.get("summary", {})
    st_cov = standards_res.get("coverage", {})
    missing_fam = st_sum.get("missing_families", [])
    insuff_fam = st_sum.get("insufficient_families", [])
    if missing_fam:
        blockers.append(f"缺少五类标准评价记录或适用性说明: {', '.join(missing_fam)}")
    if insuff_fam:
        blockers.append(f"存在证据不足未能评价的标准体系: {', '.join(insuff_fam)}")
    if st_cov and not any(v.get("status") == "evaluated" for v in st_cov.values()):
        blockers.append("五类国际/国家标准均无实质评价记录（全部标为不适用或缺失），禁止判 L1")

    # Positive evidence guard for delivered products: cannot grant L1 with zero facts or zero verified lifecycle audit!
    if product not in baseline["products"].get("undelivered", []):
        has_verified_finding = any(
            f.get("status") == "verified"
            and ((not _extract_products(f)) or (product in _extract_products(f)))
            for f in (lifecycle_findings or [])
        )
        if not has_verified_finding:
            blockers.append(f"产品 {product} 缺少已核实（verified）的全生命周期技术审计记录，禁止直接判 L1")
        if facts is not None and not facts:
            blockers.append(f"缺少原始凭证核实事实台账（facts），禁止无核实事实直接判 L1")

    # Embedded calculations (unscoped products=[] applies to ALL products)
    for cid, rec in calc_results.items():
        c_prods = rec.get("products", [])
        if not c_prods or product in c_prods:
            reason = _calc_conflict_reason(cid, rec)
            if reason:
                blockers.append(reason)
    return list(dict.fromkeys(blockers))


def _comparison_reversible(verdict, calc_results):
    """Detect indeterminate/reversible comparisons across BOTH cited refs AND all matching comparison calcs."""
    v_prods = set(verdict.get("products", []))
    candidate_ids = []
    for ref in verdict.get("evidence_refs", []):
        if isinstance(ref, str) and ref.startswith("calc#/"):
            cid = ref.removeprefix("calc#/").split("/", 1)[0]
            if cid in calc_results and cid not in candidate_ids:
                candidate_ids.append(cid)
    # Also scan ALL comparison-relevant calculations covering this product set (prevents omission bypass!)
    for cid, rec in calc_results.items():
        if cid in candidate_ids or rec["tool"] not in ("bounds", "scenarios", "flip", "simulate", "monte-carlo"):
            continue
        c_prods = set(rec.get("products", []))
        if not c_prods or (v_prods and v_prods <= c_prods) or (c_prods and c_prods <= v_prods):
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


def check_evaluation(store, evaluation, *, baseline=None, intake=None, scripts=None):
    """Audit evaluation.json against intake, baseline, scripts, and Hard Invariants 1 & 2."""
    inv = store.load_intake() if intake is None else intake
    base = store.load_baseline() if baseline is None else baseline
    scr = store.load_scripts() if scripts is None else scripts
    ev = evaluation or {}
    require(isinstance(ev, dict), "evaluation.json must be a JSON object")

    errors = []
    warnings = []
    cache = {}
    valid_products = {p["id"] for p in inv["products"]}
    valid_uses = {u["id"] for u in inv["uses"]}

    # 1. Execute embedded calculations first so findings/verdicts can cite calc#/...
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
                        errors.append(dict(code="source_value_mismatch", target=f"calc:{cid}", message=f"原件数值绑定核验失败 ({b_ref}): {exc}"))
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

    # 2. Validate facts, source locators & optional source-value bindings
    facts = ev.get("facts") or []
    require(isinstance(facts, list), "evaluation.facts must be a list")
    for f in facts:
        require(isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"].strip(), "each fact requires a non-empty string id")
        f["id"] = f["id"].strip()
        f["summary"] = _clean_str(f.get("summary"))
        f_refs = f.get("refs") or []
        if not isinstance(f_refs, list):
            errors.append(dict(code="invalid_refs", target=f"fact:{f['id']}", message="fact.refs 必须为数组"))
            continue
        for ref in f_refs:
            try:
                _validate_ref(ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"fact:{f['id']}", message=str(exc)))
        if f.get("value_ref") is not None:
            v_ref = f["value_ref"]
            if f.get("value") is None:
                errors.append(dict(code="source_value_mismatch", target=f"fact:{f['id']}", message=f"事实 {f['id']} 提供了 value_ref ({v_ref}) 但缺少对应的 value 数值"))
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
                    errors.append(dict(code="source_value_mismatch", target=f"fact:{f['id']}", message=f"事实数值绑定核验失败 ({v_ref}): {exc}"))
        elif f.get("value") is not None:
            warnings.append(
                dict(
                    code="unbound_fact_value",
                    target=f"fact:{f['id']}",
                    message=f"事实 {f['id']} 记录了数值 value={f['value']} 但未绑定 value_ref，无法自动核验原件数值漂移",
                )
            )

    # 3. Validate lifecycle_audit findings
    findings = ev.get("lifecycle_audit") or []
    require(isinstance(findings, list), "evaluation.lifecycle_audit must be a list")
    seen_finding_ids = set()
    for f in findings:
        require(isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"].strip(), "each lifecycle_audit item requires a non-empty string id")
        f["id"] = f["id"].strip()
        f["summary"] = _clean_str(f.get("summary"))
        if f.get("limitation") is not None:
            f["limitation"] = _clean_str(f["limitation"])
        fid = f["id"]
        if fid in seen_finding_ids:
            errors.append(dict(code="duplicate_finding", target=fid, message=f"重复的技术审计条目 {fid}"))
        seen_finding_ids.add(fid)
        if f.get("stage", "cross_stage") not in LIFECYCLE_STAGES:
            errors.append(dict(code="invalid_stage", target=fid, message=f"未知生命周期阶段 {f.get('stage')}"))
        if f.get("status", "unknown") not in FINDING_STATUSES:
            errors.append(dict(code="invalid_status", target=fid, message=f"未知审计状态 {f.get('status')}"))
        if f.get("severity", "S1") not in SEVERITIES:
            errors.append(dict(code="invalid_severity", target=fid, message=f"未知严重度 {f.get('severity')}"))
        f_prods = _extract_products(f)
        if not _all_str_subset(f_prods, valid_products):
            errors.append(dict(code="unknown_product", target=fid, message=f"审计条目 {fid} 引用了未声明产品"))
        f_refs = f.get("refs", [])
        if not isinstance(f_refs, list):
            errors.append(dict(code="invalid_refs", target=f"finding:{fid}", message="finding.refs 必须为数组"))
        else:
            for ref in f_refs:
                try:
                    _validate_ref(ref, store, inv, base, scr, calc_results, cache)
                except ValueError as exc:
                    errors.append(dict(code="bad_ref", target=f"finding:{fid}", message=str(exc)))
        if f.get("recompute_ref"):
            try:
                _validate_ref(f["recompute_ref"], store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"finding:{fid}", message=str(exc)))

    # 4. Run 5-path authoritative standards evaluation (Hard Invariant 1) + validate product ids & refs
    modeled_axes_by_product = {}
    for m in base.get("models", {}).values():
        modeled_axes_by_product.setdefault(m["product"], set()).update(m.get("panels", {}).keys())
    standards_res = evaluate_standards(
        ev.get("standards"),
        facts=facts,
        lifecycle_findings=findings,
        modeled_axes_by_product=modeled_axes_by_product,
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
                    "以下权威标准体系尚未提交评价记录或适用性/缺证说明（报告状态将保持 draft 且禁止 L1）："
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

    # 5. Hard Invariant 2: Frozen question denominator & verdict alignment + strict L1 blocker enforcement
    frozen_qs = _frozen_questions(inv, ev, valid_uses, valid_products)
    raw_verdicts = ev.get("verdicts", [])
    require(isinstance(raw_verdicts, list), "evaluation.verdicts must be a list")

    answered_qs = {}
    enriched_verdicts = []
    seen_verdict_ids = set()

    for v in raw_verdicts:
        require(isinstance(v, dict), "each verdict must be an object")
        vid = v.get("id") or v.get("question_id") or v.get("use")
        require(isinstance(vid, str) and vid.strip(), "each verdict requires an id")
        vid = vid.strip()
        if vid in seen_verdict_ids:
            errors.append(dict(code="duplicate_verdict", target=vid, message=f"重复裁决编号 {vid}"))
            continue
        seen_verdict_ids.add(vid)

        qid = v.get("question_id") or v.get("claim_id") or (v.get("use") if v.get("use") in frozen_qs else None)
        level = v.get("level")
        if level not in VERDICT_LEVELS:
            errors.append(dict(code="invalid_level", target=vid, message=f"未知适用等级 {level!r}"))

        v_use = v.get("use")
        v_prods = v.get("products", [])
        if not isinstance(v_prods, list) or not v_prods or not set(v_prods) <= valid_products:
            errors.append(dict(code="invalid_products", target=vid, message=f"裁决 {vid} 产品范围无效"))
            v_prods = []
        if v_use and v_use not in valid_uses:
            errors.append(dict(code="invalid_use", target=vid, message=f"裁决 {vid} 用途 {v_use!r} 未在委托中声明"))

        # Every verdict MUST bind to a frozen question/claim (prevents unbound L1 smuggling!)
        if not qid:
            errors.append(
                dict(code="unbound_verdict", target=vid, message=f"裁决 {vid} 未绑定到任何冻结原问题 question_id")
            )
            frozen = None
        else:
            frozen = frozen_qs.get(qid)
            if not frozen:
                errors.append(dict(code="unknown_question", target=vid, message=f"裁决 {vid} 指向未知原问题 {qid}"))
            else:
                if qid in answered_qs:
                    errors.append(dict(code="duplicate_question_answer", target=qid, message=f"原问题 {qid} 被多个裁决重复作答"))
                answered_qs[qid] = vid
                if v_use and v_use != frozen["use"]:
                    errors.append(
                        dict(code="use_mismatch", target=vid, message=f"裁决 {vid} 用途 {v_use} 与原问题 {qid} 用途 {frozen['use']} 不符")
                    )
                if set(frozen["products"]) - set(v_prods):
                    errors.append(
                        dict(code="product_omitted", target=vid, message=f"裁决 {vid} 遗漏原问题 {qid} 的产品 {sorted(set(frozen['products']) - set(v_prods))}")
                    )
                if "original_question" not in v or not isinstance(v["original_question"], str) or not v["original_question"].strip():
                    errors.append(
                        dict(code="missing_original_question", target=vid, message=f"裁决 {vid} 必须显式写出原命题 original_question 以防错配")
                    )
                elif _norm_text(v["original_question"]) != _norm_text(frozen["question"]):
                    errors.append(
                        dict(
                            code="question_mismatch",
                            target=vid,
                            message=f"裁决 {vid} 绑定到 {qid}，但所答原题与冻结命题不一致（疑似答案错配或偷换弱命题）",
                        )
                    )
                if frozen.get("direction") and v.get("direction") and v["direction"] != frozen["direction"]:
                    errors.append(
                        dict(
                            code="direction_mismatch",
                            target=vid,
                            message=f"裁决 {vid} 比较方向 {v['direction']} 与冻结方向 {frozen['direction']} 相反",
                        )
                    )

        # Require meaningful summary (non-undelivered) & explicit conditions on L2
        if level != "undelivered" and not (isinstance(v.get("summary"), str) and v["summary"].strip()):
            errors.append(dict(code="missing_summary", target=vid, message=f"裁决 {vid} ({level}) 缺少核心结论 summary"))
        if level == "L2" and not (isinstance(v.get("conditions"), str) and v["conditions"].strip()):
            errors.append(dict(code="missing_conditions", target=vid, message=f"裁决 {vid} 判为 L2 有条件可用必须明确成立前提 conditions"))

        # Validate evidence references on verdict
        ev_refs = v.get("evidence_refs", [])
        if not isinstance(ev_refs, list):
            errors.append(dict(code="invalid_refs", target=vid, message=f"裁决 {vid} evidence_refs 必须为数组"))
            ev_refs = []
        if level != "undelivered" and not ev_refs:
            errors.append(dict(code="missing_evidence", target=vid, message=f"裁决 {vid} ({level}) 缺少可追溯证据定位 evidence_refs"))
        for ref in ev_refs:
            try:
                _validate_ref(ref, store, inv, base, scr, calc_results, cache)
            except ValueError as exc:
                errors.append(dict(code="bad_ref", target=f"verdict:{vid}", message=str(exc)))

        # Validate scoped_alternative (weaker scoped claim can NEVER be L1 and NEVER overwrites original level)
        alt = v.get("scoped_alternative")
        if alt is not None:
            if (
                not isinstance(alt, dict)
                or not (isinstance(alt.get("scope"), str) and alt["scope"].strip())
                or not (isinstance(alt.get("summary"), str) and alt["summary"].strip())
                or alt.get("level") not in ALT_LEVELS
            ):
                errors.append(
                    dict(
                        code="invalid_scoped_alternative",
                        target=vid,
                        message=f"裁决 {vid} 的较弱限定结论 scoped_alternative 必须有非空 scope、summary 且 level 限于 L2/L3/L4/U",
                    )
                )
            else:
                alt_refs = alt.get("evidence_refs", [])
                if not isinstance(alt_refs, list):
                    errors.append(dict(code="invalid_refs", target=f"verdict:{vid}:alt", message="scoped_alternative.evidence_refs 必须为数组"))
                else:
                    for ref in alt_refs:
                        try:
                            _validate_ref(ref, store, inv, base, scr, calc_results, cache)
                        except ValueError as exc:
                            errors.append(dict(code="bad_ref", target=f"verdict:{vid}:alt", message=str(exc)))

        # undelivered honesty: ONLY valid if ALL covered products are genuinely undelivered (NOT failed!)
        if level == "undelivered":
            undeliv_set = set(base["products"].get("undelivered", []))
            not_undeliv = sorted(set(v_prods) - undeliv_set)
            if not_undeliv:
                errors.append(
                    dict(
                        code="invalid_undelivered",
                        target=vid,
                        message=f"裁决 {vid} 标为 undelivered，但产品 {not_undeliv} 已有交付模型（含复算失败模型不可标为未交付）",
                    )
                )

        # Hard Invariant 2: Strict L1 blocker enforcement (including sufficiency & positive comparison evidence)
        blockers = []
        for p in v_prods:
            blockers.extend(_product_blockers(p, base, findings, standards_res, calc_results, facts=facts))
        is_comparison = bool(
            (frozen and (frozen.get("kind") == "compare" or frozen.get("direction"))) or v.get("direction")
        )
        if is_comparison:
            blockers.extend(_comparison_reversible(v, calc_results))
            if not _has_valid_comparison_calc(set(v_prods), calc_results):
                blockers.append("比较型命题缺少覆盖全部待比产品的定量稳健性/可行域复算（bounds/scenarios/flip/simulate/monte-carlo），禁止直接判 L1")
        blockers = list(dict.fromkeys(blockers))

        if level == "L1":
            if blockers:
                errors.append(
                    dict(
                        code="illegal_L1",
                        target=vid,
                        message=f"裁决 {vid} 存在未消除阻断项，禁止判为 L1 无条件可用: {'; '.join(blockers)}",
                    )
                )
            if v.get("counterexample_unresolved") or (isinstance(v.get("counterexample"), str) and v["counterexample"].strip()):
                errors.append(dict(code="illegal_L1", target=vid, message=f"裁决 {vid} 存在有效反例，禁止判为 L1"))
        if level == "L4" and not (isinstance(v.get("counterexample"), str) and v["counterexample"].strip()):
            errors.append(dict(code="missing_counterexample", target=vid, message=f"裁决 {vid} 判为 L4 必须写出直接反证/反例"))

        clean_alt = (
            dict(
                level=alt["level"],
                scope=_clean_str(alt.get("scope")),
                summary=_clean_str(alt.get("summary")),
                evidence_refs=alt.get("evidence_refs") or [],
            )
            if isinstance(alt, dict) and alt.get("level") in ALT_LEVELS and isinstance(alt.get("scope"), str) and isinstance(alt.get("summary"), str)
            else alt
        )
        enriched_verdicts.append(
            dict(
                id=str(vid).strip(),
                question_id=qid,
                use=_clean_str(v_use or (frozen["use"] if frozen else "")),
                products=v_prods,
                direction=v.get("direction") or (frozen.get("direction") if frozen else None),
                original_question=_clean_str(frozen["question"] if frozen else v.get("original_question")),
                submitted_question=_clean_str(v.get("original_question")),
                level=level,
                summary=_clean_str(v.get("summary")),
                conditions=_clean_str(v.get("conditions")),
                limitations=_clean_str(v.get("limitations")),
                counterexample=_clean_str(v.get("counterexample")),
                upgrade_condition=_clean_str(v.get("upgrade_condition")),
                evidence_refs=ev_refs,
                scoped_alternative=clean_alt,
                blockers=blockers,
            )
        )

    unanswered = [q for qid, q in frozen_qs.items() if qid not in answered_qs]
    missing_families = standards_res["summary"]["missing_families"]
    status = "blocked" if errors else ("draft" if (unanswered or missing_families) else "ready")

    return dict(
        schema="lca-check/6",
        study_id=inv["id"],
        status=status,
        errors=errors,
        warnings=warnings,
        denominator=dict(
            expected=len(frozen_qs),
            answered=len(answered_qs),
            unanswered=[q["id"] for q in unanswered],
            unanswered_details=unanswered,
        ),
        facts=facts,
        lifecycle_audit=findings,
        calculations=calc_results,
        standards=standards_res,
        verdicts=enriched_verdicts,
        summary=dict(
            status=status,
            errors=len(errors),
            warnings=len(warnings),
            questions_expected=len(frozen_qs),
            questions_answered=len(answered_qs),
            facts=len(facts),
            lifecycle_findings=len(findings),
            premise_conflicts=standards_res["summary"]["total_premise_conflicts"],
            normative_conflicts=standards_res["summary"]["total_normative_conflicts"],
            verdict_levels={
                lvl: sum(1 for x in enriched_verdicts if x["level"] == lvl)
                for lvl in ("L1", "L2", "L3", "L4", "U", "undelivered")
                if any(x["level"] == lvl for x in enriched_verdicts)
            },
        ),
    )
