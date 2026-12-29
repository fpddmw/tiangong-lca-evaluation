"""Independent HTML and Markdown readback of the three report books and their evidence links."""

import json
import os
import re
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import PurePosixPath
from urllib.parse import unquote

from ..analysis import data_quality as dq
from ..standards_eval import ASPECTS_META, ASPECTS_ORDER
from ..versions import PRE_72_EVALUATORS
from .figures import fmt_num
from .locations import ev_anchor
from .tables import (
    build_pef_chart_rows,
    format_aspect_status,
    format_background_db,
    format_claim_status,
    format_coverage_label,
    format_epa_conditional,
    format_human_landed_label,
    format_impact_share,
    format_impl_label,
    format_premise_label,
    format_root_cause,
    select_primary_chart_series,
    select_recomputation_summary,
    stage_coverage_rows,
    uncovered_pef_study_products,
)
from .verify_tables import LEGACY_VERDICT_CELL_RE

LEGACY_VERDICT_PHRASES = (
    "L1 可用",
    "L2 有条件可用",
    "L3 待补强",
    "L4 已证实缺陷",
)


def _norm_ws(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _prod_label(pid):
    return "全研究" if pid == "__study__" else (pid or "全研究")


def _aspect_short(aid):
    m = ASPECTS_META.get(aid)
    return f"{m['code']}. {m['title']}" if m else str(aid)


class _HtmlAuditParser(HTMLParser):
    """Independent stdlib HTML parser extracting ids, hrefs, tagged tables, KPIs, metadata, aspects, SVGs, chain prose, and excerpts."""

    def __init__(self):
        super().__init__()
        self.ids = set()
        self.hrefs = []
        self.tables = {}
        self.duplicate_tables = []
        self.kpis = {}
        self.meta_fields = {}
        self.aspect_sections = set()
        self.figures = []
        self.svg_count = 0
        self.empty_claims_banner = False
        self.chain_fields = {}
        self.excerpts = []
        self.excerpts_by_id = {}
        self._cur_table = None
        self._cur_rows = None
        self._cur_row = None
        self._in_cell = False
        self._cell_buf = []
        self._in_excerpt = False
        self._ex_buf = []
        self._last_card_id = None
        self._cur_kpi = None
        self._kpi_depth = 0
        self._kpi_buf = []
        self._cur_meta = None
        self._meta_depth = 0
        self._meta_buf = []
        self._cur_chain_field = None
        self._cf_tag = None
        self._cf_depth = 0
        self._cf_buf = []

    def handle_starttag(self, tag, attrs):
        ad = dict(attrs)
        if ad.get("id"):
            self.ids.add(ad["id"])
            if tag == "div" and "card" in (ad.get("class") or "").split():
                self._last_card_id = ad["id"]
        if tag == "a" and ad.get("href"):
            self.hrefs.append(ad["href"])
        if ad.get("data-aspect"):
            self.aspect_sections.add(ad["data-aspect"])
        if ad.get("data-figure"):
            self.figures.append(ad["data-figure"])
        if tag == "svg":
            self.svg_count += 1
        if ad.get("data-empty-claims") == "true":
            self.empty_claims_banner = True
        if tag == "span" and ad.get("data-meta") and self._cur_meta is None:
            self._cur_meta = ad["data-meta"]
            self._meta_depth = 1
            self._meta_buf = []
        elif tag == "span" and self._cur_meta is not None:
            self._meta_depth += 1
        if tag == "div" and ad.get("data-kpi") and self._cur_kpi is None:
            self._cur_kpi = ad["data-kpi"]
            self._kpi_depth = 1
            self._kpi_buf = []
        elif tag == "div" and self._cur_kpi is not None:
            self._kpi_depth += 1
        if ad.get("data-chain-field") and self._cur_chain_field is None:
            self._cur_chain_field = ad["data-chain-field"]
            self._cf_tag = tag
            self._cf_depth = 1
            self._cf_buf = []
        elif self._cur_chain_field is not None:
            if tag == self._cf_tag:
                self._cf_depth += 1
            elif tag in ("br", "li"):
                self._cf_buf.append(" ")
        if tag == "table":
            key = ad.get("data-table") or f"_unnamed_{len(self.tables)}"
            self._cur_table = key
            self._cur_rows = []
        elif tag == "tr" and self._cur_rows is not None:
            self._cur_row = []
        elif tag in ("td", "th") and self._cur_row is not None:
            self._in_cell = True
            self._cell_buf = []
        elif tag == "br" and self._in_cell:
            self._cell_buf.append(" ")
        elif tag == "pre" and "excerpt" in (ad.get("class") or "").split():
            self._in_excerpt = True
            self._ex_buf = []

    def handle_data(self, data):
        if self._in_cell:
            self._cell_buf.append(data)
        if self._in_excerpt:
            self._ex_buf.append(data)
        if self._cur_kpi is not None:
            self._kpi_buf.append(data)
        if self._cur_meta is not None:
            self._meta_buf.append(data)
        if self._cur_chain_field is not None:
            self._cf_buf.append(data)

    def handle_endtag(self, tag):
        if tag == "span" and self._cur_meta is not None:
            self._meta_depth -= 1
            if self._meta_depth == 0:
                self.meta_fields[self._cur_meta] = _norm_ws("".join(self._meta_buf))
                self._cur_meta = None
                self._meta_buf = []
        if tag == "div" and self._cur_kpi is not None:
            self._kpi_depth -= 1
            if self._kpi_depth == 0:
                self.kpis[self._cur_kpi] = _norm_ws(" ".join(self._kpi_buf))
                self._cur_kpi = None
                self._kpi_buf = []
        if self._cur_chain_field is not None and tag == self._cf_tag:
            self._cf_depth -= 1
            if self._cf_depth == 0:
                self.chain_fields[self._cur_chain_field] = _norm_ws("".join(self._cf_buf))
                self._cur_chain_field = None
                self._cf_tag = None
                self._cf_buf = []
        if tag in ("td", "th") and self._in_cell:
            self._cur_row.append(_norm_ws("".join(self._cell_buf)))
            self._in_cell = False
            self._cell_buf = []
        elif tag == "tr" and self._cur_row is not None:
            if self._cur_row:
                self._cur_rows.append(self._cur_row)
            self._cur_row = None
        elif tag == "table" and self._cur_table is not None:
            if self._cur_table in self.tables:
                self.duplicate_tables.append(self._cur_table)
            self.tables[self._cur_table] = self._cur_rows
            self._cur_table = None
            self._cur_rows = None
        elif tag == "pre" and self._in_excerpt:
            ex_txt = "".join(self._ex_buf)
            self.excerpts.append(ex_txt)
            if self._last_card_id:
                self.excerpts_by_id[self._last_card_id] = ex_txt
            self._in_excerpt = False
            self._ex_buf = []


def _parse_md_tables(md_text):
    """Extract all GFM pipe tables as list of (headers, rows)."""
    tables = []
    lines = md_text.splitlines()
    i = 0

    def split_row(line):
        inner = line.strip().strip("|")
        cells = re.split(r"(?<!\\)\|", inner)
        return [_norm_ws(c.replace("\\|", "|")) for c in cells]

    while i + 1 < len(lines):
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:-]+(\|[\s:-]+)*\|?\s*$", lines[i + 1]):
            headers = split_row(lines[i])
            i += 2
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            tables.append((headers, rows))
        else:
            i += 1
    return tables


def _find_md_table(md_tables, required_headers):
    want = set(required_headers)
    for headers, rows in md_tables:
        if want <= set(headers):
            return headers, rows
    return None, None


def _check_legacy_text_leakage(rel, text, errors):
    for phrase in LEGACY_VERDICT_PHRASES:
        if phrase in text:
            errors.append(f"{rel} 出现已废除旧版裁决标签 {phrase!r}")


def verify_books(root, actual_files, record, eval_ver, aspects, interventions, checks, errors):
    """Read both formats against the same record. Keep independent results and error order."""
    html_before = len(errors)
    html_rel_paths = [
        "index.html",
        "aspects.html",
        "decisions.html",
        "evidence/locations.html",
        "evidence/replay.html",
    ]
    parsed_html = {}
    for rel in html_rel_paths:
        text = (root / rel).read_text(encoding="utf-8")
        if rel in ("index.html", "aspects.html", "decisions.html"):
            _check_legacy_text_leakage(rel, text, errors)
        p = _HtmlAuditParser()
        p.feed(text)
        parsed_html[rel] = p
        if p.duplicate_tables:
            errors.append(f"{rel} 存在重复的 data-table 标识: {sorted(set(p.duplicate_tables))}")
        if rel in ("evidence/locations.html", "evidence/replay.html"):
            if "[读取异常:" in text or "[无法回放" in text:
                errors.append(f"{rel} 包含未解析异常占位文本")
            if any(not ex.strip() for ex in p.excerpts):
                errors.append(f"{rel} 存在空白原件摘录卡片")

    # 6.0 Verify EVERY relative href + fragment (forward AND return backlinks + source files!)
    anc_before = len(errors)
    for rel, parser in parsed_html.items():
        base_dir = PurePosixPath(rel).parent
        for raw_href in parser.hrefs:
            if raw_href.startswith(("http://", "https://", "mailto:")):
                continue
            target_part, sep, frag = raw_href.partition("#")
            frag = unquote(frag)
            if not target_part:
                target_rel = rel
            else:
                target_part = unquote(target_part)
                joined = os.path.normpath(str(base_dir / target_part)).replace("\\", "/")
                target_rel = joined
            if target_rel != "manifest.json" and target_rel not in actual_files:
                errors.append(f"{rel} 链接指向不存在的文件: {raw_href}")
                continue
            if sep and frag and target_rel in parsed_html:
                if frag not in parsed_html[target_rel].ids:
                    errors.append(f"{rel} 链接指向不存在的锚点: {raw_href}")
    checks["anchors"] = len(errors) == anc_before

    md_errors = []
    legacy_layout = eval_ver in PRE_72_EVALUATORS
    _verify_overview(root, parsed_html, record, eval_ver, legacy_layout, aspects, errors, md_errors)
    _verify_aspects(root, parsed_html, record, legacy_layout, errors, md_errors)
    _verify_decisions(root, parsed_html, record.get("decisions"), interventions, errors, md_errors)
    checks["html"] = len(errors) == html_before
    checks["markdown"] = not md_errors
    errors.extend(md_errors)


def _standard_cells(exp):
    return [
        _norm_ws(_prod_label(exp["product_id"])), _norm_ws(_aspect_short(exp["aspect_id"])),
        _norm_ws(exp["standard_code"]), _norm_ws(format_coverage_label(exp["coverage_status"])),
        _norm_ws(exp["native_metric"] or "—"), _norm_ws(exp["native_band_or_state"] or "—"),
        _norm_ws(exp["conditional_metric"] or "—"), str(exp["premise_conflicts"]),
        str(exp["normative_conflicts"]), str(exp["scope_caveats"]),
    ]


def _backlog_matches(row, item):
    return (
        row[:2] == [_norm_ws(item["id"]), _norm_ws(_aspect_short(item["aspect_id"]))]
        and row[4:7] == [item["severity"], format_impact_share(item.get("impact_share_est")),
                         format_root_cause(item.get("root_cause"))]
    )


def _claim_matches(row, claim):
    return (
        row[:2] == [_norm_ws(claim["id"]), _norm_ws(claim["claim_text"])]
        and row[5:7] == [format_claim_status(claim["status"]), _norm_ws(claim.get("summary") or "—")]
    )


def _verify_overview(root, parsed_html, record, eval_ver, legacy_layout, exp_as_dicts, errors, md_errors):
    intake = record["intake"]
    baseline = record["baseline"]
    audit = record["audit"]
    st = audit["standards"]
    dec = record.get("decisions")
    study_id = intake["id"]
    company = intake.get("company", "")
    prod_ver = intake.get("version", "")
    # index.html: metadata bar, KPIs, 6-aspect overview, Core Tables 1–3, SVG figures
    idx_p = parsed_html["index.html"]
    bs = baseline["summary"]
    profiles = audit["aspect_profiles"]
    backlog = audit["remediation_backlog"]
    claims = audit["declared_claims"]
    cdenom = audit["claims_denominator"]
    dec_sum = (dec or {}).get("summary", {})

    exp_meta = {
        "study_id": _norm_ws(study_id),
        "company": _norm_ws(company),
        "branch": _norm_ws(intake.get("branch", "")),
        "production_version": _norm_ws(prod_ver),
        "evaluator_version": _norm_ws(eval_ver),
        "boundary": _norm_ws(intake.get("boundary", "cradle-to-grave")),
        "indicators": _norm_ws(", ".join(intake.get("indicators") or []) or "未声明"),
        "background_db": _norm_ws(format_background_db(intake.get("background_db"))),
        "status": _norm_ws(record["meta"]["status"]),
    }
    for mk, mv in exp_meta.items():
        if idx_p.meta_fields.get(mk) != mv:
            errors.append(f"index.html 元数据栏 {mk} 与底稿不符 (got={idx_p.meta_fields.get(mk)!r}, expected={mv!r})")

    n_eval_aspects = sum(1 for p in profiles.values() if p["status"] not in ("not_evaluated", "not_applicable"))
    abs_cnt = audit["summary"].get("aspects_by_status", {})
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
    exp_kpis = {
        "models": _norm_ws(f"预期产品 / 已复算模型 {bs['expected_products']} / {bs['verified_models']} 未交付 {bs['undelivered_products']} · 失败 {bs['failed_models']} · 排除 {bs['excluded_models']}"),
        "aspects": _norm_ws(f"六大方面实评态势 {n_eval_aspects} / 6 冲突 {abs_cnt.get('conflict', 0)} · 缺口 {abs_cnt.get('gaps_found', 0)} · 条件 {abs_cnt.get('conditional', 0)} · 清晰 {abs_cnt.get('clear', 0)}"),
        "conflicts": _norm_ws(f"标准前提冲突 / 规范冲突 {st['summary']['total_premise_conflicts']} / {st['summary']['total_normative_conflicts']} 实质缺口与整改清单：{len(backlog)} 项"),
        "claims": _norm_ws(f"交付声明核验 {cdenom['total_claims']} {claims_sub}"),
    }
    for k_name, exp_exact in exp_kpis.items():
        if idx_p.kpis.get(k_name, "") != exp_exact:
            errors.append(f"index.html KPI 卡片 {k_name} 数值与底稿不符 (got={idx_p.kpis.get(k_name)!r}, expected={exp_exact!r})")

    expected_insights = [
        [_norm_ws(profiles[aid]["summary_text"]), profiles[aid]["title"]]
        for aid in ASPECTS_ORDER if profiles[aid].get("summary_text")
    ]
    if not legacy_layout and idx_p.tables.get("insights", [])[1:] != expected_insights:
        errors.append("index.html 首页综述与底稿不符")

    # aspect-profiles table
    ap_rows = idx_p.tables.get("aspect-profiles", [])[1:]
    if len(ap_rows) != len(ASPECTS_ORDER):
        errors.append(f"index.html aspect-profiles 行数 {len(ap_rows)} 与六大方面不符")
    else:
        for row, aid in zip(ap_rows, ASPECTS_ORDER):
            p = profiles[aid]
            want_conf = f"{len(p['premise_conflicts'])} / {len(p['normative_conflicts'])} / {len(p['calc_conflicts'])}"
            if (
                len(row) < (8 if legacy_layout else 7)
                or row[0] != p["code"]
                or row[1] != p["title"]
                or row[2] != format_aspect_status(p["status"])
                or row[4] != str(p["findings_count"])
                or row[5] != str(len(p["open_gaps"]))
                or row[6] != want_conf
            ):
                errors.append(f"index.html aspect-profiles {aid} 状态/计数与底稿不符 (got={row[:7]})")

    # Core Table 1: aspects-standards
    as_html_rows = idx_p.tables.get("aspects-standards", [])[1:]
    if len(as_html_rows) != len(exp_as_dicts):
        errors.append(f"index.html aspects-standards 行数 {len(as_html_rows)} 与底稿 {len(exp_as_dicts)} 不符")
    else:
        for row, exp in zip(as_html_rows, exp_as_dicts):
            if row[:10] != _standard_cells(exp):
                errors.append(f"index.html aspects-standards {exp['product_id']}/{exp['aspect_id']}/{exp['standard_code']} 与底稿不符")

    # Core Table 2: remediation-backlog
    if backlog:
        bl_html_rows = idx_p.tables.get("remediation-backlog", [])[1:]
        if len(bl_html_rows) != len(backlog):
            errors.append(f"index.html remediation-backlog 行数 {len(bl_html_rows)} 与底稿 {len(backlog)} 不符")
        else:
            for row, item in zip(bl_html_rows, backlog):
                if (
                    len(row) < 9
                    or not _backlog_matches(row, item)
                    or _norm_ws(item.get("summary") or "") not in row[7]
                    or row[8] != _norm_ws(item.get("remediation_action") or "—")
                ):
                    errors.append(f"index.html remediation-backlog {item['id']} 与底稿不符")

    # Core Table 3: declared-claims
    exp_claims_total = len(claims) + len(cdenom.get("unanswered_details", []))
    if exp_claims_total:
        cl_html_rows = idx_p.tables.get("declared-claims", [])[1:]
        if len(cl_html_rows) != exp_claims_total:
            errors.append(f"index.html declared-claims 行数 {len(cl_html_rows)} 与底稿 {exp_claims_total} 不符")
        else:
            for row, cl in zip(cl_html_rows, claims):
                if (
                    len(row) < 9
                    or not _claim_matches(row, cl)
                    or (cl.get("conditions") and _norm_ws(cl["conditions"]) not in row[7])
                    or (cl.get("counterexample") and _norm_ws(cl["counterexample"]) not in row[7])
                ):
                    errors.append(f"index.html declared-claims {cl['id']} 状态/原文/结论/条件反证与底稿不符")
                if len(row) > 5 and LEGACY_VERDICT_CELL_RE.search(row[5]):
                    errors.append(f"index.html declared-claims {cl['id']} 状态列含旧版 L1–L4 标签")
    else:
        if not idx_p.empty_claims_banner:
            errors.append("index.html 在无 declared_claims 时缺少明确空声明说明横幅")

    # Expected SVG figures on index.html
    if build_pef_chart_rows(st) and "pef-dqr" not in idx_p.figures:
        errors.append("index.html 缺少 PEF DQR 对比图 SVG")
    if backlog and "aspect-gaps" not in idx_p.figures:
        errors.append("index.html 缺少六方面缺口根因分布图 SVG")
    _, _, chart_bars = select_primary_chart_series(baseline)
    if chart_bars and "recomputation-bar" not in idx_p.figures:
        errors.append("index.html 缺少模型影响复算总览图 SVG")

    # report.md
    rep_md_text = (root / "report.md").read_text(encoding="utf-8")
    _check_legacy_text_leakage("report.md", rep_md_text, md_errors)
    rep_md_lines = [ln.strip() for ln in rep_md_text.splitlines()]
    dec_detail_md = (
        f"附模型/执行引用 {dec_ver} / 仅改文稿 {dec_sum.get('document_only', 0)}"
        + (f" / 待补模型证据 {dec_unver}" if dec_unver else "")
        + (f" / 人工介入 {dec_hi}（已入矩阵 {dec_hi_ok}）" if dec_hi else "")
    )
    exp_md_bullets = [
        f"- **评价对象**：{company}（预期产品 {bs['expected_products']} 项；已复算模型 {bs['verified_models']} 个；复算失败 {bs['failed_models']} 个；未交付产品 {bs['undelivered_products']} 项；缺件排除 {bs['excluded_models']} 个）",
        f"- **六大评价方面态势**：实质实评 {n_eval_aspects} / 6 方面（冲突 {abs_cnt.get('conflict', 0)} · 检出缺口 {abs_cnt.get('gaps_found', 0)} · 条件受限 {abs_cnt.get('conditional', 0)} · 清晰 {abs_cnt.get('clear', 0)} · 不适用 {abs_cnt.get('not_applicable', 0)} · 未评 {abs_cnt.get('not_evaluated', 0)}）",
        f"- **标准前提与规范冲突**：事实前提冲突 {st['summary']['total_premise_conflicts']} 项（PEF {st['summary']['pef']['premise_conflicts']} / EPA {st['summary']['epa']['premise_conflicts']} / ILCD {st['summary']['ilcd']['premise_conflicts']} / ecoinvent {st['summary']['ecoinvent']['premise_conflicts']}）；规范条款冲突 {st['summary']['total_normative_conflicts']} 项；实质缺口与补强清单 {len(backlog)} 项",
        f"- **交付声明与建模决策**：自声明核验 {cdenom['total_claims']} 条（冻结应答 {cdenom['answered']} / {cdenom['expected']}）；建模决策链 {dec_sum.get('chains', 0)} 条（{dec_detail_md}）",
    ]
    for b_txt in exp_md_bullets:
        if b_txt not in rep_md_lines:
            md_errors.append(f"report.md 执行总览计数与底稿不符，缺失精确摘要行: {b_txt}")

    rep_md_tables = _parse_md_tables(rep_md_text)
    _, md_insights = _find_md_table(rep_md_tables, ["审计综述", "查看依据"])
    if not legacy_layout and (md_insights or []) != expected_insights:
        md_errors.append("report.md 首页综述与底稿不符")
    _, md_ap_rows = _find_md_table(rep_md_tables, ["代号", "评价方面", "方面态势"])
    if md_ap_rows is None or len(md_ap_rows) != len(ASPECTS_ORDER):
        md_errors.append("report.md 缺少六大评价方面态势表或行数与底稿不符")
    else:
        for row, aid in zip(md_ap_rows, ASPECTS_ORDER):
            p = profiles[aid]
            if len(row) < 9 or row[0] != p["code"] or row[1] != p["title"] or row[2] != format_aspect_status(p["status"]) or row[4] != str(p["findings_count"]) or row[5] != str(len(p["open_gaps"])):
                md_errors.append(f"report.md 六方面态势行 {aid} 与底稿不符")

    _, md_as_rows = _find_md_table(rep_md_tables, ["产品/范围", "评价方面", "权威标准", "覆盖状态"])
    if md_as_rows is None or len(md_as_rows) != len(exp_as_dicts):
        md_errors.append("report.md 缺少核心表 1 (aspects-standards) 或行数与底稿不符")
    else:
        for row, exp in zip(md_as_rows, exp_as_dicts):
            if row[:10] != _standard_cells(exp):
                md_errors.append(f"report.md 核心表 1 行 {exp['product_id']}/{exp['aspect_id']}/{exp['standard_code']} 与底稿不符")

    if backlog:
        _, md_bl_rows = _find_md_table(rep_md_tables, ["编号", "评价方面", "严重度", "根因分类", "下一版补强动作"])
        if md_bl_rows is None or len(md_bl_rows) != len(backlog):
            md_errors.append("report.md 缺少核心表 2 (实质缺口清单) 或行数与底稿不符")
        else:
            for row, item in zip(md_bl_rows, backlog):
                if (
                    len(row) < 10
                    or not _backlog_matches(row, item)
                    or row[8] != _norm_ws(item.get("summary") or "")
                    or row[9] != _norm_ws(item.get("remediation_action") or "—")
                ):
                    md_errors.append(f"report.md 核心表 2 行 {item['id']} 与底稿不符")

    if exp_claims_total:
        _, md_cl_rows = _find_md_table(rep_md_tables, ["声明编号", "冻结声明原文", "核验状态"])
        if md_cl_rows is None or len(md_cl_rows) != exp_claims_total:
            md_errors.append("report.md 缺少核心表 3 (交付声明核验表) 或行数与底稿不符")
        else:
            for row, cl in zip(md_cl_rows, claims):
                if len(row) < 8 or not _claim_matches(row, cl):
                    md_errors.append(f"report.md 核心表 3 声明行 {cl['id']} 与底稿不符")
    else:
        if "declared_claims" not in rep_md_text:
            md_errors.append("report.md 在无 declared_claims 时缺少明确空声明说明")


def _verify_aspects(root, parsed_html, record, legacy_layout, errors, md_errors):
    baseline = record["baseline"]
    audit = record["audit"]
    st = audit["standards"]
    scripts = record.get("scripts", {})
    # aspects.html: all 6 aspect sections + unified standard/recomputation/findings/facts/calcs tables
    asp_p = parsed_html["aspects.html"]
    asp_tables = asp_p.tables
    if asp_p.aspect_sections != set(ASPECTS_ORDER):
        errors.append(f"aspects.html 缺少规范六方面章节: {sorted(set(ASPECTS_ORDER) - asp_p.aspect_sections)}")
    for aid in ASPECTS_ORDER:
        if f"aspect-{aid}" not in asp_p.ids:
            errors.append(f"aspects.html 缺少方面锚点 aspect-{aid}")

    # Recomputation table in Aspect I
    recomp_summary_items, _, _ = select_recomputation_summary(baseline)
    exp_recomp_html = [
        (case, m["product"], ax_name, p["version"], fmt_num(p["net"], 6), p["unit"])
        for case, m, _, ax_name, p, _ in recomp_summary_items
    ]
    if exp_recomp_html:
        rows = asp_tables.get("recomputation", [])[1:]
        if len(rows) != len(exp_recomp_html):
            errors.append(f"aspects.html recomputation 行数 {len(rows)} 与底稿 {len(exp_recomp_html)} 不符")
        for row, (case, prod, ax_name, ver_s, net_s, unit) in zip(rows, exp_recomp_html):
            want_axis_col = _norm_ws(f"{ax_name} ({ver_s})")
            if len(row) < 6 or row[0] != case or row[1] != prod or row[3] != want_axis_col or row[4] != net_s or row[5] != _norm_ws(unit):
                errors.append(f"aspects.html recomputation {case}/{ax_name} 数值、版本或单位与底稿不符")

    # Stage coverage in Aspect II
    exp_stage_cov = stage_coverage_rows(audit.get("findings", []))
    st_cov_rows = asp_tables.get("stage-coverage", [])[1:]
    if len(st_cov_rows) != len(exp_stage_cov):
        errors.append(f"aspects.html stage-coverage 行数 {len(st_cov_rows)} 与 6 阶段不符")
    else:
        for row, (_, lbl, cnt, sev, st_lbl) in zip(st_cov_rows, exp_stage_cov):
            if len(row) < 4 or row[0] != lbl or row[1] != str(cnt) or row[2] != sev or row[3] != st_lbl:
                errors.append(f"aspects.html stage-coverage {lbl} 与底稿不符")

    # PEF study & datasets in Aspect III
    uncov_pef = uncovered_pef_study_products(baseline, st)
    exp_pef_study_total = len(st["pef"]["study"]) + len(uncov_pef)
    if exp_pef_study_total:
        rows = asp_tables.get("pef-study", [])[1:]
        if len(rows) != exp_pef_study_total:
            errors.append(f"aspects.html pef-study 行数 {len(rows)} 与底稿 {exp_pef_study_total} 不符")
        for row, exp in zip(rows, st["pef"]["study"]):
            want_dqr = fmt_num(exp["result"].get("dqr"), 5)
            want_band = exp["result"].get("band_label", "—")
            want_band_cell = _norm_ws(f"{fmt_num(exp['result'].get('band'))} · {want_band}")
            want_uncond = "是" if exp["unconditional_eligible"] else "否（受限）"
            cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
            want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
            if (
                len(row) < 8
                or row[0] != _norm_ws(exp["id"])
                or row[1] != _norm_ws(exp.get("product") or "—")
                or row[2] != want_dqr
                or row[3] != want_band_cell
                or row[4] != want_uncond
                or row[5] != str(len(exp["scope_caveats"]))
                or row[6] != str(len(exp["premise_conflicts"]))
                or row[7] != want_cdqr
            ):
                errors.append(f"aspects.html pef-study {exp['id']} DQR/档义/无条件/条件重算与底稿不符")
            if exp["result"].get("dqr") is not None:
                try:
                    float(row[2])
                    exact_v = Fraction(exp["result"]["dqr_fraction"]) if exp["result"].get("dqr_fraction") else float(row[2])
                    if dq.pef_band_label(dq.pef_band(exact_v)) not in row[3]:
                        errors.append(f"aspects.html pef-study {exp['id']} DQR={row[2]} 与印出档义矛盾")
                except (ValueError, TypeError):
                    errors.append(f"aspects.html pef-study {exp['id']} DQR 数值无法解析: {row[2]}")
        for row, (p, is_undeliv) in zip(rows[len(st["pef"]["study"]):], uncov_pef):
            want_lbl = "未交付" if is_undeliv else "未评价"
            want_uncond_u = "否（未交付）" if is_undeliv else "否（未评价）"
            if len(row) < 5 or row[0] != "—" or row[1] != p or row[2] != "—" or row[3] != want_lbl or row[4] != want_uncond_u:
                errors.append(f"aspects.html pef-study 未评产品行 {p} 与预期 {want_lbl} 不符")

    if st["pef"]["datasets"]:
        rows = asp_tables.get("pef-datasets", [])[1:]
        if len(rows) != len(st["pef"]["datasets"]):
            errors.append("aspects.html pef-datasets 行数与底稿不符")
        for row, exp in zip(rows, st["pef"]["datasets"]):
            want_dqr = fmt_num(exp["result"].get("dqr"), 5)
            want_band = exp["result"].get("band_label", "—")
            cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
            want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
            if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[3] != want_dqr or row[4] != want_band or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cdqr:
                errors.append(f"aspects.html pef-datasets {exp['id']} DQR/档义/前提状态/条件重算与底稿不符")

    if st["epa"]["flows"]:
        rows = asp_tables.get("epa-flows", [])[1:]
        if len(rows) != len(st["epa"]["flows"]):
            errors.append("aspects.html epa-flows 行数与底稿不符")
        for row, exp in zip(rows, st["epa"]["flows"]):
            if (
                len(row) < 12
                or row[0] != exp["id"]
                or [row[4], row[5], row[6], row[7], row[8]]
                != [fmt_num(exp["result"].get(k)) for k in ("reliability", "temporal", "geographic", "technological", "collection")]
                or row[9] != format_premise_label(exp["premise_status"])
                or row[10] != str(len(exp["premise_conflicts"]))
                or row[11] != _norm_ws(format_epa_conditional(exp))
            ):
                errors.append(f"aspects.html epa-flows {exp['id']} 评分、冲突数或条件重算与底稿不符")

    if st["epa"]["processes"]:
        rows = asp_tables.get("epa-processes", [])[1:]
        if len(rows) != len(st["epa"]["processes"]):
            errors.append("aspects.html epa-processes 行数与底稿不符")
        for row, exp in zip(rows, st["epa"]["processes"]):
            want_dqi = fmt_num(exp["result"].get("dqi")) if exp["result"].get("dqi") is not None else "边界复核"
            if len(row) < 7 or row[0] != exp["id"] or row[2] != fmt_num(exp["result"].get("score"), 4) or row[3] != want_dqi or row[5] != format_premise_label(exp["premise_status"]) or row[6] != str(len(exp["premise_conflicts"])):
                errors.append(f"aspects.html epa-processes {exp['id']} 得分/DQI/前提状态/冲突数与底稿不符")

    if st["epa"]["reviews"]:
        rows = asp_tables.get("epa-reviews", [])[1:]
        if len(rows) != len(st["epa"]["reviews"]):
            errors.append("aspects.html epa-reviews 行数与底稿不符")
        for row, exp in zip(rows, st["epa"]["reviews"]):
            if len(row) < 7 or row[0] != exp["id"] or row[2] != fmt_num(exp["result"].get("dqi")) or row[5] != format_premise_label(exp["premise_status"]) or row[6] != str(len(exp["premise_conflicts"])):
                errors.append(f"aspects.html epa-reviews {exp['id']} 评审 DQI/前提状态/冲突数与底稿不符")

    if st["ilcd"]["datasets"]:
        rows = asp_tables.get("ilcd-datasets", [])[1:]
        if len(rows) != len(st["ilcd"]["datasets"]):
            errors.append("aspects.html ilcd-datasets 行数与底稿不符")
        for row, exp in zip(rows, st["ilcd"]["datasets"]):
            cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
            want_cdqr = fmt_num(cond_dqr, 4) if cond_dqr is not None else "—"
            if len(row) < 8 or row[0] != _norm_ws(exp["id"]) or row[2] != fmt_num(exp["result"].get("dqr"), 4) or exp["result"]["band"] not in row[5] or row[6] != format_premise_label(exp["premise_status"]) or row[7] != want_cdqr:
                errors.append(f"aspects.html ilcd-datasets {exp['id']} DQR/档位/前提状态/条件重算与底稿不符")

    if st["ecoinvent"]["exchanges"]:
        rows = asp_tables.get("ecoinvent-exchanges", [])[1:]
        if len(rows) != len(st["ecoinvent"]["exchanges"]):
            errors.append("aspects.html ecoinvent-exchanges 行数与底稿不符")
        for row, exp in zip(rows, st["ecoinvent"]["exchanges"]):
            cond_av = ((exp.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance")
            want_cav = fmt_num(cond_av, 6) if cond_av is not None else "—"
            if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[4] != fmt_num(exp["result"]["pedigree"].get("additional_variance"), 6) or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cav:
                errors.append(f"aspects.html ecoinvent-exchanges {exp['id']} 方差/前提状态/条件重算与底稿不符")

    # Normative clauses per aspect in aspects.html
    _norm_def = {"ISO40": "I_significance", "CFP": "II_completeness", "GBCFP": "II_completeness", "FORMAT": "III_data_quality", "TIDAS": "IV_modelling", "EPD": "VI_enterprise_consistency", "REVIEW": "VI_enterprise_consistency"}
    for aid in ASPECTS_ORDER:
        exp_n = []
        for s in st.get("normative", []):
            if not s.get("clauses"):
                if _norm_def.get(s["code"], "II_completeness") == aid:
                    exp_n.append((s["code"], s["depth"], "—", "inapplicable" if not s["applicable"] else "unknown"))
                continue
            for cl in s["clauses"]:
                if cl.get("aspect_id") == aid:
                    exp_n.append((s["code"], s["depth"], cl["clause"], cl["state"]))
        if exp_n:
            rows = asp_tables.get(f"normative-{aid}", [])[1:]
            if len(rows) != len(exp_n):
                errors.append(f"aspects.html normative-{aid} 行数 {len(rows)} 与底稿 {len(exp_n)} 不符")
            else:
                for row, (code, depth, cl, state) in zip(rows, exp_n):
                    if len(row) < 4 or not row[0].startswith(code) or row[1] != depth or not row[2].startswith(cl) or row[3] != state:
                        errors.append(f"aspects.html normative-{aid} {code}/{cl} 深度或状态与底稿不符")
                    if row[1] == "scope_only" and row[3] == "supported":
                        errors.append(f"aspects.html normative-{aid} 出现 scope_only 标为 supported 的违规条款")

    # Premise conflicts table in Appendix A
    if st["premise_conflicts"]:
        rows = asp_tables.get("premise-conflicts", [])[1:]
        if len(rows) != len(st["premise_conflicts"]):
            errors.append("aspects.html premise-conflicts 行数与底稿不符")
        for row, exp in zip(rows, st["premise_conflicts"]):
            if len(row) < 8 or row[0] != exp["family"] or row[2] != str(exp.get("target", "")) or row[3] != str(exp["field"]):
                errors.append(f"aspects.html premise-conflicts {exp.get('target')} 与底稿不符")

    # Facts ledger table in Aspect III
    if audit.get("facts"):
        rows = asp_tables.get("facts", [])[1:]
        if len(rows) != len(audit["facts"]):
            errors.append(f"aspects.html facts 行数 {len(rows)} 与底稿 {len(audit['facts'])} 不符")
        else:
            for row, f in zip(rows, audit["facts"]):
                if len(row) < 6 or row[0] != f["id"] or row[2] != f["fact_type"] or row[4] != format_root_cause(f.get("root_cause")):
                    errors.append(f"aspects.html facts {f['id']} 来源性质或根因与底稿不符")

    # Embedded calculation tables per aspect
    for aid in ASPECTS_ORDER:
        a_calcs = [(cid, c) for cid, c in sorted(audit.get("calculations", {}).items()) if c.get("aspect") == aid]
        if a_calcs:
            rows = asp_tables.get(f"calcs-{aid}", [])[1:]
            if len(rows) != len(a_calcs):
                errors.append(f"aspects.html calcs-{aid} 行数 {len(rows)} 与底稿 {len(a_calcs)} 不符")
            else:
                for row, (cid, c) in zip(rows, a_calcs):
                    if len(row) < 5 or row[0] != cid or row[3] != c["status"]:
                        errors.append(f"aspects.html calcs-{aid} {cid} 状态与底稿不符")

    # Registered independent verification scripts appendix
    if scripts:
        rows = asp_tables.get("scripts", [])[1:]
        if len(rows) != len(scripts):
            errors.append(f"aspects.html scripts 行数 {len(rows)} 与底稿 {len(scripts)} 不符")
        else:
            for row, (sid, sc) in zip(rows, sorted(scripts.items())):
                if len(row) < 4 or row[0] != sid or sc["script_sha256"][:12] not in row[3]:
                    errors.append(f"aspects.html scripts {sid} 与底稿不符")

    # Findings tables per aspect
    for aid in ASPECTS_ORDER:
        af = audit["aspects"][aid].get("findings", [])
        if af:
            rows = asp_tables.get(f"findings-{aid}", [])[1:]
            if len(rows) != len(af):
                errors.append(f"aspects.html findings-{aid} 行数 {len(rows)} 与底稿 {len(af)} 不符")
            else:
                for row, f in zip(rows, af):
                    if len(row) < 8 or row[0] != f["id"] or row[4] != f.get("status", "") or row[5] != f.get("severity", "") or row[7] != format_root_cause(f.get("root_cause")):
                        errors.append(f"aspects.html findings-{aid} {f['id']} 状态/严重度/根因与底稿不符")
                    if not legacy_layout:
                        detail = f.get("summary") or ""
                        if f.get("limitation"):
                            detail += " 局限 " + f["limitation"]
                        if f.get("remediation_action"):
                            detail += " 下一步 " + f["remediation_action"]
                        if len(row) < 9 or row[8] != _norm_ws(detail):
                            errors.append(f"aspects.html findings-{aid} {f['id']} 发现、局限或建议与底稿不符")

    # aspects.md
    asp_md_text = (root / "aspects.md").read_text(encoding="utf-8")
    _check_legacy_text_leakage("aspects.md", asp_md_text, md_errors)
    for aid in ASPECTS_ORDER:
        meta = ASPECTS_META[aid]
        want_heading = f"## {meta['code']}. {meta['title']} ({aid})"
        if want_heading not in asp_md_text:
            md_errors.append(f"aspects.md 缺少方面章节标题: {want_heading}")
    asp_md_tables = _parse_md_tables(asp_md_text)

    if exp_recomp_html:
        _, md_rec_rows = _find_md_table(asp_md_tables, ["算例", "产品", "影响类别", "净值"])
        if md_rec_rows is None or len(md_rec_rows) != len(exp_recomp_html):
            md_errors.append("aspects.md 缺少原生矩阵复算表或行数与底稿不符")
        else:
            for row, (case, prod, ax_name, ver_s, net_s, unit) in zip(md_rec_rows, exp_recomp_html):
                if len(row) < 7 or row[0] != case or row[1] != prod or row[3] != _norm_ws(ax_name) or row[4] != _norm_ws(ver_s) or row[5] != net_s or row[6] != _norm_ws(unit):
                    md_errors.append(f"aspects.md recomputation {case}/{ax_name} 与底稿不符")

    _, md_sc_rows = _find_md_table(asp_md_tables, ["生命周期阶段", "审计发现数", "最高严重度", "核查状态"])
    if md_sc_rows is None or len(md_sc_rows) != len(exp_stage_cov):
        md_errors.append("aspects.md 缺少六阶段核查覆盖总览表或行数不符")
    else:
        for row, (_, lbl, cnt, sev, st_lbl) in zip(md_sc_rows, exp_stage_cov):
            if len(row) < 4 or row[0] != lbl or row[1] != str(cnt) or row[2] != sev or row[3] != st_lbl:
                md_errors.append(f"aspects.md 六阶段核查覆盖 {lbl} 与底稿不符")

    if exp_pef_study_total:
        _, md_ps_rows = _find_md_table(asp_md_tables, ["研究/产品", "研究 DQR", "档义", "无条件适用"])
        if md_ps_rows is None or len(md_ps_rows) != exp_pef_study_total:
            md_errors.append("aspects.md 缺少 PEF 研究级 DQR 表或行数与底稿不符")
        else:
            for row, exp in zip(md_ps_rows, st["pef"]["study"]):
                want_dqr = fmt_num(exp["result"].get("dqr"), 5)
                want_band = exp["result"].get("band_label", "—")
                want_uncond = "是" if exp["unconditional_eligible"] else "否"
                cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
                if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[2] != want_dqr or row[4] != want_band or row[5] != want_uncond or row[8] != want_cdqr:
                    md_errors.append(f"aspects.md PEF study {exp['id']} 与底稿不符")
            for row, (p, is_undeliv) in zip(md_ps_rows[len(st["pef"]["study"]):], uncov_pef):
                want_lbl = "未交付" if is_undeliv else "未评价"
                if len(row) < 6 or row[0] != "—" or row[1] != p or row[2] != "—" or row[4] != want_lbl or row[5] != "否":
                    md_errors.append(f"aspects.md PEF study 未评产品行 {p} 与预期 {want_lbl} 不符")

    if st["epa"]["flows"]:
        _, md_ef_rows = _find_md_table(asp_md_tables, ["流编号", "原卡来源", "前提冲突数", "条件重算变化"])
        if md_ef_rows is None or len(md_ef_rows) != len(st["epa"]["flows"]):
            md_errors.append("aspects.md 缺少 EPA 流级 DQI 表或行数与底稿不符")
        else:
            for row, exp in zip(md_ef_rows, st["epa"]["flows"]):
                if len(row) < 12 or row[0] != exp["id"] or row[9] != format_premise_label(exp["premise_status"]) or row[10] != str(len(exp["premise_conflicts"])) or row[11] != _norm_ws(format_epa_conditional(exp)):
                    md_errors.append(f"aspects.md EPA flow {exp['id']} 与底稿不符")

    if st["ilcd"]["datasets"]:
        _, md_il_rows = _find_md_table(asp_md_tables, ["数据集", "ILCD DQR", "档位", "前提状态"])
        if md_il_rows is None or len(md_il_rows) != len(st["ilcd"]["datasets"]):
            md_errors.append("aspects.md 缺少 ILCD 表或行数与底稿不符")
        else:
            for row, exp in zip(md_il_rows, st["ilcd"]["datasets"]):
                if len(row) < 8 or row[0] != _norm_ws(exp["id"]) or row[2] != fmt_num(exp["result"].get("dqr"), 4) or row[5] != exp["result"]["band"] or row[7] != format_premise_label(exp["premise_status"]):
                    md_errors.append(f"aspects.md ILCD {exp['id']} 与底稿不符")

    if st["ecoinvent"]["exchanges"]:
        _, md_ec_rows = _find_md_table(asp_md_tables, ["交换", "附加方差", "传播状态", "条件重算附加方差"])
        if md_ec_rows is None or len(md_ec_rows) != len(st["ecoinvent"]["exchanges"]):
            md_errors.append("aspects.md 缺少 ecoinvent 表或行数与底稿不符")
        else:
            for row, exp in zip(md_ec_rows, st["ecoinvent"]["exchanges"]):
                if len(row) < 8 or row[0] != _norm_ws(exp["id"]) or row[4] != fmt_num(exp["result"]["pedigree"].get("additional_variance"), 6) or row[7] != format_premise_label(exp["premise_status"]):
                    md_errors.append(f"aspects.md ecoinvent {exp['id']} 与底稿不符")

    # Verify normative scope_only honesty across all normative tables in aspects.md
    for hdrs, trows in asp_md_tables:
        if {"标准", "核查深度", "条款", "状态"} <= set(hdrs):
            idx_d = hdrs.index("核查深度")
            idx_s = hdrs.index("状态")
            for row in trows:
                if len(row) > max(idx_d, idx_s) and row[idx_d] == "scope_only" and row[idx_s] == "supported":
                    md_errors.append("aspects.md 出现 scope_only 标为 supported 的违规条款")

    # Verify facts table in aspects.md (parity with aspects.html)
    if audit.get("facts"):
        _, md_fact_rows = _find_md_table(asp_md_tables, ["事实编号", "对象", "来源性质", "声称证据层级", "根因分类"])
        if md_fact_rows is None or len(md_fact_rows) != len(audit["facts"]):
            md_errors.append("aspects.md 缺少核实事实台账表或行数与底稿不符")
        else:
            for row, f in zip(md_fact_rows, audit["facts"]):
                if (
                    len(row) < 6
                    or row[0] != _norm_ws(f["id"])
                    or row[2] != _norm_ws(f["fact_type"])
                    or row[3] != _norm_ws(f.get("evidence_level_claimed") or "—")
                    or row[4] != _norm_ws(format_root_cause(f.get("root_cause")))
                    or row[5] != _norm_ws(f.get("summary") or "")
                ):
                    md_errors.append(f"aspects.md facts {f['id']} 来源性质、证据层级、根因或摘要与底稿不符")

    # Verify per-aspect findings tables in aspects.md (parity with aspects.html)
    asp_md_sections = {}
    cur_aid = None
    heading_to_aid = {
        f"## {ASPECTS_META[aid]['code']}. {ASPECTS_META[aid]['title']} ({aid})": aid
        for aid in ASPECTS_ORDER
    }
    for raw_ln in asp_md_text.splitlines():
        stripped = raw_ln.strip()
        if stripped in heading_to_aid:
            cur_aid = heading_to_aid[stripped]
            asp_md_sections[cur_aid] = []
        elif stripped.startswith("## "):
            cur_aid = None
        elif cur_aid is not None:
            asp_md_sections[cur_aid].append(raw_ln)

    for aid in ASPECTS_ORDER:
        af = audit["aspects"][aid].get("findings", [])
        if af:
            sec_tables = _parse_md_tables("\n".join(asp_md_sections.get(aid, [])))
            _, md_f_rows = _find_md_table(sec_tables, ["编号", "生命周期阶段", "状态", "严重度", "根因分类", "核查发现"])
            if md_f_rows is None or len(md_f_rows) != len(af):
                md_errors.append(f"aspects.md findings-{aid} 行数与底稿 {len(af)} 不符")
            else:
                for row, f in zip(md_f_rows, af):
                    if (
                        len(row) < 9
                        or row[0] != _norm_ws(f["id"])
                        or row[4] != _norm_ws(f.get("status", ""))
                        or row[5] != _norm_ws(f.get("severity", ""))
                        or row[6] != format_impact_share(f.get("impact_share_est"))
                        or row[7] != format_root_cause(f.get("root_cause"))
                        or row[8] != _norm_ws(f.get("summary") or "")
                        or (not legacy_layout and row[9:11] != [
                            _norm_ws(f.get("limitation") or "—"), _norm_ws(f.get("remediation_action") or "—")
                        ])
                    ):
                        md_errors.append(f"aspects.md findings-{aid} {f['id']} 状态/严重度/根因/摘要与底稿不符")


def _intervention_cells(chain_id, hi):
    return [
        chain_id, _norm_ws(" / ".join(p for p in (hi.get("version"), hi.get("at")) if p) or "—"),
        _norm_ws(hi.get("actor") or "用户/人工介入"), _norm_ws(hi.get("intervention")),
        _norm_ws(hi.get("response") or "—"), format_human_landed_label(hi),
    ]


def _verify_decisions(root, parsed_html, dec, exp_hi_flat, errors, md_errors):
    # decisions.html (summary table + full prose + HITL + replay execution cross-check)
    if dec and dec.get("chains"):
        from ..decisions import _is_model_structure_ref, _is_verified_execution_event

        dec_parser = parsed_html["decisions.html"]
        replay_excerpts = parsed_html["evidence/replay.html"].excerpts_by_id

        def _replay_confirms_history_exec(rr):
            if rr.get("source") != "history":
                return False
            if "exec_proof" in rr and rr["exec_proof"] is not True:
                return False
            k = rr.get("kind")
            if k in ("handle_text", "handle_json"):
                return True
            raw_ex = replay_excerpts.get(ev_anchor(rr.get("ref", "")))
            if not raw_ex:
                return False
            try:
                obj = json.loads(raw_ex)
            except ValueError:
                return False
            if k == "event":
                pos = obj.get("position")
                ctx = obj.get("context") if isinstance(obj.get("context"), dict) else {}
                ev = ctx.get(pos) if pos in ctx else obj.get("entry")
                return isinstance(ev, dict) and bool(ev.get("tool") or ev.get("call")) and _is_verified_execution_event(ev)
            if k == "event_range":
                evs = obj.get("events") if isinstance(obj.get("events"), dict) else {}
                return any(isinstance(ev, dict) and bool(ev.get("tool") or ev.get("call")) and _is_verified_execution_event(ev) for ev in evs.values())
            return False

        def _verified_ref_with_replay(rr):
            src = rr.get("source")
            if src == "script":
                return True
            if src in ("native", "baseline"):
                alias, _, pos = rr.get("ref", "").partition("#")
                return _is_model_structure_ref(alias, pos)
            if src == "history":
                return _replay_confirms_history_exec(rr)
            return False

        rows = dec_parser.tables.get("decisions", [])[1:]
        if len(rows) != len(dec["chains"]):
            errors.append(f"decisions.html 决策链汇总行数 {len(rows)} 与底稿不符")
        for row, ch in zip(rows, dec["chains"]):
            want_impl = format_impl_label(ch["implementation"])
            if len(row) < 8 or row[0] != ch["id"] or row[4] != want_impl or row[7] != str(len(ch["refs"])):
                errors.append(f"decisions.html 决策链 {ch['id']} 落地状态或引用数与底稿不符")
            if dec_parser.chain_fields.get(f"{ch['id']}:context") != _norm_ws(ch["context"]):
                errors.append(f"decisions.html 决策链 {ch['id']} 背景正文与底稿不符")
            if dec_parser.chain_fields.get(f"{ch['id']}:decision") != _norm_ws(ch["decision"]):
                errors.append(f"decisions.html 决策链 {ch['id']} 最终决定正文与底稿不符")
            if ch.get("evolution"):
                evo_txt = dec_parser.chain_fields.get(f"{ch['id']}:evolution", "")
                for step in ch["evolution"]:
                    if _norm_ws(step["summary"]) not in evo_txt or (step.get("version") and _norm_ws(step["version"]) not in evo_txt):
                        errors.append(f"decisions.html 决策链 {ch['id']} 跨版本演进脉络与底稿不符")
                        break
            if ch.get("human_interventions"):
                hi_card_txt = dec_parser.chain_fields.get(f"{ch['id']}:human", "")
                for hi in ch["human_interventions"]:
                    want_h_lbl = format_human_landed_label(hi)
                    if (
                        _norm_ws(hi.get("actor") or "用户/人工介入") not in hi_card_txt
                        or _norm_ws(hi["intervention"]) not in hi_card_txt
                        or want_h_lbl not in hi_card_txt
                        or (hi.get("response") and _norm_ws(hi["response"]) not in hi_card_txt)
                    ):
                        errors.append(f"decisions.html 决策链 {ch['id']} 卡片内人工介入明细与底稿不符")
                        break
            if ch["implementation"]["status"] == "model_updated" and ch["implementation"].get("execution_verified") is True:
                if not any(_verified_ref_with_replay(rr) for rr in ch.get("resolved_refs", [])):
                    errors.append(f"decisions 链 {ch['id']} 宣称 execution_verified=True 但历史回放与模型引用均未证实执行落地")
            for idx_h, hi in enumerate(ch.get("human_interventions", []), 1):
                if hi.get("landed") == "model_updated" and hi.get("execution_verified") is True:
                    hi_ok = any(_verified_ref_with_replay(rr) for rr in hi.get("resolved_refs", []))
                    inh_ok = (
                        ch["implementation"]["status"] == "model_updated"
                        and ch["implementation"].get("execution_verified") is True
                        and bool(hi.get("resolved_refs"))
                        and any(_verified_ref_with_replay(rr) for rr in ch.get("resolved_refs", []))
                    )
                    if not (hi_ok or inh_ok):
                        errors.append(f"decisions 链 {ch['id']} 人工介入 #{idx_h} 宣称 execution_verified=True 但回放/模型引用未证实执行落地")
        if exp_hi_flat:
            hi_rows_h = dec_parser.tables.get("human-interventions", [])[1:]
            if len(hi_rows_h) != len(exp_hi_flat):
                errors.append(f"decisions.html 人工介入核查表行数 {len(hi_rows_h)} 与底稿 {len(exp_hi_flat)} 不符")
            else:
                for row, (cid, hi) in zip(hi_rows_h, exp_hi_flat):
                    want_refs = _norm_ws("".join(hi.get("refs") or []) or "—")
                    got_refs_compact = _norm_ws(row[6]).replace(" ", "") if len(row) >= 7 else ""
                    if row[:6] != _intervention_cells(cid, hi) or got_refs_compact != want_refs.replace(" ", ""):
                        errors.append(f"decisions.html 人工介入 {cid} 全列内容与底稿不符")

    # decisions.md
    dec_md_text = (root / "decisions.md").read_text(encoding="utf-8")
    _check_legacy_text_leakage("decisions.md", dec_md_text, md_errors)
    if dec and dec.get("chains"):
        dec_md_tables = _parse_md_tables(dec_md_text)
        _, md_dec_rows = _find_md_table(dec_md_tables, ["编号", "决策议题", "落地状态", "引用数"])
        if md_dec_rows is None or len(md_dec_rows) != len(dec["chains"]):
            md_errors.append("decisions.md 缺少决策链汇总表或行数与底稿不符")
        else:
            for row, ch in zip(md_dec_rows, dec["chains"]):
                if len(row) < 8 or row[0] != ch["id"] or row[4] != format_impl_label(ch["implementation"]) or row[7] != str(len(ch["refs"])):
                    md_errors.append(f"decisions.md 决策链 {ch['id']} 落地状态或引用数与底稿不符")
        if exp_hi_flat:
            _, hi_md_rows = _find_md_table(dec_md_tables, ["决策编号", "介入主体", "人工纠偏/补充内容", "最终落地状态"])
            if hi_md_rows is None or len(hi_md_rows) != len(exp_hi_flat):
                md_errors.append("decisions.md 缺少人工介入核查总览表或行数与底稿不符")
            else:
                for row, (cid, hi) in zip(hi_md_rows, exp_hi_flat):
                    want_refs = _norm_ws(", ".join(hi.get("refs") or []) or "—")
                    if row[:7] != [*_intervention_cells(cid, hi), want_refs]:
                        md_errors.append(f"decisions.md 人工介入 {cid} 全列内容与底稿不符")
        sections = {}
        cur_cid = None
        for raw_ln in dec_md_text.splitlines():
            ln = raw_ln.strip()
            if ln.startswith("## "):
                cur_cid = ln[3:].split(" · ", 1)[0].strip()
                sections[cur_cid] = []
            elif cur_cid is not None:
                sections[cur_cid].append(ln)
        for ch in dec["chains"]:
            sec_lines = sections.get(ch["id"], [])
            want_ctx = f"- **当时背景与已知信息**：{_norm_ws(ch['context'])}"
            want_dec = f"- **最终决定**：{_norm_ws(ch['decision'])}"
            if want_ctx not in sec_lines:
                md_errors.append(f"decisions.md 决策链 {ch['id']} 背景正文与底稿不符")
            if want_dec not in sec_lines:
                md_errors.append(f"decisions.md 决策链 {ch['id']} 最终决定正文与底稿不符")
            if ch.get("evolution"):
                evo_parts = []
                for step in ch["evolution"]:
                    tag = " / ".join(p for p in (step.get("version"), step.get("at"), step.get("actor")) if p)
                    r_txt = f" [{', '.join(step['refs'])}]" if step.get("refs") else ""
                    evo_parts.append(f"{f'[{tag}] ' if tag else ''}{_norm_ws(step['summary'])}{r_txt}")
                want_evo = f"- **跨版本演进脉络**：{' → '.join(evo_parts)}"
                if want_evo not in sec_lines:
                    md_errors.append(f"decisions.md 决策链 {ch['id']} 跨版本演进脉络与底稿不符")
            if ch.get("human_interventions"):
                hi_parts = []
                for hi in ch["human_interventions"]:
                    when = " / ".join(p for p in (hi.get("version"), hi.get("at")) if p)
                    r_txt = f" [{', '.join(hi['refs'])}]" if hi.get("refs") else ""
                    resp = f"；响应：{_norm_ws(hi['response'])}" if hi.get("response") else ""
                    hi_parts.append(
                        f"{_norm_ws(hi.get('actor') or '用户')}{f'（{when}）' if when else ''}：{_norm_ws(hi['intervention'])}{resp} → {format_human_landed_label(hi)}{r_txt}"
                    )
                want_hi = f"- **人工介入（Human-in-the-Loop）**：{'；'.join(hi_parts)}"
                if want_hi not in sec_lines:
                    md_errors.append(f"decisions.md 决策链 {ch['id']} 人工介入正文与底稿不符")
