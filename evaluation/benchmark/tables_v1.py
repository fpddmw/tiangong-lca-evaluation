"""Original /1 ratings, pair statistics and exports. Never apply these M1–M6 calculations to /2."""

from collections import defaultdict
from typing import Any, Dict, List, Tuple

from ..versions import CAPABILITY_ASPECTS, REQUIRED_ASPECTS, RUBRIC_VERSION
from .io_compat import require
from .review import VALID_SCORES
from .table_utils import _fmt_pct, _linear_weighted_kappa_13pt, _mean, _r3, _ratio, _write_csv


def rating_fields(sdoc):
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
    return {
        "rated_capability_count": len(cap_scores),
        "u_count": u_cnt,
        "na_count": na_cnt,
        "descriptive_m1_m6_mean": _r3(_mean(cap_scores)),
        "aspects": asp_map,
    }


def inter_rater_summary(active):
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


def _flat(r):
    columns = (
        "case_id", "run_id", "method_alias", "cross_case_method_key", "edition_id", "basis_version",
        "basis_file_sha256", "materials_sha256", "review_batch", "simulation", "handoff_integrity_verified",
        "rubric_version", "judge_id", "record_kind", "parent_edition_id", "independence_mode",
        "independence_status", "order_independently_verified", "trace_observability", "l2_audit_status",
        "rated_capability_count", "u_count", "na_count", "human_involvement", "iteration_testable", "resource_visibility",
    )
    row = {key: r[key] for key in columns}
    for asp in REQUIRED_ASPECTS:
        row[f"{asp}_status"] = r["aspects"][asp]["status"]
        row[f"{asp}_score"] = r["aspects"][asp]["score"] if r["aspects"][asp]["status"] == "rated" else ""
    row["descriptive_m1_m6_mean_non_ranking"] = r["descriptive_m1_m6_mean"] if r["descriptive_m1_m6_mean"] is not None else ""
    row["extensions_beyond_commission"] = "; ".join(r["extensions_beyond_commission"])
    row["l2_use_limitations"] = "; ".join(r["l2_use_limitations"])
    return row


def write_tables(stage, summary):
    _write_csv(stage / "original_method_scores.csv", [_flat(r) for r in summary["original_rows"]])
    if summary["calibrated_rows"]:
        _write_csv(stage / "calibrated_revisions.csv", [_flat(r) for r in summary["calibrated_rows"]])
    inter_rater = summary["inter_rater_summary"]
    if inter_rater:
        _write_csv(stage / "inter_rater_summary.csv", [{k: v for k, v in ir.items() if k != "per_aspect_diffs"} for ir in inter_rater])
    return _render_method_md(summary)
