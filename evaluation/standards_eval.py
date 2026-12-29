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

import math
import re
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

from .analysis import completeness_methods as cm
from .analysis import COMPAT_CALCULATORS
from .analysis import data_quality as dq
from .analysis import exchange_quality as eq
from .analysis import measure
from .analysis import modelling as md
from .analysis import propagation as pr
from .analysis import significance as sg
from .frozen import require
from .locators import read_json
from .native import number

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

ROOT_CAUSES = {
    "foreground_evidence_gap",
    "foreground_modeling_error",
    "background_db_gap",
    "unspecified",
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


def _validate_root_cause(val, label):
    if val is None:
        return "unspecified"
    require(isinstance(val, str) and val in ROOT_CAUSES, f"invalid root_cause {val!r} on {label}")
    return val


def _conflict_root_cause(fact, entry_rc="unspecified"):
    frc = fact.get("root_cause") if isinstance(fact, dict) else None
    if frc and frc != "unspecified":
        return frc
    return entry_rc or "unspecified"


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

FACT_TYPES = {
    "metered",
    "unverified_measure",
    "verified_calculation",
    "allocated_by_runtime",
    "allocated_by_mass",
    "allocated_by_output",
    "allocated_by_economic",
    "unmetered_shared",
    "unverified_calculation",
    "engineering_estimate",
    "industry_proxy",
    "literature_default",
    "secondary_database",
    "missing",
    "unknown",
}

UNVERIFIED_TYPES = {"unverified_measure", "unverified_calculation"}
ALLOCATED_OR_CALC = {
    "verified_calculation",
    "allocated_by_runtime",
    "allocated_by_mass",
    "allocated_by_output",
    "allocated_by_economic",
    "unmetered_shared",
}
ESTIMATE_OR_PROXY = {"engineering_estimate", "industry_proxy", "literature_default", "secondary_database"}

EPA_SOURCE_RANK = {
    "verified_measure": 1,
    "verified_calculation": 2,
    "unverified_measure": 2,
    "unverified_calculation": 3,
    "documented_estimate": 4,
    "undocumented_estimate": 5,
}
EPA_GEO_RANK = {
    "same": 1,
    "related1": 2,
    "related2": 3,
    "related_more": 4,
    "different": 5,
}
FACT_TO_EPA_SOURCE = {
    "metered": "verified_measure",
    "unverified_measure": "unverified_measure",
    "verified_calculation": "verified_calculation",
    "allocated_by_runtime": "verified_calculation",
    "allocated_by_mass": "verified_calculation",
    "allocated_by_output": "verified_calculation",
    "allocated_by_economic": "verified_calculation",
    "unmetered_shared": "verified_calculation",
    "unverified_calculation": "unverified_calculation",
    "engineering_estimate": "documented_estimate",
    "industry_proxy": "documented_estimate",
    "literature_default": "documented_estimate",
    "secondary_database": "documented_estimate",
}
FACT_TO_ECO_RELIABILITY = {
    "metered": 1,
    "verified_calculation": 2,
    "allocated_by_runtime": 2,
    "allocated_by_mass": 2,
    "allocated_by_output": 2,
    "allocated_by_economic": 2,
    "unmetered_shared": 2,
    "unverified_measure": 2,
    "unverified_calculation": 3,
    "engineering_estimate": 3,
    "industry_proxy": 4,
    "literature_default": 4,
    "secondary_database": 3,
}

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


def _strict_int(val, label):
    require(type(val) is int, f"{label} must be an integer, got {val!r}")
    return val


def _strict_nonneg_number(val, label):
    x = number(val)
    require(x >= 0, f"{label} must be non-negative, got {val!r}")
    return x


def _index_facts(facts):
    by_id = {}
    by_object = defaultdict(list)
    for item in facts or []:
        fid = item["id"]
        require(isinstance(fid, str) and fid.strip() and fid not in by_id, f"invalid or duplicate fact id {fid!r}")
        ftype = item.get("fact_type", "unknown")
        require(ftype in FACT_TYPES, f"unknown fact_type {ftype} on fact {fid}")
        if "geography_match" in item and item["geography_match"] is not None:
            require(
                item["geography_match"] in EPA_GEO_RANK,
                f"invalid geography_match {item['geography_match']!r} on fact {fid}",
            )
        if "applies_to" in item and item["applies_to"] is not None:
            require(isinstance(item["applies_to"], list), f"applies_to must be a list on fact {fid}")
        _validate_root_cause(item.get("root_cause"), f"fact {fid}")
        _fact_years(item)
        by_id[fid] = item
        for key_field in ("object", "target", "exchange", "process", "dataset"):
            val = item.get(key_field)
            if isinstance(val, str) and val.strip():
                by_object[val].append(item)
        for extra in item.get("applies_to") or []:
            require(isinstance(extra, str) and extra.strip(), f"invalid applies_to item on fact {fid}")
            by_object[extra].append(item)
    return by_id, by_object


def _premise_status(conflicts, matched_facts):
    """Distinguish detected conflict, matched-facts with no conflict detected, and unverified (no matched facts)."""
    if conflicts:
        return "conflict"
    return "no_conflict_found" if matched_facts else "unverified"


def _matched_facts(entry, by_id, by_object, *keys):
    seen = {}
    fids = entry.get("fact_ids", [])
    require(isinstance(fids, list), "fact_ids must be a list")
    for fid in fids:
        require(fid in by_id, f"unknown fact_id {fid}")
        seen[fid] = by_id[fid]
    for key in keys:
        if isinstance(key, str) and key.strip():
            for fact in by_object.get(key, []):
                seen[fact["id"]] = fact
    return list(seen.values())


def _fact_years(fact):
    if fact.get("years") is not None:
        return _strict_nonneg_number(fact["years"], f"fact {fact['id']} years")
    if fact.get("measured_year") is not None and fact.get("target_year") is not None:
        return abs(
            _strict_int(fact["target_year"], f"fact {fact['id']} target_year")
            - _strict_int(fact["measured_year"], f"fact {fact['id']} measured_year")
        )
    return None


def _expected_epa_source(fact):
    ftype = fact["fact_type"]
    if ftype in ("missing", "unknown"):
        return ftype
    base = FACT_TO_EPA_SOURCE.get(ftype)
    if base == "verified_calculation" and fact.get("independent_verified") is False:
        return "unverified_calculation"
    if base == "verified_measure" and fact.get("independent_verified") is False:
        return "unverified_measure"
    return base


def _reconcile_epa_flow(entry, card_result, facts):
    conflicts = []
    override = {}
    source_missing = False
    entry_rc = _validate_root_cause(entry.get("root_cause"), f"epa.flow {entry.get('id') or entry.get('target')}")
    card_source = entry.get("source")
    card_years = entry.get("years")
    card_geo = entry.get("geography")
    card_tech = entry.get("technology")
    card_share = entry.get("market_share")
    card_period = entry.get("adequate_period")

    for fact in facts:
        ftype = fact["fact_type"]
        fid = fact["id"]
        rc = _conflict_root_cause(fact, entry_rc)
        expected_src = _expected_epa_source(fact)

        if ftype == "missing" and card_source is not None:
            conflicts.append(
                dict(
                    field="source",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=card_source,
                    verified="missing",
                    reason=f"原件核实该流缺少观测依据（{fact.get('summary', ftype)}），不能按 {card_source} 评分",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            source_missing = True
        elif ftype == "unknown" and card_source == "verified_measure":
            conflicts.append(
                dict(
                    field="source",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=card_source,
                    verified="unknown",
                    reason=f"该流来源性质仍未知（{fact.get('summary', '')}），不能按已核实实测 verified_measure 评分",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            source_missing = True
        elif expected_src in EPA_SOURCE_RANK and card_source in EPA_SOURCE_RANK:
            if (card_source == "verified_measure" and expected_src != "verified_measure") or (
                EPA_SOURCE_RANK[expected_src] > EPA_SOURCE_RANK[card_source]
            ):
                conflicts.append(
                    dict(
                        field="source",
                        fact_id=fid,
                        fact_type=ftype,
                        claimed=card_source,
                        verified=expected_src,
                        reason=f"原件核实为 {ftype}（对应 {expected_src}，{fact.get('summary', '')}），与原卡声称的 {card_source} 冲突",
                        root_cause=rc,
                        refs=fact.get("refs", []),
                    )
                )
                prev = override.get("source")
                if prev is None or EPA_SOURCE_RANK[expected_src] > EPA_SOURCE_RANK[prev]:
                    override["source"] = expected_src

        f_years = _fact_years(fact)
        if f_years is not None and card_years is not None and f_years > card_years:
            conflicts.append(
                dict(
                    field="years",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=card_years,
                    verified=f_years,
                    reason=f"原件核实时间差为 {f_years} 年，大于原卡声明的 {card_years} 年",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["years"] = max(override.get("years", f_years), f_years)

        f_geo = fact.get("geography_match")
        if f_geo in EPA_GEO_RANK and card_geo in EPA_GEO_RANK and EPA_GEO_RANK[f_geo] > EPA_GEO_RANK[card_geo]:
            conflicts.append(
                dict(
                    field="geography",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=card_geo,
                    verified=f_geo,
                    reason=f"原件核实地域匹配为 {f_geo}，弱于原卡声明的 {card_geo}",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            prev_g = override.get("geography")
            if prev_g is None or EPA_GEO_RANK[f_geo] > EPA_GEO_RANK[prev_g]:
                override["geography"] = f_geo

        if ftype == "industry_proxy" and isinstance(card_tech, list) and all(x is True for x in card_tech):
            conflicts.append(
                dict(
                    field="technology",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=card_tech,
                    verified="proxy_mismatch",
                    reason=f"原件核实为行业代理（{fact.get('summary', '')}），与技术四项全匹配冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["technology"] = [True, False, False, False]

        if fact.get("market_share") is not None and card_share is not None:
            fs = _strict_nonneg_number(fact["market_share"], f"fact {fid} market_share")
            if fs < card_share:
                conflicts.append(
                    dict(
                        field="market_share",
                        fact_id=fid,
                        fact_type=ftype,
                        claimed=card_share,
                        verified=fs,
                        reason=f"原件核实代表份额 {fs} 低于原卡声明的 {card_share}",
                        root_cause=rc,
                        refs=fact.get("refs", []),
                    )
                )
                override["market_share"] = min(override.get("market_share", fs), fs)

        if fact.get("adequate_period") is False and card_period is True:
            conflicts.append(
                dict(
                    field="adequate_period",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=True,
                    verified=False,
                    reason=f"原件核实采样周期不足（{fact.get('summary', '')}），与原卡 adequate_period=True 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["adequate_period"] = False

    if source_missing:
        override["source"] = None

    conditional = None
    if conflicts:
        revised_input = deepcopy(entry)
        for k, v in override.items():
            if v is None:
                revised_input.pop(k, None)
            else:
                revised_input[k] = v
        revised = dq.epa(revised_input)
        changed = [
            dim
            for dim in ("temporal", "geographic", "technological", "reliability", "collection")
            if card_result.get(dim) != revised.get(dim)
        ]
        conditional = dict(overrides=override, result=revised, changed=changed)
    return conflicts, conditional


def _reconcile_pef_dataset(entry, by_id, by_object):
    conflicts = []
    entry_rc = _validate_root_cause(entry.get("root_cause"), f"pef.dataset {entry.get('id') or entry.get('process')}")
    ds_facts = _matched_facts(entry, by_id, by_object, entry.get("id"), entry.get("process"), entry.get("target"))
    matched_fact_ids = {f["id"] for f in ds_facts}
    path = entry.get("path")
    row_overrides = {}

    for fact in ds_facts:
        ftype = fact["fact_type"]
        fid = fact["id"]
        rc = _conflict_root_cause(fact, entry_rc)
        if path == "company" and ftype in ESTIMATE_OR_PROXY:
            conflicts.append(
                dict(
                    field="company_specific",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed="company_specific",
                    verified=ftype,
                    reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），不应按企业专属数据路径评定",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
        if ftype == "missing":
            conflicts.append(
                dict(
                    field="completeness",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed="present",
                    verified="missing",
                    reason=f"关键输入缺失（{fact.get('summary', '')}），不能给出无条件 PEF 评分",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )

    if path == "company":
        for row in entry.get("rows", []):
            rid = row["id"]
            row_facts = _matched_facts(row, by_id, by_object, rid)
            row_fact_ids = {f["id"] for f in row_facts}
            matched_fact_ids.update(row_fact_ids)
            combined = {f["id"]: f for f in [*ds_facts, *row_facts]}.values()
            prec = row.get("precision")
            for fact in combined:
                ftype = fact["fact_type"]
                fid = fact["id"]
                rc = _conflict_root_cause(fact, entry_rc)
                # Dataset-level 'missing' is a completeness defect (already flagged above),
                # NOT a precision downgrade on unrelated measured rows unless bound directly to this row!
                if ftype == "missing" and fid not in row_fact_ids:
                    continue
                if prec == "external" and (
                    fact.get("independent_verified") is False
                    or ftype in UNVERIFIED_TYPES | ESTIMATE_OR_PROXY | {"missing", "unknown"}
                    or (
                        ftype in ALLOCATED_OR_CALC
                        and not (ftype == "verified_calculation" and fact.get("independent_verified") is True)
                    )
                ):
                    conflicts.append(
                        dict(
                            field=f"row:{rid}.precision",
                            fact_id=fid,
                            fact_type=ftype,
                            claimed="external",
                            verified="unchecked",
                            reason=f"项 {rid} 声明外部核验精度（P=1），但核实事实为 {ftype}（{fact.get('summary', '')}）",
                            root_cause=rc,
                            refs=fact.get("refs", []),
                        )
                    )
                    row_overrides[rid] = "unchecked"
                elif prec == "internal_reviewed" and (
                    ftype in UNVERIFIED_TYPES | ESTIMATE_OR_PROXY | {"missing", "unknown"}
                ):
                    conflicts.append(
                        dict(
                            field=f"row:{rid}.precision",
                            fact_id=fid,
                            fact_type=ftype,
                            claimed="internal_reviewed",
                            verified="unchecked",
                            reason=f"项 {rid} 声明内部核验精度（P=2），但核实事实为 {ftype}（{fact.get('summary', '')}）",
                            root_cause=rc,
                            refs=fact.get("refs", []),
                        )
                    )
                    row_overrides[rid] = "unchecked"
                if row.get("technology") == "exact" and ftype in ESTIMATE_OR_PROXY:
                    conflicts.append(
                        dict(
                            field=f"row:{rid}.technology",
                            fact_id=fid,
                            fact_type=ftype,
                            claimed="exact",
                            verified="proxy",
                            reason=f"项 {rid} 声明技术完全匹配（TeR=1），但核实事实为 {ftype}",
                            root_cause=rc,
                            refs=fact.get("refs", []),
                        )
                    )
                    row_overrides.setdefault(f"{rid}:tech", "proxy")

    conditional = None
    if path == "company" and row_overrides:
        rev = deepcopy(entry)
        for row in rev.get("rows", []):
            rid = row["id"]
            if rid in row_overrides:
                row["precision"] = row_overrides[rid]
            if f"{rid}:tech" in row_overrides:
                row["technology"] = row_overrides[f"{rid}:tech"]
        rev_res = dq.pef(rev)
        if "dqr" in rev_res:
            rev_res["band_label"] = dq.pef_band_label(rev_res["band"])
        conditional = dict(row_overrides=row_overrides, result=rev_res)
    return conflicts, conditional, sorted(matched_fact_ids)


def _reconcile_ilcd(entry, facts):
    conflicts = []
    entry_rc = _validate_root_cause(entry.get("root_cause"), f"ilcd.dataset {entry.get('id') or entry.get('target')}")
    ratings = entry.get("ratings", {})
    override = dict(ratings)
    changed = False
    for fact in facts:
        ftype = fact["fact_type"]
        fid = fact["id"]
        rc = _conflict_root_cause(fact, entry_rc)
        p_val = ratings.get("P")
        c_val = ratings.get("C")
        t_val = ratings.get("TeR")
        g_val = ratings.get("GR")
        y_val = ratings.get("TiR")

        # Catch 0 ("not applicable") masking when an active/missing verified fact exists
        if c_val == 0 and ftype == "missing":
            conflicts.append(
                dict(
                    field="C",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=0,
                    verified=">=4",
                    reason=f"存在已核实缺项（{fact.get('summary', '')}），不能以 C=0（不适用）掩盖完整性缺陷",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["C"] = max(override.get("C", 0), 4)
            changed = True
        if p_val == 0 and ftype in UNVERIFIED_TYPES | ALLOCATED_OR_CALC | ESTIMATE_OR_PROXY:
            conflicts.append(
                dict(
                    field="P",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=0,
                    verified=">=3",
                    reason=f"存在活跃事实限制（{ftype}），不能以 P=0（不适用）排除精度维度",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["P"] = max(override.get("P", 0), 3)
            changed = True
        if t_val == 0 and ftype in ESTIMATE_OR_PROXY:
            conflicts.append(
                dict(
                    field="TeR",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=0,
                    verified=">=3",
                    reason=f"存在代理/二手技术事实（{ftype}），不能以 TeR=0 排除技术代表性维度",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["TeR"] = max(override.get("TeR", 0), 3)
            changed = True

        if p_val == 1 and ftype in UNVERIFIED_TYPES | ALLOCATED_OR_CALC | ESTIMATE_OR_PROXY | {"unknown"}:
            min_p = 4 if ftype in ESTIMATE_OR_PROXY else 2
            conflicts.append(
                dict(
                    field="P",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=f">={min_p}",
                    reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），与 ILCD 精度 P=1 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["P"] = max(override.get("P", 1), min_p)
            changed = True
        elif p_val == 2 and ftype in ESTIMATE_OR_PROXY:
            conflicts.append(
                dict(
                    field="P",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=2,
                    verified=">=4",
                    reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），与 ILCD 精度 P=2 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["P"] = max(override.get("P", 2), 4)
            changed = True

        if c_val == 1 and ftype == "missing":
            conflicts.append(
                dict(
                    field="C",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=">=4",
                    reason=f"存在已核实缺项（{fact.get('summary', '')}），与 ILCD 完整性 C=1 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["C"] = max(override.get("C", 1), 4)
            changed = True

        if t_val == 1 and ftype in ("industry_proxy", "secondary_database"):
            conflicts.append(
                dict(
                    field="TeR",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=">=3",
                    reason=f"采用代理/二手库数据（{fact.get('summary', '')}），与 ILCD 技术代表性 TeR=1 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["TeR"] = max(override.get("TeR", 1), 3)
            changed = True

        f_geo = fact.get("geography_match")
        if g_val == 1 and f_geo in ("related2", "related_more", "different"):
            min_g = 3 if f_geo == "related2" else 4
            conflicts.append(
                dict(
                    field="GR",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=f">={min_g}",
                    reason=f"原件核实地域匹配为 {f_geo}，与 ILCD 地域代表性 GR=1 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["GR"] = max(override.get("GR", 1), min_g)
            changed = True

        f_years = _fact_years(fact)
        if y_val == 1 and f_years is not None and f_years > 3:
            min_y = 2 if f_years <= 6 else 3
            conflicts.append(
                dict(
                    field="TiR",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=f">={min_y}",
                    reason=f"原件核实时间差 {f_years} 年，与 ILCD 时间代表性 TiR=1 冲突",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override["TiR"] = max(override.get("TiR", 1), min_y)
            changed = True

    conditional = None
    if changed:
        rev = deepcopy(entry)
        rev["ratings"] = override
        rev_res = dq.ilcd(rev)
        rev_res["band_label"] = dq.ILCD_BAND_LABELS[rev_res["band"]]
        conditional = dict(ratings=override, result=rev_res)
    return conflicts, conditional


def _ecoinvent_calc(entry, ratings, exclude_overlap):
    """Compute ecoinvent pedigree and optional lognormal distribution, respecting deduplication."""
    raw_ped = dq.pedigree(dict(entry, ratings=ratings))
    if exclude_overlap:
        dedup_add = {k: (0.0 if k in exclude_overlap else v) for k, v in raw_ped["additional"].items()}
        ped = dict(additional=dedup_add, additional_variance=math.fsum(dedup_add.values()))
    else:
        ped = raw_ped
    res = dict(pedigree=ped)
    median = entry.get("median", entry.get("central_value"))
    bvar = entry.get("basic_variance", entry.get("base_variance"))
    if median is not None and bvar is not None:
        vbasis = entry.get("variance_basis")
        if not vbasis:
            dbv = entry.get("database_version", "")
            require(dbv and dbv != "unspecified", "ecoinvent lognormal requires explicit variance_basis or database_version")
            vbasis = dbv
        unit = entry.get("unit")
        require(isinstance(unit, str) and unit.strip(), "ecoinvent lognormal requires explicit unit")
        ln = pr.lognormal(
            dict(
                median=median,
                basic_variance=bvar,
                variance_basis=vbasis,
                ratings=ratings,
                basis=entry["basis"],
                unit=unit,
            )
        )
        if exclude_overlap:
            dedup_var = bvar + ped["additional_variance"]
            sigma = math.sqrt(dedup_var)
            ln = {
                **ln,
                "additional": ped["additional"],
                "additional_variance": ped["additional_variance"],
                "log_variance": dedup_var,
                "sigma": sigma,
                "arithmetic_mean": median * math.exp(dedup_var / 2),
                "factor_2sigma": math.exp(2 * sigma),
            }
        res["lognormal"] = ln
    return res


def _reconcile_ecoinvent(entry, facts, overlap, add_anyway):
    conflicts = []
    entry_rc = _validate_root_cause(entry.get("root_cause"), f"ecoinvent.exchange {entry.get('id') or entry.get('target')}")
    orig_ratings = entry["ratings"]
    override_ratings = dict(orig_ratings)
    changed = False

    if entry.get("exchange_type") == "reference_product":
        conflicts.append(
            dict(
                field="exchange_type",
                fact_id=None,
                fact_type="reference_product",
                claimed="pedigree_applied",
                verified="excluded_per_table_10_4",
                reason="ecoinvent v3 表 10.4 不对参考产品（reference_product）叠加谱系方差",
                root_cause=entry_rc,
                refs=entry.get("refs", []),
            )
        )

    orig_rel = orig_ratings["reliability"]
    orig_comp = orig_ratings["completeness"]
    orig_tech = orig_ratings["technology"]
    orig_geo = orig_ratings["geographic"]
    orig_temp = orig_ratings["temporal"]

    for fact in facts:
        ftype = fact["fact_type"]
        fid = fact["id"]
        rc = _conflict_root_cause(fact, entry_rc)
        if ftype == "missing":
            conflicts.append(
                dict(
                    field="completeness",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=orig_comp,
                    verified=5,
                    reason=f"原件核实该交换缺关键证据（{fact.get('summary', '')}），谱系完整性应退至 5",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override_ratings["completeness"] = 5
            if orig_rel < 5:
                conflicts.append(
                    dict(
                        field="reliability",
                        fact_id=fid,
                        fact_type=ftype,
                        claimed=orig_rel,
                        verified=5,
                        reason=f"原件核实缺少观测依据（{fact.get('summary', '')}），可靠性不能为 {orig_rel}",
                        root_cause=rc,
                        refs=fact.get("refs", []),
                    )
                )
                override_ratings["reliability"] = 5
            changed = True
            continue
        if ftype == "unknown" and orig_rel == 1:
            conflicts.append(
                dict(
                    field="reliability",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=">=4",
                    reason=f"来源性质未知（{fact.get('summary', '')}），不能按已核实实测 reliability=1 评定",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override_ratings["reliability"] = max(override_ratings["reliability"], 4)
            changed = True
            continue

        min_rel = FACT_TO_ECO_RELIABILITY.get(ftype)
        if ftype == "verified_calculation" and fact.get("independent_verified") is True:
            # ecoinvent v3 Table 10.4 footnote 6: verified calculations based purely on measured inputs may score 1
            min_rel = 1
        elif ftype == "metered" and fact.get("independent_verified") is False:
            # ecoinvent v3 Table 10.4 score 2: non-verified data based on measurements
            min_rel = 2
        elif min_rel == 2 and fact.get("independent_verified") is False:
            min_rel = 3
        if min_rel and orig_rel < min_rel:
            conflicts.append(
                dict(
                    field="reliability",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=orig_rel,
                    verified=min_rel,
                    reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），ecoinvent 谱系可靠性至少应为 {min_rel} 而非 {orig_rel}",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override_ratings["reliability"] = max(override_ratings["reliability"], min_rel)
            changed = True

        if ftype == "industry_proxy" and orig_tech == 1:
            conflicts.append(
                dict(
                    field="technology",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=3,
                    reason=f"采用行业代理（{fact.get('summary', '')}），技术谱系不能为 1",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override_ratings["technology"] = max(override_ratings["technology"], 3)
            changed = True

        f_geo = fact.get("geography_match")
        if f_geo in ("related2", "related_more", "different") and orig_geo == 1:
            min_g = 3 if f_geo == "related2" else 4
            conflicts.append(
                dict(
                    field="geographic",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=min_g,
                    reason=f"原件核实地域匹配为 {f_geo}，地理谱系不能为 1",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override_ratings["geographic"] = max(override_ratings["geographic"], min_g)
            changed = True

        f_years = _fact_years(fact)
        if f_years is not None and f_years > 3 and orig_temp == 1:
            min_t = 2 if f_years <= 6 else 3 if f_years <= 10 else 4
            conflicts.append(
                dict(
                    field="temporal",
                    fact_id=fid,
                    fact_type=ftype,
                    claimed=1,
                    verified=min_t,
                    reason=f"原件核实时间差 {f_years} 年，时间谱系不能为 1",
                    root_cause=rc,
                    refs=fact.get("refs", []),
                )
            )
            override_ratings["temporal"] = max(override_ratings["temporal"], min_t)
            changed = True

    if overlap and add_anyway:
        conflicts.append(
            dict(
                field="double_counting",
                fact_id=None,
                fact_type="variance_overlap",
                claimed=overlap,
                verified="exclude_included_terms",
                reason=f"基础方差已包含 {', '.join(overlap)}，重复叠加谱系方差会导致双计",
                root_cause=entry_rc,
                refs=entry.get("refs", []),
            )
        )

    conditional = None
    if changed or (overlap and add_anyway):
        res = _ecoinvent_calc(entry, override_ratings, overlap)
        conditional = dict(ratings=override_ratings, excluded_overlap=overlap, result=res)
    return conflicts, conditional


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
                p_conflicts.append(
                    dict(
                        field="completeness",
                        fact_id=fact["id"],
                        fact_type="missing",
                        claimed="100%_evaluated",
                        verified="missing_flow",
                        reason=f"原件核实过程存在缺流（{fact.get('summary', '')}），与预期流 100% 完整性声明冲突",
                        root_cause=_conflict_root_cause(fact, rc),
                        refs=fact.get("refs", []),
                    )
                )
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
                    r_conflicts.append(
                        dict(
                            field="third_party_review",
                            fact_id=fact["id"],
                            fact_type=fact["fact_type"],
                            claimed="third_party",
                            verified="not_independently_verified",
                            reason=f"核实事实表明缺少独立第三方核查（{fact.get('summary', '')}），与表 10 第三方评审声明冲突",
                            root_cause=_conflict_root_cause(fact, rc),
                            refs=fact.get("refs", []),
                        )
                    )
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


def reconcile_fact_evidence_levels(facts):
    """Deterministically reconcile fact.evidence_level_claimed (E1-E5) against verified fact_type.

    Rules aligned with docs/standards-guide.md:
      - E1–E4 conflict with missing/unknown facts (no evidence cannot claim E1–E4).
      - E1 (direct metered/verified primary) conflicts with allocated/calculated, unverified,
        estimate/proxy, or missing/unknown facts.
      - E2 (allocated/calculated from site data) conflicts with estimate/proxy or missing/unknown facts.
    """
    conflicts = []
    for fact in facts or []:
        if not isinstance(fact, dict):
            continue
        fid = fact.get("id")
        ev_lvl = fact.get("evidence_level_claimed")
        if not ev_lvl:
            continue
        ftype = fact.get("fact_type", "unknown")
        prods = (
            list(fact["products"])
            if isinstance(fact.get("products"), list)
            else ([fact["product"]] if isinstance(fact.get("product"), str) and fact["product"] else [])
        )
        rc = fact.get("root_cause") or "unspecified"
        obj = (
            fact.get("object")
            or fact.get("target")
            or fact.get("exchange")
            or fact.get("process")
            or fact.get("dataset")
            or fid
        )
        reason = None
        if ev_lvl in ("E1", "E2", "E3", "E4") and ftype in {"missing", "unknown"}:
            reason = (
                f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                f"缺少实证依据，不得宣称证据层级 {ev_lvl}"
            )
        elif ev_lvl == "E1" and ftype in (ALLOCATED_OR_CALC | ESTIMATE_OR_PROXY | UNVERIFIED_TYPES):
            reason = (
                f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                "非直接计量实测数据，与声称证据层级 E1 冲突"
            )
        elif ev_lvl == "E2" and ftype in ESTIMATE_OR_PROXY:
            reason = (
                f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                "属估算/行业代理/二手库数据，与声称证据层级 E2 冲突"
            )
        if reason is not None:
            conflicts.append(
                dict(
                    family="FACT",
                    aspect_id="III_data_quality",
                    fact_id=fid,
                    target=str(obj),
                    products=prods,
                    field="evidence_level_claimed",
                    fact_type=ftype,
                    claimed=ev_lvl,
                    verified=ftype,
                    root_cause=rc,
                    reason=reason,
                    refs=list(fact.get("refs") or []),
                )
            )
    return conflicts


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
