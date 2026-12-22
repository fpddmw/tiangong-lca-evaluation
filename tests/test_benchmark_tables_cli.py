"""Tests for 0-1 Benchmark Scoring Matrix (`tables.py`) and thin `bin/lca-eval bench` CLI."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evaluation.benchmark.io_compat import write_json
from evaluation.benchmark.tables import aggregate_benchmark_tables, score_sq_record


def _mk_ex_ante(judgments, *, res_mode="direct_decision", inv=("pass", "pass", "strong")):
    decs = []
    for idx, j in enumerate(judgments, 1):
        decs.append(
            {
                "decision_id": f"D{idx}",
                "action_summary": f"action {idx}",
                "cross_edge_checks": {
                    "question_retention": inv[0],
                    "quantity_alignment": inv[1],
                    "verification_discriminability": inv[2],
                },
                "ex_ante_judgment": j,
                "judgment_basis_scope": "artifact_and_trace" if j != "U" else "unobservable_deliberation",
                "rationale": "basis",
                "refs": ["doc.json"] if j not in ("U", "N/A") else [],
            }
        )
    return {
        "schema": "lca-bench-ex-ante/3",
        "case_id": "synth_case",
        "sq_id": "SQ-1",
        "decision_cutoff": "2026-12-20T00:00:00Z",
        "applicability": {
            "applies_to_task": True,
            "trace_observability": "full" if "U" not in judgments else "partial",
            "resolution_mode": res_mode,
            "basis": "test",
        },
        "decisions": decs,
        "falsifiable_by": ["testable"],
    }


def _mk_ex_post(
    states,
    *,
    gain="substantial",
    collateral="none",
    retention="preserved",
    conflict="preserved_in_range",
    eq_flags=None,
):
    eq_flags = eq_flags or [False] * len(states)
    return {
        "schema": "lca-bench-ex-post/3",
        "case_id": "synth_case",
        "sq_id": "SQ-1",
        "scope": "comparative_pooling",
        "ex_ante_lock": {"ex_ante_sha256": "0" * 64, "decision_cutoff": "2026-12-20T00:00:00Z"},
        "information_audit": {"driver_root_clusters": [], "conflict_handling": conflict},
        "longitudinal_effect": {
            "applies": True,
            "epistemic_gain": gain,
            "collateral_shift": collateral,
            "knowledge_retention": retention,
        },
        "claim_alignments": [
            {
                "claim_id": f"C{i}",
                "claim_kind": "level",
                "claim_statement": f"claim {i}",
                "state": st,
                "equivalent_good_solution": bool(eq),
                "rationale": "verified",
                "refs": ["doc.json"],
            }
            for i, (st, eq) in enumerate(zip(states, eq_flags), 1)
        ],
        "shared_blind_spots": [],
        "eval_challenges": [],
        "verification_scripts": [],
    }


class BenchmarkTablesAndCLITest(unittest.TestCase):
    def test_0_to_1_scoring_dedup_equivalent_covered_and_pairwise(self) -> None:
        # Method A: strong one-shot equivalent_covered (no rework needed -> 1.0 on decision!)
        rec_a = score_sq_record(
            method="M_Strong",
            case_id="c1",
            sq_id="SQ-1",
            root_issue_id="root-1",
            ex_ante=_mk_ex_ante([], res_mode="equivalent_covered"),
            ex_post=_mk_ex_post(
                ["target_aligned", "appropriately_bounded", "indeterminate"],
                gain="substantial",
                collateral="none",
                retention="preserved",
                eq_flags=[True, False, False],
            ),
            data_quality={"delivery_rate": 1.0, "resolve_rate": 1.0, "hard_invariant_pass_rate": 1.0, "hard_invariant_fail_count": 0},
        )
        # Claim: (1.0 + 0.75) / 2 = 0.875 (indeterminate excluded!)
        # Decision: 1.0 (equivalent_covered earns full credit!)
        # Iteration: (1.0 + 1.0 + 1.0) / 3 = 1.0
        # L3 Mean: (0.875 + 1.0 + 1.0) / 3 = 0.958333...
        # Layer 2 Data Quality: 1.0 (kept separate from L3 Mean), Hard Gate: PASS
        self.assertAlmostEqual(rec_a["claim_score"], 0.875, places=6)
        self.assertAlmostEqual(rec_a["decision_score"], 1.0, places=6)
        self.assertAlmostEqual(rec_a["iteration_score"], 1.0, places=6)
        self.assertAlmostEqual(rec_a["l3_mean"], (0.875 + 1.0 + 1.0) / 3.0, places=6)
        self.assertAlmostEqual(rec_a["data_quality_rate"], 1.0, places=6)
        self.assertEqual(rec_a["hard_gate"], "PASS")

        # Method B: weak on same SQ-1, duplicated twice under the SAME root_issue_id + 1 clean SQ-2
        rec_b1 = score_sq_record(
            method="M_Weak",
            case_id="c1",
            sq_id="SQ-1",
            root_issue_id="root-1",
            ex_ante=_mk_ex_ante(["limited", "unsound", "U"], inv=("violated", "violated", "weak")),
            ex_post=_mk_ex_post(
                ["constraint_mismatched", "missed_available_evidence"],
                gain="partial",
                collateral="severe",
                retention="partial_loss",
                conflict="silent_drop",
            ),
            data_quality={"delivery_rate": 1.0, "resolve_rate": 1.0, "hard_invariant_pass_rate": 0.5, "hard_invariant_fail_count": 1},
        )
        rec_b1_dup = score_sq_record(
            method="M_Weak",
            case_id="c1",
            sq_id="SQ-1-dup",
            root_issue_id="root-1",  # SAME root_issue_id -> must NOT double-weight!
            ex_ante=_mk_ex_ante(["unsound"], inv=("violated", "violated", "weak")),
            ex_post=_mk_ex_post(["constraint_mismatched"], gain="none", collateral="severe", retention="regressed"),
        )
        rec_b2 = score_sq_record(
            method="M_Weak",
            case_id="c1",
            sq_id="SQ-2",
            root_issue_id="root-2",
            ex_ante=_mk_ex_ante(["sound"], inv=("pass", "pass", "strong")),
            ex_post=_mk_ex_post(["target_aligned"], gain="substantial", collateral="none", retention="preserved"),
        )

        tables = aggregate_benchmark_tables([rec_a, rec_b1, rec_b1_dup, rec_b2])
        self.assertEqual(tables["main_scores"][0]["method"], "M_Strong")
        self.assertEqual(tables["main_scores"][1]["method"], "M_Weak")
        self.assertEqual(tables["main_scores"][1]["root_issue_count"], 2)
        self.assertEqual(tables["main_scores"][1]["hard_gate"], "FAIL")
        self.assertEqual(len(tables["pairwise"]), 1)
        pw = tables["pairwise"][0]
        self.assertEqual(pw["shared_sqs"], 1)
        self.assertEqual(pw["wins_a"], 1)
        self.assertAlmostEqual(pw["win_rate_a"], 1.0, places=6)

    def test_bench_cli_tabulate(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ea_p = root / "ea.json"
            ep_p = root / "ep.json"
            write_json(ea_p, _mk_ex_ante(["sound", "limited"]))
            write_json(ep_p, _mk_ex_post(["target_aligned", "bounded_uncalibrated"]))
            man_p = root / "records.json"
            write_json(
                man_p,
                {
                    "records": [
                        {
                            "method": "M_Demo",
                            "case_id": "synth_case",
                            "sq_id": "SQ-1",
                            "ex_ante_path": "ea.json",
                            "ex_post_path": "ep.json",
                        }
                    ]
                },
            )
            out_dir = root / "tables_out"
            proc = subprocess.run(
                [sys.executable, "-m", "evaluation", "bench", "tabulate", str(man_p), "--out", str(out_dir)],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            self.assertEqual(res["main_scores"][0]["method"], "M_Demo")
            self.assertAlmostEqual(res["main_scores"][0]["claim_score"], 0.75, places=6)
            self.assertAlmostEqual(res["main_scores"][0]["decision_score"], 0.75, places=6)
            self.assertAlmostEqual(res["main_scores"][0]["iteration_score"], 1.0, places=6)
            self.assertTrue((out_dir / "table_main_scores.csv").is_file())
            self.assertTrue((out_dir / "benchmark_summary.md").is_file())


if __name__ == "__main__":
    unittest.main()
