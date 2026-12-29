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

from .analysis import CALCULATORS, calculator
from .audit_summary import FINDING_STATUSES, _build_remediation_backlog, build_aspect_profiles
from .audit_summary import SEVERITY_RANK as SEVERITY_RANK
from .claims import CLAIM_STATUSES as CLAIM_STATUSES
from .claims import (
    COMPARISON_TOOLS,
    _all_str_subset,
    _clean_str,
    check_declared_claims,
)
from .claims import QUANT_FAMILY_BY_CODE as QUANT_FAMILY_BY_CODE
from .frozen import require
from .inputs import ident
from .locators import lookup
from .native import number
from .standards_eval import ASPECTS_META, ASPECTS_ORDER, ROOT_CAUSES, evaluate_standards, infer_tool_aspect
from .units import ALLOWED_ERRORS
from .versions import EVALUATOR_VERSION, require_current_evaluator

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
SEVERITIES = {"S0", "S1", "S2", "S3", "SU"}
EVIDENCE_LEVELS = {"E1", "E2", "E3", "E4", "E5"}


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
        record = dict(
            id=cid, tool=tool, aspect=aspect, title=_clean_str(item.get("title") or title),
            group=group, products=prods, unit=item.get("unit"), basis=_clean_str(item.get("basis")), refs=refs,
        )
        try:
            record.update(result=fn(item["input"]), status="computed")
            if tool in COMPARISON_TOOLS:
                for key in ("comparison_scope", "direction"):
                    if key in item:
                        record[key] = item[key]
        except ALLOWED_ERRORS as exc:
            errors.append(dict(code="calc_failed", target=cid, message=f"计算 {cid} ({tool}) 失败: {exc}"))
            record.update(result=None, status="failed", error=str(exc))
        results[cid] = record
    return results, errors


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


def _check_calculation_sources(raw_calcs, calc_results, inv, check_ref, source_number, errors, warnings):
    raw_calc_by_id = {c.get("id"): c for c in raw_calcs if isinstance(c, dict) and c.get("id")}
    for cid, c in calc_results.items():
        for ref in c.get("refs", []):
            check_ref(ref, f"calc:{cid}")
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
                        actual = source_number(b_ref)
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


def _check_facts(ev, check_ref, source_number, errors, warnings):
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
        cdm = f.get("claims_direct_metering")
        if cdm is not None and not isinstance(cdm, bool):
            errors.append(
                dict(
                    code="invalid_claims_direct_metering",
                    target=f"fact:{f['id']}",
                    message=f"fact {f['id']} 的 claims_direct_metering 必须为布尔值，实际为 {cdm!r}",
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
                check_ref(ref, f"fact:{f['id']}")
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
                    actual = source_number(v_ref)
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
    return norm_facts


def _check_findings(ev, valid_products, check_ref, errors):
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
                    check_ref(ref, f"finding:{fid}")

            recomp = raw_item.get("recompute_ref")
            if recomp:
                check_ref(recomp, f"finding:{fid}")

            contra_claims = raw_item.get("contradicts_claims")
            if contra_claims is None:
                norm_contra = []
            elif isinstance(contra_claims, list) and all(isinstance(c, str) and c.strip() for c in contra_claims):
                norm_contra = [c.strip() for c in contra_claims]
            else:
                errors.append(
                    dict(
                        code="invalid_contradicts_claims",
                        target=fid,
                        message=f"审计发现 {fid} contradicts_claims 必须为非空字符串数组",
                    )
                )
                norm_contra = []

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
                contradicts_claims=norm_contra,
            )
            findings_by_aspect[aid].append(norm_f)
            all_findings.append(norm_f)
    return all_findings, aspect_inputs, findings_by_aspect


def _check_standards(ev, inv, base, norm_facts, all_findings, valid_products, check_ref, errors, warnings):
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
            check_ref(ref, f"standards:{fam}")
    if standards_res["summary"]["missing_families"]:
        warnings.append(
            dict(
                code="missing_standard_family",
                message=(
                    "以下权威标准体系未提交评价记录或适用性说明（按需查漏，不阻断 ready）："
                    + ", ".join(standards_res["summary"]["missing_families"])
                ),
            )
        )
    if standards_res.get("fact_provenance_notes"):
        warnings.append(
            dict(
                code="evidence_level_definition_friction",
                message=(
                    f"检出 {len(standards_res['fact_provenance_notes'])} 项 E1 跨口径词义差异"
                    "（原件已披露分摊/推算且未宣称独立直测，单列提示，不按虚标硬冲突阻断）"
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
                check_ref(ref, f"{family_key}:{rec.get('id')}")
    for st in standards_res.get("normative", []):
        for ref in st.get("authorized_text_refs", []):
            check_ref(ref, f"normative:{st['code']}")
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
                check_ref(ref, f"normative:{st['code']}:{cl['clause']}")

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
    return standards_res


def check_evaluation(store, evaluation, *, baseline=None, intake=None, scripts=None):
    """Audit v7 evaluation.json against intake, baseline, scripts, and Hard Invariants 1 & 2."""
    inv = store.load_intake() if intake is None else require_current_evaluator(intake)
    base = store.load_baseline() if baseline is None else require_current_evaluator(baseline)
    scr = store.load_scripts() if scripts is None else scripts
    ev = evaluation or {}
    require(isinstance(ev, dict), "evaluation.json must be a JSON object")
    if "evaluator_version" in ev:
        require_current_evaluator(ev)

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

    def check_ref(ref, target):
        try:
            _validate_ref(ref, store, inv, base, scr, calc_results, cache)
        except ValueError as exc:
            errors.append(dict(code="bad_ref", target=target, message=str(exc)))

    def source_number(ref):
        _validate_ref(ref, store, inv, base, scr, calc_results, cache)
        return _as_finite_float(_resolve_ref_value(ref, store, inv, base, scr, calc_results, cache), ref)

    _check_calculation_sources(raw_calcs, calc_results, inv, check_ref, source_number, errors, warnings)
    norm_facts = _check_facts(ev, check_ref, source_number, errors, warnings)
    all_findings, aspect_inputs, findings_by_aspect = _check_findings(ev, valid_products, check_ref, errors)
    standards_res = _check_standards(ev, inv, base, norm_facts, all_findings, valid_products, check_ref, errors, warnings)
    aspect_profiles, aspects_out = build_aspect_profiles(
        standards_res, aspect_inputs, findings_by_aspect, calc_results, errors
    )
    enriched_claims, denominator = check_declared_claims(
        ev, inv, base, valid_products, standards_res, all_findings, calc_results, norm_facts, check_ref, errors, warnings
    )
    remediation_backlog = _build_remediation_backlog(all_findings, standards_res, base, enriched_claims)

    all_unevaluated = all(p["status"] in ("not_evaluated", "not_applicable") for p in aspect_profiles.values())
    if all_unevaluated:
        warnings.append(
            dict(
                code="no_evaluated_aspects",
                message="六大评价方面均无实质审计发现、标准评价或复算记录，报告将保持 draft 状态",
            )
        )

    status = "blocked" if errors else ("draft" if (denominator["unanswered"] or all_unevaluated) else "ready")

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
        fact_provenance_notes=standards_res.get("fact_provenance_notes", []),
        aspects=aspects_out,
        aspect_profiles=aspect_profiles,
        findings=all_findings,
        calculations=calc_results,
        standards=standards_res,
        declared_claims=enriched_claims,
        claims_denominator=denominator,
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
            fact_provenance_notes=len(standards_res.get("fact_provenance_notes", [])),
            claims_expected=denominator["expected"],
            claims_answered=denominator["answered"],
            claims_total=denominator["total_claims"],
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
