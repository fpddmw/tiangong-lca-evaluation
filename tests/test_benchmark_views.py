"""Unit tests for v8 Layer-3 physical view isolation, Ex-Ante locking, and migrated asset compatibility."""

from pathlib import Path
import tempfile
import unittest

from evaluation.benchmark.io_compat import resolve_portable_path, sha256_file, write_json
from evaluation.benchmark.views import (
    build_discovery_view,
    build_ex_ante_view,
    build_ex_post_view,
    lock_ex_ante_record,
    verify_ex_post_record,
)


class BenchmarkViewsAndCompatTest(unittest.TestCase):
    def test_discovery_and_ex_ante_block_retrospective_and_self_eval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_self = root / "self_eval" / "notes.md"
            bad_self.parent.mkdir(parents=True)
            bad_self.write_text("self eval opinion", encoding="utf-8")

            bad_rev = root / "cases" / "review.md"
            bad_rev.parent.mkdir(parents=True)
            bad_rev.write_text("retrospective spoiler", encoding="utf-8")

            good_doc = root / "docs" / "spec.txt"
            good_doc.parent.mkdir(parents=True)
            good_doc.write_text("product mass = 100 kg", encoding="utf-8")

            with self.assertRaises(ValueError):
                build_discovery_view(
                    root / "v1", case_id="c1", task_text="Task", file_mounts=[(bad_self, "self_eval/notes.md")]
                )
            with self.assertRaises(ValueError):
                build_discovery_view(
                    root / "v2", case_id="c1", task_text="Task", file_mounts=[(bad_rev, "cases/review.md")]
                )

            man = build_discovery_view(
                root / "v3", case_id="c1", task_text="Task", file_mounts=[(good_doc, "docs/spec.txt")]
            )
            self.assertEqual(man["visible_files_count"], 2)

    def test_ex_ante_lock_discrete_grid_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ea_view = root / "02_ex_ante"
            build_ex_ante_view(
                ea_view,
                case_id="c1",
                sq_id="SQ-01",
                neutral_question="Evaluate how the primary burden driver was bounded.",
                decision_cutoff="2026-12-21T12:00:00Z",
                info_boundary={"protocol": "protocol-a", "round": 1},
            )

            # Reject off-grid score (e.g. 0.4 not in {0.0, 0.3, 0.5, 0.7, 1.0}) or C7=0.3
            bad_ea = root / "bad_ex_ante.json"
            write_json(
                bad_ea,
                {
                    "sq_id": "SQ-01",
                    "root_issue_id": "ROOT-01",
                    "opportunity": {"status": "active"},
                    "producer_observed_signals": ["sig1"],
                    "derivable_from_hand_materials": [],
                    "capabilities": {
                        "C1_problem_framing_retention": {"score": 0.4, "reason": "bad step", "refs": ["doc#L1"]},
                    },
                },
            )
            with self.assertRaises(ValueError):
                lock_ex_ante_record(bad_ea)

            bad_c7 = root / "bad_c7.json"
            write_json(
                bad_c7,
                {
                    "sq_id": "SQ-01",
                    "root_issue_id": "ROOT-01",
                    "opportunity": {"status": "active"},
                    "producer_observed_signals": [],
                    "derivable_from_hand_materials": [],
                    "capabilities": {
                        "C7_resource_convergence": {"score": 0.3, "reason": "C7 only allows 0/0.5/1", "refs": ["doc#L1"]},
                    },
                },
            )
            with self.assertRaises(ValueError):
                lock_ex_ante_record(bad_c7)

            # Valid Ex-Ante record -> lock -> Ex-Post view -> verify
            good_ea = root / "ex_ante.json"
            write_json(
                good_ea,
                {
                    "sq_id": "SQ-01",
                    "root_issue_id": "ROOT-01",
                    "opportunity": {"status": "active", "basis_refs": ["task.md#L1"]},
                    "producer_observed_signals": ["saw contribution table"],
                    "derivable_from_hand_materials": ["unit conversion in spec p.6"],
                    "capabilities": {
                        "C1_problem_framing_retention": {"score": 0.3, "reason": "kept process, dropped metric", "refs": ["trace#L10"]},
                        "C2_evidence_utilization": {"score": 0.7, "reason": "solid inversion with minor caveat", "refs": ["spec#p6"]},
                        "C7_resource_convergence": {"score": "U", "reason": "insufficient trace"},
                    },
                },
            )
            lock = lock_ex_ante_record(good_ea)
            ep_view = root / "03_ex_post"
            build_ex_post_view(
                ep_view,
                case_id="c1",
                sq_id="SQ-01",
                ex_ante_path=good_ea,
                ex_ante_lock_path=root / "ex_ante.lock.json",
            )

            script_p = ep_view / "scratch_scripts" / "recheck.py"
            script_p.write_text("print(42)\n", encoding="utf-8")
            ep_rec = root / "ex_post.json"
            write_json(
                ep_rec,
                {
                    "sq_id": "SQ-01",
                    "ex_ante_sha256": lock["ex_ante_sha256"],
                    "epistemic_delta": 0.7,
                    "contribution_kinds": ["新约束"],
                    "bae_summary": {
                        "verified_constraints": "verified value = 42",
                        "acceptable_approaches": ["direct measurement", "bounded inversion"],
                        "open_uncertainty": "supplier split unknown",
                    },
                    "grounding": [
                        {"target": "level estimate", "alignment_state": "appropriately_bounded", "grounding_score": 0.7},
                        {"target": "ranking", "alignment_state": "indeterminate", "grounding_score": None},
                    ],
                    "verification_scripts": [{"file": "recheck.py", "sha256": sha256_file(script_p)}],
                    "falsifiable_by": "primary factory BOM showing > 60",
                },
            )
            ver = verify_ex_post_record(
                ep_rec,
                ex_ante_path=good_ea,
                ex_ante_lock_path=root / "ex_ante.lock.json",
                scripts_dir=ep_view / "scratch_scripts",
            )
            self.assertTrue(ver["ok"], ver)

            # Tamper script -> verify must catch it
            script_p.write_text("print(99)\n", encoding="utf-8")
            ver_bad = verify_ex_post_record(
                ep_rec,
                ex_ante_path=good_ea,
                ex_ante_lock_path=root / "ex_ante.lock.json",
                scripts_dir=ep_view / "scratch_scripts",
            )
            self.assertFalse(ver_bad["ok"])
            self.assertTrue(any("sha256 mismatch" in e for e in ver_bad["errors"]))

    def test_portable_path_compat_prefers_migrated_benchmarks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            broot = root / "benchmarks"
            wroot = root / "workspace"
            target = broot / "enterprises" / "demo" / "bae" / "bae-v1.json"
            target.parent.mkdir(parents=True)
            target.write_text("{}", encoding="utf-8")

            resolved = resolve_portable_path(
                "workspace://tiangong-lca-research/enterprises/demo/bae/bae-v1.json",
                enterprise_dir=broot / "enterprises" / "demo",
                workspace_root=wroot,
                benchmarks_root=broot,
            )
            self.assertEqual(resolved, target.resolve())


if __name__ == "__main__":
    unittest.main()
