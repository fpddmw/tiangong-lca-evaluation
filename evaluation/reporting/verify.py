"""Hard Invariant 3: Independent Report Readback Verification.

Independently parses emitted HTML (via stdlib HTMLParser), Markdown (pipe tables),
CSV tables (every header & column), AND evidence/record.json internal scientific
invariants — NEVER trusts manifest table lists or re-runs the renderer.

Catches both post-seal tampering AND pre-seal renderer corruption across:
  - manifest.json & evidence/record.json internal invariants (edition digest, status,
    summary counts, Hard Invariant 1 premise statuses, Hard Invariant 2 L1 guards,
    normative scope_only honesty, NaN/Inf JSON)
  - All core & conditional CSV tables (every column + exact band math laws)
  - All 4 HTML books & all 4 Markdown books (verdicts, DQR/bands, EPA/ILCD/ecoinvent,
    normative states, recomputed net values, lifecycle findings, decisions)
  - All forward AND return HTML anchors + source file links + non-empty excerpts
"""

import csv
from fractions import Fraction
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote

from ..analysis import data_quality as dq
from ..baseline import resolve_axis_name
from ..frozen import sha
from ..inputs import digest
from ..standards_eval import load_standards_registry
from .figures import fmt_num
from .locations import collect_cited_doc_aliases, collect_cited_refs, ev_anchor
from .markdown import (
    COVERAGE_LABELS,
    LEVEL_LABELS,
    format_epa_conditional,
    format_human_landed_label,
    format_impl_label,
    format_premise_label,
    select_recomputation_summary,
    stage_coverage_rows,
    uncovered_pef_study_products,
)

REQUIRED_CORE_FILES = (
    "manifest.json",
    "style.css",
    "index.html",
    "standards.html",
    "technical.html",
    "decisions.html",
    "report.md",
    "standards.md",
    "technical.md",
    "decisions.md",
    "evidence/record.json",
    "evidence/locations.html",
    "evidence/replay.html",
    "tables/use-matrix.csv",
    "tables/recomputation.csv",
    "tables/lifecycle-audit.csv",
    "tables/standards-summary.csv",
)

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


class _HtmlAuditParser(HTMLParser):
    """Independent stdlib HTML parser extracting ids, hrefs, tagged tables, KPIs, chain prose, and excerpts."""

    def __init__(self):
        super().__init__()
        self.ids = set()
        self.hrefs = []
        self.tables = {}
        self.duplicate_tables = []
        self.kpis = {}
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
        if self._cur_chain_field is not None:
            self._cf_buf.append(data)

    def handle_endtag(self, tag):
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
        # Split on unescaped pipes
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


def _verify_record_invariants(manifest, record, errors):
    """Verify manifest & evidence/record.json internal scientific invariants (P0-2)."""
    if manifest.get("schema") != "lca-report-manifest/6":
        errors.append(f"manifest.schema 无效: {manifest.get('schema')}")
    if record.get("schema") != "lca-report-record/6":
        errors.append(f"record.schema 无效: {record.get('schema')}")
    try:
        audit = record["audit"]
        meta = record["meta"]
        st = audit["standards"]
        denom = audit["denominator"]
        record_core = {k: record[k] for k in ("schema", "intake", "baseline", "audit", "decisions", "scripts")}
    except KeyError as exc:
        errors.append(f"evidence/record.json 缺少核心字段: {exc}")
        return

    expected_edition = f"{audit['status']}-{digest(record_core)[:12]}"
    if manifest.get("edition") != expected_edition or meta.get("edition") != expected_edition:
        errors.append(f"edition 指纹不一致: manifest={manifest.get('edition')}, meta={meta.get('edition')}, expected={expected_edition}")
    if audit.get("status") == "blocked":
        errors.append("record.json 中 audit.status 为 blocked，禁止放行")
    if audit.get("errors"):
        errors.append(f"record.json 包含未解决的 audit.errors ({len(audit['errors'])} 条)")
    if manifest.get("status") != audit.get("status") or meta.get("status") != audit.get("status"):
        errors.append("manifest / meta / audit 状态不一致")
    # Independently recompute 5-family coverage from actual standard lists (never trust summary blindly!)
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
    evaluated_fams = 0
    for fam, cnt in actual_counts.items():
        c_entry = cov.get(fam, {}) if isinstance(cov, dict) else {}
        c_st = c_entry.get("status")
        if cnt > 0:
            evaluated_fams += 1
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

    unanswered = denom.get("unanswered", [])
    if audit.get("status") == "ready" and (unanswered or recomp_missing):
        errors.append(f"audit.status 宣称 ready 但仍有未答原命题或未评价标准体系: unanswered={unanswered}, missing_families={recomp_missing}")
    if denom.get("answered") != len(audit.get("verdicts", [])):
        errors.append("denominator.answered 与 verdicts 数量不符")
    if denom.get("expected") != denom.get("answered", 0) + len(unanswered):
        errors.append("denominator 计数不自洽 (expected != answered + unanswered)")

    # Re-verify standards summary counts against actual lists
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

    # Verify PEF unconditional_eligible, proxy-cap study guard & premise_status consistency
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
    known_fact_ids = {f["id"] for f in audit.get("facts", []) if isinstance(f, dict) and f.get("id")}
    for fam, key in (("pef", "datasets"), ("epa", "flows"), ("epa", "processes"), ("epa", "reviews"), ("ilcd", "datasets"), ("ecoinvent", "exchanges")):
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

    # Verify normative scope_only honesty against standards/sources.json
    reg = load_standards_registry()
    for ns in st.get("normative", []):
        meta_s = reg.get(ns.get("code"), {})
        if meta_s.get("class") == "仅范围" and ns.get("depth") == "full_text_verified" and not ns.get("authorized_text_refs"):
            errors.append(f"record.json 规范 {ns.get('code')} 缺少授权正文引用却标为 full_text_verified")
        for cl in ns.get("clauses", []):
            if ns.get("depth") == "scope_only" and cl.get("state") == "supported":
                errors.append(f"record.json 规范 {ns.get('code')}/{cl.get('clause')} 缺正文却标为 supported")

    # Verify Hard Invariant 2 verdict rules inside record.json (independently re-checking baseline/findings/standards/comparisons!)
    from ..audit_check import _comparison_reversible, _has_valid_comparison_calc, _product_blockers

    baseline = record["baseline"]
    intake = record["intake"]
    lifecycle = audit.get("lifecycle_audit", [])
    calcs = audit.get("calculations", {})
    cmp_qids = {
        c.get("id")
        for u in intake.get("uses", [])
        for c in (u.get("compare") or [])
        if isinstance(c, dict) and c.get("id")
    }
    facts = audit.get("facts", [])
    for v in audit.get("verdicts", []):
        lvl = v.get("level")
        indep_blockers = []
        if lvl == "L1":
            if evaluated_fams == 0:
                indep_blockers.append("五类标准均无实质评价记录")
            for p in v.get("products", []):
                indep_blockers.extend(_product_blockers(p, baseline, lifecycle, st, calcs, facts=facts))
            if v.get("direction") or v.get("question_id") in cmp_qids:
                indep_blockers.extend(_comparison_reversible(v, calcs))
                if not _has_valid_comparison_calc(set(v.get("products", [])), calcs):
                    indep_blockers.append("比较型 L1 缺少覆盖全部待比产品的定量稳健性复算")
        if lvl == "L1" and (
            v.get("blockers")
            or indep_blockers
            or (isinstance(v.get("counterexample"), str) and v["counterexample"].strip())
        ):
            errors.append(f"record.json 裁决 {v.get('id')} 存在阻断项或反例却判为 L1")
        if lvl == "L4" and not (isinstance(v.get("counterexample"), str) and v["counterexample"].strip()):
            errors.append(f"record.json 裁决 {v.get('id')} 判为 L4 但缺少反例")
        if lvl == "L2" and not (isinstance(v.get("conditions"), str) and v["conditions"].strip()):
            errors.append(f"record.json 裁决 {v.get('id')} 判为 L2 但缺少成立条件")
        alt = v.get("scoped_alternative")
        if isinstance(alt, dict) and alt.get("level") == "L1":
            errors.append(f"record.json 裁决 {v.get('id')} scoped_alternative 违规使用 L1")

    # Verify decisions internal invariants if present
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


def _check_csv_schema(name, fieldnames, expected_headers, rows, expected_len, errors):
    if fieldnames != expected_headers:
        errors.append(f"{name} 表头不匹配: got={fieldnames}, expected={expected_headers}")
        return False
    if len(rows) != expected_len:
        errors.append(f"{name} 行数 {len(rows)} 与底稿 {expected_len} 不符")
        return False
    for idx, row in enumerate(rows, 1):
        if None in row or any(v is None for v in row.values()):
            errors.append(f"{name} 第 {idx}行列数与表头不匹配（多列或截断）")
            return False
    return True


def verify_report(report_dir):
    """Independently verify a sealed v6 report directory across manifest, record, CSV, HTML, Markdown & anchors."""
    root = Path(report_dir)
    errors = []
    if not root.is_dir() or root.is_symlink():
        return dict(ok=False, status="failed", errors=[f"报告目录不存在或为符号链接: {report_dir}"], checked_files=0, checked_tables=[])

    # 1. Safe non-following filesystem walk (reject symlinks & non-regular entries)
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
            if rel != "manifest.json":
                actual_files[rel] = sha(fp.read_bytes())

    for req_file in REQUIRED_CORE_FILES:
        if req_file != "manifest.json" and req_file not in actual_files:
            errors.append(f"缺少必要交付文件: {req_file}")
    if not (root / "manifest.json").is_file() or (root / "manifest.json").is_symlink():
        errors.append("缺少必要交付文件: manifest.json")
    if errors:
        return dict(ok=False, status="failed", errors=errors, checked_files=len(actual_files), checked_tables=[])

    try:
        manifest = _strict_json(root / "manifest.json")
        record_raw = (root / "evidence" / "record.json").read_bytes()
        record = _strict_json(root / "evidence" / "record.json")
    except (ValueError, KeyError, OSError) as exc:
        return dict(ok=False, status="failed", errors=[f"JSON 解析或非有限数值错误: {exc}"], checked_files=len(actual_files), checked_tables=[])

    if manifest.get("outputs") != actual_files:
        missing = sorted(set(manifest.get("outputs", {})) - set(actual_files))
        extra = sorted(set(actual_files) - set(manifest.get("outputs", {})))
        changed = sorted(k for k in actual_files.keys() & manifest.get("outputs", {}).keys() if actual_files[k] != manifest["outputs"][k])
        errors.append(f"交付清单 SHA-256 不一致 (缺失={missing}, 新增={extra}, 篡改={changed})")
    if sha(record_raw) != manifest.get("record_sha256"):
        errors.append("manifest.record_sha256 与 evidence/record.json 不一致")

    # 2. Internal record.json & manifest scientific invariants (P0-2)
    _verify_record_invariants(manifest, record, errors)
    if any("缺少核心字段" in e for e in errors):
        return dict(ok=False, status="failed", errors=errors, checked_files=len(actual_files), checked_tables=[])

    intake = record["intake"]
    baseline = record["baseline"]
    audit = record["audit"]
    st = audit["standards"]
    dec = record.get("decisions")

    # 3. Verify archived flat evidence copies for ALL cited documents (and any extra copied source-* files)
    ev_links, _ = collect_cited_refs(intake, baseline, audit, dec, record.get("scripts", {}))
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

    # 4. Independently derive required CSV tables from record.json
    expected_tables = ["use-matrix.csv", "recomputation.csv", "lifecycle-audit.csv", "standards-summary.csv"]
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
    if dec and dec.get("chains"):
        expected_tables.append("decisions.csv")
        if any(c.get("human_interventions") for c in dec["chains"]):
            expected_tables.append("human-interventions.csv")

    for tbl in expected_tables:
        if f"tables/{tbl}" not in actual_files:
            errors.append(f"缺少必要数据底表: tables/{tbl}")

    # 5. Full schema + EVERY-COLUMN CSV verification (P0-3)
    checked_tables = []

    def load_csv(tbl):
        try:
            return _read_csv(root / "tables" / tbl)
        except (csv.Error, UnicodeDecodeError, OSError) as exc:
            errors.append(f"CSV 解析失败 tables/{tbl}: {exc}")
            return None, None

    if "tables/use-matrix.csv" in actual_files:
        hdr, rows = load_csv("use-matrix.csv")
        want_h = ["id", "question_id", "use", "products", "original_question", "level", "summary", "conditions", "limitations", "counterexample", "scoped_alternative_level", "blockers_count"]
        if hdr is not None and _check_csv_schema("use-matrix.csv", hdr, want_h, rows, len(audit["verdicts"]), errors):
            checked_tables.append("use-matrix.csv")
            for r, exp in zip(rows, audit["verdicts"]):
                exp_row = [
                    exp["id"],
                    exp.get("question_id") or "",
                    exp["use"],
                    ",".join(exp["products"]),
                    exp["original_question"],
                    exp["level"],
                    exp["summary"] or "",
                    exp.get("conditions") or "",
                    exp.get("limitations") or "",
                    exp.get("counterexample") or "",
                    (exp.get("scoped_alternative") or {}).get("level") or "",
                    str(len(exp.get("blockers", []))),
                ]
                got_row = [r[k] for k in want_h]
                if got_row != exp_row:
                    errors.append(f"use-matrix.csv 条目 {exp['id']} 存在列篡改或不一致")

    if "tables/recomputation.csv" in actual_files:
        hdr, rows = load_csv("recomputation.csv")
        want_h = ["case", "product", "stage", "axis", "axis_name", "method_version", "unit", "net", "positive", "negative_magnitude", "cancellation", "max_scaled_residual"]
        exp_recomp = [
            (case, m["product"], m["stage"], ax, resolve_axis_name(ax, p.get("name")), p["version"], p["unit"], p["net"], p["positive"], p["negative_magnitude"], p.get("cancellation"), max((v["scaled"] for v in m["residuals"].values()), default=0.0))
            for case, m in sorted(baseline.get("models", {}).items())
            for ax, p in sorted(m["panels"].items())
        ]
        if hdr is not None and _check_csv_schema("recomputation.csv", hdr, want_h, rows, len(exp_recomp), errors):
            checked_tables.append("recomputation.csv")
            for r, exp in zip(rows, exp_recomp):
                if (r["case"], r["product"], r["stage"], r["axis"], r["axis_name"], r["method_version"], r["unit"]) != exp[:7]:
                    errors.append(f"recomputation.csv {exp[0]}/{exp[3]} 元数据不符")
                for col, ev_num in zip(want_h[7:], exp[7:]):
                    if not _close(r[col], ev_num):
                        errors.append(f"recomputation.csv {exp[0]}/{exp[3]} 列 {col}={r[col]} 与基线 {ev_num} 不符")

    if "tables/lifecycle-audit.csv" in actual_files:
        hdr, rows = load_csv("lifecycle-audit.csv")
        want_h = ["id", "stage", "products", "status", "severity", "summary", "refs"]
        exp_f = audit.get("lifecycle_audit", [])
        if hdr is not None and _check_csv_schema("lifecycle-audit.csv", hdr, want_h, rows, len(exp_f), errors):
            checked_tables.append("lifecycle-audit.csv")
            for r, f in zip(rows, exp_f):
                exp_row = [
                    f["id"],
                    f.get("stage", "cross_stage"),
                    ",".join(f.get("products") or ([f["product"]] if f.get("product") else [])),
                    f.get("status", ""),
                    f.get("severity", ""),
                    f.get("summary", ""),
                    ";".join(f.get("refs", [])),
                ]
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"lifecycle-audit.csv 条目 {f['id']} 内容与底稿不符")

    if "tables/standards-summary.csv" in actual_files:
        hdr, rows = load_csv("standards-summary.csv")
        want_h = ["family", "coverage_status", "primary_count", "secondary_count", "premise_conflicts", "normative_conflicts"]
        ss = st["summary"]
        cov_map = st.get("coverage", {})
        exp_ss = [
            ["PEF", cov_map.get("pef", {}).get("status", "evaluated"), str(ss["pef"]["study"]), str(ss["pef"]["datasets"]), str(ss["pef"]["premise_conflicts"]), "0"],
            ["EPA", cov_map.get("epa", {}).get("status", "evaluated"), str(ss["epa"]["processes"]), str(ss["epa"]["flows"]), str(ss["epa"]["premise_conflicts"]), "0"],
            ["ILCD", cov_map.get("ilcd", {}).get("status", "evaluated"), str(ss["ilcd"]["datasets"]), "0", str(ss["ilcd"]["premise_conflicts"]), "0"],
            ["ecoinvent", cov_map.get("ecoinvent", {}).get("status", "evaluated"), "0", str(ss["ecoinvent"]["exchanges"]), str(ss["ecoinvent"]["premise_conflicts"]), "0"],
            ["normative", cov_map.get("normative", {}).get("status", "evaluated"), str(ss["normative"]["standards"]), str(ss["normative"]["clauses"]), "0", str(ss["normative"]["conflicts"])],
        ]
        if hdr is not None and _check_csv_schema("standards-summary.csv", hdr, want_h, rows, len(exp_ss), errors):
            checked_tables.append("standards-summary.csv")
            for r, exp_row in zip(rows, exp_ss):
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"standards-summary.csv {exp_row[0]} 汇总计数与底稿不符")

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
                exp_dqr = exp["result"].get("dqr")
                if not _close(r["dqr"], exp_dqr):
                    errors.append(f"pef-study.csv {exp['id']} DQR={r['dqr']} 与底稿 {exp_dqr} 不符")
                exp_cdqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                if not _close(r["conditional_dqr"], exp_cdqr):
                    errors.append(f"pef-study.csv {exp['id']} conditional_dqr={r['conditional_dqr']} 与底稿 {exp_cdqr} 不符")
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
                exp_dqr = exp["result"].get("dqr")
                if not _close(r["dqr"], exp_dqr):
                    errors.append(f"pef-datasets.csv {exp['id']} DQR={r['dqr']} 与底稿 {exp_dqr} 不符")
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
        want_h = ["code", "edition", "depth", "applicable", "clause", "state", "basis"]
        exp_norm = [
            [s["code"], s["edition"], s["depth"], str(s["applicable"]).lower(), cl["clause"], cl["state"], cl["basis"]]
            for s in st["normative"]
            for cl in s["clauses"]
        ]
        if hdr is not None and _check_csv_schema("normative-clauses.csv", hdr, want_h, rows, len(exp_norm), errors):
            checked_tables.append("normative-clauses.csv")
            for r, exp_row in zip(rows, exp_norm):
                if [r[k] for k in want_h] != exp_row:
                    errors.append(f"normative-clauses.csv {exp_row[0]}/{exp_row[4]} 与底稿不符")
                if r["depth"] == "scope_only" and r["state"] == "supported":
                    errors.append(f"normative-clauses.csv {r['code']}/{r['clause']} 缺正文却印出 supported")

    if "tables/decisions.csv" in actual_files and dec and dec.get("chains"):
        hdr, rows = load_csv("decisions.csv")
        want_h = ["id", "topic", "products", "implementation_status", "execution_verified", "target", "before_value", "after_value", "unit", "refs_count"]
        if hdr is not None and _check_csv_schema("decisions.csv", hdr, want_h, rows, len(dec["chains"]), errors):
            checked_tables.append("decisions.csv")
            for r, exp in zip(rows, dec["chains"]):
                impl = exp["implementation"]
                want_ev = "" if impl.get("execution_verified") is None else str(impl["execution_verified"]).lower()
                if (r["id"], r["topic"], r["products"], r["implementation_status"], r["execution_verified"], r["target"], r["unit"], r["refs_count"]) != (
                    exp["id"],
                    exp["topic"],
                    ",".join(exp["products"]),
                    impl["status"],
                    want_ev,
                    impl.get("target") or "",
                    impl.get("unit") or "",
                    str(len(exp["refs"])),
                ):
                    errors.append(f"decisions.csv {exp['id']} 元数据或状态与底稿不符")
                if not _close(r["before_value"], impl.get("before_value")) or not _close(r["after_value"], impl.get("after_value")):
                    errors.append(f"decisions.csv {exp['id']} 前后数值与底稿不符")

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

    # 6. Independent HTMLParser readback across ALL 6 HTML files (P0-1 & P0-4)
    html_rel_paths = [
        "index.html",
        "standards.html",
        "technical.html",
        "decisions.html",
        "evidence/locations.html",
        "evidence/replay.html",
    ]
    parsed_html = {}
    for rel in html_rel_paths:
        text = (root / rel).read_text(encoding="utf-8")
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

    # Verify EVERY relative href + fragment (forward AND return backlinks + source files!)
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
            if target_rel not in actual_files:
                errors.append(f"{rel} 链接指向不存在的文件: {raw_href}")
                continue
            if sep and frag and target_rel in parsed_html:
                if frag not in parsed_html[target_rel].ids:
                    errors.append(f"{rel} 链接指向不存在的锚点: {raw_href}")

    # Verify HTML table & summary KPI parity against record.json!
    # 6a. index.html KPI cards (exact anchored equality), use-matrix (full prose) & standards-summary (with coverage)
    idx_kpis = parsed_html["index.html"].kpis
    bs = baseline["summary"]
    dec_sum = (dec or {}).get("summary", {})
    dec_ver = dec_sum.get("verified_model_updates", 0)
    dec_unver = dec_sum.get("unverified_model_updates", 0)
    dec_hi = dec_sum.get("human_interventions", 0)
    dec_hi_ok = dec_sum.get("human_interventions_landed", 0)
    dec_sub = (
        f"附模型/执行引用 {dec_ver} · 仅改文稿 {dec_sum.get('document_only', 0)}"
        + (f" · 待补证 {dec_unver}" if dec_unver else "")
        + (f" · 人工介入 {dec_hi}（已入矩阵 {dec_hi_ok}）" if dec_hi else "")
    )
    exp_kpis = {
        "models": _norm_ws(f"预期产品 / 已复算模型 {bs['expected_products']} / {bs['verified_models']} 未交付 {bs['undelivered_products']} · 失败 {bs['failed_models']}"),
        "questions": _norm_ws(f"冻结原命题作答 {audit['denominator']['answered']} / {audit['denominator']['expected']} 状态：{record['meta']['status']}"),
        "conflicts": _norm_ws(f"标准事实前提冲突 {st['summary']['total_premise_conflicts']} 规范条款冲突：{st['summary']['total_normative_conflicts']}"),
        "decisions": _norm_ws(f"建模决策链 {dec_sum.get('chains', 0)} {dec_sub}"),
    }
    for k_name, exp_exact in exp_kpis.items():
        if idx_kpis.get(k_name, "") != exp_exact:
            errors.append(f"index.html KPI 卡片 {k_name} 数值与底稿不符 (got={idx_kpis.get(k_name)!r}, expected={exp_exact!r})")

    idx_tbl = parsed_html["index.html"].tables.get("use-matrix", [])
    idx_body = idx_tbl[1:] if len(idx_tbl) > 1 else []
    exp_idx_count = len(audit["verdicts"]) + len(audit["denominator"].get("unanswered_details", []))
    if len(idx_body) != exp_idx_count:
        errors.append(f"index.html 裁决矩阵行数 {len(idx_body)} 与底稿 {exp_idx_count} 不符")
    for row, exp in zip(idx_body, audit["verdicts"]):
        want_lvl = LEVEL_LABELS.get(exp["level"], exp["level"])
        want_cond = _norm_ws(exp.get("conditions") or exp.get("limitations") or "—")
        want_ce = _norm_ws(exp.get("counterexample") or "")
        if (
            len(row) < 9
            or row[0] != _norm_ws(exp["id"])
            or row[3] != want_lvl
            or _norm_ws(exp["original_question"]) not in row[2]
            or row[4] != _norm_ws(exp.get("summary") or "")
            or want_cond not in row[5]
            or (want_ce and want_ce not in row[5])
        ):
            errors.append(f"index.html 裁决行 {exp['id']} 等级/原命题/核心判断/条件反证与底稿不符 (got={row[:6]})")
        alt = exp.get("scoped_alternative")
        if alt and (
            len(row) < 7
            or LEVEL_LABELS.get(alt["level"], alt["level"]) not in row[6]
            or _norm_ws(alt.get("summary") or "") not in row[6]
        ):
            errors.append(f"index.html 裁决行 {exp['id']} 较弱限定结论等级或摘要不符")
    idx_ss = parsed_html["index.html"].tables.get("standards-summary", [])[1:]
    ss = st["summary"]
    cov_map = st.get("coverage", {})
    exp_idx_ss = [
        (str(ss["pef"]["study"]), str(ss["pef"]["datasets"]), str(ss["pef"]["premise_conflicts"]), COVERAGE_LABELS.get(cov_map.get("pef", {}).get("status", "evaluated"), "—")),
        (str(ss["epa"]["processes"]), str(ss["epa"]["flows"]), str(ss["epa"]["premise_conflicts"]), COVERAGE_LABELS.get(cov_map.get("epa", {}).get("status", "evaluated"), "—")),
        (str(ss["ilcd"]["datasets"]), "—", str(ss["ilcd"]["premise_conflicts"]), COVERAGE_LABELS.get(cov_map.get("ilcd", {}).get("status", "evaluated"), "—")),
        ("—", str(ss["ecoinvent"]["exchanges"]), str(ss["ecoinvent"]["premise_conflicts"]), COVERAGE_LABELS.get(cov_map.get("ecoinvent", {}).get("status", "evaluated"), "—")),
        (str(ss["normative"]["standards"]), str(ss["normative"]["clauses"]), str(ss["normative"]["conflicts"]), COVERAGE_LABELS.get(cov_map.get("normative", {}).get("status", "evaluated"), "—")),
    ]
    if len(idx_ss) != len(exp_idx_ss):
        errors.append("index.html standards-summary 行数与底稿不符")
    else:
        for row, exp_t in zip(idx_ss, exp_idx_ss):
            if len(row) < 5 or (row[1], row[2], row[3]) != exp_t[:3] or exp_t[3] not in row[4]:
                errors.append(f"index.html standards-summary 计数或覆盖状态与底稿不符 (got={row[:5]}, expected={exp_t})")

    # 6b. standards.html PEF / EPA / ILCD / ecoinvent / normative / premise-conflicts tables
    st_tables = parsed_html["standards.html"].tables
    uncov_pef = uncovered_pef_study_products(baseline, st)
    exp_pef_study_total = len(st["pef"]["study"]) + len(uncov_pef)
    if exp_pef_study_total:
        rows = st_tables.get("pef-study", [])[1:]
        if len(rows) != exp_pef_study_total:
            errors.append(f"standards.html pef-study 行数 {len(rows)} 与底稿 {exp_pef_study_total} 不符")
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
                errors.append(f"standards.html pef-study {exp['id']} DQR/档义/无条件/条件重算与底稿不符 (got={row[:8]})")
            if exp["result"].get("dqr") is not None:
                try:
                    float(row[2])
                    exact_v = Fraction(exp["result"]["dqr_fraction"]) if exp["result"].get("dqr_fraction") else float(row[2])
                    if dq.pef_band_label(dq.pef_band(exact_v)) not in row[3]:
                        errors.append(f"standards.html pef-study {exp['id']} DQR={row[2]} 与印出档义矛盾")
                except (ValueError, TypeError):
                    errors.append(f"standards.html pef-study {exp['id']} DQR 数值无法解析: {row[2]}")
        for row, (p, is_undeliv) in zip(rows[len(st["pef"]["study"]):], uncov_pef):
            want_lbl = "未交付" if is_undeliv else "未评价"
            want_uncond_u = "否（未交付）" if is_undeliv else "否（未评价）"
            if len(row) < 5 or row[0] != "—" or row[1] != p or row[2] != "—" or row[3] != want_lbl or row[4] != want_uncond_u:
                errors.append(f"standards.html pef-study 未评产品行 {p} 与预期 {want_lbl} 不符 (got={row[:5]})")
    if st["pef"]["datasets"]:
        rows = st_tables.get("pef-datasets", [])[1:]
        if len(rows) != len(st["pef"]["datasets"]):
            errors.append("standards.html pef-datasets 行数与底稿不符")
        for row, exp in zip(rows, st["pef"]["datasets"]):
            want_dqr = fmt_num(exp["result"].get("dqr"), 5)
            want_band = exp["result"].get("band_label", "—")
            cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
            want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
            if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[3] != want_dqr or row[4] != want_band or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cdqr:
                errors.append(f"standards.html pef-datasets {exp['id']} DQR/档义/前提状态/条件重算与底稿不符")
    if st["epa"]["flows"]:
        rows = st_tables.get("epa-flows", [])[1:]
        if len(rows) != len(st["epa"]["flows"]):
            errors.append("standards.html epa-flows 行数与底稿不符")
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
                errors.append(f"standards.html epa-flows {exp['id']} 评分、冲突数或条件重算与底稿不符")
    if st["epa"]["processes"]:
        rows = st_tables.get("epa-processes", [])[1:]
        if len(rows) != len(st["epa"]["processes"]):
            errors.append("standards.html epa-processes 行数与底稿不符")
        for row, exp in zip(rows, st["epa"]["processes"]):
            want_dqi = fmt_num(exp["result"].get("dqi")) if exp["result"].get("dqi") is not None else "边界复核"
            if len(row) < 7 or row[0] != exp["id"] or row[2] != fmt_num(exp["result"].get("score"), 4) or row[3] != want_dqi or row[5] != format_premise_label(exp["premise_status"]) or row[6] != str(len(exp["premise_conflicts"])):
                errors.append(f"standards.html epa-processes {exp['id']} 得分/DQI/前提状态/冲突数与底稿不符")
    if st["epa"]["reviews"]:
        rows = st_tables.get("epa-reviews", [])[1:]
        if len(rows) != len(st["epa"]["reviews"]):
            errors.append("standards.html epa-reviews 行数与底稿不符")
        for row, exp in zip(rows, st["epa"]["reviews"]):
            if len(row) < 7 or row[0] != exp["id"] or row[2] != fmt_num(exp["result"].get("dqi")) or row[5] != format_premise_label(exp["premise_status"]) or row[6] != str(len(exp["premise_conflicts"])):
                errors.append(f"standards.html epa-reviews {exp['id']} 评审 DQI/前提状态/冲突数与底稿不符")
    if st["ilcd"]["datasets"]:
        rows = st_tables.get("ilcd-datasets", [])[1:]
        if len(rows) != len(st["ilcd"]["datasets"]):
            errors.append("standards.html ilcd-datasets 行数与底稿不符")
        for row, exp in zip(rows, st["ilcd"]["datasets"]):
            cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
            want_cdqr = fmt_num(cond_dqr, 4) if cond_dqr is not None else "—"
            if len(row) < 8 or row[0] != _norm_ws(exp["id"]) or row[2] != fmt_num(exp["result"].get("dqr"), 4) or exp["result"]["band"] not in row[5] or row[6] != format_premise_label(exp["premise_status"]) or row[7] != want_cdqr:
                errors.append(f"standards.html ilcd-datasets {exp['id']} DQR/档位/前提状态/条件重算与底稿不符")
    if st["ecoinvent"]["exchanges"]:
        rows = st_tables.get("ecoinvent-exchanges", [])[1:]
        if len(rows) != len(st["ecoinvent"]["exchanges"]):
            errors.append("standards.html ecoinvent-exchanges 行数与底稿不符")
        for row, exp in zip(rows, st["ecoinvent"]["exchanges"]):
            cond_av = ((exp.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance")
            want_cav = fmt_num(cond_av, 6) if cond_av is not None else "—"
            if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[4] != fmt_num(exp["result"]["pedigree"].get("additional_variance"), 6) or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cav:
                errors.append(f"standards.html ecoinvent-exchanges {exp['id']} 方差/前提状态/条件重算与底稿不符")
    if st["premise_conflicts"]:
        rows = st_tables.get("premise-conflicts", [])[1:]
        if len(rows) != len(st["premise_conflicts"]):
            errors.append("standards.html premise-conflicts 行数与底稿不符")
        for row, exp in zip(rows, st["premise_conflicts"]):
            if len(row) < 6 or row[0] != exp["family"] or row[1] != str(exp.get("target", "")) or row[2] != str(exp["field"]):
                errors.append(f"standards.html premise-conflicts {exp.get('target')} 与底稿不符")
    if st.get("normative"):
        exp_n_rows = [
            (s["code"], s["depth"], cl["clause"], cl["state"])
            for s in st["normative"]
            for cl in (s["clauses"] or [dict(clause="—", state="inapplicable" if not s["applicable"] else "unknown")])
        ]
        rows = st_tables.get("normative-clauses", [])[1:]
        if len(rows) != len(exp_n_rows):
            errors.append(f"standards.html normative-clauses 行数 {len(rows)} 与底稿 {len(exp_n_rows)} 不符")
        else:
            for row, (code, depth, cl, state) in zip(rows, exp_n_rows):
                if len(row) < 4 or not row[0].startswith(code) or row[1] != depth or not row[2].startswith(cl) or row[3] != state:
                    errors.append(f"standards.html normative-clauses {code}/{cl} 深度或状态与底稿不符")
                if row[1] == "scope_only" and row[3] == "supported":
                    errors.append("standards.html 出现 scope_only 标为 supported 的违规条款")

    # 6c. technical.html stage-coverage, recomputation & lifecycle-audit
    tech_tables = parsed_html["technical.html"].tables
    exp_stage_cov = stage_coverage_rows(audit.get("lifecycle_audit", []))
    st_cov_rows = tech_tables.get("stage-coverage", [])[1:]
    if len(st_cov_rows) != len(exp_stage_cov):
        errors.append(f"technical.html stage-coverage 行数 {len(st_cov_rows)} 与 6 阶段不符")
    else:
        for row, (_, lbl, cnt, sev, st_lbl) in zip(st_cov_rows, exp_stage_cov):
            if len(row) < 4 or row[0] != lbl or row[1] != str(cnt) or row[2] != sev or row[3] != st_lbl:
                errors.append(f"technical.html stage-coverage {lbl} 与底稿不符 (got={row[:4]})")
    recomp_summary_items, _, _ = select_recomputation_summary(baseline)
    exp_recomp_html = [
        (case, m["product"], ax_name, p["version"], fmt_num(p["net"], 6), p["unit"])
        for case, m, _, ax_name, p, _ in recomp_summary_items
    ]
    if exp_recomp_html:
        rows = tech_tables.get("recomputation", [])[1:]
        if len(rows) != len(exp_recomp_html):
            errors.append(f"technical.html recomputation 行数 {len(rows)} 与底稿 {len(exp_recomp_html)} 不符")
        for row, (case, prod, ax_name, ver_s, net_s, unit) in zip(rows, exp_recomp_html):
            want_axis_col = _norm_ws(f"{ax_name} ({ver_s})")
            if len(row) < 6 or row[0] != case or row[1] != prod or row[3] != want_axis_col or row[4] != net_s or row[5] != _norm_ws(unit):
                errors.append(f"technical.html recomputation {case}/{ax_name} 数值、版本或单位与底稿不符 (got={row[:6]})")
    if audit.get("lifecycle_audit"):
        rows = tech_tables.get("lifecycle-audit", [])[1:]
        if len(rows) != len(audit["lifecycle_audit"]):
            errors.append(f"technical.html lifecycle-audit 行数 {len(rows)} 与底稿不符")
        for row, f in zip(rows, audit["lifecycle_audit"]):
            if len(row) < 5 or row[0] != f["id"] or row[3] != f.get("status", "") or row[4] != f.get("severity", ""):
                errors.append(f"technical.html lifecycle-audit {f['id']} 状态或严重度与底稿不符")

    # 6d. decisions.html (summary table + full context/decision/evolution/human-in-the-loop readback + replay proof cross-check)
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
            if len(row) < 7 or row[0] != ch["id"] or row[3] != want_impl or row[6] != str(len(ch["refs"])):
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
            # Cross-check history-based execution_verified=True against actual replayed events in evidence/replay.html!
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
                        errors.append(f"decisions.html 人工介入 {cid} 全列内容（时间/主体/纠偏/响应/落地/定位）与底稿不符")

    # 7. Independent Markdown pipe-table & executive summary readback across ALL 4 Markdown books
    # 7a. report.md (executive summary bullets + verdicts matrix + standards summary table)
    rep_md_text = (root / "report.md").read_text(encoding="utf-8")
    rep_md_lines = [ln.strip() for ln in rep_md_text.splitlines()]
    exp_dec_md = (
        f"- **建模决策链**：{dec_sum.get('chains', 0)} 条（附模型/执行引用 {dec_ver} / 仅改文稿 {dec_sum.get('document_only', 0)}"
        + (f" / 待补模型证据 {dec_unver}" if dec_unver else "")
        + (f" / 人工介入 {dec_hi}（已入矩阵 {dec_hi_ok}）" if dec_hi else "")
        + "）"
    )
    exp_md_bullets = [
        f"- **评价对象**：{intake.get('company', '')}（预期产品 {bs['expected_products']} 项；已复算模型 {bs['verified_models']} 个；复算失败 {bs['failed_models']} 个；未交付产品 {bs['undelivered_products']} 项）",
        f"- **问题作答分母**：{audit['denominator']['answered']} / {audit['denominator']['expected']} 项原命题已作答",
        f"- **标准前提冲突**：{st['summary']['total_premise_conflicts']} 项（PEF {st['summary']['pef']['premise_conflicts']} / EPA {st['summary']['epa']['premise_conflicts']} / ILCD {st['summary']['ilcd']['premise_conflicts']} / ecoinvent {st['summary']['ecoinvent']['premise_conflicts']}）；规范条款冲突：{st['summary']['total_normative_conflicts']} 项",
        exp_dec_md,
    ]
    for b_txt in exp_md_bullets:
        if b_txt not in rep_md_lines:
            errors.append(f"report.md 一页总览计数与底稿不符，缺失精确摘要行: {b_txt}")
    rep_md_tables = _parse_md_tables(rep_md_text)
    _, md_v_rows = _find_md_table(rep_md_tables, ["编号", "冻结原命题", "适用等级"])
    if md_v_rows is None or len(md_v_rows) != exp_idx_count:
        errors.append("report.md 缺少产品×用途裁决矩阵或行数与底稿不符")
    else:
        for row, exp in zip(md_v_rows, audit["verdicts"]):
            want_lvl = LEVEL_LABELS.get(exp["level"], exp["level"])
            want_cond = _norm_ws(exp.get("conditions") or exp.get("limitations") or "—")
            want_ce = _norm_ws(exp.get("counterexample") or "—")
            if (
                len(row) < 9
                or row[0] != _norm_ws(exp["id"])
                or row[3] != _norm_ws(exp["original_question"])
                or row[4] != want_lvl
                or row[5] != _norm_ws(exp.get("summary") or "")
                or row[6] != want_cond
                or row[7] != want_ce
            ):
                errors.append(f"report.md 裁决行 {exp['id']} 等级/原命题/核心判断/条件反证与底稿不符")
            alt = exp.get("scoped_alternative")
            if alt and (
                LEVEL_LABELS.get(alt["level"], alt["level"]) not in row[8]
                or _norm_ws(alt.get("summary") or "") not in row[8]
            ):
                errors.append(f"report.md 裁决行 {exp['id']} 较弱限定结论等级或摘要不符")
    _, md_ss_rows = _find_md_table(rep_md_tables, ["标准体系", "研究/过程/标准数", "数据集/流/条款数", "冲突数"])
    if md_ss_rows is None or len(md_ss_rows) != len(exp_idx_ss):
        errors.append("report.md 缺少五类标准对标摘要表或行数不符")
    else:
        for row, exp_t in zip(md_ss_rows, exp_idx_ss):
            if len(row) < 5 or (row[1], row[2], row[3]) != exp_t[:3] or exp_t[3] not in row[4]:
                errors.append(f"report.md 五类标准对标摘要与底稿不符 (got={row[:5]}, expected={exp_t})")

    # 7b. standards.md
    std_md_tables = _parse_md_tables((root / "standards.md").read_text(encoding="utf-8"))
    if exp_pef_study_total:
        _, rows = _find_md_table(std_md_tables, ["研究/产品", "研究 DQR", "档号", "档义", "无条件适用"])
        if rows is None or len(rows) != exp_pef_study_total:
            errors.append("standards.md 缺少 PEF 研究级 DQR 表或行数不符")
        else:
            for row, exp in zip(rows, st["pef"]["study"]):
                cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
                if (
                    len(row) < 9
                    or row[0] != _norm_ws(exp["id"])
                    or row[1] != _norm_ws(exp.get("product") or "—")
                    or row[2] != fmt_num(exp["result"].get("dqr"), 5)
                    or row[3] != fmt_num(exp["result"].get("band"))
                    or row[4] != exp["result"].get("band_label", "—")
                    or row[5] != ("是" if exp["unconditional_eligible"] else "否")
                    or row[6] != str(len(exp["scope_caveats"]))
                    or row[7] != str(len(exp["premise_conflicts"]))
                    or row[8] != want_cdqr
                ):
                    errors.append(f"standards.md PEF 研究 {exp['id']} DQR/档号/档义/无条件/条件重算与底稿不符")
            for row, (p, is_undeliv) in zip(rows[len(st["pef"]["study"]):], uncov_pef):
                want_lbl = "未交付" if is_undeliv else "未评价"
                if len(row) < 6 or row[0] != "—" or row[1] != p or row[2] != "—" or row[3] != "—" or row[4] != want_lbl or row[5] != "否":
                    errors.append(f"standards.md PEF 研究未评产品行 {p} 与预期 {want_lbl} 不符")
    if st["pef"]["datasets"]:
        _, rows = _find_md_table(std_md_tables, ["数据集", "路径/DNM", "DQR", "前提状态"])
        if rows is None or len(rows) != len(st["pef"]["datasets"]):
            errors.append("standards.md 缺少 PEF 数据集级 DQR 表或行数不符")
        else:
            for row, exp in zip(rows, st["pef"]["datasets"]):
                cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                want_cdqr = fmt_num(cond_dqr, 5) if cond_dqr is not None else "—"
                if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[3] != fmt_num(exp["result"].get("dqr"), 5) or row[4] != exp["result"].get("band_label", "—") or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cdqr:
                    errors.append(f"standards.md PEF 数据集 {exp['id']} DQR/档义/前提状态/条件重算与底稿不符")
    if st["epa"]["flows"]:
        _, rows = _find_md_table(std_md_tables, ["流编号", "原卡来源", "前提状态", "前提冲突数"])
        if rows is None or len(rows) != len(st["epa"]["flows"]):
            errors.append("standards.md 缺少 EPA 流级表或行数不符")
        else:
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
                    errors.append(f"standards.md EPA 流 {exp['id']} 评分、前提状态或条件重算与底稿不符")
    if st["epa"]["processes"]:
        _, rows = _find_md_table(std_md_tables, ["过程", "加权得分 (%)", "完整性 DQI", "前提状态"])
        if rows is None or len(rows) != len(st["epa"]["processes"]):
            errors.append("standards.md 缺少 EPA 过程表或行数不符")
        else:
            for row, exp in zip(rows, st["epa"]["processes"]):
                want_dqi = fmt_num(exp["result"].get("dqi")) if exp["result"].get("dqi") is not None else "边界复核"
                if len(row) < 7 or row[0] != exp["id"] or row[2] != fmt_num(exp["result"].get("score"), 4) or row[3] != want_dqi or row[5] != format_premise_label(exp["premise_status"]) or row[6] != str(len(exp["premise_conflicts"])):
                    errors.append(f"standards.md EPA 过程 {exp['id']} 得分/DQI/前提状态/冲突数与底稿不符")
    if st["epa"]["reviews"]:
        _, rows = _find_md_table(std_md_tables, ["过程", "评审 DQI", "已审类型", "前提状态"])
        if rows is None or len(rows) != len(st["epa"]["reviews"]):
            errors.append("standards.md 缺少 EPA 表 10 评审表或行数不符")
        else:
            for row, exp in zip(rows, st["epa"]["reviews"]):
                if len(row) < 7 or row[0] != exp["id"] or row[2] != fmt_num(exp["result"].get("dqi")) or row[5] != format_premise_label(exp["premise_status"]) or row[6] != str(len(exp["premise_conflicts"])):
                    errors.append(f"standards.md EPA 评审 {exp['id']} DQI/前提状态/冲突数与底稿不符")
    if st["premise_conflicts"]:
        _, rows = _find_md_table(std_md_tables, ["标准", "对象", "字段", "原卡声明", "核实事实"])
        if rows is None or len(rows) != len(st["premise_conflicts"]):
            errors.append("standards.md 缺少事实前提冲突表或行数不符")
        else:
            for row, exp in zip(rows, st["premise_conflicts"]):
                if len(row) < 5 or row[0] != exp["family"] or row[1] != str(exp.get("target", "")) or row[2] != str(exp["field"]):
                    errors.append(f"standards.md 前提冲突 {exp.get('target')} 与底稿不符")
    if st["ilcd"]["datasets"]:
        _, rows = _find_md_table(std_md_tables, ["数据集", "ILCD DQR", "档位"])
        if rows is None or len(rows) != len(st["ilcd"]["datasets"]):
            errors.append("standards.md 缺少 ILCD 表或行数不符")
        else:
            for row, exp in zip(rows, st["ilcd"]["datasets"]):
                cond_dqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
                want_cdqr = fmt_num(cond_dqr, 4) if cond_dqr is not None else "—"
                if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[2] != fmt_num(exp["result"].get("dqr"), 4) or row[5] != exp["result"]["band"] or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cdqr:
                    errors.append(f"standards.md ILCD {exp['id']} DQR/档位/前提状态/条件重算与底稿不符")
    if st["ecoinvent"]["exchanges"]:
        _, rows = _find_md_table(std_md_tables, ["交换", "附加方差", "总对数方差"])
        if rows is None or len(rows) != len(st["ecoinvent"]["exchanges"]):
            errors.append("standards.md 缺少 ecoinvent 表或行数不符")
        else:
            for row, exp in zip(rows, st["ecoinvent"]["exchanges"]):
                cond_av = ((exp.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance")
                want_cav = fmt_num(cond_av, 6) if cond_av is not None else "—"
                if len(row) < 9 or row[0] != _norm_ws(exp["id"]) or row[4] != fmt_num(exp["result"]["pedigree"].get("additional_variance"), 6) or row[7] != format_premise_label(exp["premise_status"]) or row[8] != want_cav:
                    errors.append(f"standards.md ecoinvent {exp['id']} 方差/前提状态/条件重算与底稿不符")
    if any(s.get("clauses") for s in st.get("normative", [])):
        _, rows = _find_md_table(std_md_tables, ["标准", "核查深度", "条款", "状态"])
        exp_n = [(s["code"], s["depth"], cl["clause"], cl["state"]) for s in st["normative"] for cl in s["clauses"]]
        if rows is None or len(rows) < len(exp_n):
            errors.append("standards.md 缺少规范条款表或行数不足")
        else:
            got_pairs = {(r[0], r[4]): (r[3], r[6]) for r in rows if len(r) >= 7}
            for code, depth, cl, state in exp_n:
                if got_pairs.get((code, cl)) != (depth, state):
                    errors.append(f"standards.md 规范条款 {code}/{cl} 深度或状态与底稿不符")
            for r in rows:
                if len(r) >= 7 and r[3] == "scope_only" and r[6] == "supported":
                    errors.append(f"standards.md 出现 scope_only 标为 supported 的违规条款 {r[0]}/{r[4]}")

    # 7c. technical.md
    tech_md_tables = _parse_md_tables((root / "technical.md").read_text(encoding="utf-8"))
    _, md_cov_rows = _find_md_table(tech_md_tables, ["生命周期阶段", "审计发现数", "最高严重度", "核查状态"])
    if md_cov_rows is None or len(md_cov_rows) != len(exp_stage_cov):
        errors.append("technical.md 缺少六阶段核查覆盖总览表或行数不符")
    else:
        for row, (_, lbl, cnt, sev, st_lbl) in zip(md_cov_rows, exp_stage_cov):
            if len(row) < 4 or row[0] != lbl or row[1] != str(cnt) or row[2] != sev or row[3] != st_lbl:
                errors.append(f"technical.md 六阶段核查覆盖 {lbl} 与底稿不符")
    if exp_recomp_html:
        _, rows = _find_md_table(tech_md_tables, ["算例", "影响类别", "净值", "单位"])
        if rows is None or len(rows) != len(exp_recomp_html):
            errors.append("technical.md 缺少复算表或行数不符")
        else:
            for row, (case, prod, ax_name, ver_s, net_s, unit) in zip(rows, exp_recomp_html):
                if len(row) < 7 or row[0] != case or row[1] != prod or row[3] != _norm_ws(ax_name) or row[4] != _norm_ws(ver_s) or row[5] != net_s or row[6] != _norm_ws(unit):
                    errors.append(f"technical.md 复算行 {case}/{ax_name} 数值、版本或单位与底稿不符")
    if audit.get("lifecycle_audit"):
        _, rows = _find_md_table(tech_md_tables, ["编号", "生命周期阶段", "状态", "严重度"])
        if rows is None or len(rows) != len(audit["lifecycle_audit"]):
            errors.append("technical.md 缺少生命周期审计表或行数不符")
        else:
            for row, f in zip(rows, audit["lifecycle_audit"]):
                if len(row) < 5 or row[0] != f["id"] or row[3] != f.get("status", "") or row[4] != f.get("severity", ""):
                    errors.append(f"technical.md 生命周期审计 {f['id']} 状态或严重度与底稿不符")

    # 7d. decisions.md (summary table + full context/decision prose readback)
    if dec and dec.get("chains"):
        dec_md_text = (root / "decisions.md").read_text(encoding="utf-8")
        dec_md_tables = _parse_md_tables(dec_md_text)
        _, rows = _find_md_table(dec_md_tables, ["编号", "决策议题", "落地状态", "引用数"])
        if rows is None or len(rows) != len(dec["chains"]):
            errors.append("decisions.md 缺少决策链汇总表或行数不符")
        else:
            for row, ch in zip(rows, dec["chains"]):
                want_impl = format_impl_label(ch["implementation"])
                if len(row) < 7 or row[0] != ch["id"] or row[3] != want_impl or row[6] != str(len(ch["refs"])):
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
                        errors.append(f"decisions.md 人工介入 {cid} 全列内容（时间/主体/纠偏/响应/落地/定位）与底稿不符")
        # Parse per-chain ## sections in decisions.md and enforce exact full-line parity!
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

    return dict(
        ok=not errors,
        status="verified" if not errors else "failed",
        errors=errors,
        checked_files=len(actual_files),
        checked_tables=checked_tables,
    )
