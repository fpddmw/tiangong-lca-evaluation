"""Publication-grade 4-book Markdown report renderer (report.md, standards.md, technical.md, decisions.md)."""

from collections import Counter
import re

from ..baseline import resolve_axis_name
from .figures import fmt_num

PRIORITY_EF31_AXES = (
    "6209b35f-9447-40b5-b68c-a1099e3674a0",  # Climate change (total)
    "7fce5b3a-66b8-4ce1-91e8-a925aee1f186",  # Climate change - fossil
    "b2ad6110-c78d-11e6-9d9d-cec0c932ce01",  # Resource use, fossils
    "b2ad6494-c78d-11e6-9d9d-cec0c932ce01",  # Resource use, minerals and metals
    "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01",  # Water use (AWARE)
    "b5c611c6-def3-11e6-bf01-fe55135034f3",  # Acidification
    "b5c602c6-def3-11e6-bf01-fe55135034f3",  # Particulate matter
)


def _case_sort_key(case):
    m = re.fullmatch(r"([A-Za-z_-]*)(\d+)", str(case))
    return (m.group(1), int(m.group(2)), str(case)) if m else (str(case), 0, str(case))


def _pick_representative_cases(baseline):
    """Deterministically pick 1 representative baseline model per product for readable executive summaries/charts."""
    models = baseline.get("models", {})
    by_prod = {}
    for case, m in models.items():
        by_prod.setdefault(m["product"], []).append((case, m))

    def _score(pair):
        case, m = pair
        st = str(m.get("stage", "")).lower()
        sc = str(m.get("scenario", "")).lower()
        has_panels = 0 if m.get("panels") else 1
        is_c2g = (
            0
            if ("grave" in st or ("c2g" in st and "gate" not in st) or "a1-d" in st or "摇篮到坟墓" in st)
            else (1 if ("gate" in st or "a1" in st or "摇篮到大门" in st) else 2)
        )
        is_base = 0 if (sc in ("", "baseline") or "baseline" in sc) else 1
        return (has_panels, is_base, is_c2g, _case_sort_key(case))

    order = list(baseline.get("products", {}).get("expected", []))
    for p in sorted(by_prod):
        if p not in order:
            order.append(p)
    picked = []
    for p in order:
        if p in by_prod:
            picked.append(min(by_prod[p], key=_score))
    return picked


def select_recomputation_summary(baseline, *, max_inline_rows=40):
    """Return (rows, is_summary, total_rows) for Book 3 inline tables.

    Each item is (case, model_dict, axis_id, axis_name, panel_dict, max_scaled_residual).
    Small studies (<= max_inline_rows) render in full; large multi-product studies render 1
    representative baseline model per product across core EF 3.1 indicators (full detail stays in CSV!).
    """
    models = baseline.get("models", {})
    total_rows = sum(len(m.get("panels", {})) for m in models.values())
    if total_rows <= max_inline_rows:
        out = []
        for case, m in sorted(models.items()):
            max_res = max((v["scaled"] for v in m["residuals"].values()), default=0.0)
            for ax, p in sorted(m["panels"].items()):
                out.append((case, m, ax, resolve_axis_name(ax, p.get("name")), p, max_res))
        return out, False, total_rows

    out = []
    for case, m in _pick_representative_cases(baseline):
        max_res = max((v["scaled"] for v in m["residuals"].values()), default=0.0)
        panels = m.get("panels", {})
        prio = [ax for ax in PRIORITY_EF31_AXES if ax in panels]
        axes = prio if prio else sorted(panels)[:6]
        for ax in axes:
            p = panels[ax]
            out.append((case, m, ax, resolve_axis_name(ax, p.get("name")), p, max_res))
    return out, True, total_rows


def select_primary_chart_series(baseline):
    """Select the most informative single-unit indicator (preferring Climate change) & representative bars."""
    models = baseline.get("models", {})
    if not models:
        return None, None, []
    candidates = _pick_representative_cases(baseline) if len(models) > 12 else sorted(models.items())
    all_axes = {}
    for _, m in candidates:
        for ax, p in m.get("panels", {}).items():
            all_axes.setdefault(ax, resolve_axis_name(ax, p.get("name")))
    if not all_axes:
        return None, None, []
    best_ax = None
    for prio_ax in PRIORITY_EF31_AXES:
        if prio_ax in all_axes:
            best_ax = prio_ax
            break
    if best_ax is None:
        for ax, nm in sorted(all_axes.items()):
            low = nm.lower()
            if "climate" in low or "gwp" in low or "碳" in low:
                best_ax = ax
                break
        if best_ax is None:
            best_ax = sorted(all_axes)[0]
    unit_counts = Counter(m["panels"][best_ax]["unit"] for _, m in candidates if best_ax in m.get("panels", {}))
    if not unit_counts:
        return None, None, []
    dom_unit = unit_counts.most_common(1)[0][0]
    bars = [
        (f"{m['product']} ({case})", m["panels"][best_ax]["net"])
        for case, m in candidates
        if best_ax in m.get("panels", {}) and m["panels"][best_ax]["unit"] == dom_unit
    ]
    return all_axes[best_ax], dom_unit, bars

LEVEL_LABELS = {
    "L1": "L1 可用",
    "L2": "L2 有条件可用",
    "L3": "L3 待补强",
    "L4": "L4 已证实缺陷/反驳",
    "U": "U 信息不足",
    "undelivered": "未交付",
}

STAGE_LABELS = {
    "raw_materials": "1. 原料获取",
    "transport": "2. 上游与厂际运输",
    "manufacturing": "3. 生产制造与公用工程",
    "packaging_distribution": "4. 包装与分销",
    "use_maintenance": "5. 使用与维护",
    "end_of_life": "6. 生命末期 (EOL)",
    "enterprise_wide": "企业总账与多产品",
    "cross_stage": "跨阶段/全链",
}

CANONICAL_STAGES = (
    "raw_materials",
    "transport",
    "manufacturing",
    "packaging_distribution",
    "use_maintenance",
    "end_of_life",
)

_SEV_RANK = {"S3": 5, "S2": 4, "SU": 3, "S1": 2, "S0": 1}

IMPL_LABELS = {
    "model_updated": "声明已落地",
    "document_only": "仅修改文稿/说明",
    "discussed_only": "仅讨论未落地",
    "reverted": "曾落地后被覆盖/回滚",
    "partially_landed": "部分落地",
    "unconfirmed": "无法确认落地",
}

PREMISE_LABELS = {
    "conflict": "前提冲突",
    "no_conflict_found": "未发现冲突",
    "unverified": "尚未核实",
}

COVERAGE_LABELS = {
    "evaluated": "已实评",
    "not_applicable": "不适用（已说明）",
    "insufficient_evidence": "证据不足（已说明）",
    "missing": "未评价（缺项）",
}


def format_premise_label(status):
    return PREMISE_LABELS.get(status, status or "—")


def format_impl_label(impl):
    st = impl["status"]
    base = IMPL_LABELS.get(st, st)
    if st == "model_updated":
        if impl.get("execution_verified") is True:
            return f"{base}（附模型/执行引用）"
        if impl.get("execution_verified") is False:
            return f"{base}（待补模型/执行证据）"
    return base


def format_human_landed_label(hi):
    return format_impl_label(dict(status=hi.get("landed") or "unconfirmed", execution_verified=hi.get("execution_verified")))


def stage_coverage_rows(lifecycle_audit):
    """Return canonical 6-stage coverage overview so unchecked stages always appear transparently."""
    rows = []
    for st in CANONICAL_STAGES:
        items = [f for f in (lifecycle_audit or []) if f.get("stage") == st]
        if items:
            top_sev = max((f.get("severity", "S1") for f in items), key=lambda x: _SEV_RANK.get(x, 0))
            rows.append((st, STAGE_LABELS[st], len(items), top_sev, "已核查"))
        else:
            rows.append((st, STAGE_LABELS[st], 0, "—", "未核查"))
    return rows


def uncovered_pef_study_products(baseline, st):
    """Return [(product_id, is_undelivered)] for expected products lacking a PEF study DQR row."""
    if not st["pef"]["study"] and st.get("coverage", {}).get("pef", {}).get("status") == "not_applicable":
        return []
    covered = {rec.get("product") for rec in st["pef"]["study"] if rec.get("product")}
    undelivered = set(baseline.get("products", {}).get("undelivered", []))
    out = []
    for p in baseline.get("products", {}).get("expected", []):
        if p not in covered:
            out.append((p, p in undelivered))
    return out


def _md_cell(val):
    return str(val if val is not None else "—").replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def _md_table(headers, rows):
    if not rows:
        return "_无记录。_\n"
    out = [
        "| " + " | ".join(_md_cell(h) for h in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for r in rows:
        out.append("| " + " | ".join(_md_cell(c) for c in r) + " |")
    return "\n".join(out) + "\n"


def format_calc_summary(rec):
    """Concise, verifiable numeric summary of any pure LCA calculator result."""
    if rec["status"] != "computed" or not isinstance(rec.get("result"), dict):
        return f"失败: {rec.get('error', '')}"
    tool, res = rec["tool"], rec["result"]
    if tool == "bounds":
        parts = []
        for k in ("H", "HE", "HES"):
            lv = (res.get("layers") or {}).get(k)
            if isinstance(lv, dict):
                if lv.get("status") == "bounded":
                    parts.append(f"{k}=[{fmt_num(lv['lo'])}, {fmt_num(lv['hi'])}]")
                else:
                    parts.append(f"{k}={lv.get('status')}")
        return "；".join(parts) or "已算"
    if tool == "balance":
        lo, hi = res.get("lo"), res.get("hi")
        rng_s = f"[{fmt_num(lo)}, {fmt_num(hi)}]" if lo is not None and hi is not None else "—"
        return f"残差区间 {rng_s} {res.get('unit', '')}，零可达={fmt_num(res.get('zero_possible'))}"
    if tool == "scenarios":
        return f"区间 [{fmt_num(res.get('lo'))}, {fmt_num(res.get('hi'))}] {res.get('unit', '')}，状态={res.get('state')}"
    if tool == "flip":
        att = [fmt_num(r["root"]) for r in res.get("roots", []) if r.get("attainable")]
        return f"状态={res.get('state')}，可行翻转点={', '.join(att) or '无'}"
    if tool in ("simulate", "monte-carlo"):
        thr = res.get("threshold") or {}
        if thr:
            return f"below_zero={fmt_num(thr.get('below_zero'))}, above_zero={fmt_num(thr.get('above_zero'))}, equivalent={fmt_num(thr.get('equivalent'))}"
        left = res.get("left") or {}
        if isinstance(left, dict) and left.get("mean") is not None:
            c95 = left.get("central_95")
            if isinstance(c95, (list, tuple)) and len(c95) == 2:
                return f"均值={fmt_num(left.get('mean'))}，95%=[{fmt_num(c95[0])}, {fmt_num(c95[1])}] {res.get('unit', '')}".strip()
            return f"均值={fmt_num(left.get('mean'))} {res.get('unit', '')}".strip()
        return "已算"
    if tool == "allocation":
        return f"共享池={fmt_num(res.get('pool'))} {res.get('unit', '')}，方案数={len(res.get('schemes', {}))}"
    if tool == "reconcile":
        return f"总账余量={fmt_num(res.get('residual'))} {res.get('unit', '')}"
    if tool == "power":
        return f"加权因子={fmt_num(res.get('factor'))} {res.get('factor_unit', '')}，残差={fmt_num(res.get('residual'))} kWh，冲突={fmt_num(res.get('conflict'))}"
    if tool == "gases":
        return f"总当量={fmt_num(res.get('value'))} {res.get('unit', '')}，冲突={fmt_num(res.get('conflict'))}"
    if tool == "rights":
        n_conf = sum(1 for v in res.values() if isinstance(v, dict) and v.get("conflict"))
        return f"凭证组={len(res)}，冲突={n_conf}"
    return f"已算 ({len(res)} 项字段)"


def format_epa_conditional(rec):
    cond = rec.get("conditional_result")
    if not cond:
        return "—"
    changed = cond.get("changed", [])
    res = cond.get("result", {})
    orig = rec.get("result", {})
    if not changed:
        return f"state={res.get('state')}"
    labels = {"reliability": "R", "temporal": "TiR", "geographic": "GeR", "technological": "TeR", "collection": "采集"}
    return ", ".join(f"{labels.get(d, d)}:{fmt_num(orig.get(d))}→{fmt_num(res.get(d))}" for d in changed)


def render_report_md(bundle):
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    dec = bundle.get("decisions")
    meta = bundle["meta"]
    st_sum = audit["standards"]["summary"]

    lines = [
        f"# {intake.get('title') or intake['id']}",
        "",
        f"> **版本状态**：`{meta['status']}` · **系统边界**：{intake.get('boundary', 'cradle-to-grave')} · **数据来源模式**：{intake.get('source_mode')} · **交付指纹**：`{intake['release_sha256'][:16]}…`",
        ">",
        "> **声明**：本报告基于国际/国家 LCA 公开方法与独立复算形成客观技术评测意见，**不构成第三方合规认证或正式对外声明签发**。所有结论均绑定原始凭证位置，最终采纳与对外使用由评审负责人审定。",
        "",
        "## 导航",
        "- [执行摘要与用途结论](report.md)",
        "- [国际与国家标准对标专章](standards.md)",
        "- [从摇篮到坟墓全生命周期技术审计](technical.md)",
        "- [建模决策链与证据溯源](decisions.md)",
        "",
        "## 一、一页总览",
        f"- **评价对象**：{intake.get('company', '')}（预期产品 {base['summary']['expected_products']} 项；已复算模型 {base['summary']['verified_models']} 个；复算失败 {base['summary']['failed_models']} 个；未交付产品 {base['summary']['undelivered_products']} 项）",
        f"- **问题作答分母**：{audit['denominator']['answered']} / {audit['denominator']['expected']} 项原命题已作答",
        f"- **标准前提冲突**：{st_sum['total_premise_conflicts']} 项（PEF {st_sum['pef']['premise_conflicts']} / EPA {st_sum['epa']['premise_conflicts']} / ILCD {st_sum['ilcd']['premise_conflicts']} / ecoinvent {st_sum['ecoinvent']['premise_conflicts']}）；规范条款冲突：{st_sum['total_normative_conflicts']} 项",
        f"- **建模决策链**：{(dec or {}).get('summary', {}).get('chains', 0)} 条（附模型/执行引用 {(dec or {}).get('summary', {}).get('verified_model_updates', 0)} / 仅改文稿 {(dec or {}).get('summary', {}).get('document_only', 0)}"
        + (
            f" / 待补模型证据 {(dec or {}).get('summary', {}).get('unverified_model_updates', 0)}"
            if (dec or {}).get("summary", {}).get("unverified_model_updates", 0)
            else ""
        )
        + (
            f" / 人工介入 {(dec or {}).get('summary', {}).get('human_interventions', 0)}（已入矩阵 {(dec or {}).get('summary', {}).get('human_interventions_landed', 0)}）"
            if (dec or {}).get("summary", {}).get("human_interventions", 0)
            else ""
        )
        + "）",
        "",
    ]
    if audit["denominator"]["unanswered"]:
        lines.append(
            f"> **进展稿提示**：尚有 {len(audit['denominator']['unanswered'])} 项冻结原问题未完成裁决：{', '.join(audit['denominator']['unanswered'])}。\n"
        )
    if st_sum.get("missing_families"):
        lines.append(
            f"> **标准覆盖未完提示**：尚有标准体系未提交评价或适用性说明（{', '.join(st_sum['missing_families'])}），本版为进展稿且禁止 L1。\n"
        )

    lines.append("## 二、产品 × 用途适用性矩阵")
    v_rows = []
    for v in audit["verdicts"]:
        alt = v.get("scoped_alternative")
        if alt:
            alt_refs = f" [{', '.join(alt['evidence_refs'])}]" if alt.get("evidence_refs") else ""
            alt_txt = f"{LEVEL_LABELS.get(alt['level'], alt['level'])}（{alt['scope']}）：{alt['summary']}{alt_refs}"
        else:
            alt_txt = "—"
        v_rows.append(
            [
                v["id"],
                ", ".join(v["products"]),
                v["use"],
                v["original_question"],
                LEVEL_LABELS.get(v["level"], v["level"]),
                v["summary"],
                v.get("conditions") or v.get("limitations") or "—",
                v.get("counterexample") or "—",
                alt_txt,
                v.get("upgrade_condition") or "—",
                ", ".join(v["evidence_refs"]),
            ]
        )
    for q in audit["denominator"].get("unanswered_details", []):
        v_rows.append([q["id"], ", ".join(q["products"]), q["use"], q["question"], "待作答", "尚未提交裁决", "—", "—", "—", "—", "—"])
    lines.append(
        _md_table(
            ["编号", "产品", "用途", "冻结原命题", "适用等级", "核心判断", "条件/限制", "反证/反例", "较弱限定结论", "改判所需补证", "证据定位"],
            v_rows,
        )
    )

    lines.append("## 三、五类国际/国家标准对标摘要")
    cov = audit["standards"].get("coverage", {})
    s_rows = [
        ["EU PEF / PEFCR / EF", st_sum["pef"]["study"], st_sum["pef"]["datasets"], st_sum["pef"]["premise_conflicts"], f"{COVERAGE_LABELS.get(cov.get('pef', {}).get('status', 'evaluated'), '—')}；无条件适用研究 {st_sum['pef']['unconditional_studies']}/{st_sum['pef']['study']}"],
        ["US EPA DQI", st_sum["epa"]["processes"], st_sum["epa"]["flows"], st_sum["epa"]["premise_conflicts"], f"{COVERAGE_LABELS.get(cov.get('epa', {}).get('status', 'evaluated'), '—')}；表10评审 {st_sum['epa']['reviews']} 项"],
        ["JRC ILCD DQR", st_sum["ilcd"]["datasets"], "—", st_sum["ilcd"]["premise_conflicts"], f"{COVERAGE_LABELS.get(cov.get('ilcd', {}).get('status', 'evaluated'), '—')}；数据集六维加权"],
        ["ecoinvent v3 Pedigree", "—", st_sum["ecoinvent"]["exchanges"], st_sum["ecoinvent"]["premise_conflicts"], f"{COVERAGE_LABELS.get(cov.get('ecoinvent', {}).get('status', 'evaluated'), '—')}；未传播方差 {st_sum['ecoinvent']['unpropagated']} 项"],
        ["ISO / GB/T / GHG / 国内指引", st_sum["normative"]["standards"], st_sum["normative"]["clauses"], st_sum["normative"]["conflicts"], f"{COVERAGE_LABELS.get(cov.get('normative', {}).get('status', 'evaluated'), '—')}；仅范围核查 {st_sum['normative']['scope_only']} 项"],
    ]
    lines.append(_md_table(["标准体系", "研究/过程/标准数", "数据集/流/条款数", "冲突数", "关键说明"], s_rows))
    return "\n".join(lines) + "\n"


def render_standards_md(bundle):
    st = bundle["audit"]["standards"]
    cov = st.get("coverage", {})

    def _cov_md(fam):
        c = cov.get(fam, {})
        cst = c.get("status", "evaluated")
        if cst == "evaluated":
            return []
        lbl = COVERAGE_LABELS.get(cst, cst)
        basis = c.get("basis") or ("本版未提交该标准体系的评价记录或适用性说明。" if cst == "missing" else "")
        refs_s = f"（定位：{', '.join(c['refs'])}）" if c.get("refs") else ""
        return [f"> **覆盖状态**：{lbl} — {basis}{refs_s}", ""]

    lines = [
        f"# 国际与国家标准对标专章 · {bundle['intake'].get('company', '')}",
        "",
        "> **口径原则**：五条路径严格按原标准版本、公式、分母和门槛独立核算，绝不跨方法换分或合成所谓“综合总分”。所有评分均与核实原件事实自动对账，前提冲突保留原卡与条件重算双结果。",
        "",
        "## 一、基础标准、国标与碳足迹/声明规范（ISO / GB/T / GHG / 生态环境部指引 / TIDAS）",
        *_cov_md("normative"),
    ]
    n_rows = []
    for s in st["normative"]:
        if not s["clauses"]:
            n_rows.append(
                [s["code"], s["edition"], "适用" if s["applicable"] else "不适用", s["depth"], "—", "适用性说明", "inapplicable" if not s["applicable"] else "unknown", s.get("applicability_basis", "—"), "—", ", ".join(s.get("authorized_text_refs", []))]
            )
            continue
        for cl in s["clauses"]:
            n_rows.append(
                [
                    s["code"],
                    s["edition"],
                    "适用" if s["applicable"] else "不适用",
                    s["depth"],
                    cl["clause"],
                    cl["topic"],
                    cl["state"],
                    cl["basis"],
                    cl.get("caveat") or "—",
                    ", ".join([*cl.get("refs", []), *s.get("authorized_text_refs", [])]),
                ]
            )
    lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

    lines.append("## 二、EU PEF / PEFCR / EF 数据质量评级（Annex I 表 22–25）")
    lines.extend(_cov_md("pef"))
    if st["pef"].get("dnm"):
        dnm_rows = [[pid, v["route"], v["procedure"], v["limit"]] for pid, v in sorted(st["pef"]["dnm"]["processes"].items())]
        lines.append("### PEF 数据需求矩阵 (DNM)")
        lines.append(_md_table(["过程", "DNM 情形", "要求路径", "DQR 上限"], dnm_rows))

    pef_s_rows = []
    for rec in st["pef"]["study"]:
        r = rec["result"]
        cav_txt = "；".join(c["summary"] for c in rec["scope_caveats"]) or "—"
        cond_dqr = (rec.get("conditional_result") or {}).get("result", {}).get("dqr")
        pef_s_rows.append(
            [
                rec["id"],
                rec.get("product") or "—",
                fmt_num(r.get("dqr"), 5),
                fmt_num(r.get("band")),
                r.get("band_label", "—"),
                "是" if rec["unconditional_eligible"] else "否",
                len(rec["scope_caveats"]),
                len(rec["premise_conflicts"]),
                fmt_num(cond_dqr, 5) if cond_dqr is not None else "—",
                cav_txt if rec["scope_caveats"] else (rec.get("modeled_scope") or rec.get("basis", "")),
            ]
        )
    for p, is_undeliv in uncovered_pef_study_products(bundle["baseline"], st):
        pef_s_rows.append(
            [
                "—",
                p,
                "—",
                "—",
                "未交付" if is_undeliv else "未评价",
                "否",
                "—",
                "—",
                "—",
                "该产品未交付计算模型，无 PEF 研究级评分" if is_undeliv else "本版未提交该产品的 PEF 研究级 DQR 评价",
            ]
        )
    lines.append("### PEF 研究级 DQR")
    lines.append(_md_table(["研究/产品", "产品", "研究 DQR", "档号", "档义", "无条件适用", "范围缺口数", "前提冲突数", "条件重算 DQR", "范围限制与说明"], pef_s_rows))

    if st["pef"]["datasets"]:
        pef_d_rows = []
        for rec in st["pef"]["datasets"]:
            r = rec["result"]
            dims = r.get("dimensions", {})
            cond = rec.get("conditional_result")
            pef_d_rows.append(
                [
                    rec["id"],
                    rec.get("product") or "—",
                    f"{rec.get('path', '')} / DNM {r.get('route', '')}",
                    fmt_num(r.get("dqr"), 5),
                    r.get("band_label", "—"),
                    r.get("state", "—"),
                    f"TeR={fmt_num(dims.get('TeR'),2)} TiR={fmt_num(dims.get('TiR'),2)} GeR={fmt_num(dims.get('GeR'),2)} P={fmt_num(dims.get('P'),2)}" if dims else "—",
                    format_premise_label(rec["premise_status"]),
                    fmt_num(cond["result"].get("dqr"), 5) if cond else "—",
                ]
            )
        lines.append("### PEF 数据集级 DQR")
        lines.append(_md_table(["数据集", "产品", "路径/DNM", "DQR", "档义", "限值状态", "四维", "前提状态", "条件重算 DQR"], pef_d_rows))

    if st["pef"]["hotspots"]:
        hs_rows = [[h["id"], h.get("product") or "—", h["result"].get("version", ""), h["result"].get("state", ""), ", ".join(h["result"].get("categories", {}).get("selected", []))] for h in st["pef"]["hotspots"]]
        lines.append("### PEF §6.3 热点识别")
        lines.append(_md_table(["编号", "产品", "EF 版本", "状态", "入选重要类别"], hs_rows))

    if st["pef"]["cutoffs"]:
        co_rows = []
        for c in st["pef"]["cutoffs"]:
            for dom in ("process_and_flows", "process"):
                for ax, v in (c["result"].get(dom) or {}).items():
                    co_rows.append([c["id"], c.get("product") or "—", dom, ax, v.get("state"), f"[{fmt_num(v.get('lo'),4)}, {fmt_num(v.get('hi'),4)}]" if v.get("lo") is not None else "—"])
        lines.append("### PEF §4.6.4 双分母 3% 截断核查")
        lines.append(_md_table(["编号", "产品", "口径", "分项", "状态", "排除占比区间"], co_rows))

    if st["pef"]["cff"]:
        cff_rows = [[c["id"], c.get("product") or "—", fmt_num(c["result"].get("material"), 4), fmt_num(c["result"].get("energy"), 4), fmt_num(c["result"].get("disposal"), 4), fmt_num(c["result"].get("total"), 4), c["result"].get("unit", "")] for c in st["pef"]["cff"]]
        lines.append("### PEF 循环足迹公式 (CFF)")
        lines.append(_md_table(["编号", "产品", "材料项", "能量回收项", "处置项", "合计", "单位"], cff_rows))

    lines.append("## 三、US EPA 数据质量指标（EPA/600/R-16/096）")
    lines.extend(_cov_md("epa"))
    epa_f_rows = [
        [
            rec["id"],
            rec.get("product") or "—",
            rec.get("target") or "—",
            rec["card_input"].get("source", "—"),
            fmt_num(rec["result"].get("reliability")),
            fmt_num(rec["result"].get("temporal")),
            fmt_num(rec["result"].get("geographic")),
            fmt_num(rec["result"].get("technological")),
            fmt_num(rec["result"].get("collection")),
            format_premise_label(rec["premise_status"]),
            len(rec["premise_conflicts"]),
            format_epa_conditional(rec),
        ]
        for rec in st["epa"]["flows"]
    ]
    lines.append(_md_table(["流编号", "产品", "目标端口", "原卡来源", "R", "TiR", "GeR", "TeR", "采集", "前提状态", "前提冲突数", "条件重算变化"], epa_f_rows))

    if st["epa"]["processes"]:
        epa_p_rows = [
            [rec["id"], rec.get("product") or "—", fmt_num(rec["result"].get("score"), 4), fmt_num(rec["result"].get("dqi")) if rec["result"].get("dqi") is not None else "边界复核", rec["result"].get("state"), format_premise_label(rec["premise_status"]), len(rec["premise_conflicts"])]
            for rec in st["epa"]["processes"]
        ]
        lines.append("### EPA 过程流类型完整性（表 12）")
        lines.append(_md_table(["过程", "产品", "加权得分 (%)", "完整性 DQI", "状态", "前提状态", "前提冲突数"], epa_p_rows))

    if st["epa"]["reviews"]:
        epa_r_rows = [
            [rec["id"], rec.get("product") or "—", rec["result"].get("dqi"), ", ".join(rec["result"].get("types", [])), ", ".join(rec["result"].get("independent", [])) or "无", format_premise_label(rec["premise_status"]), len(rec["premise_conflicts"])]
            for rec in st["epa"]["reviews"]
        ]
        lines.append("### EPA 过程评审质量（表 10）")
        lines.append(_md_table(["过程", "产品", "评审 DQI", "已审类型", "独立第三方类型", "前提状态", "前提冲突数"], epa_r_rows))

    lines.append("## 四、JRC ILCD 数据集质量评级（附录 A 式 3）")
    lines.extend(_cov_md("ilcd"))
    ilcd_rows = [
        [
            rec["id"],
            rec.get("product") or "—",
            fmt_num(rec["result"].get("dqr"), 4),
            fmt_num(rec["result"].get("weakest")),
            fmt_num(rec["result"].get("applicable")),
            rec["result"].get("band"),
            rec["result"].get("band_label", ""),
            format_premise_label(rec["premise_status"]),
            fmt_num(rec["conditional_result"]["result"]["dqr"], 4) if rec.get("conditional_result") else "—",
        ]
        for rec in st["ilcd"]["datasets"]
    ]
    lines.append(_md_table(["数据集", "产品", "ILCD DQR", "最弱项", "适用维数", "档位", "档义", "前提状态", "条件重算 DQR"], ilcd_rows))

    lines.append("## 五、ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）")
    lines.extend(_cov_md("ecoinvent"))
    eco_rows = []
    for rec in st["ecoinvent"]["exchanges"]:
        ped = rec["result"]["pedigree"]
        ln = rec["result"].get("lognormal") or {}
        cond = rec.get("conditional_result") or {}
        cond_ped = (cond.get("result") or {}).get("pedigree") or {}
        eco_rows.append(
            [
                rec["id"],
                rec.get("product") or "—",
                rec.get("database_version", ""),
                rec.get("exchange_type") or "—",
                fmt_num(ped.get("additional_variance"), 6),
                fmt_num(ln.get("log_variance"), 6) if ln else "—",
                "已传播" if rec["propagated"] else "未传播",
                format_premise_label(rec["premise_status"]),
                fmt_num(cond_ped.get("additional_variance"), 6) if cond_ped else "—",
            ]
        )
    lines.append(_md_table(["交换", "产品", "库版本", "交换类型", "附加方差", "总对数方差", "传播状态", "前提状态", "条件重算附加方差"], eco_rows))

    if st["premise_conflicts"]:
        lines.append("## 六、事实前提冲突清单（程序自动对账）")
        c_rows = [
            [c["family"], c.get("target", ""), c["field"], c["claimed"], c["verified"], c["reason"], ", ".join(c.get("refs", []))]
            for c in st["premise_conflicts"]
        ]
        lines.append(_md_table(["标准", "对象", "字段", "原卡声明", "核实事实", "冲突说明", "原件定位"], c_rows))
    return "\n".join(lines) + "\n"


def render_technical_md(bundle):
    base = bundle["baseline"]
    audit = bundle["audit"]
    scripts = bundle.get("scripts", {})

    lines = [
        f"# 从摇篮到坟墓全生命周期技术审计 · {bundle['intake'].get('company', '')}",
        "",
        "## 一、从摇篮到坟墓 6 阶段边界与技术审计发现",
        "### 六阶段核查覆盖总览",
    ]
    cov_rows = [[lbl, cnt, sev, st_lbl] for _, lbl, cnt, sev, st_lbl in stage_coverage_rows(audit.get("lifecycle_audit", []))]
    lines.append(_md_table(["生命周期阶段", "审计发现数", "最高严重度", "核查状态"], cov_rows))
    lines.append("### 审计发现明细")
    f_rows = [
        [
            f["id"],
            STAGE_LABELS.get(f.get("stage", "cross_stage"), f.get("stage", "")),
            ", ".join(f.get("products") or ([f["product"]] if f.get("product") else ["全企业"])),
            f.get("status", ""),
            f.get("severity", ""),
            f.get("summary", ""),
            f.get("limitation") or "—",
            ", ".join([*f.get("refs", []), *([f["recompute_ref"]] if f.get("recompute_ref") else [])]),
        ]
        for f in audit.get("lifecycle_audit", [])
    ]
    lines.append(_md_table(["编号", "生命周期阶段", "涉及产品", "状态", "严重度", "核查发现", "边界与影响", "证据定位"], f_rows))

    lines.append("## 二、原始凭证核实事实台账")
    fact_rows = [
        [f["id"], f.get("object") or f.get("target") or "—", f["fact_type"], f.get("summary", ""), ", ".join(f.get("refs", []))]
        for f in audit.get("facts", [])
    ]
    lines.append(_md_table(["事实编号", "对象", "来源性质", "核实事实", "原件定位"], fact_rows))

    if audit.get("calculations"):
        lines.append("## 三、物理守恒、联合约束与多产品稳健性复算")
        c_rows = [
            [cid, c["tool"], c["title"], ", ".join(c.get("products", [])) or "全企业", c["status"], format_calc_summary(c), c.get("basis", ""), ", ".join(c.get("refs", []))]
            for cid, c in sorted(audit["calculations"].items())
        ]
        lines.append(_md_table(["编号", "算子", "分析名称", "涉及产品", "状态", "关键数值结果", "物理/边界依据", "原件定位"], c_rows))

    if scripts:
        lines.append("## 四、评审侧独立验证脚本留档")
        sc_rows = [
            [sid, s["title"], s["script"], s["script_sha256"][:12], s["reproduce"], s["basis"], ", ".join(s.get("refs", []))]
            for sid, s in sorted(scripts.items())
        ]
        lines.append(_md_table(["脚本编号", "名称", "脚本文件", "SHA-256", "复现命令", "依据", "原件定位"], sc_rows))

    lines.append("## 五、原生矩阵独立复算与基线总账（Mx=f, g=Bx, h=Cg）")
    recomp_items, is_summary, total_rows = select_recomputation_summary(base)
    if is_summary:
        lines.append(
            f"> **摘要视图**：共独立复算 {len(base.get('models', {}))} 个原生模型、合计 {total_rows} 行指标面板。"
            f"下表展示各产品代表性基线算例的核心指标（{len(recomp_items)} 行）；全部 {total_rows} 行完整明细请见 [`tables/recomputation.csv`](tables/recomputation.csv)（已逐行通过 `verify` 核验）。\n"
        )
    m_rows = [
        [
            case,
            m["product"],
            m["stage"],
            ax_name,
            p["version"],
            fmt_num(p["net"], 6),
            p["unit"],
            fmt_num(p["positive"], 4),
            fmt_num(p["negative_magnitude"], 4),
            fmt_num(p.get("cancellation"), 4),
            f"{max_res:.2e}",
        ]
        for case, m, _, ax_name, p, max_res in recomp_items
    ]
    lines.append(_md_table(["算例", "产品", "边界阶段", "影响类别", "方法版本", "净值", "单位", "正贡献", "负信用", "抵消度", "最大残差"], m_rows))

    if base["products"]["undelivered"] or base["model_failures"] or base.get("excluded_models"):
        lines.append("### 交付缺口、失败与排除模型")
        gap_rows = []
        for p in base["products"]["undelivered"]:
            gap_rows.append(["未交付产品", p, "无计算模型"])
        for case, fm in base.get("model_failures", {}).items():
            gap_rows.append(["复算失败", f"{case} ({fm['product']})", fm["reason"]])
        for ex in base.get("excluded_models", []):
            gap_rows.append(["缺件排除", ", ".join(ex.get("products", [])), f"{ex.get('directory', '')}: {ex.get('reason', '')}"])
        lines.append(_md_table(["类型", "对象", "原因与明细"], gap_rows))

    decl_rows = []
    graph_rows = []
    for case, m in sorted(base.get("models", {}).items()):
        for ax, dv in sorted((m.get("declarations") or {}).items()):
            decl_rows.append(
                [case, m["product"], resolve_axis_name(ax, m["panels"].get(ax, {}).get("name")), fmt_num(dv.get("declared"), 6), fmt_num(dv.get("reconstructed"), 6), fmt_num(dv.get("residual"), 6), "匹配" if dv.get("matched") else "冲突", ", ".join(dv.get("unknown_ports", [])) or "—"]
            )
        gs = m.get("graph_summary", {})
        graph_rows.append(
            [case, m["product"], gs.get("processes", 0), gs.get("cutoffs", 0), gs.get("root_cutoffs", 0), len(gs.get("unreachable", [])), len(gs.get("link_conflicts", [])), len(gs.get("cycles", [])), fmt_num(gs.get("spectral_radius"), 4)]
        )
    if decl_rows:
        lines.append("### 声明值与复算对账")
        lines.append(_md_table(["算例", "产品", "类别", "声明值", "复算+调整", "残差", "状态", "未知截断端口"], decl_rows))

    if graph_rows:
        lines.append("### 模型图拓扑诊断")
        if len(graph_rows) <= 25:
            lines.append(_md_table(["算例", "产品", "过程数", "截断端口", "根截断", "不可达数", "连接冲突", "回路数", "谱半径"], graph_rows))
        else:
            max_p = max(r[2] for r in graph_rows)
            nz_root = sum(1 for r in graph_rows if r[4] > 0)
            nz_unreach = sum(1 for r in graph_rows if r[5] > 0)
            nz_link = sum(1 for r in graph_rows if r[6] > 0)
            nz_cyc = sum(1 for r in graph_rows if r[7] > 0)
            lines.append(
                f"> 全量 {len(graph_rows)} 个原生模型拓扑汇总：单模型最大过程数 {max_p}；含根截断模型 {nz_root} 个；不可达节点 {nz_unreach} 个；连接冲突 {nz_link} 个；回路 {nz_cyc} 个（完整逐模型图摘要见 `evidence/record.json`）。\n"
            )
            anom = [r for r in graph_rows if r[4] > 0 or r[5] > 0 or r[6] > 0 or r[7] > 0]
            if anom:
                lines.append(_md_table(["算例", "产品", "过程数", "截断端口", "根截断", "不可达数", "连接冲突", "回路数", "谱半径"], anom[:30]))

    if base.get("processes") or base.get("reference_conflicts") or base.get("formatting_duplicates") or base.get("process_failures"):
        lines.append("### TIDAS 过程清单与引用一致性")
        procs = base.get("processes", [])
        rcs = base.get("reference_conflicts", [])
        fdups = base.get("formatting_duplicates", [])
        ex_ch = sum(1 for c in rcs if c.get("change_scope") == "exchanges_changed")
        meta_ch = sum(1 for c in rcs if c.get("change_scope") == "metadata_changed")
        lines.append(
            f"> 共解析 TIDAS 过程 {len(procs)} 份（失败 {len(base.get('process_failures', []))} 份）；"
            f"语义引用冲突 {len(rcs)} 项（其中交换表变动 {ex_ch} 项、元数据变动 {meta_ch} 项）；"
            f"仅格式/换行冗余副本 {len(fdups)} 项（规范 JSON 一致，不阻断 L1）。\n"
        )
        if procs and len(procs) <= 30:
            p_rows = [[p["id"], p["name"], p.get("year") or "—", p.get("geography") or "—", p["exchanges"], p["source"]] for p in procs]
            lines.append(_md_table(["过程 UUID@版本", "名称", "基准年", "地域", "交换数", "来源别名"], p_rows))
        if rcs:
            priority_rcs = sorted(rcs, key=lambda c: (0 if c.get("change_scope") == "exchanges_changed" else 1, c["id"]))
            shown_rcs = priority_rcs[:30]
            rc_rows = [[c["kind"], c["id"], c.get("case") or ", ".join(c.get("sources", [])[:3]) or "—", c.get("change_scope") or c["reason"]] for c in shown_rcs]
            lines.append(_md_table(["对象类", "标识", "算例", "引用冲突类型"], rc_rows))
            if len(rcs) > len(shown_rcs):
                lines.append(f"_仅前 30 项高优先级冲突（交换变动优先），全部 {len(rcs)} 项明细见 `evidence/record.json`。_\n")
        if base.get("process_failures"):
            pf_rows = [[pf.get("source", "—"), pf.get("reason", "")] for pf in base["process_failures"]]
            lines.append(_md_table(["来源别名", "TIDAS 解析失败原因"], pf_rows))
    return "\n".join(lines) + "\n"


def render_decisions_md(bundle):
    dec = bundle.get("decisions")
    lines = [
        f"# 建模决策链与变更脉络 · {bundle['intake'].get('company', '')}",
        "",
    ]
    if not dec:
        lines.append("_本版未提交建模决策链记录。_")
        return "\n".join(lines) + "\n"
    if not dec.get("chains"):
        sc = dec.get("scope", {})
        lines.append(f"> **整理范围**：{sc.get('summary') or '已核准建模文档与工作历史'}  ")
        if sc.get("limitation"):
            lines.append(f"> **可见性限制**：{sc['limitation']}")
        lines.append("")
        lines.append("_本期核查范围内无建模决策变更链记录。_")
        return "\n".join(lines) + "\n"

    sc = dec.get("scope", {})
    lines.append(f"> **整理范围**：{sc.get('summary') or '已核准建模文档与工作历史'}  ")
    if sc.get("version_span") or sc.get("starting_point"):
        span_parts = [p for p in (sc.get("starting_point"), sc.get("version_span")) if p]
        lines.append(f"> **版本演进跨度**：{' · '.join(span_parts)}  ")
    hov = sc.get("history_overview") or {}
    if hov.get("timeline_order"):
        ts = hov.get("time_span") or {}
        ts_str = f"（{ts.get('earliest')} → {ts.get('latest')}）" if ts.get("earliest") or ts.get("latest") else ""
        lines.append(
            f"> **原始轨迹覆盖**：{' → '.join(hov['timeline_order'])}{ts_str} · 识别人类/用户介入事件 {hov.get('raw_human_events_count', 0)} 条  "
        )
    if sc.get("limitation"):
        lines.append(f"> **可见性限制**：{sc['limitation']}")
    lines.append("")

    # Compact summary table + detailed cards (also independently verified!)
    sum_rows = [
        [
            ch["id"],
            ch["topic"],
            ", ".join(ch["products"]) or "全企业",
            format_impl_label(ch["implementation"]),
            ch["implementation"].get("target") or "—",
            f"{fmt_num(ch['implementation'].get('before_value'))} → {fmt_num(ch['implementation'].get('after_value'))} {ch['implementation'].get('unit', '')}".strip()
            if (ch["implementation"].get("before_value") is not None or ch["implementation"].get("after_value") is not None)
            else "—",
            len(ch["refs"]),
        ]
        for ch in dec["chains"]
    ]
    lines.append(_md_table(["编号", "决策议题", "涉及产品", "落地状态", "落地目标", "前后数值变化", "引用数"], sum_rows))

    def _one_line(val):
        return " ".join(str(val or "").split())

    hi_rows = []
    for ch in dec["chains"]:
        for hi in ch.get("human_interventions", []):
            when = " / ".join(p for p in (hi.get("version"), hi.get("at")) if p) or "—"
            hi_rows.append(
                [
                    ch["id"],
                    when,
                    _one_line(hi.get("actor") or "用户/人工介入"),
                    _one_line(hi.get("intervention")),
                    _one_line(hi.get("response") or "—"),
                    format_human_landed_label(hi),
                    ", ".join(hi.get("refs") or []) or "—",
                ]
            )
    if hi_rows:
        lines.append("## 人工介入（Human-in-the-Loop）与最终落地核查总览")
        lines.append(_md_table(["决策编号", "版本/时间", "介入主体", "人工纠偏/补充内容", "建模响应", "最终落地状态", "追溯定位"], hi_rows))

    for ch in dec["chains"]:
        impl = ch["implementation"]
        lines.append(f"## {ch['id']} · {_one_line(ch['topic'])}")
        lines.append(f"- **涉及产品**：{', '.join(ch['products']) or '全企业'}")
        lines.append(f"- **当时背景与已知信息**：{_one_line(ch['context'])}")
        if ch.get("evolution"):
            evo_parts = []
            for step in ch["evolution"]:
                tag = " / ".join(p for p in (step.get("version"), step.get("at"), step.get("actor")) if p)
                r_txt = f" [{', '.join(step['refs'])}]" if step.get("refs") else ""
                evo_parts.append(f"{f'[{tag}] ' if tag else ''}{_one_line(step['summary'])}{r_txt}")
            lines.append(f"- **跨版本演进脉络**：{' → '.join(evo_parts)}")
        if ch.get("human_interventions"):
            hi_parts = []
            for hi in ch["human_interventions"]:
                when = " / ".join(p for p in (hi.get("version"), hi.get("at")) if p)
                r_txt = f" [{', '.join(hi['refs'])}]" if hi.get("refs") else ""
                resp = f"；响应：{_one_line(hi['response'])}" if hi.get("response") else ""
                hi_parts.append(
                    f"{_one_line(hi.get('actor') or '用户')}{f'（{when}）' if when else ''}：{_one_line(hi['intervention'])}{resp} → {format_human_landed_label(hi)}{r_txt}"
                )
            lines.append(f"- **人工介入（Human-in-the-Loop）**：{'；'.join(hi_parts)}")
        if ch["alternatives"]:
            alt_str = "；".join(f"{_one_line(a['option'])}（{a.get('disposition', 'rejected')}：{_one_line(a.get('reason'))}）" for a in ch["alternatives"])
            lines.append(f"- **备选与弃用方案**：{alt_str}")
        lines.append(f"- **最终决定**：{_one_line(ch['decision'])}")
        chg = ""
        if impl.get("before_value") is not None or impl.get("after_value") is not None:
            chg = f"（{fmt_num(impl.get('before_value'))} → {fmt_num(impl.get('after_value'))} {impl.get('unit') or ''}）"
        lines.append(
            f"- **实际落地状态**：`{format_impl_label(impl)}` · 目标 `{impl.get('target') or '—'}`{chg} {_one_line(impl.get('notes'))}"
        )
        lines.append(f"- **追溯定位**：{', '.join(ch['refs'])}")
        lines.append("")
    return "\n".join(lines) + "\n"
