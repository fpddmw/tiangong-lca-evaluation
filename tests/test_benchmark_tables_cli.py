"""Tests for 0-1 Benchmark Scoring Matrix (`tables.py`) and thin `bin/lca-eval bench` CLI."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evaluation.benchmark.io_compat import write_json
from evaluation.benchmark.tables import aggregate_benchmark_tables, score_sq_record
from evaluation.intake import intake_directory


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
    def test_current_cli_loads_v8_only_when_requested(self) -> None:
        subprocess.run([sys.executable, "-c", """
import sys
import evaluation.benchmark.cli
import evaluation.benchmark as bench
assert bench.CURRENT_PROTOCOL == "lca-bench-method/2"
assert bench.BENCHMARK_PROTOCOL == "lca-bench-method/1"
assert "evaluation.benchmark.legacy_v8" not in sys.modules
from evaluation.benchmark.tables import score_ex_ante
assert score_ex_ante is bench.legacy_v8.score_ex_ante is bench.score_ex_ante
assert bench.views.build_ex_ante_view is bench.build_ex_ante_view
"""], check=True)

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
            # New default `bench tabulate` MUST reject legacy v8 manifests with a migration hint (C5)
            proc_reject = subprocess.run(
                [sys.executable, "-m", "evaluation", "bench", "tabulate", str(man_p), "--out", str(root / "rejected_out")],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_reject.returncode, 0)
            self.assertIn("legacy-tabulate", proc_reject.stderr)
            self.assertFalse((root / "rejected_out").exists())

            # Explicit `bench legacy-tabulate` reproduces legacy v8 0-1 tables cleanly
            proc = subprocess.run(
                [sys.executable, "-m", "evaluation", "bench", "legacy-tabulate", str(man_p), "--out", str(out_dir)],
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

            # Read-only inspection of v8 table via `bench legacy-tabulate --inspect`
            proc_insp = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "evaluation",
                    "bench",
                    "legacy-tabulate",
                    str(out_dir / "benchmark_tables.json"),
                    "--inspect",
                ],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=True,
            )
            insp = json.loads(proc_insp.stdout)
            self.assertTrue(insp["legacy_v8"])
            self.assertFalse(insp["convertible_to_13pt"])

    def test_single_run_core_fairness_basis_scope_stratification_root_dedup_and_claim_compat(self) -> None:
        # One-shot method (claim=0.875, dec=1.0, iter=None) must rank ABOVE a weaker method
        # whose trivial safe iteration inflates 3-term l3_mean.
        ea_art = _mk_ex_ante(["sound", "limited"])
        ea_art["decisions"][0]["judgment_basis_scope"] = "artifact_only"
        ea_art["decisions"][1]["judgment_basis_scope"] = "artifact_and_trace"
        ep_oneshot = _mk_ex_post(["target_aligned", "appropriately_bounded"])
        ep_oneshot["longitudinal_effect"] = {"applies": False}
        rec_oneshot = score_sq_record(
            method="M_OneShot",
            case_id="c1",
            sq_id="SQ-1",
            root_issue_id="root-1",
            ex_ante=_mk_ex_ante(["sound", "sound"]),
            ex_post=ep_oneshot,
        )
        ep_triv_iter = _mk_ex_post(
            ["appropriately_bounded"], gain="partial", collateral="none", retention="preserved"
        )
        rec_triv = score_sq_record(
            method="M_TrivialIter",
            case_id="c1",
            sq_id="SQ-1",
            root_issue_id="root-1",
            ex_ante=ea_art,
            ex_post=ep_triv_iter,
        )
        # Duplicate SQ under same root-1 -> pairwise must deduplicate to shared_roots == 1
        rec_oneshot_dup = score_sq_record(
            method="M_OneShot",
            case_id="c1",
            sq_id="SQ-1b",
            root_issue_id="root-1",
            ex_ante=_mk_ex_ante(["sound"]),
            ex_post=ep_oneshot,
        )
        rec_triv_dup = score_sq_record(
            method="M_TrivialIter",
            case_id="c1",
            sq_id="SQ-1b",
            root_issue_id="root-1",
            ex_ante=ea_art,
            ex_post=ep_triv_iter,
        )
        tables = aggregate_benchmark_tables([rec_oneshot, rec_triv, rec_oneshot_dup, rec_triv_dup])
        self.assertEqual(tables["main_scores"][0]["method"], "M_OneShot")
        self.assertEqual(tables["main_scores"][0]["l3_mode"], "core_only")
        self.assertEqual(tables["main_scores"][1]["l3_mode"], "core_plus_iteration")
        self.assertGreater(tables["main_scores"][0]["l3_core_mean"], tables["main_scores"][1]["l3_core_mean"])
        dec_by_m = {r["method"]: r for r in tables["decisions_invariants"]}
        self.assertAlmostEqual(dec_by_m["M_TrivialIter"]["decision_artifact_only"], 1.0, places=6)
        self.assertAlmostEqual(dec_by_m["M_TrivialIter"]["decision_with_trace"], 0.5, places=6)
        self.assertEqual(tables["pairwise"][0]["shared_roots"], 1)

        # Verify intake_directory accepts production claim_type + evidence_refs cleanly
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pkg = root / "pkg"
            (pkg / "models/m1").mkdir(parents=True)
            prep = {
                "modelHash": "h1",
                "model": {
                    "reference": {"instanceId": "1", "exchangeId": "1"},
                    "instances": [{"id": "1", "process": {"id": "p1", "version": "01.00.000"}, "exchanges": [{"id": "1", "unit": "kg", "flow": {"id": "f1", "version": "01.00.000"}, "direction": "Output"}]}],
                    "connections": [],
                    "cutoffs": [],
                },
                "numeric": {
                    "a": [[0]], "b": [[1]], "c": [[2.0]], "y": [1],
                    "views": [{"port": {"instanceId": "1", "exchangeId": "1"}}],
                    "reference": {"unit": "kg", "flow": {"id": "f1", "version": "01.00.000"}},
                    "inventoryAxes": ["co2"],
                    "methodAxes": [{"id": "6209b35f-9447-40b5-b68c-a1099e3674a0", "version": "01.00.000", "unit": "kg CO2e"}],
                },
            }
            prep_raw = json.dumps(prep).encode("utf-8")
            (pkg / "models/m1/prepared.json").write_bytes(prep_raw)
            write_json(pkg / "models/m1/result.json", {"modelHash": "h1", "preparedArtifactSha256": hashlib.sha256(prep_raw).hexdigest(), "completeLciaScores": True, "x": [1], "g": [1], "h": [2.0]})
            write_json(pkg / "models/m1/calc_lcia.json", {"count": 1, "items": [{"id": "6209b35f-9447-40b5-b68c-a1099e3674a0", "version": "01.00.000", "unit": "kg CO2e", "amount": 2.0}]})
            write_json(
                pkg / "manifest.json",
                {
                    "schema": "lca-delivery-pkg/1",
                    "company": "Demo",
                    "version": "v1",
                    "products": [{"id": "P1"}],
                    "models": [{"case": "m1", "product": "P1", "directory": "models/m1"}],
                    "declared_claims": [
                        {
                            "id": "CLM-1",
                            "claim_text": "Conditional comparison claim",
                            "products": ["P1"],
                            "claim_type": "conditional_internal_comparison",
                            "evidence_refs": ["enterprise/sources/a.json"],
                        }
                    ],
                },
            )
            intake = intake_directory(pkg, study="claim-compat", base=root / "studies")
            self.assertEqual(intake["declared_claims"][0]["kind"], "conditional_internal_comparison")
            self.assertEqual(intake["declared_claims"][0]["evidence_refs"], ["enterprise/sources/a.json"])


if __name__ == "__main__":
    unittest.main()
