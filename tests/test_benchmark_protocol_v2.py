"""Protocol /2 end-to-end sealing, revision, comparison, synthesis and tabulation."""

import copy
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict

from evaluation.benchmark.io import parse_iso_utc, read_json, sha256_file, write_json
from evaluation.benchmark.review import (
    CAPABILITY_DIAGNOSTIC_KEYS,
    COMPARISON_SCHEMA,
    CURRENT_PROTOCOL,
    METHOD_MANIFEST_SCHEMA,
    RUBRIC_VERSION,
    SCORES_SCHEMA,
    SYNTHESIS_SCHEMA,
    VERIFICATION_POLICY,
    lock_assessment_basis,
    seal_comparison_bundle,
    seal_method_evaluation,
    verify_comparison_bundle,
    verify_method_bundle,
    verify_synthesis_bundle,
)
from evaluation.benchmark.table_utils import compute_exploratory_bradley_terry
from evaluation.benchmark.tables import (
    TABULATE_SCHEMA,
    compute_inter_rater_summary,
    tabulate_method_evaluations,
)
from examples.layer3_synthetic_inputs import SYNTH_ALIASES
from tests.benchmark_fixtures import (
    COMMISSION_V2_OPEN,
    COMMISSION_V2_SPECIFIED,
    ProtocolV2Case,
    _build_v2_work_dir,
    _cli_bench,
    _make_v2_diagnostics,
    _make_v2_observations,
    _make_v2_overall_rating,
    _render_v2_review_md,
    _write_v2_research_and_basis,
)


def _unsupported_copy(source, target):
    shutil.copytree(source, target)
    for rel in ("manifest.json", "evidence/basis.lock.json"):
        write_json(target / rel, {**read_json(target / rel), "protocol": "lca-bench-method/2"})
    return target


class Layer3ProtocolV2Test(ProtocolV2Case):
    def test_10_cli_end_to_end_closed_loop_and_tamper_rejection(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-cli-") as td:
            root = Path(td)
            comm_p = root / "commission.json"
            write_json(comm_p, COMMISSION_V2_OPEN)
            view_dir = root / "view_cli"
            map_p = root / "priv/map_cli.json"

            # 1) assemble-view --protocol lca-bench-method/2
            av_args = [
                "assemble-view", str(self._l2_report_dir),
                "--commission", str(comm_p),
                "--out", str(view_dir),
                "--mapping-out", str(map_p),
                "--case-id", "case_cli_01",
                "--run-id", "run_cli_a",
                "--method-alias", "method_cli_a",
                "--protocol", CURRENT_PROTOCOL,
            ]
            for tok in SYNTH_ALIASES:
                av_args += ["--redact", tok]
            av_out = json.loads(_cli_bench(av_args).stdout)
            self.assertEqual(av_out["protocol"], CURRENT_PROTOCOL)

            # 2) lock-basis
            wdir = root / "work_cli"
            _write_v2_research_and_basis(wdir, view_dir, run_id="run_cli_a", basis_version="b1")
            jpkg = root / "jpkg_cli"
            lk_out = json.loads(
                _cli_bench([
                    "lock-basis", str(wdir),
                    "--view-manifest", str(view_dir / "view_manifest.json"),
                    "--basis-version", "b1",
                    "--mode", "clean_context",
                    "--judge-package-out", str(jpkg),
                ]).stdout
            )
            self.assertEqual(lk_out["lock"]["protocol"], CURRENT_PROTOCOL)
            self.assertEqual(lk_out["lock"]["rubric_version"], RUBRIC_VERSION)
            self.assertEqual(lk_out["lock"]["verification_policy"], VERIFICATION_POLICY)
            self.assertTrue(lk_out["lock"].get("rubric_sha256"))

            # Write v3 5-tier scores.json & method_review.md
            ov = _make_v2_overall_rating(score=3)
            diags = _make_v2_diagnostics()
            obs = _make_v2_observations()
            (wdir / "method_review.md").write_text(
                _render_v2_review_md(ov, diags, run_id="run_cli_a", basis_version="b1"),
                encoding="utf-8",
            )
            scored_at = parse_iso_utc(lk_out["handed_off_at"]).strftime("%Y-%m-%dT%H:%M:%SZ")
            write_json(
                wdir / "scores.json",
                {
                    "schema": SCORES_SCHEMA,
                    "protocol": CURRENT_PROTOCOL,
                    "rubric_version": RUBRIC_VERSION,
                    "case_id": "case_cli_01",
                    "run_id": "run_cli_a",
                    "edition_id": "ed_cli_01",
                    "review_batch": "cli-batch",
                    "judge_id": "judge_cli",
                    "judge_model": "test-cli-model",
                    "independence_mode": "clean_context",
                    "record_kind": "original",
                    "parent_edition_id": "",
                    "trace_observability": "partial",
                    "basis_version": "b1",
                    "basis_lock_sha256": lk_out["basis_lock_sha256"],
                    "basis_file_sha256": lk_out["lock"]["basis_sha256"],
                    "scored_at": scored_at,
                    "handoff_record": {
                        "handed_off_at": lk_out["handed_off_at"],
                        "source_context": "cli_researcher",
                        "target_context": "cli_judge",
                        "proof_type": "judge_handoff_package",
                        "basis_lock_sha256": lk_out["basis_lock_sha256"],
                        "basis_sha256": lk_out["lock"]["basis_sha256"],
                        "handoff_artifact": lk_out["judge_handoff_artifact"],
                        "handoff_artifact_sha256": lk_out["judge_handoff_sha256"],
                    },
                    "report_file": "method_review.md",
                    "basis_file": "assessment_basis.md",
                    "l2_use_limitations": ["单碳范围限制"],
                    "ratings": [ov],
                    "capability_diagnostics": diags,
                    "observations": obs,
                    "execution_hygiene": {"human_involvement": "not_reported"},
                },
            )

            # 3) check --formal
            ck_out = json.loads(_cli_bench(["check", str(wdir), "--view-dir", str(view_dir), "--formal"]).stdout)
            self.assertTrue(ck_out["ok"])
            self.assertEqual(ck_out["protocol"], CURRENT_PROTOCOL)

            # 4) seal
            sealed_dir = root / "sealed_cli"
            sl_out = json.loads(
                _cli_bench([
                    "seal", str(wdir),
                    "--out", str(sealed_dir),
                    "--view-dir", str(view_dir),
                    "--edition-id", "ed_cli_01",
                ]).stdout
            )
            self.assertTrue(sl_out["verified"])
            self.assertEqual(sl_out["protocol"], CURRENT_PROTOCOL)
            sealed_man = read_json(sealed_dir / "manifest.json")
            self.assertEqual(sealed_man["schema"], METHOD_MANIFEST_SCHEMA)
            self.assertEqual(sealed_man["verification_policy"], VERIFICATION_POLICY)
            self.assertEqual(sealed_man["rubric_sha256"], lk_out["lock"]["rubric_sha256"])

            # 5) verify
            vf_out = json.loads(_cli_bench(["verify", str(sealed_dir), "--kind", "method"]).stdout)
            self.assertTrue(vf_out["ok"])
            self.assertEqual(vf_out["protocol"], CURRENT_PROTOCOL)

            # 6) tabulate
            tab_man = root / "tab_manifest.json"
            tab_out_dir = root / "tab_cli_out"
            write_json(tab_man, {"protocol": CURRENT_PROTOCOL, "editions": [{"path": str(sealed_dir)}]})
            tb_out = json.loads(_cli_bench(["tabulate", str(tab_man), "--out", str(tab_out_dir)]).stdout)
            self.assertEqual(tb_out["schema"], TABULATE_SCHEMA)
            self.assertEqual(tb_out["protocol"], CURRENT_PROTOCOL)
            self.assertNotIn("exploratory_bradley_terry", tb_out)
            for fn in ("original_method_scores.csv", "capability_diagnostics.csv", "observations_summary.csv", "benchmark_summary.md", "benchmark_report.html"):
                self.assertTrue((tab_out_dir / fn).is_file(), f"missing {fn}")

            # 7) Tamper rejection via independent verify
            (sealed_dir / "method_review.md").write_text("tampered content\n", encoding="utf-8")
            vf_bad = _cli_bench(["verify", str(sealed_dir), "--kind", "method"], check=False)
            self.assertNotEqual(vf_bad.returncode, 0)
            bad_doc = json.loads(vf_bad.stdout)
            self.assertFalse(bad_doc["ok"])
            self.assertTrue(any("tampered" in e for e in bad_doc["errors"]), bad_doc["errors"])

    def test_11_v2_revision_chains_and_cross_protocol_parent_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-rev-") as td:
            root = Path(td)
            editions_dir = root / "editions"
            editions_dir.mkdir()

            # Seal original v2 edition
            w_orig, v_orig, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="rev_orig",
                case_id="case_rev",
                run_id="run_rev",
                basis_version="b1",
                edition_id="ed_rev_orig",
            )
            ed_orig = editions_dir / "ed_rev_orig"
            seal_method_evaluation(w_orig, out_dir=ed_orig, view_dir=v_orig, edition_id="ed_rev_orig")

            # Reject v1 capability aspect M2 in v2 lock revision
            w_bad_aff = root / "work_bad_aff"
            _write_v2_research_and_basis(w_bad_aff, v_orig, run_id="run_rev", basis_version="b2")
            with self.assertRaises(ValueError):
                lock_assessment_basis(
                    w_bad_aff,
                    view_manifest_path=v_orig / "view_manifest.json",
                    basis_version="b2",
                    parent_lock_path=ed_orig / "evidence/basis.lock.json",
                    revision_reason="bad aspect test",
                    diff_summary="attempting M2 under v2",
                    affected_aspects=["M2"],
                )

            # Valid evidence_revised with affected_aspects=["overall"]
            w_evr, v_evr, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="rev_evr",
                case_id="case_rev",
                run_id="run_rev",
                basis_version="b2",
                record_kind="evidence_revised",
                parent_edition_id="ed_rev_orig",
                parent_lock_path=ed_orig / "evidence/basis.lock.json",
                affected_aspects=("overall",),
                overall_rating=_make_v2_overall_rating(score=2),
                edition_id="ed_rev_evr",
            )
            ed_evr = editions_dir / "ed_rev_evr"
            seal_method_evaluation(w_evr, out_dir=ed_evr, view_dir=v_evr, edition_id="ed_rev_evr", parent_edition=ed_orig)
            ver_evr = verify_method_bundle(ed_evr)
            self.assertTrue(ver_evr["ok"], ver_evr["errors"])
            self.assertEqual(ver_evr["protocol"], CURRENT_PROTOCOL)

            # Valid r11_calibrated with affected_aspects=["overall"]
            w_r11, v_r11, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="rev_r11",
                case_id="case_rev",
                run_id="run_rev",
                basis_version="b3",
                record_kind="r11_calibrated",
                parent_edition_id="ed_rev_orig",
                parent_lock_path=ed_orig / "evidence/basis.lock.json",
                affected_aspects=("overall",),
                overall_rating=_make_v2_overall_rating(score=1),
                edition_id="ed_rev_r11",
            )
            ed_r11 = editions_dir / "ed_rev_r11"
            seal_method_evaluation(w_r11, out_dir=ed_r11, view_dir=v_r11, edition_id="ed_rev_r11", parent_edition=ed_orig)
            ver_r11 = verify_method_bundle(ed_r11)
            self.assertTrue(ver_r11["ok"], ver_r11["errors"])
            self.assertEqual(ver_r11["protocol"], CURRENT_PROTOCOL)

            # Cross-protocol parent revision (/1 parent with /2 child) rejected at lock time
            ed_v1_parent = _unsupported_copy(ed_orig, root / "v1_parent")
            w_cross = root / "work_cross_parent"
            _write_v2_research_and_basis(w_cross, v_orig, run_id="run_rev", basis_version="b4")
            with self.assertRaises(ValueError):
                lock_assessment_basis(
                    w_cross,
                    view_manifest_path=v_orig / "view_manifest.json",
                    basis_version="b4",
                    parent_lock_path=ed_v1_parent / "evidence/basis.lock.json",
                    revision_reason="cross-protocol revision attempt",
                    diff_summary="mixing v1 parent into v2 child",
                    affected_aspects=["overall"],
                )

            # Also rejected at verify_method_bundle if manifest.parent is tampered to point at /1 sibling
            shutil.copytree(ed_v1_parent, editions_dir / "ed_v1_sib")
            ed_tamp = editions_dir / "ed_rev_cross_tamp"
            shutil.copytree(ed_evr, ed_tamp)
            tman = read_json(ed_tamp / "manifest.json")
            tman["parent"] = {
                "directory": "ed_v1_sib",
                "manifest_sha256": sha256_file(editions_dir / "ed_v1_sib/manifest.json"),
            }
            write_json(ed_tamp / "manifest.json", tman)
            ver_tamp = verify_method_bundle(ed_tamp)
            self.assertFalse(ver_tamp["ok"])
            self.assertTrue(any("protocol" in e for e in ver_tamp["errors"]), ver_tamp["errors"])

    def test_12_open_scope_comparison_seal_verify_and_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-cmp-") as td:
            root = Path(td)
            wa, va, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cmp_a",
                case_id="case_open_cmp",
                run_id="run_open_a",
                commission=COMMISSION_V2_OPEN,
                overall_rating=_make_v2_overall_rating(score=3),
                edition_id="ed_open_a",
            )
            wb, vb, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cmp_b",
                case_id="case_open_cmp",
                run_id="run_open_b",
                commission=COMMISSION_V2_OPEN,
                overall_rating=_make_v2_overall_rating(score=2),
                edition_id="ed_open_b",
            )
            sa, sb = root / "sa", root / "sb"
            seal_method_evaluation(wa, out_dir=sa, view_dir=va, edition_id="ed_open_a")
            seal_method_evaluation(wb, out_dir=sb, view_dir=vb, edition_id="ed_open_b")

            comp_md = (
                "# 开放委托同案比较\n\n"
                "## 问题 1 {#q1}\n- 共表 900 kWh 电炉分摊对排序的决定性影响对比。\n\n"
                "## 问题 2 {#q2}\n- ZTA-80 抛光与 EOL 边界完整性差异对比。\n\n"
                "## 问题 3 {#q3}\n- SIC-HF 未交付产品在企业分母中的透明披露对比。\n\n"
                "## 结论 {#conclusion}\n- 两者在核心问题上呈现显著差异，综合判定为有界优势。\n"
            )
            base_cmp: Dict[str, Any] = {
                "schema": COMPARISON_SCHEMA,
                "protocol": CURRENT_PROTOCOL,
                "case_id": "case_open_cmp",
                "common_commission": {
                    "mandatory_products": [],
                    "mandatory_claims": [],
                    "required_indicators": ["GWP100"],
                },
                "compared_editions": [
                    {"run_id": "run_open_a", "edition_id": "ed_open_a", "edition_path": str(sa), "manifest_sha256": sha256_file(sa / "manifest.json")},
                    {"run_id": "run_open_b", "edition_id": "ed_open_b", "edition_path": str(sb), "manifest_sha256": sha256_file(sb / "manifest.json")},
                ],
                "compared_questions": [
                    {"id": "Q1", "question": "共表电炉分摊边界是否支持跨产品排序", "provenance": "method_discovery", "report_ref": "comparison.md#q1"},
                    {"id": "Q2", "question": "ZTA-80 抛光与 EOL 缺失是否守恒闭环", "provenance": "enterprise_physics", "report_ref": "comparison.md#q2"},
                    {"id": "Q3", "question": "未交付产品是否从企业分母静默移除", "provenance": "reviewer", "report_ref": "comparison.md#q3"},
                ],
                "pairwise_outcomes": [
                    {"run_a": "run_open_a", "run_b": "run_open_b", "outcome": "mixed_strengths", "summary": "A 在边界透明上占优，B 在分摊讨论上更细。", "report_ref": "comparison.md#conclusion"},
                ],
                "r11_discoveries": [
                    {"kind": "new_fact", "summary": "合并两法原件确定 1 号电炉总表 900 kWh。", "report_ref": "comparison.md#q1"},
                ],
                "shared_blind_spots": ["两法均未取得抛光工序分表实测。"],
                "conclusion": "mixed_no_unified_ranking",
                "conclusion_summary": "两者各有优势，不强行制造排名。",
                "report_ref": "comparison.md#conclusion",
            }

            # 1) Missing compared_questions under open scope is rejected
            c_no_q = root / "cmp_no_q"
            c_no_q.mkdir()
            (c_no_q / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_no_q = copy.deepcopy(base_cmp)
            doc_no_q.pop("compared_questions")
            write_json(c_no_q / "comparison.json", doc_no_q)
            ver_no_q = verify_comparison_bundle(c_no_q)
            self.assertFalse(ver_no_q["ok"])
            self.assertTrue(any("compared_questions" in e for e in ver_no_q["errors"]), ver_no_q["errors"])

            for patch_comm in ({"mandatory_products": ["invented"], "mandatory_claims": ["unrequested"]},
                               {"evaluated_denominator_claims": ["invented"]},
                               {"required_indicators": ["GWP100", "invented"]},
                               {"scope_status": {"products": "specified"}}):
                doc = copy.deepcopy(base_cmp)
                doc["common_commission"].update(patch_comm)
                write_json(c_no_q / "comparison.json", doc)
                self.assertFalse(verify_comparison_bundle(c_no_q)["ok"], patch_comm)
            doc_no_q["common_commission"].update(mandatory_products=["invented"], mandatory_claims=["unrequested"])
            write_json(c_no_q / "comparison.json", doc_no_q)
            with self.assertRaises(ValueError):
                seal_comparison_bundle(c_no_q)

            # 2) Valid open-scope comparison with compared_questions & GWP100 seals and verifies
            c_ok = root / "cmp_ok"
            c_ok.mkdir()
            (c_ok / "comparison.md").write_text(comp_md, encoding="utf-8")
            write_json(c_ok / "comparison.json", base_cmp)
            ver_ok = verify_comparison_bundle(c_ok)
            self.assertTrue(ver_ok["ok"], ver_ok["errors"])
            seal_comparison_bundle(c_ok)
            ver_sealed = verify_comparison_bundle(c_ok, require_seal=True)
            self.assertTrue(ver_sealed["ok"], ver_sealed["errors"])
            self.assertEqual(ver_sealed["protocol"], CURRENT_PROTOCOL)

            # 2a) Validate all 5 non-forced pairwise outcomes + reject invalid/duplicate/fault-counting R11
            for valid_out in ("run_a_better", "run_b_better", "substantially_equivalent", "mixed_strengths", "insufficient_evidence"):
                c_pw = root / f"cmp_pw_{valid_out}"
                c_pw.mkdir()
                (c_pw / "comparison.md").write_text(comp_md, encoding="utf-8")
                dpw = copy.deepcopy(base_cmp)
                dpw["pairwise_outcomes"][0]["outcome"] = valid_out
                write_json(c_pw / "comparison.json", dpw)
                self.assertTrue(verify_comparison_bundle(c_pw)["ok"], valid_out)
            for bad_tag, patch_fn in (
                ("bad_pw_outcome", lambda d: d["pairwise_outcomes"][0].__setitem__("outcome", "forced_rank_1")),
                ("dup_pw", lambda d: d["pairwise_outcomes"].append({"run_a": "run_open_b", "run_b": "run_open_a", "outcome": "substantially_equivalent", "summary": "dup"})),
                ("r11_fault_count", lambda d: d["r11_discoveries"][0].__setitem__("fault_count", 5)),
            ):
                c_bp = root / f"cmp_{bad_tag}"
                c_bp.mkdir()
                (c_bp / "comparison.md").write_text(comp_md, encoding="utf-8")
                dbp = copy.deepcopy(base_cmp)
                patch_fn(dbp)
                write_json(c_bp / "comparison.json", dbp)
                self.assertFalse(verify_comparison_bundle(c_bp)["ok"], bad_tag)

            # 2b) Comparison-relative edition_path (../../ed_*) verifies both standalone and via dict-manifest tabulate
            c_rel = root / "comparisons" / "cmp_rel"
            c_rel.mkdir(parents=True)
            (c_rel / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_rel = copy.deepcopy(base_cmp)
            doc_rel["compared_editions"][0]["edition_path"] = f"../../{sa.name}"
            doc_rel["compared_editions"][1]["edition_path"] = f"../../{sb.name}"
            write_json(c_rel / "comparison.json", doc_rel)
            seal_comparison_bundle(c_rel)
            self.assertTrue(verify_comparison_bundle(c_rel, require_seal=True)["ok"])
            tab_rel = tabulate_method_evaluations(
                {
                    "protocol": CURRENT_PROTOCOL,
                    "editions": [{"path": str(sa)}, {"path": str(sb)}],
                    "comparisons": [{"path": str(c_rel)}],
                },
                out_dir=root / "tab_rel_cmp",
            )
            self.assertEqual(tab_rel["counts"]["comparisons"], 1)
            self.assertEqual(tab_rel["counts"]["pairwise_outcomes"], 1)
            self.assertEqual(tab_rel["counts"]["r11_discoveries"], 2)
            self.assertTrue((root / "tab_rel_cmp/pairwise_outcomes.csv").is_file())
            self.assertTrue((root / "tab_rel_cmp/benchmark_report.html").is_file())
            self.assertNotIn("exploratory_bradley_terry", tab_rel)
            # Optional exploratory BT when explicitly requested: non-decisive mixed_strengths -> not_estimable with small-sample caveat
            tab_bt = tabulate_method_evaluations(
                {
                    "protocol": CURRENT_PROTOCOL,
                    "editions": [{"path": str(sa)}, {"path": str(sb)}],
                    "comparisons": [{"path": str(c_rel)}],
                },
                out_dir=root / "tab_rel_bt",
                exploratory_bt=True,
            )
            self.assertTrue(tab_bt["exploratory_bradley_terry"]["exploratory_only"])
            self.assertEqual(tab_bt["exploratory_bradley_terry"]["status"], "not_estimable")
            self.assertIn("small_sample", tab_bt["exploratory_bradley_terry"]["caveat"])
            # Connected decisive win graph produces exploratory MLE tagged exploratory_only=True
            bt_est = compute_exploratory_bradley_terry([
                {"case_id": "c1", "method_a": "M1", "method_b": "M2", "outcome": "run_a_better"},
                {"case_id": "c2", "method_a": "M1", "method_b": "M2", "outcome": "run_b_better"},
                {"case_id": "c2", "method_a": "M1", "method_b": "M2", "outcome": "substantially_equivalent"},
            ])
            self.assertEqual(bt_est["status"], "estimated_exploratory")
            self.assertTrue(bt_est["exploratory_only"])
            self.assertEqual(bt_est["n_decisive_pairs"], 2)
            self.assertEqual(bt_est["n_non_decisive_pairs"], 1)

            # 2a) Post-seal timestamp enforcement on comparison.json#/compared_at & comparison.manifest.json#/sealed_at
            c_ts = root / "cmp_ts"
            c_ts.mkdir()
            (c_ts / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_ts = copy.deepcopy(base_cmp)
            doc_ts["compared_at"] = "2020-01-01T00:00:00Z"
            write_json(c_ts / "comparison.json", doc_ts)
            ver_pre = verify_comparison_bundle(c_ts)
            self.assertFalse(ver_pre["ok"])
            self.assertTrue(any("precedes compared edition seal" in e for e in ver_pre["errors"]), ver_pre["errors"])
            doc_ts["compared_at"] = "2099-01-01T00:00:00Z"
            write_json(c_ts / "comparison.json", doc_ts)
            seal_comparison_bundle(c_ts)
            self.assertTrue(verify_comparison_bundle(c_ts, require_seal=True)["ok"])
            cman_ts = read_json(c_ts / "comparison.manifest.json")
            cman_ts["sealed_at"] = "2020-01-01T00:00:00Z"
            write_json(c_ts / "comparison.manifest.json", cman_ts)
            ver_pre_seal = verify_comparison_bundle(c_ts, require_seal=True)
            self.assertFalse(ver_pre_seal["ok"])
            self.assertTrue(any("precedes compared edition seal" in e for e in ver_pre_seal["errors"]), ver_pre_seal["errors"])

            # 2b) Invalid compared_questions provenance or broken report_ref rejected
            for bad_q_tag, q_patch in (
                ("bad_prov", {"provenance": "invented_provenance"}),
                ("no_anchor", {"report_ref": "no-such-file.md"}),
                ("bad_qref", {"report_ref": "comparison.md#nonexistent_q"}),
            ):
                c_bq = root / f"cmp_{bad_q_tag}"
                c_bq.mkdir()
                (c_bq / "comparison.md").write_text(comp_md, encoding="utf-8")
                doc_bq = copy.deepcopy(base_cmp)
                doc_bq["compared_questions"][0].update(q_patch)
                write_json(c_bq / "comparison.json", doc_bq)
                self.assertFalse(verify_comparison_bundle(c_bq)["ok"], bad_q_tag)

            # 3) Secretly dropping specified required_indicators ("GWP100") is rejected
            for tag, ind_patch in (
                ("drop_req_ind", {"required_indicators": []}),
                ("drop_eval_ind", {"required_indicators": ["GWP100"], "evaluated_denominator_indicators": ["EF3.1"]}),
            ):
                c_ind = root / f"cmp_{tag}"
                c_ind.mkdir()
                (c_ind / "comparison.md").write_text(comp_md, encoding="utf-8")
                doc_ind = copy.deepcopy(base_cmp)
                doc_ind["common_commission"].update(ind_patch)
                write_json(c_ind / "comparison.json", doc_ind)
                ver_ind = verify_comparison_bundle(c_ind)
                self.assertFalse(ver_ind["ok"], tag)
                self.assertTrue(any("required_indicators dropped: GWP100" in e for e in ver_ind["errors"]), ver_ind["errors"])

            # 4) Mixing /1 and /2 editions in comparison is rejected
            s_v1 = _unsupported_copy(sb, root / "cmp_v1")
            c_mix = root / "cmp_mix"
            c_mix.mkdir()
            (c_mix / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_mix = copy.deepcopy(base_cmp)
            doc_mix["compared_editions"][1] = {
                "edition_path": str(s_v1),
                "manifest_sha256": sha256_file(s_v1 / "manifest.json"),
            }
            write_json(c_mix / "comparison.json", doc_mix)
            ver_mix = verify_comparison_bundle(c_mix)
            self.assertFalse(ver_mix["ok"])
            self.assertTrue(any("protocol" in e for e in ver_mix["errors"]), ver_mix["errors"])

    def test_13_cross_case_synthesis_v2_and_mixed_protocol_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-syn-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="syn1", case_id="case_s1", run_id="run_s1", edition_id="ed_s1")
            w2, v2, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="syn2", case_id="case_s2", run_id="run_s2", edition_id="ed_s2")
            s1, s2 = root / "s1", root / "s2"
            seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_s1")
            seal_method_evaluation(w2, out_dir=s2, view_dir=v2, edition_id="ed_s2")

            # Valid v2 synthesis across 2 distinct cases with method_groups (dict form)
            syn_ok = root / "syn_ok"
            syn_ok.mkdir()
            (syn_ok / "synthesis.md").write_text("# 跨案例方法综合\n两案均暴露共表与边界敏感性，附反例说明。\n", encoding="utf-8")
            write_json(
                syn_ok / "synthesis.json",
                {
                    "schema": SYNTHESIS_SCHEMA,
                    "protocol": CURRENT_PROTOCOL,
                    "cases": [{"case_id": "case_s1"}, {"case_id": "case_s2"}],
                    "edition_refs": [
                        {"edition_path": str(s1), "edition_id": "ed_s1", "cross_case_method_key": "method_family_X"},
                        {"edition_path": str(s2), "edition_id": "ed_s2", "cross_case_method_key": "method_family_X"},
                    ],
                    "method_groups": {"method_family_X": ["ed_s1", "ed_s2"]},
                    "counterexamples": [{"case_id": "case_s2", "summary": "边界反例"}],
                    "confounding_and_limits": "N=2 独立案例，不做跨企业均分排名。",
                },
            )
            ver_ok = verify_synthesis_bundle(syn_ok)
            self.assertTrue(ver_ok["ok"], ver_ok["errors"])
            self.assertEqual(ver_ok["protocol"], CURRENT_PROTOCOL)
            self.assertEqual(ver_ok["case_count"], 2)

            original = read_json(syn_ok / "synthesis.json")
            actual = read_json(s1 / "scores.json")
            first = actual["ratings"][0]
            for changes in ({"edition_id": "unknown"}, {"edition_id": "ed_s2"}, {"run_id": "other"},
                            {"judge_id": "other"}, {"overall_score": 4 if first["score"] != 4 else 0},
                            {"overall_status": "U"}, {"record_kind": "evidence_revised"}):
                modified = copy.deepcopy(original)
                modified["cases"][0].update({"edition_id": "ed_s1", "judge_id": actual["judge_id"],
                                              "overall_score": first["score"], "overall_status": first["status"]})
                write_json(syn_ok / "synthesis.json", modified)
                self.assertTrue(verify_synthesis_bundle(syn_ok)["ok"])
                modified["cases"][0].update(changes)
                write_json(syn_ok / "synthesis.json", modified)
                self.assertFalse(verify_synthesis_bundle(syn_ok)["ok"], changes)
            for change in ({"report_ref": "synthesis.md#missing"}, {"method_group_key": "wrong"}):
                write_json(syn_ok / "synthesis.json", {**original, **change})
                self.assertFalse(verify_synthesis_bundle(syn_ok)["ok"], change)

            # Valid v2 synthesis with list-form method_groups
            syn_list = root / "syn_list"
            syn_list.mkdir()
            (syn_list / "synthesis.md").write_text("# 跨案例综合（列表分组）\n说明。\n", encoding="utf-8")
            write_json(
                syn_list / "synthesis.json",
                {
                    "schema": SYNTHESIS_SCHEMA,
                    "protocol": CURRENT_PROTOCOL,
                    "cases": [{"case_id": "case_s1"}, {"case_id": "case_s2"}],
                    "edition_refs": [{"edition_path": str(s1)}, {"edition_path": str(s2)}],
                    "method_groups": [{"cross_case_method_key": "method_family_X", "edition_ids": ["ed_s1", "ed_s2"]}],
                },
            )
            self.assertTrue(verify_synthesis_bundle(syn_list)["ok"])

            # Mixing /2 and /3 editions in synthesis must be rejected
            s_v1 = _unsupported_copy(s2, root / "syn_v1")
            for tag, proto_val in (("mix_declared_v3", CURRENT_PROTOCOL), ("mix_omitted_proto", None)):
                syn_mix = root / f"syn_{tag}"
                syn_mix.mkdir()
                (syn_mix / "synthesis.md").write_text("# 混装协议测试\n不应通过。\n", encoding="utf-8")
                sdoc: Dict[str, Any] = {
                    "schema": SYNTHESIS_SCHEMA,
                    "cases": [{"case_id": "case_s1"}, {"case_id": "case_s2"}],
                    "edition_refs": [{"edition_path": str(s1)}, {"edition_path": str(s_v1)}],
                }
                if proto_val is not None:
                    sdoc["protocol"] = proto_val
                write_json(syn_mix / "synthesis.json", sdoc)
                ver_mix = verify_synthesis_bundle(syn_mix)
                self.assertFalse(ver_mix["ok"], tag)
                self.assertTrue(any("protocol" in e for e in ver_mix["errors"]), ver_mix["errors"])

    def test_open_indicator_needs_a_real_question(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            comm = copy.deepcopy(COMMISSION_V2_SPECIFIED)
            comm["required_indicators"] = []
            comm["scope_status"]["indicators"] = "open"
            refs = []
            for t in ("a", "b"):
                w, v, _ = _build_v2_work_dir(d, self._l2_report_dir, tag=t, run_id=t, commission=comm, edition_id=t)
                seal_method_evaluation(w, out_dir=d / t, view_dir=v, edition_id=t)
                refs.append({"edition_path": t})
            (d / "comparison.md").write_text("## Comparison {#q1}\nScope of the supporting evidence.\n")
            doc = {
                "schema": COMPARISON_SCHEMA, "protocol": CURRENT_PROTOCOL, "compared_editions": refs,
                "common_commission": {"mandatory_products": comm["required_products"],
                                      "mandatory_claims": [c["id"] for c in comm["mandatory_claims"]]},
                "conclusion": "insufficient_evidence", "conclusion_summary": "No independent cases.",
            }
            write_json(d / "comparison.json", doc)
            self.assertFalse(verify_comparison_bundle(d)["ok"])
            doc["compared_questions"] = [{"id": "Q", "question": "Which results survive?", "provenance": "reviewer",
                                            "report_ref": "comparison.md#q1"}]
            write_json(d / "comparison.json", doc)
            result = verify_comparison_bundle(d)
            self.assertTrue(result["ok"], result["errors"])

    def test_cross_case_agreement_invariant_under_anonymous_renaming(self) -> None:
        def pair(case, method, scores):
            return [{"case_id": case, "run_id": method, "cross_case_method_key": method,
                     "materials_sha256": case + method, "judge_id": judge, "rubric_version": RUBRIC_VERSION,
                     "overall": {"status": "rated", "score": value},
                     "capability_diagnostics": {c: {"state": "solid"} for c in CAPABILITY_DIAGNOSTIC_KEYS}}
                    for judge, value in zip(("J1", "J2"), scores)]

        rows = pair("C1", "a", (1, 1)) + pair("C1", "b", (1, 3)) + pair("C2", "a", (3, 3))
        def cross(data):
            return [r for r in compute_inter_rater_summary(data) if r["level"] == "cross_case"]

        first = cross(rows)
        self.assertEqual(len(first), 1)
        self.assertEqual((first[0]["cross_case_method_key"], first[0]["exact_match"], first[0]["weighted_kappa"]),
                         ("a", 1.0, 1.0))
        renamed = [{**r, "run_id": {"a": "b", "b": "a"}[r["run_id"]]} if r["case_id"] == "C1" else r for r in rows]
        self.assertEqual(cross(renamed[::-1]), first)
        other = [{**r, "run_id": "repeat"} for r in rows[:2]]
        duplicated = compute_inter_rater_summary(rows + other)
        self.assertEqual(len(duplicated), 4)
        self.assertTrue(all(r["pooling"] == "repeated_case" for r in duplicated if r["cross_case_method_key"] == "a"))
        self.assertEqual(cross([{**r, "cross_case_method_key": ""} for r in rows]), [])
        self.assertEqual(cross(rows + [{**r, "record_kind": "evidence_revised"} for r in other]), first)
        self.assertEqual(cross(rows[:4] + [{**r, "rubric_sha256": "other"} for r in rows[4:]]), [])
        missing = rows[:4] + [rows[4], {**rows[5], "overall": {"status": "U", "score": None}}]
        limited = cross(missing)[0]
        self.assertEqual((limited["n_rated_pairs"], limited["missing_disagreement"], limited["weighted_kappa"]),
                         (1, 1, None))

    def test_14_tabulate_v2_mixed_rejected_csv_schemas_and_inter_rater_kappa(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-tab-") as td:
            root = Path(td)

            # Case 1: 2 independent judges on same locked basis (judge_a=2.7, judge_b=3.0)
            obs_a = [
                {
                    "unit": "排序声明",
                    "root": "kiln_shared_meter",
                    "relation": "claim_support",
                    "state": "unsupported_overclaim",
                    "ref": "judges/judge_a/method_review.md#obs_notes",
                    "findings": ["F02", "F03"],
                },
                {
                    "unit": "ZTA-80 边界声明",
                    "root": "zta_polish_eol",
                    "relation": "claim_support",
                    "state": "unsupported_overclaim",
                    "ref": "judges/judge_a/method_review.md#obs_notes",
                    "findings": ["F02"],
                },
            ]
            obs_b = [
                {
                    "unit": "排序声明",
                    "root": "kiln_shared_meter",
                    "relation": "claim_support",
                    "state": "unsupported_overclaim",
                    "ref": "judges/judge_b/method_review.md#obs_notes",
                    "findings": ["F02", "F03"],
                },
                {
                    "unit": "厂区电力总账",
                    "root": "plant_power_balance",
                    "relation": "enterprise_linkage",
                    "state": "supported",
                    "ref": "judges/judge_b/method_review.md#obs_notes",
                    "findings": ["F01"],
                },
            ]
            w_c1, v_c1, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="tab_c1",
                case_id="case_ir_01",
                run_id="run_ir_1",
                edition_id="ed_ir_c1",
                multi_judges=[
                    {"judge_id": "judge_a", "score": 3, "observations": obs_a},
                    {"judge_id": "judge_b", "score": 4, "observations": obs_b},
                ],
            )
            ed_c1 = root / "ed_ir_c1"
            seal_method_evaluation(w_c1, out_dir=ed_c1, view_dir=v_c1, edition_id="ed_ir_c1")

            # 1) Mixing /2 and /3 editions in tabulate raises ValueError and writes no output dir
            ed_v1 = _unsupported_copy(ed_c1, root / "tab_v1")
            with self.assertRaisesRegex(ValueError, "protocol"):
                tabulate_method_evaluations(
                    {"editions": [{"path": str(ed_c1)}, {"path": str(ed_v1)}]},
                    out_dir=root / "tab_mix_fail",
                )
            self.assertFalse((root / "tab_mix_fail").exists())

            # 2) Single-case tabulate: check CSV schemas, pure counts, and single_run_no_kappa
            out_single = root / "tab_single"
            tab1 = tabulate_method_evaluations(
                {"protocol": CURRENT_PROTOCOL, "editions": [{"path": str(ed_c1), "cross_case_method_key": "M_X"}]},
                out_dir=out_single,
            )
            self.assertEqual(tab1["protocol"], CURRENT_PROTOCOL)

            # Verify original_method_scores.csv columns (no M1-M6, no adjacent_lower/higher)
            with (out_single / "original_method_scores.csv").open(encoding="utf-8", newline="") as f:
                score_reader = csv.DictReader(f)
                score_cols = list(score_reader.fieldnames or [])
                score_rows = list(score_reader)
            self.assertEqual(len(score_rows), 2)
            self.assertNotIn("M1_score", score_cols)
            self.assertNotIn("adjacent_lower", score_cols)
            self.assertNotIn("adjacent_higher", score_cols)
            self.assertNotIn("descriptive_m1_m6_mean_non_ranking", score_cols)
            self.assertIn("overall_score", score_cols)
            self.assertEqual(score_rows[0]["overall_score"], "3")
            for cap in CAPABILITY_DIAGNOSTIC_KEYS:
                self.assertIn(f"diag_{cap}", score_cols)

            # Verify capability_diagnostics.csv
            with (out_single / "capability_diagnostics.csv").open(encoding="utf-8", newline="") as f:
                diag_rows = list(csv.DictReader(f))
            self.assertEqual(len(diag_rows), 2 * len(CAPABILITY_DIAGNOSTIC_KEYS))
            self.assertEqual({r["capability"] for r in diag_rows}, set(CAPABILITY_DIAGNOSTIC_KEYS))

            # Verify observations_summary.csv (pure counts, exact header & deduplicated run/root counts)
            with (out_single / "observations_summary.csv").open(encoding="utf-8", newline="") as f:
                obs_reader = csv.DictReader(f)
                self.assertEqual(
                    list(obs_reader.fieldnames or []),
                    ["relation", "state", "observation_count", "unique_run_count", "unique_root_count"],
                )
                obs_rows = {(r["relation"], r["state"]): r for r in obs_reader}
            self.assertEqual(obs_rows[("claim_support", "unsupported_overclaim")]["observation_count"], "3")
            self.assertEqual(obs_rows[("claim_support", "unsupported_overclaim")]["unique_run_count"], "1")
            self.assertEqual(obs_rows[("claim_support", "unsupported_overclaim")]["unique_root_count"], "2")
            self.assertEqual(obs_rows[("enterprise_linkage", "supported")]["observation_count"], "1")
            self.assertEqual(obs_rows[("enterprise_linkage", "supported")]["unique_run_count"], "1")
            self.assertEqual(obs_rows[("enterprise_linkage", "supported")]["unique_root_count"], "1")

            with (out_single / "observation_evidence.csv").open(encoding="utf-8", newline="") as f:
                raw = list(csv.DictReader(f))
            self.assertEqual(len(raw), tab1["counts"]["total_observations"])
            self.assertTrue(all(r["in_original_summary"] == "True" for r in raw))
            self.assertEqual(raw[0]["manifest_sha256"], sha256_file(ed_c1 / "manifest.json"))
            self.assertTrue(raw[0]["research_refs"].startswith("research.md#"))
            self.assertIn("#", raw[0]["report_ref"])
            self.assertIn("#overall", score_rows[0]["basis_ref"])
            self.assertIn("#overall", score_rows[0]["report_ref"])
            self.assertTrue(score_rows[0]["decisive_evidence"].startswith("research.md#"))

            # Verify single-case inter-rater summary: weighted_kappa is None & single_run_no_kappa
            self.assertEqual(len(tab1["inter_rater_summary"]), 1)
            ir1 = tab1["inter_rater_summary"][0]
            self.assertEqual(ir1["level"], "run_pair")
            self.assertIsNone(ir1["weighted_kappa"])
            self.assertEqual(ir1["kappa_caveat"], "single_run_no_kappa")
            self.assertEqual(ir1["overall_step_diff"], 1)
            self.assertFalse(ir1["exact_match"])
            self.assertTrue(ir1["adjacent_match"])

            # 3) Second independent case with same judge pair (judge_a=1, judge_b=2) -> cross_case 5-pt linear weighted kappa
            w_c2, v_c2, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="tab_c2",
                case_id="case_ir_02",
                run_id="run_ir_2",
                edition_id="ed_ir_c2",
                multi_judges=[
                    {"judge_id": "judge_a", "score": 1, "observations": []},
                    {"judge_id": "judge_b", "score": 2, "observations": []},
                ],
            )
            ed_c2 = root / "ed_ir_c2"
            seal_method_evaluation(w_c2, out_dir=ed_c2, view_dir=v_c2, edition_id="ed_ir_c2")

            # A synthesis may link the edition as a whole but cannot attribute a score to an unspecified judge.
            syn = root / "multiple_judges"
            syn.mkdir()
            (syn / "synthesis.md").write_text("## 同案分歧 {#differences}\n对比两位评审的意见。\n", encoding="utf-8")
            doc = {"schema": SYNTHESIS_SCHEMA, "protocol": CURRENT_PROTOCOL,
                   "cases": [{"case_id": "case_ir_01", "edition_id": ed_c1.name, "overall_score": 3},
                             {"case_id": "case_ir_02", "edition_id": ed_c2.name}],
                   "report_ref": "synthesis.md#differences",
                   "edition_refs": [{"edition_path": str(d), "edition_id": d.name} for d in (ed_c1, ed_c2)],
                   "counterexamples": [], "confounding_and_limits": "同一试件，仅检验索引。"}
            write_json(syn / "synthesis.json", doc)
            self.assertFalse(verify_synthesis_bundle(syn)["ok"])
            doc["cases"][0]["judge_id"] = "judge_a"
            write_json(syn / "synthesis.json", doc)
            verified = verify_synthesis_bundle(syn)
            self.assertTrue(verified["ok"], verified["errors"])

            out_two = root / "tab_two_cases"
            tab2 = tabulate_method_evaluations(
                {
                    "protocol": CURRENT_PROTOCOL,
                    "editions": [
                        {"path": str(ed_c1), "cross_case_method_key": "M_X"},
                        {"path": str(ed_c2), "cross_case_method_key": "M_X"},
                    ],
                },
                out_dir=out_two,
            )
            run_ir = [r for r in tab2["inter_rater_summary"] if r["level"] == "run_pair"]
            cross_ir = [r for r in tab2["inter_rater_summary"] if r["level"] == "cross_case"]
            self.assertEqual(len(run_ir), 2)
            self.assertTrue(all(r["weighted_kappa"] is None and r["kappa_caveat"] == "single_run_no_kappa" for r in run_ir))
            self.assertEqual(len(cross_ir), 1)
            cc = cross_ir[0]
            self.assertEqual(cc["level"], "cross_case")
            self.assertEqual(cc["n_cases"], 2)
            self.assertEqual(cc["kappa_weights"], "linear_5pt_ordinal")
            self.assertAlmostEqual(cc["weighted_kappa"], 0.3333, places=4)
            self.assertEqual(cc["kappa_caveat"], "small_sample_not_calibrated")
            self.assertEqual(cc["confusion_counts"], {"1->2": 1, "3->4": 1})
            self.assertTrue((out_two / "inter_rater_summary.csv").is_file())
            with (out_two / "inter_rater_summary.csv").open(encoding="utf-8", newline="") as f:
                ir_csv_rows = list(csv.DictReader(f))
            rp_rows = [r for r in ir_csv_rows if r["level"] == "run_pair"]
            cc_rows = [r for r in ir_csv_rows if r["level"] == "cross_case"]
            self.assertEqual(len(rp_rows), 2)
            self.assertEqual(len(cc_rows), 1)
            for rr in rp_rows:
                self.assertIn(rr["exact_match"], ("True", "False"))
                self.assertEqual(rr["exact_match_rate"], "")
                self.assertEqual(rr["adjacent_match_rate"], "")
                self.assertEqual(rr["missing_disagreement_count"], "")
                self.assertEqual(rr["mean_diagnostic_exact"], "")
            self.assertEqual(cc_rows[0]["exact_match"], "")
            self.assertEqual(cc_rows[0]["adjacent_match"], "")
            self.assertEqual(cc_rows[0]["missing_disagreement"], "")
            self.assertEqual(cc_rows[0]["diagnostic_exact_count"], "")
            self.assertEqual(cc_rows[0]["exact_match_rate"], "0.0")
            self.assertEqual(cc_rows[0]["adjacent_match_rate"], "1.0")
            self.assertEqual(cc_rows[0]["missing_disagreement_count"], "0")
            self.assertEqual(cc_rows[0]["mean_diagnostic_exact"], "5.0")

            # 4) same_context and simulation records excluded from inter-rater pairing
            self.assertEqual(
                compute_inter_rater_summary(
                    [
                        {"case_id": "c1", "run_id": "r1", "rubric_version": RUBRIC_VERSION, "judge_id": "ja", "simulation": True, "independence_mode": "same_context", "overall": {"status": "rated", "score": 2}},
                        {"case_id": "c1", "run_id": "r1", "rubric_version": RUBRIC_VERSION, "judge_id": "jb", "simulation": True, "independence_mode": "same_context", "overall": {"status": "rated", "score": 3}},
                        {"case_id": "c2", "run_id": "r2", "rubric_version": RUBRIC_VERSION, "judge_id": "ja", "simulation": False, "independence_mode": "same_context", "overall": {"status": "rated", "score": 2}},
                        {"case_id": "c2", "run_id": "r2", "rubric_version": RUBRIC_VERSION, "judge_id": "jb", "simulation": False, "independence_mode": "same_context", "overall": {"status": "rated", "score": 3}},
                    ]
                ),
                [],
            )
            w_sim, v_sim, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="tab_sim",
                case_id="case_sim_01",
                run_id="run_sim_1",
                edition_id="ed_sim_1",
                independence_mode="same_context",
                simulation=True,
                include_handoff=False,
                multi_judges=[
                    {"judge_id": "judge_a", "score": 2, "observations": obs_a},
                    {"judge_id": "judge_b", "overall": _make_v2_overall_rating(status="U", score=None), "observations": []},
                ],
            )
            ed_sim = root / "ed_sim_1"
            seal_method_evaluation(w_sim, out_dir=ed_sim, view_dir=v_sim, edition_id="ed_sim_1")
            tab_sim = tabulate_method_evaluations(
                {"protocol": CURRENT_PROTOCOL, "editions": [{"path": str(ed_sim)}]},
                out_dir=root / "tab_sim_out",
            )
            self.assertEqual(tab_sim["inter_rater_summary"], [])
            self.assertEqual(tab_sim["counts"]["simulated_records"], 2)
            self.assertEqual(tab_sim["counts"]["summarized_original_judgments"], 0)
            with (root / "tab_sim_out/original_method_scores.csv").open(encoding="utf-8", newline="") as stream:
                u = next(row for row in csv.DictReader(stream) if row["overall_status"] == "U")
            self.assertEqual(u["overall_score"], "")
            self.assertTrue(u["overall_status_basis"])
            self.assertEqual(tab_sim["observation_counts"], [])
            out = root / "tab_mixed_provenance"
            tab = tabulate_method_evaluations({"editions": [str(ed_sim), str(ed_c1)]}, out_dir=out)
            self.assertEqual(tab["observation_counts"], tab1["observation_counts"])
            self.assertEqual(tab["counts"]["all_observation_rows"], 6)
            with (out / "observation_evidence.csv").open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["edition_id"] for r in rows if r["in_original_summary"] == "False"],
                             ["ed_sim_1", "ed_sim_1"])


if __name__ == "__main__":
    unittest.main()
