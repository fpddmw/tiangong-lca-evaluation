"""Hard Invariant 3: Independent v7 Report Readback Verification.

Independently parses emitted HTML (via stdlib HTMLParser), Markdown (GFM pipe tables),
all 6 standardized flat CSVs + optional detail CSVs (every header & column), standalone
remediation_backlog.json, AND evidence/record.json internal scientific invariants —
NEVER trusts manifest table lists or re-runs the renderer.

Catches both post-seal tampering AND pre-seal renderer corruption across:
  - manifest.json SHA-256 of EVERY file (rejects missing, tampered, extra, symlinked, or legacy files)
  - evidence/record.json internal invariants & edition digest
  - remediation_backlog.json triple-sync with record.json["audit"]["remediation_backlog"] and tables/gaps-backlog.csv
  - Hard Invariant 1 (fact-to-standard premise conflicts & conditional rescores, normative scope_only honesty)
  - Hard Invariant 2 (no illegal 'met' claim with blockers, no scope_only escalation, zero L1–L4 legacy leakage)
  - All 6 standardized flat CSV tables + populated standard/HITL detail CSVs (including exact band math laws)
  - All 3 HTML books & all 3 Markdown books (6-aspect headings, core tables, figures, findings, decisions prose)
  - All forward AND return HTML anchors + source file links + non-empty excerpts
"""

from collections import Counter, defaultdict
import csv
from fractions import Fraction
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote

from .. import EVALUATOR_VERSION
from ..analysis import data_quality as dq
from ..audit_check import (
    CLAIM_STATUSES,
    _build_remediation_backlog,
    _claim_blockers,
    _norm_text,
)
from ..baseline import resolve_axis_name
from ..frozen import sha
from ..inputs import COMPARISON_FIELDS, digest
from ..standards_eval import (
    ASPECTS_META,
    ASPECTS_ORDER,
    FACT_TO_ECO_RELIABILITY,
    _fact_years,
    _index_facts,
    _matched_facts,
    _reconcile_epa_flow,
    _reconcile_ilcd,
    load_standards_registry,
    reconcile_fact_evidence_levels,
)
from .figures import fmt_num
from .locations import collect_cited_doc_aliases, collect_cited_refs, ev_anchor
from .tables import (
    ASPECTS_STANDARDS_HEADERS,
    DECISIONS_EFFORT_HEADERS,
    DECLARED_CLAIMS_HEADERS,
    FACTS_PREMISES_HEADERS,
    GAPS_BACKLOG_HEADERS,
    RECOMPUTATION_HEADERS,
    build_aspects_standards_rows,
    build_pef_chart_rows,
    count_chain_history_events,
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
    infer_decision_aspect,
    select_primary_chart_series,
    select_recomputation_summary,
    stage_coverage_rows,
    uncovered_pef_study_products,
)

REQUIRED_CORE_FILES = (
    "manifest.json",
    "style.css",
    "index.html",
    "aspects.html",
    "decisions.html",
    "report.md",
    "aspects.md",
    "decisions.md",
    "remediation_backlog.json",
    "evidence/record.json",
    "evidence/locations.html",
    "evidence/replay.html",
    "tables/aspects-standards.csv",
    "tables/recomputation.csv",
    "tables/gaps-backlog.csv",
    "tables/facts-premises.csv",
    "tables/declared-claims.csv",
    "tables/decisions-effort.csv",
)

FORBIDDEN_LEGACY_FILES = (
    "standards.html",
    "technical.html",
    "standards.md",
    "technical.md",
    "tables/use-matrix.csv",
    "tables/lifecycle-audit.csv",
    "tables/standards-summary.csv",
)

LEGACY_VERDICT_PHRASES = (
    "L1 可用",
    "L2 有条件可用",
    "L3 待补强",
    "L4 已证实缺陷",
)
LEGACY_VERDICT_CELL_RE = re.compile(r"(?<![#/A-Za-z0-9_-])(?:L[1-4]|V[1-4])(?![A-Za-z0-9_-])")

CSV_FIELD_CAP = 16 * 1024 * 1024


def _strict_json(path):
    def reject_const(tok):
        raise ValueError(f"non-finite JSON constant {tok}")

    return json.loads(Path(path).read_bytes(), parse_constant=reject_const)


def _read_csv(path):
    prev = csv.field_size_limit()
    try:
        csv.field_size_limit(CSV_FIELD_CAP)
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            return list(reader.fieldnames or []), list(reader)
    finally:
        csv.field_size_limit(prev)


def _close(a, b, rel=1e-12, abs_tol=1e-12):
    if a in ("", None) and b in ("", None):
        return True
    if a == "None" or b == "None":
        return False
    try:
        fa, fb = float(a), float(b)
    except (ValueError, TypeError):
        return False
    if not (math.isfinite(fa) and math.isfinite(fb)):
        return False
    return math.isclose(fa, fb, rel_tol=rel, abs_tol=abs_tol)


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


def _check_csv_schema(name, fieldnames, expected_headers, rows, expected_len, errors):
    if fieldnames != expected_headers:
        errors.append(f"{name} 表头不匹配: got={fieldnames}, expected={expected_headers}")
        return False
    if len(rows) != expected_len:
        errors.append(f"{name} 行数 {len(rows)} 与底稿 {expected_len} 不符")
        return False
    for idx, row in enumerate(rows, 1):
        if None in row or any(v is None for v in row.values()):
            errors.append(f"{name} 第 {idx} 行列数与表头不匹配（多列或截断）")
            return False
    return True


def _reverify_hard_invariant_1(audit, st, errors):
    """Independently re-verify Hard Invariant 1 (fact-to-standard premise reconciliation & normative honesty)."""
    facts = audit.get("facts", [])
    known_fact_ids = {f["id"] for f in facts if isinstance(f, dict) and f.get("id")}
    try:
        by_id, by_object = _index_facts(facts)
    except ValueError as exc:
        errors.append(f"record.json facts 索引校验失败: {exc}")
        return

    # 1. PEF study unconditional eligibility, derivation chain & >10% proxy-cap guard
    ds_map = {ds.get("id"): ds for ds in st["pef"]["datasets"] if ds.get("id")}
    breach_prods = {
        ds.get("product")
        for ds in st["pef"]["datasets"]
        if ds.get("result", {}).get("state") == "limit_exceeded" and ds.get("result", {}).get("limit") == 0.10
    }
    for s in st["pef"]["study"]:
        s_res = s.get("result", {})
        s_state = s_res.get("state")
        if s.get("unconditional_eligible") and (
            s.get("scope_caveats") or s.get("premise_conflicts") or s_state != "computed"
        ):
            errors.append(f"record.json PEF study {s.get('id')} 存在缺口/冲突/未算却标为 unconditional_eligible=True")
        derived_ids = s.get("derived_from_datasets") or []
        if s_state == "computed":
            if not derived_ids or not all(
                did in ds_map and ds_map[did].get("result", {}).get("state") != "unresolved" and "dqr" in ds_map[did].get("result", {})
                for did in derived_ids
            ):
                errors.append(f"record.json PEF study {s.get('id')} 缺少有效的底层数据集派生链却输出 computed DQR")
            if any(
                str(c.get("id", "")).startswith(("unlinked-", "unresolved-ds-", "omitted-proxy-cap-"))
                for c in s.get("scope_caveats", [])
            ):
                errors.append(f"record.json PEF study {s.get('id')} 含未关联/未解/代理超限缺口却输出 computed DQR")
        elif s_res.get("dqr") is not None or s_res.get("band") is not None:
            errors.append(f"record.json PEF study {s.get('id')} 状态非 computed 却残留 DQR/band")
        sp = s.get("product")
        if (None in breach_prods or (sp is not None and sp in breach_prods)) and s_state == "computed":
            errors.append(f"record.json PEF study {s.get('id')} 同产品或全企业存在非 EF 代理超限 (>10%) 却输出 computed DQR")

    # 2. matched_facts_count / matched_fact_ids / premise_status across all quantitative families
    for fam, key in (
        ("pef", "datasets"),
        ("epa", "flows"),
        ("epa", "processes"),
        ("epa", "reviews"),
        ("ilcd", "datasets"),
        ("ecoinvent", "exchanges"),
    ):
        for rec in st[fam][key]:
            has_pc = bool(rec.get("premise_conflicts"))
            matched_n = rec.get("matched_facts_count")
            matched_ids = rec.get("matched_fact_ids")
            conflict_fids = {c["fact_id"] for c in rec.get("premise_conflicts", []) if c.get("fact_id")}
            if (
                type(matched_n) is not int
                or matched_n < 0
                or matched_n > len(known_fact_ids)
                or matched_n < len(conflict_fids)
            ):
                errors.append(f"record.json {fam}.{key} {rec.get('id')} matched_facts_count={matched_n!r} 无效或与 facts/conflicts 矛盾")
                continue
            if matched_ids is not None:
                if (
                    not isinstance(matched_ids, list)
                    or len(matched_ids) != matched_n
                    or len(set(matched_ids)) != matched_n
                    or not set(matched_ids) <= known_fact_ids
                    or not conflict_fids <= set(matched_ids)
                ):
                    errors.append(f"record.json {fam}.{key} {rec.get('id')} matched_fact_ids 与 facts 或 matched_facts_count 不符")
            want_ps = "conflict" if has_pc else ("no_conflict_found" if matched_n > 0 else "unverified")
            if rec.get("premise_status") != want_ps:
                errors.append(f"record.json {fam}.{key} {rec.get('id')} premise_status={rec.get('premise_status')} 与核实事实/冲突明细不符 (应为 {want_ps})")

    # 3. Direct re-reconciliation against facts (catches deleting premise_conflicts inside record.json!)
    for rec in st["epa"]["flows"]:
        entry_stub = dict(
            rec.get("card_input") or {},
            id=rec.get("id"),
            target=rec.get("target"),
            basis=rec.get("basis") or "reverify",
            fact_ids=list(rec.get("matched_fact_ids") or []),
            root_cause=rec.get("root_cause"),
        )
        matched = _matched_facts(entry_stub, by_id, by_object, rec.get("target"), rec.get("id"), rec.get("process"))
        exp_confs, exp_cond = _reconcile_epa_flow(entry_stub, rec.get("result") or {}, matched)
        if len(exp_confs) != len(rec.get("premise_conflicts") or []):
            errors.append(f"record.json EPA flow {rec.get('id')} 前提冲突数 ({len(rec.get('premise_conflicts') or [])}) 与事实重对账 ({len(exp_confs)}) 不符")
        if bool(exp_cond) != bool(rec.get("conditional_result")):
            errors.append(f"record.json EPA flow {rec.get('id')} 条件重算状态与事实重对账不符")
        elif exp_cond and rec.get("conditional_result"):
            if exp_cond["result"] != rec["conditional_result"].get("result"):
                errors.append(f"record.json EPA flow {rec.get('id')} 条件重算结果与事实重对账不符")

    for rec in st["ilcd"]["datasets"]:
        entry_stub = dict(
            id=rec.get("id"),
            target=rec.get("target"),
            ratings=rec.get("ratings") or {},
            basis=rec.get("basis") or {},
            fact_ids=list(rec.get("matched_fact_ids") or []),
            root_cause=rec.get("root_cause"),
        )
        matched = _matched_facts(entry_stub, by_id, by_object, rec.get("target"), rec.get("id"))
        exp_confs, exp_cond = _reconcile_ilcd(entry_stub, matched)
        if len(exp_confs) != len(rec.get("premise_conflicts") or []):
            errors.append(f"record.json ILCD dataset {rec.get('id')} 前提冲突数与事实重对账不符")
        if bool(exp_cond) != bool(rec.get("conditional_result")):
            errors.append(f"record.json ILCD dataset {rec.get('id')} 条件重算状态与事实重对账不符")
        elif exp_cond and rec.get("conditional_result"):
            if not _close(exp_cond["result"].get("dqr"), (rec["conditional_result"].get("result") or {}).get("dqr")):
                errors.append(f"record.json ILCD dataset {rec.get('id')} 条件重算 DQR 与事实重对账不符")

    for rec in st["ecoinvent"]["exchanges"]:
        entry_stub = dict(fact_ids=list(rec.get("matched_fact_ids") or []))
        matched = _matched_facts(entry_stub, by_id, by_object, rec.get("target"), rec.get("id"))
        ratings = rec.get("ratings") or {}
        orig_rel = ratings.get("reliability")
        orig_tech = ratings.get("technology")
        orig_geo = ratings.get("geographic")
        orig_temp = ratings.get("temporal")
        must_conflict = rec.get("exchange_type") == "reference_product"
        for fact in matched:
            ftype = fact.get("fact_type")
            if ftype == "missing" or (ftype == "unknown" and orig_rel == 1):
                must_conflict = True
            min_rel = FACT_TO_ECO_RELIABILITY.get(ftype)
            if ftype == "verified_calculation" and fact.get("independent_verified") is True:
                min_rel = 1
            elif ftype == "metered" and fact.get("independent_verified") is False:
                min_rel = 2
            elif min_rel == 2 and fact.get("independent_verified") is False:
                min_rel = 3
            if min_rel and orig_rel is not None and orig_rel < min_rel:
                must_conflict = True
            if ftype == "industry_proxy" and orig_tech == 1:
                must_conflict = True
            if fact.get("geography_match") in ("related2", "related_more", "different") and orig_geo == 1:
                must_conflict = True
            fy = _fact_years(fact)
            if fy is not None and fy > 3 and orig_temp == 1:
                must_conflict = True
        if must_conflict and not rec.get("premise_conflicts"):
            errors.append(f"record.json ecoinvent exchange {rec.get('id')} 与核实事实存在前提冲突但 premise_conflicts 被清空")

    # 3b. Direct re-reconciliation of fact evidence_level_claimed (E1-E5) vs fact_type
    exp_fpc = reconcile_fact_evidence_levels(facts)
    got_st_fpc = st.get("fact_provenance_conflicts")
    got_au_fpc = audit.get("fact_provenance_conflicts")
    if got_st_fpc != exp_fpc or (got_au_fpc is not None and got_au_fpc != exp_fpc):
        errors.append(
            f"record.json fact_provenance_conflicts ({len(got_st_fpc or [])}) 与事实证据层级重对账 ({len(exp_fpc)}) 不符"
        )

    # 4. Normative scope_only honesty against standards/sources.json
    reg = load_standards_registry()
    for ns in st.get("normative", []):
        meta_s = reg.get(ns.get("code"), {})
        if meta_s.get("class") == "仅范围" and ns.get("depth") == "full_text_verified" and not ns.get("authorized_text_refs"):
            errors.append(f"record.json 规范 {ns.get('code')} 缺少授权正文引用却标为 full_text_verified")
        for cl in ns.get("clauses", []):
            if ns.get("depth") == "scope_only" and cl.get("state") == "supported":
                errors.append(f"record.json 规范 {ns.get('code')}/{cl.get('clause')} 缺正文却标为 supported")


_PRE_72 = ("7.0.0", "7.1.0")


def _reverify_hard_invariant_2(record, audit, st, errors):
    """Independently re-verify Hard Invariant 2 (no illegal 'met', no scope_only escalation, zero legacy L1–L4)."""
    if "verdicts" in audit:
        errors.append("record.json 残留已废除的 L1–L4 verdicts 字段（违反 v7 契约）")
    if "lifecycle_audit" in audit:
        errors.append("record.json 残留已废除的 lifecycle_audit 字段（违反 v7 契约）")

    intake = record["intake"]
    baseline = record["baseline"]
    findings = audit.get("findings", [])
    calcs = audit.get("calculations", {})
    facts = audit.get("facts", [])
    legacy = audit.get("evaluator_version") in _PRE_72
    claims = audit.get("declared_claims", [])
    cdenom = audit.get("claims_denominator", {})

    frozen_claims = {c["id"]: c for c in intake.get("declared_claims", [])}
    answered_ids = [c["id"] for c in claims if c.get("id") in frozen_claims]
    exp_unanswered = [cid for cid in frozen_claims if cid not in set(answered_ids)]

    if cdenom.get("expected") != len(frozen_claims):
        errors.append("record.json claims_denominator.expected 与 intake.declared_claims 数量不符")
    if cdenom.get("answered") != len(answered_ids):
        errors.append("record.json claims_denominator.answered 与已作答冻结声明数不符")
    if sorted(cdenom.get("unanswered") or []) != sorted(exp_unanswered):
        errors.append("record.json claims_denominator.unanswered 与冻结声明核对不符")
    if cdenom.get("total_claims") != len(claims):
        errors.append("record.json claims_denominator.total_claims 与 declared_claims 数量不符")

    undeliv_set = set(baseline.get("products", {}).get("undelivered", []))
    for cl in claims:
        cid = cl.get("id")
        c_status = cl.get("status")
        if c_status not in CLAIM_STATUSES:
            errors.append(f"record.json 声明 {cid} 状态无效: {c_status!r}")
            continue
        if cid in frozen_claims:
            fc = frozen_claims[cid]
            if _norm_text(cl.get("claim_text")) != _norm_text(fc.get("claim_text")):
                errors.append(f"record.json 声明 {cid} 原文与冻结声明不一致")
            if set(fc.get("products") or []) - set(cl.get("products") or []):
                errors.append(f"record.json 声明 {cid} 遗漏冻结产品范围")
            if legacy and fc.get("direction") and cl.get("direction") and fc["direction"] != cl["direction"]:
                errors.append(f"record.json 声明 {cid} 比较方向与冻结方向相反")

            if not legacy:
                for field in ("left", "right", "direction", *COMPARISON_FIELDS):
                    if field in fc and fc[field] != cl.get(field):
                        errors.append(f"record.json 声明 {cid} 的 {field} 与冻结声明不一致")
                if fc.get("kind") == "compare" and cl.get("kind") != "compare":
                    errors.append(f"record.json 声明 {cid} 丢失比较类型")
        indep_blockers = _claim_blockers(cl, baseline, findings, st, calcs, facts, legacy=legacy)
        if set(cl.get("blockers") or []) != set(indep_blockers):
            errors.append(f"record.json 声明 {cid} blockers 列表与独立复核结果不符")
        if c_status == "met" and (
            cl.get("blockers")
            or indep_blockers
            or (isinstance(cl.get("counterexample"), str) and cl["counterexample"].strip())
        ):
            errors.append(f"record.json 声明 {cid} 存在未消除阻断项或反证，禁止判为 met")
        if c_status == "conditional" and not (isinstance(cl.get("conditions"), str) and cl["conditions"].strip()):
            errors.append(f"record.json 声明 {cid} 判为 conditional 但缺少 conditions")
        if c_status == "refuted" and not (isinstance(cl.get("counterexample"), str) and cl["counterexample"].strip()):
            errors.append(f"record.json 声明 {cid} 判为 refuted 但缺少 counterexample")
        if c_status == "undelivered" and (set(cl.get("products") or []) - undeliv_set):
            errors.append(f"record.json 声明 {cid} 判为 undelivered 但包含已交付产品")


def _verify_record_invariants(manifest, record, backlog_doc, errors):
    """Verify manifest, remediation_backlog.json, and evidence/record.json internal scientific invariants."""
    hi1_start = len(errors)
    if manifest.get("schema") != "lca-report-manifest/7":
        errors.append(f"manifest.schema 无效: {manifest.get('schema')}")
    if record.get("schema") != "lca-report-record/7":
        errors.append(f"record.schema 无效: {record.get('schema')}")
    if backlog_doc.get("schema") != "lca-remediation-backlog/1":
        errors.append(f"remediation_backlog.json schema 无效: {backlog_doc.get('schema')}")
    try:
        audit = record["audit"]
        meta = record["meta"]
        st = audit["standards"]
        intake = record["intake"]
        baseline = record["baseline"]
        profiles = audit["aspect_profiles"]
        aspects = audit["aspects"]
        record_core = {
            k: record[k]
            for k in ("schema", "evaluator_version", "intake", "baseline", "audit", "decisions", "scripts", "remediation_backlog")
        }
    except KeyError as exc:
        errors.append(f"evidence/record.json 缺少核心字段: {exc}")
        return False, False, False

    if audit.get("schema") != "lca-check/7":
        errors.append(f"audit.schema 无效: {audit.get('schema')}")
    ev_ver = record.get("evaluator_version")
    if not ev_ver or manifest.get("evaluator_version") != ev_ver or meta.get("evaluator_version") != ev_ver or audit.get("evaluator_version") != ev_ver:
        errors.append("evaluator_version 在 manifest / record / meta / audit 之间不一致")

    expected_edition = f"{audit['status']}-{digest(record_core)[:12]}"
    if manifest.get("edition") != expected_edition or meta.get("edition") != expected_edition:
        errors.append(f"edition 指纹不一致: manifest={manifest.get('edition')}, meta={meta.get('edition')}, expected={expected_edition}")
    if audit.get("status") == "blocked":
        errors.append("record.json 中 audit.status 为 blocked，禁止放行")
    if audit.get("errors"):
        errors.append(f"record.json 包含未解决的 audit.errors ({len(audit['errors'])} 条)")
    if manifest.get("status") != audit.get("status") or meta.get("status") != audit.get("status"):
        errors.append("manifest / meta / audit 状态不一致")

    # 5-family coverage & summary count verification
    pef_dnm_n = 1 if (isinstance(st["pef"].get("dnm"), dict) and st["pef"]["dnm"].get("processes")) else 0
    actual_counts = dict(
        pef=len(st["pef"]["datasets"]) + len(st["pef"]["study"]) + len(st["pef"]["hotspots"]) + len(st["pef"]["cutoffs"]) + len(st["pef"]["cff"]) + pef_dnm_n,
        epa=len(st["epa"]["flows"]) + len(st["epa"]["processes"]) + len(st["epa"]["reviews"]),
        ilcd=len(st["ilcd"]["datasets"]),
        ecoinvent=len(st["ecoinvent"]["exchanges"]),
        normative=len(st.get("normative", [])),
    )
    cov = st.get("coverage", {})
    recomp_missing = []
    recomp_insuff = []
    for fam, cnt in actual_counts.items():
        c_entry = cov.get(fam, {}) if isinstance(cov, dict) else {}
        c_st = c_entry.get("status")
        if cnt > 0:
            if c_st != "evaluated":
                errors.append(f"record.json standards.coverage.{fam} 有实质记录但状态为 {c_st}")
        elif c_st in ("not_applicable", "insufficient_evidence"):
            if not (isinstance(c_entry.get("basis"), str) and c_entry["basis"].strip()):
                errors.append(f"record.json standards.coverage.{fam} ({c_st}) 缺少 basis 说明")
            if c_st == "insufficient_evidence":
                recomp_insuff.append(fam)
        else:
            recomp_missing.append(fam)
    if sorted(st.get("summary", {}).get("missing_families", [])) != sorted(recomp_missing):
        errors.append(f"record.json missing_families={st.get('summary', {}).get('missing_families')} 与实际覆盖不符 ({recomp_missing})")
    if sorted(st.get("summary", {}).get("insufficient_families", [])) != sorted(recomp_insuff):
        errors.append(f"record.json insufficient_families={st.get('summary', {}).get('insufficient_families')} 与实际覆盖不符 ({recomp_insuff})")

    # 6-aspect completeness & status consistency
    if set(profiles.keys()) != set(ASPECTS_ORDER) or set(aspects.keys()) != set(ASPECTS_ORDER):
        errors.append("record.json aspect_profiles 或 aspects 缺少六大规范方面键")
    else:
        for aid in ASPECTS_ORDER:
            p = profiles[aid]
            af = aspects[aid].get("findings", [])
            if p.get("findings_count") != len(af):
                errors.append(f"record.json 方面 {aid} findings_count 与明细不符")
        all_uneval = all(profiles[aid].get("status") in ("not_evaluated", "not_applicable") for aid in ASPECTS_ORDER)
        unanswered = (audit.get("claims_denominator") or {}).get("unanswered") or []
        if audit.get("status") == "ready" and (unanswered or recomp_missing or all_uneval):
            errors.append(
                f"audit.status 宣称 ready 但仍有未答声明、缺失标准体系或六方面全未评 "
                f"(unanswered={unanswered}, missing_families={recomp_missing}, all_unevaluated={all_uneval})"
            )

    # Re-verify standards summary counts
    ss = st["summary"]
    if ss["pef"]["study"] != len(st["pef"]["study"]) or ss["pef"]["datasets"] != len(st["pef"]["datasets"]):
        errors.append("record.json standards.summary.pef 计数与明细不符")
    if ss["pef"].get("unconditional_studies") != sum(1 for x in st["pef"]["study"] if x.get("unconditional_eligible")):
        errors.append("record.json standards.summary.pef.unconditional_studies 与明细不符")
    if ss["pef"]["premise_conflicts"] != len(st["pef"]["premise_conflicts"]):
        errors.append("record.json standards.summary.pef.premise_conflicts 与明细不符")
    if ss["epa"]["flows"] != len(st["epa"]["flows"]) or ss["epa"]["processes"] != len(st["epa"]["processes"]) or ss["epa"]["reviews"] != len(st["epa"]["reviews"]):
        errors.append("record.json standards.summary.epa 计数与明细不符")
    if ss["epa"]["premise_conflicts"] != len(st["epa"]["premise_conflicts"]):
        errors.append("record.json standards.summary.epa.premise_conflicts 与明细不符")
    if ss["ilcd"]["datasets"] != len(st["ilcd"]["datasets"]) or ss["ilcd"]["premise_conflicts"] != len(st["ilcd"]["premise_conflicts"]):
        errors.append("record.json standards.summary.ilcd 计数与明细不符")
    if ss["ecoinvent"]["exchanges"] != len(st["ecoinvent"]["exchanges"]) or ss["ecoinvent"]["premise_conflicts"] != len(st["ecoinvent"]["premise_conflicts"]):
        errors.append("record.json standards.summary.ecoinvent 计数与明细不符")
    if ss["ecoinvent"].get("unpropagated") != sum(1 for x in st["ecoinvent"]["exchanges"] if not x.get("propagated")):
        errors.append("record.json standards.summary.ecoinvent.unpropagated 与明细不符")
    norm_list = st.get("normative", [])
    norm_clauses = sum(len(s.get("clauses", [])) for s in norm_list)
    norm_conflicts = sum(
        1 for s in norm_list if s.get("applicable") for cl in s.get("clauses", []) if cl.get("state") == "conflict"
    )
    norm_scope_only = sum(1 for s in norm_list if s.get("depth") == "scope_only")
    sn = ss.get("normative", {})
    if (
        sn.get("standards") != len(norm_list)
        or sn.get("clauses") != norm_clauses
        or sn.get("conflicts") != norm_conflicts
        or sn.get("scope_only") != norm_scope_only
        or ss.get("total_normative_conflicts") != norm_conflicts
    ):
        errors.append("record.json standards.summary.normative 或 total_normative_conflicts 与明细不符")
    total_pc = (
        len(st["pef"]["premise_conflicts"])
        + len(st["epa"]["premise_conflicts"])
        + len(st["ilcd"]["premise_conflicts"])
        + len(st["ecoinvent"]["premise_conflicts"])
    )
    if ss["total_premise_conflicts"] != total_pc or len(st["premise_conflicts"]) != total_pc:
        errors.append(f"record.json total_premise_conflicts={ss['total_premise_conflicts']} 与实际冲突数 {total_pc} 不符")

    # Hard Invariant 1
    hi1_before = len(errors)
    _reverify_hard_invariant_1(audit, st, errors)
    hi1_ok = len(errors) == hi1_before

    # Hard Invariant 2
    hi2_before = len(errors)
    _reverify_hard_invariant_2(record, audit, st, errors)
    hi2_ok = len(errors) == hi2_before

    # Remediation backlog recomputation & standalone JSON consistency
    bl_before = len(errors)
    exp_backlog = _build_remediation_backlog(audit.get("findings", []), st, baseline, audit.get("declared_claims", []))
    if audit.get("remediation_backlog") != exp_backlog:
        errors.append("record.json audit.remediation_backlog 与独立重算整改清单不符")
    if record.get("remediation_backlog") != exp_backlog:
        errors.append("record.json 顶层 remediation_backlog 与 audit.remediation_backlog 不符")
    if (
        backlog_doc.get("study_id") != intake.get("id")
        or backlog_doc.get("company") != intake.get("company", "")
        or backlog_doc.get("production_version") != intake.get("version", "")
        or backlog_doc.get("evaluator_version") != ev_ver
        or backlog_doc.get("items") != exp_backlog
    ):
        errors.append("remediation_backlog.json 元数据或条目内容与 evidence/record.json 不一致")
    bl_ok = len(errors) == bl_before

    # Decisions internal invariants (if present)
    from ..decisions import IMPL_STATUSES, _is_model_structure_ref

    dec = record.get("decisions")
    if isinstance(dec, dict):
        if dec.get("status") == "blocked" or dec.get("errors"):
            errors.append("record.json decisions 状态为 blocked 或含未解决错误")
        chains = dec.get("chains", [])
        ds = dec.get("summary", {})

        def _qualifies(rr):
            src = rr.get("source")
            ref_s = rr.get("ref", "")
            if src == "script":
                return True
            if src in ("native", "baseline"):
                alias, _, pos = ref_s.partition("#")
                return _is_model_structure_ref(alias, pos)
            if src == "history":
                if "exec_proof" in rr and rr["exec_proof"] is not True:
                    return False
                return rr.get("kind") in ("handle_text", "handle_json", "event", "event_range")
            return False

        for c in chains:
            impl = c.get("implementation", {})
            st_i = impl.get("status")
            if st_i not in IMPL_STATUSES:
                errors.append(f"record.json decisions 链 {c.get('id')} 落地状态无效: {st_i!r}")
            ev_flag = impl.get("execution_verified")
            chain_has_qual = any(_qualifies(rr) for rr in c.get("resolved_refs", []))
            if st_i == "model_updated":
                if type(ev_flag) is not bool:
                    errors.append(f"record.json decisions 链 {c.get('id')} execution_verified 类型无效: {ev_flag!r}")
                elif ev_flag is True and not chain_has_qual:
                    errors.append(f"record.json decisions 链 {c.get('id')} execution_verified=True 但无合格模型/执行引用")
            elif ev_flag is not None:
                errors.append(f"record.json decisions 链 {c.get('id')} 非 model_updated 却带 execution_verified={ev_flag!r}")
            for idx_h, hi in enumerate(c.get("human_interventions", []), 1):
                h_landed = hi.get("landed")
                h_ev = hi.get("execution_verified")
                if h_landed not in IMPL_STATUSES:
                    errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} landed 状态无效: {h_landed!r}")
                    continue
                if h_landed == "model_updated":
                    if type(h_ev) is not bool:
                        errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} execution_verified 类型无效: {h_ev!r}")
                    elif h_ev is True:
                        hi_qual = any(_qualifies(rr) for rr in hi.get("resolved_refs", []))
                        inherited_ok = st_i == "model_updated" and ev_flag is True and chain_has_qual and bool(hi.get("resolved_refs"))
                        if not (hi_qual or inherited_ok):
                            errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} execution_verified=True 但无合格模型/执行引用")
                elif h_ev is not None:
                    errors.append(f"record.json decisions 链 {c.get('id')} 人工介入 #{idx_h} 非 model_updated 却带 execution_verified={h_ev!r}")
        all_hi_rec = [hi for c in chains for hi in c.get("human_interventions", [])]
        if (
            ds.get("chains") != len(chains)
            or ds.get("model_updated") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "model_updated")
            or "verified_model_updates" not in ds
            or "unverified_model_updates" not in ds
            or ds.get("verified_model_updates")
            != sum(
                1
                for c in chains
                if c.get("implementation", {}).get("status") == "model_updated"
                and c.get("implementation", {}).get("execution_verified") is True
            )
            or ds.get("document_only") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "document_only")
            or ds.get("discussed_only") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "discussed_only")
            or ds.get("reverted", 0) != sum(1 for c in chains if c.get("implementation", {}).get("status") == "reverted")
            or ds.get("partially_landed", 0) != sum(1 for c in chains if c.get("implementation", {}).get("status") == "partially_landed")
            or ds.get("unconfirmed") != sum(1 for c in chains if c.get("implementation", {}).get("status") == "unconfirmed")
            or ds.get("evolution_steps", 0) != sum(len(c.get("evolution", [])) for c in chains)
            or ds.get("human_interventions", 0) != len(all_hi_rec)
            or ds.get("human_interventions_landed", 0)
            != sum(1 for hi in all_hi_rec if hi.get("landed") == "model_updated" and hi.get("execution_verified") is True)
            or ds.get("human_interventions_unlanded", 0)
            != sum(1 for hi in all_hi_rec if not (hi.get("landed") == "model_updated" and hi.get("execution_verified") is True))
            or ds.get("unverified_model_updates")
            != sum(
                1
                for c in chains
                if c.get("implementation", {}).get("status") == "model_updated"
                and c.get("implementation", {}).get("execution_verified") is not True
            )
        ):
            errors.append("record.json decisions.summary 计数与 chains 明细不符")

    _ = hi1_start
    return hi1_ok, hi2_ok, bl_ok


def _check_legacy_text_leakage(rel, text, errors):
    for phrase in LEGACY_VERDICT_PHRASES:
        if phrase in text:
            errors.append(f"{rel} 出现已废除旧版裁决标签 {phrase!r}")


def verify_report(report_dir):
    """Independently verify a sealed v7 report directory across manifest, record, backlog, CSV, HTML, Markdown & anchors."""
    root = Path(report_dir)
    errors = []
    checks = dict(
        manifest=False,
        record_invariants=False,
        remediation_backlog=False,
        hard_invariant_1=False,
        hard_invariant_2=False,
        evidence_copies=False,
        tables=[],
        html=False,
        markdown=False,
        anchors=False,
    )

    def _result(files_count=0, checked_tables=()):
        return dict(
            ok=not errors,
            schema="lca-verify/7",
            evaluator_version=EVALUATOR_VERSION,
            status="verified" if not errors else "failed",
            report_dir=str(root),
            files_checked=files_count,
            checked_tables=list(checked_tables),
            errors=errors,
            checks=checks,
        )

    if not root.is_dir() or root.is_symlink():
        errors.append(f"报告目录不存在或为符号链接: {report_dir}")
        return _result()

    # 1. Safe non-following filesystem walk (reject symlinks, non-regular entries, legacy files)
    actual_files = {}
    for cur_str, dirnames, filenames in os.walk(root, followlinks=False):
        cur = Path(cur_str)
        for d in list(dirnames):
            dp = cur / d
            if dp.is_symlink():
                errors.append(f"报告目录内禁止符号链接目录: {dp.relative_to(root)}")
                dirnames.remove(d)
        for f in sorted(filenames):
            fp = cur / f
            rel = fp.relative_to(root).as_posix()
            if fp.is_symlink():
                errors.append(f"报告目录内禁止符号链接文件: {rel}")
                continue
            if not fp.is_file():
                errors.append(f"报告目录内发现非常规文件: {rel}")
                continue
            if rel in FORBIDDEN_LEGACY_FILES:
                errors.append(f"报告目录残留已废除旧版文件: {rel}")
            if rel != "manifest.json":
                actual_files[rel] = sha(fp.read_bytes())

    for req_file in REQUIRED_CORE_FILES:
        if req_file != "manifest.json" and req_file not in actual_files:
            errors.append(f"缺少必要交付文件: {req_file}")
    if not (root / "manifest.json").is_file() or (root / "manifest.json").is_symlink():
        errors.append("缺少必要交付文件: manifest.json")
    if errors:
        return _result(len(actual_files))

    try:
        manifest = _strict_json(root / "manifest.json")
        record_raw = (root / "evidence" / "record.json").read_bytes()
        record = _strict_json(root / "evidence" / "record.json")
        backlog_raw = (root / "remediation_backlog.json").read_bytes()
        backlog_doc = _strict_json(root / "remediation_backlog.json")
    except (ValueError, KeyError, OSError) as exc:
        errors.append(f"JSON 解析或非有限数值错误: {exc}")
        return _result(len(actual_files))

    m_before = len(errors)
    if manifest.get("outputs") != actual_files:
        missing = sorted(set(manifest.get("outputs", {})) - set(actual_files))
        extra = sorted(set(actual_files) - set(manifest.get("outputs", {})))
        changed = sorted(k for k in actual_files.keys() & manifest.get("outputs", {}).keys() if actual_files[k] != manifest["outputs"][k])
        errors.append(f"交付清单 SHA-256 不一致 (缺失={missing}, 新增={extra}, 篡改={changed})")
    if sha(record_raw) != manifest.get("record_sha256"):
        errors.append("manifest.record_sha256 与 evidence/record.json 不一致")
    if sha(backlog_raw) != manifest.get("remediation_backlog_sha256"):
        errors.append("manifest.remediation_backlog_sha256 与 remediation_backlog.json 不一致")
    checks["manifest"] = len(errors) == m_before

    # 2. Internal record.json, manifest & remediation_backlog.json invariants
    rec_before = len(errors)
    hi1_ok, hi2_ok, bl_ok = _verify_record_invariants(manifest, record, backlog_doc, errors)
    checks["hard_invariant_1"] = hi1_ok
    checks["hard_invariant_2"] = hi2_ok
    checks["remediation_backlog"] = bl_ok
    checks["record_invariants"] = len(errors) == rec_before
    if any("缺少核心字段" in e for e in errors):
        return _result(len(actual_files))

    intake = record["intake"]
    baseline = record["baseline"]
    audit = record["audit"]
    st = audit["standards"]
    dec = record.get("decisions")
    scripts = record.get("scripts", {})
    eval_ver = audit.get("evaluator_version") or record.get("evaluator_version") or EVALUATOR_VERSION
    study_id = intake["id"]
    company = intake.get("company", "")
    prod_ver = intake.get("version", "")

    # 3. Verify archived flat evidence copies for ALL cited documents
    ev_before = len(errors)
    ev_links, _ = collect_cited_refs(intake, baseline, audit, dec, scripts)
    cited_aliases = set(collect_cited_doc_aliases(ev_links, intake))
    fname_to_sha = {}
    for alias, doc in intake.get("documents", {}).items():
        fname = doc.get("file", "")
        if Path(fname).name != fname or "/" in fname or "\\" in fname:
            errors.append(f"原件文件名非扁平路径: {alias} -> {fname}")
            continue
        rel_src = f"evidence/source-{fname}"
        fname_to_sha[rel_src] = (alias, doc.get("sha256"))
        if alias in cited_aliases and actual_files.get(rel_src) != doc.get("sha256"):
            errors.append(f"已引用原件归档副本 {rel_src} 缺失或与接收指纹不符 ({alias})")
    for rel_src, actual_hash in actual_files.items():
        if rel_src.startswith("evidence/source-"):
            if rel_src not in fname_to_sha:
                errors.append(f"报告包含未在 intake 中登记的原件副本: {rel_src}")
            else:
                alias, want_hash = fname_to_sha[rel_src]
                if actual_hash != want_hash:
                    errors.append(f"原件归档副本 {rel_src} 与接收指纹不符 ({alias})")
    checks["evidence_copies"] = len(errors) == ev_before

    # 4. Independently derive required CSV tables from record.json
    expected_tables = [
        "aspects-standards.csv",
        "recomputation.csv",
        "gaps-backlog.csv",
        "facts-premises.csv",
        "declared-claims.csv",
        "decisions-effort.csv",
    ]
    if st["pef"]["study"]:
        expected_tables.append("pef-study.csv")
    if st["pef"]["datasets"]:
        expected_tables.append("pef-datasets.csv")
    if st["epa"]["flows"]:
        expected_tables.append("epa-flows.csv")
    if st["epa"]["processes"]:
        expected_tables.append("epa-processes.csv")
    if st["epa"]["reviews"]:
        expected_tables.append("epa-reviews.csv")
    if st["ilcd"]["datasets"]:
        expected_tables.append("ilcd-datasets.csv")
    if st["ecoinvent"]["exchanges"]:
        expected_tables.append("ecoinvent-exchanges.csv")
    if any(s.get("clauses") for s in st.get("normative", [])):
        expected_tables.append("normative-clauses.csv")
    if dec and dec.get("chains") and any(c.get("human_interventions") for c in dec["chains"]):
        expected_tables.append("human-interventions.csv")

    for tbl in expected_tables:
        if f"tables/{tbl}" not in actual_files:
            errors.append(f"缺少必要数据底表: tables/{tbl}")

    # 5. Full schema + EVERY-COLUMN CSV verification across all 6 core + populated detail CSVs
    checked_tables = []

    def load_csv(tbl):
        try:
            return _read_csv(root / "tables" / tbl)
        except (csv.Error, UnicodeDecodeError, OSError) as exc:
            errors.append(f"CSV 解析失败 tables/{tbl}: {exc}")
            return None, None

    # 5.1 aspects-standards.csv
    exp_as_dicts = build_aspects_standards_rows(record)
    if "tables/aspects-standards.csv" in actual_files:
        hdr, rows = load_csv("aspects-standards.csv")
        if hdr is not None and _check_csv_schema("aspects-standards.csv", hdr, ASPECTS_STANDARDS_HEADERS, rows, len(exp_as_dicts), errors):
            checked_tables.append("aspects-standards.csv")
            seen_aspects = set()
            for r, exp in zip(rows, exp_as_dicts):
                seen_aspects.add(r["aspect_id"])
                exp_row = [str(exp[h]) for h in ASPECTS_STANDARDS_HEADERS]
                if [r[h] for h in ASPECTS_STANDARDS_HEADERS] != exp_row:
                    errors.append(f"aspects-standards.csv {exp['product_id']}/{exp['aspect_id']}/{exp['standard_code']} 与底稿不符")
            if seen_aspects != set(ASPECTS_ORDER):
                errors.append(f"aspects-standards.csv 未覆盖全部六大方面: {sorted(set(ASPECTS_ORDER) - seen_aspects)}")

    # 5.2 recomputation.csv
    if "tables/recomputation.csv" in actual_files:
        hdr, rows = load_csv("recomputation.csv")
        exp_recomp = [
            (
                study_id,
                company,
                prod_ver,
                case,
                m["product"],
                m["stage"],
                ax,
                resolve_axis_name(ax, p.get("name")),
                p["version"],
                p["unit"],
                p["net"],
                p["positive"],
                p["negative_magnitude"],
                p.get("cancellation"),
                max((v["scaled"] for v in m["residuals"].values()), default=0.0),
            )
            for case, m in sorted(baseline.get("models", {}).items())
            for ax, p in sorted(m["panels"].items())
        ]
        if hdr is not None and _check_csv_schema("recomputation.csv", hdr, RECOMPUTATION_HEADERS, rows, len(exp_recomp), errors):
            checked_tables.append("recomputation.csv")
            for r, exp in zip(rows, exp_recomp):
                if tuple(r[k] for k in RECOMPUTATION_HEADERS[:10]) != exp[:10]:
                    errors.append(f"recomputation.csv {exp[3]}/{exp[6]} 元数据不符")
                for col, ev_num in zip(RECOMPUTATION_HEADERS[10:], exp[10:]):
                    if not _close(r[col], ev_num):
                        errors.append(f"recomputation.csv {exp[3]}/{exp[6]} 列 {col}={r[col]} 与基线 {ev_num} 不符")

    # 5.3 gaps-backlog.csv (row-for-row parity with remediation_backlog.json AND record.json!)
    if "tables/gaps-backlog.csv" in actual_files:
        hdr, rows = load_csv("gaps-backlog.csv")
        bl_items = backlog_doc.get("items", [])
        if hdr is not None and _check_csv_schema("gaps-backlog.csv", hdr, GAPS_BACKLOG_HEADERS, rows, len(bl_items), errors):
            checked_tables.append("gaps-backlog.csv")
            for r, item in zip(rows, bl_items):
                exp_meta = [
                    study_id,
                    company,
                    prod_ver,
                    eval_ver,
                    item["id"],
                    item["aspect_id"],
                    ";".join(item.get("standard_refs") or []),
                    ",".join(item.get("products") or []),
                    item["severity"],
                ]
                exp_tail = [
                    item.get("root_cause") or "unspecified",
                    item.get("issue_type") or "",
                    item.get("summary") or "",
                    item.get("remediation_action") or "",
                    ";".join(item.get("refs") or []),
                ]
                got_meta = [r[k] for k in GAPS_BACKLOG_HEADERS[:9]]
                got_tail = [r[k] for k in GAPS_BACKLOG_HEADERS[10:]]
                if got_meta != exp_meta or got_tail != exp_tail or not _close(r["impact_share_est"], item.get("impact_share_est")):
                    errors.append(f"gaps-backlog.csv 条目 {item['id']} 与 remediation_backlog.json 不一致")

    # 5.4 facts-premises.csv
    if "tables/facts-premises.csv" in actual_files:
        hdr, rows = load_csv("facts-premises.csv")
        conflicts_by_fact = Counter(c.get("fact_id") for c in st.get("premise_conflicts", []) if c.get("fact_id"))
        for fc in st.get("fact_provenance_conflicts", []):
            if fc.get("fact_id"):
                conflicts_by_fact[fc["fact_id"]] += 1
        matched_stds_by_fact = defaultdict(set)
        for c in st.get("premise_conflicts", []):
            if c.get("fact_id"):
                fam = c.get("family", "")
                matched_stds_by_fact[c["fact_id"]].add("ECO" if fam == "ecoinvent" else fam)
        for fam_key, std_code, list_key in (
            ("pef", "PEF", "datasets"),
            ("epa", "EPA", "flows"),
            ("epa", "EPA", "processes"),
            ("epa", "EPA", "reviews"),
            ("ilcd", "ILCD", "datasets"),
            ("ecoinvent", "ECO", "exchanges"),
        ):
            for rec in st.get(fam_key, {}).get(list_key, []):
                for fid in rec.get("matched_fact_ids", []):
                    matched_stds_by_fact[fid].add(std_code)
        exp_facts = audit.get("facts", [])
        if hdr is not None and _check_csv_schema("facts-premises.csv", hdr, FACTS_PREMISES_HEADERS, rows, len(exp_facts), errors):
            checked_tables.append("facts-premises.csv")
            for r, f in zip(rows, exp_facts):
                fid = f["id"]
                obj = f.get("object") or f.get("target") or f.get("exchange") or f.get("process") or f.get("dataset") or ""
                prods = f.get("products") if f.get("products") is not None else ([f["product"]] if f.get("product") else [])
                exp_row = [
                    study_id,
                    company,
                    prod_ver,
                    fid,
                    obj,
                    ",".join(prods),
                    f.get("fact_type", "unknown"),
                    f.get("evidence_level_claimed") or "",
                    f.get("root_cause") or "unspecified",
                    str(conflicts_by_fact.get(fid, 0)),
                    ";".join(sorted(matched_stds_by_fact.get(fid, set()))),
                    ";".join(f.get("refs") or []),
                ]
                if [r[k] for k in FACTS_PREMISES_HEADERS] != exp_row:
                    errors.append(f"facts-premises.csv 事实 {fid} 与底稿不符")

    # 5.5 declared-claims.csv
    if "tables/declared-claims.csv" in actual_files:
        hdr, rows = load_csv("declared-claims.csv")
        exp_claims = audit.get("declared_claims", [])
        if hdr is not None and _check_csv_schema("declared-claims.csv", hdr, DECLARED_CLAIMS_HEADERS, rows, len(exp_claims), errors):
            checked_tables.append("declared-claims.csv")
            for r, cl in zip(rows, exp_claims):
                exp_row = [
                    study_id,
                    company,
                    prod_ver,
                    eval_ver,
                    cl["id"],
                    cl["claim_text"],
                    ",".join(cl.get("products") or []),
                    ";".join(cl.get("mapped_aspects") or []),
                    ";".join(cl.get("mapped_standards") or []),
                    cl["status"],
                    cl.get("conditions") or "",
                    cl.get("counterexample") or "",
                    str(len(cl.get("blockers") or [])),
                    cl.get("source_ref") or "",
                ]
                if [r[k] for k in DECLARED_CLAIMS_HEADERS] != exp_row:
                    errors.append(f"declared-claims.csv 声明 {cl['id']} 与底稿不符")
                if r["status"] not in CLAIM_STATUSES or LEGACY_VERDICT_CELL_RE.search(r["status"]):
                    errors.append(f"declared-claims.csv 声明 {cl['id']} 状态非法: {r['status']!r}")

    # 5.6 decisions-effort.csv
    if "tables/decisions-effort.csv" in actual_files:
        hdr, rows = load_csv("decisions-effort.csv")
        exp_chains = (dec or {}).get("chains", [])
        if hdr is not None and _check_csv_schema("decisions-effort.csv", hdr, DECISIONS_EFFORT_HEADERS, rows, len(exp_chains), errors):
            checked_tables.append("decisions-effort.csv")
            for r, ch in zip(rows, exp_chains):
                exp_row = [
                    study_id,
                    company,
                    prod_ver,
                    ch["id"],
                    ch["topic"],
                    infer_decision_aspect(ch),
                    ",".join(ch.get("products") or []),
                    ch["decision"],
                    ch["implementation"]["status"],
                    str(len(ch.get("human_interventions") or [])),
                    str(count_chain_history_events(ch, intake)),
                    ";".join(ch.get("refs") or []),
                ]
                if [r[k] for k in DECISIONS_EFFORT_HEADERS] != exp_row:
                    errors.append(f"decisions-effort.csv 决策链 {ch['id']} 与底稿不符")

    # 5.7 Optional authoritative detail CSVs + exact mathematical band checks
    if "tables/pef-study.csv" in actual_files and st["pef"]["study"]:
        hdr, rows = load_csv("pef-study.csv")
        want_h = ["id", "product", "dqr", "band", "band_label", "unconditional_eligible", "scope_caveats", "premise_conflicts", "conditional_dqr"]
        if hdr is not None and _check_csv_schema("pef-study.csv", hdr, want_h, rows, len(st["pef"]["study"]), errors):
            checked_tables.append("pef-study.csv")
            for r, exp in zip(rows, st["pef"]["study"]):
                if (r["id"], r["product"], r["unconditional_eligible"], r["scope_caveats"], r["premise_conflicts"]) != (
                    exp["id"],
                    exp.get("product") or "",
                    str(exp["unconditional_eligible"]).lower(),
                    str(len(exp["scope_caveats"])),
                    str(len(exp["premise_conflicts"])),
                ):
                    errors.append(f"pef-study.csv {exp['id']} 元数据/缺口/冲突字段与底稿不符")
                if not _close(r["dqr"], exp["result"].get("dqr")):
                    errors.append(f"pef-study.csv {exp['id']} DQR={r['dqr']} 与底稿 {exp['result'].get('dqr')} 不符")
                exp_cdqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                if not _close(r["conditional_dqr"], exp_cdqr):
                    errors.append(f"pef-study.csv {exp['id']} conditional_dqr 不符")
                if r["dqr"] == "":
                    if r["band"] != "" or r["band_label"] != "":
                        errors.append(f"pef-study.csv {exp['id']} 空 DQR 却印出档位")
                else:
                    try:
                        b_int = int(r["band"])
                        exact_v = Fraction(exp["result"]["dqr_fraction"]) if exp["result"].get("dqr_fraction") else float(r["dqr"])
                        calc_b = dq.pef_band(exact_v)
                        if b_int != calc_b or b_int != exp["result"].get("band") or r["band_label"] != dq.pef_band_label(calc_b):
                            errors.append(f"pef-study.csv {exp['id']} DQR={r['dqr']} 与印出档位 {r['band']}/{r['band_label']} 矛盾")
                    except (ValueError, TypeError) as exc:
                        errors.append(f"pef-study.csv {exp['id']} DQR/档位解析失败: {exc}")

    if "tables/pef-datasets.csv" in actual_files and st["pef"]["datasets"]:
        hdr, rows = load_csv("pef-datasets.csv")
        want_h = ["id", "product", "path", "route", "dqr", "band", "band_label", "premise_status", "premise_conflicts", "conditional_dqr"]
        if hdr is not None and _check_csv_schema("pef-datasets.csv", hdr, want_h, rows, len(st["pef"]["datasets"]), errors):
            checked_tables.append("pef-datasets.csv")
            for r, exp in zip(rows, st["pef"]["datasets"]):
                if (r["id"], r["product"], r["path"], r["route"], r["premise_status"], r["premise_conflicts"]) != (
                    exp["id"],
                    exp.get("product") or "",
                    exp.get("path", ""),
                    exp["result"].get("route", ""),
                    exp["premise_status"],
                    str(len(exp["premise_conflicts"])),
                ):
                    errors.append(f"pef-datasets.csv {exp['id']} 字段与底稿不符")
                if not _close(r["dqr"], exp["result"].get("dqr")):
                    errors.append(f"pef-datasets.csv {exp['id']} DQR 不符")
                exp_cdqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                if not _close(r["conditional_dqr"], exp_cdqr):
                    errors.append(f"pef-datasets.csv {exp['id']} conditional_dqr 不符")
                if r["dqr"] == "":
                    if r["band"] != "" or r["band_label"] != "":
                        errors.append(f"pef-datasets.csv {exp['id']} 空 DQR 却印出档位")
                else:
                    try:
                        b_int = int(r["band"])
                        exact_v = Fraction(exp["result"]["dqr_fraction"]) if exp["result"].get("dqr_fraction") else float(r["dqr"])
                        calc_b = dq.pef_band(exact_v)
                        if b_int != calc_b or b_int != exp["result"].get("band") or r["band_label"] != dq.pef_band_label(calc_b):
                            errors.append(f"pef-datasets.csv {exp['id']} DQR 与档位矛盾")
                    except (ValueError, TypeError) as exc:
                        errors.append(f"pef-datasets.csv {exp['id']} 档位解析失败: {exc}")

    if "tables/epa-flows.csv" in actual_files and st["epa"]["flows"]:
        hdr, rows = load_csv("epa-flows.csv")
        want_h = ["id", "product", "target", "card_source", "reliability", "temporal", "geographic", "technological", "collection", "premise_status", "premise_conflicts", "conditional_reliability", "conditional_changes"]
        if hdr is not None and _check_csv_schema("epa-flows.csv", hdr, want_h, rows, len(st["epa"]["flows"]), errors):
            checked_tables.append("epa-flows.csv")
            for r, exp in zip(rows, st["epa"]["flows"]):
                def _opt(v):
                    return "" if v is None else str(v)

                exp_row = [
                    exp["id"],
                    exp.get("product") or "",
                    exp.get("target") or "",
                    exp["card_input"].get("source", ""),
                    _opt(exp["result"].get("reliability")),
                    _opt(exp["result"].get("temporal")),
                    _opt(exp["result"].get("geographic")),
                    _opt(exp["result"].get("technological")),
                    _opt(exp["result"].get("collection")),
                    exp["premise_status"],
                    str(len(exp["premise_conflicts"])),
                    _opt((exp.get("conditional_result") or {}).get("result", {}).get("reliability")),
                    format_epa_conditional(exp) if exp.get("conditional_result") else "",
                ]
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"epa-flows.csv {exp['id']} 评分/前提冲突/条件重算与底稿不符")

    if "tables/epa-processes.csv" in actual_files and st["epa"]["processes"]:
        hdr, rows = load_csv("epa-processes.csv")
        want_h = ["id", "product", "target", "score", "dqi", "state", "premise_status", "premise_conflicts"]
        if hdr is not None and _check_csv_schema("epa-processes.csv", hdr, want_h, rows, len(st["epa"]["processes"]), errors):
            checked_tables.append("epa-processes.csv")
            for r, exp in zip(rows, st["epa"]["processes"]):
                if (r["id"], r["product"], r["target"], r["state"], r["premise_status"], r["premise_conflicts"]) != (
                    exp["id"],
                    exp.get("product") or "",
                    exp.get("target") or "",
                    exp["result"].get("state", ""),
                    exp["premise_status"],
                    str(len(exp["premise_conflicts"])),
                ):
                    errors.append(f"epa-processes.csv {exp['id']} 字段与底稿不符")
                if not _close(r["score"], exp["result"].get("score")):
                    errors.append(f"epa-processes.csv {exp['id']} 得分与底稿不符")
                try:
                    expected_dqi = dq.epa_completeness_band(float(r["score"]))
                    if r["dqi"] == "None":
                        errors.append(f"epa-processes.csv {exp['id']} 非法字面量 'None'")
                    else:
                        printed_dqi = None if r["dqi"] == "" else int(r["dqi"])
                        if printed_dqi != expected_dqi or printed_dqi != exp["result"].get("dqi"):
                            errors.append(f"epa-processes.csv {exp['id']} 得分与 DQI 矛盾")
                except (ValueError, TypeError) as exc:
                    errors.append(f"epa-processes.csv {exp['id']} 数值解析失败: {exc}")

    if "tables/epa-reviews.csv" in actual_files and st["epa"]["reviews"]:
        hdr, rows = load_csv("epa-reviews.csv")
        want_h = ["id", "product", "target", "dqi", "types", "independent_types", "premise_status", "premise_conflicts"]
        if hdr is not None and _check_csv_schema("epa-reviews.csv", hdr, want_h, rows, len(st["epa"]["reviews"]), errors):
            checked_tables.append("epa-reviews.csv")
            for r, exp in zip(rows, st["epa"]["reviews"]):
                exp_row = [
                    exp["id"],
                    exp.get("product") or "",
                    exp.get("target") or "",
                    str(exp["result"].get("dqi")),
                    ";".join(exp["result"].get("types", [])),
                    ";".join(exp["result"].get("independent", [])),
                    exp["premise_status"],
                    str(len(exp["premise_conflicts"])),
                ]
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"epa-reviews.csv {exp['id']} 与底稿不符")

    if "tables/ilcd-datasets.csv" in actual_files and st["ilcd"]["datasets"]:
        hdr, rows = load_csv("ilcd-datasets.csv")
        want_h = ["id", "product", "dqr", "weakest", "applicable", "band", "premise_status", "premise_conflicts", "conditional_dqr"]
        if hdr is not None and _check_csv_schema("ilcd-datasets.csv", hdr, want_h, rows, len(st["ilcd"]["datasets"]), errors):
            checked_tables.append("ilcd-datasets.csv")
            for r, exp in zip(rows, st["ilcd"]["datasets"]):
                if (r["id"], r["product"], r["weakest"], r["applicable"], r["premise_status"], r["premise_conflicts"]) != (
                    exp["id"],
                    exp.get("product") or "",
                    str(exp["result"].get("weakest")),
                    str(exp["result"].get("applicable")),
                    exp["premise_status"],
                    str(len(exp["premise_conflicts"])),
                ):
                    errors.append(f"ilcd-datasets.csv {exp['id']} 字段与底稿不符")
                if not _close(r["dqr"], exp["result"].get("dqr")):
                    errors.append(f"ilcd-datasets.csv {exp['id']} DQR 与底稿不符")
                exp_cdqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                if not _close(r["conditional_dqr"], exp_cdqr):
                    errors.append(f"ilcd-datasets.csv {exp['id']} conditional_dqr 不符")
                try:
                    calc_b = dq.ilcd_band(float(r["dqr"]))
                    if calc_b != r["band"] or calc_b != exp["result"].get("band"):
                        errors.append(f"ilcd-datasets.csv {exp['id']} DQR 与档位 {r['band']} 矛盾")
                except (ValueError, TypeError) as exc:
                    errors.append(f"ilcd-datasets.csv {exp['id']} 解析失败: {exc}")

    if "tables/ecoinvent-exchanges.csv" in actual_files and st["ecoinvent"]["exchanges"]:
        hdr, rows = load_csv("ecoinvent-exchanges.csv")
        want_h = ["id", "product", "database_version", "additional_variance", "log_variance", "propagated", "premise_status", "premise_conflicts", "conditional_additional_variance"]
        if hdr is not None and _check_csv_schema("ecoinvent-exchanges.csv", hdr, want_h, rows, len(st["ecoinvent"]["exchanges"]), errors):
            checked_tables.append("ecoinvent-exchanges.csv")
            for r, exp in zip(rows, st["ecoinvent"]["exchanges"]):
                if (r["id"], r["product"], r["database_version"], r["propagated"], r["premise_status"], r["premise_conflicts"]) != (
                    exp["id"],
                    exp.get("product") or "",
                    exp.get("database_version", ""),
                    str(exp["propagated"]).lower(),
                    exp["premise_status"],
                    str(len(exp["premise_conflicts"])),
                ):
                    errors.append(f"ecoinvent-exchanges.csv {exp['id']} 字段与底稿不符")
                if not _close(r["additional_variance"], exp["result"]["pedigree"].get("additional_variance")):
                    errors.append(f"ecoinvent-exchanges.csv {exp['id']} 附加方差不符")
                if not _close(r["log_variance"], (exp["result"].get("lognormal") or {}).get("log_variance")):
                    errors.append(f"ecoinvent-exchanges.csv {exp['id']} log_variance 不符")
                exp_cadd = ((exp.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance")
                if not _close(r["conditional_additional_variance"], exp_cadd):
                    errors.append(f"ecoinvent-exchanges.csv {exp['id']} conditional_additional_variance 不符")

    if "tables/normative-clauses.csv" in actual_files and any(s.get("clauses") for s in st.get("normative", [])):
        hdr, rows = load_csv("normative-clauses.csv")
        want_h = ["code", "edition", "depth", "applicable", "aspect_id", "clause", "state", "basis"]
        exp_norm = [
            [s["code"], s["edition"], s["depth"], str(s["applicable"]).lower(), cl["aspect_id"], cl["clause"], cl["state"], cl["basis"]]
            for s in st["normative"]
            for cl in s["clauses"]
        ]
        if hdr is not None and _check_csv_schema("normative-clauses.csv", hdr, want_h, rows, len(exp_norm), errors):
            checked_tables.append("normative-clauses.csv")
            for r, exp_row in zip(rows, exp_norm):
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"normative-clauses.csv {exp_row[0]}/{exp_row[5]} 与底稿不符")
                if r["depth"] == "scope_only" and r["state"] == "supported":
                    errors.append(f"normative-clauses.csv {r['code']}/{r['clause']} 缺正文却印出 supported")

    exp_hi_flat = [
        (c["id"], hi)
        for c in ((dec or {}).get("chains") or [])
        for hi in c.get("human_interventions", [])
    ]
    if "tables/human-interventions.csv" in actual_files and exp_hi_flat:
        hdr, rows = load_csv("human-interventions.csv")
        want_h = ["chain_id", "version", "at", "actor", "intervention", "response", "landed", "execution_verified", "refs"]
        if hdr is not None and _check_csv_schema("human-interventions.csv", hdr, want_h, rows, len(exp_hi_flat), errors):
            checked_tables.append("human-interventions.csv")
            for r, (cid, hi) in zip(rows, exp_hi_flat):
                want_ev = "" if hi.get("execution_verified") is None else str(hi["execution_verified"]).lower()
                exp_row = [
                    cid,
                    hi.get("version") or "",
                    hi.get("at") or "",
                    hi.get("actor") or "",
                    hi.get("intervention") or "",
                    hi.get("response") or "",
                    hi.get("landed") or "",
                    want_ev,
                    ";".join(hi.get("refs") or []),
                ]
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"human-interventions.csv {cid} 人工介入记录与底稿不符")

    checks["tables"] = list(checked_tables)

    # 6. Independent HTMLParser readback across ALL 5 HTML files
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

    # 6a. index.html: metadata bar, KPIs, 6-aspect overview, Core Tables 1–3, SVG figures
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

    legacy_layout = eval_ver in _PRE_72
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
            if (
                len(row) < 10
                or row[0] != _norm_ws(_prod_label(exp["product_id"]))
                or row[1] != _norm_ws(_aspect_short(exp["aspect_id"]))
                or row[2] != _norm_ws(exp["standard_code"])
                or row[3] != _norm_ws(format_coverage_label(exp["coverage_status"]))
                or row[4] != _norm_ws(exp["native_metric"] or "—")
                or row[5] != _norm_ws(exp["native_band_or_state"] or "—")
                or row[6] != _norm_ws(exp["conditional_metric"] or "—")
                or row[7] != str(exp["premise_conflicts"])
                or row[8] != str(exp["normative_conflicts"])
                or row[9] != str(exp["scope_caveats"])
            ):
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
                    or row[0] != _norm_ws(item["id"])
                    or row[1] != _norm_ws(_aspect_short(item["aspect_id"]))
                    or row[4] != item["severity"]
                    or row[5] != format_impact_share(item.get("impact_share_est"))
                    or row[6] != format_root_cause(item.get("root_cause"))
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
                want_st = format_claim_status(cl["status"])
                if (
                    len(row) < 9
                    or row[0] != _norm_ws(cl["id"])
                    or row[1] != _norm_ws(cl["claim_text"])
                    or row[5] != want_st
                    or row[6] != _norm_ws(cl.get("summary") or "—")
                    or (cl.get("conditions") and _norm_ws(cl["conditions"]) not in row[7])
                    or (cl.get("counterexample") and _norm_ws(cl["counterexample"]) not in row[7])
                ):
                    errors.append(f"index.html declared-claims {cl['id']} 状态/原文/结论/条件反证与底稿不符")
                if LEGACY_VERDICT_CELL_RE.search(row[5]):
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

    # 6b. aspects.html: all 6 aspect sections + unified standard/recomputation/findings/facts/calcs tables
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

    # 6c. decisions.html (summary table + full prose + HITL + replay execution cross-check)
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
                    want_when = _norm_ws(" / ".join(p for p in (hi.get("version"), hi.get("at")) if p) or "—")
                    want_resp = _norm_ws(hi.get("response") or "—")
                    want_refs = _norm_ws("".join(hi.get("refs") or []) or "—")
                    got_refs_compact = _norm_ws(row[6]).replace(" ", "") if len(row) >= 7 else ""
                    if (
                        len(row) < 7
                        or row[0] != cid
                        or row[1] != want_when
                        or row[2] != _norm_ws(hi.get("actor") or "用户/人工介入")
                        or row[3] != _norm_ws(hi.get("intervention"))
                        or row[4] != want_resp
                        or row[5] != format_human_landed_label(hi)
                        or got_refs_compact != want_refs.replace(" ", "")
                    ):
                        errors.append(f"decisions.html 人工介入 {cid} 全列内容与底稿不符")

    checks["html"] = len(errors) == html_before

    # 7. Independent Markdown pipe-table & executive summary readback across ALL 3 Markdown books
    md_before = len(errors)

    # 7a. report.md
    rep_md_text = (root / "report.md").read_text(encoding="utf-8")
    _check_legacy_text_leakage("report.md", rep_md_text, errors)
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
            errors.append(f"report.md 执行总览计数与底稿不符，缺失精确摘要行: {b_txt}")

    rep_md_tables = _parse_md_tables(rep_md_text)
    _, md_insights = _find_md_table(rep_md_tables, ["审计综述", "查看依据"])
    if not legacy_layout and (md_insights or []) != expected_insights:
        errors.append("report.md 首页综述与底稿不符")
    _, md_ap_rows = _find_md_table(rep_md_tables, ["代号", "评价方面", "方面态势"])
    if md_ap_rows is None or len(md_ap_rows) != len(ASPECTS_ORDER):
        errors.append("report.md 缺少六大评价方面态势表或行数与底稿不符")
    else:
        for row, aid in zip(md_ap_rows, ASPECTS_ORDER):
            p = profiles[aid]
            if len(row) < 9 or row[0] != p["code"] or row[1] != p["title"] or row[2] != format_aspect_status(p["status"]) or row[4] != str(p["findings_count"]) or row[5] != str(len(p["open_gaps"])):
                errors.append(f"report.md 六方面态势行 {aid} 与底稿不符")

    _, md_as_rows = _find_md_table(rep_md_tables, ["产品/范围", "评价方面", "权威标准", "覆盖状态"])
    if md_as_rows is None or len(md_as_rows) != len(exp_as_dicts):
        errors.append("report.md 缺少核心表 1 (aspects-standards) 或行数与底稿不符")
    else:
        for row, exp in zip(md_as_rows, exp_as_dicts):
            if (
                len(row) < 10
                or row[0] != _norm_ws(_prod_label(exp["product_id"]))
                or row[1] != _norm_ws(_aspect_short(exp["aspect_id"]))
                or row[2] != _norm_ws(exp["standard_code"])
                or row[3] != _norm_ws(format_coverage_label(exp["coverage_status"]))
                or row[4] != _norm_ws(exp["native_metric"] or "—")
                or row[5] != _norm_ws(exp["native_band_or_state"] or "—")
                or row[6] != _norm_ws(exp["conditional_metric"] or "—")
                or row[7] != str(exp["premise_conflicts"])
                or row[8] != str(exp["normative_conflicts"])
                or row[9] != str(exp["scope_caveats"])
            ):
                errors.append(f"report.md 核心表 1 行 {exp['product_id']}/{exp['aspect_id']}/{exp['standard_code']} 与底稿不符")

    if backlog:
        _, md_bl_rows = _find_md_table(rep_md_tables, ["编号", "评价方面", "严重度", "根因分类", "下一版补强动作"])
        if md_bl_rows is None or len(md_bl_rows) != len(backlog):
            errors.append("report.md 缺少核心表 2 (实质缺口清单) 或行数与底稿不符")
        else:
            for row, item in zip(md_bl_rows, backlog):
                if (
                    len(row) < 10
                    or row[0] != _norm_ws(item["id"])
                    or row[1] != _norm_ws(_aspect_short(item["aspect_id"]))
                    or row[4] != item["severity"]
                    or row[5] != format_impact_share(item.get("impact_share_est"))
                    or row[6] != format_root_cause(item.get("root_cause"))
                    or row[8] != _norm_ws(item.get("summary") or "")
                    or row[9] != _norm_ws(item.get("remediation_action") or "—")
                ):
                    errors.append(f"report.md 核心表 2 行 {item['id']} 与底稿不符")

    if exp_claims_total:
        _, md_cl_rows = _find_md_table(rep_md_tables, ["声明编号", "冻结声明原文", "核验状态"])
        if md_cl_rows is None or len(md_cl_rows) != exp_claims_total:
            errors.append("report.md 缺少核心表 3 (交付声明核验表) 或行数与底稿不符")
        else:
            for row, cl in zip(md_cl_rows, claims):
                want_st = format_claim_status(cl["status"])
                if len(row) < 8 or row[0] != _norm_ws(cl["id"]) or row[1] != _norm_ws(cl["claim_text"]) or row[5] != want_st or row[6] != _norm_ws(cl.get("summary") or "—"):
                    errors.append(f"report.md 核心表 3 声明行 {cl['id']} 与底稿不符")
    else:
        if "declared_claims" not in rep_md_text:
            errors.append("report.md 在无 declared_claims 时缺少明确空声明说明")

    # 7b. aspects.md
    asp_md_text = (root / "aspects.md").read_text(encoding="utf-8")
    _check_legacy_text_leakage("aspects.md", asp_md_text, errors)
    for aid in ASPECTS_ORDER:
        meta = ASPECTS_META[aid]
        want_heading = f"## {meta['code']}. {meta['title']} ({aid})"
        if want_heading not in asp_md_text:
            errors.append(f"aspects.md 缺少方面章节标题: {want_heading}")
    asp_md_tables = _parse_md_tables(asp_md_text)

    if exp_recomp_html:
        _, md_rec_rows = _find_md_table(asp_md_tables, ["算例", "产品", "影响类别", "净值"])
        if md_rec_rows is None or len(md_rec_rows) != len(exp_recomp_html):
            errors.append("aspects.md 缺少原生矩阵复算表或行数与底稿不符")
        else:
            for row, (case, prod, ax_name, ver_s, net_s, unit) in zip(md_rec_rows, exp_recomp_html):
                if len(row) < 7 or row[0] != case or row[1] != prod or row[3] != _norm_ws(ax_name) or row[4] != _norm_ws(ver_s) or row[5] != net_s or row[6] != _norm_ws(unit):
                    errors.append(f"aspects.md recomputation {case}/{ax_name} 与底稿不符")

    _, md_sc_rows = _find_md_table(asp_md_tables, ["生命周期阶段", "审计发现数", "最高严重度", "核查状态"])
    if md_sc_rows is None or len(md_sc_rows) != len(exp_stage_cov):
        errors.append("aspects.md 缺少六阶段核查覆盖总览表或行数不符")
    else:
        for row, (_, lbl, cnt, sev, st_lbl) in zip(md_sc_rows, exp_stage_cov):
            if len(row) < 4 or row[0] != lbl or row[1] != str(cnt) or row[2] != sev or row[3] != st_lbl:
                errors.append(f"aspects.md 六阶段核查覆盖 {lbl} 与底稿不符")

    if exp_pef_study_total:
        _, md_ps_rows = _find_md_table(asp_md_tables, ["研究/产品", "研究 DQR", "档义", "无条件适用"])
        if md_ps_rows is None or len(md_ps_rows) != exp_pef_study_total:
            errors.append("aspects.md 缺少 PEF 研究级 DQR 表或行数与底稿不符")
        else:
            for row, exp in zip(md_ps_rows, st["pef"]["study"]):
                want_dqr = fmt_num(exp["result"].get("dqr"), 5)
                want_band = exp["result"].get("band_label", "—")
                want_uncond = "是" if exp["unconditional_eligible"] else "否"
                cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
                if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[2] != want_dqr or row[4] != want_band or row[5] != want_uncond or row[8] != want_cdqr:
                    errors.append(f"aspects.md PEF study {exp['id']} 与底稿不符")
            for row, (p, is_undeliv) in zip(md_ps_rows[len(st["pef"]["study"]):], uncov_pef):
                want_lbl = "未交付" if is_undeliv else "未评价"
                if len(row) < 6 or row[0] != "—" or row[1] != p or row[2] != "—" or row[4] != want_lbl or row[5] != "否":
                    errors.append(f"aspects.md PEF study 未评产品行 {p} 与预期 {want_lbl} 不符")

    if st["epa"]["flows"]:
        _, md_ef_rows = _find_md_table(asp_md_tables, ["流编号", "原卡来源", "前提冲突数", "条件重算变化"])
        if md_ef_rows is None or len(md_ef_rows) != len(st["epa"]["flows"]):
            errors.append("aspects.md 缺少 EPA 流级 DQI 表或行数与底稿不符")
        else:
            for row, exp in zip(md_ef_rows, st["epa"]["flows"]):
                if len(row) < 12 or row[0] != exp["id"] or row[9] != format_premise_label(exp["premise_status"]) or row[10] != str(len(exp["premise_conflicts"])) or row[11] != _norm_ws(format_epa_conditional(exp)):
                    errors.append(f"aspects.md EPA flow {exp['id']} 与底稿不符")

    if st["ilcd"]["datasets"]:
        _, md_il_rows = _find_md_table(asp_md_tables, ["数据集", "ILCD DQR", "档位", "前提状态"])
        if md_il_rows is None or len(md_il_rows) != len(st["ilcd"]["datasets"]):
            errors.append("aspects.md 缺少 ILCD 表或行数与底稿不符")
        else:
            for row, exp in zip(md_il_rows, st["ilcd"]["datasets"]):
                if len(row) < 8 or row[0] != _norm_ws(exp["id"]) or row[2] != fmt_num(exp["result"].get("dqr"), 4) or row[5] != exp["result"]["band"] or row[7] != format_premise_label(exp["premise_status"]):
                    errors.append(f"aspects.md ILCD {exp['id']} 与底稿不符")

    if st["ecoinvent"]["exchanges"]:
        _, md_ec_rows = _find_md_table(asp_md_tables, ["交换", "附加方差", "传播状态", "条件重算附加方差"])
        if md_ec_rows is None or len(md_ec_rows) != len(st["ecoinvent"]["exchanges"]):
            errors.append("aspects.md 缺少 ecoinvent 表或行数与底稿不符")
        else:
            for row, exp in zip(md_ec_rows, st["ecoinvent"]["exchanges"]):
                if len(row) < 8 or row[0] != _norm_ws(exp["id"]) or row[4] != fmt_num(exp["result"]["pedigree"].get("additional_variance"), 6) or row[7] != format_premise_label(exp["premise_status"]):
                    errors.append(f"aspects.md ecoinvent {exp['id']} 与底稿不符")

    # Verify normative scope_only honesty across all normative tables in aspects.md
    for hdrs, trows in asp_md_tables:
        if {"标准", "核查深度", "条款", "状态"} <= set(hdrs):
            idx_d = hdrs.index("核查深度")
            idx_s = hdrs.index("状态")
            for row in trows:
                if len(row) > max(idx_d, idx_s) and row[idx_d] == "scope_only" and row[idx_s] == "supported":
                    errors.append("aspects.md 出现 scope_only 标为 supported 的违规条款")

    # Verify facts table in aspects.md (parity with aspects.html)
    if audit.get("facts"):
        _, md_fact_rows = _find_md_table(asp_md_tables, ["事实编号", "对象", "来源性质", "声称证据层级", "根因分类"])
        if md_fact_rows is None or len(md_fact_rows) != len(audit["facts"]):
            errors.append("aspects.md 缺少核实事实台账表或行数与底稿不符")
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
                    errors.append(f"aspects.md facts {f['id']} 来源性质、证据层级、根因或摘要与底稿不符")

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
                errors.append(f"aspects.md findings-{aid} 行数与底稿 {len(af)} 不符")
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
                        errors.append(f"aspects.md findings-{aid} {f['id']} 状态/严重度/根因/摘要与底稿不符")

    # 7c. decisions.md
    dec_md_text = (root / "decisions.md").read_text(encoding="utf-8")
    _check_legacy_text_leakage("decisions.md", dec_md_text, errors)
    if dec and dec.get("chains"):
        dec_md_tables = _parse_md_tables(dec_md_text)
        _, md_dec_rows = _find_md_table(dec_md_tables, ["编号", "决策议题", "落地状态", "引用数"])
        if md_dec_rows is None or len(md_dec_rows) != len(dec["chains"]):
            errors.append("decisions.md 缺少决策链汇总表或行数与底稿不符")
        else:
            for row, ch in zip(md_dec_rows, dec["chains"]):
                if len(row) < 8 or row[0] != ch["id"] or row[4] != format_impl_label(ch["implementation"]) or row[7] != str(len(ch["refs"])):
                    errors.append(f"decisions.md 决策链 {ch['id']} 落地状态或引用数与底稿不符")
        if exp_hi_flat:
            _, hi_md_rows = _find_md_table(dec_md_tables, ["决策编号", "介入主体", "人工纠偏/补充内容", "最终落地状态"])
            if hi_md_rows is None or len(hi_md_rows) != len(exp_hi_flat):
                errors.append("decisions.md 缺少人工介入核查总览表或行数与底稿不符")
            else:
                for row, (cid, hi) in zip(hi_md_rows, exp_hi_flat):
                    want_when = _norm_ws(" / ".join(p for p in (hi.get("version"), hi.get("at")) if p) or "—")
                    want_resp = _norm_ws(hi.get("response") or "—")
                    want_refs = _norm_ws(", ".join(hi.get("refs") or []) or "—")
                    if (
                        len(row) < 7
                        or row[0] != cid
                        or row[1] != want_when
                        or row[2] != _norm_ws(hi.get("actor") or "用户/人工介入")
                        or row[3] != _norm_ws(hi.get("intervention"))
                        or row[4] != want_resp
                        or row[5] != format_human_landed_label(hi)
                        or row[6] != want_refs
                    ):
                        errors.append(f"decisions.md 人工介入 {cid} 全列内容与底稿不符")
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
                errors.append(f"decisions.md 决策链 {ch['id']} 背景正文与底稿不符")
            if want_dec not in sec_lines:
                errors.append(f"decisions.md 决策链 {ch['id']} 最终决定正文与底稿不符")
            if ch.get("evolution"):
                evo_parts = []
                for step in ch["evolution"]:
                    tag = " / ".join(p for p in (step.get("version"), step.get("at"), step.get("actor")) if p)
                    r_txt = f" [{', '.join(step['refs'])}]" if step.get("refs") else ""
                    evo_parts.append(f"{f'[{tag}] ' if tag else ''}{_norm_ws(step['summary'])}{r_txt}")
                want_evo = f"- **跨版本演进脉络**：{' → '.join(evo_parts)}"
                if want_evo not in sec_lines:
                    errors.append(f"decisions.md 决策链 {ch['id']} 跨版本演进脉络与底稿不符")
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
                    errors.append(f"decisions.md 决策链 {ch['id']} 人工介入正文与底稿不符")

    checks["markdown"] = len(errors) == md_before
    return _result(len(actual_files), checked_tables)
