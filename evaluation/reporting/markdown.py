"""Publication-grade v7 3-book Markdown report renderer (report.md, aspects.md, decisions.md)."""

from .. import EVALUATOR_VERSION
from ..baseline import resolve_axis_name
from ..standards_eval import ASPECTS_META, ASPECTS_ORDER
from .figures import fmt_num
from .tables import (
    COVERAGE_LABELS,
    STAGE_LABELS,
    build_aspects_standards_rows,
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


def _prod_label(pid):
    return "全研究" if pid == "__study__" else (pid or "全研究")


def _aspect_short(aid):
    m = ASPECTS_META.get(aid)
    return f"{m['code']}. {m['title']}" if m else str(aid)


def _one_line(val):
    return " ".join(str(val or "").split())


def render_report_md(bundle, *, table_names=()):
    """Book 1 · 研究结论与适用范围 (report.md)."""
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

    dec_sum = (dec or {}).get("summary", {})
    dec_ver = dec_sum.get("verified_model_updates", 0)
    dec_unver = dec_sum.get("unverified_model_updates", 0)
    dec_hi = dec_sum.get("human_interventions", 0)
    dec_hi_ok = dec_sum.get("human_interventions_landed", 0)
    dec_detail = (
        f"附模型/执行引用 {dec_ver} / 仅改文稿 {dec_sum.get('document_only', 0)}"
        + (f" / 待补模型证据 {dec_unver}" if dec_unver else "")
        + (f" / 人工介入 {dec_hi}（已入矩阵 {dec_hi_ok}）" if dec_hi else "")
    )

    n_eval_aspects = sum(1 for p in profiles.values() if p["status"] not in ("not_evaluated", "not_applicable"))
    abs_cnt = audit["summary"].get("aspects_by_status", {})

    insights = [[profiles[aid]["summary_text"], profiles[aid]["title"]]
                for aid in ASPECTS_ORDER if profiles[aid].get("summary_text")]
    lines = [
        f"# {intake.get('title') or intake['id']}",
        "",
        f"> **研究代号**：`{intake['id']}` · **评价对象**：{intake.get('company', '')} · **分支**：`{intake.get('branch', '')}` · "
        f"**生产版本**：`{intake.get('version', '')}` · **评测器版本**：`{eval_ver}` · **审计状态**：`{meta['status']}`",
        f"> **系统边界**：{intake.get('boundary', 'cradle-to-grave')} · **指标体系**：{ind_str} · "
        f"**背景数据库**：{bg_str} · **交付指纹**：`{intake['release_sha256'][:16]}…`",
        ">",
        "> **声明**：本报告是技术评测。各标准保留原有尺度，报告不构成第三方认证。",
        "",
        "## 这份研究能说明什么",
        _md_table(["审计综述", "查看依据"], insights) if insights else "尚无审计综述。已有的计算和发现见各方面正文。\n",
        "## 导航",
        "- [Book 1 · 研究结论与适用范围](report.md)",
        "- [Book 2 · 六大方面国际/国家标准审查正文](aspects.md)",
        "- [Book 3 · 决策溯源与离线附件](decisions.md)",
        "- [下一版整改机器可读清单](remediation_backlog.json)",
        "",
        "## 一、执行总览与六大评价方面态势",
        f"- **评价对象**：{intake.get('company', '')}（预期产品 {bs['expected_products']} 项；已复算模型 {bs['verified_models']} 个；复算失败 {bs['failed_models']} 个；未交付产品 {bs['undelivered_products']} 项；缺件排除 {bs['excluded_models']} 个）",
        f"- **六大评价方面态势**：实质实评 {n_eval_aspects} / 6 方面（冲突 {abs_cnt.get('conflict', 0)} · 检出缺口 {abs_cnt.get('gaps_found', 0)} · 条件受限 {abs_cnt.get('conditional', 0)} · 清晰 {abs_cnt.get('clear', 0)} · 不适用 {abs_cnt.get('not_applicable', 0)} · 未评 {abs_cnt.get('not_evaluated', 0)}）",
        f"- **标准前提与规范冲突**：事实前提冲突 {st_sum['total_premise_conflicts']} 项（PEF {st_sum['pef']['premise_conflicts']} / EPA {st_sum['epa']['premise_conflicts']} / ILCD {st_sum['ilcd']['premise_conflicts']} / ecoinvent {st_sum['ecoinvent']['premise_conflicts']}）；规范条款冲突 {st_sum['total_normative_conflicts']} 项；实质缺口与补强清单 {len(backlog)} 项",
        f"- **交付声明与建模决策**：自声明核验 {cdenom['total_claims']} 条（冻结应答 {cdenom['answered']} / {cdenom['expected']}）；建模决策链 {dec_sum.get('chains', 0)} 条（{dec_detail}）",
        "",
    ]

    draft_reasons = []
    if cdenom.get("unanswered"):
        draft_reasons.append(f"尚有 {len(cdenom['unanswered'])} 项冻结自声明主张待核验（{', '.join(cdenom['unanswered'])}）")
    if st_sum.get("missing_families"):
        draft_reasons.append(f"尚有权威标准体系未提交评价或适用性说明（{', '.join(st_sum['missing_families'])}）")
    if all(p["status"] in ("not_evaluated", "not_applicable") for p in profiles.values()):
        draft_reasons.append("六大评价方面尚无实质审计发现、标准评价或复算记录")
    if draft_reasons:
        lines.append(f"> **进展稿提示（{meta['status']}）**：{'；'.join(draft_reasons)}。\n")

    ap_rows = []
    for aid in ASPECTS_ORDER:
        p = profiles[aid]
        ap_rows.append(
            [
                p["code"],
                p["title"],
                format_aspect_status(p["status"]),
                ", ".join(p.get("applicable_standards") or []) or "—",
                p["findings_count"],
                len(p["open_gaps"]),
                len(p["premise_conflicts"]),
                len(p["normative_conflicts"]),
                len(p["calc_conflicts"]),
            ]
        )
    lines.append(_md_table(["代号", "评价方面", "方面态势", "适用权威标准", "审计发现", "未决缺口", "前提冲突", "规范冲突", "计算冲突"], ap_rows))

    # Core Table 1: Product × 6-Aspect Authoritative Standards Profile
    lines.append("## 二、核心表 1：产品 × 六大评价方面权威标准画像总表")
    as_rows = [
        [
            _prod_label(r["product_id"]),
            _aspect_short(r["aspect_id"]),
            r["standard_code"],
            format_coverage_label(r["coverage_status"]),
            r["native_metric"] or "—",
            r["native_band_or_state"] or "—",
            r["conditional_metric"] or "—",
            r["premise_conflicts"],
            r["normative_conflicts"],
            r["scope_caveats"],
        ]
        for r in build_aspects_standards_rows(bundle)
    ]
    lines.append(
        _md_table(
            ["产品/范围", "评价方面", "权威标准", "覆盖状态", "原标准指标", "原标准档位/状态", "条件重算指标", "前提冲突", "规范冲突", "范围限制"],
            as_rows,
        )
    )

    # Core Table 2: Substantive Gaps & Next-Version Remediation Backlog
    lines.append("## 三、核心表 2：实质缺口与下一版补强清单")
    lines.append(
        "> **零豁免原则**：下表按严重度（S3 → SU → S2 → S1 → S0）与影响占比降序排列。"
        "无论根因归属前景取证缺口（`foreground_evidence_gap`）、前景建模误差（`foreground_modeling_error`）还是背景库缺口（`background_db_gap`），"
        "均如实记录、不予豁免，并已同步导出至 [`remediation_backlog.json`](remediation_backlog.json) 与 [`tables/gaps-backlog.csv`](tables/gaps-backlog.csv)。\n"
    )
    if backlog:
        bl_rows = [
            [
                item["id"],
                _aspect_short(item["aspect_id"]),
                ", ".join(item.get("standard_refs") or []) or "—",
                ", ".join(item.get("products") or []) or "全企业",
                item["severity"],
                format_impact_share(item.get("impact_share_est")),
                format_root_cause(item.get("root_cause")),
                item.get("issue_type") or "—",
                _one_line(item.get("summary")),
                _one_line(item.get("remediation_action") or "—"),
                ", ".join(item.get("refs") or []) or "—",
            ]
            for item in backlog
        ]
        lines.append(
            _md_table(
                ["编号", "评价方面", "关联标准", "涉及产品", "严重度", "影响占比估计", "根因分类", "缺口类型", "缺口摘要", "下一版补强动作", "证据定位"],
                bl_rows,
            )
        )
    else:
        lines.append("_当前版本无未解决实质缺口或高严重度补强项。_\n")

    # Core Table 3: Production-Declared Claims Verification
    lines.append("## 四、核心表 3：交付声明逐条核验表")
    if claims or cdenom.get("unanswered_details"):
        cl_rows = []
        for cl in claims:
            cond_ce_parts = []
            if cl.get("conditions"):
                cond_ce_parts.append(f"条件：{_one_line(cl['conditions'])}")
            if cl.get("counterexample"):
                cond_ce_parts.append(f"反证：{_one_line(cl['counterexample'])}")
            cond_ce = "；".join(cond_ce_parts) or "—"
            blockers_txt = "；".join(_one_line(b) for b in cl.get("blockers") or []) or "无"
            loc_refs = [*( [cl["source_ref"]] if cl.get("source_ref") else [] ), *(cl.get("evidence_refs") or [])]
            cl_rows.append(
                [
                    cl["id"],
                    _one_line(cl["claim_text"]),
                    ", ".join(cl.get("products") or []) or "全企业",
                    ", ".join(_aspect_short(a) for a in cl.get("mapped_aspects") or []),
                    ", ".join(cl.get("mapped_standards") or []) or "—",
                    format_claim_status(cl["status"]),
                    _one_line(cl.get("summary") or "—"),
                    cond_ce,
                    f"{len(cl.get('blockers') or [])} ({blockers_txt})" if cl.get("blockers") else "0",
                    ", ".join(dict.fromkeys(loc_refs)) or "—",
                ]
            )
        for q in cdenom.get("unanswered_details", []):
            cl_rows.append(
                [
                    q["id"],
                    _one_line(q["claim_text"]),
                    ", ".join(q.get("products") or []) or "全企业",
                    ", ".join(_aspect_short(a) for a in q.get("mapped_aspects") or []) or "—",
                    ", ".join(q.get("mapped_standards") or []) or "—",
                    "待核验",
                    "尚未提交核验结论",
                    "—",
                    "—",
                    q.get("source_ref") or "—",
                ]
            )
        lines.append(
            _md_table(
                ["声明编号", "冻结声明原文", "涉及产品", "映射方面", "映射标准", "核验状态", "核验结论", "成立条件/反证", "阻断项", "来源与核验定位"],
                cl_rows,
            )
        )
    else:
        lines.append(
            "> 本版交付未附带额外的对外比较或合规自声明主张（`declared_claims` 为空）；"
            "质量画像以上方六大评价方面权威标准实评与实质缺口清单为准。\n"
        )

    if table_names:
        lines.append("## 五、标准化 CSV 底表与机器可读附件")
        lines.append("- 整改清单 JSON：[`remediation_backlog.json`](remediation_backlog.json)")
        lines.append("- 完整封存底稿：[`evidence/record.json`](evidence/record.json)")
        lines.append("- 标准化底表：" + " · ".join(f"[`tables/{t}`](tables/{t})" for t in sorted(table_names)))
        lines.append("")

    return "\n".join(lines) + "\n"


def render_aspects_md(bundle):
    """Book 2 · 六大方面国际/国家标准审查正文 (aspects.md)."""
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    st = audit["standards"]
    cov = st.get("coverage", {})
    scripts = bundle.get("scripts", {})
    calcs = audit.get("calculations", {})

    def _cov_md(fam, label):
        c = cov.get(fam, {})
        cst = c.get("status", "evaluated")
        if cst == "evaluated":
            return []
        lbl = COVERAGE_LABELS.get(cst, cst)
        basis = c.get("basis") or ("本版未提交该标准体系的评价记录或适用性说明。" if cst == "missing" else "")
        refs_s = f"（定位：{', '.join(c['refs'])}）" if c.get("refs") else ""
        return [f"> **{label} 覆盖状态**：{lbl} — {basis}{refs_s}", ""]

    def _normative_rows_for(aid):
        out = []
        for s in st.get("normative", []):
            clauses = [cl for cl in s.get("clauses", []) if cl.get("aspect_id") == aid]
            if not s.get("clauses"):
                if _NORMATIVE_DEFAULT_ASPECT.get(s["code"], "II_completeness") == aid:
                    out.append(
                        [
                            s["code"],
                            s["edition"],
                            "适用" if s["applicable"] else "不适用",
                            s["depth"],
                            "—",
                            "适用性说明",
                            "inapplicable" if not s["applicable"] else "unknown",
                            s.get("applicability_basis") or "—",
                            "—",
                            ", ".join(s.get("authorized_text_refs", [])) or "—",
                        ]
                    )
                continue
            for cl in clauses:
                out.append(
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
                        ", ".join([*cl.get("refs", []), *s.get("authorized_text_refs", [])]) or "—",
                    ]
                )
        return out

    lines = [
        f"# 六大方面国际/国家标准审查正文 · {intake.get('company', '')}",
        "",
        "> **统一审查架构**：按国际/国家 LCA 评价六大方面（Ⅰ–Ⅵ）一体化呈现权威标准实评、原卡与事实对账条件重算、物理守恒/矩阵复算、核实事实及审计发现。各标准严格保留原始公式、版本与门槛，绝不跨体系换分。",
        "",
    ]

    for aid in ASPECTS_ORDER:
        meta = ASPECTS_META[aid]
        prof = audit["aspect_profiles"][aid]
        a_findings = audit["aspects"][aid].get("findings", [])
        a_calcs = [(cid, calcs[cid]) for cid in sorted(calcs) if calcs[cid].get("aspect") == aid]

        lines.append(f"## {meta['code']}. {meta['title']} ({aid})")
        lines.append(
            f"- **方面态势**：`{prof['status']}`（{format_aspect_status(prof['status'])}） · "
            f"**适用权威标准**：{', '.join(prof.get('applicable_standards') or []) or '—'} · "
            f"**审计发现**：{prof['findings_count']} 项（未决缺口 {len(prof['open_gaps'])} 项） · "
            f"**前提/规范/计算冲突**：{len(prof['premise_conflicts'])} / {len(prof['normative_conflicts'])} / {len(prof['calc_conflicts'])}"
        )
        if prof.get("summary_text"):
            lines.append(f"- **审查综述**：{_one_line(prof['summary_text'])}")
        if prof.get("basis") and prof.get("basis") != prof.get("summary_text"):
            lines.append(f"- **适用性依据**：{_one_line(prof['basis'])}")
        lines.append("")

        # Aspect-specific authoritative standards & technical baseline blocks
        if aid == "I_significance":
            if st["pef"]["hotspots"]:
                hs_rows = [
                    [
                        h["id"],
                        h.get("product") or "—",
                        h["result"].get("version", ""),
                        h["result"].get("state", ""),
                        ", ".join(h["result"].get("categories", {}).get("selected", [])),
                        ", ".join(h.get("refs", [])) or "—",
                    ]
                    for h in st["pef"]["hotspots"]
                ]
                lines.append("### PEF §6.3 热点识别")
                lines.append(_md_table(["编号", "产品", "EF 版本", "状态", "入选重要类别", "定位"], hs_rows))

            n_rows = _normative_rows_for(aid)
            if n_rows:
                lines.append("### 规范与国家标准条款核查（方面 Ⅰ）")
                lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

            lines.append("### 原生矩阵独立复算总账（Mx=f, g=Bx, h=Cg）")
            recomp_items, is_summary, total_rows = select_recomputation_summary(base)
            if is_summary:
                lines.append(
                    f"> **摘要视图**：共独立复算 {len(base.get('models', {}))} 个原生模型、合计 {total_rows} 行指标面板。"
                    f"下表展示各产品代表性基线算例的核心指标（{len(recomp_items)} 行）；完整 {total_rows} 行明细见 [`tables/recomputation.csv`](tables/recomputation.csv)。\n"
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

        elif aid == "II_completeness":
            lines.extend(_cov_md("normative", "ISO / GB/T / GHG / 国内指引"))
            if st["pef"]["cutoffs"]:
                co_rows = []
                for c in st["pef"]["cutoffs"]:
                    for dom in ("process_and_flows", "process"):
                        for ax, v in (c["result"].get(dom) or {}).items():
                            co_rows.append(
                                [
                                    c["id"],
                                    c.get("product") or "—",
                                    dom,
                                    ax,
                                    v.get("state"),
                                    f"[{fmt_num(v.get('lo'), 4)}, {fmt_num(v.get('hi'), 4)}]" if v.get("lo") is not None else "—",
                                ]
                            )
                lines.append("### PEF §4.6.4 双分母 3% 截断核查")
                lines.append(_md_table(["编号", "产品", "口径", "分项", "状态", "排除占比区间"], co_rows))

            if st["epa"]["processes"]:
                epa_p_rows = [
                    [
                        rec["id"],
                        rec.get("product") or "—",
                        fmt_num(rec["result"].get("score"), 4),
                        fmt_num(rec["result"].get("dqi")) if rec["result"].get("dqi") is not None else "边界复核",
                        rec["result"].get("state"),
                        format_premise_label(rec["premise_status"]),
                        len(rec["premise_conflicts"]),
                    ]
                    for rec in st["epa"]["processes"]
                ]
                lines.append("### US EPA 过程流类型完整性（表 12）")
                lines.append(_md_table(["过程", "产品", "加权得分 (%)", "完整性 DQI", "状态", "前提状态", "前提冲突数"], epa_p_rows))

            n_rows = _normative_rows_for(aid)
            if n_rows:
                lines.append("### 规范与国家标准条款核查（方面 Ⅱ）")
                lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

            if base["products"]["undelivered"] or base["model_failures"] or base.get("excluded_models"):
                lines.append("### 交付缺口、失败与排除模型")
                gap_rows = []
                for p in base["products"]["undelivered"]:
                    gap_rows.append(["未交付产品", p, "无计算模型"])
                for case, fm in sorted(base.get("model_failures", {}).items()):
                    gap_rows.append(["复算失败", f"{case} ({fm['product']})", fm["reason"]])
                for ex in base.get("excluded_models", []):
                    gap_rows.append(["缺件排除", ", ".join(ex.get("products", [])), f"{ex.get('directory', '')}: {ex.get('reason', '')}"])
                lines.append(_md_table(["类型", "对象", "原因与明细"], gap_rows))

            decl_rows = []
            graph_rows = []
            for case, m in sorted(base.get("models", {}).items()):
                for ax, dv in sorted((m.get("declarations") or {}).items()):
                    decl_rows.append(
                        [
                            case,
                            m["product"],
                            resolve_axis_name(ax, m["panels"].get(ax, {}).get("name")),
                            fmt_num(dv.get("declared"), 6),
                            fmt_num(dv.get("reconstructed"), 6),
                            fmt_num(dv.get("residual"), 6),
                            "匹配" if dv.get("matched") else "冲突",
                            ", ".join(dv.get("unknown_ports", [])) or "—",
                        ]
                    )
                gs = m.get("graph_summary", {})
                graph_rows.append(
                    [
                        case,
                        m["product"],
                        gs.get("processes", 0),
                        gs.get("cutoffs", 0),
                        gs.get("root_cutoffs", 0),
                        len(gs.get("unreachable", [])),
                        len(gs.get("link_conflicts", [])),
                        len(gs.get("cycles", [])),
                        fmt_num(gs.get("spectral_radius"), 4),
                    ]
                )
            if decl_rows:
                lines.append("### 声明值与复算对账")
                lines.append(_md_table(["算例", "产品", "类别", "声明值", "复算+调整", "残差", "状态", "未知截断端口"], decl_rows))
            if graph_rows:
                lines.append("### 模型图拓扑诊断（截断与可达性）")
                if len(graph_rows) <= 25:
                    lines.append(_md_table(["算例", "产品", "过程数", "截断端口", "根截断", "不可达数", "连接冲突", "回路数", "谱半径"], graph_rows))
                else:
                    max_p = max(r[2] for r in graph_rows)
                    nz_root = sum(1 for r in graph_rows if r[4] > 0)
                    nz_unreach = sum(1 for r in graph_rows if r[5] > 0)
                    nz_link = sum(1 for r in graph_rows if r[6] > 0)
                    nz_cyc = sum(1 for r in graph_rows if r[7] > 0)
                    lines.append(
                        f"> 全量 {len(graph_rows)} 个原生模型拓扑汇总：单模型最大过程数 {max_p}；含根截断 {nz_root} 个；不可达节点 {nz_unreach} 个；连接冲突 {nz_link} 个；回路 {nz_cyc} 个。\n"
                    )

            lines.append("### 生命周期六阶段核查覆盖总览")
            sc_rows = [[lbl, cnt, sev, st_lbl] for _, lbl, cnt, sev, st_lbl in stage_coverage_rows(audit.get("findings", []))]
            lines.append(_md_table(["生命周期阶段", "审计发现数", "最高严重度", "核查状态"], sc_rows))

        elif aid == "III_data_quality":
            lines.extend(_cov_md("pef", "EU PEF / PEFCR / EF"))
            if st["pef"].get("dnm"):
                dnm_rows = [[pid, v["route"], v["procedure"], v["limit"]] for pid, v in sorted(st["pef"]["dnm"]["processes"].items())]
                lines.append("### EU PEF 数据需求矩阵 (DNM)")
                lines.append(_md_table(["过程", "DNM 情形", "要求路径", "DQR 上限"], dnm_rows))

            uncov_pef = uncovered_pef_study_products(base, st)
            if st["pef"]["study"] or uncov_pef:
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
                for p, is_undeliv in uncov_pef:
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
                lines.append("### EU PEF 研究级 DQR")
                lines.append(
                    _md_table(["研究/产品", "产品", "研究 DQR", "档号", "档义", "无条件适用", "范围缺口数", "前提冲突数", "条件重算 DQR", "范围限制与说明"], pef_s_rows)
                )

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
                            f"TeR={fmt_num(dims.get('TeR'), 2)} TiR={fmt_num(dims.get('TiR'), 2)} GeR={fmt_num(dims.get('GeR'), 2)} P={fmt_num(dims.get('P'), 2)}" if dims else "—",
                            format_premise_label(rec["premise_status"]),
                            fmt_num(cond["result"].get("dqr"), 5) if cond else "—",
                        ]
                    )
                lines.append("### EU PEF 数据集级 DQR")
                lines.append(_md_table(["数据集", "产品", "路径/DNM", "DQR", "档义", "限值状态", "四维", "前提状态", "条件重算 DQR"], pef_d_rows))

            lines.extend(_cov_md("epa", "US EPA DQI"))
            if st["epa"]["flows"]:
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
                lines.append("### US EPA 流级五维 DQI 与前提重算")
                lines.append(_md_table(["流编号", "产品", "目标端口", "原卡来源", "R", "TiR", "GeR", "TeR", "采集", "前提状态", "前提冲突数", "条件重算变化"], epa_f_rows))

            if st["epa"]["reviews"]:
                epa_r_rows = [
                    [
                        rec["id"],
                        rec.get("product") or "—",
                        rec["result"].get("dqi"),
                        ", ".join(rec["result"].get("types", [])),
                        ", ".join(rec["result"].get("independent", [])) or "无",
                        format_premise_label(rec["premise_status"]),
                        len(rec["premise_conflicts"]),
                    ]
                    for rec in st["epa"]["reviews"]
                ]
                lines.append("### US EPA 过程评审质量（表 10）")
                lines.append(_md_table(["过程", "产品", "评审 DQI", "已审类型", "独立第三方类型", "前提状态", "前提冲突数"], epa_r_rows))

            lines.extend(_cov_md("ilcd", "JRC ILCD DQR"))
            if st["ilcd"]["datasets"]:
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
                lines.append("### JRC ILCD 数据集质量评级（附录 A 式 3）")
                lines.append(_md_table(["数据集", "产品", "ILCD DQR", "最弱项", "适用维数", "档位", "档义", "前提状态", "条件重算 DQR"], ilcd_rows))

            n_rows = _normative_rows_for(aid)
            if n_rows:
                lines.append("### 规范与国家标准条款核查（方面 Ⅲ）")
                lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

            lines.append("### 原始凭证核实事实台账")
            fact_rows = [
                [
                    f["id"],
                    f.get("object") or f.get("target") or "—",
                    f["fact_type"],
                    f.get("evidence_level_claimed") or "—",
                    format_root_cause(f.get("root_cause")),
                    _one_line(f.get("summary")),
                    ", ".join(f.get("refs", [])) or "—",
                ]
                for f in audit.get("facts", [])
            ]
            lines.append(_md_table(["事实编号", "对象", "来源性质", "声称证据层级", "根因分类", "核实事实", "原件定位"], fact_rows))

        elif aid == "IV_modelling":
            if st["pef"]["cff"]:
                cff_rows = [
                    [
                        c["id"],
                        c.get("product") or "—",
                        fmt_num(c["result"].get("material"), 4),
                        fmt_num(c["result"].get("energy"), 4),
                        fmt_num(c["result"].get("disposal"), 4),
                        fmt_num(c["result"].get("total"), 4),
                        c["result"].get("unit", ""),
                    ]
                    for c in st["pef"]["cff"]
                ]
                lines.append("### EU PEF 循环足迹公式 (CFF)")
                lines.append(_md_table(["编号", "产品", "材料项", "能量回收项", "处置项", "合计", "单位"], cff_rows))

            n_rows = _normative_rows_for(aid)
            if n_rows:
                lines.append("### 规范与国家标准条款核查（方面 Ⅳ）")
                lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

            procs = base.get("processes", [])
            rcs = base.get("reference_conflicts", [])
            fdups = base.get("formatting_duplicates", [])
            pfails = base.get("process_failures", [])
            if procs or rcs or fdups or pfails:
                ex_ch = sum(1 for c in rcs if c.get("change_scope") == "exchanges_changed")
                meta_ch = sum(1 for c in rcs if c.get("change_scope") == "metadata_changed")
                lines.append("### TIDAS 过程清单与引用一致性")
                lines.append(
                    f"> 共解析 TIDAS 过程 {len(procs)} 份（失败 {len(pfails)} 份）；"
                    f"语义引用冲突 {len(rcs)} 项（交换表变动 {ex_ch} 项、元数据变动 {meta_ch} 项）；"
                    f"仅格式/换行冗余副本 {len(fdups)} 项（规范 JSON 一致，不构成语义冲突）。\n"
                )
                if procs and len(procs) <= 30:
                    p_rows = [[p["id"], p["name"], p.get("year") or "—", p.get("geography") or "—", p["exchanges"], p["source"]] for p in procs]
                    lines.append(_md_table(["过程 UUID@版本", "名称", "基准年", "地域", "交换数", "来源别名"], p_rows))
                if rcs:
                    priority_rcs = sorted(rcs, key=lambda c: (0 if c.get("change_scope") == "exchanges_changed" else 1, c["id"]))
                    rc_rows = [[c["kind"], c["id"], c.get("case") or ", ".join(c.get("sources", [])[:3]) or "—", c.get("change_scope") or c["reason"]] for c in priority_rcs[:30]]
                    lines.append(_md_table(["对象类", "标识", "算例", "引用冲突类型"], rc_rows))
                if pfails:
                    pf_rows = [[pf.get("source", "—"), pf.get("reason", "")] for pf in pfails]
                    lines.append(_md_table(["来源别名", "TIDAS 解析失败原因"], pf_rows))

        elif aid == "V_uncertainty":
            lines.extend(_cov_md("ecoinvent", "ecoinvent v3 Pedigree"))
            if st["ecoinvent"]["exchanges"]:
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
                lines.append("### ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）")
                lines.append(_md_table(["交换", "产品", "库版本", "交换类型", "附加方差", "总对数方差", "传播状态", "前提状态", "条件重算附加方差"], eco_rows))

            n_rows = _normative_rows_for(aid)
            if n_rows:
                lines.append("### 规范与国家标准条款核查（方面 Ⅴ）")
                lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

        elif aid == "VI_enterprise_consistency":
            n_rows = _normative_rows_for(aid)
            if n_rows:
                lines.append("### 规范与国家标准条款核查（方面 Ⅵ）")
                lines.append(_md_table(["标准", "版本", "适用性", "核查深度", "条款", "主题", "状态", "核查依据", "范围限制", "定位"], n_rows))

        # Embedded deterministic calculations mapped to this aspect
        if a_calcs:
            lines.append(f"### 确定性复算算子（方面 {meta['code']}）")
            c_rows = [
                [
                    cid,
                    c["tool"],
                    c["title"],
                    ", ".join(c.get("products", [])) or "全企业",
                    c["status"],
                    format_calc_summary(c),
                    _one_line(c.get("basis")),
                    ", ".join(c.get("refs", [])) or "—",
                ]
                for cid, c in a_calcs
            ]
            lines.append(_md_table(["编号", "算子", "分析名称", "涉及产品", "状态", "关键数值结果", "物理/边界依据", "原件定位"], c_rows))

        # Aspect findings
        lines.append(f"### 审计发现与缺口明细（方面 {meta['code']}）")
        if a_findings:
            f_rows = [
                [
                    f["id"],
                    STAGE_LABELS.get(f.get("stage", "cross_stage"), f.get("stage", "")),
                    ", ".join(f.get("products") or []) or "全企业",
                    ", ".join(f.get("standard_refs") or []) or "—",
                    f.get("status", ""),
                    f.get("severity", ""),
                    format_impact_share(f.get("impact_share_est")),
                    format_root_cause(f.get("root_cause")),
                    _one_line(f.get("summary")),
                    _one_line(f.get("limitation") or "—"),
                    _one_line(f.get("remediation_action") or "—"),
                    ", ".join([*f.get("refs", []), *([f["recompute_ref"]] if f.get("recompute_ref") else [])]) or "—",
                ]
                for f in a_findings
            ]
            lines.append(
                _md_table(
                    ["编号", "生命周期阶段", "涉及产品", "关联标准", "状态", "严重度", "影响占比估计", "根因分类", "核查发现", "局限", "下一步", "证据定位"],
                    f_rows,
                )
            )
        else:
            lines.append("_本方面无审计发现记录。_\n")

    # Appendix A: Consolidated Premise Conflicts
    if st.get("premise_conflicts"):
        lines.append("## 附录 A：事实前提冲突自动对账总表（Hard Invariant 1）")
        c_rows = [
            [
                c["family"],
                _aspect_short(c.get("aspect_id", "III_data_quality")),
                c.get("target", ""),
                c["field"],
                c["claimed"],
                c["verified"],
                format_root_cause(c.get("root_cause")),
                _one_line(c["reason"]),
                ", ".join(c.get("refs", [])) or "—",
            ]
            for c in st["premise_conflicts"]
        ]
        lines.append(_md_table(["标准", "评价方面", "对象", "字段", "原卡声明", "核实事实", "根因分类", "冲突说明", "原件定位"], c_rows))

    # Appendix B: Registered Independent Verification Scripts
    if scripts:
        lines.append("## 附录 B：评审侧独立验证脚本留档")
        sc_rows = [
            [sid, s["title"], s["script"], s["script_sha256"][:12], s["reproduce"], _one_line(s["basis"]), ", ".join(s.get("refs", [])) or "—"]
            for sid, s in sorted(scripts.items())
        ]
        lines.append(_md_table(["脚本编号", "名称", "脚本文件", "SHA-256", "复现命令", "依据", "原件定位"], sc_rows))

    return "\n".join(lines) + "\n"


def render_decisions_md(bundle, *, table_names=()):
    """Book 3 · 决策溯源与离线附件 (decisions.md)."""
    dec = bundle.get("decisions")
    lines = [
        f"# 决策溯源与离线附件 · {bundle['intake'].get('company', '')}",
        "",
    ]
    if not dec:
        lines.append("_本版未提交建模决策链记录。_")
        lines.append("")
    elif not dec.get("chains"):
        sc = dec.get("scope", {})
        lines.append(f"> **整理范围**：{sc.get('summary') or '已核准建模文档与工作历史'}  ")
        if sc.get("limitation"):
            lines.append(f"> **可见性限制**：{sc['limitation']}")
        lines.append("")
        lines.append("_本期核查范围内无建模决策变更链记录。_")
        lines.append("")
    else:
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

        sum_rows = [
            [
                ch["id"],
                ch["topic"],
                _aspect_short(infer_decision_aspect(ch)),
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
        lines.append(_md_table(["编号", "决策议题", "关联方面", "涉及产品", "落地状态", "落地目标", "前后数值变化", "引用数"], sum_rows))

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
            lines.append(f"- **关联方面**：{_aspect_short(infer_decision_aspect(ch))} · **涉及产品**：{', '.join(ch['products']) or '全企业'}")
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

    lines.append("## 离线附件与机器可读导出")
    lines.append("- [`remediation_backlog.json`](remediation_backlog.json) — 下一版补强整改机器可读清单 (`lca-remediation-backlog/1`)")
    lines.append("- [`evidence/record.json`](evidence/record.json) — 完整封存结构化记录 (`lca-report-record/7`)")
    lines.append("- [`manifest.json`](manifest.json) — 全目录 SHA-256 封印清单 (`lca-report-manifest/7`)")
    lines.append("- [`evidence/locations.html`](evidence/locations.html) · [`evidence/replay.html`](evidence/replay.html) — 原件定位与历史回放页")
    if table_names:
        lines.append("- CSV 分析底表：" + " · ".join(f"[`tables/{t}`](tables/{t})" for t in sorted(table_names)))
    return "\n".join(lines) + "\n"
