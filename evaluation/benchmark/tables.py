"""Tabulate verified editions without inferring scores or deciding winners."""

import tempfile
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..versions import CURRENT_PROTOCOL, RUBRIC_VERSION
from .io import (
    atomic_replace_dir,
    canonical_json_sha256,
    guard_output_dir,
    read_json,
    require,
    sha256_file,
    write_json,
)
from .review import ALLOWED_DIAGNOSTIC_STATES, CAPABILITY_DIAGNOSTIC_KEYS, VALID_SCORES
from .table_utils import (
    _fmt_pct,
    _linear_weighted_kappa_5pt,
    _mean,
    _r3,
    _ratio,
    _write_csv,
    compute_exploratory_bradley_terry,
)

TABULATE_SCHEMA = "lca-bench-tabulate/1"

_CAPABILITY_LABELS: Dict[str, str] = {
    "information_discovery_use": "信息发现与利用",
    "physical_modeling_linking": "物理建模与链接",
    "enterprise_multi_product": "企业多产品与边界",
    "verification_feedback": "验证反馈与纠偏",
    "epistemic_boundaries_claims": "认知边界与主张",
}

_PAIRWISE_LABELS: Dict[str, str] = {
    "run_a_better": "A 更优",
    "run_b_better": "B 更优",
    "substantially_equivalent": "实质相当",
    "mixed_strengths": "各有优势",
    "insufficient_evidence": "证据不足",
}

_R11_KIND_LABELS: Dict[str, str] = {
    "new_fact": "新查明事实",
    "shared_blind_spot": "共同盲区",
    "missed_evidence": "遗漏公开证据",
    "disputed_evidence": "待定证据分歧",
}


def _independent_original(row: Dict[str, Any]) -> bool:
    """Eligibility for descriptive summaries. Handoff records cannot prove isolation."""
    return (
        row.get("record_kind", "original") == "original"
        and not row.get("simulation")
        and row.get("independence_mode") != "same_context"
        and row.get("independence_status") != "same_context"
    )


def _fmt_score(ov: Dict[str, Any]) -> str:
    if ov["status"] == "rated":
        return str(int(ov["score"]))
    return str(ov["status"])


def compute_inter_rater_summary(judge_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep all pairs. Pool original pairs only within explicit method and rubric strata."""

    idx_of = {val: i for i, val in enumerate(VALID_SCORES)}
    groups = defaultdict(list)
    for row in judge_rows:
        if row.get("simulation") or "same_context" in (row.get("independence_mode"), row.get("independence_status")):
            continue
        require(
            "overall" in row
            and "aspects" not in row
            and row.get("protocol", CURRENT_PROTOCOL) == CURRENT_PROTOCOL
            and row.get("rubric_version", RUBRIC_VERSION) == RUBRIC_VERSION,
            f"expected an overall rating under {CURRENT_PROTOCOL} and {RUBRIC_VERSION}",
        )
        basis = str(row.get("materials_sha256") or row.get("basis_file_sha256") or "")
        if not basis:
            continue  # A matching version label alone does not identify the evidence.
        groups[
            (
                str(row["case_id"]),
                str(row["run_id"]),
                basis,
                str(row.get("rubric_version") or RUBRIC_VERSION),
                str(row.get("rubric_sha256") or ""),
                str(row.get("record_kind") or "original"),
            )
        ].append(row)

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
                    ia, ib = idx_of[int(oa["score"])], idx_of[int(ob["score"])]
                    step: Optional[int] = abs(ia - ib)
                    exact_m: Optional[bool] = step == 0
                    adj_m: Optional[bool] = step <= 1
                    miss_dis = False
                    oa_disp: Any = int(oa["score"])
                    ob_disp: Any = int(ob["score"])
                else:
                    step = None
                    exact_m = None
                    adj_m = None
                    miss_dis = oa["status"] != ob["status"]
                    oa_disp = int(oa["score"]) if oa["status"] == "rated" else oa["status"]
                    ob_disp = int(ob["score"]) if ob["status"] == "rated" else ob["status"]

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
            (idx_of[int(p["overall_judge_a"])], idx_of[int(p["overall_judge_b"])])
            for p in picked
            if p["overall_step_diff"] is not None
        ]
        kp = _linear_weighted_kappa_5pt(rated_pairs)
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


def _render_method_md(summary: Dict[str, Any]) -> str:
    """Science-first summary report: comparisons & R11 discoveries in body; 5-tier scores & ledgers in appendix."""
    cap_headers = " | ".join(_CAPABILITY_LABELS[c] for c in CAPABILITY_DIAGNOSTIC_KEYS)
    cap_sep = "|".join([":---:"] * len(CAPABILITY_DIAGNOSTIC_KEYS))
    cnt = summary["counts"]

    lines = [
        f"# Layer 3 科学研究比较与方法评价汇总（`{summary['protocol']}` · `{RUBRIC_VERSION}`）",
        "",
        "> **阅读说明**：正文呈现跨方法科学比较结论、R11 信息池化查明的科学事实与共同盲区，以及各次执行的实际用途边界；五档科学完成程度（0–4）、五项能力定性诊断与工程核验统计置入附录。仅汇总通过独立 `bench verify` 的封存版次；程序不推导分数、不按挑错数评方法、不强行制造排名。",
        "",
        f"- **覆盖范围**：独立案例 `{cnt['unique_cases']}` 个 · 原评 Run `{cnt['unique_original_runs']}` 次（原评记录 `{cnt['original_judge_records']}` 条，修订/校准 `{cnt['calibrated_or_revised_records']}` 条） · 跨方法比较 `{cnt['comparisons']}` 项 · 配对比较 `{cnt['pairwise_outcomes']}` 对 · R11 科学发现/共同盲区 `{cnt['r11_discoveries']}` 条",
        "",
        "## 一、跨方法科学比较结论（保留非强制结果，不强行排名）",
        "",
    ]

    if summary["comparisons"]:
        lines += ["| 案例 | 参与 Run | LLM 综合比较结论 | 可比性 | 科学结论摘要 | 报告定位 |", "|---|---|---|---|---|---|"]
        for c in summary["comparisons"]:
            lines.append(
                f"| {c['case_id']} | {', '.join(c['compared_runs'])} | `{c['conclusion']}` | {c['comparability']} | "
                f"{c['conclusion_summary']} | {c['report_ref']} |"
            )
    else:
        lines.append("本次清单未包含跨方法比较裁决；程序绝不根据单案分数差自动生成胜负排名。")

    if summary["pairwise_outcomes"]:
        lines += [
            "",
            "### 同案例两两比较明细（允许胜、负、实质相当、各有优势、证据不足）",
            "",
            "| 案例 | 方法/Run A | 方法/Run B | 比较结果 | 实质科学依据 | 报告定位 |",
            "|---|---|---|---|---|---|",
        ]
        for pw in summary["pairwise_outcomes"]:
            lbl = _PAIRWISE_LABELS.get(pw["outcome"], pw["outcome"])
            lines.append(
                f"| {pw['case_id']} | {pw['method_a']} (`{pw['run_a']}`) | {pw['method_b']} (`{pw['run_b']}`) | "
                f"**{lbl}** (`{pw['outcome']}`) | {pw['summary']} | {pw['report_ref'] or '—'} |"
            )

    lines += [
        "",
        "## 二、R11 信息池化发现：新查明科学事实、共同盲区与遗漏证据",
        "",
        "> R11 的首要目的是汇聚多方法线索以查明更多真实科学事实、识别共同盲区与被遗漏的公开证据，不以挑错数量评价方法。",
        "",
    ]
    if summary["r11_discoveries"]:
        lines += ["| 案例 | 类型 | 科学事实 / 共同盲区说明 | 报告定位 |", "|---|---|---|---|"]
        for d in summary["r11_discoveries"]:
            klbl = _R11_KIND_LABELS.get(d["kind"], d["kind"])
            lines.append(f"| {d['case_id']} | {klbl} | {d['summary']} | {d['report_ref'] or '—'} |")
    else:
        lines.append("本次清单暂未登记跨方法 R11 科学发现或共同盲区记录。")

    if summary["calibrations"]:
        lines += [
            "",
            "### R11 同期证人核实与修订留痕",
            "",
            "| 案例 | 原版次 | 修订版次 | 证人来源 | 截点前可达 | 核实依据与说明 |",
            "|---|---|---|---|---|---|",
        ]
        for cal in summary["calibrations"]:
            lines.append(
                f"| {cal['case_id']} | `{cal['original_edition_id']}` | `{cal['revised_edition_id'] or '—'}` | "
                f"`{cal['witness_source']}` | {cal['available_in_original_boundary']} | {cal['rationale']} |"
            )

    lines += [
        "",
        "## 三、各次执行的已知用途边界（来自已核验 L2 底账）",
        "",
        "| 案例 | Run | 方法标识 | 已知用途限制与边界说明 |",
        "|---|---|---|---|",
    ]
    seen_lim = set()
    for r in summary["original_rows"]:
        k = (r["case_id"], r["run_id"])
        if k in seen_lim:
            continue
        seen_lim.add(k)
        lines.append(
            f"| {r['case_id']} | {r['run_id']} | {r['cross_case_method_key'] or r['method_alias'] or '—'} | "
            f"{'; '.join(r['l2_use_limitations']) or '—'} |"
        )

    lines += [
        "",
        "---",
        "",
        "## 附录 A：单方法五档科学完成程度（0–4）与五项能力定性画像（`original`）",
        "",
        f"| Case | Run | Edition | Judge | Mode / Independence | Obs | **完成档位 (0–4)** | Conf | {cap_headers} | 观察数 |",
        f"|---|---|---|---|---|---|---:|:---:|{cap_sep}|---:|",
    ]
    for r in summary["original_rows"]:
        ov = r["overall"]
        ind = ("[模拟] " if r["simulation"] else "") + f"{r['independence_mode']} ({r['independence_status']})"
        conf = str(ov.get("confidence") or "—") if ov["status"] == "rated" else "—"
        diag_cells = " | ".join(str(r["capability_diagnostics"][c]["state"]) for c in CAPABILITY_DIAGNOSTIC_KEYS)
        lines.append(
            f"| {r['case_id']} | {r['run_id']} | {r['edition_id']} | {r['judge_id']} | {ind} | {r['trace_observability']} | "
            f"**{_fmt_score(ov)}** | {conf} | {diag_cells} | {r['observations_count']} |"
        )

    if summary["calibrated_rows"]:
        lines += [
            "",
            "### 修订与 R11 校准版次（与原评隔离，不重复计数）",
            "",
            f"| Case | Run | Edition | Kind | Basis | Judge | Independence | **完成档位 (0–4)** | {cap_headers} |",
            f"|---|---|---|---|---|---|---|---:|{cap_sep}|",
        ]
        for r in summary["calibrated_rows"]:
            ov = r["overall"]
            kind = ("[模拟] " if r["simulation"] else "") + r["record_kind"]
            diag_cells = " | ".join(str(r["capability_diagnostics"][c]["state"]) for c in CAPABILITY_DIAGNOSTIC_KEYS)
            lines.append(
                f"| {r['case_id']} | {r['run_id']} | {r['edition_id']} | {kind} | {r['basis_version']} | "
                f"{r['judge_id']} | {r['independence_status']} | **{_fmt_score(ov)}** | {diag_cells} |"
            )

    lines += [
        "",
        "## 附录 B：原评观察计数与多评审者五档一致性",
        "",
        f"汇总 {cnt['summarized_original_judgments']} 份声明独立的非模拟原评。"
        "每条观察按评审意见计，同一 Run 内相同根因代号仅去重标识，请回查 `observation_evidence.csv`，勿将计数当作独立事件率。",
        "",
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
        lines.append("没有符合原评汇总口径的观察记录（模拟、同会话与修订版保留在明细 CSV 中）。")

    run_ir = [ir for ir in summary["inter_rater_summary"] if ir.get("level") == "run_pair"]
    cross_ir = [ir for ir in summary["inter_rater_summary"] if ir.get("level") == "cross_case"]
    if run_ir or cross_ir:
        lines += [
            "",
            "### 多评审者一致性统计（单 Run 仅记五档差，跨独立案例汇总五档线性加权 κ）",
            "",
        ]
        if run_ir:
            lines += [
                "| Case | Run | Method | Basis | Judges | Judge A | Judge B | 五档差 | Exact | Adjacent (±1) | Missing Disagreement | 5 项诊断精确 | 跨案纳入 |",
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
                "| Method | Judges | Rubric | n_cases | n_rated | Exact Rate | Adjacent Rate | Missing Dis. | Avg Diag Exact/5 | Weighted κ (5pt) | Caveat | 混淆/分歧摘要 |",
                "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
            ]
            for ir in cross_ir:
                lines.append(
                    f"| {ir['cross_case_method_key']} | {ir['judge_a']} vs {ir['judge_b']} | `{ir['rubric_version']}` | {ir['n_cases']} | {ir['n_rated_pairs']} | "
                    f"{_fmt_pct(ir['exact_match'])} | {_fmt_pct(ir['adjacent_match'])} | {ir['missing_disagreement']} | "
                    f"{ir['diagnostic_exact_ratio']} | {ir['weighted_kappa'] if ir['weighted_kappa'] is not None else '—'} | "
                    f"{ir['kappa_caveat']} | {ir['disagreement_summary']} |"
                )

    bt = summary.get("exploratory_bradley_terry")
    if bt is not None:
        lines += [
            "",
            "## 附录 C：可选探索统计（Bradley-Terry，不作为核心结论）",
            "",
            f"> **警示（`exploratory_only: true`）**：本节仅在显式指定 `--exploratory-bt` 时输出。仅使用决定性胜负配对（忽略实质相当、各有优势与证据不足），当前独立案例数 `{bt['n_cases']}`、决定性配对 `{bt['n_decisive_pairs']}/{bt['n_total_pairs']}`，提示 `{bt['caveat']}`。**绝不作为小样本研究的核心结论或强制排名依据。**",
            "",
        ]
        if bt["status"] == "estimated_exploratory" and bt["methods"]:
            lines += ["| Method | Decisive Wins | Decisive Losses | Exploratory Strength | Log-Strength |", "|---|---:|---:|---:|---:|"]
            for m in bt["methods"]:
                lines.append(
                    f"| {m['method']} | {m['decisive_wins']} | {m['decisive_losses']} | {m['strength']} | {m['log_strength']} |"
                )
        else:
            lines.append(f"当前决定性胜负图不可唯一估计（`status={bt['status']}`, `reason={bt['reason']}`）；不伪造排序分数。")
    return "\n".join(lines) + "\n"


def _render_benchmark_html(summary: Dict[str, Any]) -> str:
    """Self-contained offline publication-grade HTML report: science body first, 5-tier scores & ledgers in appendix."""

    def _tbl(headers: List[str], rows: List[List[str]], *, num_cols: Tuple[int, ...] = ()) -> str:
        if not rows:
            return '<p class="muted">本节暂无记录。</p>'
        ths = "".join(f'<th class="{"num" if i in num_cols else ""}">{escape(h)}</th>' for i, h in enumerate(headers))
        trs = []
        for r in rows:
            tds = "".join(f'<td class="{"num" if i in num_cols else ""}">{cell}</td>' for i, cell in enumerate(r))
            trs.append(f"<tr>{tds}</tr>")
        return f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>"

    def _pill(code: str, label: str) -> str:
        cls = "neutral"
        if code in ("solid", "run_a_better", "run_b_better", "method_a_clear_advantage", "method_b_clear_advantage", "new_fact"):
            cls = "teal"
        elif code in ("bounded_gap", "substantially_equivalent", "comparable", "mixed_strengths", "mixed_no_unified_ranking", "missed_evidence"):
            cls = "amber"
        elif code in ("decisive_flaw", "shared_blind_spot"):
            cls = "red"
        return f'<span class="pill {cls}">{escape(label)}</span>'

    cnt = summary["counts"]
    comp_html = _tbl(
        ["案例", "参与 Run", "比较结论", "可比性", "科学结论摘要", "定位"],
        [
            [
                escape(c["case_id"]),
                escape(", ".join(c["compared_runs"])),
                _pill(c["conclusion"], c["conclusion"]),
                escape(c["comparability"]),
                escape(c["conclusion_summary"]),
                f'<span class="mono">{escape(c["report_ref"])}</span>',
            ]
            for c in summary["comparisons"]
        ],
    )
    pw_html = ""
    if summary["pairwise_outcomes"]:
        pw_html = "<h3>同案例两两比较明细（不强行排名）</h3>" + _tbl(
            ["案例", "方法 A", "方法 B", "结果", "实质科学依据", "定位"],
            [
                [
                    escape(pw["case_id"]),
                    f'{escape(pw["method_a"])} <span class="mono muted">({escape(pw["run_a"])})</span>',
                    f'{escape(pw["method_b"])} <span class="mono muted">({escape(pw["run_b"])})</span>',
                    _pill(pw["outcome"], _PAIRWISE_LABELS.get(pw["outcome"], pw["outcome"])),
                    escape(pw["summary"]),
                    f'<span class="mono">{escape(pw["report_ref"] or "—")}</span>',
                ]
                for pw in summary["pairwise_outcomes"]
            ],
        )

    r11_html = _tbl(
        ["案例", "类型", "新查明科学事实 / 共同盲区", "定位"],
        [
            [
                escape(d["case_id"]),
                _pill(d["kind"], _R11_KIND_LABELS.get(d["kind"], d["kind"])),
                escape(d["summary"]),
                f'<span class="mono">{escape(d["report_ref"] or "—")}</span>',
            ]
            for d in summary["r11_discoveries"]
        ],
    )

    lim_rows = []
    seen_lim = set()
    for r in summary["original_rows"]:
        k = (r["case_id"], r["run_id"])
        if k in seen_lim:
            continue
        seen_lim.add(k)
        lim_rows.append([
            escape(r["case_id"]),
            f'<span class="mono">{escape(r["run_id"])}</span>',
            escape(r["cross_case_method_key"] or r["method_alias"] or "—"),
            escape("; ".join(r["l2_use_limitations"]) or "—"),
        ])
    lim_html = _tbl(["案例", "Run", "方法标识", "L2 已核实用途限制"], lim_rows)

    score_rows = []
    for r in summary["original_rows"]:
        ov = r["overall"]
        ind = ("[模拟] " if r["simulation"] else "") + f"{r['independence_mode']} ({r['independence_status']})"
        conf = str(ov.get("confidence") or "—") if ov["status"] == "rated" else "—"
        score_rows.append([
            escape(r["case_id"]),
            f'<span class="mono">{escape(r["run_id"])}</span>',
            f'<span class="mono">{escape(r["edition_id"])}</span>',
            escape(r["judge_id"]),
            escape(ind),
            f'<strong>{escape(_fmt_score(ov))}</strong>',
            escape(conf),
            *(_pill(r["capability_diagnostics"][c]["state"], r["capability_diagnostics"][c]["state"]) for c in CAPABILITY_DIAGNOSTIC_KEYS),
        ])
    score_html = _tbl(
        ["案例", "Run", "版次", "Judge", "独立性", "五档完成度", "置信度", *(_CAPABILITY_LABELS[c] for c in CAPABILITY_DIAGNOSTIC_KEYS)],
        score_rows,
        num_cols=(5,),
    )

    cal_section = ""
    if summary["calibrated_rows"]:
        cal_section = "<h3>修订与 R11 校准版次（与原评隔离）</h3>" + _tbl(
            ["案例", "Run", "版次", "类型", "Judge", "五档完成度", *(_CAPABILITY_LABELS[c] for c in CAPABILITY_DIAGNOSTIC_KEYS)],
            [
                [
                    escape(r["case_id"]),
                    f'<span class="mono">{escape(r["run_id"])}</span>',
                    f'<span class="mono">{escape(r["edition_id"])}</span>',
                    escape(r["record_kind"]),
                    escape(r["judge_id"]),
                    f'<strong>{escape(_fmt_score(r["overall"]))}</strong>',
                    *(_pill(r["capability_diagnostics"][c]["state"], r["capability_diagnostics"][c]["state"]) for c in CAPABILITY_DIAGNOSTIC_KEYS),
                ]
                for r in summary["calibrated_rows"]
            ],
            num_cols=(5,),
        )

    obs_html = _tbl(
        ["关系类型", "状态", "观察计数", "涉及 Run 数", "去重根因数"],
        [
            [
                f'<span class="mono">{escape(oc["relation"])}</span>',
                f'<span class="mono">{escape(oc["state"])}</span>',
                str(oc["observation_count"]),
                str(oc["unique_run_count"]),
                str(oc["unique_root_count"]),
            ]
            for oc in summary["observation_counts"]
        ],
        num_cols=(2, 3, 4),
    )

    ir_html = ""
    if summary["inter_rater_summary"]:
        ir_html = "<h3>多评审者五档一致性</h3>" + _tbl(
            ["层级", "案例", "方法", "Judges", "Judge A / B", "精确一致", "相邻 (±1)", "五档加权 κ", "说明"],
            [
                [
                    escape(str(ir["level"])),
                    escape(str(ir["case_id"])),
                    escape(str(ir.get("cross_case_method_key") or "—")),
                    escape(f"{ir['judge_a']} vs {ir['judge_b']}"),
                    escape(f"{ir['overall_judge_a']} / {ir['overall_judge_b']}" if ir["level"] == "run_pair" else f"n={ir['n_cases']}"),
                    escape(str(ir["exact_match"]) if ir["level"] == "run_pair" else _fmt_pct(ir["exact_match"])),
                    escape(str(ir["adjacent_match"]) if ir["level"] == "run_pair" else _fmt_pct(ir["adjacent_match"])),
                    escape(str(ir["weighted_kappa"]) if ir["weighted_kappa"] is not None else "—"),
                    escape(str(ir["kappa_caveat"])),
                ]
                for ir in summary["inter_rater_summary"]
            ],
        )

    bt_html = ""
    bt = summary.get("exploratory_bradley_terry")
    if bt is not None:
        bt_body = (
            _tbl(
                ["方法", "决定性胜场", "决定性负场", "探索强度", "Log-Strength"],
                [[escape(m["method"]), str(m["decisive_wins"]), str(m["decisive_losses"]), str(m["strength"]), str(m["log_strength"])] for m in bt["methods"]],
                num_cols=(1, 2, 3, 4),
            )
            if bt["status"] == "estimated_exploratory" and bt["methods"]
            else f'<p class="muted">当前决定性胜负图不可唯一估计（{escape(bt["status"])}: {escape(bt["reason"])}）。</p>'
        )
        bt_html = f"""
        <section class="sheet">
          <h2>附录 C · 可选探索统计（Bradley-Terry）</h2>
          <div class="callout warn">仅供探索（<code>exploratory_only: true</code>）：仅使用决定性胜负对（案例数 {bt['n_cases']}，决定性配对 {bt['n_decisive_pairs']}/{bt['n_total_pairs']}，提示：<code>{escape(bt['caveat'])}</code>），<strong>不作为当前研究核心结论或强制排名</strong>。</div>
          {bt_body}
        </section>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Layer 3 科学研究比较与方法评价报告</title>
<style>
:root {{ --bg:#F9F9F6; --paper:#FFFFFF; --ink:#1F2421; --muted:#52605A; --line:#DCE2DF; --teal:#00726B; --teal-bg:#E8F4F2; --amber:#9A5B13; --amber-bg:#FEF5E7; --red:#A63626; --red-bg:#FDECE9; --unk:#4A5550; --unk-bg:#ECEFED; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif; line-height:1.7; font-size:15px; }}
main {{ max-width:1120px; margin:28px auto 64px; padding:0 20px; }}
header.hero {{ background:var(--paper); border:1px solid var(--line); border-top:4px solid var(--teal); padding:26px 32px; margin-bottom:22px; }}
h1 {{ margin:0 0 8px; font-family:"Songti SC","Noto Serif SC",Georgia,serif; font-size:24px; font-weight:700; color:var(--ink); }}
h2 {{ margin:0 0 14px; font-family:"Songti SC","Noto Serif SC",Georgia,serif; font-size:18px; color:var(--ink); padding-bottom:6px; border-bottom:1.5px solid var(--ink); }}
h3 {{ margin:18px 0 8px; font-size:15px; color:var(--teal); }}
.sheet {{ background:var(--paper); border:1px solid var(--line); padding:24px 30px; margin-bottom:20px; overflow-x:auto; }}
.kpi-row {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-top:14px; }}
.kpi {{ border-top:2px solid var(--teal); padding:8px 2px 2px; }}
.kpi .k {{ font-size:12px; color:var(--muted); }}
.kpi .v {{ font-size:22px; font-weight:700; font-variant-numeric:tabular-nums; }}
.callout {{ border-left:3.5px solid var(--teal); background:var(--teal-bg); padding:11px 15px; margin:12px 0; font-size:13.5px; }}
.callout.warn {{ border-left-color:var(--amber); background:var(--amber-bg); color:var(--amber); }}
.appendix-banner {{ margin:34px 0 16px; padding:10px 16px; border-top:2px solid var(--ink); border-bottom:1px solid var(--line); font-family:"Songti SC","Noto Serif SC",Georgia,serif; font-size:16px; font-weight:700; letter-spacing:0.5px; color:var(--muted); }}
table {{ width:100%; border-collapse:collapse; margin:10px 0 14px; font-size:13px; border-top:1.5px solid var(--ink); border-bottom:1.5px solid var(--ink); }}
th, td {{ padding:8px 10px; text-align:left; vertical-align:top; border-bottom:1px solid var(--line); }}
th {{ font-weight:600; color:var(--ink); border-bottom:1px solid var(--ink); background:#FAFBFA; }}
td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
.pill {{ display:inline-block; padding:1px 8px; border-radius:999px; font-size:12px; font-weight:600; white-space:nowrap; }}
.pill.teal {{ background:var(--teal-bg); color:var(--teal); }}
.pill.amber {{ background:var(--amber-bg); color:var(--amber); }}
.pill.red {{ background:var(--red-bg); color:var(--red); }}
.pill.neutral {{ background:var(--unk-bg); color:var(--unk); }}
.muted {{ color:var(--muted); font-size:13px; }}
.mono {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:12px; }}
details summary {{ cursor:pointer; font-weight:600; color:var(--teal); margin-bottom:8px; }}
@media print {{ body {{ background:#fff; }} .sheet, header.hero {{ border:none; padding:12px 0; }} }}
</style>
</head>
<body>
<main>
  <header class="hero">
    <h1>Layer 3 科学研究比较与方法评价汇总</h1>
    <p class="muted">协议 <span class="mono">{escape(summary['protocol'])}</span> · 量表 <span class="mono">{escape(RUBRIC_VERSION)}</span>（五档科学完成程度 0–4 与五项非数值能力诊断）</p>
    <div class="callout"><strong>阅读原则：</strong>正文展示跨方法科学比较结论、R11 信息池化查明的科学事实与共同盲区，以及各次执行的实际用途边界；五档评分、五项能力定性矩阵与工程统计记录置于文末附录。程序不推导分数、不按挑错数评方法、不强行制造排名。</div>
    <div class="kpi-row">
      <div class="kpi"><div class="k">独立案例</div><div class="v">{cnt['unique_cases']}</div></div>
      <div class="kpi"><div class="k">原评 Run</div><div class="v">{cnt['unique_original_runs']}</div></div>
      <div class="kpi"><div class="k">跨方法比较</div><div class="v">{cnt['comparisons']}</div></div>
      <div class="kpi"><div class="k">两两配对记录</div><div class="v">{cnt['pairwise_outcomes']}</div></div>
      <div class="kpi"><div class="k">R11 事实与盲区</div><div class="v">{cnt['r11_discoveries']}</div></div>
    </div>
  </header>

  <section class="sheet">
    <h2>一、跨方法科学比较结论</h2>
    {comp_html}
    {pw_html}
  </section>

  <section class="sheet">
    <h2>二、R11 信息池化发现：科学事实、共同盲区与遗漏证据</h2>
    <p class="muted">R11 首先用于查明更多真实科学事实、识别多方法的共同盲区与遗漏公开证据，绝不以挑错数量评价方法。</p>
    {r11_html}
  </section>

  <section class="sheet">
    <h2>三、各次执行的已知用途边界</h2>
    {lim_html}
  </section>

  <div class="appendix-banner">附录 · 五档科学完成程度评分、能力定性矩阵与工程核验记录</div>

  <section class="sheet">
    <h2>附录 A · 单方法五档评分（0–4）与五项能力定性诊断</h2>
    {score_html}
    {cal_section}
  </section>

  <section class="sheet">
    <h2>附录 B · 原评观察计数与多评审者五档一致性</h2>
    <details open>
      <summary>展开 / 收起观察计数与一致性明细</summary>
      {obs_html}
      {ir_html}
    </details>
  </section>
  {bt_html}
</main>
</body>
</html>
"""


def _rating_fields(sdoc, manifest_sha, lock):
    ov_rt = next(rt for rt in (sdoc.get("ratings") or []) if rt["aspect"] == "overall")
    overall_obj = dict(ov_rt)
    if overall_obj.get("status") == "rated" and overall_obj.get("score") is not None:
        overall_obj["score"] = int(overall_obj["score"])
        overall_obj["anchor"] = overall_obj["score"]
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
    return {
        "overall": overall_obj,
        "manifest_sha256": manifest_sha,
        "research_file": lock["research_file"],
        "capability_diagnostics": diag_map,
        "observations_count": len(obs_list),
        "observations": obs_list,
    }


def _summarize(all_rows):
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
    return {
        "summarized_original_judgments": len(obs_src),
        "total_observations": sum(oc["observation_count"] for oc in observation_counts),
        "all_observation_rows": sum(r["observations_count"] for r in all_rows),
    }, {
        "capability_diagnostic_counts": cap_diag_counts,
        "observation_counts": observation_counts,
    }


def _write_tables(stage, summary, all_rows):
    orig_rows, cal_ed_rows = summary["original_rows"], summary["calibrated_rows"]
    observation_counts, inter_rater = summary["observation_counts"], summary["inter_rater_summary"]
    score_cols = [
        "case_id", "run_id", "method_alias", "cross_case_method_key",
        "edition_id", "basis_version", "basis_file_sha256", "materials_sha256",
        "review_batch", "simulation", "handoff_integrity_verified",
        "rubric_version", "rubric_sha256", "judge_id", "record_kind",
        "parent_edition_id", "independence_mode", "independence_status",
        "order_independently_verified", "trace_observability", "l2_evaluator_version", "l2_audit_status",
        "human_involvement", "resource_visibility",
        "overall_status", "overall_status_basis", "overall_score", "overall_confidence",
        "manifest_sha256", "basis_ref", "report_ref", "decisive_evidence", "counter_evidence",
        *(f"diag_{cap}" for cap in CAPABILITY_DIAGNOSTIC_KEYS),
        "observations_count", "extensions_beyond_commission", "l2_use_limitations",
    ]

    def _flat(r: Dict[str, Any]) -> Dict[str, Any]:
        ov = r["overall"]
        row = {k: r[k] for k in score_cols if k in r}
        row["overall_status"] = ov["status"]
        row["overall_status_basis"] = ov.get("status_basis", "")
        row["basis_ref"], row["report_ref"] = ov["basis_ref"], ov["report_ref"]
        for key in ("decisive_evidence", "counter_evidence"):
            row[key] = ";".join(f"{r['research_file']}#{fid}" for fid in ov[key])
        row["overall_score"] = int(ov["score"]) if ov["status"] == "rated" else ""
        row["overall_confidence"] = ov["confidence"] if ov["status"] == "rated" else ""
        for cap in CAPABILITY_DIAGNOSTIC_KEYS:
            row[f"diag_{cap}"] = r["capability_diagnostics"][cap]["state"]
        row["observations_count"] = r["observations_count"]
        row["extensions_beyond_commission"] = "; ".join(r["extensions_beyond_commission"])
        row["l2_use_limitations"] = "; ".join(r["l2_use_limitations"])
        return row

    source_cols = [
        "case_id", "run_id", "edition_id", "record_kind", "judge_id", "cross_case_method_key",
        "manifest_sha256", "basis_version", "simulation", "independence_status",
    ]

    def _source(r):
        return {**{k: r[k] for k in source_cols}, "in_original_summary": _independent_original(r)}

    observation_rows = [
        {
            **_source(r),
            **{k: obs[k] for k in ("unit", "root", "relation", "state")},
            "report_ref": obs["ref"],
            "research_refs": ";".join(f"{r['research_file']}#{fid}" for fid in obs["findings"]),
        }
        for r in all_rows
        for obs in r["observations"]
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

    def _flat_ir(ir: Dict[str, Any]) -> Dict[str, Any]:
        is_cross = ir.get("level") == "cross_case"
        skip = _run_only_ir if is_cross else _cross_only_ir
        return {k: ir.get(k) for k in ir_csv_cols if k not in skip}

    _write_csv(stage / "original_method_scores.csv", [_flat(r) for r in orig_rows], score_cols)
    if cal_ed_rows:
        _write_csv(stage / "calibrated_revisions.csv", [_flat(r) for r in cal_ed_rows], score_cols)
    _write_csv(stage / "capability_diagnostics.csv", diag_csv_rows, diag_csv_cols)
    _write_csv(stage / "observations_summary.csv", observation_counts, obs_csv_cols)
    _write_csv(stage / "observation_evidence.csv", observation_rows, [
        *source_cols, "in_original_summary", "unit", "root", "relation", "state", "report_ref", "research_refs",
    ])
    if summary["pairwise_outcomes"]:
        _write_csv(
            stage / "pairwise_outcomes.csv",
            summary["pairwise_outcomes"],
            ["case_id", "run_a", "run_b", "method_a", "method_b", "outcome", "summary", "report_ref"],
        )
    if inter_rater:
        _write_csv(
            stage / "inter_rater_summary.csv",
            [_flat_ir(ir) for ir in inter_rater],
            ir_csv_cols,
        )
    return _render_method_md(summary), _render_benchmark_html(summary)


def tabulate_method_evaluations(
    manifest_doc: Dict[str, Any],
    *,
    out_dir: Path,
    base_dir: Optional[Path] = None,
    force: bool = False,
    exploratory_bt: bool = False,
) -> Dict[str, Any]:
    """Independently verify every listed sealed edition & comparison before safely exporting Layer 3 reports and tables."""
    from .review import _discover_scores_files, verify_comparison_bundle, verify_method_bundle

    require(isinstance(manifest_doc, dict), "tabulate manifest must be a JSON object")
    require("records" not in manifest_doc, "tabulate accepts sealed editions only, not raw records")
    require(manifest_doc.get("protocol", CURRENT_PROTOCOL) == CURRENT_PROTOCOL, f"unsupported protocol, expected {CURRENT_PROTOCOL}")
    require(manifest_doc.get("rubric_version", RUBRIC_VERSION) == RUBRIC_VERSION, f"expected {RUBRIC_VERSION}")

    editions = manifest_doc.get("editions")
    require(isinstance(editions, list) and len(editions) > 0, "tabulate requires non-empty 'editions' list")
    comps_spec = manifest_doc.get("comparisons") or []
    require(isinstance(comps_spec, list), "'comparisons' must be a list")

    root = Path(base_dir) if base_dir is not None else Path.cwd()
    protected: List[Path] = []
    edition_paths: List[Tuple[Dict[str, Any], Path]] = []
    for idx, item in enumerate(editions):
        it = {"path": item} if isinstance(item, str) else item
        require(isinstance(it, dict) and "ex_ante_path" not in it and "ex_post_path" not in it, f"expected a sealed edition at editions[{idx}]")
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

    out = guard_output_dir(Path(out_dir), marker_file="tabulate_summary.json", force=force, protected_paths=protected)

    verified_editions: List[Tuple[int, Dict[str, Any], Path, Dict[str, Any], Dict[str, Any], str]] = []
    manifest_digests = set()
    method_by_run: Dict[Tuple[str, str], str] = {}
    for idx, (it, ep) in enumerate(edition_paths):
        ver = verify_method_bundle(ep)
        if not ver["ok"]:
            raise ValueError(f"editions[{idx}] failed independent verification: {'; '.join(ver['errors'][:5])}")
        man = read_json(ep / "manifest.json")
        digest = sha256_file(ep / "manifest.json")
        require(not it.get("manifest_sha256") or it["manifest_sha256"] == digest, f"editions[{idx}] manifest mismatch")
        manifest_digests.add(digest)
        mkey = str(it.get("cross_case_method_key") or man.get("method_alias") or man["run_id"]).strip()
        method_by_run[(str(man["case_id"]), str(man["run_id"]))] = mkey
        verified_editions.append((idx, it, ep, ver, man, digest))

    all_rows, seen_keys = [], set()
    standalone_calibrations = {}
    for idx, it, ep, ver, man, manifest_sha in verified_editions:
        lock = read_json(ep / "evidence" / "basis.lock.json")
        basis_sha = str(lock["basis_sha256"])
        l2_ov = read_json(ep / "view/l2_overview.json") if (ep / "view/l2_overview.json").is_file() else {}
        l2_st = (l2_ov.get("l2_audit_status") or {}).get("status") or ""
        l2_ver = (l2_ov.get("l2_report_integrity") or {}).get("evaluator_version") or ""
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
            dkey = (str(man["case_id"]), str(man["run_id"]), basis_sha, jid, rkind)
            require(dkey not in seen_keys, f"duplicate rating key (same run/basis/judge/kind): {dkey}")
            seen_keys.add(dkey)
            autonomy = sdoc.get("autonomy_and_efficiency") or {}
            jmeta = judge_meta_by_id[jid]
            materials = {k: lock[k] for k in ("basis_sha256", "research_sha256", "view_manifest_sha256", "research_files")}
            materials_sha = canonical_json_sha256(dict(materials, kind=rkind))
            row = {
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
                "rubric_version": man["rubric_version"],
                "rubric_sha256": man["rubric_sha256"],
                "judge_id": jid,
                "record_kind": rkind,
                "parent_edition_id": str(sdoc.get("parent_edition_id") or ""),
                "independence_mode": str(sdoc.get("independence_mode") or ""),
                "independence_status": str(jmeta.get("independence_status") or ver.get("independence_status") or "same_context"),
                "order_independently_verified": bool(jmeta.get("order_independently_verified", ver.get("order_independently_verified"))),
                "trace_observability": str(sdoc.get("trace_observability") or ""),
                "l2_evaluator_version": str(l2_ver or ""),
                "l2_audit_status": str(l2_st or ""),
                "l2_use_limitations": list(sdoc.get("l2_use_limitations") or []),
                "human_involvement": str(autonomy.get("human_involvement") or "not_reported"),
                "resource_visibility": str(autonomy.get("resource_visibility") or "not_reported"),
                "extensions_beyond_commission": list(autonomy.get("extensions_beyond_commission") or []),
            }
            row.update(_rating_fields(sdoc, manifest_sha, lock))
            all_rows.append(row)

    comp_rows, pairwise_rows, r11_discoveries, cal_rows = [], [], [], []
    for idx, cp in enumerate(comp_paths):
        cver = verify_comparison_bundle(cp, base_dir=root, require_seal=True)
        if not cver["ok"]:
            raise ValueError(f"comparisons[{idx}] failed verification: {'; '.join(cver['errors'][:5])}")
        require(set(cver["edition_digests"].values()) <= manifest_digests, f"comparisons[{idx}] references editions outside the tabulation manifest")
        cdoc = read_json(cp / "comparison.json")
        cid = str(cdoc.get("case_id") or "")
        comp_rows.append(
            {
                "case_id": cid,
                "compared_runs": [e["run_id"] for e in cver["verified_editions"]],
                "compared_editions": [e["edition_id"] for e in cver["verified_editions"]],
                "conclusion": str(cdoc["conclusion"]),
                "conclusion_summary": str(cdoc["conclusion_summary"]),
                "comparability": str(cdoc.get("comparability") or "documented_in_report"),
                "report_ref": str(cdoc.get("report_ref") or "comparison.md"),
            }
        )
        for pw in cdoc.get("pairwise_outcomes") or []:
            ra, rb = str(pw["run_a"]), str(pw["run_b"])
            pairwise_rows.append(
                {
                    "case_id": cid,
                    "run_a": ra,
                    "run_b": rb,
                    "method_a": method_by_run.get((cid, ra), ra),
                    "method_b": method_by_run.get((cid, rb), rb),
                    "outcome": str(pw["outcome"]),
                    "summary": str(pw["summary"]),
                    "report_ref": str(pw.get("report_ref") or ""),
                }
            )
        for disc in cdoc.get("r11_discoveries") or []:
            r11_discoveries.append(
                {
                    "case_id": cid,
                    "kind": str(disc.get("kind") or "new_fact"),
                    "summary": str(disc["summary"]),
                    "report_ref": str(disc.get("report_ref") or ""),
                }
            )
        for bs in cdoc.get("shared_blind_spots") or []:
            r11_discoveries.append(
                {
                    "case_id": cid,
                    "kind": "shared_blind_spot",
                    "summary": bs if isinstance(bs, str) else str(bs["summary"]),
                    "report_ref": "" if isinstance(bs, str) else str(bs.get("report_ref") or ""),
                }
            )
        for cal in cdoc.get("calibrations") or []:
            standalone_calibrations.pop((cid, cal.get("revised_edition_id")), None)
            cal_rows.append(dict(cal, case_id=cid))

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

    extra_counts, details = _summarize(all_rows)
    summary: Dict[str, Any] = {
        "schema": TABULATE_SCHEMA,
        "protocol": CURRENT_PROTOCOL,
        "rubric_version": RUBRIC_VERSION,
        "counts": {
            "simulated_records": sum(r["simulation"] for r in all_rows),
            "unique_cases": len({r["case_id"] for r in all_rows}),
            "unique_original_runs": len({(r["case_id"], r["run_id"]) for r in orig_rows}),
            "original_judge_records": len(orig_rows),
            "calibrated_or_revised_records": len(cal_ed_rows),
            **extra_counts,
            "comparisons": len(comp_rows),
            "pairwise_outcomes": len(pairwise_rows),
            "r11_discoveries": len(r11_discoveries),
            "r11_calibrations": len(cal_rows),
        },
        "original_rows": orig_rows,
        "calibrated_rows": cal_ed_rows,
        **details,
        "comparisons": comp_rows,
        "pairwise_outcomes": pairwise_rows,
        "r11_discoveries": r11_discoveries,
        "calibrations": cal_rows,
        "inter_rater_summary": inter_rater,
    }
    summary["counts"].update({
        "inter_rater_pairs": sum(1 for ir in inter_rater if ir.get("level") == "run_pair"),
        "inter_rater_cross_case_groups": sum(1 for ir in inter_rater if ir.get("level") == "cross_case"),
    })
    if exploratory_bt:
        summary["exploratory_bradley_terry"] = compute_exploratory_bradley_terry(pairwise_rows)

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".tabulate-l3-", dir=str(out.parent)) as tmp:
        stage = Path(tmp) / "out"
        stage.mkdir(mode=0o700)
        write_json(stage / "tabulate_summary.json", summary)
        markdown, html_doc = _write_tables(stage, summary, all_rows)
        if comp_rows:
            _write_csv(
                stage / "comparisons.csv",
                [{**c, "compared_runs": ";".join(c["compared_runs"]), "compared_editions": ";".join(c["compared_editions"])} for c in comp_rows],
            )
        if cal_rows:
            _write_csv(stage / "r11_calibrations.csv", [{**c, "affected_aspects": ";".join(c["affected_aspects"])} for c in cal_rows])
        (stage / "benchmark_summary.md").write_text(markdown, encoding="utf-8")
        (stage / "benchmark_report.html").write_text(html_doc, encoding="utf-8")
        atomic_replace_dir(stage, out, marker_file="tabulate_summary.json", force=force, protected_paths=protected)
    return summary
