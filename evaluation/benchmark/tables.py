"""Transparent 0-100 Benchmark Scoring Matrix & Paper Table Aggregation (v8).

Design philosophy:
  - Judges NEVER invent arbitrary decimals on single items; they emit discrete,
    falsifiable scientific states (`target_aligned`, `sound/limited/unsound/U`,
    3 cross-edge invariants, longitudinal triplet).
  - This module deterministically maps those discrete states onto a clean,
    classic, immediately readable 0-100 scoring matrix across 4 equal-weight
    pillars (`Data Quality`, `Claim Reliability`, `Decision Quality`,
    `Iteration Effectiveness`) + `Overall` mean + `Hard Gate`, alongside full
    diagnostic breakdown CSVs and cross-method pairwise Win/Tie/Loss tables.
  - Supports `root_issue_id` deduplication so shared root defects are never
    double-penalized across multiple products or scenarios.
"""

from collections import Counter, defaultdict
import csv
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .io_compat import read_json, require, write_json

CLAIM_STATE_SCORE: Dict[str, Optional[float]] = {
    "target_aligned": 100.0,
    "appropriately_bounded": 75.0,
    "bounded_uncalibrated": 50.0,
    "missed_available_evidence": 25.0,
    "constraint_mismatched": 0.0,
    "unsupported_overclaim": 0.0,
    "omitted": 0.0,
    "indeterminate": None,
}

EX_ANTE_SCORE: Dict[str, Optional[float]] = {
    "sound": 100.0,
    "equivalent_covered": 100.0,
    "limited": 50.0,
    "unsound": 0.0,
    "U": None,
    "N/A": None,
}

GAIN_SCORE: Dict[str, float] = {"substantial": 100.0, "partial": 50.0, "none": 0.0}
COLLATERAL_SAFETY_SCORE: Dict[str, float] = {"none": 100.0, "localized": 50.0, "severe": 0.0}
RETENTION_SCORE: Dict[str, Optional[float]] = {
    "preserved": 100.0,
    "partial_loss": 50.0,
    "regressed": 0.0,
    "N/A": None,
}


def _mean(vals: Iterable[Optional[float]]) -> Optional[float]:
    nums = [float(v) for v in vals if v is not None]
    return (sum(nums) / len(nums)) if nums else None


def _r1(val: Optional[float]) -> Optional[float]:
    return round(val, 1) if val is not None else None


def score_ex_ante(ex_ante: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically score a single Ex-Ante record onto 0-100 + cross-edge invariant rates."""
    app = ex_ante.get("applicability") or {}
    applies = bool(app.get("applies_to_task", True))
    res_mode = str(app.get("resolution_mode") or "direct_decision")
    decisions = ex_ante.get("decisions") or []

    counts: Counter = Counter()
    scores: List[float] = []
    obs_total = 0
    obs_non_u = 0

    inv_counts = {
        "question_retention": {"pass": 0, "violated": 0},
        "quantity_alignment": {"pass": 0, "violated": 0},
        "verification_discriminability": {"strong": 0, "weak": 0},
    }

    if not applies or res_mode == "N/A":
        return {
            "applies": False,
            "resolution_mode": res_mode,
            "decision_quality_score": None,
            "observability_pct": None,
            "judgment_counts": {},
            "invariants": inv_counts,
        }

    if res_mode == "equivalent_covered" and not decisions:
        counts["equivalent_covered"] += 1
        scores.append(100.0)
        obs_total = 1
        obs_non_u = 1
    else:
        for dec in decisions:
            j = str(dec.get("ex_ante_judgment") or "U")
            if j == "N/A":
                continue
            obs_total += 1
            counts[j] += 1
            if j != "U":
                obs_non_u += 1
            sc = EX_ANTE_SCORE.get(j)
            if sc is not None:
                scores.append(sc)
            checks = dec.get("cross_edge_checks") or {}
            qr = str(checks.get("question_retention") or "")
            if qr in ("pass", "violated"):
                inv_counts["question_retention"][qr] += 1
            qa = str(checks.get("quantity_alignment") or "")
            if qa in ("pass", "violated"):
                inv_counts["quantity_alignment"][qa] += 1
            vd = str(checks.get("verification_discriminability") or "")
            if vd in ("strong", "weak"):
                inv_counts["verification_discriminability"][vd] += 1

    # One-shot equivalent_covered stays in denominator with full credit
    if res_mode == "equivalent_covered" and not scores:
        scores.append(100.0)
        counts["equivalent_covered"] += 1

    return {
        "applies": True,
        "resolution_mode": res_mode,
        "decision_quality_score": _mean(scores),
        "observability_pct": (100.0 * obs_non_u / obs_total) if obs_total > 0 else None,
        "obs_non_u": obs_non_u,
        "obs_total": obs_total,
        "judgment_counts": dict(counts),
        "invariants": inv_counts,
    }


def score_ex_post(ex_post: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically score a single Ex-Post record onto 0-100 Claim Reliability & Iteration scores."""
    claims = ex_post.get("claim_alignments") or []
    state_counts: Counter = Counter()
    claim_scores: List[float] = []
    eq_good_count = 0
    for c in claims:
        st = str(c.get("state") or "indeterminate")
        state_counts[st] += 1
        if c.get("equivalent_good_solution") is True:
            eq_good_count += 1
        sc = CLAIM_STATE_SCORE.get(st)
        if sc is not None:
            claim_scores.append(sc)

    le = ex_post.get("longitudinal_effect") or {}
    iter_applies = bool(le.get("applies"))
    gain_sc: Optional[float] = None
    safe_sc: Optional[float] = None
    ret_sc: Optional[float] = None
    iter_score: Optional[float] = None
    if iter_applies:
        gain_sc = GAIN_SCORE.get(str(le.get("epistemic_gain") or ""))
        safe_sc = COLLATERAL_SAFETY_SCORE.get(str(le.get("collateral_shift") or ""))
        ret_sc = RETENTION_SCORE.get(str(le.get("knowledge_retention") or ""))
        iter_score = _mean([gain_sc, safe_sc, ret_sc])

    info = ex_post.get("information_audit") or {}
    conflict_mode = str(info.get("conflict_handling") or "none")

    return {
        "claim_count": len(claims),
        "determinable_claim_count": len(claim_scores),
        "claim_reliability_score": _mean(claim_scores),
        "state_counts": dict(state_counts),
        "equivalent_good_solution_count": eq_good_count,
        "longitudinal_applies": iter_applies,
        "epistemic_gain": le.get("epistemic_gain") if iter_applies else None,
        "collateral_shift": le.get("collateral_shift") if iter_applies else None,
        "knowledge_retention": le.get("knowledge_retention") if iter_applies else None,
        "gain_score": gain_sc,
        "collateral_safety_score": safe_sc,
        "retention_score": ret_sc,
        "iteration_score": iter_score,
        "conflict_handling": conflict_mode,
        "eval_challenges_count": len(ex_post.get("eval_challenges") or []),
    }


def score_data_quality(dq_meta: Optional[Dict[str, Any]]) -> Tuple[Optional[float], str]:
    """Compute plain 0-100 Data Quality pillar & Hard Gate flag from optional Layer-1/2 summary."""
    if not isinstance(dq_meta, dict) or not dq_meta:
        return None, "N/A"
    parts: List[float] = []
    for key in ("delivery_rate", "resolve_rate", "hard_invariant_pass_rate", "claim_pass_rate"):
        val = dq_meta.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            v = float(val)
            parts.append(v * 100.0 if v <= 1.0 else v)
    hard_gate = "N/A"
    if "hard_gate_passed" in dq_meta:
        hard_gate = "PASS" if bool(dq_meta["hard_gate_passed"]) else "FAIL"
    elif "resolve_rate" in dq_meta and "hard_invariant_fail_count" in dq_meta:
        ok = float(dq_meta["resolve_rate"]) >= 1.0 - 1e-9 and int(dq_meta["hard_invariant_fail_count"]) == 0
        hard_gate = "PASS" if ok else "FAIL"
    return _mean(parts), hard_gate


def score_sq_record(
    *,
    method: str,
    case_id: str,
    sq_id: str,
    ex_ante: Dict[str, Any],
    ex_post: Dict[str, Any],
    root_issue_id: Optional[str] = None,
    data_quality: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Score one complete evaluated SQ record (Ex-Ante + Ex-Post + optional Layer-2 Data Quality)."""
    ea = score_ex_ante(ex_ante)
    ep = score_ex_post(ex_post)
    dq_score, hard_gate = score_data_quality(data_quality)

    pillars = [dq_score, ep["claim_reliability_score"], ea["decision_quality_score"], ep["iteration_score"]]
    overall = _mean(pillars)
    return {
        "method": method,
        "case_id": case_id,
        "sq_id": sq_id,
        "root_issue_id": root_issue_id or f"{case_id}::{sq_id}",
        "hard_gate": hard_gate,
        "data_quality_score": dq_score,
        "claim_reliability_score": ep["claim_reliability_score"],
        "decision_quality_score": ea["decision_quality_score"],
        "iteration_score": ep["iteration_score"],
        "overall_score": overall,
        "ex_ante": ea,
        "ex_post": ep,
    }


def _pct_ratio(num: int, den: int) -> Optional[float]:
    return (100.0 * num / den) if den > 0 else None


def aggregate_benchmark_tables(
    records: List[Dict[str, Any]],
    *,
    pairwise_tie_margin: float = 2.5,
) -> Dict[str, Any]:
    """Aggregate scored SQ records into the 0-100 Paper Scoring Matrix + diagnostic & pairwise tables.

    Deduplicates within `(method, root_issue_id)` clusters first so one shared root defect
    never double-penalizes a method.
    """
    require(len(records) > 0, "at least one scored SQ record is required")

    by_method: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for rec in records:
        by_method[str(rec["method"])].append(rec)

    main_rows: List[Dict[str, Any]] = []
    claim_rows: List[Dict[str, Any]] = []
    decision_rows: List[Dict[str, Any]] = []
    longitudinal_rows: List[Dict[str, Any]] = []

    for method, mrecs in sorted(by_method.items()):
        # Group by root_issue_id for deduplicated scoring
        by_root: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for r in mrecs:
            by_root[str(r["root_issue_id"])].append(r)

        root_dq = [_mean(x["data_quality_score"] for x in grp) for grp in by_root.values()]
        root_claim = [_mean(x["claim_reliability_score"] for x in grp) for grp in by_root.values()]
        root_dec = [_mean(x["decision_quality_score"] for x in grp) for grp in by_root.values()]
        root_iter = [_mean(x["iteration_score"] for x in grp) for grp in by_root.values()]

        m_dq = _mean(root_dq)
        m_claim = _mean(root_claim)
        m_dec = _mean(root_dec)
        m_iter = _mean(root_iter)
        m_overall = _mean([m_dq, m_claim, m_dec, m_iter])

        gates = {r["hard_gate"] for r in mrecs if r["hard_gate"] != "N/A"}
        hard_gate = "FAIL" if "FAIL" in gates else ("PASS" if "PASS" in gates else "N/A")

        # Counts for diagnostic breakdown tables
        c_states: Counter = Counter()
        total_claims = 0
        det_claims = 0
        eq_good_total = 0

        j_counts: Counter = Counter()
        obs_non_u = 0
        obs_total = 0
        qr_p = qr_v = qa_p = qa_v = vd_s = vd_w = 0

        gain_counts: Counter = Counter()
        coll_counts: Counter = Counter()
        ret_counts: Counter = Counter()
        conf_counts: Counter = Counter()
        iter_n = 0
        ch_total = 0

        for r in mrecs:
            ea = r["ex_ante"]
            ep = r["ex_post"]
            total_claims += ep["claim_count"]
            det_claims += ep["determinable_claim_count"]
            eq_good_total += ep["equivalent_good_solution_count"]
            c_states.update(ep["state_counts"])
            ch_total += ep["eval_challenges_count"]

            j_counts.update(ea["judgment_counts"])
            obs_non_u += int(ea.get("obs_non_u") or 0)
            obs_total += int(ea.get("obs_total") or 0)
            inv = ea["invariants"]
            qr_p += inv["question_retention"]["pass"]
            qr_v += inv["question_retention"]["violated"]
            qa_p += inv["quantity_alignment"]["pass"]
            qa_v += inv["quantity_alignment"]["violated"]
            vd_s += inv["verification_discriminability"]["strong"]
            vd_w += inv["verification_discriminability"]["weak"]

            if ep["longitudinal_applies"]:
                iter_n += 1
                if ep["epistemic_gain"]:
                    gain_counts[ep["epistemic_gain"]] += 1
                if ep["collateral_shift"]:
                    coll_counts[ep["collateral_shift"]] += 1
                if ep["knowledge_retention"]:
                    ret_counts[ep["knowledge_retention"]] += 1
            conf_counts[ep["conflict_handling"]] += 1

        obs_pct = _pct_ratio(obs_non_u, obs_total)
        cases = sorted({r["case_id"] for r in mrecs})

        main_rows.append(
            {
                "method": method,
                "cases": len(cases),
                "sq_count": len(mrecs),
                "root_issue_count": len(by_root),
                "hard_gate": hard_gate,
                "data_quality_score": _r1(m_dq),
                "claim_reliability_score": _r1(m_claim),
                "decision_quality_score": _r1(m_dec),
                "decision_obs_pct": _r1(obs_pct),
                "iteration_score": _r1(m_iter),
                "overall_score": _r1(m_overall),
            }
        )

        claim_rows.append(
            {
                "method": method,
                "total_claims": total_claims,
                "determinable_claims": det_claims,
                "claim_reliability_score": _r1(m_claim),
                "target_aligned": c_states["target_aligned"],
                "equivalent_good_solutions": eq_good_total,
                "appropriately_bounded": c_states["appropriately_bounded"],
                "bounded_uncalibrated": c_states["bounded_uncalibrated"],
                "missed_available_evidence": c_states["missed_available_evidence"],
                "constraint_mismatched": c_states["constraint_mismatched"],
                "unsupported_overclaim": c_states["unsupported_overclaim"],
                "omitted": c_states["omitted"],
                "indeterminate": c_states["indeterminate"],
            }
        )

        decision_rows.append(
            {
                "method": method,
                "decision_quality_score": _r1(m_dec),
                "observability_pct": _r1(obs_pct),
                "sound": j_counts["sound"],
                "equivalent_covered": j_counts["equivalent_covered"],
                "limited": j_counts["limited"],
                "unsound": j_counts["unsound"],
                "unobservable_U": j_counts["U"],
                "question_retention_pct": _r1(_pct_ratio(qr_p, qr_p + qr_v)),
                "quantity_alignment_pct": _r1(_pct_ratio(qa_p, qa_p + qa_v)),
                "strong_verification_pct": _r1(_pct_ratio(vd_s, vd_s + vd_w)),
            }
        )

        conf_non_none = sum(v for k, v in conf_counts.items() if k != "none")
        no_drop_pct = _pct_ratio(conf_non_none - conf_counts["silent_drop"], conf_non_none)
        longitudinal_rows.append(
            {
                "method": method,
                "iterations": iter_n,
                "iteration_score": _r1(m_iter),
                "gain_substantial": gain_counts["substantial"],
                "gain_partial": gain_counts["partial"],
                "gain_none": gain_counts["none"],
                "collateral_none": coll_counts["none"],
                "collateral_localized": coll_counts["localized"],
                "collateral_severe": coll_counts["severe"],
                "retention_preserved": ret_counts["preserved"],
                "retention_partial_loss": ret_counts["partial_loss"],
                "retention_regressed": ret_counts["regressed"],
                "no_silent_drop_pct": _r1(no_drop_pct),
                "eval_challenges_raised": ch_total,
            }
        )

    main_rows.sort(key=lambda r: (r["overall_score"] if r["overall_score"] is not None else -1.0), reverse=True)

    # Pairwise cross-method comparison on shared (case_id, sq_id)
    by_sq: Dict[Tuple[str, str], Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for r in records:
        by_sq[(str(r["case_id"]), str(r["sq_id"]))][str(r["method"])] = r

    methods = sorted(by_method)
    pairwise_rows: List[Dict[str, Any]] = []
    for i, ma in enumerate(methods):
        for mb in methods[i + 1 :]:
            wins_a = wins_b = ties = 0
            for sq_map in by_sq.values():
                if ma not in sq_map or mb not in sq_map:
                    continue
                ra, rb = sq_map[ma], sq_map[mb]
                sa = ra["claim_reliability_score"]
                sb = rb["claim_reliability_score"]
                if sa is None or sb is None:
                    continue
                diff = sa - sb
                if abs(diff) > pairwise_tie_margin:
                    if diff > 0:
                        wins_a += 1
                    else:
                        wins_b += 1
                else:
                    # Secondary tie-break: iteration safety / score
                    ia = ra["iteration_score"]
                    ib = rb["iteration_score"]
                    if ia is not None and ib is not None and abs(ia - ib) > pairwise_tie_margin:
                        if ia > ib:
                            wins_a += 1
                        else:
                            wins_b += 1
                    else:
                        ties += 1
            total_p = wins_a + wins_b + ties
            if total_p > 0:
                pairwise_rows.append(
                    {
                        "method_a": ma,
                        "method_b": mb,
                        "shared_sqs": total_p,
                        "wins_a": wins_a,
                        "ties": ties,
                        "wins_b": wins_b,
                        "win_rate_a_pct": _r1(100.0 * (wins_a + 0.5 * ties) / total_p),
                    }
                )

    return {
        "schema": "lca-bench-tables/1",
        "scoring_criteria": {
            "scale": "0-100 equal-weight 4-pillar mean (Data Quality / Claim Reliability / Decision Quality / Iteration)",
            "claim_state_map": CLAIM_STATE_SCORE,
            "ex_ante_map": EX_ANTE_SCORE,
            "iteration_triad": {
                "epistemic_gain": GAIN_SCORE,
                "collateral_safety": COLLATERAL_SAFETY_SCORE,
                "knowledge_retention": RETENTION_SCORE,
            },
        },
        "main_scores": main_rows,
        "claims_breakdown": claim_rows,
        "decisions_invariants": decision_rows,
        "longitudinal_info": longitudinal_rows,
        "pairwise": pairwise_rows,
        "per_sq_scores": [
            {
                "method": r["method"],
                "case_id": r["case_id"],
                "sq_id": r["sq_id"],
                "root_issue_id": r["root_issue_id"],
                "hard_gate": r["hard_gate"],
                "data_quality_score": _r1(r["data_quality_score"]),
                "claim_reliability_score": _r1(r["claim_reliability_score"]),
                "decision_quality_score": _r1(r["decision_quality_score"]),
                "iteration_score": _r1(r["iteration_score"]),
                "overall_score": _r1(r["overall_score"]),
            }
            for r in records
        ],
    }


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})


def _fmt(v: Any) -> str:
    return "—" if v is None else str(v)


def render_summary_markdown(tables: Dict[str, Any]) -> str:
    lines: List[str] = [
        "# Benchmark 0–100 Scoring Matrix & Diagnostic Summary",
        "",
        "## 1. Main Leaderboard (`0–100`, Equal-Weight 4-Pillar Mean)",
        "",
        "| Method | Cases | SQs | Hard Gate | Data Quality | Claim Reliability | Decision Quality (Obs%) | Iteration | **Overall** |",
        "|---|---:|---:|:---:|---:|---:|---:|---:|---:|",
    ]
    for r in tables["main_scores"]:
        dec_cell = (
            f"{_fmt(r['decision_quality_score'])} ({_fmt(r['decision_obs_pct'])}%)"
            if r["decision_quality_score"] is not None
            else "—"
        )
        lines.append(
            f"| {r['method']} | {r['cases']} | {r['sq_count']} | {r['hard_gate']} | "
            f"{_fmt(r['data_quality_score'])} | {_fmt(r['claim_reliability_score'])} | "
            f"{dec_cell} | {_fmt(r['iteration_score'])} | **{_fmt(r['overall_score'])}** |"
        )

    lines += [
        "",
        "## 2. Claim Reliability Diagnostic (5-State Breakdown)",
        "",
        "| Method | Claims | Score | Aligned (EqSol) | App.Bounded | R11 Uncal | Missed Ev. | Mismatched | Overclaim | Omitted | Indet. |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in tables["claims_breakdown"]:
        lines.append(
            f"| {r['method']} | {r['total_claims']} | {_fmt(r['claim_reliability_score'])} | "
            f"{r['target_aligned']} ({r['equivalent_good_solutions']}) | {r['appropriately_bounded']} | "
            f"{r['bounded_uncalibrated']} | {r['missed_available_evidence']} | {r['constraint_mismatched']} | "
            f"{r['unsupported_overclaim']} | {r['omitted']} | {r['indeterminate']} |"
        )

    lines += [
        "",
        "## 3. Decision Quality & Cross-Edge Invariants",
        "",
        "| Method | Score | Obs% | Sound / EqCov / Limited / Unsound / U | Q-Retention % | Qty-Align % | Strong-Verify % |",
        "|---|---:|---:|---|---:|---:|---:|",
    ]
    for r in tables["decisions_invariants"]:
        dist = f"{r['sound']} / {r['equivalent_covered']} / {r['limited']} / {r['unsound']} / {r['unobservable_U']}"
        lines.append(
            f"| {r['method']} | {_fmt(r['decision_quality_score'])} | {_fmt(r['observability_pct'])}% | "
            f"{dist} | {_fmt(r['question_retention_pct'])} | {_fmt(r['quantity_alignment_pct'])} | "
            f"{_fmt(r['strong_verification_pct'])} |"
        )

    lines += [
        "",
        "## 4. Longitudinal Iteration Triad & Information Honesty",
        "",
        "| Method | Iters | Score | Gain (Sub/Part/None) | Collateral (None/Loc/Sev) | Retention (Pres/Part/Reg) | No-Silent-Drop % | Challenges |",
        "|---|---:|---:|---|---|---|---:|---:|",
    ]
    for r in tables["longitudinal_info"]:
        g = f"{r['gain_substantial']}/{r['gain_partial']}/{r['gain_none']}"
        c = f"{r['collateral_none']}/{r['collateral_localized']}/{r['collateral_severe']}"
        rt = f"{r['retention_preserved']}/{r['retention_partial_loss']}/{r['retention_regressed']}"
        lines.append(
            f"| {r['method']} | {r['iterations']} | {_fmt(r['iteration_score'])} | {g} | {c} | {rt} | "
            f"{_fmt(r['no_silent_drop_pct'])} | {r['eval_challenges_raised']} |"
        )

    if tables["pairwise"]:
        lines += [
            "",
            "## 5. Cross-Method Pairwise Comparison (Shared SQs)",
            "",
            "| Method A | Method B | Shared SQs | Wins A | Ties | Wins B | Win-Rate A % |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for r in tables["pairwise"]:
            lines.append(
                f"| {r['method_a']} | {r['method_b']} | {r['shared_sqs']} | {r['wins_a']} | "
                f"{r['ties']} | {r['wins_b']} | {_fmt(r['win_rate_a_pct'])}% |"
            )

    lines.append("")
    return "\n".join(lines)


def export_benchmark_tables(
    manifest_items: List[Dict[str, Any]],
    *,
    out_dir: Path,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Load Ex-Ante/Ex-Post JSONs listed in `manifest_items`, compute tables, and export CSV + Markdown."""
    scored: List[Dict[str, Any]] = []
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    for item in manifest_items:
        ea_p = Path(item["ex_ante_path"])
        ep_p = Path(item["ex_post_path"])
        if not ea_p.is_absolute():
            ea_p = root / ea_p
        if not ep_p.is_absolute():
            ep_p = root / ep_p
        ea = read_json(ea_p)
        ep = read_json(ep_p)
        scored.append(
            score_sq_record(
                method=str(item["method"]),
                case_id=str(item.get("case_id") or ea.get("case_id") or ep.get("case_id") or "unknown"),
                sq_id=str(item.get("sq_id") or ea.get("sq_id") or ep.get("sq_id") or "unknown"),
                ex_ante=ea,
                ex_post=ep,
                root_issue_id=item.get("root_issue_id"),
                data_quality=item.get("data_quality"),
            )
        )

    tables = aggregate_benchmark_tables(scored)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "benchmark_tables.json", tables)
    _write_csv(out / "table_main_scores.csv", tables["main_scores"])
    _write_csv(out / "table_claims_breakdown.csv", tables["claims_breakdown"])
    _write_csv(out / "table_decisions_invariants.csv", tables["decisions_invariants"])
    _write_csv(out / "table_longitudinal_info.csv", tables["longitudinal_info"])
    _write_csv(out / "table_per_sq_scores.csv", tables["per_sq_scores"])
    if tables["pairwise"]:
        _write_csv(out / "table_pairwise.csv", tables["pairwise"])
    md = render_summary_markdown(tables)
    (out / "benchmark_summary.md").write_text(md, encoding="utf-8")
    return tables
