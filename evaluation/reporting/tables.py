"""Shared v7 labels, formatters, aspect/standard projection helpers, and standardized CSV table builders."""

from collections import Counter, defaultdict
import re

from .. import EVALUATOR_VERSION
from ..baseline import resolve_axis_name
from ..standards_eval import ASPECTS_META, ASPECTS_ORDER, NORMATIVE_DEFAULT_ASPECT, ROOT_CAUSES
from .figures import fmt_num
from .locations import is_evidence_ref

PRIORITY_EF31_AXES = (
    "6209b35f-9447-40b5-b68c-a1099e3674a0",  # Climate change (total)
    "7fce5b3a-66b8-4ce1-91e8-a925aee1f186",  # Climate change - fossil
    "b2ad6110-c78d-11e6-9d9d-cec0c932ce01",  # Resource use, fossils
    "b2ad6494-c78d-11e6-9d9d-cec0c932ce01",  # Resource use, minerals and metals
    "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01",  # Water use (AWARE)
    "b5c611c6-def3-11e6-bf01-fe55135034f3",  # Acidification
    "b5c602c6-def3-11e6-bf01-fe55135034f3",  # Particulate matter
)

ASPECT_STATUS_LABELS = {
    "clear": "清晰（无未决冲突/缺口）",
    "conditional": "有条件受限",
    "gaps_found": "检出实质缺口",
    "conflict": "存在冲突",
    "not_applicable": "不适用",
    "not_evaluated": "尚未评价",
}

CLAIM_STATUS_LABELS = {
    "met": "met 满足",
    "conditional": "conditional 有条件成立",
    "not_met": "not_met 未满足",
    "refuted": "refuted 已被反证推翻",
    "unknown": "unknown 信息不足",
    "scope_only": "scope_only 仅范围核查",
    "undelivered": "undelivered 未交付",
}

ROOT_CAUSE_LABELS = {
    "foreground_evidence_gap": "前景取证缺口",
    "foreground_modeling_error": "前景建模误差",
    "background_db_gap": "背景库缺口",
    "unspecified": "未归类",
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
    "undelivered": "未交付",
    "full_text_verified": "授权正文核查",
    "public_guide": "公开指引核查",
    "scope_only": "仅范围核查",
}

_CLAUSE_STATE_RANK = {
    "conflict": 0,
    "conditional": 1,
    "unknown": 2,
    "scope_checked": 3,
    "supported": 4,
    "inapplicable": 5,
}

_PREMISE_STATE_RANK = {"conflict": 0, "unverified": 1, "no_conflict_found": 2}

# The six stable CSV layouts share study identifiers. Only the standards table also carries the branch.
_STUDY_COLUMNS = ("study_id", "company", "production_version")
ASPECTS_STANDARDS_HEADERS = [
    "study_id", "company", "branch", "production_version", "evaluator_version",
    "product_id", "aspect_id", "standard_code", "coverage_status", "native_metric",
    "native_band_or_state", "conditional_metric", "premise_conflicts", "normative_conflicts", "scope_caveats",
]
RECOMPUTATION_HEADERS = [
    *_STUDY_COLUMNS, "case", "product", "stage", "axis", "axis_name", "method_version", "unit",
    "net", "positive", "negative_magnitude", "cancellation", "max_scaled_residual",
]
GAPS_BACKLOG_HEADERS = [
    *_STUDY_COLUMNS, "evaluator_version", "id", "aspect_id", "standard_refs", "products", "severity",
    "impact_share_est", "root_cause", "issue_type", "summary", "remediation_action", "refs",
]
FACTS_PREMISES_HEADERS = [
    *_STUDY_COLUMNS, "fact_id", "object", "products", "fact_type", "evidence_level_claimed",
    "root_cause", "premise_conflicts_count", "matched_standards", "refs",
]
DECLARED_CLAIMS_HEADERS = [
    *_STUDY_COLUMNS, "evaluator_version", "id", "claim_text", "products", "mapped_aspects",
    "mapped_standards", "status", "conditions", "counterexample", "blockers_count", "source_ref",
]
DECISIONS_EFFORT_HEADERS = [
    *_STUDY_COLUMNS, "chain_id", "topic", "aspect_id", "products", "decision", "implementation_status",
    "human_interventions", "event_count", "refs",
]


def _prod_label(pid):
    return "全研究" if pid == "__study__" else (pid or "全研究")


def _aspect_short(aid):
    m = ASPECTS_META.get(aid)
    return f"{m['code']}. {m['title']}" if m else str(aid)


def normative_entries(standards, aid):
    """Keep applicability-only standards visible even if there is no clause text to evaluate."""
    for standard in standards.get("normative", []):
        clauses = standard.get("clauses") or []
        refs = standard.get("authorized_text_refs", [])
        if not clauses and NORMATIVE_DEFAULT_ASPECT.get(standard["code"], "II_completeness") == aid:
            yield standard, None, refs
        for clause in clauses:
            if clause.get("aspect_id") == aid:
                yield standard, clause, [*clause.get("refs", []), *refs]


def format_aspect_status(status):
    return ASPECT_STATUS_LABELS.get(status, status or "—")


def format_claim_status(status):
    return CLAIM_STATUS_LABELS.get(status, status or "—")


def format_root_cause(rc):
    return ROOT_CAUSE_LABELS.get(rc or "unspecified", rc or "未归类")


def format_premise_label(status):
    return PREMISE_LABELS.get(status, status or "—")


def format_coverage_label(status):
    return COVERAGE_LABELS.get(status, status or "—")


def format_impact_share(val):
    if val is None:
        return "—"
    return f"{val * 100:.1f}%"


def format_background_db(bg):
    if not isinstance(bg, dict) or not bg:
        return "未声明"
    parts = [f"{k}={v}" for k, v in sorted(bg.items()) if v not in (None, "")]
    return ", ".join(parts) if parts else "未声明"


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
    """Return (rows, is_summary, total_rows) for inline recomputation tables."""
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


def stage_coverage_rows(findings):
    """Return canonical 6-stage coverage overview so unchecked stages always appear transparently."""
    rows = []
    for st in CANONICAL_STAGES:
        items = [f for f in (findings or []) if f.get("stage") == st]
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


def infer_decision_aspect(chain):
    """Deterministically map a modeling decision chain to one of the 6 canonical LCA evaluation aspects."""
    explicit = chain.get("aspect_id") or chain.get("aspect")
    if explicit in ASPECTS_META:
        return explicit
    hay = f"{chain.get('topic', '')} {chain.get('context', '')} {chain.get('decision', '')}".casefold()
    if any(k in hay for k in ("分配", "分摊", "多功能", "替代", "回收", "循环", "系统扩展", "allocat", "multifunction", "substitut", "recycl", "cff")):
        return "IV_modelling"
    if any(k in hay for k in ("不确定", "敏感性", "情景", "蒙特卡洛", "稳健", "翻转", "uncertain", "sensitiv", "scenario", "monte", "pedigree")):
        return "V_uncertainty"
    if any(k in hay for k in ("总账", "企业", "多产品", "绿电", "权益", "对标", "参照", "组织", "reconcil", "enterprise", "benchmark", "rights")):
        return "VI_enterprise_consistency"
    if any(k in hay for k in ("边界", "缺失", "截断", "完整", "守恒", "平衡", "工序", "抛光", "cutoff", "boundary", "complete", "balance", "omit")):
        return "II_completeness"
    if any(k in hay for k in ("质量", "代表性", "电表", "实测", "代理", "dqr", "dqi", "proxy", "meter", "primary")):
        return "III_data_quality"
    if any(k in hay for k in ("热点", "重要", "功能单位", "声明单位", "hotspot", "significan", "functional unit")):
        return "I_significance"
    return "IV_modelling"


def count_chain_history_events(chain, intake):
    """Count distinct history-sourced references tied to a decision chain (refs + evolution + human_interventions)."""
    seen = set()
    for r in chain.get("refs", []) or []:
        if isinstance(r, str) and r.strip() and not is_evidence_ref(r, intake):
            seen.add(r)
    for step in chain.get("evolution", []) or []:
        for r in step.get("refs", []) or []:
            if isinstance(r, str) and r.strip() and not is_evidence_ref(r, intake):
                seen.add(r)
    for hi in chain.get("human_interventions", []) or []:
        for r in hi.get("refs", []) or []:
            if isinstance(r, str) and r.strip() and not is_evidence_ref(r, intake):
                seen.add(r)
    return len(seen)


def build_aspect_gaps_breakdown(audit):
    """Return [(aspect_label, {root_cause: count, ...}), ...] across ASPECTS_ORDER for figures & summaries."""
    by_aspect = {aid: {rc: 0 for rc in ROOT_CAUSES} for aid in ASPECTS_ORDER}
    for item in audit.get("remediation_backlog", []):
        aid = item.get("aspect_id")
        rc = item.get("root_cause") or "unspecified"
        if aid in by_aspect:
            by_aspect[aid][rc if rc in ROOT_CAUSES else "unspecified"] += 1
    return [
        (f"{ASPECTS_META[aid]['code']}. {ASPECTS_META[aid]['title']}", by_aspect[aid])
        for aid in ASPECTS_ORDER
    ]


def build_pef_chart_rows(st):
    """Collect (label, orig_dqr, cond_dqr, has_caveat) for PEF DQR comparison SVG chart."""
    rows = []
    for rec in st.get("pef", {}).get("study", []):
        dqr = rec["result"].get("dqr")
        if dqr is not None:
            cond_dqr = (rec.get("conditional_result") or {}).get("result", {}).get("dqr")
            rows.append((f"研究 · {rec['id']}", dqr, cond_dqr, not rec.get("unconditional_eligible", False)))
    for rec in st.get("pef", {}).get("datasets", []):
        dqr = rec["result"].get("dqr")
        if dqr is not None:
            cond_dqr = (rec.get("conditional_result") or {}).get("result", {}).get("dqr")
            has_cav = bool(rec.get("premise_conflicts")) or rec["result"].get("state") not in ("computed", "within_limit", None)
            rows.append((f"数据集 · {rec['id']}", dqr, cond_dqr, has_cav))
    return rows


def _ordered_group_keys(groups, expected_products):
    ordered = [p for p in expected_products if p in groups]
    for k in sorted(groups):
        if k not in ordered and k != "__study__":
            ordered.append(k)
    if "__study__" in groups:
        ordered.append("__study__")
    return ordered


def build_aspects_standards_rows(bundle):
    """Build canonical flat rows for tables/aspects-standards.csv and Book 1 Core Table 1."""
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    st = audit["standards"]
    cov = st.get("coverage", {})
    profiles = audit.get("aspect_profiles", {})

    study_id = intake["id"]
    company = intake.get("company", "")
    branch = intake.get("branch", "")
    prod_ver = intake.get("version", "")
    eval_ver = audit.get("evaluator_version") or intake.get("evaluator_version") or EVALUATOR_VERSION
    expected_products = [p["id"] for p in intake.get("products", [])]
    undelivered_set = set(base.get("products", {}).get("undelivered", []))

    rows = []

    def add_row(product_id, aspect_id, standard_code, coverage_status, native_metric, native_band_or_state, conditional_metric="", premise_conflicts=0, normative_conflicts=0, scope_caveats=0):
        rows.append(
            dict(
                study_id=study_id,
                company=company,
                branch=branch,
                production_version=prod_ver,
                evaluator_version=eval_ver,
                product_id=product_id,
                aspect_id=aspect_id,
                standard_code=standard_code,
                coverage_status=coverage_status,
                native_metric=str(native_metric),
                native_band_or_state=str(native_band_or_state),
                conditional_metric=str(conditional_metric),
                premise_conflicts=int(premise_conflicts),
                normative_conflicts=int(normative_conflicts),
                scope_caveats=int(scope_caveats),
            )
        )

    # Pre-group normative clauses by (aspect_id, product_id, code)
    norm_groups = defaultdict(list)
    norm_no_clause = defaultdict(list)
    for ns in st.get("normative", []):
        clauses = ns.get("clauses") or []
        if not clauses:
            def_aid = NORMATIVE_DEFAULT_ASPECT.get(ns["code"], "II_completeness")
            norm_no_clause[def_aid].append(ns)
            continue
        for cl in clauses:
            c_aid = cl.get("aspect_id") or NORMATIVE_DEFAULT_ASPECT.get(ns["code"], "II_completeness")
            prods = cl.get("products") or ["__study__"]
            for p in prods:
                norm_groups[(c_aid, p, ns["code"])].append((ns, cl))

    def emit_normative_for_aspect(aid):
        emitted = 0
        # Collect distinct (pid, code) for this aspect in deterministic order
        pids_present = {p for (a, p, _) in norm_groups if a == aid}
        ordered_pids = _ordered_group_keys(pids_present, expected_products)
        for pid in ordered_pids:
            codes = sorted({code for (a, p, code) in norm_groups if a == aid and p == pid})
            for code in codes:
                pairs = norm_groups[(aid, pid, code)]
                ns = pairs[0][0]
                cls = [cl for _, cl in pairs]
                cov_st = "not_applicable" if not ns.get("applicable", True) else ns.get("depth", "scope_only")
                worst_state = min((cl["state"] for cl in cls), key=lambda x: _CLAUSE_STATE_RANK.get(x, 99))
                n_conf = sum(1 for cl in cls if cl["state"] == "conflict") if ns.get("applicable", True) else 0
                s_cav = sum(1 for _ in cls if ns.get("depth") == "scope_only")
                add_row(
                    pid,
                    aid,
                    code,
                    cov_st,
                    f"clauses={len(cls)}",
                    worst_state,
                    "",
                    0,
                    n_conf,
                    s_cav,
                )
                emitted += 1
        for ns in norm_no_clause.get(aid, []):
            cov_st = "not_applicable" if not ns.get("applicable", True) else ns.get("depth", "scope_only")
            state = "inapplicable" if not ns.get("applicable", True) else "unknown"
            add_row("__study__", aid, ns["code"], cov_st, "clauses=0", state, "", 0, 0, 1 if ns.get("depth") == "scope_only" else 0)
            emitted += 1
        if aid == "II_completeness":
            norm_cov = cov.get("normative", {}).get("status", "missing")
            if norm_cov != "evaluated":
                add_row("__study__", aid, "NORMATIVE", norm_cov, "", norm_cov, "", 0, 0, 0)
                emitted += 1
        return emitted

    for aid in ASPECTS_ORDER:
        start_len = len(rows)

        if aid == "I_significance":
            hs_groups = defaultdict(list)
            for rec in st["pef"].get("hotspots", []):
                hs_groups[rec.get("product") or "__study__"].append(rec)
            for pid in _ordered_group_keys(hs_groups, expected_products):
                recs = hs_groups[pid]
                sel_counts = [len(r["result"].get("categories", {}).get("selected", [])) for r in recs]
                states = list(dict.fromkeys(str(r["result"].get("state", "unknown")) for r in recs))
                add_row(
                    pid,
                    aid,
                    "PEF",
                    "evaluated",
                    f"hotspots={len(recs)};selected={','.join(str(x) for x in sel_counts)}",
                    ";".join(states),
                )
            emit_normative_for_aspect(aid)

        elif aid == "II_completeness":
            co_groups = defaultdict(list)
            for rec in st["pef"].get("cutoffs", []):
                co_groups[rec.get("product") or "__study__"].append(rec)
            for pid in _ordered_group_keys(co_groups, expected_products):
                recs = co_groups[pid]
                states = []
                for r in recs:
                    for dom in ("process_and_flows", "process"):
                        for v in (r["result"].get(dom) or {}).values():
                            st_v = str(v.get("state", "unknown"))
                            if st_v not in states:
                                states.append(st_v)
                add_row(pid, aid, "PEF", "evaluated", f"cutoffs={len(recs)}", ";".join(states) or "unknown")

            ep_groups = defaultdict(list)
            for rec in st["epa"].get("processes", []):
                ep_groups[rec.get("product") or "__study__"].append(rec)
            for pid in _ordered_group_keys(ep_groups, expected_products):
                recs = ep_groups[pid]
                scores = [r["result"].get("score") for r in recs if r["result"].get("score") is not None]
                metric = (
                    f"{fmt_num(scores[0], 4)}%"
                    if len(scores) == 1
                    else (f"{fmt_num(min(scores), 4)}–{fmt_num(max(scores), 4)}%" if scores else "")
                )
                if len(recs) == 1:
                    dqi_v = recs[0]["result"].get("dqi")
                    st_v = recs[0]["result"].get("state", "unknown")
                    band_s = f"DQI={fmt_num(dqi_v)} ({st_v})" if dqi_v is not None else str(st_v)
                else:
                    band_s = ";".join(dict.fromkeys(str(r["result"].get("state", "unknown")) for r in recs))
                p_conf = sum(len(r["premise_conflicts"]) for r in recs)
                add_row(pid, aid, "EPA", "evaluated", metric, band_s, "", p_conf, 0, 0)

            emit_normative_for_aspect(aid)

        elif aid == "III_data_quality":
            # PEF (Study + Datasets + DNM)
            pef_cov = cov.get("pef", {}).get("status", "missing")
            if pef_cov != "evaluated":
                add_row("__study__", aid, "PEF", pef_cov, "", pef_cov)
            else:
                study_by_p = defaultdict(list)
                for rec in st["pef"].get("study", []):
                    study_by_p[rec.get("product") or "__study__"].append(rec)
                ds_by_p = defaultdict(list)
                for rec in st["pef"].get("datasets", []):
                    ds_by_p[rec.get("product") or "__study__"].append(rec)
                pef_pids = list(expected_products)
                if "__study__" in study_by_p or "__study__" in ds_by_p:
                    pef_pids.append("__study__")
                for pid in pef_pids:
                    st_recs = study_by_p.get(pid, [])
                    ds_recs = ds_by_p.get(pid, [])
                    if st_recs:
                        if len(st_recs) == 1:
                            r = st_recs[0]
                            dqr = r["result"].get("dqr")
                            metric = fmt_num(dqr, 5) if dqr is not None else ""
                            band_s = (
                                f"{r['result'].get('band')} ({r['result'].get('band_label', '')})"
                                if dqr is not None
                                else str(r["result"].get("state", "unresolved"))
                            )
                            cdqr = (r.get("conditional_result") or {}).get("result", {}).get("dqr")
                            cond_s = fmt_num(cdqr, 5) if cdqr is not None else ""
                        else:
                            dqrs = [r["result"]["dqr"] for r in st_recs if r["result"].get("dqr") is not None]
                            metric = f"{fmt_num(min(dqrs), 5)}–{fmt_num(max(dqrs), 5)}" if dqrs else ""
                            band_s = ";".join(dict.fromkeys(str(r["result"].get("band_label") or r["result"].get("state", "")) for r in st_recs))
                            cdqrs = [(r.get("conditional_result") or {}).get("result", {}).get("dqr") for r in st_recs]
                            cdqrs = [x for x in cdqrs if x is not None]
                            cond_s = f"{fmt_num(min(cdqrs), 5)}–{fmt_num(max(cdqrs), 5)}" if cdqrs else ""
                        p_conf = sum(len(r["premise_conflicts"]) for r in st_recs)
                        s_cav = sum(len(r["scope_caveats"]) for r in st_recs)
                        add_row(pid, aid, "PEF", "evaluated", metric, band_s, cond_s, p_conf, 0, s_cav)
                    elif ds_recs:
                        dqrs = [r["result"]["dqr"] for r in ds_recs if r["result"].get("dqr") is not None]
                        metric = (
                            fmt_num(dqrs[0], 5)
                            if len(dqrs) == 1
                            else (f"{fmt_num(min(dqrs), 5)}–{fmt_num(max(dqrs), 5)}" if dqrs else "")
                        )
                        band_s = (
                            f"dataset:{ds_recs[0]['result'].get('band_label') or ds_recs[0]['result'].get('state', '')}"
                            if len(ds_recs) == 1
                            else f"datasets={len(ds_recs)}"
                        )
                        cdqrs = [(r.get("conditional_result") or {}).get("result", {}).get("dqr") for r in ds_recs]
                        cdqrs = [x for x in cdqrs if x is not None]
                        cond_s = (
                            fmt_num(cdqrs[0], 5)
                            if len(cdqrs) == 1
                            else (f"{fmt_num(min(cdqrs), 5)}–{fmt_num(max(cdqrs), 5)}" if cdqrs else "")
                        )
                        p_conf = sum(len(r["premise_conflicts"]) for r in ds_recs)
                        add_row(pid, aid, "PEF", "evaluated", metric, band_s, cond_s, p_conf, 0, 0)
                    elif pid != "__study__":
                        cov_st = "undelivered" if pid in undelivered_set else "missing"
                        add_row(pid, aid, "PEF", cov_st, "", cov_st)
                if not st["pef"].get("study") and not st["pef"].get("datasets") and isinstance(st["pef"].get("dnm"), dict):
                    procs_n = len(st["pef"]["dnm"].get("processes", {}))
                    add_row("__study__", aid, "PEF", "evaluated", f"dnm_processes={procs_n}", "dnm_only")

            # EPA (Flows + Reviews)
            epa_cov = cov.get("epa", {}).get("status", "missing")
            if epa_cov != "evaluated":
                add_row("__study__", aid, "EPA", epa_cov, "", epa_cov)
            else:
                ef_groups = defaultdict(list)
                er_groups = defaultdict(list)
                for rec in st["epa"].get("flows", []):
                    ef_groups[rec.get("product") or "__study__"].append(rec)
                for rec in st["epa"].get("reviews", []):
                    er_groups[rec.get("product") or "__study__"].append(rec)
                epa_pids = _ordered_group_keys(set(ef_groups) | set(er_groups), expected_products)
                for pid in epa_pids:
                    fls = ef_groups.get(pid, [])
                    revs = er_groups.get(pid, [])
                    parts_m = []
                    if len(fls) == 1:
                        r0 = fls[0]["result"]
                        parts_m.append(
                            f"R={fmt_num(r0.get('reliability'))},TiR={fmt_num(r0.get('temporal'))},"
                            f"GeR={fmt_num(r0.get('geographic'))},TeR={fmt_num(r0.get('technological'))},C={fmt_num(r0.get('collection'))}"
                        )
                    elif fls:
                        r_vals = [r["result"].get("reliability") for r in fls if isinstance(r["result"].get("reliability"), (int, float))]
                        parts_m.append(f"flows={len(fls)}" + (f";max_R={fmt_num(max(r_vals))}" if r_vals else ""))
                    if revs:
                        rev_dqis = [fmt_num(r["result"].get("dqi")) for r in revs]
                        parts_m.append(f"rev_DQI={','.join(rev_dqis)}")
                    all_recs = [*fls, *revs]
                    worst_ps = min((r["premise_status"] for r in all_recs), key=lambda x: _PREMISE_STATE_RANK.get(x, 99))
                    cond_parts = [f"{r['id']}:{format_epa_conditional(r)}" for r in fls if r.get("conditional_result")]
                    p_conf = sum(len(r["premise_conflicts"]) for r in all_recs)
                    add_row(pid, aid, "EPA", "evaluated", ";".join(parts_m), worst_ps, "; ".join(cond_parts), p_conf, 0, 0)

            # ILCD
            ilcd_cov = cov.get("ilcd", {}).get("status", "missing")
            if ilcd_cov != "evaluated":
                add_row("__study__", aid, "ILCD", ilcd_cov, "", ilcd_cov)
            else:
                il_groups = defaultdict(list)
                for rec in st["ilcd"].get("datasets", []):
                    il_groups[rec.get("product") or "__study__"].append(rec)
                for pid in _ordered_group_keys(il_groups, expected_products):
                    recs = il_groups[pid]
                    if len(recs) == 1:
                        r = recs[0]
                        metric = fmt_num(r["result"].get("dqr"), 4)
                        band_s = f"{r['result'].get('band')} ({r['result'].get('band_label', '')})"
                        cdqr = (r.get("conditional_result") or {}).get("result", {}).get("dqr")
                        cond_s = fmt_num(cdqr, 4) if cdqr is not None else ""
                    else:
                        dqrs = [r["result"]["dqr"] for r in recs if r["result"].get("dqr") is not None]
                        metric = f"{fmt_num(min(dqrs), 4)}–{fmt_num(max(dqrs), 4)}" if dqrs else ""
                        band_s = ";".join(dict.fromkeys(str(r["result"].get("band", "")) for r in recs))
                        cdqrs = [(r.get("conditional_result") or {}).get("result", {}).get("dqr") for r in recs]
                        cdqrs = [x for x in cdqrs if x is not None]
                        cond_s = f"{fmt_num(min(cdqrs), 4)}–{fmt_num(max(cdqrs), 4)}" if cdqrs else ""
                    p_conf = sum(len(r["premise_conflicts"]) for r in recs)
                    add_row(pid, aid, "ILCD", "evaluated", metric, band_s, cond_s, p_conf, 0, 0)

            emit_normative_for_aspect(aid)

        elif aid == "IV_modelling":
            cff_groups = defaultdict(list)
            for rec in st["pef"].get("cff", []):
                cff_groups[rec.get("product") or "__study__"].append(rec)
            for pid in _ordered_group_keys(cff_groups, expected_products):
                recs = cff_groups[pid]
                if len(recs) == 1:
                    r0 = recs[0]["result"]
                    metric = f"{fmt_num(r0.get('total'), 4)} {r0.get('unit', '')}".strip()
                else:
                    metric = f"cff={len(recs)}"
                add_row(pid, aid, "PEF", "evaluated", metric, "computed")
            emit_normative_for_aspect(aid)

        elif aid == "V_uncertainty":
            eco_cov = cov.get("ecoinvent", {}).get("status", "missing")
            if eco_cov != "evaluated":
                add_row("__study__", aid, "ECO", eco_cov, "", eco_cov)
            else:
                eco_groups = defaultdict(list)
                for rec in st["ecoinvent"].get("exchanges", []):
                    eco_groups[rec.get("product") or "__study__"].append(rec)
                for pid in _ordered_group_keys(eco_groups, expected_products):
                    recs = eco_groups[pid]
                    avs = [r["result"]["pedigree"].get("additional_variance") for r in recs if r["result"]["pedigree"].get("additional_variance") is not None]
                    metric = (
                        f"add_var={fmt_num(avs[0], 6)}"
                        if len(avs) == 1
                        else (f"add_var={fmt_num(min(avs), 6)}–{fmt_num(max(avs), 6)}" if avs else "")
                    )
                    prop_n = sum(1 for r in recs if r.get("propagated"))
                    cavs = [
                        ((r.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance")
                        for r in recs
                    ]
                    cavs = [x for x in cavs if x is not None]
                    cond_s = (
                        f"add_var={fmt_num(cavs[0], 6)}"
                        if len(cavs) == 1
                        else (f"add_var={fmt_num(min(cavs), 6)}–{fmt_num(max(cavs), 6)}" if cavs else "")
                    )
                    p_conf = sum(len(r["premise_conflicts"]) for r in recs)
                    add_row(pid, aid, "ECO", "evaluated", metric, f"propagated={prop_n}/{len(recs)}", cond_s, p_conf, 0, 0)
            emit_normative_for_aspect(aid)

        elif aid == "VI_enterprise_consistency":
            emit_normative_for_aspect(aid)

        # Ensure every aspect (I-VI) has at least 1 row in aspects-standards.csv
        if len(rows) == start_len:
            prof = profiles.get(aid, {})
            add_row(
                "__study__",
                aid,
                "ASPECT",
                prof.get("status", "not_evaluated"),
                f"findings={prof.get('findings_count', 0)};calcs={len(prof.get('calc_ids', []))}",
                prof.get("status", "not_evaluated"),
                "",
                len(prof.get("premise_conflicts", [])),
                len(prof.get("normative_conflicts", [])),
                len(prof.get("open_gaps", [])),
            )

    return rows


def build_facts_premises_rows(bundle):
    """Build canonical flat rows for tables/facts-premises.csv."""
    intake = bundle["intake"]
    audit = bundle["audit"]
    st = audit["standards"]

    study_id = intake["id"]
    company = intake.get("company", "")
    prod_ver = intake.get("version", "")

    conflicts_by_fact = Counter()
    matched_stds_by_fact = defaultdict(set)
    for c in st.get("premise_conflicts", []):
        fid = c.get("fact_id")
        if fid:
            conflicts_by_fact[fid] += 1
            fam = c.get("family", "")
            matched_stds_by_fact[fid].add("ECO" if fam == "ecoinvent" else fam)
    for fc in st.get("fact_provenance_conflicts", []):
        fid = fc.get("fact_id")
        if fid:
            conflicts_by_fact[fid] += 1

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

    out = []
    for f in audit.get("facts", []):
        fid = f["id"]
        obj = f.get("object") or f.get("target") or f.get("exchange") or f.get("process") or f.get("dataset") or ""
        prods = f.get("products") if f.get("products") is not None else ([f["product"]] if f.get("product") else [])
        out.append(
            [
                study_id,
                company,
                prod_ver,
                fid,
                obj,
                ",".join(prods),
                f.get("fact_type", "unknown"),
                f.get("evidence_level_claimed") or "",
                f.get("root_cause") or "unspecified",
                conflicts_by_fact.get(fid, 0),
                ";".join(sorted(matched_stds_by_fact.get(fid, set()))),
                ";".join(f.get("refs") or []),
            ]
        )
    return out


def build_all_csv_tables(bundle):
    """Build the 6 standardized flat analysis CSVs (always) plus populated standard/HITL detail CSVs."""
    intake = bundle["intake"]
    base = bundle["baseline"]
    audit = bundle["audit"]
    st = audit["standards"]
    dec = bundle.get("decisions")

    study_id = intake["id"]
    company = intake.get("company", "")
    prod_ver = intake.get("version", "")
    eval_ver = audit.get("evaluator_version") or intake.get("evaluator_version") or EVALUATOR_VERSION

    tables = {}

    # 1. tables/aspects-standards.csv (always)
    as_dicts = build_aspects_standards_rows(bundle)
    tables["aspects-standards.csv"] = (
        ASPECTS_STANDARDS_HEADERS,
        [[r[h] for h in ASPECTS_STANDARDS_HEADERS] for r in as_dicts],
    )

    # 2. tables/recomputation.csv (always)
    recomp_rows = []
    for case, m in sorted(base.get("models", {}).items()):
        max_res = max((v["scaled"] for v in m["residuals"].values()), default=0.0)
        for ax, p in sorted(m["panels"].items()):
            ax_name = resolve_axis_name(ax, p.get("name"))
            recomp_rows.append(
                [
                    study_id,
                    company,
                    prod_ver,
                    case,
                    m["product"],
                    m["stage"],
                    ax,
                    ax_name,
                    p["version"],
                    p["unit"],
                    p["net"],
                    p["positive"],
                    p["negative_magnitude"],
                    p.get("cancellation"),
                    max_res,
                ]
            )
    tables["recomputation.csv"] = (RECOMPUTATION_HEADERS, recomp_rows)

    # 3. tables/gaps-backlog.csv (always)
    tables["gaps-backlog.csv"] = (
        GAPS_BACKLOG_HEADERS,
        [
            [
                study_id,
                company,
                prod_ver,
                eval_ver,
                item["id"],
                item["aspect_id"],
                ";".join(item.get("standard_refs") or []),
                ",".join(item.get("products") or []),
                item["severity"],
                "" if item.get("impact_share_est") is None else item["impact_share_est"],
                item.get("root_cause") or "unspecified",
                item.get("issue_type") or "",
                item.get("summary") or "",
                item.get("remediation_action") or "",
                ";".join(item.get("refs") or []),
            ]
            for item in audit.get("remediation_backlog", [])
        ],
    )

    # 4. tables/facts-premises.csv (always)
    tables["facts-premises.csv"] = (FACTS_PREMISES_HEADERS, build_facts_premises_rows(bundle))

    # 5. tables/declared-claims.csv (always)
    tables["declared-claims.csv"] = (
        DECLARED_CLAIMS_HEADERS,
        [
            [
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
                len(cl.get("blockers") or []),
                cl.get("source_ref") or "",
            ]
            for cl in audit.get("declared_claims", [])
        ],
    )

    # 6. tables/decisions-effort.csv (always)
    tables["decisions-effort.csv"] = (
        DECISIONS_EFFORT_HEADERS,
        [
            [
                study_id,
                company,
                prod_ver,
                ch["id"],
                ch["topic"],
                infer_decision_aspect(ch),
                ",".join(ch.get("products") or []),
                ch["decision"],
                ch["implementation"]["status"],
                len(ch.get("human_interventions") or []),
                count_chain_history_events(ch, intake),
                ";".join(ch.get("refs") or []),
            ]
            for ch in (dec or {}).get("chains", [])
        ],
    )

    # Optional authoritative detail CSVs (when populated)
    if st["pef"]["study"]:
        tables["pef-study.csv"] = (
            ["id", "product", "dqr", "band", "band_label", "unconditional_eligible", "scope_caveats", "premise_conflicts", "conditional_dqr"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r["result"].get("dqr"),
                    r["result"].get("band"),
                    r["result"].get("band_label", ""),
                    str(r["unconditional_eligible"]).lower(),
                    len(r["scope_caveats"]),
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("dqr"),
                ]
                for r in st["pef"]["study"]
            ],
        )
    if st["pef"]["datasets"]:
        tables["pef-datasets.csv"] = (
            ["id", "product", "path", "route", "dqr", "band", "band_label", "premise_status", "premise_conflicts", "conditional_dqr"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("path", ""),
                    r["result"].get("route", ""),
                    r["result"].get("dqr"),
                    r["result"].get("band"),
                    r["result"].get("band_label", ""),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("dqr"),
                ]
                for r in st["pef"]["datasets"]
            ],
        )
    if st["epa"]["flows"]:
        tables["epa-flows.csv"] = (
            ["id", "product", "target", "card_source", "reliability", "temporal", "geographic", "technological", "collection", "premise_status", "premise_conflicts", "conditional_reliability", "conditional_changes"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("target") or "",
                    r["card_input"].get("source", ""),
                    r["result"].get("reliability"),
                    r["result"].get("temporal"),
                    r["result"].get("geographic"),
                    r["result"].get("technological"),
                    r["result"].get("collection"),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("reliability"),
                    format_epa_conditional(r) if r.get("conditional_result") else "",
                ]
                for r in st["epa"]["flows"]
            ],
        )
    if st["epa"]["processes"]:
        tables["epa-processes.csv"] = (
            ["id", "product", "target", "score", "dqi", "state", "premise_status", "premise_conflicts"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("target") or "",
                    r["result"].get("score"),
                    r["result"].get("dqi"),
                    r["result"].get("state"),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                ]
                for r in st["epa"]["processes"]
            ],
        )
    if st["epa"]["reviews"]:
        tables["epa-reviews.csv"] = (
            ["id", "product", "target", "dqi", "types", "independent_types", "premise_status", "premise_conflicts"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("target") or "",
                    r["result"].get("dqi"),
                    ";".join(r["result"].get("types", [])),
                    ";".join(r["result"].get("independent", [])),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                ]
                for r in st["epa"]["reviews"]
            ],
        )
    if st["ilcd"]["datasets"]:
        tables["ilcd-datasets.csv"] = (
            ["id", "product", "dqr", "weakest", "applicable", "band", "premise_status", "premise_conflicts", "conditional_dqr"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r["result"].get("dqr"),
                    r["result"].get("weakest"),
                    r["result"].get("applicable"),
                    r["result"].get("band"),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("dqr"),
                ]
                for r in st["ilcd"]["datasets"]
            ],
        )
    if st["ecoinvent"]["exchanges"]:
        tables["ecoinvent-exchanges.csv"] = (
            ["id", "product", "database_version", "additional_variance", "log_variance", "propagated", "premise_status", "premise_conflicts", "conditional_additional_variance"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("database_version", ""),
                    r["result"]["pedigree"].get("additional_variance"),
                    (r["result"].get("lognormal") or {}).get("log_variance"),
                    str(r["propagated"]).lower(),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    ((r.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance"),
                ]
                for r in st["ecoinvent"]["exchanges"]
            ],
        )
    if st["normative"]:
        norm_rows = [
            [s["code"], s["edition"], s["depth"], str(s["applicable"]).lower(), cl["aspect_id"], cl["clause"], cl["state"], cl["basis"]]
            for s in st["normative"]
            for cl in s["clauses"]
        ]
        if norm_rows:
            tables["normative-clauses.csv"] = (
                ["code", "edition", "depth", "applicable", "aspect_id", "clause", "state", "basis"],
                norm_rows,
            )
    if dec and dec.get("chains"):
        hi_csv_rows = [
            [
                c["id"],
                hi.get("version", ""),
                hi.get("at", ""),
                hi.get("actor", ""),
                hi.get("intervention", ""),
                hi.get("response", ""),
                hi.get("landed", ""),
                "" if hi.get("execution_verified") is None else str(hi["execution_verified"]).lower(),
                ";".join(hi.get("refs", [])),
            ]
            for c in dec["chains"]
            for hi in c.get("human_interventions", [])
        ]
        if hi_csv_rows:
            tables["human-interventions.csv"] = (
                ["chain_id", "version", "at", "actor", "intervention", "response", "landed", "execution_verified", "refs"],
                hi_csv_rows,
            )
    return tables
