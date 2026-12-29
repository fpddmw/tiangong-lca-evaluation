"""Authoritative international & national LCA standards evaluation engine.

Evaluates five independent standard paths using their original formulas and scales:
  1. EU PEF / PEFCR / EF (DNM, Table 22–25 DQR, §6.3 hotspots, 3% cut-off, CFF)
  2. US EPA DQI (flow-level 5D, process expected-flow completeness, Table 10 review)
  3. JRC ILCD DQR (6D dataset formula, weakest-dimension weight, quality band)
  4. ecoinvent v3 Pedigree (5D pedigree variances, base + additional lognormal spread)
  5. Normative & programme standards (ISO 14040/14044/14067/14025/14071, GB/T 24040/24044/
     24067/43620, GHG Protocol, CN MEE 2025 carbon factor guide, TIDAS)

Hard Invariant 1 (Fact-to-Standard Premise Reconciliation):
Every standard score is reconciled deterministically against verified factual premises in
`facts`. Verified facts (e.g. `allocated_by_runtime`, `unmetered_shared`, `unverified_calculation`,
`industry_proxy`, `missing`, `unknown`) automatically flag premise conflicts and compute
conditional re-scores whenever a standard card overstates measurement provenance, even if
all prose critique notes are omitted or deleted.
"""

import re
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

from .analysis import COMPAT_CALCULATORS, measure
from .analysis import completeness_methods as cm
from .analysis import data_quality as dq
from .analysis import exchange_quality as eq
from .analysis import modelling as md
from .analysis import significance as sg
from .frozen import require
from .locators import read_json
from .native import number
from .premises import (  # noqa: F401 -- retain the published fact types and mappings
    ALLOCATED_OR_CALC,
    EPA_GEO_RANK,
    EPA_SOURCE_RANK,
    ESTIMATE_OR_PROXY,
    FACT_TO_ECO_RELIABILITY,
    FACT_TO_EPA_SOURCE,
    FACT_TYPES,
    ROOT_CAUSES,
    UNVERIFIED_TYPES,
    _ecoinvent_calc,
    _fact_conflict,
    _index_facts,
    _matched_facts,
    _premise_status,
    _reconcile_ecoinvent,
    _reconcile_epa_flow,
    _reconcile_ilcd,
    _reconcile_pef_dataset,
    _strict_int,
    _strict_nonneg_number,
    _validate_root_cause,
    reconcile_fact_evidence_levels,
)

ROOT = Path(__file__).resolve().parent.parent
SOURCES_PATH = ROOT / "standards" / "sources.json"

ASPECTS_ORDER = (
    "I_significance",
    "II_completeness",
    "III_data_quality",
    "IV_modelling",
    "V_uncertainty",
    "VI_enterprise_consistency",
)

ASPECTS_META = {
    "I_significance": dict(
        id="I_significance",
        code="I",
        title="重要性与关键议题",
        standards=["PEF", "ISO40", "ISO", "GB", "GHG"],
        tools=["solve", "contribution", "pef-hotspots", "difference"],
    ),
    "II_completeness": dict(
        id="II_completeness",
        code="II",
        title="系统边界、完整性与物理守恒",
        standards=["PEF", "EPA", "ISO", "CFP", "GB", "GBCFP", "ILCD", "GHG", "CN"],
        tools=["completeness", "balance", "graph-check", "omission-impact", "cutoff-details", "epa-completeness"],
    ),
    "III_data_quality": dict(
        id="III_data_quality",
        code="III",
        title="数据质量、代表性与可辨识性",
        standards=["PEF", "EPA", "ILCD", "CN", "FORMAT"],
        tools=["pef-dnm", "pef-dqr", "epa-dqi", "epa-review", "ilcd-dqr", "evidence", "quality", "bounds"],
    ),
    "IV_modelling": dict(
        id="IV_modelling",
        code="IV",
        title="前景过程结构、多功能性与分配",
        standards=["ISO", "PEF", "ILCD", "GB", "GHG", "CN", "TIDAS"],
        tools=["multifunctionality", "allocation", "substitution", "cff", "bounds"],
    ),
    "V_uncertainty": dict(
        id="V_uncertainty",
        code="V",
        title="不确定性、敏感性与结论稳健性",
        standards=["ECO", "ISO", "GB", "EPD", "GHG"],
        tools=["pedigree-uncertainty", "monte-carlo", "simulate", "scenarios", "flip", "morris", "sensitivity"],
    ),
    "VI_enterprise_consistency": dict(
        id="VI_enterprise_consistency",
        code="VI",
        title="企业多产品一致性、组织总账与外部参照",
        standards=["REVIEW", "EPD", "GHG", "CN"],
        tools=["reconcile", "shared-process", "power", "rights", "gases", "benchmark"],
    ),
}

_TOOL_DEFAULT_ASPECT = {}
for _aid in ASPECTS_ORDER:
    for _tool in ASPECTS_META[_aid]["tools"]:
        _TOOL_DEFAULT_ASPECT.setdefault(_tool, _aid)
for _compat_tool, _primary_tool in COMPAT_CALCULATORS.items():
    if _primary_tool in _TOOL_DEFAULT_ASPECT:
        _TOOL_DEFAULT_ASPECT.setdefault(_compat_tool, _TOOL_DEFAULT_ASPECT[_primary_tool])

_MULTI_IMPACT_RE = re.compile(
    r"(?i)\b(?:ef\s*3|ef\s*2|ef\s*16|ef3\.1|recipe|traci|cml|impact\s*world|multi[-_ ]?impact|"
    r"water|acidif|eutroph|toxic|ozone|land\s*use|particulate|resource)\b"
)
_CARBON_ONLY_RE = re.compile(
    r"(?i)(?:gwp\d*[a-z]?|cfp|ghg|climate|carbon|co2e?|碳足迹|气候变化|温室气体|"
    r"6209b35f-9447-40b5-b68c-a1099e3674a0|7fce5b3a-66b8-4ce1-91e8-a925aee1f186)"
)

NORMATIVE_DEFAULT_ASPECT = {
    "ISO40": "I_significance",
    "CFP": "II_completeness",
    "GBCFP": "II_completeness",
    "FORMAT": "III_data_quality",
    "TIDAS": "IV_modelling",
    "EPD": "VI_enterprise_consistency",
    "REVIEW": "VI_enterprise_consistency",
}


def infer_tool_aspect(tool):
    """Return the canonical aspect ID for a pure LCA calculator."""
    return _TOOL_DEFAULT_ASPECT.get(tool, "III_data_quality")


def _is_single_carbon_scope(indicators):
    """True when declared indicators are non-empty and exclusively carbon-footprint / GWP metrics."""
    if not indicators:
        return False
    vals = [str(x).strip() for x in indicators if str(x or "").strip()]
    if not vals:
        return False
    return all(_CARBON_ONLY_RE.search(v) and not _MULTI_IMPACT_RE.search(v) for v in vals)


def _infer_normative_clause_aspect(code, clause_item):
    explicit = clause_item.get("aspect")
    if explicit is not None:
        require(explicit in ASPECTS_META, f"invalid normative clause aspect {explicit!r} on {code}")
        return explicit
    if code in NORMATIVE_DEFAULT_ASPECT:
        return NORMATIVE_DEFAULT_ASPECT[code]
    hay = f"{clause_item.get('clause', '')} {clause_item.get('topic', '')}".casefold()
    if any(k in hay for k in ("分配", "分摊", "多功能", "替代", "回收", "循环", "系统扩展", "allocat", "multifunction", "substitut", "recycl", "cff", "4.3.4", "ch.9", "ch 9", "第9章", "第 9 章")):
        return "IV_modelling"
    if any(k in hay for k in ("不确定", "敏感性", "蒙特卡洛", "稳健", "uncertain", "sensitiv", "monte", "pedigree", "robust", "ch.10", "ch 10", "第10章", "第 10 章")):
        return "V_uncertainty"
    if any(k in hay for k in ("组织", "总账", "企业", "多产品", "一致性", "外部参照", "对标", "批判性审查", "临界评审", "评审", "保证", "organization", "enterprise", "reconcil", "consisten", "benchmark", "assurance", "critical review", "ch.12", "ch 12", "ch.13", "ch 13")):
        return "VI_enterprise_consistency"
    if any(k in hay for k in ("数据质量", "代表性", "可辨识", "溯源", "评审记录", "data quality", "dqr", "dqi", "representativ", "附件 8", "附件8", "ch.8", "ch 8")):
        return "III_data_quality"
    if any(k in hay for k in ("重要性", "热点", "目的与范围", "功能单位", "significan", "hotspot", "goal", "functional unit")):
        return "I_significance"
    return "II_completeness"


NORMATIVE_CODES = ("ISO40", "ISO", "CFP", "GB", "GBCFP", "FORMAT", "GHG", "EPD", "REVIEW", "CN", "TIDAS")
CLAUSE_STATES = {"supported", "scope_checked", "conditional", "conflict", "unknown", "inapplicable"}
ACCESS_DEPTHS = {"full_text_verified", "public_guide", "scope_only"}
FAMILY_EXEMPT_STATUSES = {"not_applicable", "insufficient_evidence"}


def load_standards_registry(path=None):
    """Return authoritative standard editions and scope notes from standards/sources.json (v7 clean view)."""
    raw = read_json(path or SOURCES_PATH)
    out = {}
    for k, v in raw.items():
        if k == "LOCAL":
            continue
        out[k] = {fk: fv for fk, fv in v.items() if fk not in ("checks", "case_id")}
    return out


def _missing_lifecycle_by_product(lifecycle_findings):
    caveats = defaultdict(list)
    for item in lifecycle_findings or []:
        status = item.get("status", "")
        if status in ("omitted", "missing", "incomplete") or item.get("kind") == "omission":
            raw_products = item.get("products")
            if raw_products is not None:
                require(isinstance(raw_products, list), "lifecycle_findings.products must be a list")
                products = raw_products
            elif item.get("product"):
                require(isinstance(item["product"], str), "lifecycle_findings.product must be a string")
                products = [item["product"]]
            else:
                products = []
            targets = products if products else [None]
            for p in targets:
                caveats[p].append(
                    dict(
                        id=item.get("id", ""),
                        stage=item.get("stage", ""),
                        summary=item.get("summary", ""),
                        refs=item.get("refs", []),
                    )
                )
    return dict(caveats)


def _eval_pef(block, by_id, by_object, product_caveats, modeled_axes_by_product=None, single_carbon_scope=False):
    out = dict(
        dnm=None,
        datasets=[],
        study=[],
        hotspots=[],
        cutoffs=[],
        cff=[],
        premise_conflicts=[],
        scope_caveats=product_caveats,
    )
    if not block:
        return out
    require(isinstance(block, dict), "standards.pef must be a JSON object")
    if block.get("dnm"):
        dnm_res = dq.dnm(block["dnm"])
        if isinstance(dnm_res, dict):
            dnm_res["aspect_id"] = "III_data_quality"
        out["dnm"] = dnm_res
    for item in block.get("datasets", []):
        entry = deepcopy(item)
        rc = _validate_root_cause(entry.get("root_cause"), f"pef.dataset {entry.get('id') or entry.get('process')}")
        res = dq.pef(entry)
        if "dqr" in res:
            res["band_label"] = dq.pef_band_label(res["band"])
        conflicts, conditional, matched_fact_ids = _reconcile_pef_dataset(entry, by_id, by_object)
        rec = dict(
            id=str(entry.get("id") or entry.get("process") or f"pef-ds-{len(out['datasets'])+1}").strip(),
            aspect_id="III_data_quality",
            root_cause=rc,
            product=entry.get("product"),
            process=entry.get("process"),
            path=entry.get("path"),
            basis=entry.get("basis") or "",
            refs=entry.get("refs") or [],
            result=res,
            premise_conflicts=conflicts,
            conditional_result=conditional,
            matched_fact_ids=matched_fact_ids,
            matched_facts_count=len(matched_fact_ids),
            premise_status=_premise_status(conflicts, matched_fact_ids),
        )
        out["datasets"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["id"], product=rec["product"], aspect_id="III_data_quality", **c) for c in conflicts]
        )
    ds_by_id = {ds["id"]: ds for ds in out["datasets"]}
    for item in block.get("study", []):
        entry = deepcopy(item)
        entry.setdefault("path", "study")
        rc = _validate_root_cause(entry.get("root_cause"), f"pef.study {entry.get('id') or entry.get('product')}")
        product = entry.get("product") or entry.get("id")
        caveats = [
            *product_caveats.get(None, []),
            *(product_caveats.get(product, []) if product is not None else []),
        ]
        derivation_conflicts = []
        linked_ds_ids = set()
        has_cond_ds = False
        has_unresolved_ds = False
        cond_rows = []
        for row in entry.get("rows", []):
            rid = row["id"]
            ds = ds_by_id.get(rid)
            if (
                ds
                and ds["result"].get("state") != "unresolved"
                and "dqr" in ds["result"]
                and isinstance(ds["result"].get("dimensions"), dict)
            ):
                linked_ds_ids.add(rid)
                ds_dims = ds["result"]["dimensions"]
                for dim in ("TeR", "TiR", "GeR", "P"):
                    if dim in row and row[dim] is not None and abs(number(row[dim]) - number(ds_dims[dim])) > 1e-9:
                        derivation_conflicts.append(
                            dict(
                                field=f"study_row:{rid}.{dim}",
                                fact_id=None,
                                fact_type="study_dataset_mismatch",
                                claimed=row[dim],
                                verified=ds_dims[dim],
                                reason=(
                                    f"研究级相关过程 {rid} 手填 {dim}={row[dim]} 与对应数据集 DQR 维度 "
                                    f"{ds_dims[dim]} 不一致，已按 PEF §4.6.5.8 从数据集派生"
                                ),
                                root_cause="foreground_modeling_error",
                                refs=ds.get("refs", []),
                            )
                        )
                    row[dim] = ds_dims[dim]
                c_row = deepcopy(row)
                cond_dims = (ds.get("conditional_result") or {}).get("result", {}).get("dimensions")
                if isinstance(cond_dims, dict):
                    has_cond_ds = True
                    for dim in ("TeR", "TiR", "GeR", "P"):
                        c_row[dim] = cond_dims[dim]
                cond_rows.append(c_row)
            elif ds:
                has_unresolved_ds = True
                for dim in ("TeR", "TiR", "GeR", "P"):
                    row.pop(dim, None)
                caveats.append(
                    dict(
                        id=f"unresolved-ds-{rid}",
                        stage="cross_stage",
                        summary=(
                            f"研究级相关过程 {rid} 对应 PEF 数据集级评分未完成计算"
                            f"（状态：{ds['result'].get('state', 'unresolved')}），无法按 §4.6.5.8 派生"
                        ),
                        refs=ds.get("refs") or entry.get("refs") or [],
                    )
                )
                cond_rows.append(deepcopy(row))
            else:
                has_unresolved_ds = True
                for dim in ("TeR", "TiR", "GeR", "P"):
                    row.pop(dim, None)
                caveats.append(
                    dict(
                        id=f"unlinked-{rid}",
                        stage="cross_stage",
                        summary=f"研究级相关过程 {rid} 缺少对应 PEF 数据集级 DQR 评价明细，无法按 §4.6.5.8 由底层数据集派生",
                        refs=entry.get("refs") or [],
                    )
                )
                cond_rows.append(deepcopy(row))
        # Guard against selective study-row cherry-picking:
        # Track all listed study row IDs (even unresolved ones) so we never emit duplicate "omitted" caveats.
        # Skip compliant <=10% ILCD-EL proxies (excluded_from_recalculation per PEF §4.6.5.5).
        study_row_ids = {r["id"] for r in entry.get("rows", []) if isinstance(r, dict) and r.get("id")}
        proxy_cap_blocked = False
        for ds in out["datasets"]:
            if ds["id"] in study_row_ids:
                continue
            ds_prod = ds.get("product")
            ds_state = ds["result"].get("state")
            if ds_state == "limit_exceeded" and ds["result"].get("limit") == 0.10:
                if ds_prod is None or (product is not None and ds_prod == product):
                    has_unresolved_ds = True
                    proxy_cap_blocked = True
                    caveats.append(
                        dict(
                            id=f"omitted-proxy-cap-{ds['id']}",
                            stage="cross_stage",
                            summary=(
                                f"同产品或全企业已检出非 EF 代理超限数据集 {ds['id']}（limit_exceeded，超出 10% 上限）"
                                f"且未纳入研究级汇总行，按 PEF §4.6.5.5/§4.6.5.8 不得输出局部/仅前景研究级 DQR"
                            ),
                            refs=ds.get("refs") or entry.get("refs") or [],
                        )
                    )
            elif product is not None and ds_prod == product and ds_state != "excluded_from_recalculation":
                caveats.append(
                    dict(
                        id=f"partial-study-datasets-{ds['id']}",
                        stage="cross_stage",
                        summary=f"同产品已评 PEF 数据集 {ds['id']} 未纳入本研究级 DQR 汇总行，当前研究级评分仅覆盖已列示过程范围",
                        refs=ds.get("refs") or entry.get("refs") or [],
                    )
                )
        added_ef_axes_caveat = False
        if modeled_axes_by_product and product in modeled_axes_by_product:
            axes = sorted(modeled_axes_by_product[product])
            if 0 < len(axes) < 16:
                added_ef_axes_caveat = True
                caveats.append(
                    dict(
                        id=f"ef-axes-{product}",
                        stage="cross_stage",
                        summary=f"原生模型仅包含 {len(axes)} 项影响类别（{', '.join(axes)}），非完整 EF 16 类体系，研究级 DQR 仅限已建类别范围",
                        refs=entry.get("refs") or [],
                    )
                )
        if single_carbon_scope and not added_ef_axes_caveat:
            caveats.append(
                dict(
                    id=f"ef-axes-{product or 'study'}",
                    stage="cross_stage",
                    summary="声明指标集仅含单碳足迹指标，非完整 EF 16 类体系，研究级 DQR 仅限已建类别范围",
                    refs=entry.get("refs") or [],
                )
            )
        rows_complete = (not has_unresolved_ds) and bool(entry.get("rows")) and all(
            all(row.get(dim) is not None for dim in ("TeR", "TiR", "GeR", "P")) for row in entry.get("rows", [])
        )
        if rows_complete:
            res = dq.pef(entry)
            if "dqr" in res:
                res["band_label"] = dq.pef_band_label(res["band"])
        else:
            reason = (
                "存在未纳入研究级加权的非 EF 代理超限（>10%）数据集，禁止输出仅前景研究级 DQR"
                if proxy_cap_blocked
                else "研究级相关过程缺少可派生的底层数据集四维评分"
            )
            res = dict(state="unresolved", route="study", reason=reason)
        study_cond = None
        if has_cond_ds and rows_complete:
            cond_entry = dict(entry, rows=cond_rows)
            c_res = dq.pef(cond_entry)
            if "dqr" in c_res:
                c_res["band_label"] = dq.pef_band_label(c_res["band"])
            study_cond = dict(result=c_res)
        relevant_set = set(entry.get("relevant", [])) | linked_ds_ids
        ds_conflicts = [
            c
            for ds in out["datasets"]
            if (product is not None and ds.get("product") == product) or ds["id"] in relevant_set
            for c in ds["premise_conflicts"]
        ]
        own_conflicts, _, _ = _reconcile_pef_dataset(entry, by_id, by_object)
        own_conflicts = own_conflicts + derivation_conflicts
        all_conflicts = own_conflicts + ds_conflicts
        unconditional = not caveats and not all_conflicts and res.get("state") == "computed"
        rec = dict(
            id=str(entry.get("id") or product or f"pef-study-{len(out['study'])+1}").strip(),
            aspect_id="III_data_quality",
            root_cause=rc,
            product=product,
            basis=entry.get("basis") or "",
            refs=entry.get("refs") or [],
            modeled_scope=entry.get("modeled_scope") or "",
            derived_from_datasets=sorted(linked_ds_ids),
            result=res,
            conditional_result=study_cond,
            scope_caveats=caveats,
            premise_conflicts=all_conflicts,
            unconditional_eligible=unconditional,
        )
        out["study"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["id"], product=rec["product"], aspect_id="III_data_quality", **c) for c in own_conflicts]
        )
    for item in block.get("hotspots", []):
        rc = _validate_root_cause(item.get("root_cause"), f"pef.hotspots {item.get('id', 'hotspots')}")
        res = sg.hotspots(item)
        out["hotspots"].append(
            dict(
                id=item.get("id", "hotspots"),
                aspect_id="I_significance",
                root_cause=rc,
                product=item.get("product"),
                result=res,
                refs=item.get("refs", []),
            )
        )
    for item in block.get("cutoffs", []):
        rc = _validate_root_cause(item.get("root_cause"), f"pef.cutoffs {item.get('id', 'cutoff')}")
        res = measure.cutoff_details(item, item.get("units"))
        out["cutoffs"].append(
            dict(
                id=item.get("id", "cutoff"),
                aspect_id="II_completeness",
                root_cause=rc,
                product=item.get("product"),
                result=res,
                refs=item.get("refs", []),
            )
        )
    for item in block.get("cff", []):
        rc = _validate_root_cause(item.get("root_cause"), f"pef.cff {item.get('id', 'cff')}")
        res = md.cff(item)
        out["cff"].append(
            dict(
                id=item.get("id", "cff"),
                aspect_id="IV_modelling",
                root_cause=rc,
                product=item.get("product"),
                result=res,
                refs=item.get("refs", []),
            )
        )
    return out


def _eval_epa(block, by_id, by_object):
    out = dict(flows=[], processes=[], reviews=[], premise_conflicts=[])
    if not block:
        return out
    require(isinstance(block, dict), "standards.epa must be a JSON object")
    for item in block.get("flows", []):
        entry = deepcopy(item)
        rc = _validate_root_cause(entry.get("root_cause"), f"epa.flow {entry.get('id') or entry.get('target')}")
        if "years" not in entry and entry.get("measured_year") is not None and entry.get("target_year") is not None:
            entry["years"] = abs(
                _strict_int(entry["target_year"], "epa flow target_year")
                - _strict_int(entry["measured_year"], "epa flow measured_year")
            )
        elif "years" in entry and entry["years"] is not None:
            _strict_nonneg_number(entry["years"], "epa flow years")
        card_res = dq.epa(entry)
        matched = _matched_facts(entry, by_id, by_object, entry.get("target"), entry.get("id"), entry.get("process"))
        conflicts, conditional = _reconcile_epa_flow(entry, card_res, matched)
        rec = dict(
            id=str(entry.get("id") or entry.get("target") or f"epa-flow-{len(out['flows'])+1}").strip(),
            aspect_id="III_data_quality",
            root_cause=rc,
            target=entry.get("target") or entry.get("id") or f"epa-flow-{len(out['flows'])+1}",
            product=entry.get("product"),
            process=entry.get("process"),
            basis=entry.get("basis") or "",
            refs=entry.get("refs") or [],
            card_input={
                k: entry.get(k)
                for k in ("source", "years", "geography", "technology", "market_share", "adequate_period")
                if k in entry
            },
            result=card_res,
            premise_conflicts=conflicts,
            conditional_result=conditional,
            matched_fact_ids=sorted(f["id"] for f in matched),
            matched_facts_count=len(matched),
            premise_status=_premise_status(conflicts, matched),
        )
        out["flows"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["target"], product=rec["product"], aspect_id="III_data_quality", **c) for c in conflicts]
        )

    for item in block.get("processes", []):
        rc = _validate_root_cause(item.get("root_cause"), f"epa.process {item.get('id') or item.get('target')}")
        res = cm.epa(item)
        matched = _matched_facts(item, by_id, by_object, item.get("target"), item.get("id"))
        p_conflicts = []
        full_eval = all(r["evaluated"] == r["expected"] for r in item.get("rows", []) if r["expected"] > 0)
        for fact in matched:
            if fact["fact_type"] == "missing" and full_eval:
                p_conflicts.append(_fact_conflict(
                    fact, rc, field="completeness", claimed="100%_evaluated", verified="missing_flow",
                    reason=f"原件核实过程存在缺流（{fact.get('summary', '')}），与预期流 100% 完整性声明冲突",
                ))
        rec = dict(
            id=str(item.get("id") or item.get("target") or f"epa-proc-{len(out['processes'])+1}").strip(),
            aspect_id="II_completeness",
            root_cause=rc,
            target=item.get("target") or item.get("id") or f"epa-proc-{len(out['processes'])+1}",
            product=item.get("product"),
            scope=item.get("scope") or "",
            basis=item.get("basis") or "",
            refs=item.get("refs") or [],
            result=res,
            premise_conflicts=p_conflicts,
            matched_fact_ids=sorted(f["id"] for f in matched),
            matched_facts_count=len(matched),
            premise_status=_premise_status(p_conflicts, matched),
        )
        out["processes"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["target"], product=rec["product"], aspect_id="II_completeness", **c) for c in p_conflicts]
        )

    for item in block.get("reviews", []):
        rc = _validate_root_cause(item.get("root_cause"), f"epa.review {item.get('id') or item.get('target')}")
        r_in = dict(item, _refs=item.get("refs") or item.get("_refs") or [])
        res = eq.reviewed(r_in)
        matched = _matched_facts(item, by_id, by_object, item.get("target"), item.get("id"))
        r_conflicts = []
        if res["independent"]:
            for fact in matched:
                if fact.get("independent_verified") is False:
                    r_conflicts.append(_fact_conflict(
                        fact, rc, field="third_party_review", claimed="third_party", verified="not_independently_verified",
                        reason=f"核实事实表明缺少独立第三方核查（{fact.get('summary', '')}），与表 10 第三方评审声明冲突",
                    ))
        rec = dict(
            id=str(item.get("id") or item.get("target") or f"epa-rev-{len(out['reviews'])+1}").strip(),
            aspect_id="III_data_quality",
            root_cause=rc,
            target=item.get("target") or item.get("id") or f"epa-rev-{len(out['reviews'])+1}",
            product=item.get("product"),
            scope=item.get("scope") or "",
            basis=item.get("basis") or "",
            refs=r_in["_refs"],
            result=res,
            premise_conflicts=r_conflicts,
            matched_fact_ids=sorted(f["id"] for f in matched),
            matched_facts_count=len(matched),
            premise_status=_premise_status(r_conflicts, matched),
        )
        out["reviews"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["target"], product=rec["product"], aspect_id="III_data_quality", **c) for c in r_conflicts]
        )
    return out


def _eval_ilcd(block, by_id, by_object):
    out = dict(datasets=[], premise_conflicts=[])
    if not block:
        return out
    require(isinstance(block, dict), "standards.ilcd must be a JSON object")
    for item in block.get("datasets", []):
        entry = deepcopy(item)
        rc = _validate_root_cause(entry.get("root_cause"), f"ilcd.dataset {entry.get('id') or entry.get('target')}")
        res = dq.ilcd(entry)
        res["band_label"] = dq.ILCD_BAND_LABELS[res["band"]]
        matched = _matched_facts(entry, by_id, by_object, entry.get("target"), entry.get("id"), entry.get("process"))
        conflicts, conditional = _reconcile_ilcd(entry, matched)
        rec = dict(
            id=str(entry.get("id") or entry.get("target") or f"ilcd-ds-{len(out['datasets'])+1}").strip(),
            aspect_id="III_data_quality",
            root_cause=rc,
            target=entry.get("target") or entry.get("id") or f"ilcd-ds-{len(out['datasets'])+1}",
            product=entry.get("product"),
            ratings=entry.get("ratings", {}),
            basis=entry.get("basis") or {},
            refs=entry.get("refs") or [],
            result=res,
            premise_conflicts=conflicts,
            conditional_result=conditional,
            matched_fact_ids=sorted(f["id"] for f in matched),
            matched_facts_count=len(matched),
            premise_status=_premise_status(conflicts, matched),
        )
        out["datasets"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["target"], product=rec["product"], aspect_id="III_data_quality", **c) for c in conflicts]
        )
    return out


def _eval_ecoinvent(block, by_id, by_object):
    out = dict(exchanges=[], premise_conflicts=[])
    if not block:
        return out
    require(isinstance(block, dict), "standards.ecoinvent must be a JSON object")
    for item in block.get("exchanges", []):
        entry = deepcopy(item)
        rc = _validate_root_cause(entry.get("root_cause"), f"ecoinvent.exchange {entry.get('id') or entry.get('target')}")
        add_anyway = entry.get("add_pedigree_anyway", True)
        require(type(add_anyway) is bool, "add_pedigree_anyway must be boolean")
        raw_included = entry.get("already_included", [])
        require(isinstance(raw_included, list), "already_included must be a list")
        unknown_inc = sorted(set(raw_included) - set(dq.VARIANCE))
        require(not unknown_inc, f"unknown already_included pedigree dimensions: {unknown_inc}")
        overlap = sorted(set(raw_included))
        # When add_pedigree_anyway is False, primary calculation must deduplicate already-included terms!
        primary_exclude = overlap if not add_anyway else []
        res = _ecoinvent_calc(entry, entry["ratings"], primary_exclude)
        matched = _matched_facts(entry, by_id, by_object, entry.get("target"), entry.get("id"), entry.get("process"))
        conflicts, conditional = _reconcile_ecoinvent(entry, matched, overlap, add_anyway)
        rec = dict(
            id=str(entry.get("id") or entry.get("target") or f"eco-ex-{len(out['exchanges'])+1}").strip(),
            aspect_id="V_uncertainty",
            root_cause=rc,
            target=entry.get("target") or entry.get("id") or f"eco-ex-{len(out['exchanges'])+1}",
            product=entry.get("product"),
            database_version=entry.get("database_version") or "unspecified",
            exchange_type=entry.get("exchange_type") or "",
            propagated=bool(entry.get("propagated", False)),
            excluded_overlap=primary_exclude,
            ratings=entry.get("ratings", {}),
            refs=entry.get("refs") or [],
            result=res,
            premise_conflicts=conflicts,
            conditional_result=conditional,
            matched_fact_ids=sorted(f["id"] for f in matched),
            matched_facts_count=len(matched),
            premise_status=_premise_status(conflicts, matched),
        )
        out["exchanges"].append(rec)
        out["premise_conflicts"].extend(
            [dict(target=rec["target"], product=rec["product"], aspect_id="V_uncertainty", **c) for c in conflicts]
        )
    return out


def _eval_normative(block, registry):
    standards = []
    seen_codes = set()
    if block is None:
        return standards
    require(isinstance(block, list), "standards.normative items must be a list")
    for item in block:
        require(isinstance(item, dict), "each normative standard must be an object")
        code = item["code"]
        require(code in NORMATIVE_CODES and code in registry, f"unregistered normative standard code {code}")
        require(code not in seen_codes, f"duplicate normative standard code {code}")
        seen_codes.add(code)
        meta = registry[code]
        requested_depth = item.get("depth")
        if requested_depth is not None:
            require(requested_depth in ACCESS_DEPTHS, f"invalid standard access depth {requested_depth}")
        auth_refs = item.get("authorized_text_refs") or []
        require(isinstance(auth_refs, list), f"authorized_text_refs must be a list for {code}")
        if meta.get("class") == "仅范围":
            # Honesty guard: scope-only standards cannot escalate to full_text_verified without explicit authorized text refs
            if requested_depth == "full_text_verified" and auth_refs:
                depth = "full_text_verified"
            else:
                depth = "scope_only"
        else:
            depth = requested_depth or "public_guide"
        clauses = []
        for c in item.get("clauses") or []:
            state = c["state"]
            require(state in CLAUSE_STATES, f"invalid clause state {state}")
            aspect_id = _infer_normative_clause_aspect(code, c)
            rc = _validate_root_cause(c.get("root_cause"), f"normative {code}:{c.get('clause')}")
            c_prods = c.get("products")
            if c_prods is not None:
                require(isinstance(c_prods, list) and all(isinstance(p, str) for p in c_prods), f"invalid products on {code}:{c.get('clause')}")
            else:
                c_prods = [c["product"]] if isinstance(c.get("product"), str) else []
            caveat = c.get("caveat") or ""
            if depth == "scope_only" and state == "supported":
                state = "scope_checked"
                caveat = (caveat + "；" if caveat else "") + "缺少授权标准正文，仅限范围与公开条款核查，不构成正式逐条合规声明"
            clauses.append(
                dict(
                    clause=str(c["clause"]).strip(),
                    topic=c.get("topic") or "",
                    aspect_id=aspect_id,
                    root_cause=rc,
                    products=list(c_prods),
                    state=state,
                    basis=c.get("basis") or "",
                    impact=c.get("impact") or "",
                    caveat=caveat,
                    refs=c.get("refs") or [],
                )
            )
        standards.append(
            dict(
                code=code,
                edition=item.get("edition") or meta["edition"],
                url=meta.get("url", ""),
                depth=depth,
                authorized_text_refs=auth_refs,
                applicable=bool(item.get("applicable", True)),
                applicability_basis=item.get("applicability_basis") or "",
                clauses=clauses,
            )
        )
    return standards


def _family_coverage(raw_block, evaluated_count):
    if evaluated_count > 0:
        return dict(status="evaluated", basis="", refs=[])
    if isinstance(raw_block, dict) and raw_block.get("status") is not None:
        st_val = raw_block["status"]
        require(st_val in FAMILY_EXEMPT_STATUSES, f"invalid standard family status {st_val!r}")
        basis = raw_block.get("basis") or raw_block.get("reason") or ""
        require(isinstance(basis, str) and basis.strip(), f"standard family status {st_val} requires non-empty basis")
        refs = raw_block.get("refs") or []
        require(isinstance(refs, list), "standard family refs must be a list")
        return dict(status=st_val, basis=basis.strip(), refs=refs)
    return dict(status="missing", basis="", refs=[])


def evaluate_standards(
    standards_input,
    *,
    facts=None,
    lifecycle_findings=None,
    registry=None,
    modeled_axes_by_product=None,
    indicators=None,
    boundary=None,
):
    """Run all five authoritative standard evaluations with deterministic premise reconciliation and 6-aspect tagging."""
    reg = load_standards_registry() if registry is None else registry
    by_id, by_object = _index_facts(facts)
    fact_provenance_conflicts = reconcile_fact_evidence_levels(facts)
    product_caveats = _missing_lifecycle_by_product(lifecycle_findings)
    src = standards_input or {}
    require(isinstance(src, dict), "evaluation.standards must be a JSON object")

    single_carbon = _is_single_carbon_scope(indicators)

    pef_raw = src.get("pef")
    epa_raw = src.get("epa")
    ilcd_raw = src.get("ilcd")
    eco_raw = src.get("ecoinvent")
    norm_raw = src.get("normative")
    norm_items = norm_raw.get("items", []) if isinstance(norm_raw, dict) else norm_raw

    pef = _eval_pef(
        pef_raw,
        by_id,
        by_object,
        product_caveats,
        modeled_axes_by_product=modeled_axes_by_product,
        single_carbon_scope=single_carbon,
    )
    epa = _eval_epa(epa_raw, by_id, by_object)
    ilcd = _eval_ilcd(ilcd_raw, by_id, by_object)
    ecoinvent = _eval_ecoinvent(eco_raw, by_id, by_object)
    normative = _eval_normative(norm_items, reg)

    pef_dnm_count = 1 if (isinstance(pef["dnm"], dict) and pef["dnm"].get("processes")) else 0
    pef_count = len(pef["datasets"]) + len(pef["study"]) + len(pef["hotspots"]) + len(pef["cutoffs"]) + len(pef["cff"]) + pef_dnm_count
    epa_count = len(epa["flows"]) + len(epa["processes"]) + len(epa["reviews"])

    pef_cov = _family_coverage(pef_raw, pef_count)
    if single_carbon and pef_cov["status"] == "missing":
        pef_cov = dict(
            status="not_applicable",
            basis="声明指标集仅含单碳足迹指标（如 GWP100），EU PEF 多类别环境足迹研究级 DQR 不适用",
            refs=[],
        )

    coverage = dict(
        pef=pef_cov,
        epa=_family_coverage(epa_raw, epa_count),
        ilcd=_family_coverage(ilcd_raw, len(ilcd["datasets"])),
        ecoinvent=_family_coverage(eco_raw, len(ecoinvent["exchanges"])),
        normative=_family_coverage(norm_raw, len(normative)),
    )
    missing_families = [k for k, v in coverage.items() if v["status"] == "missing"]
    insufficient_families = [k for k, v in coverage.items() if v["status"] == "insufficient_evidence"]

    all_conflicts = [
        *[dict(family="PEF", **c) for c in pef["premise_conflicts"]],
        *[dict(family="EPA", **c) for c in epa["premise_conflicts"]],
        *[dict(family="ILCD", **c) for c in ilcd["premise_conflicts"]],
        *[dict(family="ecoinvent", **c) for c in ecoinvent["premise_conflicts"]],
    ]
    normative_conflicts = [
        dict(
            family=s["code"],
            target=c["clause"],
            aspect_id=c["aspect_id"],
            root_cause=c["root_cause"],
            products=c.get("products", []),
            field="clause",
            reason=c["basis"],
            refs=c["refs"],
        )
        for s in normative
        if s["applicable"]
        for c in s["clauses"]
        if c["state"] == "conflict"
    ]
    summary = dict(
        pef=dict(
            datasets=len(pef["datasets"]),
            study=len(pef["study"]),
            hotspots=len(pef["hotspots"]),
            cutoffs=len(pef["cutoffs"]),
            cff=len(pef["cff"]),
            premise_conflicts=len(pef["premise_conflicts"]),
            unconditional_studies=sum(1 for s in pef["study"] if s["unconditional_eligible"]),
            coverage=coverage["pef"]["status"],
        ),
        epa=dict(
            flows=len(epa["flows"]),
            processes=len(epa["processes"]),
            reviews=len(epa["reviews"]),
            premise_conflicts=len(epa["premise_conflicts"]),
            coverage=coverage["epa"]["status"],
        ),
        ilcd=dict(
            datasets=len(ilcd["datasets"]),
            premise_conflicts=len(ilcd["premise_conflicts"]),
            coverage=coverage["ilcd"]["status"],
        ),
        ecoinvent=dict(
            exchanges=len(ecoinvent["exchanges"]),
            premise_conflicts=len(ecoinvent["premise_conflicts"]),
            unpropagated=sum(1 for e in ecoinvent["exchanges"] if not e["propagated"]),
            coverage=coverage["ecoinvent"]["status"],
        ),
        normative=dict(
            standards=len(normative),
            clauses=sum(len(s["clauses"]) for s in normative),
            conflicts=len(normative_conflicts),
            scope_only=sum(1 for s in normative if s["depth"] == "scope_only"),
            coverage=coverage["normative"]["status"],
        ),
        missing_families=missing_families,
        insufficient_families=insufficient_families,
        total_premise_conflicts=len(all_conflicts),
        total_normative_conflicts=len(normative_conflicts),
        fact_provenance_conflicts=len(fact_provenance_conflicts),
    )
    return dict(
        registry={k: dict(edition=v["edition"], url=v.get("url", ""), depth_note=v.get("depth", "")) for k, v in reg.items()},
        indicators=list(indicators or []),
        boundary=boundary or "",
        single_carbon_scope=single_carbon,
        coverage=coverage,
        pef=pef,
        epa=epa,
        ilcd=ilcd,
        ecoinvent=ecoinvent,
        normative=normative,
        premise_conflicts=all_conflicts,
        normative_conflicts=normative_conflicts,
        fact_provenance_conflicts=fact_provenance_conflicts,
        summary=summary,
    )
