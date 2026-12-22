"""Unit tests for evaluation.materials quarantine and admission rules."""

import json
import unittest

from evaluation.materials import classify, role


def _tidas_process_bytes(extra_note=None):
    doc = {
        "processDataSet": {
            "processInformation": {
                "dataSetInformation": {"common:UUID": "11111111-1111-4111-8111-111111111111"}
            },
            "administrativeInformation": {
                "publicationAndOwnership": {"common:dataSetVersion": "01.00.000"}
            },
            "exchanges": {"exchange": []},
        }
    }
    if extra_note is not None:
        doc["processDataSet"]["extra"] = extra_note
    return json.dumps(doc).encode("utf-8")


class MaterialsClassificationTests(unittest.TestCase):
    def test_cradle_to_gate_tidas_admitted_while_review_gate_and_self_eval_isolated(self):
        raw = _tidas_process_bytes()
        gate_path = "evidence/runs/build/work/models_v5/P1_LFP_EV__A1-A3__gate/datasets/fg_process.json"
        self.assertEqual(role(gate_path), "evidence")
        self.assertEqual(classify({"path": gate_path}, raw), "evidence")

        # Valid TIDAS under a run task slug containing 'audit' still admitted as evidence
        audit_slug_tidas = "runs/r15-full-calc-and-audit/work/processes/p1.json"
        self.assertEqual(classify({"path": audit_slug_tidas}, raw), "evidence")

        # Review/release/QA gate artifacts remain strictly deferred
        for bad_path in (
            "docs/review-gate.md",
            "runs/r1/work/gate-report.json",
            "runs/r1/work/release_gate.json",
            "runs/r1/work/gate_status.json",
            "runs/r1/work/delivery_gate.json",
            "runs/r1/work/gate.json",
            "self_eval/P1_LFP_EV__A1-A3__gate/fg_process.json",
            "self_eval_v1/fg_process.json",
            "runs/r1/work/self_eval_process.json",
            "runs/r1/work/review_gate.json",
        ):
            self.assertEqual(role(bad_path), "deferred", bad_path)
            self.assertEqual(classify({"path": bad_path}, raw), "deferred", bad_path)

        # Anchor-stuffed opinion payload under deferred path stays strictly deferred
        anchor_smuggle = json.dumps(
            {
                "anchors": [{"process_uuid": "u", "exchange_id": "1"}],
                "narrative": "We confirm our model passes all ISO 14044 checks with grade A",
            }
        ).encode("utf-8")
        self.assertEqual(
            classify({"path": "root_cause/audit_opinion.json"}, anchor_smuggle),
            "deferred",
        )
        tainted = _tidas_process_bytes({"self_assessment": "L1"})
        self.assertEqual(classify({"path": gate_path}, tainted), "deferred")

    def test_simulation_receipt_under_audit_task_slug_admitted_while_opinions_blocked(self):
        mc_payload = json.dumps(
            {
                "draws": 10000,
                "seed": 42,
                "comparisons": {
                    "C_pkg_closed_vs_base": {
                        "mean_diff_a_minus_b": 2756.59,
                        "ci95_low": -28342.68,
                        "ci95_high": 35580.47,
                        "prob_a_gt_b": 0.5702,
                        "verdict": "inconclusive (0.05<P<0.95)",
                    },
                    "D_vs_E": {
                        "mean_diff_a_minus_b": 500.0,
                        "prob_a_gt_b": 0.97,
                        "verdict": "supported (P>=0.95)",
                    },
                },
            }
        ).encode("utf-8")
        mc_path = "runs/r15-full-calc-and-audit/work/r15_matrix_monte_carlo.json"
        self.assertEqual(classify({"path": mc_path}, mc_payload), "declaration")
        self.assertEqual(classify({"path": "evidence/" + mc_path}, mc_payload), "declaration")

        # Opinion/audit/findings filenames, nested pre-work dirs, non-int draws, or opinion-stuffed verdicts remain deferred
        for bad_mc_path in (
            "runs/r15-full-calc-and-audit/work/audit_report.json",
            "runs/r15-full-calc-and-audit/work/findings.json",
            "runs/r1/audit_opinion/work/mc.json",
            "self_eval/r15_matrix_monte_carlo.json",
        ):
            self.assertEqual(classify({"path": bad_mc_path}, mc_payload), "deferred", bad_mc_path)

        bad_types = json.dumps({"draws": "n/a", "seed": "n/a", "summary": "verified"}).encode("utf-8")
        self.assertEqual(classify({"path": mc_path}, bad_types), "deferred")

        draws_only_sibling = json.dumps(
            {"title": "Summary", "block": {"draws": 10, "verdict": "supported", "note": "grade A"}}
        ).encode("utf-8")
        self.assertEqual(classify({"path": "runs/r1/work/summary.json"}, draws_only_sibling), "deferred")

        for bad_verdict in (
            "L1",
            "V2",
            "ISO 14044 compliant",
            "pass",
            "inconclusive (L1 compliant)",
            "supported (ISO 14044 compliant)",
            "supported (已通过L1评审)",
        ):
            bad_mc = json.dumps(
                {
                    "draws": 10000,
                    "seed": 42,
                    "comparisons": {"A": {"prob_a_gt_b": 0.9, "verdict": bad_verdict}},
                }
            ).encode("utf-8")
            self.assertEqual(classify({"path": mc_path}, bad_mc), "deferred", bad_verdict)


if __name__ == "__main__":
    unittest.main()
