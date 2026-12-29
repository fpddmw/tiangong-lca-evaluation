"""Publication-grade v7 3-book HTML report renderer with inline SVG charts and bidirectional evidence anchors."""

from collections import defaultdict
from html import escape
import re

from .. import EVALUATOR_VERSION
from ..baseline import resolve_axis_name
from ..standards_eval import ASPECTS_META, ASPECTS_ORDER
from .figures import (
    aspect_gaps_root_cause_chart,
    bar_chart,
    fmt_num,
    interval_chart,
    pef_dqr_comparison_chart,
)
from .locations import backlog_anchor, ev_anchor, is_evidence_ref, loc_anchor
from .tables import (
    COVERAGE_LABELS,
    STAGE_LABELS,
    build_aspect_gaps_breakdown,
    build_aspects_standards_rows,
    build_pef_chart_rows,
    format_aspect_status,
    format_background_db,
    format_calc_summary,
    format_claim_status,
    format_coverage_label,
    format_epa_conditional,
    format_human_landed_label,
    format_impact_share,
    format_impl_label,
    format_premise_label,
    format_root_cause,
    infer_decision_aspect,
    select_primary_chart_series,
    select_recomputation_summary,
    stage_coverage_rows,
    uncovered_pef_study_products,
)

_NORMATIVE_DEFAULT_ASPECT = {
    "ISO40": "I_significance",
    "CFP": "II_completeness",
    "GBCFP": "II_completeness",
    "FORMAT": "III_data_quality",
    "TIDAS": "IV_modelling",
    "EPD": "VI_enterprise_consistency",
    "REVIEW": "VI_enterprise_consistency",
}


def _shell(title, company, active, body, footer):
    nav_items = [
        ("index.html", "1. 研究结论与适用范围", "index"),
        ("aspects.html", "2. 六大方面标准审查", "aspects"),
        ("decisions.html", "3. 决策溯源与附件", "decisions"),
        ("evidence/locations.html", "原件定位", "loc"),
        ("evidence/replay.html", "历史回放", "rep"),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active else ""}">{label}</a>'
        for href, label, key in nav_items
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="topbar">
  <div class="brand">{escape(company)} · LCA 数据质量评测</div>
  <nav>{nav_html}</nav>
</header>
<main>
{body}
<footer class="footer">{footer}</footer>
</main>
</body>
</html>
"""


def _badge(code, text=None):
    cls = re.sub(r"[^A-Za-z0-9_-]", "", str(code or "unknown")) or "unknown"
    label = code if text is None else text
    return f'<span class="badge {cls}">{escape(str(label))}</span>'


def _ref_pills(refs, intake):
    out = []
    for r in refs or []:
        if is_evidence_ref(r, intake):
            out.append(f'<a class="ref-pill" href="evidence/locations.html#{loc_anchor(r)}">{escape(r)}</a>')
        else:
            out.append(f'<a class="ref-pill" href="evidence/replay.html#{ev_anchor(r)}">{escape(r)}</a>')
    return "".join(out) or "—"


def _table(headers, rows, *, num_cols=(), data_table=None):
    if not rows:
        return '<p class="muted">本节无记录。</p>'
    attr = f' data-table="{escape(data_table)}"' if data_table else ""
    ths = "".join(f'<th class="{"num" if i in num_cols else ""}">{escape(h)}</th>' for i, h in enumerate(headers))
    trs = []
    for r in rows:
        tds = "".join(f'<td class="{"num" if i in num_cols else ""}">{cell}</td>' for i, cell in enumerate(r))
        trs.append(f"<tr>{tds}</tr>")
    return f"<table{attr}><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def _prod_label(pid):
    return "全研究" if pid == "__study__" else (pid or "全研究")


def _aspect_short(aid):
    m = ASPECTS_META.get(aid)
    return f"{m['code']}. {m['title']}" if m else str(aid)


def _footer(bundle):
    meta = bundle["meta"]
    intake = bundle["intake"]
    eval_ver = bundle.get("evaluator_version") or EVALUATOR_VERSION
    return (
        f"研究代号 <span class='mono'>{escape(intake['id'])}</span> · "
        f"版次 <span class='mono'>{escape(meta['edition'])}</span> · "
        f"评测器 <span class='mono'>v{escape(eval_ver)}</span> · "
        f"交付指纹 <span class='mono'>{escape(intake['release_sha256'][:16])}…</span> · "
        f"独立复算客观技术评测，不构成第三方认证签发。"
    )


def render_index_html(bundle, *, table_names=()):
    """Book 1 · 研究结论与适用范围 (index.html)."""
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    dec = bundle.get("decisions")
    meta = bundle["meta"]
    st = audit["standards"]
    st_sum = st["summary"]
    profiles = audit["aspect_profiles"]
    backlog = audit["remediation_backlog"]
    claims = audit["declared_claims"]
    cdenom = audit["claims_denominator"]
    eval_ver = audit.get("evaluator_version") or intake.get("evaluator_version") or EVALUATOR_VERSION
    bs = base["summary"]

    ind_str = ", ".join(intake.get("indicators") or []) or "未声明"
    bg_str = format_background_db(intake.get("background_db"))

    meta_bar = f"""
    <div class="meta-bar">
      <span><strong>研究代号：</strong><span class="mono" data-meta="study_id">{escape(intake['id'])}</span></span>
      <span><strong>企业：</strong><span data-meta="company">{escape(intake.get('company', ''))}</span></span>
      <span><strong>分支：</strong><span class="mono" data-meta="branch">{escape(intake.get('branch', ''))}</span></span>
      <span><strong>生产版本：</strong><span class="mono" data-meta="production_version">{escape(intake.get('version', ''))}</span></span>
      <span><strong>评测器版本：</strong><span class="mono" data-meta="evaluator_version">{escape(eval_ver)}</span></span>
      <span><strong>系统边界：</strong><span data-meta="boundary">{escape(intake.get('boundary', 'cradle-to-grave'))}</span></span>
      <span><strong>指标体系：</strong><span data-meta="indicators">{escape(ind_str)}</span></span>
      <span><strong>背景库：</strong><span data-meta="background_db">{escape(bg_str)}</span></span>
      <span><strong>状态：</strong><span data-meta="status">{_badge("ok" if meta["status"] == "ready" else "warn", meta["status"])}</span></span>
    </div>"""

    banner_cls = "warn" if meta["status"] != "ready" else ""
    draft_reasons = []
    if cdenom.get("unanswered"):
        draft_reasons.append(f"尚有 {len(cdenom['unanswered'])} 项冻结自声明主张待核验（{', '.join(cdenom['unanswered'])}）")
    if st_sum.get("missing_families"):
        draft_reasons.append(f"尚有权威标准体系未提交评价或适用性说明（{', '.join(st_sum['missing_families'])}）")
    if all(p["status"] in ("not_evaluated", "not_applicable") for p in profiles.values()):
        draft_reasons.append("六大评价方面尚无实质审计发现、标准评价或复算记录")
    banner_txt = (
        "进展稿：" + "；".join(draft_reasons) + "。"
        if draft_reasons
        else "本报告是技术评测。各标准保留原有尺度，报告不构成第三方认证。"
    )

    n_eval_aspects = sum(1 for p in profiles.values() if p["status"] not in ("not_evaluated", "not_applicable"))
    abs_cnt = audit["summary"].get("aspects_by_status", {})
    dec_sum = (dec or {}).get("summary", {})
    dec_ver = dec_sum.get("verified_model_updates", 0)
    dec_unver = dec_sum.get("unverified_model_updates", 0)
    dec_hi = dec_sum.get("human_interventions", 0)
    dec_hi_ok = dec_sum.get("human_interventions_landed", 0)
    claims_sub = (
        f"冻结应答 {cdenom['answered']}/{cdenom['expected']} · 决策链 {dec_sum.get('chains', 0)}"
        + (f"（入矩阵 {dec_ver}）" if dec_sum.get("chains", 0) else "")
        + (f" · 待补证 {dec_unver}" if dec_unver else "")
        + (f" · 人工介入 {dec_hi}（已入矩阵 {dec_hi_ok}）" if dec_hi else "")
    )

    kpis = f"""
    <div class="meta-grid">
      <div class="kpi" data-kpi="models"><div class="label">预期产品 / 已复算模型</div><div class="value">{bs['expected_products']} / {bs['verified_models']}</div><div class="muted">未交付 {bs['undelivered_products']} · 失败 {bs['failed_models']} · 排除 {bs['excluded_models']}</div></div>
      <div class="kpi" data-kpi="aspects"><div class="label">六大方面实评态势</div><div class="value">{n_eval_aspects} / 6</div><div class="muted">冲突 {abs_cnt.get('conflict', 0)} · 缺口 {abs_cnt.get('gaps_found', 0)} · 条件 {abs_cnt.get('conditional', 0)} · 清晰 {abs_cnt.get('clear', 0)}</div></div>
      <div class="kpi" data-kpi="conflicts"><div class="label">标准前提冲突 / 规范冲突</div><div class="value">{st_sum['total_premise_conflicts']} / {st_sum['total_normative_conflicts']}</div><div class="muted">实质缺口与整改清单：{len(backlog)} 项</div></div>
      <div class="kpi" data-kpi="claims"><div class="label">交付声明核验</div><div class="value">{cdenom['total_claims']}</div><div class="muted">{escape(claims_sub)}</div></div>
    </div>"""

    # Show the auditor's own conclusions before the quality counters.
    insights = []
    ap_rows = []
    for aid in ASPECTS_ORDER:
        p = profiles[aid]
        if p.get("summary_text"):
            insights.append([
                escape(p["summary_text"]),
                f'<a href="aspects.html#aspect-{escape(aid)}">{escape(p["title"])}</a>',
            ])
        ap_rows.append(
            [
                f'<a href="aspects.html#aspect-{escape(aid)}" class="mono"><strong>{escape(p["code"])}</strong></a>',
                f'<a href="aspects.html#aspect-{escape(aid)}"><strong>{escape(p["title"])}</strong></a>',
                _badge(p["status"], format_aspect_status(p["status"])),
                escape(", ".join(p.get("applicable_standards") or []) or "—"),
                str(p["findings_count"]),
                str(len(p["open_gaps"])),
                f"{len(p['premise_conflicts'])} / {len(p['normative_conflicts'])} / {len(p['calc_conflicts'])}",
            ]
        )

    # Core Table 1: Product × 6-Aspect Authoritative Standards Profile
    as_rows = [
        [
            escape(_prod_label(r["product_id"])),
            f'<a href="aspects.html#aspect-{escape(r["aspect_id"])}">{escape(_aspect_short(r["aspect_id"]))}</a>',
            f'<strong>{escape(r["standard_code"])}</strong>',
            _badge(r["coverage_status"], format_coverage_label(r["coverage_status"])),
            f'<span class="mono">{escape(r["native_metric"] or "—")}</span>',
            escape(r["native_band_or_state"] or "—"),
            f'<span class="mono">{escape(r["conditional_metric"] or "—")}</span>',
            _badge("conflict" if r["premise_conflicts"] else "ok", str(r["premise_conflicts"])),
            _badge("conflict" if r["normative_conflicts"] else "ok", str(r["normative_conflicts"])),
            str(r["scope_caveats"]),
        ]
        for r in build_aspects_standards_rows(bundle)
    ]

    # Core Table 2: Substantive Gaps & Remediation Backlog
    bl_rows = []
    for item in backlog:
        sev = item["severity"]
        rc = item.get("root_cause") or "unspecified"
        anc = backlog_anchor(item["id"])
        bl_rows.append(
            [
                f'<span id="{anc}" class="mono">{escape(item["id"])}</span>',
                f'<a href="aspects.html#aspect-{escape(item["aspect_id"])}">{escape(_aspect_short(item["aspect_id"]))}</a>',
                escape(", ".join(item.get("standard_refs") or []) or "—"),
                escape(", ".join(item.get("products") or []) or "全企业"),
                _badge(sev, sev),
                escape(format_impact_share(item.get("impact_share_est"))),
                _badge(rc, format_root_cause(rc)),
                f"<span class='mono'>{escape(item.get('issue_type') or '')}</span><br>{escape(item.get('summary') or '')}",
                escape(item.get("remediation_action") or "—"),
                _ref_pills(item.get("refs"), intake),
            ]
        )

    # Core Table 3: Production-Declared Claims Verification
    cl_rows = []
    for cl in claims:
        cond_html_parts = []
        if cl.get("conditions"):
            cond_html_parts.append(f"<strong>成立条件：</strong>{escape(cl['conditions'])}")
        if cl.get("counterexample"):
            cond_html_parts.append(f"<strong>直接反证：</strong>{escape(cl['counterexample'])}")
        if cl.get("upgrade_condition"):
            cond_html_parts.append(f"<span class='muted'><strong>补证条件：</strong>{escape(cl['upgrade_condition'])}</span>")
        cond_html = "<br>".join(cond_html_parts) or "—"
        blockers_list = cl.get("blockers") or []
        blockers_html = (
            f"<strong>{len(blockers_list)} 项</strong><br><span class='muted'>{escape('；'.join(blockers_list))}</span>"
            if blockers_list
            else "0"
        )
        all_refs = [*( [cl["source_ref"]] if cl.get("source_ref") else [] ), *(cl.get("evidence_refs") or [])]
        cl_rows.append(
            [
                f'<span id="claim-{escape(cl["id"])}" class="mono">{escape(cl["id"])}</span>',
                escape(cl["claim_text"]),
                escape(", ".join(cl.get("products") or []) or "全企业"),
                escape(", ".join(_aspect_short(a) for a in cl.get("mapped_aspects") or [])),
                escape(", ".join(cl.get("mapped_standards") or []) or "—"),
                _badge(cl["status"], format_claim_status(cl["status"])),
                escape(cl.get("summary") or "—"),
                cond_html,
                blockers_html,
                _ref_pills(list(dict.fromkeys(all_refs)), intake),
            ]
        )
    for q in cdenom.get("unanswered_details", []):
        cl_rows.append(
            [
                f'<span id="claim-{escape(q["id"])}" class="mono">{escape(q["id"])}</span>',
                escape(q["claim_text"]),
                escape(", ".join(q.get("products") or []) or "全企业"),
                escape(", ".join(_aspect_short(a) for a in q.get("mapped_aspects") or []) or "—"),
                escape(", ".join(q.get("mapped_standards") or []) or "—"),
                _badge("unknown", "待核验"),
                "尚未提交核验结论",
                "—",
                "—",
                _ref_pills([q["source_ref"]] if q.get("source_ref") else [], intake),
            ]
        )

    if cl_rows:
        claims_block_html = _table(
            ["声明编号", "冻结声明原文", "涉及产品", "映射方面", "映射标准", "核验状态", "核验结论", "成立条件/反证", "阻断项", "来源与核验定位"],
            cl_rows,
            data_table="declared-claims",
        )
    else:
        claims_block_html = (
            '<div class="banner info" data-empty-claims="true">'
            "本版交付未附带额外的对外比较或合规自声明主张（<code>declared_claims</code> 为空）；"
            "质量画像以上方六大评价方面权威标准实评与实质缺口清单为准。</div>"
        )

    # Inline SVG figures (PEF DQR comparison, 6-aspect gaps/root-cause breakdown, model impact overview)
    pef_svg = pef_dqr_comparison_chart("PEF DQR 原卡 vs 事实对账条件重算对照", build_pef_chart_rows(st))
    gaps_svg = aspect_gaps_root_cause_chart("六大评价方面实质缺口与根因构成", build_aspect_gaps_breakdown(audit))
    chart_axis_name, chart_unit, chart_bars = select_primary_chart_series(base)
    recomp_svg = (
        bar_chart(f"各产品代表基线 {chart_axis_name} 净值复算总览", chart_bars, chart_unit)
        if chart_axis_name and chart_bars
        else ""
    )
    charts_section = ""
    if pef_svg or gaps_svg or recomp_svg:
        charts_section = (
            '<div class="card"><h2>可视化总览</h2>'
            f"{pef_svg}{gaps_svg}{recomp_svg}</div>"
        )

    csv_links = " · ".join(f'<a href="tables/{escape(t)}">{escape(t)}</a>' for t in sorted(table_names))
    backlog_html = (
        _table(
            ["编号", "评价方面", "关联标准", "涉及产品", "严重度", "影响占比", "根因分类", "缺口类型与摘要", "下一版补强动作", "证据定位"],
            bl_rows,
            num_cols=(5,),
            data_table="remediation-backlog",
        )
        if bl_rows
        else '<p class="muted">当前版本无未解决实质缺口或高严重度补强项。</p>'
    )

    body = f"""
    <div class="card">
      <h1>{escape(intake.get('title') or intake['id'])}</h1>
      <div class="banner {banner_cls}">{escape(banner_txt)}</div>
      <h2>这份研究能说明什么</h2>
      {_table(["审计综述", "查看依据"], insights, data_table="insights") if insights else '<p class="muted">尚无审计综述。已有的计算和发现见各方面正文。</p>'}
    </div>
    <div class="card">
      <h2>交付和审计情况</h2>
      {meta_bar}
      {kpis}
      {_table(["代号", "评价方面", "方面态势", "适用权威标准", "审计发现", "未决缺口", "前提/规范/计算冲突"], ap_rows, num_cols=(4, 5), data_table="aspect-profiles")}
    </div>
    <div class="card">
      <h2>核心表 1 · 产品 × 六大评价方面权威标准画像总表</h2>
      <p class="muted">逐产品与全研究维度直接呈现 Ⅰ–Ⅵ 方面各国际/国家标准原生结果与事实对账条件重算，绝不跨体系换分。</p>
      {_table(["产品/范围", "评价方面", "权威标准", "覆盖状态", "原标准指标", "原标准档位/状态", "条件重算指标", "前提冲突", "规范冲突", "范围限制"], as_rows, num_cols=(7, 8, 9), data_table="aspects-standards")}
    </div>
    {charts_section}
    <div class="card">
      <h2>核心表 2 · 实质缺口与下一版补强清单</h2>
      <div class="banner info">零豁免原则：全部实质缺口均按严重度与贡献占比排序并完整披露；无论根因归属前景取证缺口（foreground_evidence_gap）、前景建模误差（foreground_modeling_error）还是背景库缺口（background_db_gap），均不豁免阻断约束。已同步导出至 <a href="remediation_backlog.json"><strong>remediation_backlog.json</strong></a>。</div>
      {backlog_html}
    </div>
    <div class="card">
      <h2>核心表 3 · 交付声明逐条核验表</h2>
      <p class="muted">逐条核验生产侧冻结声明原文（Hard Invariant 2）：存在未消除 S3 缺陷、前提/规范/计算冲突、可翻转比较或仅限 scope_only 标准时，严禁判为 met。</p>
      {claims_block_html}
    </div>
    <div class="card">
      <h2>离线附件与标准化 CSV 底表</h2>
      <p><a href="report.md">report.md</a> · <a href="aspects.html">aspects.html</a> · <a href="aspects.md">aspects.md</a> · <a href="decisions.html">decisions.html</a> · <a href="decisions.md">decisions.md</a> · <a href="remediation_backlog.json">remediation_backlog.json</a> · <a href="evidence/locations.html">原件定位页</a> · <a href="evidence/replay.html">历史回放页</a></p>
      <p class="muted">标准化 CSV 底表：{csv_links}</p>
    </div>"""
    return _shell(intake.get("title") or intake["id"], intake.get("company", ""), "index", body, _footer(bundle))


def render_aspects_html(bundle):
    """Book 2 · 六大方面国际/国家标准审查正文 (aspects.html)."""
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    st = audit["standards"]
    cov = st.get("coverage", {})
    scripts = bundle.get("scripts", {})
    calcs = audit.get("calculations", {})

    def _cov_note(fam, label):
        c = cov.get(fam, {})
        cst = c.get("status", "evaluated")
        if cst == "evaluated":
            return ""
        cls = "warn" if cst in ("insufficient_evidence", "missing") else "info"
        lbl = COVERAGE_LABELS.get(cst, cst)
        basis = c.get("basis") or ("本版未提交该标准体系的评价记录或适用性说明。" if cst == "missing" else "")
        pills = _ref_pills(c.get("refs"), intake) if c.get("refs") else ""
        return f'<div class="banner {cls}"><strong>{escape(label)} 覆盖状态：{escape(lbl)}</strong> — {escape(basis)}' + (f" {pills}" if pills else "") + "</div>"

    def _normative_block(aid):
        n_rows = []
        for s in st.get("normative", []):
            app_badge = _badge("ok" if s["applicable"] else "inapplicable", "适用" if s["applicable"] else "不适用")
            auth_pills = _ref_pills(s.get("authorized_text_refs"), intake) if s.get("authorized_text_refs") else ""
            if not s.get("clauses"):
                if _NORMATIVE_DEFAULT_ASPECT.get(s["code"], "II_completeness") == aid:
                    n_rows.append(
                        [
                            f"<strong>{escape(s['code'])}</strong> {app_badge}<br><span class='muted'>{escape(s['edition'])}</span>",
                            _badge(s["depth"], s["depth"]),
                            "— · 适用性说明",
                            _badge("inapplicable" if not s["applicable"] else "unknown", "inapplicable" if not s["applicable"] else "unknown"),
                            escape(s.get("applicability_basis") or "—"),
                            auth_pills or "—",
                        ]
                    )
                continue
            for cl in s["clauses"]:
                if cl.get("aspect_id") != aid:
                    continue
                all_refs = [*cl.get("refs", []), *s.get("authorized_text_refs", [])]
                n_rows.append(
                    [
                        f"<strong>{escape(s['code'])}</strong> {app_badge}<br><span class='muted'>{escape(s['edition'])}</span>",
                        _badge(s["depth"], s["depth"]),
                        f"<span class='mono'>{escape(cl.get('clause') or '')}</span><br>{escape(cl.get('topic') or '')}",
                        _badge(cl["state"], cl["state"]),
                        escape(cl.get("basis") or "") + (f"<br><span class='muted'>{escape(cl.get('caveat') or '')}</span>" if cl.get("caveat") else ""),
                        _ref_pills(all_refs, intake),
                    ]
                )
        if not n_rows:
            return ""
        return (
            f"<h3>规范与国家标准条款核查（方面 {escape(ASPECTS_META[aid]['code'])}）</h3>"
            + _table(["标准与版本", "核查深度", "条款与主题", "状态", "核查依据与限制", "定位"], n_rows, data_table=f"normative-{aid}")
        )

    toc_links = "".join(
        f'<a href="#aspect-{escape(aid)}">{escape(ASPECTS_META[aid]["code"])}. {escape(ASPECTS_META[aid]["title"])}</a>'
        for aid in ASPECTS_ORDER
    )
    cards = [
        '<div class="card">'
        "<h1>六大方面国际/国家标准审查正文</h1>"
        '<p class="muted">每一评价方面一体化汇聚权威标准实评、原卡与事实对账条件重算、确定性物理/矩阵复算、核实事实及审计发现。各标准保持独立原始口径，绝不跨体系换分。</p>'
        f'<div class="aspect-toc">{toc_links}</div>'
        "</div>"
    ]

    for aid in ASPECTS_ORDER:
        meta = ASPECTS_META[aid]
        prof = audit["aspect_profiles"][aid]
        a_findings = audit["aspects"][aid].get("findings", [])
        a_calcs = [(cid, calcs[cid]) for cid in sorted(calcs) if calcs[cid].get("aspect") == aid]

        sec_parts = [
            f'<h2>{escape(meta["code"])}. {escape(meta["title"])} '
            f'<span class="mono muted">({escape(aid)})</span> '
            f'{_badge(prof["status"], format_aspect_status(prof["status"]))}</h2>',
            f'<p class="muted"><strong>适用权威标准：</strong>{escape(", ".join(prof.get("applicable_standards") or []) or "—")} · '
            f'<strong>审计发现：</strong>{prof["findings_count"]} 项（未决缺口 {len(prof["open_gaps"])} 项） · '
            f'<strong>前提/规范/计算冲突：</strong>{len(prof["premise_conflicts"])} / {len(prof["normative_conflicts"])} / {len(prof["calc_conflicts"])}</p>',
        ]
        if prof.get("summary_text"):
            sec_parts.append(f"<p><strong>审查综述：</strong>{escape(prof['summary_text'])}</p>")
        if prof.get("basis") and prof.get("basis") != prof.get("summary_text"):
            sec_parts.append(f"<p class='muted'><strong>适用性依据：</strong>{escape(prof['basis'])}</p>")

        # Aspect-specific standard + technical baseline tables
        if aid == "I_significance":
            if st["pef"]["hotspots"]:
                hs_rows = [
                    [
                        escape(h["id"]),
                        escape(h.get("product") or "—"),
                        escape(str(h["result"].get("version", ""))),
                        _badge(h["result"].get("state", "unknown"), h["result"].get("state", "unknown")),
                        escape(", ".join(h["result"].get("categories", {}).get("selected", []))),
                        _ref_pills(h.get("refs"), intake),
                    ]
                    for h in st["pef"]["hotspots"]
                ]
                sec_parts.append("<h3>PEF §6.3 热点识别</h3>" + _table(["编号", "产品", "EF 版本", "状态", "入选重要类别", "定位"], hs_rows, data_table="pef-hotspots"))

            nb = _normative_block(aid)
            if nb:
                sec_parts.append(nb)

            recomp_items, is_summary, total_rows = select_recomputation_summary(base)
            m_rows = [
                [
                    f"<span class='mono'>{escape(case)}</span>",
                    escape(m["product"]),
                    escape(m["stage"]),
                    escape(f"{ax_name} ({p['version']})"),
                    fmt_num(p["net"], 6),
                    escape(p["unit"]),
                    fmt_num(p["positive"], 4),
                    fmt_num(p["negative_magnitude"], 4),
                    fmt_num(p.get("cancellation"), 4),
                    f"<span class='mono'>{max_res:.2e}</span>",
                ]
                for case, m, _, ax_name, p, max_res in recomp_items
            ]
            recomp_note = (
                f'<div class="banner info">摘要视图：全量独立复算共 {len(base.get("models", {}))} 个模型、{total_rows} 行指标面板。'
                f'下表展示代表性算例（{len(recomp_items)} 行）；完整明细见 <a href="tables/recomputation.csv"><strong>tables/recomputation.csv</strong></a>。</div>'
                if is_summary
                else ""
            )
            chart_axis_name, chart_unit, chart_bars = select_primary_chart_series(base)
            bar_html = bar_chart(f"各产品代表基线 {chart_axis_name} 净值对照", chart_bars, chart_unit) if chart_axis_name and chart_bars else ""
            sec_parts.append(
                "<h3>原生矩阵独立复算总账（Mx=f, g=Bx, h=Cg）</h3>"
                + recomp_note
                + _table(["算例", "产品", "阶段边界", "影响类别与版本", "净值", "单位", "正贡献", "负信用", "抵消度", "最大残差"], m_rows, num_cols=(4, 6, 7, 8), data_table="recomputation")
                + bar_html
            )

        elif aid == "II_completeness":
            sec_parts.append(_cov_note("normative", "ISO / GB/T / GHG / 国内指引"))
            if st["pef"]["cutoffs"]:
                co_rows = []
                for c in st["pef"]["cutoffs"]:
                    for dom in ("process_and_flows", "process"):
                        for ax, v in (c["result"].get(dom) or {}).items():
                            co_rows.append(
                                [
                                    escape(c["id"]),
                                    escape(c.get("product") or "—"),
                                    escape(dom),
                                    escape(ax),
                                    _badge(v.get("state", "unknown"), v.get("state", "unknown")),
                                    f"[{fmt_num(v.get('lo'), 4)}, {fmt_num(v.get('hi'), 4)}]" if v.get("lo") is not None else "—",
                                    _ref_pills(c.get("refs"), intake),
                                ]
                            )
                sec_parts.append("<h3>PEF §4.6.4 双分母 3% 截断核查</h3>" + _table(["编号", "产品", "口径", "分项", "状态", "排除占比区间", "定位"], co_rows, data_table="pef-cutoffs"))

            if st["epa"]["processes"]:
                epa_p_rows = [
                    [
                        escape(rec["id"]),
                        escape(rec.get("product") or "—"),
                        fmt_num(rec["result"].get("score"), 4),
                        escape(fmt_num(rec["result"].get("dqi")) if rec["result"].get("dqi") is not None else "边界复核"),
                        _badge(rec["result"].get("state", "unknown"), rec["result"].get("state", "unknown")),
                        _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                        str(len(rec["premise_conflicts"])),
                        _ref_pills(rec.get("refs"), intake),
                    ]
                    for rec in st["epa"]["processes"]
                ]
                sec_parts.append("<h3>US EPA 过程预期流型完整性（表 12）</h3>" + _table(["过程", "产品", "加权得分 (%)", "完整性 DQI", "状态", "前提状态", "冲突数", "定位"], epa_p_rows, num_cols=(2, 6), data_table="epa-processes"))

            nb = _normative_block(aid)
            if nb:
                sec_parts.append(nb)

            gap_rows = []
            for p in base["products"].get("undelivered", []):
                gap_rows.append([_badge("undelivered", "未交付产品"), escape(p), "无交付计算模型"])
            for case, fm in sorted(base.get("model_failures", {}).items()):
                gap_rows.append([_badge("failed", "复算失败"), escape(f"{case} ({fm['product']})"), escape(fm["reason"])])
            for ex in base.get("excluded_models", []):
                gap_rows.append([_badge("warn", "缺件排除"), escape(", ".join(ex.get("products", []))), escape(f"{ex.get('directory', '')}: {ex.get('reason', '')}")])
            if gap_rows:
                sec_parts.append("<h3>交付缺口、失败与排除模型</h3>" + _table(["类型", "对象", "原因与明细"], gap_rows, data_table="delivery-gaps"))

            decl_rows = []
            graph_rows = []
            for case, m in sorted(base.get("models", {}).items()):
                for ax, dv in sorted((m.get("declarations") or {}).items()):
                    decl_rows.append(
                        [
                            f'<span id="decl-{escape(case)}-{escape(ax)}" class="mono">{escape(case)}</span>',
                            escape(m["product"]),
                            escape(resolve_axis_name(ax, m["panels"].get(ax, {}).get("name"))),
                            fmt_num(dv.get("declared"), 6),
                            fmt_num(dv.get("reconstructed"), 6),
                            fmt_num(dv.get("residual"), 6),
                            _badge("ok" if dv.get("matched") else "conflict", "匹配" if dv.get("matched") else "冲突"),
                            escape(", ".join(dv.get("unknown_ports", [])) or "—"),
                            _ref_pills([dv["source"]] if dv.get("source") else [], intake),
                        ]
                    )
                gs = m.get("graph_summary", {})
                graph_rows.append(
                    [
                        f"<span class='mono'>{escape(case)}</span>",
                        escape(m["product"]),
                        str(gs.get("processes", 0)),
                        str(gs.get("cutoffs", 0)),
                        str(gs.get("root_cutoffs", 0)),
                        str(len(gs.get("unreachable", []))),
                        str(len(gs.get("link_conflicts", []))),
                        str(len(gs.get("cycles", []))),
                        fmt_num(gs.get("spectral_radius"), 4),
                    ]
                )
            if decl_rows:
                sec_parts.append("<h3>声明值与独立复算对账</h3>" + _table(["算例", "产品", "类别", "声明值", "复算+调整", "残差", "状态", "未知截断端口", "定位"], decl_rows, num_cols=(3, 4, 5), data_table="declarations"))
            if graph_rows:
                if len(graph_rows) <= 25:
                    sec_parts.append("<h3>模型图拓扑诊断（截断与可达性）</h3>" + _table(["算例", "产品", "过程数", "截断端口", "根截断", "不可达", "连接冲突", "回路", "谱半径"], graph_rows, num_cols=(2, 3, 4, 5, 6, 7, 8), data_table="graph-topology"))
                else:
                    max_p = max(int(r[2]) for r in graph_rows)
                    nz_root = sum(1 for r in graph_rows if int(r[4]) > 0)
                    nz_unreach = sum(1 for r in graph_rows if int(r[5]) > 0)
                    nz_link = sum(1 for r in graph_rows if int(r[6]) > 0)
                    nz_cyc = sum(1 for r in graph_rows if int(r[7]) > 0)
                    sec_parts.append(
                        f"<h3>模型图拓扑诊断（截断与可达性）</h3>"
                        f"<p class='muted'>全量 {len(graph_rows)} 个原生模型拓扑汇总：最大过程数 {max_p}；含根截断 {nz_root} 个；不可达 {nz_unreach} 个；连接冲突 {nz_link} 个；回路 {nz_cyc} 个。</p>"
                    )

            stage_cov_rows = [
                [
                    escape(lbl),
                    str(cnt),
                    _badge("bad" if sev == "S3" else "warn" if sev == "S2" else "SU" if sev == "SU" else "ok" if sev != "—" else "unverified", sev),
                    _badge("ok" if st_lbl == "已核查" else "unverified", st_lbl),
                ]
                for _, lbl, cnt, sev, st_lbl in stage_coverage_rows(audit.get("findings", []))
            ]
            sec_parts.append("<h3>生命周期六阶段核查覆盖总览</h3>" + _table(["生命周期阶段", "审计发现数", "最高严重度", "核查状态"], stage_cov_rows, num_cols=(1,), data_table="stage-coverage"))

        elif aid == "III_data_quality":
            sec_parts.append(_cov_note("pef", "EU PEF / PEFCR / EF"))
            if st["pef"].get("dnm"):
                dnm_rows = [[escape(pid), escape(v["route"]), escape(v["procedure"]), fmt_num(v["limit"])] for pid, v in sorted(st["pef"]["dnm"]["processes"].items())]
                sec_parts.append("<h3>EU PEF 数据需求矩阵 (DNM)</h3>" + _table(["过程", "DNM 情形", "要求路径", "DQR 上限"], dnm_rows, num_cols=(3,), data_table="pef-dnm"))

            uncov_pef = uncovered_pef_study_products(base, st)
            if st["pef"]["study"] or uncov_pef:
                pef_s_rows = []
                for rec in st["pef"]["study"]:
                    r = rec["result"]
                    cav_txt = "；".join(c["summary"] for c in rec["scope_caveats"])
                    scope_desc = escape(rec.get("modeled_scope") or rec.get("basis", ""))
                    if cav_txt:
                        scope_desc += f"<br><span class='muted'><strong>缺口限制：</strong>{escape(cav_txt)}</span>"
                    cond_dqr = (rec.get("conditional_result") or {}).get("result", {}).get("dqr")
                    pef_s_rows.append(
                        [
                            escape(rec["id"]),
                            escape(rec.get("product") or "—"),
                            fmt_num(r.get("dqr"), 5),
                            f"{escape(fmt_num(r.get('band')))} · {escape(r.get('band_label', '—'))}",
                            _badge("ok" if rec["unconditional_eligible"] else "warn", "是" if rec["unconditional_eligible"] else "否（受限）"),
                            str(len(rec["scope_caveats"])),
                            str(len(rec["premise_conflicts"])),
                            fmt_num(cond_dqr, 5) if cond_dqr is not None else "—",
                            scope_desc,
                            _ref_pills(rec.get("refs"), intake),
                        ]
                    )
                for p, is_undeliv in uncov_pef:
                    pef_s_rows.append(
                        [
                            "—",
                            escape(p),
                            "—",
                            _badge("undelivered" if is_undeliv else "unverified", "未交付" if is_undeliv else "未评价"),
                            _badge("unknown", "否（未交付）" if is_undeliv else "否（未评价）"),
                            "—",
                            "—",
                            "—",
                            escape("该产品未交付计算模型，无 PEF 研究级评分" if is_undeliv else "本版未提交该产品的 PEF 研究级 DQR 评价"),
                            "—",
                        ]
                    )
                sec_parts.append(
                    "<h3>EU PEF 研究级 DQR</h3>"
                    + _table(["研究/产品", "产品", "研究 DQR", "档号与档义", "无条件适用", "范围缺口", "前提冲突", "条件重算 DQR", "范围限制与说明", "定位"], pef_s_rows, num_cols=(2, 5, 6, 7), data_table="pef-study")
                )

            if st["pef"]["datasets"]:
                pef_d_rows = []
                for rec in st["pef"]["datasets"]:
                    r = rec["result"]
                    dims = r.get("dimensions", {})
                    cond = rec.get("conditional_result")
                    exceeded = r.get("item_limits_exceeded") or []
                    state_txt = escape(str(r.get("state", "—"))) + (f"<br><span class='muted'>超限: {escape(', '.join(exceeded))}</span>" if exceeded else "")
                    pef_d_rows.append(
                        [
                            escape(rec["id"]),
                            escape(rec.get("product") or "—"),
                            escape(f"{rec.get('path', '')} / DNM {r.get('route', '')}"),
                            fmt_num(r.get("dqr"), 5),
                            escape(r.get("band_label", "—")),
                            state_txt,
                            escape(f"TeR={fmt_num(dims.get('TeR'), 2)} TiR={fmt_num(dims.get('TiR'), 2)} GeR={fmt_num(dims.get('GeR'), 2)} P={fmt_num(dims.get('P'), 2)}") if dims else "—",
                            _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                            fmt_num(cond["result"].get("dqr"), 5) if cond else "—",
                            _ref_pills(rec.get("refs"), intake),
                        ]
                    )
                sec_parts.append("<h3>EU PEF 数据集级 DQR</h3>" + _table(["数据集", "产品", "路径 / DNM", "DQR", "档义", "限值状态", "四维明细", "前提状态", "条件重算 DQR", "定位"], pef_d_rows, num_cols=(3, 8), data_table="pef-datasets"))

            pef_svg = pef_dqr_comparison_chart("PEF DQR 原卡与条件重算对照", build_pef_chart_rows(st))
            if pef_svg:
                sec_parts.append(pef_svg)

            sec_parts.append(_cov_note("epa", "US EPA DQI"))
            if st["epa"]["flows"]:
                epa_f_rows = [
                    [
                        escape(rec["id"]),
                        escape(rec.get("product") or "—"),
                        f"<span class='mono'>{escape(rec.get('target') or '—')}</span>",
                        escape(str(rec["card_input"].get("source", "—"))),
                        escape(fmt_num(rec["result"].get("reliability"))),
                        escape(fmt_num(rec["result"].get("temporal"))),
                        escape(fmt_num(rec["result"].get("geographic"))),
                        escape(fmt_num(rec["result"].get("technological"))),
                        escape(fmt_num(rec["result"].get("collection"))),
                        _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                        str(len(rec["premise_conflicts"])),
                        f"<strong>{escape(format_epa_conditional(rec))}</strong>",
                        _ref_pills(rec.get("refs"), intake),
                    ]
                    for rec in st["epa"]["flows"]
                ]
                sec_parts.append("<h3>US EPA 流级五维 DQI 与前提重算</h3>" + _table(["流编号", "产品", "目标端口", "原卡来源", "R", "TiR", "GeR", "TeR", "采集", "前提状态", "冲突数", "条件重算变化", "定位"], epa_f_rows, num_cols=(4, 5, 6, 7, 8, 10), data_table="epa-flows"))

            if st["epa"]["reviews"]:
                epa_r_rows = [
                    [
                        escape(rec["id"]),
                        escape(rec.get("product") or "—"),
                        escape(fmt_num(rec["result"].get("dqi"))),
                        escape(", ".join(rec["result"].get("types", []))),
                        escape(", ".join(rec["result"].get("independent", [])) or "无"),
                        _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                        str(len(rec["premise_conflicts"])),
                        _ref_pills(rec.get("refs"), intake),
                    ]
                    for rec in st["epa"]["reviews"]
                ]
                sec_parts.append("<h3>US EPA 过程评审质量（表 10）</h3>" + _table(["过程", "产品", "评审 DQI", "已审类型", "独立第三方类型", "前提状态", "冲突数", "定位"], epa_r_rows, num_cols=(2, 6), data_table="epa-reviews"))

            sec_parts.append(_cov_note("ilcd", "JRC ILCD DQR"))
            if st["ilcd"]["datasets"]:
                ilcd_rows = [
                    [
                        escape(rec["id"]),
                        escape(rec.get("product") or "—"),
                        fmt_num(rec["result"].get("dqr"), 4),
                        escape(fmt_num(rec["result"].get("weakest"))),
                        escape(fmt_num(rec["result"].get("applicable"))),
                        escape(f"{rec['result'].get('band')} ({rec['result'].get('band_label', '')})"),
                        _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                        fmt_num(rec["conditional_result"]["result"]["dqr"], 4) if rec.get("conditional_result") else "—",
                        _ref_pills(rec.get("refs"), intake),
                    ]
                    for rec in st["ilcd"]["datasets"]
                ]
                sec_parts.append("<h3>JRC ILCD 数据集评级（附录 A 式 3）</h3>" + _table(["数据集", "产品", "ILCD DQR", "最弱项", "适用维数", "档位与档义", "前提状态", "条件重算 DQR", "定位"], ilcd_rows, num_cols=(2, 3, 4, 7), data_table="ilcd-datasets"))

            nb = _normative_block(aid)
            if nb:
                sec_parts.append(nb)

            fact_rows = [
                [
                    f'<span id="fact-{escape(f["id"])}" class="mono">{escape(f["id"])}</span>',
                    f"<span class='mono'>{escape(str(f.get('object') or f.get('target') or '—'))}</span>",
                    _badge("warn" if f["fact_type"] in ("missing", "unknown", "industry_proxy") else "ok", f["fact_type"]),
                    escape(f.get("evidence_level_claimed") or "—"),
                    _badge(f.get("root_cause") or "unspecified", format_root_cause(f.get("root_cause"))),
                    escape(f.get("summary") or ""),
                    _ref_pills(f.get("refs"), intake),
                ]
                for f in audit.get("facts", [])
            ]
            sec_parts.append("<h3>核实原始凭证事实台账</h3>" + _table(["事实编号", "对象", "来源性质", "证据层级", "根因分类", "核实事实", "原件定位"], fact_rows, data_table="facts"))

        elif aid == "IV_modelling":
            if st["pef"]["cff"]:
                cff_rows = [
                    [
                        escape(c["id"]),
                        escape(c.get("product") or "—"),
                        fmt_num(c["result"].get("material"), 4),
                        fmt_num(c["result"].get("energy"), 4),
                        fmt_num(c["result"].get("disposal"), 4),
                        fmt_num(c["result"].get("total"), 4),
                        escape(c["result"].get("unit", "")),
                        _ref_pills(c.get("refs"), intake),
                    ]
                    for c in st["pef"]["cff"]
                ]
                sec_parts.append("<h3>EU PEF 循环足迹公式 (CFF)</h3>" + _table(["编号", "产品", "材料项", "能量回收项", "处置项", "合计", "单位", "定位"], cff_rows, num_cols=(2, 3, 4, 5), data_table="pef-cff"))

            nb = _normative_block(aid)
            if nb:
                sec_parts.append(nb)

            procs = base.get("processes", [])
            rcs = base.get("reference_conflicts", [])
            fdups = base.get("formatting_duplicates", [])
            pfails = base.get("process_failures", [])
            if procs or rcs or fdups or pfails:
                ex_ch = sum(1 for c in rcs if c.get("change_scope") == "exchanges_changed")
                meta_ch = sum(1 for c in rcs if c.get("change_scope") == "metadata_changed")
                sec_parts.append(
                    f"<h3>TIDAS 过程清单与引用一致性</h3>"
                    f"<p class='muted'>共解析 TIDAS 过程 {len(procs)} 份（失败 {len(pfails)} 份）；"
                    f"语义引用冲突 {len(rcs)} 项（交换变动 {ex_ch} 项、元数据变动 {meta_ch} 项）；"
                    f"仅格式/换行冗余副本 {len(fdups)} 项（规范 JSON 一致，不构成语义冲突）。</p>"
                )
                if procs and len(procs) <= 30:
                    tidas_rows = [
                        [f"<span class='mono'>{escape(p['id'])}</span>", escape(p["name"]), escape(str(p.get("year") or "—")), escape(str(p.get("geography") or "—")), str(p["exchanges"]), escape(p["source"])]
                        for p in procs
                    ]
                    sec_parts.append(_table(["过程 UUID@版本", "名称", "基准年", "地域", "交换数", "来源别名"], tidas_rows, num_cols=(4,), data_table="tidas-processes"))
                if rcs:
                    priority_rcs = sorted(rcs, key=lambda c: (0 if c.get("change_scope") == "exchanges_changed" else 1, c["id"]))
                    rc_tbl = [
                        [
                            escape(c["kind"]),
                            f"<span class='mono'>{escape(c['id'])}</span>",
                            escape(str(c.get("case") or ", ".join(c.get("sources", [])[:3]) or "—")),
                            _badge("conflict", c.get("change_scope") or c["reason"]),
                        ]
                        for c in priority_rcs[:30]
                    ]
                    sec_parts.append(_table(["对象类", "标识", "算例", "引用冲突类型"], rc_tbl, data_table="tidas-conflicts"))
                if pfails:
                    pf_tbl = [[_badge("failed", "解析失败"), f"<span class='mono'>{escape(pf.get('source', '—'))}</span>", escape(pf.get("reason", ""))] for pf in pfails]
                    sec_parts.append(_table(["状态", "来源别名", "TIDAS 解析失败原因"], pf_tbl, data_table="tidas-failures"))

        elif aid == "V_uncertainty":
            sec_parts.append(_cov_note("ecoinvent", "ecoinvent v3 Pedigree"))
            if st["ecoinvent"]["exchanges"]:
                eco_rows = []
                for rec in st["ecoinvent"]["exchanges"]:
                    ped = rec["result"]["pedigree"]
                    ln = rec["result"].get("lognormal") or {}
                    cond = rec.get("conditional_result") or {}
                    cond_ped = (cond.get("result") or {}).get("pedigree") or {}
                    eco_rows.append(
                        [
                            escape(rec["id"]),
                            escape(rec.get("product") or "—"),
                            escape(rec.get("database_version", "")),
                            escape(rec.get("exchange_type") or "—"),
                            fmt_num(ped.get("additional_variance"), 6),
                            fmt_num(ln.get("log_variance"), 6) if ln else "—",
                            _badge("ok" if rec["propagated"] else "warn", "已传播" if rec["propagated"] else "未传播"),
                            _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                            fmt_num(cond_ped.get("additional_variance"), 6) if cond_ped else "—",
                            _ref_pills(rec.get("refs"), intake),
                        ]
                    )
                sec_parts.append("<h3>ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）</h3>" + _table(["交换", "产品", "库版本", "交换类型", "附加方差", "总对数方差", "传播状态", "前提状态", "条件重算附加方差", "定位"], eco_rows, num_cols=(4, 5, 8), data_table="ecoinvent-exchanges"))

            nb = _normative_block(aid)
            if nb:
                sec_parts.append(nb)

        elif aid == "VI_enterprise_consistency":
            nb = _normative_block(aid)
            if nb:
                sec_parts.append(nb)

        # Embedded deterministic calculations mapped to this aspect
        if a_calcs:
            iv_by_unit = defaultdict(list)
            c_rows = []
            for cid, c in a_calcs:
                res = c.get("result") or {}
                if c["tool"] == "bounds" and isinstance(res.get("layers"), dict):
                    u = c.get("unit") or res.get("unit") or f"目标量 ({cid})"
                    for layer_name in ("H", "HE", "HES"):
                        lv = res["layers"].get(layer_name)
                        if isinstance(lv, dict) and lv.get("status") == "bounded":
                            iv_by_unit[u].append((f"{cid} ({layer_name})", lv["lo"], lv["hi"]))
                elif c["tool"] == "scenarios" and res.get("lo") is not None and res.get("hi") is not None:
                    u = res.get("unit") or f"差值 ({cid})"
                    iv_by_unit[u].append((f"{cid} (情景)", res["lo"], res["hi"]))
                c_rows.append(
                    [
                        f'<span id="calc-{escape(cid)}" class="mono">{escape(cid)}</span>',
                        escape(f"{c['tool']} · {c['title']}"),
                        escape(", ".join(c.get("products", [])) or "全企业"),
                        _badge("ok" if c["status"] == "computed" else "failed", c["status"]),
                        escape(format_calc_summary(c)),
                        escape(c.get("basis") or ""),
                        _ref_pills(c.get("refs"), intake),
                    ]
                )
            iv_html = "\n".join(interval_chart("联合约束与多情景区间", rows, u) for u, rows in iv_by_unit.items())
            sec_parts.append(
                f"<h3>确定性复算算子（方面 {escape(meta['code'])}）</h3>"
                + _table(["编号", "算子", "涉及产品", "状态", "关键数值结果", "物理与边界依据", "原件定位"], c_rows, data_table=f"calcs-{aid}")
                + iv_html
            )

        # Aspect findings table
        if a_findings:
            f_rows = []
            for f in a_findings:
                sev = f.get("severity", "S1")
                rc = f.get("root_cause") or "unspecified"
                all_refs = [*f.get("refs", []), *([f["recompute_ref"]] if f.get("recompute_ref") else [])]
                detail = escape(f.get("summary") or "")
                for label, field in (("局限", "limitation"), ("下一步", "remediation_action")):
                    if f.get(field):
                        detail += f'<br> <span class="muted"><strong>{label}</strong> {escape(f[field])}</span>'
                f_rows.append(
                    [
                        f'<span id="finding-{escape(f["id"])}" class="mono">{escape(f["id"])}</span>',
                        escape(STAGE_LABELS.get(f.get("stage", "cross_stage"), f.get("stage", ""))),
                        escape(", ".join(f.get("products") or []) or "全企业"),
                        escape(", ".join(f.get("standard_refs") or []) or "—"),
                        _badge(f.get("status", "unknown"), f.get("status", "unknown")),
                        _badge(sev, sev),
                        escape(format_impact_share(f.get("impact_share_est"))),
                        _badge(rc, format_root_cause(rc)),
                        detail,
                        _ref_pills(all_refs, intake),
                    ]
                )
            sec_parts.append(
                f"<h3>审计发现与缺口明细（方面 {escape(meta['code'])}）</h3>"
                + _table(["编号", "生命周期阶段", "产品", "关联标准", "状态", "严重度", "影响占比", "根因分类", "核查发现与补强动作", "证据定位"], f_rows, num_cols=(6,), data_table=f"findings-{aid}")
            )
        else:
            sec_parts.append(f"<h3>审计发现与缺口明细（方面 {escape(meta['code'])}）</h3><p class='muted'>本方面无审计发现记录。</p>")

        cards.append(f'<div class="card aspect-card" id="aspect-{escape(aid)}" data-aspect="{escape(aid)}">' + "\n".join(sec_parts) + "</div>")

    # Appendix A: Consolidated Premise Conflicts
    if st.get("premise_conflicts"):
        conf_rows = [
            [
                _badge("conflict", c["family"]),
                escape(_aspect_short(c.get("aspect_id", "III_data_quality"))),
                f"<span class='mono'>{escape(str(c.get('target', '')))}</span>",
                escape(str(c["field"])),
                escape(str(c["claimed"])),
                escape(str(c["verified"])),
                _badge(c.get("root_cause") or "unspecified", format_root_cause(c.get("root_cause"))),
                escape(c["reason"]),
                _ref_pills(c.get("refs"), intake),
            ]
            for c in st["premise_conflicts"]
        ]
        cards.append(
            '<div class="card" id="std-conflicts">'
            "<h2>附录 A · 事实前提冲突自动对账总表（Hard Invariant 1）</h2>"
            + _table(["标准", "评价方面", "对象", "字段", "原卡声明", "核实事实", "根因分类", "冲突说明", "原件定位"], conf_rows, data_table="premise-conflicts")
            + "</div>"
        )

    # Appendix B: Registered Independent Verification Scripts
    if scripts:
        sc_rows = [
            [
                f'<span id="script-{escape(sid)}" class="mono">{escape(sid)}</span>',
                escape(s["title"]),
                f"<span class='mono'>{escape(s['script'])}</span>",
                f"<span class='mono'>{escape(s['script_sha256'][:12])}…</span>",
                f"<span class='mono'>{escape(s['reproduce'])}</span>",
                escape(s["basis"]),
                _ref_pills(s.get("refs"), intake),
            ]
            for sid, s in sorted(scripts.items())
        ]
        cards.append(
            '<div class="card" id="appendix-scripts">'
            "<h2>附录 B · 评审侧独立验证脚本留档</h2>"
            + _table(["脚本编号", "名称", "脚本文件", "SHA-256", "复现命令", "依据", "原件定位"], sc_rows, data_table="scripts")
            + "</div>"
        )

    return _shell("六大方面国际/国家标准审查正文", intake.get("company", ""), "aspects", "\n".join(cards), _footer(bundle))


def render_decisions_html(bundle, *, table_names=()):
    """Book 3 · 决策溯源与离线附件 (decisions.html)."""
    intake = bundle["intake"]
    dec = bundle.get("decisions")

    csv_links = " · ".join(f'<a href="tables/{escape(t)}">{escape(t)}</a>' for t in sorted(table_names))
    attachments_card = (
        '<div class="card" id="offline-attachments">'
        "<h2>离线附件与机器可读导出</h2>"
        '<p><a href="remediation_backlog.json"><strong>remediation_backlog.json</strong></a>（下一版补强清单） · '
        '<a href="evidence/record.json">evidence/record.json</a>（封存底稿） · '
        '<a href="manifest.json">manifest.json</a>（SHA-256 清单） · '
        '<a href="evidence/locations.html">原件定位索引</a> · '
        '<a href="evidence/replay.html">历史回放页</a></p>'
        f'<p class="muted">标准化分析 CSV：{csv_links}</p>'
        "</div>"
    )

    if not dec:
        body = (
            '<div class="card"><h1>决策溯源与离线附件</h1><p class="muted">本版未提交建模决策链记录。</p></div>'
            + attachments_card
        )
        return _shell("决策溯源与离线附件", intake.get("company", ""), "decisions", body, _footer(bundle))
    if not dec.get("chains"):
        sc = dec.get("scope", {})
        scope_line = (
            f"<p class='muted'>整理范围：{escape(sc.get('summary') or '已核准建模文档与历史记录')}"
            + (f" · 可见限制：{escape(sc['limitation'])}" if sc.get("limitation") else "")
            + "</p>"
        )
        body = (
            f'<div class="card"><h1>决策溯源与离线附件</h1>{scope_line}<p class="muted">本期核查范围内无建模决策变更链记录。</p></div>'
            + attachments_card
        )
        return _shell("决策溯源与离线附件", intake.get("company", ""), "decisions", body, _footer(bundle))

    sc = dec.get("scope", {})
    sum_rows = [
        [
            f'<a href="#chain-{escape(ch["id"])}" class="mono">{escape(ch["id"])}</a>',
            escape(ch["topic"]),
            escape(_aspect_short(infer_decision_aspect(ch))),
            escape(", ".join(ch["products"]) or "全企业"),
            _badge(
                "warn" if (ch["implementation"]["status"] == "model_updated" and ch["implementation"].get("execution_verified") is False) else ch["implementation"]["status"],
                format_impl_label(ch["implementation"]),
            ),
            f"<span class='mono'>{escape(ch['implementation'].get('target') or '—')}</span>",
            escape(
                f"{fmt_num(ch['implementation'].get('before_value'))} → {fmt_num(ch['implementation'].get('after_value'))} {ch['implementation'].get('unit', '')}".strip()
                if (ch["implementation"].get("before_value") is not None or ch["implementation"].get("after_value") is not None)
                else "—"
            ),
            str(len(ch["refs"])),
        ]
        for ch in dec["chains"]
    ]
    warn_banner = ""
    if dec.get("summary", {}).get("unverified_model_updates"):
        warn_banner = (
            f'<div class="banner warn">提示：有 {dec["summary"]["unverified_model_updates"]} 条声明“已进入模型求解”的决策链缺少模型/执行证据，请结合下方引用审慎核查。</div>'
        )
    span_html = ""
    if sc.get("version_span") or sc.get("starting_point"):
        span_txt = " · ".join(p for p in (sc.get("starting_point"), sc.get("version_span")) if p)
        span_html += f"<p class='muted'><strong>版本演进跨度：</strong>{escape(span_txt)}</p>"
    hov = sc.get("history_overview") or {}
    if hov.get("timeline_order"):
        ts = hov.get("time_span") or {}
        ts_str = f"（{ts.get('earliest')} → {ts.get('latest')}）" if ts.get("earliest") or ts.get("latest") else ""
        span_html += (
            f"<p class='muted'><strong>原始轨迹覆盖：</strong><span class='mono'>{escape(' → '.join(hov['timeline_order']))}</span>"
            f"{escape(ts_str)} · 识别人类/用户介入事件 <strong>{hov.get('raw_human_events_count', 0)}</strong> 条</p>"
        )

    hi_rows = []
    for ch in dec["chains"]:
        for hi in ch.get("human_interventions", []):
            when = " / ".join(p for p in (hi.get("version"), hi.get("at")) if p) or "—"
            land_cls = (
                "warn"
                if (hi.get("landed") == "model_updated" and hi.get("execution_verified") is False)
                else (hi.get("landed") or "unconfirmed")
            )
            hi_rows.append(
                [
                    f'<a href="#chain-{escape(ch["id"])}" class="mono">{escape(ch["id"])}</a>',
                    escape(when),
                    escape(hi.get("actor") or "用户/人工介入"),
                    escape(hi.get("intervention") or ""),
                    escape(hi.get("response") or "—"),
                    _badge(land_cls, format_human_landed_label(hi)),
                    _ref_pills(hi.get("refs"), intake),
                ]
            )

    cards = [
        '<div class="card">'
        "<h1>决策溯源与离线附件</h1>"
        f"{warn_banner}"
        f"<p class='muted'>整理范围：{escape(sc.get('summary') or '已核准建模文档与历史记录')}"
        + (f" · 可见限制：{escape(sc['limitation'])}" if sc.get("limitation") else "")
        + "</p>"
        + span_html
        + _table(["编号", "决策议题", "关联方面", "产品", "落地状态", "目标", "前后数值变化", "引用数"], sum_rows, num_cols=(7,), data_table="decisions")
        + "</div>"
    ]
    if hi_rows:
        cards.append(
            '<div class="card" id="human-interventions">'
            "<h2>人工介入（Human-in-the-Loop）与最终落地核查总览</h2>"
            + _table(
                ["决策编号", "版本/时间", "介入主体", "人工纠偏/补充内容", "建模响应", "最终落地状态", "追溯定位"],
                hi_rows,
                data_table="human-interventions",
            )
            + "</div>"
        )
    for ch in dec["chains"]:
        impl = ch["implementation"]
        alts_html = "".join(
            f"<li><strong>{escape(a['option'])}</strong>（{escape(a.get('disposition', 'rejected'))}）：{escape(a.get('reason', ''))}</li>"
            for a in ch["alternatives"]
        )
        evo_html = ""
        if ch.get("evolution"):
            evo_lis = "".join(
                f"<li><span class='mono'>{escape(' / '.join(p for p in (s.get('version'), s.get('at'), s.get('actor')) if p) or '节点')}</span>："
                f"{escape(s['summary'])} {_ref_pills(s.get('refs'), intake) if s.get('refs') else ''}</li>"
                for s in ch["evolution"]
            )
            evo_html = f"<div style='margin-top:10px'><strong>跨版本演进脉络（从最早起点起）</strong><ol data-chain-field=\"{escape(ch['id'])}:evolution\">{evo_lis}</ol></div>"
        hi_html = ""
        if ch.get("human_interventions"):
            hi_lis = []
            for hi in ch["human_interventions"]:
                when = " / ".join(p for p in (hi.get("version"), hi.get("at")) if p)
                land_cls = (
                    "warn"
                    if (hi.get("landed") == "model_updated" and hi.get("execution_verified") is False)
                    else (hi.get("landed") or "unconfirmed")
                )
                resp_s = f"<br><span class='muted'>响应：{escape(hi['response'])}</span>" if hi.get("response") else ""
                note_s = f"<br><span class='muted'>核查备注：{escape(hi['notes'])}</span>" if hi.get("notes") else ""
                hi_lis.append(
                    f"<li><strong>{escape(hi.get('actor') or '用户/人工介入')}</strong>"
                    f"{f'（{escape(when)}）' if when else ''}：{escape(hi['intervention'])} "
                    f"{_badge(land_cls, format_human_landed_label(hi))}{resp_s}{note_s}"
                    f"{' ' + _ref_pills(hi.get('refs'), intake) if hi.get('refs') else ''}</li>"
                )
            hi_html = f"<div style='margin-top:10px'><strong>人工介入（Human-in-the-Loop）</strong><ul data-chain-field=\"{escape(ch['id'])}:human\">{''.join(hi_lis)}</ul></div>"
        chg = ""
        if impl.get("before_value") is not None or impl.get("after_value") is not None:
            chg = f" &nbsp;<strong>{fmt_num(impl.get('before_value'))} → {fmt_num(impl.get('after_value'))} {escape(impl.get('unit') or '')}</strong>"
        notes_html = f'<p class="muted"><strong>落地备注：</strong>{escape(impl["notes"])}</p>' if impl.get("notes") else ""
        impl_badge_cls = "warn" if (impl["status"] == "model_updated" and impl.get("execution_verified") is False) else impl["status"]
        cards.append(
            f'<div class="chain-card" id="chain-{escape(ch["id"])}" data-chain="{escape(ch["id"])}">'
            f'<h3><span class="mono">{escape(ch["id"])}</span> · {escape(ch["topic"])} '
            f'{_badge(impl_badge_cls, format_impl_label(impl))}</h3>'
            f'<p class="muted">关联方面：{escape(_aspect_short(infer_decision_aspect(ch)))} · 涉及产品：{escape(", ".join(ch["products"]) or "全企业")} · 落地目标：<span class="mono">{escape(impl.get("target") or "—")}</span>{chg}</p>'
            f'{notes_html}'
            f'<div class="chain-grid">'
            f'<div><strong>当时背景与已知信息</strong><p data-chain-field="{escape(ch["id"])}:context">{escape(ch["context"])}</p></div>'
            f'<div><strong>最终决定</strong><p data-chain-field="{escape(ch["id"])}:decision">{escape(ch["decision"])}</p></div>'
            f'<div><strong>备选与弃用方案</strong>{"<ul>" + alts_html + "</ul>" if alts_html else "<p class=\"muted\">无显式备选记录</p>"}</div>'
            f'</div>'
            f'{evo_html}'
            f'{hi_html}'
            f'<p><strong>追溯定位：</strong>{_ref_pills(ch["refs"], intake)}</p>'
            f'</div>'
        )
    cards.append(attachments_card)
    return _shell("决策溯源与离线附件", intake.get("company", ""), "decisions", "\n".join(cards), _footer(bundle))
