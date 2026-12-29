"""Read back each report CSV and compare every header, value and row with the archived evidence."""

import csv
import math
import re
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from ..analysis import data_quality as dq
from ..audit_check import CLAIM_STATUSES
from ..baseline import resolve_axis_name
from ..standards_eval import ASPECTS_ORDER
from .tables import (
    ASPECTS_STANDARDS_HEADERS,
    DECISIONS_EFFORT_HEADERS,
    DECLARED_CLAIMS_HEADERS,
    FACTS_PREMISES_HEADERS,
    GAPS_BACKLOG_HEADERS,
    RECOMPUTATION_HEADERS,
    count_chain_history_events,
    format_epa_conditional,
    infer_decision_aspect,
)

LEGACY_VERDICT_CELL_RE = re.compile(r"(?<![#/A-Za-z0-9_-])(?:L[1-4]|V[1-4])(?![A-Za-z0-9_-])")

CSV_FIELD_CAP = 16 * 1024 * 1024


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


def _check_pef_band(name, r, exp, errors):
    if not _close(r["dqr"], exp["result"].get("dqr")):
        errors.append(f"{name} {exp['id']} DQR={r['dqr']} 与底稿 {exp['result'].get('dqr')} 不符")
    exp_cdqr = (exp.get("conditional_result") or {}).get("result", {}).get("dqr")
    if not _close(r["conditional_dqr"], exp_cdqr):
        errors.append(f"{name} {exp['id']} conditional_dqr 不符")
    if r["dqr"] == "":
        if r["band"] != "" or r["band_label"] != "":
            errors.append(f"{name} {exp['id']} 空 DQR 却印出档位")
    else:
        try:
            b_int = int(r["band"])
            exact_v = Fraction(exp["result"]["dqr_fraction"]) if exp["result"].get("dqr_fraction") else float(r["dqr"])
            calc_b = dq.pef_band(exact_v)
            if b_int != calc_b or b_int != exp["result"].get("band") or r["band_label"] != dq.pef_band_label(calc_b):
                errors.append(f"{name} {exp['id']} DQR={r['dqr']} 与印出档位 {r['band']}/{r['band_label']} 矛盾")
        except (ValueError, TypeError) as exc:
            errors.append(f"{name} {exp['id']} DQR/档位解析失败: {exc}")


def verify_tables(root, actual_files, record, backlog_doc, eval_ver, exp_as_dicts, exp_hi_flat, errors):
    """Require all six core tables, plus each populated detail table derived from the record."""
    intake = record["intake"]
    baseline = record["baseline"]
    audit = record["audit"]
    st = audit["standards"]
    dec = record.get("decisions")
    study_id = intake["id"]
    company = intake.get("company", "")
    prod_ver = intake.get("version", "")
    checked_tables = []

    def checked(name, headers, expected, *, detail=False):
        if detail and not expected:
            return ()
        if f"tables/{name}" not in actual_files:
            errors.append(f"缺少必要数据底表: tables/{name}")
            return ()
        try:
            fields, rows = _read_csv(root / "tables" / name)
        except (csv.Error, UnicodeDecodeError, OSError) as exc:
            errors.append(f"CSV 解析失败 tables/{name}: {exc}")
            return ()
        if not _check_csv_schema(name, fields, headers, rows, len(expected), errors):
            return ()
        checked_tables.append(name)
        return zip(rows, expected)

    seen_aspects = set()
    for r, exp in checked("aspects-standards.csv", ASPECTS_STANDARDS_HEADERS, exp_as_dicts):
        seen_aspects.add(r["aspect_id"])
        exp_row = [str(exp[h]) for h in ASPECTS_STANDARDS_HEADERS]
        if [r[h] for h in ASPECTS_STANDARDS_HEADERS] != exp_row:
            errors.append(f"aspects-standards.csv {exp['product_id']}/{exp['aspect_id']}/{exp['standard_code']} 与底稿不符")

    if "aspects-standards.csv" in checked_tables and seen_aspects != set(ASPECTS_ORDER):
        errors.append(f"aspects-standards.csv 未覆盖全部六大方面: {sorted(set(ASPECTS_ORDER) - seen_aspects)}")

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
    for r, exp in checked("recomputation.csv", RECOMPUTATION_HEADERS, exp_recomp):
        if tuple(r[k] for k in RECOMPUTATION_HEADERS[:10]) != exp[:10]:
            errors.append(f"recomputation.csv {exp[3]}/{exp[6]} 元数据不符")
        for col, ev_num in zip(RECOMPUTATION_HEADERS[10:], exp[10:]):
            if not _close(r[col], ev_num):
                errors.append(f"recomputation.csv {exp[3]}/{exp[6]} 列 {col}={r[col]} 与基线 {ev_num} 不符")

    bl_items = backlog_doc.get("items", [])
    for r, item in checked("gaps-backlog.csv", GAPS_BACKLOG_HEADERS, bl_items):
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
    for r, f in checked("facts-premises.csv", FACTS_PREMISES_HEADERS, exp_facts):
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

    exp_claims = audit.get("declared_claims", [])
    for r, cl in checked("declared-claims.csv", DECLARED_CLAIMS_HEADERS, exp_claims):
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

    exp_chains = (dec or {}).get("chains", [])
    for r, ch in checked("decisions-effort.csv", DECISIONS_EFFORT_HEADERS, exp_chains):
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

    _verify_detail_tables(checked, st, exp_hi_flat, errors)
    return checked_tables


def _verify_detail_tables(checked, st, exp_hi_flat, errors):
    want_h = ["id", "product", "dqr", "band", "band_label", "unconditional_eligible", "scope_caveats", "premise_conflicts", "conditional_dqr"]
    for r, exp in checked("pef-study.csv", want_h, st["pef"]["study"], detail=True):
        if (r["id"], r["product"], r["unconditional_eligible"], r["scope_caveats"], r["premise_conflicts"]) != (
            exp["id"],
            exp.get("product") or "",
            str(exp["unconditional_eligible"]).lower(),
            str(len(exp["scope_caveats"])),
            str(len(exp["premise_conflicts"])),
        ):
            errors.append(f"pef-study.csv {exp['id']} 元数据/缺口/冲突字段与底稿不符")
        _check_pef_band("pef-study.csv", r, exp, errors)

    want_h = ["id", "product", "path", "route", "dqr", "band", "band_label", "premise_status", "premise_conflicts", "conditional_dqr"]
    for r, exp in checked("pef-datasets.csv", want_h, st["pef"]["datasets"], detail=True):
        if (r["id"], r["product"], r["path"], r["route"], r["premise_status"], r["premise_conflicts"]) != (
            exp["id"],
            exp.get("product") or "",
            exp.get("path", ""),
            exp["result"].get("route", ""),
            exp["premise_status"],
            str(len(exp["premise_conflicts"])),
        ):
            errors.append(f"pef-datasets.csv {exp['id']} 字段与底稿不符")
        _check_pef_band("pef-datasets.csv", r, exp, errors)

    want_h = ["id", "product", "target", "card_source", "reliability", "temporal", "geographic", "technological", "collection", "premise_status", "premise_conflicts", "conditional_reliability", "conditional_changes"]
    for r, exp in checked("epa-flows.csv", want_h, st["epa"]["flows"], detail=True):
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

    want_h = ["id", "product", "target", "score", "dqi", "state", "premise_status", "premise_conflicts"]
    for r, exp in checked("epa-processes.csv", want_h, st["epa"]["processes"], detail=True):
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

    want_h = ["id", "product", "target", "dqi", "types", "independent_types", "premise_status", "premise_conflicts"]
    for r, exp in checked("epa-reviews.csv", want_h, st["epa"]["reviews"], detail=True):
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

    want_h = ["id", "product", "dqr", "weakest", "applicable", "band", "premise_status", "premise_conflicts", "conditional_dqr"]
    for r, exp in checked("ilcd-datasets.csv", want_h, st["ilcd"]["datasets"], detail=True):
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

    want_h = ["id", "product", "database_version", "additional_variance", "log_variance", "propagated", "premise_status", "premise_conflicts", "conditional_additional_variance"]
    for r, exp in checked("ecoinvent-exchanges.csv", want_h, st["ecoinvent"]["exchanges"], detail=True):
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

    want_h = ["code", "edition", "depth", "applicable", "aspect_id", "clause", "state", "basis"]
    exp_norm = [
        [s["code"], s["edition"], s["depth"], str(s["applicable"]).lower(), cl["aspect_id"], cl["clause"], cl["state"], cl["basis"]]
        for s in st.get("normative", [])
        for cl in s.get("clauses", [])
    ]
    for r, exp_row in checked("normative-clauses.csv", want_h, exp_norm, detail=True):
        if [r[k] for k in want_h] != exp_row:
            errors.append(f"normative-clauses.csv {exp_row[0]}/{exp_row[5]} 与底稿不符")
        if r["depth"] == "scope_only" and r["state"] == "supported":
            errors.append(f"normative-clauses.csv {r['code']}/{r['clause']} 缺正文却印出 supported")

    want_h = ["chain_id", "version", "at", "actor", "intervention", "response", "landed", "execution_verified", "refs"]
    for r, (cid, hi) in checked("human-interventions.csv", want_h, exp_hi_flat, detail=True):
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
