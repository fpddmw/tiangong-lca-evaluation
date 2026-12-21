"""Publication-grade 4-book HTML report renderer with inline SVG charts and bidirectional evidence anchors."""

from collections import defaultdict
from html import escape
import re

from ..baseline import resolve_axis_name
from .figures import bar_chart, dqr_chart, fmt_num, interval_chart
from .locations import ev_anchor, is_evidence_ref, loc_anchor
from .markdown import (
    COVERAGE_LABELS,
    LEVEL_LABELS,
    STAGE_LABELS,
    format_calc_summary,
    format_epa_conditional,
    format_human_landed_label,
    format_impl_label,
    format_premise_label,
    select_primary_chart_series,
    select_recomputation_summary,
    stage_coverage_rows,
    uncovered_pef_study_products,
)


def _shell(title, company, active, body, footer):
    nav_items = [
        ("index.html", "1. 执行摘要与用途结论", "index"),
        ("standards.html", "2. 国际与国家标准对标", "standards"),
        ("technical.html", "3. 全生命周期技术审计", "technical"),
        ("decisions.html", "4. 建模决策链", "decisions"),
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
  <div class="brand">{escape(company)} · 从摇篮到坟墓 LCA 数据质量评测报告</div>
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


def _footer(bundle):
    meta = bundle["meta"]
    intake = bundle["intake"]
    return (
        f"研究代号 <span class='mono'>{escape(intake['id'])}</span> · "
        f"版次 <span class='mono'>{escape(meta['edition'])}</span> · "
        f"交付指纹 <span class='mono'>{escape(intake['release_sha256'][:16])}…</span> · "
        f"独立复算客观技术评测，不构成第三方认证签发。"
    )


def render_index_html(bundle, *, table_names=()):
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    dec = bundle.get("decisions")
    meta = bundle["meta"]
    st_sum = audit["standards"]["summary"]

    banner_cls = "warn" if meta["status"] != "ready" else ""
    draft_reasons = []
    if audit["denominator"]["unanswered"]:
        draft_reasons.append(f"尚有 {len(audit['denominator']['unanswered'])} 项冻结原命题待裁决（{', '.join(audit['denominator']['unanswered'])}）")
    if st_sum.get("missing_families"):
        draft_reasons.append(f"尚有标准体系未提交评价或适用性说明（{', '.join(st_sum['missing_families'])}）")
    banner_txt = (
        "进展稿：" + "；".join(draft_reasons) + "。"
        if draft_reasons
        else "独立技术评测已覆盖全部冻结原命题、交付分母与五类权威标准。本报告仅作客观科学质量评价，不替代第三方正式认证。"
    )

    dec_ver = (dec or {}).get("summary", {}).get("verified_model_updates", 0)
    dec_unver = (dec or {}).get("summary", {}).get("unverified_model_updates", 0)
    dec_hi = (dec or {}).get("summary", {}).get("human_interventions", 0)
    dec_hi_ok = (dec or {}).get("summary", {}).get("human_interventions_landed", 0)
    dec_sub = (
        f"附模型/执行引用 {dec_ver} · 仅改文稿 {(dec or {}).get('summary', {}).get('document_only', 0)}"
        + (f" · 待补证 {dec_unver}" if dec_unver else "")
        + (f" · 人工介入 {dec_hi}（已入矩阵 {dec_hi_ok}）" if dec_hi else "")
    )
    kpis = f"""
    <div class="meta-grid">
      <div class="kpi" data-kpi="models"><div class="label">预期产品 / 已复算模型</div><div class="value">{base['summary']['expected_products']} / {base['summary']['verified_models']}</div><div class="muted">未交付 {base['summary']['undelivered_products']} · 失败 {base['summary']['failed_models']}</div></div>
      <div class="kpi" data-kpi="questions"><div class="label">冻结原命题作答</div><div class="value">{audit['denominator']['answered']} / {audit['denominator']['expected']}</div><div class="muted">状态：{escape(meta['status'])}</div></div>
      <div class="kpi" data-kpi="conflicts"><div class="label">标准事实前提冲突</div><div class="value">{st_sum['total_premise_conflicts']}</div><div class="muted">规范条款冲突：{st_sum['total_normative_conflicts']}</div></div>
      <div class="kpi" data-kpi="decisions"><div class="label">建模决策链</div><div class="value">{(dec or {}).get('summary', {}).get('chains', 0)}</div><div class="muted">{dec_sub}</div></div>
    </div>"""

    v_rows = []
    for v in audit["verdicts"]:
        alt = v.get("scoped_alternative")
        alt_html = (
            f"{_badge(alt['level'], LEVEL_LABELS.get(alt['level'], alt['level']))} "
            f"<span class='muted'>（{escape(alt['scope'])}）</span> {escape(alt['summary'])}"
            + (f"<br>{_ref_pills(alt.get('evidence_refs'), intake)}" if alt.get("evidence_refs") else "")
            if alt
            else "—"
        )
        v_rows.append(
            [
                f'<span id="verdict-{escape(v["id"])}" class="mono">{escape(v["id"])}</span>',
                escape(", ".join(v["products"])),
                f"<strong>{escape(v['use'])}</strong><br>{escape(v['original_question'])}",
                _badge(v["level"], LEVEL_LABELS.get(v["level"], v["level"])),
                escape(v.get("summary") or ""),
                escape(v.get("conditions") or v.get("limitations") or "—")
                + (f"<br><span class='muted'><strong>反证：</strong>{escape(v.get('counterexample') or '')}</span>" if v.get("counterexample") else ""),
                alt_html,
                escape(v.get("upgrade_condition") or "—"),
                _ref_pills(v["evidence_refs"], intake),
            ]
        )
    for q in audit["denominator"].get("unanswered_details", []):
        v_rows.append(
            [
                f'<span class="mono">{escape(q["id"])}</span>',
                escape(", ".join(q["products"])),
                f"<strong>{escape(q['use'])}</strong><br>{escape(q['question'])}",
                _badge("unknown", "待作答"),
                "尚未提交裁决",
                "—",
                "—",
                "—",
                "—",
            ]
        )

    cov = audit["standards"].get("coverage", {})
    s_rows = [
        [
            '<a href="standards.html#std-pef"><strong>EU PEF / PEFCR / EF</strong></a>',
            str(st_sum["pef"]["study"]),
            str(st_sum["pef"]["datasets"]),
            _badge("conflict" if st_sum["pef"]["premise_conflicts"] else "ok", str(st_sum["pef"]["premise_conflicts"])),
            f"{COVERAGE_LABELS.get(cov.get('pef', {}).get('status', 'evaluated'), '—')} · 无条件适用研究 {st_sum['pef']['unconditional_studies']}/{st_sum['pef']['study']}",
        ],
        [
            '<a href="standards.html#std-epa"><strong>US EPA DQI</strong></a>',
            str(st_sum["epa"]["processes"]),
            str(st_sum["epa"]["flows"]),
            _badge("conflict" if st_sum["epa"]["premise_conflicts"] else "ok", str(st_sum["epa"]["premise_conflicts"])),
            f"{COVERAGE_LABELS.get(cov.get('epa', {}).get('status', 'evaluated'), '—')} · 过程表 10 评审 {st_sum['epa']['reviews']} 项",
        ],
        [
            '<a href="standards.html#std-ilcd"><strong>JRC ILCD DQR</strong></a>',
            str(st_sum["ilcd"]["datasets"]),
            "—",
            _badge("conflict" if st_sum["ilcd"]["premise_conflicts"] else "ok", str(st_sum["ilcd"]["premise_conflicts"])),
            f"{COVERAGE_LABELS.get(cov.get('ilcd', {}).get('status', 'evaluated'), '—')} · 数据集六维加权评级",
        ],
        [
            '<a href="standards.html#std-ecoinvent"><strong>ecoinvent v3 Pedigree</strong></a>',
            "—",
            str(st_sum["ecoinvent"]["exchanges"]),
            _badge("conflict" if st_sum["ecoinvent"]["premise_conflicts"] else "ok", str(st_sum["ecoinvent"]["premise_conflicts"])),
            f"{COVERAGE_LABELS.get(cov.get('ecoinvent', {}).get('status', 'evaluated'), '—')} · 未接入全模型传播 {st_sum['ecoinvent']['unpropagated']} 项",
        ],
        [
            '<a href="standards.html#std-normative"><strong>ISO / GB/T / GHG / 国内指引</strong></a>',
            str(st_sum["normative"]["standards"]),
            str(st_sum["normative"]["clauses"]),
            _badge("conflict" if st_sum["normative"]["conflicts"] else "ok", str(st_sum["normative"]["conflicts"])),
            f"{COVERAGE_LABELS.get(cov.get('normative', {}).get('status', 'evaluated'), '—')} · 仅范围核查 {st_sum['normative']['scope_only']} 项（缺正文不宣称合规）",
        ],
    ]

    pef_chart_rows = [
        (rec["id"], rec["result"].get("dqr"), not rec["unconditional_eligible"])
        for rec in audit["standards"]["pef"]["study"]
    ]
    chart_html = dqr_chart("各产品研究级 PEF DQR 总览", pef_chart_rows) if pef_chart_rows else ""

    csv_links = " · ".join(f'<a href="tables/{escape(t)}">{escape(t)}</a>' for t in sorted(table_names))

    body = f"""
    <div class="card">
      <h1>{escape(intake.get('title') or intake['id'])}</h1>
      <p class="muted">系统边界：{escape(intake.get('boundary', 'cradle-to-grave'))} · 报告期：{escape(intake.get('period') or '见原件')} · 数据来源模式：{escape(intake.get('source_mode', ''))} · 已隔离生产自评/草稿：{base['summary']['deferred']} 份</p>
      <div class="banner {banner_cls}">{escape(banner_txt)}</div>
      {kpis}
    </div>
    <div class="card">
      <h2>产品 × 用途适用性裁决矩阵</h2>
      <p class="muted">原命题冻结保留，较弱限定结论单列且不覆盖原题等级；存在未解决 S3 缺口、事实前提冲突或跨零比较区间时硬性禁止 L1。</p>
      {_table(["编号", "产品", "用途与冻结原命题", "适用等级", "核心判断", "条件、限制与反证", "较弱限定结论", "改判所需补证", "证据定位"], v_rows, data_table="use-matrix")}
    </div>
    <div class="card">
      <h2>五类国际与国家标准对标总览</h2>
      {_table(["标准体系", "研究/过程/标准", "数据集/流/条款", "冲突数", "关键说明"], s_rows, num_cols=(1, 2), data_table="standards-summary")}
      {chart_html}
    </div>
    <div class="card">
      <h2>离线附件与可复核底表</h2>
      <p><a href="report.md">report.md</a> · <a href="standards.md">standards.md</a> · <a href="technical.md">technical.md</a> · <a href="decisions.md">decisions.md</a> · <a href="evidence/locations.html">原件定位页</a> · <a href="evidence/replay.html">历史回放页</a></p>
      <p class="muted">CSV 明细底表：{csv_links}</p>
    </div>"""
    return _shell(intake.get("title") or intake["id"], intake.get("company", ""), "index", body, _footer(bundle))


def render_standards_html(bundle):
    st = bundle["audit"]["standards"]
    intake = bundle["intake"]

    # 1. Normative
    n_rows = []
    for s in st["normative"]:
        auth_pills = _ref_pills(s.get("authorized_text_refs"), intake) if s.get("authorized_text_refs") else ""
        app_badge = _badge("ok" if s["applicable"] else "inapplicable", "适用" if s["applicable"] else "不适用")
        if not s["clauses"]:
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

    # 2. PEF (DNM + Study + Datasets + Hotspots + Cutoffs + CFF)
    dnm_html = ""
    if st["pef"].get("dnm"):
        dnm_rows = [[escape(pid), escape(v["route"]), escape(v["procedure"]), fmt_num(v["limit"])] for pid, v in sorted(st["pef"]["dnm"]["processes"].items())]
        dnm_html = "<h3>PEF 数据需求矩阵 (DNM)</h3>" + _table(["过程", "DNM 情形", "要求路径", "DQR 上限"], dnm_rows, num_cols=(3,), data_table="pef-dnm")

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
    for p, is_undeliv in uncovered_pef_study_products(bundle["baseline"], st):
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
                escape(f"TeR={fmt_num(dims.get('TeR'),2)} TiR={fmt_num(dims.get('TiR'),2)} GeR={fmt_num(dims.get('GeR'),2)} P={fmt_num(dims.get('P'),2)}") if dims else "—",
                _badge(rec["premise_status"], format_premise_label(rec["premise_status"])),
                fmt_num(cond["result"].get("dqr"), 5) if cond else "—",
                _ref_pills(rec.get("refs"), intake),
            ]
        )

    pef_extra_html = ""
    if st["pef"]["hotspots"]:
        hs_rows = [
            [escape(h["id"]), escape(h.get("product") or "—"), escape(str(h["result"].get("version", ""))), _badge(h["result"].get("state", "unknown"), h["result"].get("state", "unknown")), escape(", ".join(h["result"].get("categories", {}).get("selected", []))), _ref_pills(h.get("refs"), intake)]
            for h in st["pef"]["hotspots"]
        ]
        pef_extra_html += "<h3>PEF §6.3 热点识别</h3>" + _table(["编号", "产品", "EF 版本", "状态", "入选重要类别", "定位"], hs_rows, data_table="pef-hotspots")
    if st["pef"]["cutoffs"]:
        co_rows = []
        for c in st["pef"]["cutoffs"]:
            for dom in ("process_and_flows", "process"):
                for ax, v in (c["result"].get(dom) or {}).items():
                    co_rows.append(
                        [escape(c["id"]), escape(c.get("product") or "—"), escape(dom), escape(ax), _badge(v.get("state", "unknown"), v.get("state", "unknown")), f"[{fmt_num(v.get('lo'),4)}, {fmt_num(v.get('hi'),4)}]" if v.get("lo") is not None else "—", _ref_pills(c.get("refs"), intake)]
                    )
        pef_extra_html += "<h3>PEF §4.6.4 双分母 3% 截断核查</h3>" + _table(["编号", "产品", "口径", "分项", "状态", "排除占比区间", "定位"], co_rows, data_table="pef-cutoffs")
    if st["pef"]["cff"]:
        cff_rows = [
            [escape(c["id"]), escape(c.get("product") or "—"), fmt_num(c["result"].get("material"), 4), fmt_num(c["result"].get("energy"), 4), fmt_num(c["result"].get("disposal"), 4), fmt_num(c["result"].get("total"), 4), escape(c["result"].get("unit", "")), _ref_pills(c.get("refs"), intake)]
            for c in st["pef"]["cff"]
        ]
        pef_extra_html += "<h3>PEF 循环足迹公式 (CFF)</h3>" + _table(["编号", "产品", "材料项", "能量回收项", "处置项", "合计", "单位", "定位"], cff_rows, num_cols=(2, 3, 4, 5), data_table="pef-cff")

    # 3. EPA (Flows + Processes + Table 10 Reviews)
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
    epa_r_html = ""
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
        epa_r_html = "<h3>过程评审质量（表 10）</h3>" + _table(["过程", "产品", "评审 DQI", "已审类型", "独立第三方类型", "前提状态", "冲突数", "定位"], epa_r_rows, num_cols=(2, 6), data_table="epa-reviews")

    # 4. ILCD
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

    # 5. ecoinvent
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

    # 6. Premise conflicts
    conf_rows = [
        [
            _badge("conflict", c["family"]),
            f"<span class='mono'>{escape(str(c.get('target', '')))}</span>",
            escape(str(c["field"])),
            escape(str(c["claimed"])),
            escape(str(c["verified"])),
            escape(c["reason"]),
            _ref_pills(c.get("refs"), intake),
        ]
        for c in st["premise_conflicts"]
    ]

    cov = st.get("coverage", {})

    def _cov_note(fam):
        c = cov.get(fam, {})
        cst = c.get("status", "evaluated")
        if cst == "evaluated":
            return ""
        cls = "warn" if cst in ("insufficient_evidence", "missing") else "info"
        lbl = COVERAGE_LABELS.get(cst, cst)
        basis = c.get("basis") or ("本版未提交该标准体系的评价记录或适用性说明。" if cst == "missing" else "")
        pills = _ref_pills(c.get("refs"), intake) if c.get("refs") else ""
        return f'<div class="banner {cls}"><strong>覆盖状态：{escape(lbl)}</strong> — {escape(basis)}' + (f" {pills}" if pills else "") + "</div>"

    body = f"""
    <div class="card">
      <h1>国际与国家标准对标专章</h1>
      <p class="muted">五类标准严格保持原始公式、版本、阈值与分母独立呈现，不跨体系换分或合成总分。事实前提冲突由程序自动对账并输出条件重算结果。</p>
    </div>
    <div class="card" id="std-normative">
      <h2>1. 基础标准、国家标准与声明规范（ISO / GB/T / GHG / 国内指引 / TIDAS）</h2>
      {_cov_note("normative")}
      {_table(["标准与版本", "核查深度", "条款与主题", "状态", "核查依据与限制", "定位"], n_rows, data_table="normative-clauses")}
    </div>
    <div class="card" id="std-pef">
      <h2>2. EU PEF / PEFCR / EF 数据质量评级（Annex I 表 22–25）</h2>
      {_cov_note("pef")}
      {dnm_html}
      <h3>研究级 DQR</h3>
      {_table(["研究/产品", "产品", "研究 DQR", "档号与档义", "无条件适用", "范围缺口", "前提冲突", "条件重算 DQR", "范围限制与说明", "定位"], pef_s_rows, num_cols=(2, 5, 6, 7), data_table="pef-study")}
      <h3>数据集级 DQR</h3>
      {_table(["数据集", "产品", "路径 / DNM", "DQR", "档义", "限值状态", "四维明细", "前提状态", "条件重算 DQR", "定位"], pef_d_rows, num_cols=(3, 8), data_table="pef-datasets")}
      {pef_extra_html}
    </div>
    <div class="card" id="std-epa">
      <h2>3. US EPA 数据质量指标（EPA/600/R-16/096）</h2>
      {_cov_note("epa")}
      <h3>流级五维 DQI 与前提重算</h3>
      {_table(["流编号", "产品", "目标端口", "原卡来源", "R", "TiR", "GeR", "TeR", "采集", "前提状态", "冲突数", "条件重算变化", "定位"], epa_f_rows, num_cols=(4, 5, 6, 7, 8, 10), data_table="epa-flows")}
      <h3>过程预期流型完整性（表 12）</h3>
      {_table(["过程", "产品", "加权得分 (%)", "完整性 DQI", "状态", "前提状态", "冲突数", "定位"], epa_p_rows, num_cols=(2, 6), data_table="epa-processes")}
      {epa_r_html}
    </div>
    <div class="card" id="std-ilcd">
      <h2>4. JRC ILCD 数据集评级（附录 A 式 3）</h2>
      {_cov_note("ilcd")}
      {_table(["数据集", "产品", "ILCD DQR", "最弱项", "适用维数", "档位与档义", "前提状态", "条件重算 DQR", "定位"], ilcd_rows, num_cols=(2, 3, 4, 7), data_table="ilcd-datasets")}
    </div>
    <div class="card" id="std-ecoinvent">
      <h2>5. ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）</h2>
      {_cov_note("ecoinvent")}
      {_table(["交换", "产品", "库版本", "交换类型", "附加方差", "总对数方差", "传播状态", "前提状态", "条件重算附加方差", "定位"], eco_rows, num_cols=(4, 5, 8), data_table="ecoinvent-exchanges")}
    </div>
    <div class="card" id="std-conflicts">
      <h2>6. 事实前提冲突与自动对账清单</h2>
      {_table(["标准", "对象", "字段", "原卡声明", "核实事实", "冲突说明", "原件定位"], conf_rows, data_table="premise-conflicts")}
    </div>"""
    return _shell("国际与国家标准对标", intake.get("company", ""), "standards", body, _footer(bundle))


def render_technical_html(bundle):
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    scripts = bundle.get("scripts", {})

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
        f'下表展示各产品代表性基线算例的核心指标（{len(recomp_items)} 行）；完整 {total_rows} 行明细请见 '
        f'<a href="tables/recomputation.csv"><strong>tables/recomputation.csv</strong></a>（已逐行通过独立核验）。</div>'
        if is_summary
        else ""
    )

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

    gap_rows = []
    for p in base["products"].get("undelivered", []):
        gap_rows.append([_badge("undelivered", "未交付产品"), escape(p), "无交付计算模型"])
    for case, fm in base.get("model_failures", {}).items():
        gap_rows.append([_badge("failed", "复算失败"), escape(f"{case} ({fm['product']})"), escape(fm["reason"])])
    for ex in base.get("excluded_models", []):
        gap_rows.append([_badge("warn", "缺件排除"), escape(", ".join(ex.get("products", []))), escape(f"{ex.get('directory', '')}: {ex.get('reason', '')}")])

    tidas_rows = [
        [f"<span class='mono'>{escape(p['id'])}</span>", escape(p["name"]), escape(str(p.get("year") or "—")), escape(str(p.get("geography") or "—")), str(p["exchanges"]), escape(p["source"])]
        for p in base.get("processes", [])
    ]
    proc_fail_rows = [
        [_badge("failed", "解析失败"), f"<span class='mono'>{escape(pf.get('source', '—'))}</span>", escape(pf.get("reason", ""))]
        for pf in base.get("process_failures", [])
    ]

    f_rows = []
    for f in audit.get("lifecycle_audit", []):
        sev = f.get("severity", "S1")
        sev_cls = "bad" if sev == "S3" else "warn" if sev == "S2" else "SU" if sev == "SU" else "ok"
        all_refs = [*f.get("refs", []), *([f["recompute_ref"]] if f.get("recompute_ref") else [])]
        f_rows.append(
            [
                f'<span id="finding-{escape(f["id"])}" class="mono">{escape(f["id"])}</span>',
                escape(STAGE_LABELS.get(f.get("stage", "cross_stage"), f.get("stage", ""))),
                escape(", ".join(f.get("products") or ([f["product"]] if f.get("product") else ["全企业"]))),
                _badge(f.get("status", "unknown"), f.get("status", "unknown")),
                _badge(sev_cls, sev),
                escape(f.get("summary") or "") + (f"<br><span class='muted'>{escape(f.get('limitation') or '')}</span>" if f.get("limitation") else ""),
                _ref_pills(all_refs, intake),
            ]
        )

    fact_rows = [
        [
            f'<span id="fact-{escape(f["id"])}" class="mono">{escape(f["id"])}</span>',
            f"<span class='mono'>{escape(str(f.get('object') or f.get('target') or '—'))}</span>",
            _badge("warn" if f["fact_type"] in ("missing", "unknown", "industry_proxy") else "ok", f["fact_type"]),
            escape(f.get("summary") or ""),
            _ref_pills(f.get("refs"), intake),
        ]
        for f in audit.get("facts", [])
    ]

    # Group interval charts strictly by unit (never mix different physical units on one x-axis!)
    iv_by_unit = defaultdict(list)
    c_rows = []
    for cid, c in sorted(audit.get("calculations", {}).items()):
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
    iv_charts_html = "\n".join(
        interval_chart("联合约束与多情景区间", rows, u) for u, rows in iv_by_unit.items()
    )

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

    extra_base_html = ""
    if gap_rows:
        extra_base_html += "<h3>交付缺口、失败与排除模型</h3>" + _table(["类型", "对象", "原因与明细"], gap_rows)
    if decl_rows:
        extra_base_html += "<h3>声明值与独立复算对账</h3>" + _table(["算例", "产品", "类别", "声明值", "复算+调整", "残差", "状态", "未知截断端口", "定位"], decl_rows, num_cols=(3, 4, 5), data_table="declarations")
    if graph_rows:
        if len(graph_rows) <= 25:
            extra_base_html += "<h3>模型图拓扑诊断</h3>" + _table(["算例", "产品", "过程数", "截断端口", "根截断", "不可达", "连接冲突", "回路", "谱半径"], graph_rows, num_cols=(2, 3, 4, 5, 6, 7, 8))
        else:
            max_p = max(int(r[2]) for r in graph_rows)
            nz_root = sum(1 for r in graph_rows if int(r[4]) > 0)
            nz_unreach = sum(1 for r in graph_rows if int(r[5]) > 0)
            nz_link = sum(1 for r in graph_rows if int(r[6]) > 0)
            nz_cyc = sum(1 for r in graph_rows if int(r[7]) > 0)
            extra_base_html += (
                f"<h3>模型图拓扑诊断</h3>"
                f"<p class='muted'>全量 {len(graph_rows)} 个原生模型拓扑汇总：单模型最大过程数 {max_p}；"
                f"含根截断 {nz_root} 个；不可达节点 {nz_unreach} 个；连接冲突 {nz_link} 个；回路 {nz_cyc} 个（完整逐模型图摘要见 evidence/record.json）。</p>"
            )
            anom = [r for r in graph_rows if int(r[4]) > 0 or int(r[5]) > 0 or int(r[6]) > 0 or int(r[7]) > 0]
            if anom:
                extra_base_html += _table(["算例", "产品", "过程数", "截断端口", "根截断", "不可达", "连接冲突", "回路", "谱半径"], anom[:30], num_cols=(2, 3, 4, 5, 6, 7, 8))

    procs = base.get("processes", [])
    rcs = base.get("reference_conflicts", [])
    fdups = base.get("formatting_duplicates", [])
    if procs or rcs or fdups or proc_fail_rows:
        ex_ch = sum(1 for c in rcs if c.get("change_scope") == "exchanges_changed")
        meta_ch = sum(1 for c in rcs if c.get("change_scope") == "metadata_changed")
        extra_base_html += (
            f"<h3>TIDAS 过程清单与引用一致性</h3>"
            f"<p class='muted'>共解析 TIDAS 过程 {len(procs)} 份（失败 {len(proc_fail_rows)} 份）；"
            f"语义引用冲突 {len(rcs)} 项（交换变动 {ex_ch} 项、元数据变动 {meta_ch} 项）；"
            f"仅格式/换行冗余副本 {len(fdups)} 项（规范 JSON 一致，不阻断 L1）。</p>"
        )
        if tidas_rows and len(tidas_rows) <= 30:
            extra_base_html += _table(["过程 UUID@版本", "名称", "基准年", "地域", "交换数", "来源别名"], tidas_rows, num_cols=(4,))
        if rcs:
            priority_rcs = sorted(rcs, key=lambda c: (0 if c.get("change_scope") == "exchanges_changed" else 1, c["id"]))
            shown_rcs = priority_rcs[:30]
            rc_tbl = [
                [
                    escape(c["kind"]),
                    f"<span class='mono'>{escape(c['id'])}</span>",
                    escape(str(c.get("case") or ", ".join(c.get("sources", [])[:3]) or "—")),
                    _badge("conflict", c.get("change_scope") or c["reason"]),
                ]
                for c in shown_rcs
            ]
            extra_base_html += _table(["对象类", "标识", "算例", "引用冲突类型"], rc_tbl)
            if len(rcs) > len(shown_rcs):
                extra_base_html += f"<p class='muted'>上表展示前 30 项高优先级冲突（交换变动优先），全部 {len(rcs)} 项详见 evidence/record.json。</p>"
        if proc_fail_rows:
            extra_base_html += _table(["状态", "来源别名", "TIDAS 解析失败原因"], proc_fail_rows)

    chart_axis_name, chart_unit, chart_bars = select_primary_chart_series(base)
    bar_html = (
        bar_chart(f"各产品代表基线 {chart_axis_name} 净值对照", chart_bars, chart_unit)
        if chart_axis_name and chart_bars
        else ""
    )

    stage_cov_html_rows = [
        [
            escape(lbl),
            str(cnt),
            _badge("bad" if sev == "S3" else "warn" if sev == "S2" else "SU" if sev == "SU" else "ok" if sev != "—" else "unverified", sev),
            _badge("ok" if st_lbl == "已核查" else "unverified", st_lbl),
        ]
        for _, lbl, cnt, sev, st_lbl in stage_coverage_rows(audit.get("lifecycle_audit", []))
    ]
    body = f"""
    <div class="card">
      <h1>从摇篮到坟墓全生命周期技术审计</h1>
      <p class="muted">先呈 6 阶段边界与工艺物理审计、核实事实台账、定量守恒/稳健性复算与独立脚本，后附原生矩阵独立复算摘要与完整底表入口。</p>
    </div>
    <div class="card">
      <h2>1. 从摇篮到坟墓 6 阶段边界与工艺/物理审计</h2>
      <h3>六阶段核查覆盖总览</h3>
      {_table(["生命周期阶段", "审计发现数", "最高严重度", "核查状态"], stage_cov_html_rows, num_cols=(1,), data_table="stage-coverage")}
      <h3>审计发现明细</h3>
      {_table(["编号", "生命周期阶段", "产品", "状态", "严重度", "核查发现与影响", "证据定位"], f_rows, data_table="lifecycle-audit")}
    </div>
    <div class="card">
      <h2>2. 核实原始凭证事实台账</h2>
      {_table(["事实编号", "对象", "来源性质", "核实事实", "原件定位"], fact_rows, data_table="facts")}
    </div>
    <div class="card">
      <h2>3. 物理守恒、联合约束与稳健性复算</h2>
      {_table(["编号", "算子", "涉及产品", "状态", "关键数值结果", "物理与边界依据", "原件定位"], c_rows, data_table="calculations")}
      {iv_charts_html}
    </div>
    <div class="card">
      <h2>4. 独立验证脚本留档</h2>
      {_table(["脚本编号", "名称", "脚本文件", "SHA-256", "复现命令", "依据", "原件定位"], sc_rows, data_table="scripts")}
    </div>
    <div class="card">
      <h2>5. 原生矩阵独立复算（Mx=f, g=Bx, h=Cg）</h2>
      {recomp_note}
      {_table(["算例", "产品", "阶段边界", "影响类别与版本", "净值", "单位", "正贡献", "负信用", "抵消度", "最大残差"], m_rows, num_cols=(4, 6, 7, 8), data_table="recomputation")}
      {bar_html}
      {extra_base_html}
    </div>"""
    return _shell("全生命周期技术审计", intake.get("company", ""), "technical", body, _footer(bundle))


def render_decisions_html(bundle):
    intake = bundle["intake"]
    dec = bundle.get("decisions")
    if not dec:
        body = '<div class="card"><h1>建模决策链与变更脉络</h1><p class="muted">本版未提交建模决策链记录。</p></div>'
        return _shell("建模决策链", intake.get("company", ""), "decisions", body, _footer(bundle))
    if not dec.get("chains"):
        sc = dec.get("scope", {})
        scope_line = (
            f"<p class='muted'>整理范围：{escape(sc.get('summary') or '已核准建模文档与历史记录')}"
            + (f" · 可见限制：{escape(sc['limitation'])}" if sc.get("limitation") else "")
            + "</p>"
        )
        body = f'<div class="card"><h1>建模决策链与变更脉络</h1>{scope_line}<p class="muted">本期核查范围内无建模决策变更链记录。</p></div>'
        return _shell("建模决策链", intake.get("company", ""), "decisions", body, _footer(bundle))

    sc = dec.get("scope", {})
    sum_rows = [
        [
            f'<a href="#chain-{escape(ch["id"])}" class="mono">{escape(ch["id"])}</a>',
            escape(ch["topic"]),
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
        "<h1>建模决策链与变更脉络</h1>"
        f"{warn_banner}"
        f"<p class='muted'>整理范围：{escape(sc.get('summary') or '已核准建模文档与历史记录')}"
        + (f" · 可见限制：{escape(sc['limitation'])}" if sc.get("limitation") else "")
        + "</p>"
        + span_html
        + _table(["编号", "决策议题", "产品", "落地状态", "目标", "前后数值变化", "引用数"], sum_rows, num_cols=(6,), data_table="decisions")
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
            f'<p class="muted">涉及产品：{escape(", ".join(ch["products"]) or "全企业")} · 落地目标：<span class="mono">{escape(impl.get("target") or "—")}</span>{chg}</p>'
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
    return _shell("建模决策链", intake.get("company", ""), "decisions", "\n".join(cards), _footer(bundle))
