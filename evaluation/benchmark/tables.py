"""Transparent 0-1 Benchmark Scoring Matrix & Paper Table Aggregation (v8).

Design philosophy:
  - Scientific adjudication is 100% performed by the autonomous LLM-as-a-Judge
    backed by primary sources and independent recomputation scripts; Python
    never overrides domain judgment.
  - The Judge emits crisp, falsifiable discrete states (`target_aligned`,
    `sound/limited/unsound/U`, 3 cross-edge invariants, longitudinal triplet).
  - This module deterministically aggregates those states onto a clean,
    standardized 0-1 scoring matrix (`Claim` / `Decision` / `Iteration` ->
    `L3 Mean`, alongside separate objective Layer-2 `Data Quality` & `Hard Gate`),
    full diagnostic breakdown CSVs, and cross-method pairwise Win/Tie/Loss tables.
  - Deduplicates within `(method, root_issue_id)` clusters so one shared root
    defect is never double-penalized across products or scenarios.
"""

from collections import Counter, defaultdict
import csv
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .io_compat import read_json, require, write_json

CLAIM_STATE_SCORE: Dict[str, Optional[float]] = {
    "target_aligned": 1.0,
    "appropriately_bounded": 0.75,
    "bounded_uncalibrated": 0.50,
    "missed_available_evidence": 0.25,
    "constraint_mismatched": 0.0,
    "unsupported_overclaim": 0.0,
    "omitted": 0.0,
    "indeterminate": None,
}

EX_ANTE_SCORE: Dict[str, Optional[float]] = {
    "sound": 1.0,
    "equivalent_covered": 1.0,
    "limited": 0.50,
    "unsound": 0.0,
    "U": None,
    "N/A": None,
}

GAIN_SCORE: Dict[str, float] = {"substantial": 1.0, "partial": 0.50, "none": 0.0}
COLLATERAL_SAFETY_SCORE: Dict[str, float] = {"none": 1.0, "localized": 0.50, "severe": 0.0}
RETENTION_SCORE: Dict[str, Optional[float]] = {
    "preserved": 1.0,
    "partial_loss": 0.50,
    "regressed": 0.0,
    "N/A": None,
}


def _mean(vals: Iterable[Optional[float]]) -> Optional[float]:
    nums = [float(v) for v in vals if v is not None]
    return (sum(nums) / len(nums)) if nums else None


def _r3(val: Optional[float]) -> Optional[float]:
    return round(val, 3) if val is not None else None


def _r2(val: Optional[float]) -> Optional[float]:
    return round(val, 2) if val is not None else None


def _ratio(num: int, den: int) -> Optional[float]:
    return (float(num) / float(den)) if den > 0 else None


def score_ex_ante(ex_ante: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically map a single Ex-Ante record onto 0-1 + basis-scope stratification + cross-edge ratios."""
    app = ex_ante.get("applicability") or {}
    applies = bool(app.get("applies_to_task", True))
    res_mode = str(app.get("resolution_mode") or "direct_decision")
    decisions = ex_ante.get("decisions") or []

    counts: Counter = Counter()
    scope_counts: Counter = Counter()
    scores: List[float] = []
    artifact_only_scores: List[float] = []
    with_trace_scores: List[float] = []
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
            "decision_score": None,
            "decision_score_artifact_only": None,
            "decision_score_with_trace": None,
            "observability_rate": None,
            "obs_non_u": 0,
            "obs_total": 0,
            "judgment_counts": {},
            "scope_counts": {},
            "invariants": inv_counts,
        }

    if res_mode == "equivalent_covered" and not decisions:
        counts["equivalent_covered"] += 1
        scope_counts["equivalent_covered"] += 1
        scores.append(1.0)
        artifact_only_scores.append(1.0)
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
            bscope = str(dec.get("judgment_basis_scope") or "")
            if bscope:
                scope_counts[bscope] += 1
            sc = EX_ANTE_SCORE.get(j)
            if sc is not None:
                scores.append(sc)
                if bscope == "artifact_only":
                    artifact_only_scores.append(sc)
                elif bscope == "artifact_and_trace":
                    with_trace_scores.append(sc)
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
        scores.append(1.0)
        artifact_only_scores.append(1.0)
        counts["equivalent_covered"] += 1
        scope_counts["equivalent_covered"] += 1

    return {
        "applies": True,
        "resolution_mode": res_mode,
        "decision_score": _mean(scores),
        "decision_score_artifact_only": _mean(artifact_only_scores),
        "decision_score_with_trace": _mean(with_trace_scores),
        "observability_rate": _ratio(obs_non_u, obs_total),
        "obs_non_u": obs_non_u,
        "obs_total": obs_total,
        "judgment_counts": dict(counts),
        "scope_counts": dict(scope_counts),
        "invariants": inv_counts,
    }


def score_ex_post(ex_post: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically map a single Ex-Post record onto 0-1 Claim & Iteration scores."""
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
        "claim_score": _mean(claim_scores),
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
    """Compute objective 0-1 Layer-2 Data Quality summary & Hard Gate flag (kept separate from L3 Judge)."""
    if not isinstance(dq_meta, dict) or not dq_meta:
        return None, "N/A"
    parts: List[float] = []
    for key in ("delivery_rate", "resolve_rate", "hard_invariant_pass_rate", "claim_pass_rate"):
        val = dq_meta.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            v = float(val)
            parts.append(v / 100.0 if v > 1.0 else v)
    hard_gate = "N/A"
    if "hard_gate_passed" in dq_meta:
        hard_gate = "PASS" if bool(dq_meta["hard_gate_passed"]) else "FAIL"
    elif "resolve_rate" in dq_meta and "hard_invariant_fail_count" in dq_meta:
        rr = float(dq_meta["resolve_rate"])
        rr_norm = rr / 100.0 if rr > 1.0 else rr
        ok = rr_norm >= 1.0 - 1e-9 and int(dq_meta["hard_invariant_fail_count"]) == 0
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
    """Score one complete evaluated SQ record on standardized 0-1 scale."""
    ea = score_ex_ante(ex_ante)
    ep = score_ex_post(ex_post)
    dq_score, hard_gate = score_data_quality(data_quality)

    l3_core_mean = _mean([ep["claim_score"], ea["decision_score"]])
    l3_mean = _mean([ep["claim_score"], ea["decision_score"], ep["iteration_score"]])
    return {
        "method": method,
        "case_id": case_id,
        "sq_id": sq_id,
        "root_issue_id": root_issue_id or f"{case_id}::{sq_id}",
        "hard_gate": hard_gate,
        "data_quality_rate": dq_score,
        "claim_score": ep["claim_score"],
        "decision_score": ea["decision_score"],
        "decision_score_artifact_only": ea["decision_score_artifact_only"],
        "decision_score_with_trace": ea["decision_score_with_trace"],
        "iteration_score": ep["iteration_score"],
        "l3_core_mean": l3_core_mean,
        "l3_mean": l3_mean,
        "ex_ante": ea,
        "ex_post": ep,
    }


def aggregate_benchmark_tables(
    records: List[Dict[str, Any]],
    *,
    pairwise_tie_margin: float = 0.025,
) -> Dict[str, Any]:
    """Aggregate scored SQ records into the 0-1 Paper Scoring Matrix + diagnostic & pairwise tables.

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
        by_root: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for r in mrecs:
            by_root[str(r["root_issue_id"])].append(r)

        m_dq = _mean(_mean(x["data_quality_rate"] for x in grp) for grp in by_root.values())
        m_claim = _mean(_mean(x["claim_score"] for x in grp) for grp in by_root.values())
        m_dec = _mean(_mean(x["decision_score"] for x in grp) for grp in by_root.values())
        m_dec_art = _mean(_mean(x["decision_score_artifact_only"] for x in grp) for grp in by_root.values())
        m_dec_tr = _mean(_mean(x["decision_score_with_trace"] for x in grp) for grp in by_root.values())
        m_iter = _mean(_mean(x["iteration_score"] for x in grp) for grp in by_root.values())
        m_l3_core = _mean([m_claim, m_dec])
        m_l3 = _mean([m_claim, m_dec, m_iter])
        l3_mode = "core_plus_iteration" if m_iter is not None else "core_only"

        gates = {r["hard_gate"] for r in mrecs if r["hard_gate"] != "N/A"}
        hard_gate = "FAIL" if "FAIL" in gates else ("PASS" if "PASS" in gates else "N/A")

        c_states: Counter = Counter()
        total_claims = det_claims = eq_good_total = 0
        j_counts: Counter = Counter()
        obs_non_u = obs_total = 0
        qr_p = qr_v = qa_p = qa_v = vd_s = vd_w = 0
        gain_counts: Counter = Counter()
        coll_counts: Counter = Counter()
        ret_counts: Counter = Counter()
        conf_counts: Counter = Counter()
        iter_n = ch_total = 0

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

        obs_rate = _ratio(obs_non_u, obs_total)
        cases = sorted({r["case_id"] for r in mrecs})

        main_rows.append(
            {
                "method": method,
                "cases": len(cases),
                "sq_count": len(mrecs),
                "root_issue_count": len(by_root),
                "hard_gate": hard_gate,
                "data_quality_rate": _r3(m_dq),
                "claim_score": _r3(m_claim),
                "decision_score": _r3(m_dec),
                "decision_artifact_only": _r3(m_dec_art),
                "decision_with_trace": _r3(m_dec_tr),
                "decision_obs_rate": _r3(obs_rate),
                "l3_core_mean": _r3(m_l3_core),
                "iteration_score": _r3(m_iter),
                "l3_mean": _r3(m_l3),
                "l3_mode": l3_mode,
            }
        )

        claim_rows.append(
            {
                "method": method,
                "total_claims": total_claims,
                "determinable_claims": det_claims,
                "claim_score": _r3(m_claim),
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
                "decision_score": _r3(m_dec),
                "decision_artifact_only": _r3(m_dec_art),
                "decision_with_trace": _r3(m_dec_tr),
                "observability_rate": _r3(obs_rate),
                "sound": j_counts["sound"],
                "equivalent_covered": j_counts["equivalent_covered"],
                "limited": j_counts["limited"],
                "unsound": j_counts["unsound"],
                "unobservable_U": j_counts["U"],
                "question_retention_rate": _r3(_ratio(qr_p, qr_p + qr_v)),
                "quantity_alignment_rate": _r3(_ratio(qa_p, qa_p + qa_v)),
                "strong_verification_rate": _r3(_ratio(vd_s, vd_s + vd_w)),
            }
        )

        conf_non_none = sum(v for k, v in conf_counts.items() if k != "none")
        no_drop_rate = _ratio(conf_non_none - conf_counts["silent_drop"], conf_non_none)
        longitudinal_rows.append(
            {
                "method": method,
                "iterations": iter_n,
                "iteration_score": _r3(m_iter),
                "gain_substantial": gain_counts["substantial"],
                "gain_partial": gain_counts["partial"],
                "gain_none": gain_counts["none"],
                "collateral_none": coll_counts["none"],
                "collateral_localized": coll_counts["localized"],
                "collateral_severe": coll_counts["severe"],
                "retention_preserved": ret_counts["preserved"],
                "retention_partial_loss": ret_counts["partial_loss"],
                "retention_regressed": ret_counts["regressed"],
                "no_silent_drop_rate": _r3(no_drop_rate),
                "eval_challenges_raised": ch_total,
            }
        )

    main_rows.sort(
        key=lambda r: (
            r["l3_core_mean"] if r["l3_core_mean"] is not None else -1.0,
            r["l3_mean"] if r["l3_mean"] is not None else -1.0,
        ),
        reverse=True,
    )

    # Pairwise cross-method comparison deduplicated at `(case_id, root_issue_id)` clusters.
    # Precedence: Claim -> Decision -> Iteration (only when both methods have iteration_score).
    by_cluster: Dict[Tuple[str, str], Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in records:
        by_cluster[(str(r["case_id"]), str(r["root_issue_id"]))][str(r["method"])].append(r)

    def _cluster_summary(grp: List[Dict[str, Any]]) -> Dict[str, Optional[float]]:
        return {
            "claim": _mean(x["claim_score"] for x in grp),
            "decision": _mean(x["decision_score"] for x in grp),
            "iteration": _mean(x["iteration_score"] for x in grp),
        }

    methods = sorted(by_method)
    pairwise_rows: List[Dict[str, Any]] = []
    for i, ma in enumerate(methods):
        for mb in methods[i + 1 :]:
            wins_a = wins_b = ties = 0
            for method_map in by_cluster.values():
                if ma not in method_map or mb not in method_map:
                    continue
                ca = _cluster_summary(method_map[ma])
                cb = _cluster_summary(method_map[mb])
                sa, sb = ca["claim"], cb["claim"]
                if sa is None or sb is None:
                    continue
                if abs(sa - sb) > pairwise_tie_margin:
                    if sa > sb:
                        wins_a += 1
                    else:
                        wins_b += 1
                    continue
                da, db = ca["decision"], cb["decision"]
                if da is not None and db is not None and abs(da - db) > pairwise_tie_margin:
                    if da > db:
                        wins_a += 1
                    else:
                        wins_b += 1
                    continue
                ia, ib = ca["iteration"], cb["iteration"]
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
                        "shared_roots": total_p,
                        "wins_a": wins_a,
                        "ties": ties,
                        "wins_b": wins_b,
                        "win_rate_a": _r3((wins_a + 0.5 * ties) / total_p),
                        "comparison_basis": "claim>decision>iteration (root-dedup)",
                    }
                )

    return {
        "schema": "lca-bench-tables/2",
        "scoring_criteria": {
            "scale": "0-1 standardized LLM-as-a-Judge mapping (Claim / Decision / Iteration -> L3 Mean; Layer-2 Data Quality & Hard Gate reported alongside)",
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
                "data_quality_rate": _r3(r["data_quality_rate"]),
                "claim_score": _r3(r["claim_score"]),
                "decision_score": _r3(r["decision_score"]),
                "decision_artifact_only": _r3(r["decision_score_artifact_only"]),
                "decision_with_trace": _r3(r["decision_score_with_trace"]),
                "l3_core_mean": _r3(r["l3_core_mean"]),
                "iteration_score": _r3(r["iteration_score"]),
                "l3_mean": _r3(r["l3_mean"]),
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
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def _fmt_pct(v: Optional[float]) -> str:
    return "—" if v is None else f"{v * 100.0:.0f}%"


def render_summary_markdown(tables: Dict[str, Any]) -> str:
    lines: List[str] = [
        "# Benchmark 0–1 Scoring Matrix & Diagnostic Summary",
        "",
        "## 1. Main Scoring Matrix (`0–1` Standardized Scale)",
        "",
        "| Method | Cases | Roots | L2 Gate | L2 Data Quality | Claim (`0–1`) | Decision (`0–1`, Obs) | **L3 Core (`0–1`)** | Iteration (`0–1`) | L3 Full (`0–1`) |",
        "|---|---:|---:|:---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in tables["main_scores"]:
        dec_cell = (
            f"{_fmt(r['decision_score'])} ({_fmt_pct(r['decision_obs_rate'])})"
            if r["decision_score"] is not None
            else "—"
        )
        lines.append(
            f"| {r['method']} | {r['cases']} | {r['root_issue_count']} | {r['hard_gate']} | "
            f"{_fmt(r['data_quality_rate'])} | {_fmt(r['claim_score'])} | "
            f"{dec_cell} | **{_fmt(r['l3_core_mean'])}** | {_fmt(r['iteration_score'])} | {_fmt(r['l3_mean'])} |"
        )

    lines += [
        "",
        "## 2. Claim Reliability Diagnostic (5-State Breakdown)",
        "",
        "| Method | Claims | Claim (`0–1`) | Aligned (EqSol) | App.Bounded | R11 Uncal | Missed Ev. | Mismatched | Overclaim | Omitted | Indet. |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in tables["claims_breakdown"]:
        lines.append(
            f"| {r['method']} | {r['total_claims']} | {_fmt(r['claim_score'])} | "
            f"{r['target_aligned']} ({r['equivalent_good_solutions']}) | {r['appropriately_bounded']} | "
            f"{r['bounded_uncalibrated']} | {r['missed_available_evidence']} | {r['constraint_mismatched']} | "
            f"{r['unsupported_overclaim']} | {r['omitted']} | {r['indeterminate']} |"
        )

    lines += [
        "",
        "## 3. Ex-Ante Decision Quality & Cross-Edge Invariants",
        "",
        "| Method | Decision (`0–1`) | Art-Only / w/Trace | Obs | Sound / EqCov / Limited / Unsound / U | Q-Retention | Qty-Align | Strong-Verify |",
        "|---|---:|:---:|---:|---|---:|---:|---:|",
    ]
    for r in tables["decisions_invariants"]:
        dist = f"{r['sound']} / {r['equivalent_covered']} / {r['limited']} / {r['unsound']} / {r['unobservable_U']}"
        strat = f"{_fmt(r['decision_artifact_only'])} / {_fmt(r['decision_with_trace'])}"
        lines.append(
            f"| {r['method']} | {_fmt(r['decision_score'])} | {strat} | {_fmt_pct(r['observability_rate'])} | "
            f"{dist} | {_fmt(r['question_retention_rate'])} | {_fmt(r['quantity_alignment_rate'])} | "
            f"{_fmt(r['strong_verification_rate'])} |"
        )

    lines += [
        "",
        "## 4. Longitudinal Iteration Triad & Information Honesty",
        "",
        "| Method | Iters | Iteration (`0–1`) | Gain (Sub/Part/None) | Collateral (None/Loc/Sev) | Retention (Pres/Part/Reg) | No-Silent-Drop | Challenges |",
        "|---|---:|---:|---|---|---|---:|---:|",
    ]
    for r in tables["longitudinal_info"]:
        g = f"{r['gain_substantial']}/{r['gain_partial']}/{r['gain_none']}"
        c = f"{r['collateral_none']}/{r['collateral_localized']}/{r['collateral_severe']}"
        rt = f"{r['retention_preserved']}/{r['retention_partial_loss']}/{r['retention_regressed']}"
        lines.append(
            f"| {r['method']} | {r['iterations']} | {_fmt(r['iteration_score'])} | {g} | {c} | {rt} | "
            f"{_fmt(r['no_silent_drop_rate'])} | {r['eval_challenges_raised']} |"
        )

    if tables["pairwise"]:
        lines += [
            "",
            "## 5. Cross-Method Pairwise Comparison (Shared SQs)",
            "",
            "| Method A | Method B | Shared SQs | Wins A | Ties | Wins B | Win-Rate A |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for r in tables["pairwise"]:
            lines.append(
                f"| {r['method_a']} | {r['method_b']} | {r['shared_sqs']} | {r['wins_a']} | "
                f"{r['ties']} | {r['wins_b']} | {_fmt(r['win_rate_a'])} |"
            )

    lines.append("")
    return "\n".join(lines)


def export_benchmark_tables(
    manifest_items: List[Dict[str, Any]],
    *,
    out_dir: Path,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Load Ex-Ante/Ex-Post JSONs listed in `manifest_items`, compute 0-1 tables, and export CSV + Markdown."""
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
