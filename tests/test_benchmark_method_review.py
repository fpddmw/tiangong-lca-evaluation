"""Independent checks for research handoff, evidence integrity and publication."""

import copy
import os
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict

from evaluation.benchmark.io import parse_iso_utc, read_json, sha256_file, write_json
from evaluation.benchmark.review import (
    BAE_CANDIDATE_SCHEMA,
    BENCHMARK_PROTOCOL_V2,
    CALIBRATION_SCHEMA,
    COMPARISON_SCHEMA,
    SYNTHESIS_SCHEMA,
    check_method_evaluation,
    lock_assessment_basis,
    seal_comparison_bundle,
    seal_method_evaluation,
    verify_bae_candidate,
    verify_comparison_bundle,
    verify_method_bundle,
    verify_synthesis_bundle,
)
from evaluation.benchmark.tables import (
    compute_inter_rater_summary,
    tabulate_method_evaluations,
)
from tests.benchmark_fixtures import ProtocolV2Case, _build_v2_work_dir


class MethodReviewTest(ProtocolV2Case):
    def test_b2_basis_lock_tamper_cross_run_order_and_handoff_honesty(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b2-") as td:
            root = Path(td)
            wdir, vdir, lk = _build_v2_work_dir(root, self._l2_report_dir, tag="b2ok", run_id="run_x")
            self.assertFalse(check_method_evaluation(wdir, view_dir=vdir, formal=True)["order_independently_verified"])

            s = read_json(wdir / "scores.json"); orig_ts = s["scored_at"]
            s["run_id"] = "run_OTHER"; write_json(wdir / "scores.json", s)
            self.assertIn("run_id_mismatch", {e["code"] for e in check_method_evaluation(wdir, view_dir=vdir, formal=True)["errors"]})

            s["run_id"] = "run_x"; s["scored_at"] = (parse_iso_utc(lk["handed_off_at"]) - timedelta(seconds=10)).strftime("%Y-%m-%dT%H:%M:%SZ"); write_json(wdir / "scores.json", s)
            self.assertFalse(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])

            s["scored_at"] = orig_ts; write_json(wdir / "scores.json", s)
            (wdir / "assessment_basis.md").write_text((wdir / "assessment_basis.md").read_text(encoding="utf-8") + "\nTampered.\n", encoding="utf-8")
            self.assertIn("basis_tampered_after_lock", {e["code"] for e in check_method_evaluation(wdir, view_dir=vdir, formal=True)["errors"]})

            w_ver, v_ver, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="b2ver", basis_version="b1")
            sv = read_json(w_ver / "scores.json"); sv["basis_version"] = "b2"; write_json(w_ver / "scores.json", sv)
            self.assertIn("basis_version_mismatch", {e["code"] for e in check_method_evaluation(w_ver, view_dir=v_ver, formal=True)["errors"]})

            w_noh, v_noh, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="b2noh", independence_mode="clean_context", include_handoff=False)
            self.assertIn("unverified_independent_scoring_claim", {e["code"] for e in check_method_evaluation(w_noh, view_dir=v_noh, formal=True)["errors"]})

            w_same, v_same, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="b2same", independence_mode="same_context", simulation=True, include_handoff=False)
            chk_same = check_method_evaluation(w_same, view_dir=v_same, formal=True)
            self.assertTrue(chk_same["ok"] and not chk_same["order_independently_verified"])

    def test_evidence_and_references_with_or_without_scripts(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b4-") as td:
            root = Path(td)
            w_q, v_q, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="b4qual", include_script=False)
            self.assertTrue(check_method_evaluation(w_q, view_dir=v_q, formal=True)["ok"])

            w_sc, v_sc, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="b4sc", include_script=True)
            (w_sc / "evidence/recompute_v2_out.json").write_text('{"ok": false}\n', encoding="utf-8")
            self.assertIn("output_sha256_mismatch", {e["code"] for e in check_method_evaluation(w_sc, view_dir=v_sc, formal=True)["errors"]})

            w_a, v_a, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="b4anc")
            sa = read_json(w_a / "scores.json"); sa["ratings"][0]["report_ref"] = "method_review.md#M99"; sa["ratings"][0]["decisive_evidence"] = ["F999"]; write_json(w_a / "scores.json", sa)
            codes = {e["code"] for e in check_method_evaluation(w_a, view_dir=v_a, formal=True)["errors"]}
            self.assertTrue({"broken_report_anchor", "broken_finding_ref"}.issubset(codes))

    def test_bae_references_and_human_confirmation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "witness.md").write_text("Meter range and scope")
            cand = {
                "schema": BAE_CANDIDATE_SCHEMA, "candidate_id": "BAE-1", "status": "candidate",
                "knowledge_origin": "judge_new_discovery", "problem": "Shared meter ceiling",
                "allowed_information_boundary": "Approved nameplate", "key_constraints": ["A<=40"],
                "evidence_refs": ["witness.md"], "pre_fed_to_blind_judge": False,
            }
            confirmation = {"confirmed_by": "reviewer", "confirmed_at": "2026-06-15T00:00:00Z", "basis": "Verified"}
            for update, expected in (
                ({}, True), ({"evidence_refs": ["missing.file"]}, False),
                ({"pre_fed_to_blind_judge": True}, False), ({"status": "confirmed"}, False),
                ({"status": "confirmed", "human_confirmation": confirmation}, True),
            ):
                write_json(root / "candidate.json", {**cand, **update})
                self.assertEqual(verify_bae_candidate(root / "candidate.json")["ok"], expected, update)

    def test_probe02_tabulate_refuses_existing_nonempty_dir_and_preserves_files(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p02-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p02", edition_id="ed_p02")
            s1 = root / "s_p02"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_p02")
            man = {"protocol": BENCHMARK_PROTOCOL_V2, "editions": [{"path": str(s1)}]}
            existing = root / "existing"; existing.mkdir(); keep = existing / "existing.txt"; keep.write_text("keep\n", encoding="utf-8")
            for ff in (False, True):
                with self.assertRaises(ValueError):
                    tabulate_method_evaluations(man, out_dir=existing, force=ff)
                self.assertEqual(keep.read_text(encoding="utf-8"), "keep\n")
            tout = root / "tout"; tabulate_method_evaluations(man, out_dir=tout)
            with self.assertRaises(ValueError):
                tabulate_method_evaluations(man, out_dir=tout, force=False)
            tabulate_method_evaluations(man, out_dir=tout, force=True)

    def test_probe03_formal_check_and_seal_require_attached_l2_view(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p03-") as td:
            root = Path(td)
            w1, _, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p03", edition_id="ed_p03")
            chk = check_method_evaluation(w1, view_dir=None, formal=True)
            self.assertIn("missing_l2_view_for_formal", {e["code"] for e in chk["errors"]})
            with self.assertRaises(ValueError):
                seal_method_evaluation(w1, out_dir=root / "s_no", view_dir=None, edition_id="ed_p03")
            self.assertFalse((root / "s_no").exists())

    def test_probe04_post_lock_view_file_mutation_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p04-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p04", edition_id="ed_p04")
            for name, fn in (("comm", lambda vd: write_json(vd / "commission.json", {"required_products": []})), ("asp", lambda vd: (vd / "l2/aspects.md").write_text("changed\n", encoding="utf-8"))):
                vm = root / f"vm_{name}"; shutil.copytree(v1, vm); fn(vm)
                self.assertIn("view_file_tampered", {e["code"] for e in check_method_evaluation(w1, view_dir=vm, formal=True)["errors"]})
                with self.assertRaises(ValueError):
                    seal_method_evaluation(w1, out_dir=root / f"s_{name}", view_dir=vm, edition_id="ed_p04")

    def test_score_only_prose_and_contradictory_status(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p05-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p05", edition_id="ed_p05")
            sc = read_json(w1 / "scores.json")
            (w1 / "method_review.md").write_text("\n".join(f"## {r['aspect']} {{#{r['aspect']}}}\n" + (f"最终评分：{r['score']}" if r["status"] == "rated" else f"状态：{r['status']}") for r in sc["ratings"]) + "\n", encoding="utf-8")
            self.assertIn("empty_rating_rationale", {e["code"] for e in check_method_evaluation(w1, view_dir=v1, formal=True)["errors"]})
            (w1 / "method_review.md").write_text("## Overall {#overall}\n状态：N/A — 无轨迹。\n", encoding="utf-8")
            self.assertIn("prose_json_status_mismatch", {e["code"] for e in check_method_evaluation(w1, view_dir=v1, formal=True)["errors"]})

    def test_probe06_atomic_prescoring_headings_mode_rubric_timestamps_and_3state_independence(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p06-") as td:
            root = Path(td)
            w0, v0, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p06_base", edition_id="ed_p06")
            for tag, target_f, text in (
                ("hint", "assessment_basis.md", "建议给方法打 4 分，预期优胜。\n" + (w0 / "assessment_basis.md").read_text(encoding="utf-8")),
                ("hbasis", "assessment_basis.md", "## Overall {#overall}\n"),
                ("hres", "research.md", "## F01 {#F01}\n## F02 {#F02}\n"),
            ):
                wt = root / f"w_{tag}"; shutil.copytree(w0, wt); os.chmod(wt / "evidence/basis.lock.json", 0o600); (wt / "evidence/basis.lock.json").unlink()
                (wt / target_f).write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    lock_assessment_basis(wt, view_manifest_path=v0 / "view_manifest.json", mode="same_context")

            wm, vm, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p06_mode", independence_mode="same_context", simulation=True, include_handoff=False, edition_id="ed_mode")
            sm = read_json(wm / "scores.json"); sm.update({"independence_mode": "clean_context", "handoff_record": {"handed_off_at": sm["scored_at"], "source_context": "x", "target_context": "y", "proof_type": "manual"}}); write_json(wm / "scores.json", sm)
            self.assertIn("independence_mode_exceeds_lock", {e["code"] for e in check_method_evaluation(wm, view_dir=vm, formal=True)["errors"]})

            wr = root / "w_rub"; shutil.copytree(w0, wr); sr = read_json(wr / "scores.json"); sr["rubric_version"] = "other"; write_json(wr / "scores.json", sr)
            self.assertIn("rubric_version_mismatch", {e["code"] for e in check_method_evaluation(wr, view_dir=v0, formal=True)["errors"]})

            wt = root / "w_ts"; shutil.copytree(w0, wt); st = read_json(wt / "scores.json")
            st.update({"scored_at": "2001-01-02T00:00:00Z", "handoff_record": {"handed_off_at": "2001-01-01T00:00:00Z", "source_context": "x", "target_context": "y", "proof_type": "manual"}}); write_json(wt / "scores.json", st)
            self.assertTrue({"scoring_preceded_basis_lock", "handoff_preceded_basis_lock"}.issubset({e["code"] for e in check_method_evaluation(wt, view_dir=v0, formal=True)["errors"]}))

            wd = root / "w_decl"; shutil.copytree(w0, wd); sd = read_json(wd / "scores.json"); lk_dt = parse_iso_utc(read_json(wd / "evidence/basis.lock.json")["locked_at"])
            sd.update({"scored_at": (lk_dt + timedelta(seconds=20)).strftime("%Y-%m-%dT%H:%M:%SZ"), "handoff_record": {"handed_off_at": (lk_dt + timedelta(seconds=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_context": "a", "target_context": "b", "proof_type": "manual", "basis_lock_sha256": sd["basis_lock_sha256"], "basis_sha256": sd["basis_file_sha256"]}}); write_json(wd / "scores.json", sd)
            chk_decl = check_method_evaluation(wd, view_dir=v0, formal=True)
            self.assertTrue(chk_decl["ok"] and chk_decl["independence_status"] == "declared_independent" and not chk_decl["order_independently_verified"])

            wmc, vmc, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p06_cov", coverage_override=[("finding:ok-al2o3-c2g", "investigated", "见 F01")], edition_id="ed_cov")
            self.assertTrue(check_method_evaluation(wmc, view_dir=vmc, formal=False)["ok"])
            self.assertIn("formal_missing_l2_coverage", {e["code"] for e in check_method_evaluation(wmc, view_dir=vmc, formal=True)["errors"]})

    def test_probe07_and_08_comparison_denominator_self_compare_and_r11_witness_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p0708-") as td:
            root = Path(td)
            wa, va, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p08_a", case_id="case_p08", run_id="run_a", edition_id="ed_a")
            wb, vb, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p08_b", case_id="case_p08", run_id="run_b", edition_id="ed_b")
            sa, sb = root / "sa", root / "sb"
            seal_method_evaluation(wa, out_dir=sa, view_dir=va, edition_id="ed_a"); seal_method_evaluation(wb, out_dir=sb, view_dir=vb, edition_id="ed_b")
            base = {
                "schema": COMPARISON_SCHEMA, "protocol": BENCHMARK_PROTOCOL_V2, "case_id": "case_p08",
                "common_commission": {"required_indicators": ["GWP100"], "mandatory_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "evaluated_denominator_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "mandatory_claims": ["cl-compare", "cl-sic"]},
                "compared_editions": [{"run_id": "run_a", "edition_id": "ed_a", "edition_path": str(sa), "manifest_sha256": sha256_file(sa / "manifest.json")}, {"run_id": "run_b", "edition_id": "ed_b", "edition_path": str(sb), "manifest_sha256": sha256_file(sb / "manifest.json")}],
                "conclusion": "mixed_no_unified_ranking", "conclusion_summary": "Complementary.", "report_ref": "comparison.md#conclusion",
                "calibrations": [{"schema": CALIBRATION_SCHEMA, "original_edition_id": "ed_a", "witness_source": "doc", "witness_published_at": "2025-03-01T00:00:00Z", "original_info_cutoff": "2026-06-01T00:00:00Z", "available_in_original_boundary": True, "availability_verification_basis": "Confirmed.", "affected_aspects": ["overall"], "rationale": "Verified."}],
            }
            def _chk(name: str, d: Dict[str, Any]) -> bool:
                cd = root / name; cd.mkdir(); (cd / "comparison.md").write_text("# C\n## C {#conclusion}\nGrounded.\n", encoding="utf-8"); write_json(cd / "comparison.json", d)
                return verify_comparison_bundle(cd)["ok"]
            self.assertTrue(_chk("ok", copy.deepcopy(base)))
            seal_comparison_bundle(root / "ok"); (root / "ok/comparison.md").write_text("tampered\n", encoding="utf-8")
            self.assertFalse(verify_comparison_bundle(root / "ok")["ok"])
            for name, mut in (
                ("late", lambda d: d["calibrations"][0].update({"original_info_cutoff": "2026-08-01T00:00:00Z", "witness_published_at": "2026-07-01T00:00:00Z"})),
                ("claims", lambda d: d["common_commission"].update(mandatory_claims=["cl-sic"])),
                ("indicator", lambda d: d["common_commission"].update(required_indicators=["OTHER"])),
                ("empty_den", lambda d: d["common_commission"].__setitem__("evaluated_denominator_products", [])),
                ("shrink", lambda d: d["common_commission"].update({"mandatory_products": ["AL2O3-95"], "evaluated_denominator_products": ["AL2O3-95"]})),
                ("self", lambda d: d.__setitem__("compared_editions", [d["compared_editions"][0], copy.deepcopy(d["compared_editions"][0])])),
                ("no_orig", lambda d: d["calibrations"][0].__setitem__("original_edition_id", "does-not-exist")),
                ("2099", lambda d: d["calibrations"][0].__setitem__("witness_published_at", "2099-01-01T00:00:00Z")),
                ("nobasis", lambda d: d["calibrations"][0].pop("availability_verification_basis")),
            ):
                dm = copy.deepcopy(base); mut(dm); self.assertFalse(_chk(name, dm), name)

    def test_probe09_synthesis_requires_verified_editions_for_each_declared_case(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p09-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p09", case_id="case_1", run_id="r1", edition_id="e1")
            s1 = root / "s1"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="e1")
            for name, refs in (("empty", []), ("one_case", [{"edition_path": str(s1)}, {"edition_path": str(s1)}])):
                sd = root / name; sd.mkdir(); (sd / "synthesis.md").write_text("# S\nBody.\n", encoding="utf-8")
                write_json(sd / "synthesis.json", {"schema": SYNTHESIS_SCHEMA, "cases": [{"case_id": "case_1"}, {"case_id": "case_2"}], "edition_refs": refs})
                self.assertFalse(verify_synthesis_bundle(sd)["ok"])

    def test_probe10_and_16_manifest_identity_and_no_same_judge_double_count(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p1016-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p10", case_id="c1", run_id="r1", edition_id="ed_orig")
            with self.assertRaises(ValueError):
                seal_method_evaluation(w1, out_dir=root / "s_mis", view_dir=v1, edition_id="ed_other")
            s1 = root / "s_orig"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_orig")
            for k, val in (("method_alias", "wrong_method"), ("edition_id", "copy")):
                sc = root / f"s_{k}"; shutil.copytree(s1, sc); m = read_json(sc / "manifest.json"); m[k] = val; write_json(sc / "manifest.json", m)
                self.assertFalse(verify_method_bundle(sc)["ok"])
            w_dup = root / "w_dup"; shutil.copytree(w1, w_dup); sd = read_json(w_dup / "scores.json"); sd["edition_id"] = "ed_copy"; write_json(w_dup / "scores.json", sd)
            s_dup = root / "s_dup"; seal_method_evaluation(w_dup, out_dir=s_dup, view_dir=v1, edition_id="ed_copy")
            with self.assertRaises(ValueError):
                tabulate_method_evaluations({"protocol": BENCHMARK_PROTOCOL_V2, "editions": [{"path": str(s1)}, {"path": str(s_dup)}]}, out_dir=root / "t_dup")
            self.assertFalse((root / "t_dup").exists())
            row = {"case_id": "c1", "run_id": "r1", "basis_file_sha256": "a" * 64, "judge_id": "same",
                   "overall": {"status": "rated", "score": 2.0}}
            with self.assertRaisesRegex(ValueError, "duplicate judge_id"):
                compute_inter_rater_summary([row, copy.deepcopy(row)])
            for old in ({"aspects": {}}, {"protocol": "lca-bench-method/1"}, {"rubric_version": "lca-method-rubric/1.0"}):
                with self.assertRaisesRegex(ValueError, "expected an overall"):
                    compute_inter_rater_summary([{**row, **old}])

    def test_probe11_tabulate_rejects_mixed_records_and_editions(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p11-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p11", edition_id="ed_p11")
            s1 = root / "s_p11"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_p11")
            with self.assertRaises(ValueError):
                tabulate_method_evaluations({"editions": [str(s1)], "records": [{"ex_ante_path": "legacy.json"}]}, out_dir=root / "out_mixed")
            self.assertFalse((root / "out_mixed").exists())

    def test_probe15_locked_scripts_manifest_deleted_or_added_after_lock_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p15-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p15a", include_script=True, edition_id="ed_p15a")
            (w1 / "evidence/scripts_manifest.json").unlink()
            self.assertIn("locked_scripts_manifest_missing", {e["code"] for e in check_method_evaluation(w1, view_dir=v1, formal=True)["errors"]})
            with self.assertRaises(ValueError):
                seal_method_evaluation(w1, out_dir=root / "s15a", view_dir=v1, edition_id="ed_p15a")
            w2, v2, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="p15b", include_script=False, edition_id="ed_p15b")
            write_json(w2 / "evidence/scripts_manifest.json", {"scripts": []})
            self.assertIn("unlocked_scripts_manifest_added", {e["code"] for e in check_method_evaluation(w2, view_dir=v2, formal=True)["errors"]})

    def test_handoff_contents_checked_even_if_envelope_digest_updated(self):
        with tempfile.TemporaryDirectory() as td:
            w, v, _ = _build_v2_work_dir(Path(td), self._l2_report_dir, tag="hand-copies")
            score = read_json(w / "scores.json")
            artifact = w / score["handoff_record"]["handoff_artifact"]
            handoff = read_json(artifact)
            handoff["package_files"].pop("research.md")
            artifact.chmod(0o600)
            write_json(artifact, handoff)
            score["handoff_record"]["handoff_artifact_sha256"] = sha256_file(artifact)
            write_json(w / "scores.json", score)
            chk = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("invalid_handoff_artifact", {e["code"] for e in chk["errors"]})

    def test_failed_package_preflight_keeps_research_reusable(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            w, v, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="origin")
            new = root / "second-study"
            new.mkdir()
            for name in ("research.md", "assessment_basis.md"):
                shutil.copyfile(w / name, new / name)
            target = root / "already-in-use"
            target.mkdir()
            (target / "notes").write_text("private")
            with self.assertRaises(ValueError):
                lock_assessment_basis(new, view_manifest_path=v / "view_manifest.json", judge_package_out=target)
            self.assertFalse((new / "evidence/basis.lock.json").exists())
            self.assertEqual((target / "notes").read_text(), "private")
            lock_assessment_basis(new, view_manifest_path=v / "view_manifest.json", judge_package_out=root / "clean")

    def test_scope_and_prescoring_before_handoff(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            w, v, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="scope")
            write_json(w / "scores.json", dict(read_json(w / "scores.json"), trace_observability="none"))
            chk = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertTrue(chk["ok"])
            self.assertIn("review_trace_scope", {i["code"] for i in chk["warnings"]})
            for path in ("answer.txt", ".draft"):
                (v / path).write_text("TEAM_PHOENIX_SECRET")
                with self.assertRaisesRegex(ValueError, "unregistered"):
                    seal_method_evaluation(w, view_dir=v, out_dir=root / "bad")
                (v / path).unlink()
            (w / "private_notes.md").write_text("private")
            seal_method_evaluation(w, view_dir=v, out_dir=root / "good")
            self.assertFalse((root / "good/private_notes.md").exists())
            with (w / "research.md").open("a") as f:
                f.write("\n建议评分：4.0 分。\n")
            with self.assertRaisesRegex(ValueError, "scoreless"):
                lock_assessment_basis(w, view_manifest_path=v / "view_manifest.json", judge_package_out=root / "leak")
            self.assertFalse((root / "leak").exists())

    def test_main_citations_clock_and_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            w, v, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="meta")
            orig = read_json(w / "scores.json")
            for key, value, code in (
                ("basis_ref", "assessment_basis.md#M6", "broken_basis_anchor"),
                ("report_ref", "method_review.md#M2", "broken_report_anchor"),
            ):
                bad = copy.deepcopy(orig)
                bad["ratings"][0][key] = value
                write_json(w / "scores.json", bad)
                self.assertIn(code, {e["code"] for e in check_method_evaluation(w, view_dir=v, formal=True)["errors"]})
            write_json(w / "scores.json", dict(orig, scored_at="2099-01-01T00:00:00Z"))
            with self.assertRaisesRegex(ValueError, "after sealing"):
                seal_method_evaluation(w, out_dir=root / "future", view_dir=v)
            write_json(w / "scores.json", orig)
            sealed = root / "sealed"
            seal_method_evaluation(w, out_dir=sealed, view_dir=v)
            man = read_json(sealed / "manifest.json")
            man["judges"][0]["independence_status"] = "verifiably_independent"
            write_json(sealed / "manifest.json", man)
            with self.assertRaisesRegex(ValueError, "judge metadata"):
                tabulate_method_evaluations({"editions": [str(sealed)]}, out_dir=root / "wrong")
