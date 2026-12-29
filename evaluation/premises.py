"""Reconcile verified facts with standard card inputs and compute the conditional results."""

import math
from collections import defaultdict
from copy import deepcopy

from .analysis import data_quality as dq
from .analysis import propagation as pr
from .frozen import require
from .native import number

ROOT_CAUSES = {
    "foreground_evidence_gap",
    "foreground_modeling_error",
    "background_db_gap",
    "unspecified",
}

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


def _fact_conflict(fact, entry_rc, *, field, claimed, verified, reason):
    """Keep the evidence and routing on every conflict, irrespective of the standard or root cause."""
    return dict(
        field=field, fact_id=fact["id"], fact_type=fact["fact_type"],
        claimed=claimed, verified=verified, reason=reason,
        root_cause=_conflict_root_cause(fact, entry_rc), refs=fact.get("refs", []),
    )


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
        expected_src = _expected_epa_source(fact)

        if ftype == "missing" and card_source is not None:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="source", claimed=card_source, verified="missing",
                reason=f"原件核实该流缺少观测依据（{fact.get('summary', ftype)}），不能按 {card_source} 评分",
            ))
            source_missing = True
        elif ftype == "unknown" and card_source == "verified_measure":
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="source", claimed=card_source, verified="unknown",
                reason=f"该流来源性质仍未知（{fact.get('summary', '')}），不能按已核实实测 verified_measure 评分",
            ))
            source_missing = True
        elif expected_src in EPA_SOURCE_RANK and card_source in EPA_SOURCE_RANK:
            if (card_source == "verified_measure" and expected_src != "verified_measure") or (
                EPA_SOURCE_RANK[expected_src] > EPA_SOURCE_RANK[card_source]
            ):
                conflicts.append(_fact_conflict(
                    fact, entry_rc, field="source", claimed=card_source, verified=expected_src,
                    reason=f"原件核实为 {ftype}（对应 {expected_src}，{fact.get('summary', '')}），与原卡声称的 {card_source} 冲突",
                ))
                prev = override.get("source")
                if prev is None or EPA_SOURCE_RANK[expected_src] > EPA_SOURCE_RANK[prev]:
                    override["source"] = expected_src

        f_years = _fact_years(fact)
        if f_years is not None and card_years is not None and f_years > card_years:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="years", claimed=card_years, verified=f_years,
                reason=f"原件核实时间差为 {f_years} 年，大于原卡声明的 {card_years} 年",
            ))
            override["years"] = max(override.get("years", f_years), f_years)

        f_geo = fact.get("geography_match")
        if f_geo in EPA_GEO_RANK and card_geo in EPA_GEO_RANK and EPA_GEO_RANK[f_geo] > EPA_GEO_RANK[card_geo]:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="geography", claimed=card_geo, verified=f_geo,
                reason=f"原件核实地域匹配为 {f_geo}，弱于原卡声明的 {card_geo}",
            ))
            prev_g = override.get("geography")
            if prev_g is None or EPA_GEO_RANK[f_geo] > EPA_GEO_RANK[prev_g]:
                override["geography"] = f_geo

        if ftype == "industry_proxy" and isinstance(card_tech, list) and all(x is True for x in card_tech):
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="technology", claimed=card_tech, verified="proxy_mismatch",
                reason=f"原件核实为行业代理（{fact.get('summary', '')}），与技术四项全匹配冲突",
            ))
            override["technology"] = [True, False, False, False]

        if fact.get("market_share") is not None and card_share is not None:
            fs = _strict_nonneg_number(fact["market_share"], f"fact {fid} market_share")
            if fs < card_share:
                conflicts.append(_fact_conflict(
                    fact, entry_rc, field="market_share", claimed=card_share, verified=fs,
                    reason=f"原件核实代表份额 {fs} 低于原卡声明的 {card_share}",
                ))
                override["market_share"] = min(override.get("market_share", fs), fs)

        if fact.get("adequate_period") is False and card_period is True:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="adequate_period", claimed=True, verified=False,
                reason=f"原件核实采样周期不足（{fact.get('summary', '')}），与原卡 adequate_period=True 冲突",
            ))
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
        if path == "company" and ftype in ESTIMATE_OR_PROXY:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="company_specific", claimed="company_specific", verified=ftype,
                reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），不应按企业专属数据路径评定",
            ))
        if ftype == "missing":
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="completeness", claimed="present", verified="missing",
                reason=f"关键输入缺失（{fact.get('summary', '')}），不能给出无条件 PEF 评分",
            ))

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
                    conflicts.append(_fact_conflict(
                        fact, entry_rc, field=f"row:{rid}.precision", claimed="external", verified="unchecked",
                        reason=f"项 {rid} 声明外部核验精度（P=1），但核实事实为 {ftype}（{fact.get('summary', '')}）",
                    ))
                    row_overrides[rid] = "unchecked"
                elif prec == "internal_reviewed" and (
                    ftype in UNVERIFIED_TYPES | ESTIMATE_OR_PROXY | {"missing", "unknown"}
                ):
                    conflicts.append(_fact_conflict(
                        fact, entry_rc, field=f"row:{rid}.precision", claimed="internal_reviewed", verified="unchecked",
                        reason=f"项 {rid} 声明内部核验精度（P=2），但核实事实为 {ftype}（{fact.get('summary', '')}）",
                    ))
                    row_overrides[rid] = "unchecked"
                if row.get("technology") == "exact" and ftype in ESTIMATE_OR_PROXY:
                    conflicts.append(_fact_conflict(
                        fact, entry_rc, field=f"row:{rid}.technology", claimed="exact", verified="proxy",
                        reason=f"项 {rid} 声明技术完全匹配（TeR=1），但核实事实为 {ftype}",
                    ))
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
        p_val = ratings.get("P")
        c_val = ratings.get("C")
        t_val = ratings.get("TeR")
        g_val = ratings.get("GR")
        y_val = ratings.get("TiR")

        # Catch 0 ("not applicable") masking when an active/missing verified fact exists
        if c_val == 0 and ftype == "missing":
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="C", claimed=0, verified=">=4",
                reason=f"存在已核实缺项（{fact.get('summary', '')}），不能以 C=0（不适用）掩盖完整性缺陷",
            ))
            override["C"] = max(override.get("C", 0), 4)
            changed = True
        if p_val == 0 and ftype in UNVERIFIED_TYPES | ALLOCATED_OR_CALC | ESTIMATE_OR_PROXY:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="P", claimed=0, verified=">=3",
                reason=f"存在活跃事实限制（{ftype}），不能以 P=0（不适用）排除精度维度",
            ))
            override["P"] = max(override.get("P", 0), 3)
            changed = True
        if t_val == 0 and ftype in ESTIMATE_OR_PROXY:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="TeR", claimed=0, verified=">=3",
                reason=f"存在代理/二手技术事实（{ftype}），不能以 TeR=0 排除技术代表性维度",
            ))
            override["TeR"] = max(override.get("TeR", 0), 3)
            changed = True

        if p_val == 1 and ftype in UNVERIFIED_TYPES | ALLOCATED_OR_CALC | ESTIMATE_OR_PROXY | {"unknown"}:
            min_p = 4 if ftype in ESTIMATE_OR_PROXY else 2
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="P", claimed=1, verified=f">={min_p}",
                reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），与 ILCD 精度 P=1 冲突",
            ))
            override["P"] = max(override.get("P", 1), min_p)
            changed = True
        elif p_val == 2 and ftype in ESTIMATE_OR_PROXY:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="P", claimed=2, verified=">=4",
                reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），与 ILCD 精度 P=2 冲突",
            ))
            override["P"] = max(override.get("P", 2), 4)
            changed = True

        if c_val == 1 and ftype == "missing":
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="C", claimed=1, verified=">=4",
                reason=f"存在已核实缺项（{fact.get('summary', '')}），与 ILCD 完整性 C=1 冲突",
            ))
            override["C"] = max(override.get("C", 1), 4)
            changed = True

        if t_val == 1 and ftype in ("industry_proxy", "secondary_database"):
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="TeR", claimed=1, verified=">=3",
                reason=f"采用代理/二手库数据（{fact.get('summary', '')}），与 ILCD 技术代表性 TeR=1 冲突",
            ))
            override["TeR"] = max(override.get("TeR", 1), 3)
            changed = True

        f_geo = fact.get("geography_match")
        if g_val == 1 and f_geo in ("related2", "related_more", "different"):
            min_g = 3 if f_geo == "related2" else 4
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="GR", claimed=1, verified=f">={min_g}",
                reason=f"原件核实地域匹配为 {f_geo}，与 ILCD 地域代表性 GR=1 冲突",
            ))
            override["GR"] = max(override.get("GR", 1), min_g)
            changed = True

        f_years = _fact_years(fact)
        if y_val == 1 and f_years is not None and f_years > 3:
            min_y = 2 if f_years <= 6 else 3
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="TiR", claimed=1, verified=f">={min_y}",
                reason=f"原件核实时间差 {f_years} 年，与 ILCD 时间代表性 TiR=1 冲突",
            ))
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
        if ftype == "missing":
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="completeness", claimed=orig_comp, verified=5,
                reason=f"原件核实该交换缺关键证据（{fact.get('summary', '')}），谱系完整性应退至 5",
            ))
            override_ratings["completeness"] = 5
            if orig_rel < 5:
                conflicts.append(_fact_conflict(
                    fact, entry_rc, field="reliability", claimed=orig_rel, verified=5,
                    reason=f"原件核实缺少观测依据（{fact.get('summary', '')}），可靠性不能为 {orig_rel}",
                ))
                override_ratings["reliability"] = 5
            changed = True
            continue
        if ftype == "unknown" and orig_rel == 1:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="reliability", claimed=1, verified=">=4",
                reason=f"来源性质未知（{fact.get('summary', '')}），不能按已核实实测 reliability=1 评定",
            ))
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
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="reliability", claimed=orig_rel, verified=min_rel,
                reason=f"原件核实为 {ftype}（{fact.get('summary', '')}），ecoinvent 谱系可靠性至少应为 {min_rel} 而非 {orig_rel}",
            ))
            override_ratings["reliability"] = max(override_ratings["reliability"], min_rel)
            changed = True

        if ftype == "industry_proxy" and orig_tech == 1:
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="technology", claimed=1, verified=3,
                reason=f"采用行业代理（{fact.get('summary', '')}），技术谱系不能为 1",
            ))
            override_ratings["technology"] = max(override_ratings["technology"], 3)
            changed = True

        f_geo = fact.get("geography_match")
        if f_geo in ("related2", "related_more", "different") and orig_geo == 1:
            min_g = 3 if f_geo == "related2" else 4
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="geographic", claimed=1, verified=min_g,
                reason=f"原件核实地域匹配为 {f_geo}，地理谱系不能为 1",
            ))
            override_ratings["geographic"] = max(override_ratings["geographic"], min_g)
            changed = True

        f_years = _fact_years(fact)
        if f_years is not None and f_years > 3 and orig_temp == 1:
            min_t = 2 if f_years <= 6 else 3 if f_years <= 10 else 4
            conflicts.append(_fact_conflict(
                fact, entry_rc, field="temporal", claimed=1, verified=min_t,
                reason=f"原件核实时间差 {f_years} 年，时间谱系不能为 1",
            ))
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


def reconcile_fact_evidence_levels(facts):
    """Deterministically reconcile fact.evidence_level_claimed (E1-E5) against verified fact_type.

    Hard provenance conflicts:
      - E1–E4 claimed on missing/unknown facts (no evidence cannot claim E1–E4).
      - E1 or E2 claimed on estimates, industry proxies, literature defaults, or secondary databases.
      - E1 claimed on unverified measurements/calculations (`unverified_measure`, `unverified_calculation`).
      - E1 claimed on allocated/calculated data when the delivery explicitly claims independent direct
        metering (`claims_direct_metering=True`).

    Note: E1 claimed on disclosed allocated/calculated primary records without an explicit direct-metering
    claim is separated into `reconcile_fact_evidence_friction(facts)` so cross-definition wording
    differences stay transparent without triggering hard conflicts.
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
        elif ev_lvl in ("E1", "E2") and ftype in ESTIMATE_OR_PROXY:
            reason = (
                f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                f"属估算/行业代理/二手库数据，与声称证据层级 {ev_lvl} 冲突"
            )
        elif ev_lvl == "E1" and ftype in UNVERIFIED_TYPES:
            reason = (
                f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                f"属未经核实数据，与声称最高证据层级 {ev_lvl} 冲突"
            )
        elif ev_lvl == "E1" and ftype in ALLOCATED_OR_CALC and fact.get("claims_direct_metering") is True:
            reason = (
                f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                f"却明确宣称独立直接计量实测（{ev_lvl}），构成事实冲突"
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


def reconcile_fact_evidence_friction(facts):
    """Record non-blocking cross-definition friction where E1 is claimed on disclosed allocated/calculated data
    without an explicit direct-metering claim."""
    notes = []
    for fact in facts or []:
        if not isinstance(fact, dict):
            continue
        fid = fact.get("id")
        if fact.get("evidence_level_claimed") != "E1":
            continue
        if fact.get("claims_direct_metering") is True:
            continue
        ftype = fact.get("fact_type", "unknown")
        if ftype not in ALLOCATED_OR_CALC:
            continue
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
        notes.append(
            dict(
                family="FACT",
                aspect_id="III_data_quality",
                kind="definition_friction",
                fact_id=fid,
                target=str(obj),
                products=prods,
                field="evidence_level_claimed",
                fact_type=ftype,
                claimed="E1",
                verified=ftype,
                root_cause=rc,
                reason=(
                    f"原件核实事实 {fid} ({obj}) 来源性质为 {ftype}（{fact.get('summary', '')}），"
                    "与“直接计量实测”窄口径存在跨口径词义差异（单列提示，不按虚标硬冲突阻断）"
                ),
                refs=list(fact.get("refs") or []),
            )
        )
    return notes
