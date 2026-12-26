"""Layer 3 (`lca-bench-method/1` & `lca-bench-method/2`) verified-only distortion-free statistical tabulation.

Python NEVER derives scores from state labels, NEVER averages M1..M6 to overwrite `overall`,
NEVER coerces `U`/`N/A`/`unreviewed` to 0 or 2, NEVER invents denominators for observation counts,
and NEVER decides cross-method winners by score diff.

Legacy v8 0-1 table helpers are isolated in `.legacy_v8` and re-exported here for explicit backward compatibility.
"""

import csv
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .io_compat import (
    atomic_replace_dir,
    canonical_json_sha256,
    guard_output_dir,
    read_json,
    require,
    sha256_file,
    write_json,
)
from .legacy_v8 import (  # noqa: F401  # explicit backward-compatible re-exports
    CLAIM_STATE_SCORE,
    COLLATERAL_SAFETY_SCORE,
    EX_ANTE_SCORE,
    GAIN_SCORE,
    LEGACY_V8_TABLE_SCHEMA,
    RETENTION_SCORE,
    _fmt_pct,
    _mean,
    _r3,
    _ratio,
    _write_csv,
    aggregate_benchmark_tables,
    export_benchmark_tables,
    inspect_legacy_v8_table,
    render_summary_markdown,
    score_data_quality,
    score_ex_ante,
    score_ex_post,
    score_sq_record,
)

TABULATE_SCHEMA = "lca-bench-tabulate/1"

_CAPABILITY_LABELS_V2: Dict[str, str] = {
    "information_discovery_use": "信息发现与利用",
    "physical_modeling_linking": "物理建模与链接",
    "enterprise_multi_product": "企业多产品与边界",
    "verification_feedback": "验证反馈与纠偏",
    "epistemic_boundaries_claims": "认知边界与主张",
}


def _write_csv_schema(path: Path, rows: List[Dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fieldnames))
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})


def _linear_weighted_kappa_13pt(pairs: List[Tuple[int, int]]) -> Dict[str, Any]:
    n, k = len(pairs), 13
    if n < 2:
        return {"value": None, "n_pairs": n, "weights": "linear_13pt_ordinal", "caveat": "insufficient_pairs"}
    obs = sum(abs(a - b) / float(k - 1) for a, b in pairs) / float(n)
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    exp = sum((na / float(n)) * (nb / float(n)) * (abs(i - j) / float(k - 1)) for i, na in ca.items() for j, nb in cb.items())
    if exp <= 1e-12:
        return {"value": None, "n_pairs": n, "weights": "linear_13pt_ordinal", "caveat": "zero_expected_disagreement"}
    return {
        "value": round(1.0 - obs / exp, 4),
        "n_pairs": n,
        "weights": "linear_13pt_ordinal",
        "caveat": "small_sample_not_calibrated" if n < 30 else "verify_blinding_and_independence",
    }


def _independent_original(row: Dict[str, Any]) -> bool:
    """Eligibility for descriptive /2 summaries. Handoff records cannot prove isolation."""
    return (row.get("record_kind", "original") == "original" and not row.get("simulation")
            and row.get("independence_mode") != "same_context" and row.get("independence_status") != "same_context")


def _compute_inter_rater_summary_v2(judge_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep all pairs. Pool original pairs only within explicit method and rubric strata."""
    from .review import CAPABILITY_DIAGNOSTIC_KEYS, RUBRIC_VERSION_V2, VALID_SCORES

    idx_of = {val: i for i, val in enumerate(VALID_SCORES)}
    groups = defaultdict(list)
    for row in judge_rows:
        if row.get("independence_status") == "same_context":
            continue
        basis = str(row.get("materials_sha256") or row.get("basis_file_sha256") or "")
        if not basis:
            continue  # A matching version label alone does not identify the evidence.
        groups[(str(row["case_id"]), str(row["run_id"]), basis, str(row.get("rubric_version") or RUBRIC_VERSION_V2),
                str(row.get("rubric_sha256") or ""), str(row.get("record_kind") or "original"))].append(row)

    run_pairs: List[Dict[str, Any]] = []
    for (cid, rid, bkey, rver, rubric_sha, kind), rows in sorted(groups.items()):
        sr = sorted(rows, key=lambda r: (str(r["judge_id"]), str(r.get("edition_id") or "")))
        for i in range(len(sr)):
            for j in range(i + 1, len(sr)):
                ra, rb = sr[i], sr[j]
                require(
                    ra["judge_id"] != rb["judge_id"],
                    f"duplicate judge_id {ra['judge_id']!r} on same basis ({cid}/{rid}); refusing self-pairing",
                )
                method = str(ra.get("cross_case_method_key") or "").strip()
                if method != str(rb.get("cross_case_method_key") or "").strip():
                    method = ""
                oa, ob = ra["overall"], rb["overall"]
                if oa["status"] == "rated" and ob["status"] == "rated":
                    ia, ib = idx_of[float(oa["score"])], idx_of[float(ob["score"])]
                    step: Optional[int] = abs(ia - ib)
                    exact_m: Optional[bool] = step == 0
                    adj_m: Optional[bool] = step <= 1
                    miss_dis = False
                    oa_disp: Any = float(oa["score"])
                    ob_disp: Any = float(ob["score"])
                else:
                    step = None
                    exact_m = None
                    adj_m = None
                    miss_dis = oa["status"] != ob["status"]
                    oa_disp = float(oa["score"]) if oa["status"] == "rated" else oa["status"]
                    ob_disp = float(ob["score"]) if ob["status"] == "rated" else ob["status"]

                da, db = ra.get("capability_diagnostics") or {}, rb.get("capability_diagnostics") or {}
                diag_diffs = []
                diag_exact = 0
                for cap in CAPABILITY_DIAGNOSTIC_KEYS:
                    sa = (da.get(cap) or {}).get("state")
                    sb = (db.get(cap) or {}).get("state")
                    eq = sa == sb
                    diag_exact += int(eq)
                    diag_diffs.append({"capability": cap, "judge_a": sa, "judge_b": sb, "exact": eq})
                diag_total = len(CAPABILITY_DIAGNOSTIC_KEYS)
                run_pairs.append(
                    {
                        "level": "run_pair",
                        "case_id": cid,
                        "run_id": rid,
                        "record_kind": kind,
                        "cross_case_method_key": method,
                        "rubric_sha256": rubric_sha,
                        "pooling": "revision" if kind != "original" else "missing_method_key",
                        "basis_version": str(ra.get("basis_version") or ""),
                        "basis_file_sha256": str(ra.get("basis_file_sha256") or ""),
                        "rubric_version": rver,
                        "materials_sha256": bkey,
                        "judge_a": ra["judge_id"],
                        "judge_b": rb["judge_id"],
                        "n_cases": 1,
                        "overall_judge_a": oa_disp,
                        "overall_judge_b": ob_disp,
                        "overall_step_diff": step,
                        "exact_match": exact_m,
                        "adjacent_match": adj_m,
                        "missing_disagreement": miss_dis,
                        "diagnostic_exact_count": diag_exact,
                        "diagnostic_total": diag_total,
                        "diagnostic_exact_ratio": f"{diag_exact}/{diag_total}",
                        "weighted_kappa": None,
                        "kappa_weights": None,
                        "kappa_caveat": "single_run_no_kappa",
                        "disagreement_summary": f"overall:{oa_disp} vs {ob_disp}; diag_exact:{diag_exact}/{diag_total}",
                        "per_capability_diffs": diag_diffs,
                    }
                )

    # An alias is not a sampling rule. Never silently select among repeated runs.
    strata = defaultdict(list)
    for rp in run_pairs:
        if rp["record_kind"] == "original" and rp["cross_case_method_key"]:
            key = (rp["judge_a"], rp["judge_b"], rp["rubric_version"], rp["rubric_sha256"], rp["cross_case_method_key"])
            strata[key].append(rp)

    cross_case_rows: List[Dict[str, Any]] = []
    for (ja, jb, rver, rubric_sha, method), picked in sorted(strata.items()):
        n_cases = len({p["case_id"] for p in picked})
        reason = "repeated_case" if n_cases != len(picked) else "single_case" if n_cases < 2 else "included"
        for p in picked:
            p["pooling"] = reason
        if reason != "included":
            continue
        rated_pairs = [
            (idx_of[float(p["overall_judge_a"])], idx_of[float(p["overall_judge_b"])])
            for p in picked
            if p["overall_step_diff"] is not None
        ]
        kp = _linear_weighted_kappa_13pt(rated_pairs)
        n_rated = len(rated_pairs)
        exact_cnt = sum(1 for p in picked if p["exact_match"] is True)
        adj_cnt = sum(1 for p in picked if p["adjacent_match"] is True)
        miss_cnt = sum(1 for p in picked if p["missing_disagreement"])
        confusion = Counter(f"{p['overall_judge_a']}->{p['overall_judge_b']}" for p in picked)
        mean_diag = _r3(_mean([float(p["diagnostic_exact_count"]) for p in picked]))
        conf_str = ", ".join(f"{k}:{v}" for k, v in sorted(confusion.items()))
        dis_summary = (
            f"n_cases={n_cases}; rated={n_rated}; exact={exact_cnt}; adjacent={adj_cnt}; "
            f"missing_dis={miss_cnt}; confusion=[{conf_str}]"
        )
        cross_case_rows.append(
            {
                "level": "cross_case",
                "case_id": f"ALL({n_cases}_cases)",
                "run_id": "",
                "record_kind": "independent_cases",
                "cross_case_method_key": method,
                "rubric_sha256": rubric_sha,
                "pooling": "included",
                "n_rated_pairs": n_rated,
                "basis_version": "",
                "basis_file_sha256": "",
                "rubric_version": rver,
                "materials_sha256": "",
                "judge_a": ja,
                "judge_b": jb,
                "n_cases": n_cases,
                "overall_judge_a": "",
                "overall_judge_b": "",
                "overall_step_diff": None,
                "exact_match": _r3(_ratio(exact_cnt, n_rated)),
                "adjacent_match": _r3(_ratio(adj_cnt, n_rated)),
                "missing_disagreement": miss_cnt,
                "exact_match_rate": _r3(_ratio(exact_cnt, n_rated)),
                "adjacent_match_rate": _r3(_ratio(adj_cnt, n_rated)),
                "missing_disagreement_count": miss_cnt,
                "diagnostic_exact_count": mean_diag,
                "mean_diagnostic_exact": mean_diag,
                "diagnostic_total": len(CAPABILITY_DIAGNOSTIC_KEYS),
                "diagnostic_exact_ratio": f"{mean_diag}/{len(CAPABILITY_DIAGNOSTIC_KEYS)}" if mean_diag is not None else "",
                "weighted_kappa": kp["value"],
                "kappa_weights": kp["weights"],
                "kappa_caveat": kp["caveat"],
                "disagreement_summary": dis_summary,
                "case_ids": [p["case_id"] for p in picked],
                "confusion_counts": dict(sorted(confusion.items())),
            }
        )
    return run_pairs + cross_case_rows


def compute_inter_rater_summary(judge_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Pairwise inter-rater stats for DISTINCT judges rating the SAME locked basis content & rubric version."""
    from .review import REQUIRED_ASPECTS, RUBRIC_VERSION, RUBRIC_VERSION_V2, VALID_SCORES

    active = [r for r in judge_rows if not (r.get("simulation") or r.get("independence_mode") == "same_context")]
    if not active:
        return []
    is_v2_flags = {("overall" in r and "aspects" not in r) or r.get("rubric_version") == RUBRIC_VERSION_V2 for r in active}
    if len(is_v2_flags) > 1:
        raise ValueError("cannot mix lca-bench-method/1 and lca-bench-method/2 rows in inter-rater summary")
    if next(iter(is_v2_flags)):
        return _compute_inter_rater_summary_v2(active)

    idx_of = {val: i for i, val in enumerate(VALID_SCORES)}
    groups: Dict[Tuple[str, str, str, str], List[Dict[str, Any]]] = defaultdict(list)
    for row in active:
        basis_key = str(row.get("materials_sha256") or row.get("basis_file_sha256") or row.get("basis_version") or "")
        rubric_key = str(row.get("rubric_version") or RUBRIC_VERSION)
        groups[(str(row["case_id"]), str(row["run_id"]), basis_key, rubric_key)].append(row)

    out: List[Dict[str, Any]] = []
    for (cid, rid, bkey, rver), rows in sorted(groups.items()):
        sr = sorted(rows, key=lambda r: (str(r["judge_id"]), str(r.get("edition_id") or "")))
        for i in range(len(sr)):
            for j in range(i + 1, len(sr)):
                ra, rb = sr[i], sr[j]
                require(
                    ra["judge_id"] != rb["judge_id"],
                    f"duplicate judge_id {ra['judge_id']!r} on same basis ({cid}/{rid}); refusing self-pairing",
                )
                exact = adj = m_dis = both = 0
                pairs, diffs = [], []
                for asp in REQUIRED_ASPECTS:
                    a, b = ra["aspects"][asp], rb["aspects"][asp]
                    if a["status"] == "rated" and b["status"] == "rated":
                        both += 1
                        ia, ib = idx_of[float(a["score"])], idx_of[float(b["score"])]
                        pairs.append((ia, ib))
                        step = abs(ia - ib)
                        exact += int(step == 0)
                        adj += int(step <= 1)
                        diffs.append(
                            {
                                "aspect": asp,
                                "judge_a": a["score"],
                                "judge_b": b["score"],
                                "ordinal_step_diff": step,
                                "score_diff": round(a["score"] - b["score"], 2),
                            }
                        )
                    else:
                        m_dis += int(a["status"] != b["status"])
                        diffs.append(
                            {
                                "aspect": asp,
                                "judge_a": a["score"] if a["status"] == "rated" else a["status"],
                                "judge_b": b["score"] if b["status"] == "rated" else b["status"],
                                "missing_disagreement": a["status"] != b["status"],
                            }
                        )
                cap = [d["ordinal_step_diff"] for d in diffs if d["aspect"] != "overall" and "ordinal_step_diff" in d]
                kp = _linear_weighted_kappa_13pt(pairs)
                out.append(
                    {
                        "case_id": cid,
                        "run_id": rid,
                        "basis_version": str(ra.get("basis_version") or ""),
                        "basis_file_sha256": str(ra.get("basis_file_sha256") or ""),
                        "rubric_version": rver,
                        "materials_sha256": bkey,
                        "judge_a": ra["judge_id"],
                        "judge_b": rb["judge_id"],
                        "capabilities_paired": len(cap),
                        "capabilities_exact": cap.count(0),
                        "capabilities_adjacent": sum(step <= 1 for step in cap),
                        "overall_step_diff": diffs[-1].get("ordinal_step_diff"),
                        "paired_rated_aspects": both,
                        "exact_match_count": exact,
                        "exact_match_rate": _r3(_ratio(exact, both)),
                        "adjacent_tier_count": adj,
                        "adjacent_tier_rate": _r3(_ratio(adj, both)),
                        "missing_disagreements": m_dis,
                        "weighted_kappa": kp["value"],
                        "kappa_weights": kp["weights"],
                        "kappa_caveat": kp["caveat"],
                        "per_aspect_diffs": diffs,
                    }
                )
    return out


def _render_method_md(summary: Dict[str, Any]) -> str:
    def _cell(ao: Dict[str, Any]) -> str:
        return f"{ao['score']:.1f}" if ao["status"] == "rated" else str(ao["status"])

    lines = [
        "# Layer 3 方法评价统计汇总（`lca-bench-method/1`）",
        "",
        "> 仅汇总通过独立 `bench verify` 的封存版次；原评与校准版分列防双计；程序不推导分数、不求均值代总评、不按分差自动判胜。",
        "",
        "## 1. 单方法原始封存成绩（`original`）",
        "",
        "| Case | Run | Edition | Judge | Mode / Independence | Obs | M1 | M2 | M3 | M4 | M5 | M6 | **Overall** | Valid/6 | Desc.Mean (非排序) | L2 用途限制 |",
        "|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|---:|---|",
    ]
    for r in summary["original_rows"]:
        a = r["aspects"]
        dm = f"{r['descriptive_m1_m6_mean']:.2f}" if r["descriptive_m1_m6_mean"] is not None else "—"
        ind = ("[模拟] " if r["simulation"] else "") + f"{r['independence_mode']} ({r['independence_status']})"
        lines.append(
            f"| {r['case_id']} | {r['run_id']} | {r['edition_id']} | {r['judge_id']} | {ind} | {r['trace_observability']} | "
            f"{_cell(a['M1'])} | {_cell(a['M2'])} | {_cell(a['M3'])} | {_cell(a['M4'])} | {_cell(a['M5'])} | {_cell(a['M6'])} | "
            f"**{_cell(a['overall'])}** | {r['rated_capability_count']}/6 | {dm} | {'; '.join(r['l2_use_limitations']) or '—'} |"
        )

    if summary["calibrated_rows"]:
        lines += [
            "",
            "## 2. 修订与 R11 校准版次（与原评隔离，不重复计数）",
            "",
            "| Case | Run | Edition | Kind | Basis | Judge | Independence | M1 | M2 | M3 | M4 | M5 | M6 | **Overall** |",
            "|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in summary["calibrated_rows"]:
            a = r["aspects"]
            kind = ("[模拟] " if r["simulation"] else "") + r["record_kind"]
            lines.append(
                f"| {r['case_id']} | {r['run_id']} | {r['edition_id']} | {kind} | {r['basis_version']} | "
                f"{r['judge_id']} | {r['independence_status']} | {_cell(a['M1'])} | {_cell(a['M2'])} | {_cell(a['M3'])} | "
                f"{_cell(a['M4'])} | {_cell(a['M5'])} | {_cell(a['M6'])} | **{_cell(a['overall'])}** |"
            )

    lines += ["", "## 3. 跨方法比较结论（逐字保留 LLM 裁决）", ""]
    if summary["comparisons"]:
        lines += ["| Case | Runs | LLM Conclusion | Comparability | Summary | Report Ref |", "|---|---|---|---|---|---|"]
        for c in summary["comparisons"]:
            lines.append(
                f"| {c['case_id']} | {', '.join(c['compared_runs'])} | `{c['conclusion']}` | {c['comparability']} | "
                f"{c['conclusion_summary']} | {c['report_ref']} |"
            )
    else:
        lines.append("本次清单未包含跨方法比较裁决；程序不根据分差自动生成胜负结论。")

    if summary["inter_rater_summary"]:
        lines += [
            "",
            "## 4. 多评审者一致性统计（同版依据摘要 + 同量表）",
            "",
            "配对合计含 overall。能力单列，整体列显示档差。一个案例内的多项判断不能视为独立案例。",
            "",
            "| Case | Run | Basis | Judges | 能力精确/有效 | 整体档差 | Paired | Exact | Adjacent (±1) | Missing Disagreements | Weighted κ |",
            "|---|---|---|---|---:|---:|---:|---:|---:|---:|---|",
        ]
        for ir in summary["inter_rater_summary"]:
            lines.append(
                f"| {ir['case_id']} | {ir['run_id']} | {ir['basis_version']} | {ir['judge_a']} vs {ir['judge_b']} | "
                f"{ir['capabilities_exact']}/{ir['capabilities_paired']} | "
                f"{ir['overall_step_diff'] if ir['overall_step_diff'] is not None else '—'} | "
                f"{ir['paired_rated_aspects']} | {ir['exact_match_count']} ({_fmt_pct(ir['exact_match_rate'])}) | "
                f"{ir['adjacent_tier_count']} ({_fmt_pct(ir['adjacent_tier_rate'])}) | {ir['missing_disagreements']} | "
                f"{ir['weighted_kappa']} ({ir['kappa_caveat']}) |"
            )
    return "\n".join(lines) + "\n"


def _render_method_md_v2(summary: Dict[str, Any]) -> str:
    from .review import CAPABILITY_DIAGNOSTIC_KEYS

    def _ov_cell(ov: Dict[str, Any]) -> str:
        return f"{ov['score']:.1f}" if ov["status"] == "rated" else str(ov["status"])

    cap_headers = " | ".join(_CAPABILITY_LABELS_V2[c] for c in CAPABILITY_DIAGNOSTIC_KEYS)
    cap_sep = "|".join([":---:"] * len(CAPABILITY_DIAGNOSTIC_KEYS))
    lines = [
        "# Layer 3 方法评价统计汇总（`lca-bench-method/2`）",
        "",
        "> 仅汇总通过独立 `bench verify` 的封存版次；原评与校准版分列防双计；程序不推导分数、不生成 M1–M6 数字分、不捏造观察发生率、不按分差自动判胜。",
        "",
        "## 1. 单方法原始封存成绩与五项能力定性画像（`original`）",
        "",
        f"| Case | Run | Edition | Judge | Mode / Independence | Obs | **Overall** | Conf | {cap_headers} | 观察数 | L2 用途限制 |",
        f"|---|---|---|---|---|---|---:|:---:|{cap_sep}|---:|---|",
    ]
    for r in summary["original_rows"]:
        ov = r["overall"]
        ind = ("[模拟] " if r["simulation"] else "") + f"{r['independence_mode']} ({r['independence_status']})"
        conf = str(ov.get("confidence") or "—") if ov["status"] == "rated" else "—"
        diag_cells = " | ".join(str(r["capability_diagnostics"][c]["state"]) for c in CAPABILITY_DIAGNOSTIC_KEYS)
        lines.append(
            f"| {r['case_id']} | {r['run_id']} | {r['edition_id']} | {r['judge_id']} | {ind} | {r['trace_observability']} | "
            f"**{_ov_cell(ov)}** | {conf} | {diag_cells} | {r['observations_count']} | {'; '.join(r['l2_use_limitations']) or '—'} |"
        )

    if summary["calibrated_rows"]:
        lines += [
            "",
            "## 2. 修订与 R11 校准版次（与原评隔离，不重复计数）",
            "",
            f"| Case | Run | Edition | Kind | Basis | Judge | Independence | **Overall** | {cap_headers} |",
            f"|---|---|---|---|---|---|---|---:|{cap_sep}|",
        ]
        for r in summary["calibrated_rows"]:
            ov = r["overall"]
            kind = ("[模拟] " if r["simulation"] else "") + r["record_kind"]
            diag_cells = " | ".join(str(r["capability_diagnostics"][c]["state"]) for c in CAPABILITY_DIAGNOSTIC_KEYS)
            lines.append(
                f"| {r['case_id']} | {r['run_id']} | {r['edition_id']} | {kind} | {r['basis_version']} | "
                f"{r['judge_id']} | {r['independence_status']} | **{_ov_cell(ov)}** | {diag_cells} |"
            )

    lines += [
        "", "## 3. 原评观察计数", "",
        f"汇总 {summary['counts']['summarized_original_judgments']} 份声明独立的非模拟原评。"
        "每条观察按评审意见计，同一 Run 内相同根因代号只去重标识。"
        "请回查 observation_evidence.csv，勿把计数当作独立事件数或发生率。", "",
    ]
    if summary["observation_counts"]:
        lines += [
            "| Relation | State | Observation Count | Unique Runs | Unique Roots |",
            "|---|---|---:|---:|---:|",
        ]
        for oc in summary["observation_counts"]:
            lines.append(
                f"| `{oc['relation']}` | `{oc['state']}` | {oc['observation_count']} | {oc['unique_run_count']} | {oc['unique_root_count']} |"
            )
    else:
        lines.append("没有符合本节口径的观察。模拟、同会话与修订仍在明细中。")

    lines += ["", "## 4. 跨方法比较结论（逐字保留 LLM 裁决）", ""]
    if summary["comparisons"]:
        lines += ["| Case | Runs | LLM Conclusion | Comparability | Summary | Report Ref |", "|---|---|---|---|---|---|"]
        for c in summary["comparisons"]:
            lines.append(
                f"| {c['case_id']} | {', '.join(c['compared_runs'])} | `{c['conclusion']}` | {c['comparability']} | "
                f"{c['conclusion_summary']} | {c['report_ref']} |"
            )
    else:
        lines.append("本次清单未包含跨方法比较裁决；程序不根据分差自动生成胜负结论。")

    run_ir = [ir for ir in summary["inter_rater_summary"] if ir.get("level") == "run_pair"]
    cross_ir = [ir for ir in summary["inter_rater_summary"] if ir.get("level") == "cross_case"]
    if run_ir or cross_ir:
        lines += [
            "",
            "## 5. 多评审者一致性统计（单 Run 仅记档差，跨独立案例汇总计算 κ）",
            "",
        ]
        if run_ir:
            lines += [
                "### 单 Run 双评配对（单 Run 绝不算 κ）",
                "",
                "同方法标识、同量表且每案仅一份原评配对时做跨案汇总。无方法标识、同案重复、仅一案或修订只列明细。", "",
                "| Case | Run | Method | Basis | Judges | Judge A | Judge B | 整体档差 | Exact | Adjacent (±1) | Missing Disagreement | 5 项诊断精确 | 跨案纳入 |",
                "|---|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|---:|---|",
            ]
            for ir in run_ir:
                lines.append(
                    f"| {ir['case_id']} | {ir['run_id']} | {ir['cross_case_method_key'] or '—'} | {ir['basis_version']} | {ir['judge_a']} vs {ir['judge_b']} | "
                    f"{ir['overall_judge_a']} | {ir['overall_judge_b']} | "
                    f"{ir['overall_step_diff'] if ir['overall_step_diff'] is not None else '—'} | "
                    f"{ir['exact_match'] if ir['exact_match'] is not None else '—'} | "
                    f"{ir['adjacent_match'] if ir['adjacent_match'] is not None else '—'} | "
                    f"{ir['missing_disagreement']} | {ir['diagnostic_exact_ratio']} | "
                    f"{ir['pooling']} |"
                )
        if cross_ir:
            lines += [
                "",
                "### 分方法跨案例双评（仅双方均有分的配对计算同档率与加权 κ）", "",
                "| Method | Judges | Rubric | n_cases | n_rated | Exact Rate | Adjacent Rate | Missing Dis. | Avg Diag Exact/5 | Weighted κ | Caveat | 混淆/分歧摘要 |",
                "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
            ]
            for ir in cross_ir:
                lines.append(
                    f"| {ir['cross_case_method_key']} | {ir['judge_a']} vs {ir['judge_b']} | `{ir['rubric_version']}` | {ir['n_cases']} | {ir['n_rated_pairs']} | "
                    f"{_fmt_pct(ir['exact_match'])} | {_fmt_pct(ir['adjacent_match'])} | {ir['missing_disagreement']} | "
                    f"{ir['diagnostic_exact_ratio']} | {ir['weighted_kappa'] if ir['weighted_kappa'] is not None else '—'} | "
                    f"{ir['kappa_caveat']} | {ir['disagreement_summary']} |"
                )
    return "\n".join(lines) + "\n"


def tabulate_method_evaluations(
    manifest_doc: Dict[str, Any], *, out_dir: Path, base_dir: Optional[Path] = None, force: bool = False
) -> Dict[str, Any]:
    """Independently verify every listed sealed edition & comparison before safely exporting Layer 3 tables."""
    from .review import (
        ALLOWED_DIAGNOSTIC_STATES,
        ALLOWED_PROTOCOLS,
        BENCHMARK_PROTOCOL,
        BENCHMARK_PROTOCOL_V2,
        CAPABILITY_ASPECTS,
        CAPABILITY_DIAGNOSTIC_KEYS,
        REQUIRED_ASPECTS,
        _discover_scores_files,
        verify_comparison_bundle,
        verify_method_bundle,
    )

    require(isinstance(manifest_doc, dict), "tabulate manifest must be a JSON object")
    if "records" in manifest_doc:
        raise ValueError(
            "legacy v8 'records' key is forbidden in lca-bench-method/1 tabulate "
            "(no mixing of v8 and v9 manifests; use `bin/lca-eval bench legacy-tabulate` for v8)"
        )
    if manifest_doc.get("schema") == LEGACY_V8_TABLE_SCHEMA:
        raise ValueError("cannot mix legacy v8 table into lca-bench-method/1 tabulate")
    declared_proto = manifest_doc.get("protocol")
    if declared_proto is not None and declared_proto not in ALLOWED_PROTOCOLS:
        raise ValueError(f"unsupported protocol: {declared_proto!r}")

    editions = manifest_doc.get("editions")
    require(isinstance(editions, list) and len(editions) > 0, "tabulate requires non-empty 'editions' list")
    comps_spec = manifest_doc.get("comparisons") or []
    require(isinstance(comps_spec, list), "'comparisons' must be a list")

    root = Path(base_dir) if base_dir is not None else Path.cwd()
    protected: List[Path] = []
    edition_paths: List[Tuple[Dict[str, Any], Path]] = []
    for idx, item in enumerate(editions):
        it = {"path": item} if isinstance(item, str) else item
        require(isinstance(it, dict) and "ex_ante_path" not in it and "ex_post_path" not in it, f"invalid or legacy v8 entry at editions[{idx}]")
        raw_p = it.get("path") or it.get("edition_path")
        require(isinstance(raw_p, str) and bool(raw_p.strip()), f"editions[{idx}] missing path")
        ep = Path(raw_p) if Path(raw_p).is_absolute() else (root / raw_p).resolve()
        edition_paths.append((it, ep))
        protected.append(ep)

    comp_paths: List[Path] = []
    for idx, citem in enumerate(comps_spec):
        raw_cp = citem["path"] if isinstance(citem, dict) else str(citem)
        cp = Path(raw_cp) if Path(raw_cp).is_absolute() else (root / raw_cp).resolve()
        comp_paths.append(cp)
        protected.append(cp)

    # Guard output directory BEFORE verification/export so unknown non-empty directories are never touched
    out = guard_output_dir(Path(out_dir), marker_file="tabulate_summary.json", force=force, protected_paths=protected)

    verified_editions: List[Tuple[int, Dict[str, Any], Path, Dict[str, Any], Dict[str, Any], str]] = []
    seen_protocols = set()
    manifest_digests = set()
    for idx, (it, ep) in enumerate(edition_paths):
        ver = verify_method_bundle(ep)
        if not ver["ok"]:
            raise ValueError(f"editions[{idx}] failed independent verification: {'; '.join(ver['errors'][:5])}")
        man = read_json(ep / "manifest.json")
        digest = sha256_file(ep / "manifest.json")
        require(not it.get("manifest_sha256") or it["manifest_sha256"] == digest, f"editions[{idx}] manifest mismatch")
        ed_proto = str(man.get("protocol") or BENCHMARK_PROTOCOL)
        require(ed_proto in ALLOWED_PROTOCOLS, f"editions[{idx}] unsupported protocol: {ed_proto!r}")
        if declared_proto is not None:
            require(ed_proto == declared_proto, f"editions[{idx}] protocol {ed_proto!r} mismatches manifest protocol {declared_proto!r}")
        seen_protocols.add(ed_proto)
        require(len(seen_protocols) == 1, f"cannot mix protocols in tabulate manifest: {sorted(seen_protocols)}")
        manifest_digests.add(digest)
        verified_editions.append((idx, it, ep, ver, man, digest))

    resolved_protocol = next(iter(seen_protocols))
    is_v2 = resolved_protocol == BENCHMARK_PROTOCOL_V2

    all_rows, seen_keys = [], set()
    standalone_calibrations = {}
    for idx, it, ep, ver, man, manifest_sha in verified_editions:
        lock = read_json(ep / "evidence" / "basis.lock.json")
        basis_sha = str(lock["basis_sha256"])
        rubric_ver = str(man.get("rubric_version") or lock.get("rubric_version") or "")
        l2_st = (
            (read_json(ep / "view/l2_overview.json").get("l2_audit_status") or {}).get("status")
            if (ep / "view/l2_overview.json").is_file()
            else ""
        )
        judge_meta_by_id = {j["judge_id"]: j for j in ver["judges"]}
        for sp in _discover_scores_files(ep):
            sdoc = read_json(sp)
            jid = str(sdoc.get("judge_id") or "default")
            rkind = str(sdoc.get("record_kind") or "original")
            if rkind == "r11_calibrated":
                record = read_json(ep / "evidence/calibration.json")
                record.setdefault("affected_aspects", lock["parent_revision"]["affected_aspects"])
                record.setdefault("rationale", lock["parent_revision"]["diff_summary"])
                record.update(case_id=man["case_id"], revised_edition_id=man["edition_id"])
                standalone_calibrations[(man["case_id"], man["edition_id"])] = record
            # Content-based deduplication independent of mutable edition_id aliases
            dkey = (str(man["case_id"]), str(man["run_id"]), basis_sha, jid, rkind)
            require(dkey not in seen_keys, f"duplicate rating key (same run/basis/judge/kind): {dkey}")
            seen_keys.add(dkey)
            ae = sdoc.get("autonomy_and_efficiency") or {}
            eh = sdoc.get("execution_hygiene") or {}
            jmeta = judge_meta_by_id[jid]
            materials = {k: lock[k] for k in ("basis_sha256", "research_sha256", "view_manifest_sha256", "research_files")}
            materials_sha = canonical_json_sha256(dict(materials, kind=rkind))
            if is_v2:
                ov_rt = next(rt for rt in (sdoc.get("ratings") or []) if rt["aspect"] == "overall")
                overall_obj = dict(ov_rt)
                diag_map: Dict[str, Dict[str, Any]] = {}
                for d in sdoc.get("capability_diagnostics") or []:
                    cap = str(d.get("capability") if "capability" in d else d.get("key"))
                    diag_map[cap] = {
                        "capability": cap,
                        "state": str(d["state"]),
                        "summary": str(d.get("summary") or ""),
                        "observable_scope": str(d.get("observable_scope") or ""),
                        "findings": [str(f) for f in (d.get("findings") or [])],
                        "report_ref": str(d.get("report_ref") or ""),
                    }
                obs_list = list(sdoc.get("observations") or [])
                all_rows.append(
                    {
                        "case_id": str(man["case_id"]),
                        "run_id": str(man["run_id"]),
                        "method_alias": str(man.get("method_alias") or ""),
                        "cross_case_method_key": str(it.get("cross_case_method_key") or ""),
                        "edition_id": str(man["edition_id"]),
                        "basis_version": str(man["basis_version"]),
                        "basis_file_sha256": basis_sha,
                        "materials_sha256": materials_sha,
                        "review_batch": sdoc.get("review_batch", ""),
                        "simulation": jmeta["simulation"],
                        "handoff_integrity_verified": jmeta["handoff_integrity_verified"],
                        "rubric_version": rubric_ver,
                        "rubric_sha256": man.get("rubric_sha256"),
                        "judge_id": jid,
                        "record_kind": rkind,
                        "parent_edition_id": str(sdoc.get("parent_edition_id") or ""),
                        "independence_mode": str(sdoc.get("independence_mode") or ""),
                        "independence_status": str(jmeta.get("independence_status") or ver.get("independence_status") or "same_context"),
                        "order_independently_verified": bool(jmeta.get("order_independently_verified", ver.get("order_independently_verified"))),
                        "trace_observability": str(sdoc.get("trace_observability") or ""),
                        "l2_audit_status": str(l2_st or ""),
                        "l2_use_limitations": list(sdoc.get("l2_use_limitations") or []),
                        "human_involvement": str(ae.get("human_involvement") or eh.get("human_involvement") or "not_reported"),
                        "iteration_testable": ae.get("iteration_testable", eh.get("iteration_testable")),
                        "resource_visibility": str(ae.get("resource_visibility") or eh.get("resource_visibility") or "not_reported"),
                        "extensions_beyond_commission": list(ae.get("extensions_beyond_commission") or eh.get("extensions_beyond_commission") or []),
                        "overall": overall_obj,
                        "manifest_sha256": manifest_sha,
                        "research_file": lock["research_file"],
                        "capability_diagnostics": diag_map,
                        "observations_count": len(obs_list),
                        "observations": obs_list,
                    }
                )
            else:
                asp_map, cap_scores, u_cnt, na_cnt = {}, [], 0, 0
                for rt in sdoc.get("ratings") or []:
                    asp = rt["aspect"]
                    asp_map[asp] = {k: rt.get(k) for k in ("status", "score", "anchor", "confidence", "report_ref")}
                    if asp in CAPABILITY_ASPECTS:
                        if rt["status"] == "rated":
                            cap_scores.append(float(rt["score"]))
                        elif rt["status"] == "U":
                            u_cnt += 1
                        elif rt["status"] == "N/A":
                            na_cnt += 1
                all_rows.append(
                    {
                        "case_id": str(man["case_id"]),
                        "run_id": str(man["run_id"]),
                        "method_alias": str(man.get("method_alias") or ""),
                        "cross_case_method_key": str(it.get("cross_case_method_key") or ""),
                        "edition_id": str(man["edition_id"]),
                        "basis_version": str(man["basis_version"]),
                        "basis_file_sha256": basis_sha,
                        "materials_sha256": materials_sha,
                        "review_batch": sdoc.get("review_batch", ""),
                        "simulation": jmeta["simulation"],
                        "handoff_integrity_verified": jmeta["handoff_integrity_verified"],
                        "rubric_version": rubric_ver,
                        "judge_id": jid,
                        "record_kind": rkind,
                        "parent_edition_id": str(sdoc.get("parent_edition_id") or ""),
                        "independence_mode": str(sdoc.get("independence_mode") or ""),
                        "independence_status": str(jmeta.get("independence_status") or ver.get("independence_status") or "same_context"),
                        "order_independently_verified": bool(jmeta.get("order_independently_verified", ver.get("order_independently_verified"))),
                        "trace_observability": str(sdoc.get("trace_observability") or ""),
                        "l2_audit_status": str(l2_st or ""),
                        "l2_use_limitations": list(sdoc.get("l2_use_limitations") or []),
                        "human_involvement": str(ae.get("human_involvement") or "not_reported"),
                        "iteration_testable": ae.get("iteration_testable"),
                        "resource_visibility": str(ae.get("resource_visibility") or "not_reported"),
                        "extensions_beyond_commission": list(ae.get("extensions_beyond_commission") or []),
                        "rated_capability_count": len(cap_scores),
                        "u_count": u_cnt,
                        "na_count": na_cnt,
                        "descriptive_m1_m6_mean": _r3(_mean(cap_scores)),
                        "aspects": asp_map,
                    }
                )

    comp_rows, cal_rows = [], []
    for idx, cp in enumerate(comp_paths):
        cver = verify_comparison_bundle(cp, base_dir=root, require_seal=True)
        if not cver["ok"]:
            raise ValueError(f"comparisons[{idx}] failed verification: {'; '.join(cver['errors'][:5])}")
        require(set(cver["edition_digests"].values()) <= manifest_digests,
                f"comparisons[{idx}] references editions outside the tabulation manifest")
        cdoc = read_json(cp / "comparison.json")
        c_proto = str(cdoc.get("protocol") or BENCHMARK_PROTOCOL)
        require(c_proto == resolved_protocol, f"comparisons[{idx}] protocol {c_proto!r} mismatches editions protocol {resolved_protocol!r}")
        comp_rows.append(
            {
                "case_id": str(cdoc.get("case_id") or ""),
                "compared_runs": [e["run_id"] for e in cver["verified_editions"]],
                "compared_editions": [e["edition_id"] for e in cver["verified_editions"]],
                "conclusion": str(cdoc["conclusion"]),
                "conclusion_summary": str(cdoc["conclusion_summary"]),
                "comparability": str(cdoc.get("comparability") or "documented_in_report"),
                "report_ref": str(cdoc.get("report_ref") or "comparison.md"),
            }
        )
        for cal in cdoc.get("calibrations") or []:
            # A linked comparison adds context to a revision, not a second calibration.
            standalone_calibrations.pop((cdoc["case_id"], cal.get("revised_edition_id")), None)
            cal_rows.append(dict(cal, case_id=cdoc["case_id"]))
    cal_rows.extend(standalone_calibrations.values())
    cal_rows = [
        {
            "case_id": cal["case_id"],
            "original_edition_id": cal["original_edition_id"],
            "revised_edition_id": cal.get("revised_edition_id") or "",
            "witness_source": cal["witness_source"],
            "witness_published_at": cal["witness_published_at"],
            "available_in_original_boundary": cal["available_in_original_boundary"],
            "availability_verification_basis": cal.get("availability_verification_basis", ""),
            "affected_aspects": list(cal.get("affected_aspects") or []),
            "rationale": cal.get("rationale", ""),
        }
        for cal in cal_rows
    ]

    orig_rows = [r for r in all_rows if r["record_kind"] == "original"]
    cal_ed_rows = [r for r in all_rows if r["record_kind"] != "original"]
    inter_rater = compute_inter_rater_summary(all_rows)

    if is_v2:
        obs_src = [r for r in all_rows if _independent_original(r)]
        cap_diag_counts = {
            cap: {st: sum(1 for r in obs_src if r["capability_diagnostics"][cap]["state"] == st) for st in ALLOWED_DIAGNOSTIC_STATES}
            for cap in CAPABILITY_DIAGNOSTIC_KEYS
        }
        obs_count: Counter = Counter()
        obs_runs: Dict[Tuple[str, str], set] = defaultdict(set)
        obs_roots: Dict[Tuple[str, str], set] = defaultdict(set)
        for r in obs_src:
            rkey = (r["case_id"], r["run_id"])
            for obs in r["observations"]:
                okey = (str(obs["relation"]), str(obs["state"]))
                obs_count[okey] += 1
                obs_runs[okey].add(rkey)
                obs_roots[okey].add((r["case_id"], r["run_id"], str(obs["root"])))
        observation_counts = [
            {
                "relation": rel,
                "state": st,
                "observation_count": obs_count[(rel, st)],
                "unique_run_count": len(obs_runs[(rel, st)]),
                "unique_root_count": len(obs_roots[(rel, st)]),
            }
            for (rel, st) in sorted(obs_count)
        ]
        summary = {
            "schema": TABULATE_SCHEMA,
            "protocol": BENCHMARK_PROTOCOL_V2,
            "counts": {
                "simulated_records": sum(r["simulation"] for r in all_rows),
                "unique_cases": len({r["case_id"] for r in all_rows}),
                "unique_original_runs": len({(r["case_id"], r["run_id"]) for r in orig_rows}),
                "original_judge_records": len(orig_rows),
                "calibrated_or_revised_records": len(cal_ed_rows),
                "summarized_original_judgments": len(obs_src),
                "total_observations": sum(oc["observation_count"] for oc in observation_counts),
                "all_observation_rows": sum(r["observations_count"] for r in all_rows),
                "comparisons": len(comp_rows),
                "r11_calibrations": len(cal_rows),
                "inter_rater_pairs": sum(1 for ir in inter_rater if ir.get("level") == "run_pair"),
                "inter_rater_cross_case_groups": sum(1 for ir in inter_rater if ir.get("level") == "cross_case"),
            },
            "original_rows": orig_rows,
            "calibrated_rows": cal_ed_rows,
            "capability_diagnostic_counts": cap_diag_counts,
            "observation_counts": observation_counts,
            "comparisons": comp_rows,
            "calibrations": cal_rows,
            "inter_rater_summary": inter_rater,
        }

        v2_score_cols = [
            "case_id", "run_id", "method_alias", "cross_case_method_key",
            "edition_id", "basis_version", "basis_file_sha256", "materials_sha256",
            "review_batch", "simulation", "handoff_integrity_verified",
            "rubric_version", "rubric_sha256", "judge_id", "record_kind",
            "parent_edition_id", "independence_mode", "independence_status",
            "order_independently_verified", "trace_observability", "l2_audit_status",
            "human_involvement", "iteration_testable", "resource_visibility",
            "overall_status", "overall_status_basis", "overall_score", "overall_anchor", "overall_confidence",
            "adjacent_lower", "adjacent_higher",
            "manifest_sha256", "basis_ref", "report_ref", "decisive_evidence", "counter_evidence",
            *(f"diag_{cap}" for cap in CAPABILITY_DIAGNOSTIC_KEYS),
            "observations_count", "extensions_beyond_commission", "l2_use_limitations",
        ]

        def _flat_v2(r: Dict[str, Any]) -> Dict[str, Any]:
            ov = r["overall"]
            row = {k: r[k] for k in v2_score_cols if k in r}
            row["overall_status"] = ov["status"]
            row["overall_status_basis"] = ov.get("status_basis", "")
            row["adjacent_lower"], row["adjacent_higher"] = ov.get("adjacent_lower"), ov.get("adjacent_higher")
            row["basis_ref"], row["report_ref"] = ov["basis_ref"], ov["report_ref"]
            for key in ("decisive_evidence", "counter_evidence"):
                row[key] = ";".join(f"{r['research_file']}#{fid}" for fid in ov[key])
            row["overall_score"] = ov["score"] if ov["status"] == "rated" else ""
            row["overall_anchor"] = ov["anchor"] if ov["status"] == "rated" else ""
            row["overall_confidence"] = ov["confidence"] if ov["status"] == "rated" else ""
            for cap in CAPABILITY_DIAGNOSTIC_KEYS:
                row[f"diag_{cap}"] = r["capability_diagnostics"][cap]["state"]
            row["observations_count"] = r["observations_count"]
            row["extensions_beyond_commission"] = "; ".join(r["extensions_beyond_commission"])
            row["l2_use_limitations"] = "; ".join(r["l2_use_limitations"])
            return row

        source_cols = ["case_id", "run_id", "edition_id", "record_kind", "judge_id", "cross_case_method_key",
                       "manifest_sha256", "basis_version", "simulation", "independence_status"]
        def _source(r):
            return {**{k: r[k] for k in source_cols}, "in_original_summary": _independent_original(r)}

        # Project existing, cited evidence without interpreting it or inventing opportunities.
        observation_rows = [
            {**_source(r),
             **{k: obs[k] for k in ("unit", "root", "relation", "state")},
             "report_ref": obs["ref"],
             "research_refs": ";".join(f"{r['research_file']}#{fid}" for fid in obs["findings"])}
            for r in all_rows for obs in r["observations"]
        ]
        diag_csv_cols = [
            *source_cols, "in_original_summary",
            "capability", "state", "observable_scope", "summary", "findings", "report_ref",
        ]
        diag_csv_rows = [
            {
                **_source(r),
                "capability": cap,
                "state": r["capability_diagnostics"][cap]["state"],
                "observable_scope": r["capability_diagnostics"][cap]["observable_scope"],
                "summary": r["capability_diagnostics"][cap]["summary"],
                "findings": ";".join(r["capability_diagnostics"][cap]["findings"]),
                "report_ref": r["capability_diagnostics"][cap]["report_ref"],
            }
            for r in all_rows
            for cap in CAPABILITY_DIAGNOSTIC_KEYS
        ]
        obs_csv_cols = ["relation", "state", "observation_count", "unique_run_count", "unique_root_count"]
        ir_csv_cols = [
            "level", "case_id", "run_id", "record_kind", "basis_version", "basis_file_sha256",
            "cross_case_method_key", "rubric_sha256", "pooling", "n_rated_pairs",
            "rubric_version", "materials_sha256", "judge_a", "judge_b", "n_cases",
            "overall_judge_a", "overall_judge_b", "overall_step_diff",
            "exact_match", "adjacent_match", "missing_disagreement",
            "diagnostic_exact_count", "diagnostic_total", "diagnostic_exact_ratio",
            "exact_match_rate", "adjacent_match_rate", "missing_disagreement_count", "mean_diagnostic_exact",
            "weighted_kappa", "kappa_weights", "kappa_caveat", "disagreement_summary",
        ]
        _run_only_ir = {"exact_match", "adjacent_match", "missing_disagreement", "diagnostic_exact_count", "diagnostic_exact_ratio"}
        _cross_only_ir = {"exact_match_rate", "adjacent_match_rate", "missing_disagreement_count", "mean_diagnostic_exact"}

        def _flat_ir_v2(ir: Dict[str, Any]) -> Dict[str, Any]:
            is_cross = ir.get("level") == "cross_case"
            row: Dict[str, Any] = {}
            for k in ir_csv_cols:
                if is_cross and k in _run_only_ir:
                    row[k] = ""
                elif not is_cross and k in _cross_only_ir:
                    row[k] = ""
                else:
                    row[k] = ir.get(k)
            return row

        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".tabulate-l3-", dir=str(out.parent)) as tmp:
            stage = Path(tmp) / "out"
            stage.mkdir(mode=0o700)
            write_json(stage / "tabulate_summary.json", summary)
            _write_csv_schema(stage / "original_method_scores.csv", [_flat_v2(r) for r in orig_rows], v2_score_cols)
            if cal_ed_rows:
                _write_csv_schema(stage / "calibrated_revisions.csv", [_flat_v2(r) for r in cal_ed_rows], v2_score_cols)
            _write_csv_schema(stage / "capability_diagnostics.csv", diag_csv_rows, diag_csv_cols)
            _write_csv_schema(stage / "observations_summary.csv", observation_counts, obs_csv_cols)
            _write_csv_schema(stage / "observation_evidence.csv", observation_rows, [
                *source_cols, "in_original_summary", "unit", "root", "relation", "state", "report_ref", "research_refs",
            ])
            if comp_rows:
                _write_csv(
                    stage / "comparisons.csv",
                    [{**c, "compared_runs": ";".join(c["compared_runs"]), "compared_editions": ";".join(c["compared_editions"])} for c in comp_rows],
                )
            if cal_rows:
                _write_csv(stage / "r11_calibrations.csv", [{**c, "affected_aspects": ";".join(c["affected_aspects"])} for c in cal_rows])
            if inter_rater:
                _write_csv_schema(
                    stage / "inter_rater_summary.csv",
                    [_flat_ir_v2(ir) for ir in inter_rater],
                    ir_csv_cols,
                )
            (stage / "benchmark_summary.md").write_text(_render_method_md_v2(summary), encoding="utf-8")
            atomic_replace_dir(stage, out, marker_file="tabulate_summary.json", force=force, protected_paths=protected)
        return summary

    summary = {
        "schema": TABULATE_SCHEMA,
        "protocol": BENCHMARK_PROTOCOL,
        "counts": {
            "simulated_records": sum(r["simulation"] for r in all_rows),
            "unique_cases": len({r["case_id"] for r in all_rows}),
            "unique_original_runs": len({(r["case_id"], r["run_id"]) for r in orig_rows}),
            "original_judge_records": len(orig_rows),
            "calibrated_or_revised_records": len(cal_ed_rows),
            "comparisons": len(comp_rows),
            "r11_calibrations": len(cal_rows),
            "inter_rater_pairs": len(inter_rater),
        },
        "original_rows": orig_rows,
        "calibrated_rows": cal_ed_rows,
        "comparisons": comp_rows,
        "calibrations": cal_rows,
        "inter_rater_summary": inter_rater,
    }

    def _flat(r: Dict[str, Any]) -> Dict[str, Any]:
        row = {
            k: r[k]
            for k in (
                "case_id",
                "run_id",
                "method_alias",
                "cross_case_method_key",
                "edition_id",
                "basis_version",
                "basis_file_sha256", "materials_sha256", "review_batch", "simulation", "handoff_integrity_verified",
                "rubric_version",
                "judge_id",
                "record_kind",
                "parent_edition_id",
                "independence_mode",
                "independence_status",
                "order_independently_verified",
                "trace_observability",
                "l2_audit_status",
                "rated_capability_count",
                "u_count",
                "na_count",
                "human_involvement",
                "iteration_testable",
                "resource_visibility",
            )
        }
        for asp in REQUIRED_ASPECTS:
            row[f"{asp}_status"] = r["aspects"][asp]["status"]
            row[f"{asp}_score"] = r["aspects"][asp]["score"] if r["aspects"][asp]["status"] == "rated" else ""
        row["descriptive_m1_m6_mean_non_ranking"] = r["descriptive_m1_m6_mean"] if r["descriptive_m1_m6_mean"] is not None else ""
        row["extensions_beyond_commission"] = "; ".join(r["extensions_beyond_commission"])
        row["l2_use_limitations"] = "; ".join(r["l2_use_limitations"])
        return row

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".tabulate-l3-", dir=str(out.parent)) as tmp:
        stage = Path(tmp) / "out"
        stage.mkdir(mode=0o700)
        write_json(stage / "tabulate_summary.json", summary)
        _write_csv(stage / "original_method_scores.csv", [_flat(r) for r in orig_rows])
        if cal_ed_rows:
            _write_csv(stage / "calibrated_revisions.csv", [_flat(r) for r in cal_ed_rows])
        if comp_rows:
            _write_csv(
                stage / "comparisons.csv",
                [{**c, "compared_runs": ";".join(c["compared_runs"]), "compared_editions": ";".join(c["compared_editions"])} for c in comp_rows],
            )
        if cal_rows:
            _write_csv(stage / "r11_calibrations.csv", [{**c, "affected_aspects": ";".join(c["affected_aspects"])} for c in cal_rows])
        if inter_rater:
            _write_csv(stage / "inter_rater_summary.csv", [{k: v for k, v in ir.items() if k != "per_aspect_diffs"} for ir in inter_rater])
        (stage / "benchmark_summary.md").write_text(_render_method_md(summary), encoding="utf-8")
        atomic_replace_dir(stage, out, marker_file="tabulate_summary.json", force=force, protected_paths=protected)
    return summary
