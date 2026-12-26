"""Acceptance tests B1–B5, C1–C5, P5 & atomic regression tests for probes 02–17 (`lca-bench-method/1`)."""

import copy
import csv
from datetime import timedelta
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple
import unittest

from evaluation.benchmark.io_compat import parse_iso_utc, read_json, sha256_file, write_json
from evaluation.benchmark.review import (
    BAE_CANDIDATE_SCHEMA, BENCHMARK_PROTOCOL, CALIBRATION_SCHEMA, COMPARISON_SCHEMA,
    REQUIRED_ASPECTS, RUBRIC_VERSION, SCORES_SCHEMA, SYNTHESIS_SCHEMA,
    check_method_evaluation, expected_anchor_for_score, lock_assessment_basis,
    seal_comparison_bundle, seal_method_evaluation,
    verify_bae_candidate, verify_comparison_bundle, verify_method_bundle, verify_synthesis_bundle,
)
from evaluation.benchmark.tables import TABULATE_SCHEMA, compute_inter_rater_summary, inspect_legacy_v8_table, tabulate_method_evaluations
from evaluation.benchmark.views import assemble_method_view
from examples.layer3_synthetic_inputs import _build_synthetic_l2_report, COMMISSION, SYNTH_ALIASES

REPO_ROOT = Path(__file__).resolve().parent.parent


def _cli_bench(args: List[str], *, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "evaluation", "bench", *args], cwd=str(REPO_ROOT), capture_output=True, text=True, check=check)


def _render_review_md(ratings: List[Dict[str, Any]], *, run_id: str, basis_version: str = "b1", score_override: Optional[Dict[str, float]] = None) -> str:
    lines = [f"# 独立方法评价报告（`{run_id}` · `{basis_version}`）", "", "## 执行摘要", "基于同版无分数依据与受控匿名原证的独立裁决。", ""]
    for rt in ratings:
        asp = rt["aspect"]
        lines.append(f"## {asp} {{#{asp}}}")
        if rt["status"] == "rated":
            sc = score_override.get(asp, rt["score"]) if score_override else rt["score"]
            lines.append(f"- **最终评分**：`{sc}`（锚点：`{rt['anchor']}` · 置信度：`{rt['confidence']}`）")
            lines.append(f"- **综合理由**：基于 {', '.join(rt['decisive_evidence'])} 核实事实与复算定档，附相邻档对比与改判条件。")
        else:
            lines.append(f"- **状态**：`{rt['status']}` — {rt.get('status_basis', '不可观测或不适用。')}")
        lines.append("")
    return "\n".join(lines)


def _make_rating(aspect: str, *, status: str = "rated", score: Optional[float] = 2.0, confidence: Optional[str] = "high", decisive: Optional[List[str]] = None, counter: Optional[List[str]] = None, status_basis: str = "", report_file: str = "method_review.md") -> Dict[str, Any]:
    if status == "rated":
        assert score is not None
        return {"aspect": aspect, "basis_ref": f"assessment_basis.md#{aspect}", "status": "rated", "score": score, "anchor": expected_anchor_for_score(float(score)), "confidence": confidence, "decisive_evidence": decisive if decisive is not None else ["F01"], "counter_evidence": counter if counter is not None else ["F02"], "report_ref": f"{report_file}#{aspect}"}
    return {"aspect": aspect, "basis_ref": f"assessment_basis.md#{aspect}", "status": status, "score": None, "anchor": None, "confidence": None, "status_basis": status_basis or f"{aspect} marked {status} due to observability or scope boundary.", "decisive_evidence": [], "counter_evidence": [], "report_ref": f"{report_file}#{aspect}"}


def _build_work_dir(
    root: Path, *, tag: str = "run1", case_id: str = "case_anon_01", run_id: str = "run_anon_a", basis_version: str = "b1",
    ratings: Optional[List[Dict[str, Any]]] = None, independence_mode: str = "clean_context", include_handoff: bool = True,
    include_script: bool = True, include_decisions: bool = False, record_kind: str = "original", parent_edition_id: str = "",
    l2_use_limitations: Optional[List[str]] = None, judge_id: str = "judge_01", edition_id: Optional[str] = None,
    coverage_override: Optional[List[Tuple[str, str, str]]] = None, parent_lock_path: Optional[Path] = None,
) -> Tuple[Path, Path, Dict[str, Any]]:
    rep_dir, _ = _build_synthetic_l2_report(root / f"l2_{tag}", company=f"SecretEnterprise_{tag}", study_id=f"secret-study-{tag}", include_decisions=include_decisions)
    comm = COMMISSION
    view_dir, map_path = root / f"view_{tag}", root / f"priv/map_{tag}.json"
    assemble_method_view(rep_dir, commission=comm, out_dir=view_dir, mapping_out_path=map_path, case_id=case_id, run_id=run_id, method_alias=f"method_{tag}", identity_tokens=SYNTH_ALIASES)

    af = read_json(view_dir / "l2_overview.json")["l2_audited_findings"]
    tracked = list(af["critical_items"]) + list(af["verified_positives"])
    wdir = root / f"work_{tag}"; (wdir / "evidence").mkdir(parents=True, exist_ok=True)
    (wdir / "research.md").write_text(f"# 独立研究记录（{run_id}）\n\n### F01 · 基线复算 {{#F01}}\n- AL2O3-95 闭合。\n\n### F02 · 共表与缺口 {{#F02}}\n- 共表 900 kWh、缺抛光/EOL 与 SIC-HF。\n\n### F03 · 反证 {{#F03}}\n- 存在可达排序翻转点。\n", encoding="utf-8")

    if include_script:
        sc_p, out_p = wdir / "evidence/recompute_check.py", wdir / "evidence/recompute_check_out.json"
        sc_p.write_text("import json\nprint(json.dumps({'ok': True, 'total_kwh': 900}))\n", encoding="utf-8")
        write_json(out_p, {"ok": True, "total_kwh": 900})
        write_json(wdir / "evidence/scripts_manifest.json", {"scripts": [{"id": "sc-01", "script": "evidence/recompute_check.py", "script_sha256": sha256_file(sc_p), "inputs": ["l2/tables/recomputation.csv"], "method": "Linear check", "output": "evidence/recompute_check_out.json", "output_sha256": sha256_file(out_p), "finding_ids": ["F01", "F02"]}]})

    cov_lines = ["## 重要事项覆盖清点 {#coverage}", "", "| ID | 处置状态 | 说明 |", "|---|---|---|"]
    if coverage_override is not None:
        cov_lines += [f"| `{iid}` | `{disp}` | {note} |" for iid, disp, note in coverage_override]
    else:
        for it in tracked:
            iid = it["id"]
            if iid in ("sig-al2o3-kiln", "ok-al2o3-c2g", "ent-power-reconcile"):
                cov_lines.append(f"| `{iid}` | `investigated` | 见 F01：正向复算闭合 |")
            elif iid in ("omit-zta-polish-eol", "undeliv-sic", "undelivered:SIC-HF"):
                cov_lines.append(f"| `{iid}` | `merged_root_cause` | 见 F02：归并至边界缺失与未交付根因 |")
            else:
                cov_lines.append(f"| `{iid}` | `investigated` | 见 F02、F03：共表冲突与比较反驳 |")
    basis_blocks = [f"# 无分数评分依据（`{run_id}` · `{basis_version}`）", "", "仅陈述核实事实与判断边界，不含任何 Layer 3 建议档位或排名。", "", *cov_lines, ""]
    for asp in REQUIRED_ASPECTS:
        basis_blocks += [f"## {asp} {{#{asp}}}", "- 核实事实见 F01–F03，判断边界与改判条件已明示。", ""]
    (wdir / "assessment_basis.md").write_text("\n".join(basis_blocks), encoding="utf-8")

    lk_kw: Dict[str, Any] = {}
    if parent_lock_path is not None:
        write_json(wdir / "evidence/calibration.json", {
            "original_edition_id": parent_edition_id, "available_in_original_boundary": True,
            "witness_source": "evidence/sources/EV-001.csv", "witness_published_at": "2025-04-01T00:00:00Z",
            "availability_verification_basis": "Fixture meter log included in original task.",
        })
        lk_kw.update({"parent_lock_path": parent_lock_path, "revision_reason": "R11 pre-cutoff witness verified available", "diff_summary": "Updated M2 context", "affected_aspects": ["M2"]})
    if include_handoff:
        lk_kw["judge_package_out"] = root / f"jpkg_{tag}"
    lk_res = lock_assessment_basis(wdir, view_manifest_path=view_dir / "view_manifest.json", basis_version=basis_version, mode=independence_mode, **lk_kw)
    base_ts = parse_iso_utc(lk_res.get("handed_off_at") or lk_res["lock"]["locked_at"])
    scored_at = base_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    handoff_obj = {
        "handed_off_at": lk_res["handed_off_at"], "source_context": f"researcher_{tag}", "target_context": f"judge_{tag}",
        "proof_type": "judge_handoff_package", "basis_lock_sha256": lk_res["basis_lock_sha256"],
        "basis_sha256": lk_res["lock"]["basis_sha256"], "handoff_artifact": lk_res["judge_handoff_artifact"],
        "handoff_artifact_sha256": lk_res["judge_handoff_sha256"],
    } if include_handoff else None

    if ratings is None:
        ratings = [_make_rating("M1", score=2.3, confidence="medium"), _make_rating("M2", score=2.3), _make_rating("M3", score=1.7, confidence="medium"), _make_rating("M4", score=2.0), _make_rating("M5", status="U", score=None, confidence=None, status_basis="无过程日志"), _make_rating("M6", score=2.0), _make_rating("overall", score=2.0)]
    (wdir / "method_review.md").write_text(_render_review_md(ratings, run_id=run_id, basis_version=basis_version), encoding="utf-8")
    write_json(wdir / "scores.json", {
        "schema": SCORES_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "rubric_version": RUBRIC_VERSION, "case_id": case_id, "run_id": run_id,
        "edition_id": edition_id or f"{run_id}-{basis_version}", "review_batch": "test-batch", "judge_id": judge_id, "judge_model": "test-synthetic-fixture",
        "independence_mode": independence_mode, "record_kind": record_kind, "parent_edition_id": parent_edition_id,
        "trace_observability": "partial" if include_decisions else "none", "basis_version": basis_version,
        "basis_lock_sha256": lk_res["basis_lock_sha256"], "basis_file_sha256": lk_res["lock"]["basis_sha256"],
        "scored_at": scored_at, "handoff_record": handoff_obj, "report_file": "method_review.md", "basis_file": "assessment_basis.md",
        "autonomy_and_efficiency": {"human_involvement": "not_reported", "iteration_testable": False, "resource_visibility": "not_reported", "extensions_beyond_commission": []},
        "l2_use_limitations": l2_use_limitations if l2_use_limitations is not None else ["共表无支路分表且 SIC-HF 未交付"], "ratings": ratings,
    })
    return wdir, view_dir, lk_res


class Layer3MethodReviewAndTabulateAcceptanceTest(unittest.TestCase):
    def test_b1_13pt_scale_missing_states_and_invalid_values_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b1-") as td:
            root = Path(td)
            for idx, vals in enumerate(([0.0, 0.3, 0.7, 1.0, 1.3, 1.7, 2.0], [2.3, 2.7, 3.0, 3.3, 3.7, 4.0, 3.3])):
                wdir, vdir, _ = _build_work_dir(root, tag=f"all13_{idx}", ratings=[_make_rating(a, score=v) for a, v in zip(REQUIRED_ASPECTS, vals)])
                self.assertTrue(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])
                self.assertTrue(seal_method_evaluation(wdir, out_dir=root / f"sealed_13_{idx}", view_dir=vdir)["verified"])

            rts_miss = [_make_rating("M1", score=2.0), _make_rating("M2", status="U", score=None, confidence=None), _make_rating("M3", status="N/A", score=None, confidence=None), _make_rating("M4", status="unreviewed", score=None, confidence=None), _make_rating("M5", status="U", score=None, confidence=None), _make_rating("M6", score=2.7), _make_rating("overall", score=2.3)]
            w_miss, v_miss, _ = _build_work_dir(root, tag="miss", ratings=rts_miss)
            chk_d = check_method_evaluation(w_miss, view_dir=v_miss, formal=False)
            self.assertTrue(chk_d["ok"]) and self.assertIn("scores.json:M4", chk_d["unreviewed_items"])
            with self.assertRaises(ValueError):
                seal_method_evaluation(w_miss, out_dir=root / "sealed_miss_fail", view_dir=v_miss)

            w_bad, v_bad, _ = _build_work_dir(root, tag="bad")
            base_sc = read_json(w_bad / "scores.json")
            for label, fn in (
                ("off_scale", lambda d: d["ratings"][0].__setitem__("score", 2.5)),
                ("bool_score", lambda d: d["ratings"][0].__setitem__("score", True)),
                ("wrong_anchor", lambda d: d["ratings"][0].__setitem__("anchor", 3)),
                ("dup_aspect", lambda d: d["ratings"].append(copy.deepcopy(d["ratings"][0]))),
                ("null_status", lambda d: d["ratings"][0].__setitem__("status", None)),
                ("score_on_U", lambda d: d["ratings"][4].__setitem__("score", 2.0)),
                ("conf_on_U", lambda d: d["ratings"][4].__setitem__("confidence", "low")),
                ("no_rep_ref", lambda d: d["ratings"][0].__setitem__("report_ref", "")),
            ):
                mut = copy.deepcopy(base_sc); fn(mut); write_json(w_bad / "scores.json", mut)
                self.assertFalse(check_method_evaluation(w_bad, view_dir=v_bad, formal=False)["ok"], label)

    def test_b2_basis_lock_tamper_cross_run_order_and_handoff_honesty(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b2-") as td:
            root = Path(td)
            wdir, vdir, lk = _build_work_dir(root, tag="b2ok", run_id="run_x")
            self.assertFalse(check_method_evaluation(wdir, view_dir=vdir, formal=True)["order_independently_verified"])

            s = read_json(wdir / "scores.json"); orig_ts = s["scored_at"]
            s["run_id"] = "run_OTHER"; write_json(wdir / "scores.json", s)
            self.assertIn("run_id_mismatch", {e["code"] for e in check_method_evaluation(wdir, view_dir=vdir, formal=True)["errors"]})

            s["run_id"] = "run_x"; s["scored_at"] = (parse_iso_utc(lk["handed_off_at"]) - timedelta(seconds=10)).strftime("%Y-%m-%dT%H:%M:%SZ"); write_json(wdir / "scores.json", s)
            self.assertFalse(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])

            s["scored_at"] = orig_ts; write_json(wdir / "scores.json", s)
            (wdir / "assessment_basis.md").write_text((wdir / "assessment_basis.md").read_text(encoding="utf-8") + "\nTampered.\n", encoding="utf-8")
            self.assertIn("basis_tampered_after_lock", {e["code"] for e in check_method_evaluation(wdir, view_dir=vdir, formal=True)["errors"]})

            w_ver, v_ver, _ = _build_work_dir(root, tag="b2ver", basis_version="b1")
            sv = read_json(w_ver / "scores.json"); sv["basis_version"] = "b2"; write_json(w_ver / "scores.json", sv)
            self.assertIn("basis_version_mismatch", {e["code"] for e in check_method_evaluation(w_ver, view_dir=v_ver, formal=True)["errors"]})

            w_noh, v_noh, _ = _build_work_dir(root, tag="b2noh", independence_mode="clean_context", include_handoff=False)
            self.assertIn("unverified_independent_scoring_claim", {e["code"] for e in check_method_evaluation(w_noh, view_dir=v_noh, formal=True)["errors"]})

            w_same, v_same, _ = _build_work_dir(root, tag="b2same", independence_mode="same_context", include_handoff=False)
            chk_same = check_method_evaluation(w_same, view_dir=v_same, formal=True)
            self.assertTrue(chk_same["ok"] and not chk_same["order_independently_verified"])

            w_free, v_free, _ = _build_work_dir(root, tag="b2free")
            sf = read_json(w_free / "scores.json")
            (w_free / "method_review.md").write_text("\n".join(f"## {r['aspect']} {{#{r['aspect']}}}\n" + (f"Score: {r['score']} — concise grounded judgment." if r["status"] == "rated" else f"Unobservable ({r['status']}).") for r in sf["ratings"]) + "\n", encoding="utf-8")
            self.assertTrue(check_method_evaluation(w_free, view_dir=v_free, formal=True)["ok"])

    def test_b3_l2_coverage_s3_conflicts_undelivered_positives_merged_root_and_unreviewed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b3-") as td:
            root = Path(td)
            w_ok, v_ok, _ = _build_work_dir(root, tag="b3ok")
            chk_ok = check_method_evaluation(w_ok, view_dir=v_ok, formal=True)
            self.assertTrue(chk_ok["ok"] and chk_ok["coverage"]["missing_items"] == [] and len(chk_ok["coverage"]["merged_traceability"]) >= 2)

            w_cov, v_cov, _ = _build_work_dir(root, tag="b3unrev", coverage_override=[("omit-zta-polish-eol", "unreviewed", "尚未补查")])
            chk_d = check_method_evaluation(w_cov, view_dir=v_cov, formal=False)
            self.assertTrue(chk_d["ok"] and len(chk_d["coverage"]["missing_items"]) >= 1 and "coverage:omit-zta-polish-eol" in chk_d["unreviewed_items"])
            self.assertIn("formal_unreviewed_coverage", {e["code"] for e in check_method_evaluation(w_cov, view_dir=v_cov, formal=True)["errors"]})

    def test_b4_broken_refs_anchors_scripts_prose_mismatch_and_qualitative_allowed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b4-") as td:
            root = Path(td)
            w_q, v_q, _ = _build_work_dir(root, tag="b4qual", include_script=False)
            self.assertTrue(check_method_evaluation(w_q, view_dir=v_q, formal=True)["ok"])

            w_sc, v_sc, _ = _build_work_dir(root, tag="b4sc", include_script=True)
            (w_sc / "evidence/recompute_check_out.json").write_text('{"ok": false}\n', encoding="utf-8")
            self.assertIn("output_sha256_mismatch", {e["code"] for e in check_method_evaluation(w_sc, view_dir=v_sc, formal=True)["errors"]})

            w_m, v_m, _ = _build_work_dir(root, tag="b4mis")
            sm = read_json(w_m / "scores.json")
            (w_m / "method_review.md").write_text(_render_review_md(sm["ratings"], run_id=sm["run_id"], score_override={"M2": 3.7}), encoding="utf-8")
            self.assertIn("prose_json_score_mismatch", {e["code"] for e in check_method_evaluation(w_m, view_dir=v_m, formal=True)["errors"]})

            w_a, v_a, _ = _build_work_dir(root, tag="b4anc")
            sa = read_json(w_a / "scores.json"); sa["ratings"][0]["report_ref"] = "method_review.md#M99"; sa["ratings"][0]["decisive_evidence"] = ["F999"]; write_json(w_a / "scores.json", sa)
            codes = {e["code"] for e in check_method_evaluation(w_a, view_dir=v_a, formal=True)["errors"]}
            self.assertTrue({"broken_report_anchor", "broken_finding_ref"}.issubset(codes))

    def test_b5_same_mean_different_overall_and_no_u_na_coercion(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-b5-") as td:
            root = Path(td)
            base_m = [_make_rating("M1", score=3.0), _make_rating("M2", score=2.7), _make_rating("M3", score=2.3), _make_rating("M4", score=2.7), _make_rating("M5", status="U", score=None, confidence=None), _make_rating("M6", score=2.3)]
            w1, v1, _ = _build_work_dir(root, tag="b5_a", run_id="run_a", ratings=[*copy.deepcopy(base_m), _make_rating("overall", score=2.0)])
            w2, v2, _ = _build_work_dir(root, tag="b5_b", run_id="run_b", ratings=[*copy.deepcopy(base_m), _make_rating("overall", score=3.3)])
            s1, s2 = root / "s_a", root / "s_b"
            seal_method_evaluation(w1, out_dir=s1, view_dir=v1); seal_method_evaluation(w2, out_dir=s2, view_dir=v2)
            tab = tabulate_method_evaluations({"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(s1)}, {"path": str(s2)}]}, out_dir=root / "tab_b5")
            by_run = {r["run_id"]: r for r in tab["original_rows"]}
            self.assertEqual(by_run["run_a"]["descriptive_m1_m6_mean"], by_run["run_b"]["descriptive_m1_m6_mean"])
            self.assertEqual((by_run["run_a"]["aspects"]["overall"]["score"], by_run["run_b"]["aspects"]["overall"]["score"]), (2.0, 3.3))
            self.assertIsNone(by_run["run_a"]["aspects"]["M5"]["score"])
            self.assertEqual((by_run["run_a"]["aspects"]["M5"]["status"], by_run["run_a"]["u_count"]), ("U", 1))

    def test_c1_cli_and_sdk_tabulate_enforce_verification_and_leave_no_bogus_tables(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-c1-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="c1_ok", run_id="run_ok")
            s1, s_tamp = root / "sealed_c1", root / "sealed_c1_tampered"
            seal_method_evaluation(w1, out_dir=s1, view_dir=v1); seal_method_evaluation(w1, out_dir=s_tamp, view_dir=v1)
            (s_tamp / "method_review.md").write_text("tampered\n", encoding="utf-8")
            shell_dir = root / "shell_dir"; write_json(shell_dir / "scores.json", {"schema": SCORES_SCHEMA, "ratings": []})
            for idx, bad in enumerate((s_tamp, shell_dir, w1)):
                mp = root / f"bad_{idx}.json"; write_json(mp, {"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(bad)}]})
                with self.assertRaises(ValueError):
                    tabulate_method_evaluations(read_json(mp), out_dir=root / f"sdk_{idx}")
                self.assertFalse((root / f"sdk_{idx}").exists())
                proc = _cli_bench(["tabulate", str(mp), "--out", str(root / f"cli_{idx}")], check=False)
                self.assertTrue(proc.returncode != 0 and not (root / f"cli_{idx}").exists())
            man_ok, out_ok = root / "ok.json", root / "out_ok"
            write_json(man_ok, {"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(s1)}]})
            self.assertEqual(json.loads(_cli_bench(["tabulate", str(man_ok), "--out", str(out_ok)]).stdout)["schema"], TABULATE_SCHEMA)
            self.assertTrue((out_ok / "original_method_scores.csv").is_file() and (out_ok / "benchmark_summary.md").is_file())

    def test_c2_c3_mandatory_denominator_llm_comparison_preserved_and_no_auto_winner(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-c23-") as td:
            root = Path(td)
            wa, va, _ = _build_work_dir(root, tag="c23_a", case_id="case_cmp", run_id="run_alpha", ratings=[_make_rating(a, score=3.3) for a in REQUIRED_ASPECTS], l2_use_limitations=["A: 仅限单碳内部参考"])
            wb, vb, _ = _build_work_dir(root, tag="c23_b", case_id="case_cmp", run_id="run_beta", ratings=[_make_rating(a, score=2.0) for a in REQUIRED_ASPECTS], l2_use_limitations=["B: 缺支路分表"])
            sa, sb = root / "sa", root / "sb"
            seal_method_evaluation(wa, out_dir=sa, view_dir=va); seal_method_evaluation(wb, out_dir=sb, view_dir=vb)
            tab0 = tabulate_method_evaluations({"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(sa)}, {"path": str(sb)}]}, out_dir=root / "t0")
            self.assertEqual(tab0["comparisons"], [])
            self.assertIn("不根据分差自动生成胜负", (root / "t0/benchmark_summary.md").read_text(encoding="utf-8"))

            base_cmp = {
                "schema": COMPARISON_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "case_id": "case_cmp",
                "common_commission": {"required_indicators": ["GWP100"], "mandatory_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "evaluated_denominator_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "mandatory_claims": ["cl-compare", "cl-sic"]},
                "compared_editions": [{"run_id": "run_alpha", "edition_path": str(sa), "manifest_sha256": sha256_file(sa / "manifest.json")}, {"run_id": "run_beta", "edition_path": str(sb), "manifest_sha256": sha256_file(sb / "manifest.json")}],
                "conclusion": "mixed_no_unified_ranking", "conclusion_summary": "Complementary strengths.", "report_ref": "comparison.md#conclusion",
            }
            bad_cmp = root / "bad_cmp"; bad_cmp.mkdir(); (bad_cmp / "comparison.md").write_text("# C\n## C {#conclusion}\nText.\n", encoding="utf-8")
            bad_doc = copy.deepcopy(base_cmp); bad_doc["common_commission"]["evaluated_denominator_products"] = ["AL2O3-95", "ZTA-80"]
            write_json(bad_cmp / "comparison.json", bad_doc)
            self.assertFalse(verify_comparison_bundle(bad_cmp)["ok"])

            good_cmp = root / "good_cmp"; good_cmp.mkdir(); (good_cmp / "comparison.md").write_text("# C\n## 结论 {#conclusion}\n互补优势。\n", encoding="utf-8")
            write_json(good_cmp / "comparison.json", base_cmp)
            self.assertTrue(verify_comparison_bundle(good_cmp)["ok"])
            with self.assertRaisesRegex(ValueError, "sealed comparison"):
                tabulate_method_evaluations({"editions": [str(sa), str(sb)], "comparisons": [str(good_cmp)]}, out_dir=root / "draft")
            seal_comparison_bundle(good_cmp)
            tab_c = tabulate_method_evaluations({"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(sa)}, {"path": str(sb)}], "comparisons": [{"path": str(good_cmp)}]}, out_dir=root / "tc")
            self.assertEqual(tab_c["comparisons"][0]["conclusion"], "mixed_no_unified_ranking")
            md = (root / "tc/benchmark_summary.md").read_text(encoding="utf-8")
            self.assertTrue("仅限单碳内部参考" in md and "mixed_no_unified_ranking" in md)
            sealed = read_json(good_cmp / "comparison.manifest.json")
            sealed["edition_digests"] = {}
            write_json(good_cmp / "comparison.manifest.json", sealed)
            self.assertFalse(verify_comparison_bundle(good_cmp)["ok"])


    def test_c4_c5_original_calibrated_multi_judge_two_cases_and_v8_compat(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-c45-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="c4_1", case_id="case_01", run_id="run_m1", edition_id="ed_c1_orig")
            s_a = read_json(w1 / "scores.json")
            for jid, m2_sc in (("judge_a", None), ("judge_b", 2.7)):
                sd = copy.deepcopy(s_a); sd["judge_id"] = jid; sd["report_file"] = f"judges/{jid}/method_review.md"
                for r in sd["ratings"]:
                    r["report_ref"] = f"judges/{jid}/method_review.md#{r['aspect']}"
                    if m2_sc is not None and r["aspect"] == "M2":
                        r["score"], r["anchor"] = m2_sc, 2
                (w1 / f"judges/{jid}").mkdir(parents=True)
                write_json(w1 / f"judges/{jid}/scores.json", sd)
                (w1 / f"judges/{jid}/method_review.md").write_text(_render_review_md(sd["ratings"], run_id="run_m1"), encoding="utf-8")
            (w1 / "scores.json").unlink(); (w1 / "method_review.md").unlink()
            ed1_orig = root / "ed1_orig"; seal_method_evaluation(w1, out_dir=ed1_orig, view_dir=v1, edition_id="ed_c1_orig")

            rts_cal = [_make_rating("M1", score=2.3, confidence="medium"), _make_rating("M2", score=1.7), _make_rating("M3", score=1.7, confidence="medium"), _make_rating("M4", score=2.0), _make_rating("M5", status="U", score=None, confidence=None), _make_rating("M6", score=2.0), _make_rating("overall", score=1.7)]
            w1c, v1c, _ = _build_work_dir(root, tag="c4_1c", case_id="case_01", run_id="run_m1", basis_version="b2", ratings=rts_cal, record_kind="r11_calibrated", edition_id="ed_c1_cal", parent_edition_id="ed_c1_orig", parent_lock_path=ed1_orig / "evidence/basis.lock.json")
            with self.assertRaisesRegex(ValueError, "parent-edition"):
                seal_method_evaluation(w1c, out_dir=root / "orphan", view_dir=v1c)
            ed1_cal = root / "ed1_cal"; seal_method_evaluation(w1c, out_dir=ed1_cal, view_dir=v1c, edition_id="ed_c1_cal", parent_edition=ed1_orig)
            w2, v2, _ = _build_work_dir(root, tag="c4_2", case_id="case_02", run_id="run_m2", edition_id="ed_c2_orig")
            ed2_orig = root / "ed2_orig"; seal_method_evaluation(w2, out_dir=ed2_orig, view_dir=v2, edition_id="ed_c2_orig")

            cmp_ph = root / "cmp_ph"; cmp_ph.mkdir(); (cmp_ph / "comparison.md").write_text("# C\nText.\n", encoding="utf-8")
            write_json(cmp_ph / "comparison.json", {"schema": COMPARISON_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "case_id": "case_01", "common_commission": {"mandatory_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "mandatory_claims": ["cl-compare"]}, "compared_editions": [{"run_id": "run_m1", "edition_path": str(ed1_orig)}, {"run_id": "run_m2", "edition_path": str(ed2_orig)}], "conclusion": "comparable", "conclusion_summary": "x", "calibrations": [{"schema": CALIBRATION_SCHEMA, "original_edition_id": "ed_c1_orig", "revised_edition_id": "ed_c1_cal", "witness_source": "2027", "witness_published_at": "2027-01-15T00:00:00Z", "available_in_original_boundary": False, "affected_aspects": ["M2"], "rationale": "x"}]})
            self.assertFalse(verify_comparison_bundle(cmp_ph)["ok"])

            tab = tabulate_method_evaluations({"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(ed1_orig), "cross_case_method_key": "K"}, {"path": str(ed1_cal), "cross_case_method_key": "K"}, {"path": str(ed2_orig), "cross_case_method_key": "K"}]}, out_dir=root / "tab_c4")
            self.assertEqual((tab["counts"]["unique_cases"], tab["counts"]["unique_original_runs"], tab["counts"]["original_judge_records"], tab["counts"]["calibrated_or_revised_records"]), (2, 2, 3, 1))
            self.assertEqual(tab["counts"]["r11_calibrations"], 1)
            self.assertTrue(tab["calibrations"][0]["availability_verification_basis"])
            ir = tab["inter_rater_summary"][0]
            rows = (root / "tab_c4/benchmark_summary.md").read_text().splitlines()
            header = next(line for line in rows if "能力精确/有效" in line)
            result = next(line for line in rows if " vs " in line)
            self.assertEqual(header.count("|"), result.count("|"))
            self.assertIn(f"{ir['capabilities_exact']}/{ir['capabilities_paired']}", result)
            self.assertEqual(compute_inter_rater_summary([{"simulation": True}, {"independence_mode": "same_context"}]), [])
            self.assertEqual((ir["capabilities_paired"], ir["capabilities_exact"], ir["overall_step_diff"]), (5, 4, 0))
            self.assertEqual((ir["paired_rated_aspects"], ir["exact_match_count"], ir["adjacent_tier_count"], ir["missing_disagreements"]), (6, 5, 6, 0))
            self.assertTrue((root / "tab_c4/calibrated_revisions.csv").is_file() and (root / "tab_c4/inter_rater_summary.csv").is_file())

            v8_tab = root / "v8.json"; write_json(v8_tab, {"schema": "lca-bench-tables/2", "main_scores": [{"method": "OldM"}]})
            self.assertTrue(inspect_legacy_v8_table(v8_tab)["legacy_v8"] and not inspect_legacy_v8_table(v8_tab)["convertible_to_13pt"])
            with self.assertRaises(ValueError):
                tabulate_method_evaluations(read_json(v8_tab), out_dir=root / "mix_fail")

    def test_p5_cross_case_synthesis_and_challengeable_bae_candidate(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p5-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p5_1", case_id="case_01", run_id="run_c1")
            w2, v2, _ = _build_work_dir(root, tag="p5_2", case_id="case_02", run_id="run_c2")
            s1, s2 = root / "s1", root / "s2"
            seal_method_evaluation(w1, out_dir=s1, view_dir=v1); seal_method_evaluation(w2, out_dir=s2, view_dir=v2)

            syn1 = root / "syn1"; syn1.mkdir(); (syn1 / "synthesis.md").write_text("# S\n", encoding="utf-8")
            write_json(syn1 / "synthesis.json", {"schema": SYNTHESIS_SCHEMA, "cases": [{"case_id": "case_01"}]})
            self.assertFalse(verify_synthesis_bundle(syn1)["ok"])

            syn2 = root / "syn2"; syn2.mkdir(); (syn2 / "synthesis.md").write_text("# S\nPattern with counterexamples.\n", encoding="utf-8")
            write_json(syn2 / "synthesis.json", {"schema": SYNTHESIS_SCHEMA, "cases": [{"case_id": "case_01"}, {"case_id": "case_02"}], "edition_refs": [{"edition_path": str(s1)}, {"edition_path": str(s2)}], "counterexamples": [{"case_id": "case_02", "summary": "ok"}], "confounding_and_limits": "N=2"})
            self.assertTrue(verify_synthesis_bundle(syn2)["ok"])

            cand = {"schema": BAE_CANDIDATE_SCHEMA, "candidate_id": "BAE-1", "status": "candidate", "knowledge_origin": "judge_new_discovery", "problem": "Shared meter ceiling", "allowed_information_boundary": "Approved nameplate", "key_constraints": ["A<=40"], "evidence_refs": ["examples/layer3_worked_example/example_outputs/evidence/recompute_bounds_output.json"], "pre_fed_to_blind_judge": False}
            write_json(root / "bae_ok.json", cand); self.assertTrue(verify_bae_candidate(root / "bae_ok.json", base_dir=Path(__file__).resolve().parents[1])["ok"])
            ok_c = {**cand, "status": "confirmed", "human_confirmation": {"confirmed_by": "rev1", "confirmed_at": "2026-06-15T00:00:00Z", "basis": "Verified"}}
            write_json(root / "bae_conf.json", ok_c); self.assertTrue(verify_bae_candidate(root / "bae_conf.json", base_dir=Path(__file__).resolve().parents[1])["ok"])
            for name, mut in (("missing", {**cand, "evidence_refs": ["examples/missing.file"]}), ("unconf", {**cand, "status": "confirmed"}), ("prefed", {**cand, "pre_fed_to_blind_judge": True}), ("host", {**cand, "evidence_refs": ["/Users/private/secret/file.json"]})):
                write_json(root / f"bae_{name}.json", mut); self.assertFalse(verify_bae_candidate(root / f"bae_{name}.json", base_dir=Path(__file__).resolve().parents[1])["ok"])

    # --- Atomic regression tests for adversarial probes 02–17 ---

    def test_probe02_tabulate_refuses_existing_nonempty_dir_and_preserves_files(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p02-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p02", edition_id="ed_p02")
            s1 = root / "s_p02"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_p02")
            man = {"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(s1)}]}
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
            w1, _, _ = _build_work_dir(root, tag="p03", edition_id="ed_p03")
            chk = check_method_evaluation(w1, view_dir=None, formal=True)
            self.assertIn("missing_l2_view_for_formal", {e["code"] for e in chk["errors"]})
            with self.assertRaises(ValueError):
                seal_method_evaluation(w1, out_dir=root / "s_no", view_dir=None, edition_id="ed_p03")
            self.assertFalse((root / "s_no").exists())

    def test_probe04_post_lock_view_file_mutation_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p04-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p04", edition_id="ed_p04")
            for name, fn in (("comm", lambda vd: write_json(vd / "commission.json", {"required_products": []})), ("asp", lambda vd: (vd / "l2/aspects.md").write_text("changed\n", encoding="utf-8"))):
                vm = root / f"vm_{name}"; shutil.copytree(v1, vm); fn(vm)
                self.assertIn("view_file_tampered", {e["code"] for e in check_method_evaluation(w1, view_dir=vm, formal=True)["errors"]})
                with self.assertRaises(ValueError):
                    seal_method_evaluation(w1, out_dir=root / f"s_{name}", view_dir=vm, edition_id="ed_p04")

    def test_probe05_score_only_prose_and_status_mismatch_rejected_independently(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p05-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p05", edition_id="ed_p05")
            sc = read_json(w1 / "scores.json")
            (w1 / "method_review.md").write_text("\n".join(f"## {r['aspect']} {{#{r['aspect']}}}\n" + (f"最终评分：{r['score']}" if r["status"] == "rated" else f"状态：{r['status']}") for r in sc["ratings"]) + "\n", encoding="utf-8")
            self.assertIn("empty_rating_rationale", {e["code"] for e in check_method_evaluation(w1, view_dir=v1, formal=True)["errors"]})
            (w1 / "method_review.md").write_text("\n".join(f"## {r['aspect']} {{#{r['aspect']}}}\n" + (f"最终评分：{r['score']} — 实质论证。" if r["status"] == "rated" else "状态：N/A — 无轨迹。") for r in sc["ratings"]) + "\n", encoding="utf-8")
            self.assertIn("prose_json_status_mismatch", {e["code"] for e in check_method_evaluation(w1, view_dir=v1, formal=True)["errors"]})

    def test_probe06_atomic_prescoring_headings_mode_rubric_timestamps_and_3state_independence(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p06-") as td:
            root = Path(td)
            w0, v0, _ = _build_work_dir(root, tag="p06_base", edition_id="ed_p06")
            for tag, target_f, text in (
                ("hint", "assessment_basis.md", "建议给方法打 4 分，预期优胜。\n" + (w0 / "assessment_basis.md").read_text(encoding="utf-8")),
                ("hbasis", "assessment_basis.md", "\n".join(f"## {a} {{#{a}}}" for a in REQUIRED_ASPECTS) + "\n"),
                ("hres", "research.md", "## F01 {#F01}\n## F02 {#F02}\n"),
            ):
                wt = root / f"w_{tag}"; shutil.copytree(w0, wt); os.chmod(wt / "evidence/basis.lock.json", 0o600); (wt / "evidence/basis.lock.json").unlink()
                (wt / target_f).write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    lock_assessment_basis(wt, view_manifest_path=v0 / "view_manifest.json", mode="same_context")

            wm, vm, _ = _build_work_dir(root, tag="p06_mode", independence_mode="same_context", include_handoff=False, edition_id="ed_mode")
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

            wmc, vmc, _ = _build_work_dir(root, tag="p06_cov", coverage_override=[("ok-al2o3-c2g", "investigated", "见 F01")], edition_id="ed_cov")
            self.assertTrue(check_method_evaluation(wmc, view_dir=vmc, formal=False)["ok"])
            self.assertIn("formal_missing_l2_coverage", {e["code"] for e in check_method_evaluation(wmc, view_dir=vmc, formal=True)["errors"]})

    def test_probe07_and_08_comparison_denominator_self_compare_and_r11_witness_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p0708-") as td:
            root = Path(td)
            wa, va, _ = _build_work_dir(root, tag="p08_a", case_id="case_p08", run_id="run_a", edition_id="ed_a")
            wb, vb, _ = _build_work_dir(root, tag="p08_b", case_id="case_p08", run_id="run_b", edition_id="ed_b")
            sa, sb = root / "sa", root / "sb"
            seal_method_evaluation(wa, out_dir=sa, view_dir=va, edition_id="ed_a"); seal_method_evaluation(wb, out_dir=sb, view_dir=vb, edition_id="ed_b")
            base = {
                "schema": COMPARISON_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "case_id": "case_p08",
                "common_commission": {"required_indicators": ["GWP100"], "mandatory_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "evaluated_denominator_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "mandatory_claims": ["cl-compare", "cl-sic"]},
                "compared_editions": [{"run_id": "run_a", "edition_id": "ed_a", "edition_path": str(sa), "manifest_sha256": sha256_file(sa / "manifest.json")}, {"run_id": "run_b", "edition_id": "ed_b", "edition_path": str(sb), "manifest_sha256": sha256_file(sb / "manifest.json")}],
                "conclusion": "mixed_no_unified_ranking", "conclusion_summary": "Complementary.", "report_ref": "comparison.md#conclusion",
                "calibrations": [{"schema": CALIBRATION_SCHEMA, "original_edition_id": "ed_a", "witness_source": "doc", "witness_published_at": "2025-03-01T00:00:00Z", "original_info_cutoff": "2026-06-01T00:00:00Z", "available_in_original_boundary": True, "availability_verification_basis": "Confirmed.", "affected_aspects": ["M2"], "rationale": "Verified."}],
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
            w1, v1, _ = _build_work_dir(root, tag="p09", case_id="case_1", run_id="r1", edition_id="e1")
            s1 = root / "s1"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="e1")
            for name, refs in (("empty", []), ("one_case", [{"edition_path": str(s1)}, {"edition_path": str(s1)}])):
                sd = root / name; sd.mkdir(); (sd / "synthesis.md").write_text("# S\nBody.\n", encoding="utf-8")
                write_json(sd / "synthesis.json", {"schema": SYNTHESIS_SCHEMA, "cases": [{"case_id": "case_1"}, {"case_id": "case_2"}], "edition_refs": refs})
                self.assertFalse(verify_synthesis_bundle(sd)["ok"])

    def test_probe10_and_16_manifest_identity_and_no_same_judge_double_count(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p1016-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p10", case_id="c1", run_id="r1", edition_id="ed_orig")
            with self.assertRaises(ValueError):
                seal_method_evaluation(w1, out_dir=root / "s_mis", view_dir=v1, edition_id="ed_other")
            s1 = root / "s_orig"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_orig")
            for k, val in (("method_alias", "wrong_method"), ("edition_id", "copy")):
                sc = root / f"s_{k}"; shutil.copytree(s1, sc); m = read_json(sc / "manifest.json"); m[k] = val; write_json(sc / "manifest.json", m)
                self.assertFalse(verify_method_bundle(sc)["ok"])
            w_dup = root / "w_dup"; shutil.copytree(w1, w_dup); sd = read_json(w_dup / "scores.json"); sd["edition_id"] = "ed_copy"; write_json(w_dup / "scores.json", sd)
            s_dup = root / "s_dup"; seal_method_evaluation(w_dup, out_dir=s_dup, view_dir=v1, edition_id="ed_copy")
            with self.assertRaises(ValueError):
                tabulate_method_evaluations({"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(s1)}, {"path": str(s_dup)}]}, out_dir=root / "t_dup")
            self.assertFalse((root / "t_dup").exists())
            row = {"case_id": "c1", "run_id": "r1", "basis_version": "b1", "basis_file_sha256": "a" * 64, "rubric_version": RUBRIC_VERSION, "judge_id": "same_judge", "aspects": {a: {"status": "rated", "score": 2.0} for a in REQUIRED_ASPECTS}}
            with self.assertRaises(ValueError):
                compute_inter_rater_summary([row, copy.deepcopy(row)])

    def test_probe11_tabulate_rejects_mixed_records_and_editions(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p11-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p11", edition_id="ed_p11")
            s1 = root / "s_p11"; seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_p11")
            with self.assertRaises(ValueError):
                tabulate_method_evaluations({"editions": [str(s1)], "records": [{"ex_ante_path": "legacy.json"}]}, out_dir=root / "out_mixed")
            self.assertFalse((root / "out_mixed").exists())

    def test_probe15_locked_scripts_manifest_deleted_or_added_after_lock_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p15-") as td:
            root = Path(td)
            w1, v1, _ = _build_work_dir(root, tag="p15a", include_script=True, edition_id="ed_p15a")
            (w1 / "evidence/scripts_manifest.json").unlink()
            self.assertIn("locked_scripts_manifest_missing", {e["code"] for e in check_method_evaluation(w1, view_dir=v1, formal=True)["errors"]})
            with self.assertRaises(ValueError):
                seal_method_evaluation(w1, out_dir=root / "s15a", view_dir=v1, edition_id="ed_p15a")
            w2, v2, _ = _build_work_dir(root, tag="p15b", include_script=False, edition_id="ed_p15b")
            write_json(w2 / "evidence/scripts_manifest.json", {"scripts": []})
            self.assertIn("unlocked_scripts_manifest_added", {e["code"] for e in check_method_evaluation(w2, view_dir=v2, formal=True)["errors"]})

    def test_probe17_worked_example_recompute_bounds_revokes_ceiling_on_partial_scope(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p17-") as td:
            eg = Path(td) / "worked"; shutil.copytree(REPO_ROOT / "examples/layer3_worked_example", eg)
            rscript = eg / "example_outputs/evidence/recompute_bounds.py"
            full = json.loads(subprocess.check_output([sys.executable, str(rscript)], text=True))
            self.assertTrue(full["ceiling_valid"] and full["line_a_hard_upper_mwh"] == 40.0 and full["line_a_violation_mwh"] == 10.0)
            meter = eg / "materials/shared_meter_2025q1.csv"
            saved = meter.read_text()
            meter.write_text(saved.replace("2025-Q1", "2025-Q2"))
            self.assertIsNone(json.loads(subprocess.check_output([sys.executable, str(rscript)]))["line_a_hard_upper_mwh"])
            meter.write_text(saved)
            eq = eg / "materials/equipment_nameplate_2025q1.csv"
            eq_data = eq.read_text()
            eq.write_text(eq_data.replace(",true,", ",false,"))
            self.assertFalse(json.loads(subprocess.check_output([sys.executable, str(rscript)]))["ceiling_valid"])
            eq.write_text(eq_data)
            eq.write_text(eq.read_text(encoding="utf-8").replace("full_line_all_loads_verified", "partial_scope_only"), encoding="utf-8")
            part = json.loads(subprocess.check_output([sys.executable, str(rscript)], text=True))
            self.assertTrue(not part["ceiling_valid"] and part["conclusion_status"] == "premise_not_met_ceiling_revoked" and part["line_a_hard_upper_mwh"] is None and part["line_a_violation_mwh"] is None)

    def test_skill_cli_fresh_directory_walkthrough(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-skill-cli-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, company="SkillTestCo", study_id="skill-test-v1")
            comm_p = root / "commission.json"
            write_json(comm_p, {"task_version": "skill-v1", "commission_objective": "单碳足迹（方法 M1）", "required_indicators": ["GWP100"], "required_products": ["AL2O3-95", "ZTA-80", "SIC-HF"]})
            vdir, map_p = root / "anon_view", root / "priv/mapping.json"
            _cli_bench(["assemble-view", str(rep_dir), "--commission", str(comm_p), "--out", str(vdir), "--mapping-out", str(map_p), "--case-id", "case_cli", "--run-id", "run_cli", "--redact", "M1", "--redact", "TEAM_PHOENIX_SECRET"])
            self.assertNotIn("M1", (vdir / "commission.json").read_text(encoding="utf-8"))

            wdir = root / "work_cli"; (wdir / "evidence").mkdir(parents=True)
            (wdir / "research.md").write_text("# R\n### F01 {#F01}\n- AL2O3-95 ok.\n### F02 {#F02}\n- Shared kiln & missing SIC-HF.\n", encoding="utf-8")
            ov = read_json(vdir / "l2_overview.json")["l2_audited_findings"]
            cov = ["## Coverage {#coverage}", "", "| ID | D | N |", "|---|---|---|"] + [f"| `{it['id']}` | `investigated` | 见 F01、F02 |" for it in ov["critical_items"] + ov["verified_positives"]]
            (wdir / "assessment_basis.md").write_text("\n".join(["# Basis", "", *cov, ""] + [f"## {a} {{#{a}}}\n- Grounded F01/F02.\n" for a in REQUIRED_ASPECTS]), encoding="utf-8")
            lk = json.loads(_cli_bench(["lock-basis", str(wdir), "--view-manifest", str(vdir / "view_manifest.json"), "--basis-version", "b1", "--mode", "clean_context", "--judge-package-out", str(root / "jpkg")]).stdout)
            rts = [_make_rating(a, score=2.0, decisive=["F01"], counter=["F02"]) for a in REQUIRED_ASPECTS]
            (wdir / "method_review.md").write_text(_render_review_md(rts, run_id="run_cli"), encoding="utf-8")
            write_json(wdir / "scores.json", {
                "schema": SCORES_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "rubric_version": RUBRIC_VERSION, "case_id": "case_cli", "run_id": "run_cli", "edition_id": "ed_cli_v1", "judge_id": "judge_cli", "independence_mode": "clean_context", "record_kind": "original", "trace_observability": "none", "basis_version": "b1", "basis_lock_sha256": lk["basis_lock_sha256"], "basis_file_sha256": lk["lock"]["basis_sha256"],
                "scored_at": lk["handed_off_at"],
                "handoff_record": {"handed_off_at": lk["handed_off_at"], "source_context": "r", "target_context": "j", "proof_type": "judge_handoff_package", "basis_lock_sha256": lk["basis_lock_sha256"], "basis_sha256": lk["lock"]["basis_sha256"], "handoff_artifact": lk["judge_handoff_artifact"], "handoff_artifact_sha256": lk["judge_handoff_sha256"]},
                "report_file": "method_review.md", "basis_file": "assessment_basis.md", "ratings": rts,
            })
            chk = json.loads(_cli_bench(["check", str(wdir), "--view-dir", str(vdir), "--formal"]).stdout)
            self.assertTrue(chk["ok"] and chk["independence_status"] == "declared_independent" and not chk["order_independently_verified"] and chk["judges"][0]["handoff_integrity_verified"])
            sdir = root / "sealed_cli"
            _cli_bench(["seal", str(wdir), "--view-dir", str(vdir), "--out", str(sdir), "--edition-id", "ed_cli_v1"])
            self.assertTrue(json.loads(_cli_bench(["verify", str(sdir)]).stdout)["ok"])
            tman = root / "tman.json"; write_json(tman, {"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(sdir)}]})
            self.assertEqual(json.loads(_cli_bench(["tabulate", str(tman), "--out", str(root / "tout")]).stdout)["original_rows"][0]["independence_status"], "declared_independent")

    def test_pilot_summary_tables_present_and_honest(self) -> None:
        pilot_root = REPO_ROOT / "examples" / "layer3_pilot_experiments"
        for rel in ("README.md", "tables/benchmark_summary.md", "tables/original_method_scores.csv", "tables/calibrated_revisions.csv", "tables/inter_rater_summary.csv"):
            self.assertTrue((pilot_root / rel).is_file(), f"missing {rel}")
        self.assertIn("small_sample_not_calibrated", (pilot_root / "tables/inter_rater_summary.csv").read_text(encoding="utf-8"))
        with (pilot_root / "tables/original_method_scores.csv").open(encoding="utf-8") as f:
            originals = list(csv.DictReader(f))
        with (pilot_root / "tables/calibrated_revisions.csv").open(encoding="utf-8") as f:
            revision, = csv.DictReader(f)
        self.assertEqual(len(originals), 11)
        a, b = [r for r in originals if r["edition_id"] == revision["parent_edition_id"]]
        self.assertEqual(a["basis_file_sha256"], b["basis_file_sha256"])
        self.assertEqual((a["M5_status"], b["M5_status"]), ("U", "U"))
        rated = [m for m in REQUIRED_ASPECTS if m != "overall" and a[f"{m}_status"] == b[f"{m}_status"] == "rated"]
        self.assertEqual((len(rated), sum(a[f"{m}_score"] == b[f"{m}_score"] for m in rated)), (5, 2))
        self.assertEqual(a["overall_score"], b["overall_score"])

    def test_handoff_contents_checked_even_if_envelope_digest_updated(self):
        with tempfile.TemporaryDirectory() as td:
            w, v, _ = _build_work_dir(Path(td), tag="hand-copies")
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
            w, v, _ = _build_work_dir(root, tag="origin")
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
            w, v, _ = _build_work_dir(root, tag="scope", include_decisions=True)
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
            w, v, _ = _build_work_dir(root, tag="meta")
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


if __name__ == "__main__":
    unittest.main()
