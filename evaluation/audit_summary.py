"""Derive the six aspect profiles and remediation backlog from the checked evidence."""

from .claims import QUANT_FAMILY_BY_CODE, _calc_conflict_reason
from .standards_eval import ASPECTS_META, ASPECTS_ORDER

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
SEVERITY_RANK = {"S3": 0, "SU": 1, "S2": 2, "S1": 3, "S0": 4}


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

    for family, key, kind in (
        ("EPA", "flows", "flow"), ("EPA", "processes", "process"), ("EPA", "reviews", "review"),
        ("ILCD", "datasets", "dataset"), ("ECO", "exchanges", "exchange"),
    ):
        default = "V_uncertainty" if family == "ECO" else "III_data_quality"
        for row in standards_res.get(QUANT_FAMILY_BY_CODE[family], {}).get(key, []):
            aid = row.get("aspect_id", default)
            entry = dict(family=family, kind=kind, id=row.get("id"), target=row.get("target"), product=row.get("product"))
            if family == "ECO":
                entry["propagated"] = row.get("propagated", False)
            entry["premise_status"] = row.get("premise_status")
            by_aspect[aid].append(entry)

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


def build_aspect_profiles(standards_res, aspect_inputs, findings_by_aspect, calc_results, errors):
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
    return aspect_profiles, aspects_out


def _build_remediation_backlog(all_findings, standards_res, baseline, enriched_claims):
    """Build deterministic priority-sorted remediation backlog across all 6 aspects."""
    items = []

    # Open or high-severity findings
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

    def conflict(source, *, issue, key, aspect, standard, products, severity, action):
        items.append(dict(
            id=key, aspect_id=aspect, standard_refs=[standard], products=products, severity=severity,
            impact_share_est=None, root_cause=source.get("root_cause", "unspecified"), issue_type=issue,
            summary=source.get("reason", ""), remediation_action=action, refs=list(source.get("refs") or []),
        ))

    for idx, c in enumerate(standards_res.get("premise_conflicts", []), 1):
        conflict(
            c, issue="premise_conflict", key=f"premise:{c['family']}:{c.get('target', '')}:{c.get('field', '')}:{idx}",
            aspect=c.get("aspect_id", "III_data_quality"), standard=c["family"],
            products=[c["product"]] if c.get("product") else [], severity="S3" if c.get("fact_type") == "missing" else "S2",
            action=f"按核实事实修正 {c['family']} {c.get('target', '')}.{c.get('field', '')} 评级或补充原始实测与核验依据",
        )
    for c in standards_res.get("fact_provenance_conflicts", []):
        conflict(
            c, issue="fact_provenance_conflict", key=f"fact_provenance:{c['fact_id']}",
            aspect="III_data_quality", standard="E1-E5", products=list(c.get("products") or []),
            severity="S3" if c.get("fact_type") == "missing" else "S2",
            action=f"按原件核实事实（{c.get('fact_type', '')}）下调证据层级 {c.get('claimed', '')}，或补充原始计量/核验依据",
        )
    for c in standards_res.get("normative_conflicts", []):
        standard = f"{c['family']}:{c.get('target', '')}"
        conflict(
            c, issue="normative_conflict", key=f"normative:{standard}",
            aspect=c.get("aspect_id", "II_completeness"), standard=standard, products=list(c.get("products") or []),
            severity="S3", action=f"按 {c['family']} 条款 {c.get('target', '')} 修正模型边界、分配或披露方法",
        )

    # Unpropagated ecoinvent exchanges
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

    # Failed / excluded / undelivered models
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

    # not_met / refuted declared claims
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
