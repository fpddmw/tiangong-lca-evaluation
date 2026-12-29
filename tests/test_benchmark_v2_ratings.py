"""Research basis, ratings, diagnostics and independent observations."""

import copy
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from evaluation.benchmark.io_compat import read_json, sha256_file, write_json
from evaluation.benchmark.review import (
    ALLOWED_DIAGNOSTIC_STATES,
    ALLOWED_OBSERVATION_RELATIONS,
    BASIS_LOCK_SCHEMA,
    BENCHMARK_PROTOCOL,
    BENCHMARK_PROTOCOL_V2,
    CAPABILITY_DIAGNOSTIC_KEYS,
    JUDGE_HANDOFF_SCHEMA,
    RUBRIC_VERSION,
    RUBRIC_VERSION_V2,
    VALID_SCORES,
    VERIFICATION_POLICY_V2,
    check_method_evaluation,
    lock_assessment_basis,
    seal_method_evaluation,
)
from evaluation.benchmark.views import _extract_l2_tracked_items, assemble_method_view
from examples.layer3_synthetic_inputs import COMMISSION, SYNTH_ALIASES
from tests.benchmark_v2_fixtures import (
    _UNSET,
    COMMISSION_V2_OPEN,
    COMMISSION_V2_SPECIFIED,
    DEFAULT_RUBRIC_PATH,
    ProtocolV2Case,
    _build_v2_work_dir,
    _make_v2_diagnostics,
    _make_v2_overall_rating,
    _render_v2_review_md,
    _write_v2_research_and_basis,
)


class ProtocolV2RatingsTest(ProtocolV2Case):
    def test_distinct_sources_keep_both_dispositions(self) -> None:
        facts = {"audit": {
            "aspects": {"X": {"findings": [{"id": "G", "status": "verified", "severity": "S0"}]}},
            "declared_claims": [{"id": "G", "status": "refuted"}],
            "remediation_backlog": [{"id": "claim:G", "issue_type": "claim_refuted", "severity": "S3"}],
        }}
        tracked = _extract_l2_tracked_items(facts)
        self.assertEqual([f["id"] for f in tracked["verified_positives"]], ["finding:G"])
        self.assertEqual([f["id"] for f in tracked["critical_items"]], ["claim:G"])
        self.assertEqual(tracked["navigation"]["all_backlog"][0]["coverage_id"], "claim:G")
        facts["audit"]["fact_provenance_conflicts"] = [{"fact_id": "G"}]
        facts["baseline"] = {"model_failures": {"G": "failure"}}
        facts["audit"]["remediation_backlog"] += [
            {"id": "fact_provenance:G", "issue_type": "fact_provenance_conflict", "severity": "S2"},
            {"id": "model_failed:G", "issue_type": "model_failed", "severity": "S3"},
        ]
        tracked = _extract_l2_tracked_items(facts)
        self.assertCountEqual([i["id"] for i in tracked["critical_items"]],
                              ["claim:G", "fact_conflict:G", "model_failure:G"])
        self.assertEqual(len(tracked["navigation"]["all_backlog"]), 3)
        # Plain S2 conditional finding whose ID contains 'premise' must NOT spawn a spurious backlog:<id> critical item;
        # critical finding mirrored in backlog with issue_type='finding:*' or 'finding_gap' merges onto finding:<id>.
        s2_facts = {"audit": {
            "aspects": {"III_data_quality": {"findings": [
                {"id": "premise-meter-s2", "status": "conditional", "severity": "S2"},
                {"id": "shared-kiln-s3", "status": "conflict", "severity": "S3"},
            ]}},
            "remediation_backlog": [
                {"id": "premise-meter-s2", "issue_type": "finding:conditional", "severity": "S2"},
                {"id": "shared-kiln-s3", "issue_type": "finding_gap", "severity": "S3"},
            ],
        }}
        tr_s2 = _extract_l2_tracked_items(s2_facts, qualified=True)
        self.assertEqual([i["id"] for i in tr_s2["critical_items"]], ["finding:shared-kiln-s3"])
        self.assertNotIn("coverage_id", tr_s2["navigation"]["all_backlog"][0])
        self.assertEqual(tr_s2["navigation"]["all_backlog"][1]["coverage_id"], "finding:shared-kiln-s3")
        with tempfile.TemporaryDirectory() as td:
            w, v, _ = _build_v2_work_dir(Path(td), self._l2_report_dir, tag="qualified")
            self.assertIn("finding:ok-al2o3-c2g", (w / "assessment_basis.md").read_text())
            result = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertTrue(result["ok"], result["errors"])

    def test_04_lock_basis_auto_v2_rubric_sha256_and_cross_protocol_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-lock-") as td:
            root = Path(td)
            v2_dir = root / "view_v2"
            assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION_V2_OPEN,
                out_dir=v2_dir,
                mapping_out_path=root / "priv/map_v2.json",
                case_id="case_lock",
                run_id="run_lock",
                identity_tokens=SYNTH_ALIASES,
            )
            # Basis with ONLY #coverage and #overall (no M1-M6) succeeds under /2
            w2 = root / "work_v2"
            _write_v2_research_and_basis(w2, v2_dir, run_id="run_lock", include_m1_m6=False)
            self.assertNotIn("{#M1}", (w2 / "assessment_basis.md").read_text(encoding="utf-8"))
            jpkg = root / "jpkg_v2"
            lk_res = lock_assessment_basis(
                w2,
                view_manifest_path=v2_dir / "view_manifest.json",
                basis_version="b1",
                mode="clean_context",
                judge_package_out=jpkg,
            )
            lock_doc = read_json(w2 / "evidence/basis.lock.json")
            ev_handoff = read_json(w2 / "evidence/judge_handoff.json")
            pkg_handoff = read_json(jpkg / "judge_handoff.json")
            expected_rubric_sha = sha256_file(DEFAULT_RUBRIC_PATH)

            self.assertEqual(lock_doc["schema"], BASIS_LOCK_SCHEMA)
            self.assertEqual(lock_doc["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(lock_doc["rubric_version"], RUBRIC_VERSION_V2)
            self.assertEqual(lock_doc["verification_policy"], VERIFICATION_POLICY_V2)
            self.assertEqual(lock_doc["rubric_sha256"], expected_rubric_sha)
            self.assertEqual(ev_handoff["schema"], JUDGE_HANDOFF_SCHEMA)
            self.assertEqual(ev_handoff["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(ev_handoff["rubric_version"], RUBRIC_VERSION_V2)
            self.assertEqual(ev_handoff["rubric_sha256"], expected_rubric_sha)
            self.assertEqual(pkg_handoff["rubric_sha256"], expected_rubric_sha)
            self.assertEqual(lk_res["lock"]["rubric_sha256"], expected_rubric_sha)

            # Custom rubric_path binds its exact SHA-256
            custom_rubric = root / "custom_rubric.md"
            custom_rubric.write_text("# Custom Rubric v2.0\n", encoding="utf-8")
            w2_cr = root / "work_v2_cr"
            _write_v2_research_and_basis(w2_cr, v2_dir, run_id="run_lock")
            lk_cr = lock_assessment_basis(
                w2_cr,
                view_manifest_path=v2_dir / "view_manifest.json",
                rubric_path=custom_rubric,
                judge_package_out=root / "jpkg_cr",
            )
            self.assertEqual(lk_cr["lock"]["rubric_sha256"], sha256_file(custom_rubric))
            self.assertEqual(read_json(w2_cr / "evidence/judge_handoff.json")["rubric_sha256"], sha256_file(custom_rubric))

            # Missing #overall or empty #overall is rejected
            for bad_tag, basis_txt in (
                ("no_overall", "# Basis\n\n## M1 {#M1}\n- text\n"),
                ("empty_overall", "# Basis\n\n## overall {#overall}\n"),
            ):
                wb = root / f"work_{bad_tag}"
                _write_v2_research_and_basis(wb, v2_dir, run_id="run_lock")
                (wb / "assessment_basis.md").write_text(basis_txt, encoding="utf-8")
                with self.assertRaises(ValueError, msg=bad_tag):
                    lock_assessment_basis(wb, view_manifest_path=v2_dir / "view_manifest.json")

            # Cross-protocol lock rejections:
            # 1) /2 view with rubric_version="lca-method-rubric/1.0"
            w_cross_21 = root / "work_cross_21"
            _write_v2_research_and_basis(w_cross_21, v2_dir, run_id="run_lock", include_m1_m6=True)
            with self.assertRaisesRegex(ValueError, "rubric_version"):
                lock_assessment_basis(
                    w_cross_21,
                    view_manifest_path=v2_dir / "view_manifest.json",
                    rubric_version=RUBRIC_VERSION,
                )

            # 2) /1 view with rubric_version="lca-method-rubric/2.0"
            v1_dir = root / "view_v1"
            assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION,
                out_dir=v1_dir,
                mapping_out_path=root / "priv/map_v1.json",
                protocol=BENCHMARK_PROTOCOL,
                identity_tokens=SYNTH_ALIASES,
            )
            w_cross_12 = root / "work_cross_12"
            _write_v2_research_and_basis(w_cross_12, v1_dir, run_id="run_lock", include_m1_m6=True)
            with self.assertRaisesRegex(ValueError, "rubric_version"):
                lock_assessment_basis(
                    w_cross_12,
                    view_manifest_path=v1_dir / "view_manifest.json",
                    rubric_version=RUBRIC_VERSION_V2,
                )

    def test_05_coverage_conflict_and_unobservable_attribution(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-cov-") as td:
            root = Path(td)
            # First assemble a view to discover tracked IDs
            probe_v = root / "view_probe"
            assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION_V2_SPECIFIED,
                out_dir=probe_v,
                mapping_out_path=root / "priv/map_probe.json",
                protocol=BENCHMARK_PROTOCOL_V2,
                identity_tokens=SYNTH_ALIASES,
            )
            af = read_json(probe_v / "l2_overview.json")["l2_audited_findings"]
            tracked_ids = [it["id"] for it in af["critical_items"] + af["verified_positives"]]
            self.assertGreaterEqual(len(tracked_ids), 2)
            first_id = tracked_ids[0]

            # Valid: unobservable_attribution disposition + aligned coverage_index.json passes formal check
            cov_rows_ok = [(first_id, "unobservable_attribution", "见 F02：缺少过程日志无法归因，记为 unobservable_attribution")] + [
                (iid, "investigated", "见 F01、F02：已核实") for iid in tracked_ids[1:]
            ]
            cov_json_ok = [
                {
                    "item_id": first_id,
                    "disposition": "unobservable_attribution",
                    "finding_ids": ["F02"],
                    "notes": "与正文覆盖表一致",
                }
            ]
            w_ok, v_ok, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cov_ok",
                coverage_override=cov_rows_ok,
                coverage_index_items=cov_json_ok,
            )
            chk_ok = check_method_evaluation(w_ok, view_dir=v_ok, formal=True)
            self.assertTrue(chk_ok["ok"], chk_ok["errors"])
            self.assertEqual(chk_ok["coverage"]["missing_items"], [])
            self.assertEqual(chk_ok["coverage"]["covered_items"], len(tracked_ids))

            # Conflict: coverage_index.json gives "l2_challenged" while {#coverage} gives "investigated"
            cov_rows_bad = [(first_id, "investigated", "见 F01：正文称已调查")] + [
                (iid, "investigated", "见 F01、F02：已核实") for iid in tracked_ids[1:]
            ]
            cov_json_bad = [
                {
                    "item_id": first_id,
                    "disposition": "l2_challenged",
                    "finding_ids": ["F02"],
                    "notes": "JSON 称质疑 L2 结论",
                }
            ]
            w_bad, v_bad, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cov_conflict",
                coverage_override=cov_rows_bad,
                coverage_index_items=cov_json_bad,
            )
            for formal_flag in (False, True):
                chk_bad = check_method_evaluation(w_bad, view_dir=v_bad, formal=formal_flag)
                self.assertFalse(chk_bad["ok"])
                self.assertIn("coverage_disposition_conflict", {e["code"] for e in chk_bad["errors"]})

    def test_06_scores_v2_13pt_scale_missing_states_and_structural_rejections(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-scores-") as td:
            root = Path(td)
            wdir, vdir, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="sc13")
            base_sdoc = read_json(wdir / "scores.json")
            base_diags = base_sdoc["capability_diagnostics"]

            def _apply_and_check(
                sdoc_mut: Dict[str, Any],
                *,
                md_override: Optional[str] = None,
                formal: bool = True,
            ) -> Dict[str, Any]:
                write_json(wdir / "scores.json", sdoc_mut)
                if md_override is not None:
                    (wdir / "method_review.md").write_text(md_override, encoding="utf-8")
                else:
                    ov = next((r for r in sdoc_mut["ratings"] if isinstance(r, dict) and r.get("aspect") == "overall"), None)
                    if ov is not None and ov.get("status") in ("rated", "U", "N/A", "unreviewed"):
                        (wdir / "method_review.md").write_text(
                            _render_v2_review_md(ov, base_diags, run_id=sdoc_mut["run_id"]),
                            encoding="utf-8",
                        )
                return check_method_evaluation(wdir, view_dir=vdir, formal=formal)

            # All 13 valid decimal scores pass formal check
            for sc in VALID_SCORES:
                mut = copy.deepcopy(base_sdoc)
                mut["ratings"] = [_make_v2_overall_rating(status="rated", score=sc)]
                chk = _apply_and_check(mut)
                self.assertTrue(chk["ok"], f"score={sc} failed: {chk['errors']}")

            # Valid missing states U and N/A pass formal check
            for st in ("U", "N/A"):
                mut = copy.deepcopy(base_sdoc)
                mut["ratings"] = [_make_v2_overall_rating(status=st, score=None, confidence=None)]
                chk = _apply_and_check(mut)
                self.assertTrue(chk["ok"], f"status={st} failed: {chk['errors']}")

            # Missing state U with adjacent_lower set must be rejected
            mut_u_adj = copy.deepcopy(base_sdoc)
            mut_u_adj["ratings"] = [_make_v2_overall_rating(status="U", score=None, confidence=None, adjacent_lower=2.0)]
            chk_u_adj = _apply_and_check(mut_u_adj)
            self.assertIn("values_forbidden_for_missing_status", {e["code"] for e in chk_u_adj["errors"]})

            # Extra M1-M6 aspects rejected
            mut_m1 = copy.deepcopy(base_sdoc)
            mut_m1["ratings"].append(
                {
                    "aspect": "M1",
                    "basis_ref": "assessment_basis.md#M1",
                    "status": "rated",
                    "score": 2.3,
                    "anchor": 2,
                    "confidence": "high",
                    "decisive_evidence": ["F01"],
                    "counter_evidence": [],
                    "report_ref": "method_review.md#M1",
                }
            )
            chk_m1 = _apply_and_check(mut_m1, md_override=_render_v2_review_md(base_sdoc["ratings"][0], base_diags, run_id=base_sdoc["run_id"]))
            self.assertIn("unknown_aspect", {e["code"] for e in chk_m1["errors"]})

            # Duplicate overall rejected
            mut_dup = copy.deepcopy(base_sdoc)
            mut_dup["ratings"].append(copy.deepcopy(mut_dup["ratings"][0]))
            chk_dup = _apply_and_check(mut_dup)
            self.assertIn("duplicate_aspect", {e["code"] for e in chk_dup["errors"]})

            # Off-scale values (2.5, -0.3, 4.3, bool True) rejected
            for bad_sc in (2.5, -0.3, 4.3, True):
                mut_off = copy.deepcopy(base_sdoc)
                mut_off["ratings"][0]["score"] = bad_sc
                chk_off = _apply_and_check(
                    mut_off,
                    md_override=_render_v2_review_md(base_sdoc["ratings"][0], base_diags, run_id=base_sdoc["run_id"]),
                )
                self.assertIn("invalid_13pt_score", {e["code"] for e in chk_off["errors"]}, f"bad_sc={bad_sc!r}")

            # Metadata-only prose body in #overall (no substantive reasoning) rejected
            mut_meta = copy.deepcopy(base_sdoc)
            meta_only_md = _render_v2_review_md(
                mut_meta["ratings"][0],
                base_diags,
                run_id=mut_meta["run_id"],
                overall_body_override=(
                    "- **最终评分**：`2.7`\n"
                    "- **锚点**：`2`\n"
                    "- **置信度**：`high`\n"
                    "- **相邻低档**：`2.3`\n"
                    "- **相邻高档**：`3.0`"
                ),
            )
            chk_meta = _apply_and_check(mut_meta, md_override=meta_only_md)
            self.assertIn("empty_rating_rationale", {e["code"] for e in chk_meta["errors"]})

    def test_07_adjacent_tier_bidirectional_guard_json_and_prose(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-adj-") as td:
            root = Path(td)
            wdir, vdir, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="adj")
            base_sdoc = read_json(wdir / "scores.json")
            base_diags = base_sdoc["capability_diagnostics"]

            def _check_case(
                *,
                score: float,
                adj_low: Any = _UNSET,
                adj_high: Any = _UNSET,
                extra_prose: Sequence[str] = (),
            ) -> Dict[str, Any]:
                mut = copy.deepcopy(base_sdoc)
                ov = _make_v2_overall_rating(score=score, adjacent_lower=adj_low, adjacent_higher=adj_high)
                mut["ratings"] = [ov]
                write_json(wdir / "scores.json", mut)
                (wdir / "method_review.md").write_text(
                    _render_v2_review_md(ov, base_diags, run_id=mut["run_id"], extra_overall_lines=extra_prose),
                    encoding="utf-8",
                )
                return check_method_evaluation(wdir, view_dir=vdir, formal=True)

            # JSON exact adjacent tiers pass
            self.assertTrue(_check_case(score=2.7, adj_low=2.3, adj_high=3.0)["ok"])
            self.assertTrue(_check_case(score=0.0, adj_low=None, adj_high=0.3)["ok"])
            self.assertTrue(_check_case(score=4.0, adj_low=3.7, adj_high=None)["ok"])

            # JSON mismatches rejected with adjacent_tier_mismatch
            for label, kw in (
                ("2.7_low_2.0", {"score": 2.7, "adj_low": 2.0, "adj_high": 3.0}),
                ("2.7_high_4.0", {"score": 2.7, "adj_low": 2.3, "adj_high": 4.0}),
                ("0.0_low_nonnull", {"score": 0.0, "adj_low": 0.0, "adj_high": 0.3}),
                ("0.0_high_wrong", {"score": 0.0, "adj_low": None, "adj_high": 0.7}),
                ("4.0_high_nonnull", {"score": 4.0, "adj_low": 3.7, "adj_high": 4.0}),
                ("4.0_low_wrong", {"score": 4.0, "adj_low": 3.0, "adj_high": None}),
            ):
                chk = _check_case(**kw)
                self.assertFalse(chk["ok"], label)
                self.assertIn("adjacent_tier_mismatch", {e["code"] for e in chk["errors"]}, label)

            # Prose mismatches rejected with adjacent_tier_mismatch (even when JSON is valid!)
            for label, sc, bad_line in (
                ("prose_3.3_low_0.0", 3.3, "- 对比说明：相邻低档：0.0 与本案差距显著。"),
                ("prose_3.0_why_above_2.0", 3.0, "- 边界论证：为何高于精确相邻低档（2.0）且未达高档。"),
                ("prose_3.0_high_4.0", 3.0, "- 边界论证：为何低于精确相邻高档（4.0）。"),
                ("prose_0.0_has_lower", 0.0, "- 补充：相邻低档：0.0 不存在。"),
                ("prose_4.0_has_higher", 4.0, "- 补充：相邻高档：4.0 不存在。"),
            ):
                chk = _check_case(score=sc, extra_prose=[bad_line])
                self.assertFalse(chk["ok"], label)
                self.assertIn("adjacent_tier_mismatch", {e["code"] for e in chk["errors"]}, label)

            # Valid exact prose comparison passes
            chk_good_prose = _check_case(
                score=3.3,
                extra_prose=["- 边界论证：为何高于精确相邻低档（3.0）且暂未达精确相邻高档（3.7）。"],
            )
            self.assertTrue(chk_good_prose["ok"], chk_good_prose["errors"])

    def test_explicit_metadata_cannot_disagree_with_report(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            w, v, _ = _build_v2_work_dir(Path(td), self._l2_report_dir, tag="fields")
            base = read_json(w / "scores.json")
            md = w / "method_review.md"
            original = md.read_text(encoding="utf-8")
            free = original.replace("核心论证", "最强反证的置信度：low，以下为核心论证")
            md.write_text(free, encoding="utf-8")
            valid = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertTrue(valid["ok"], valid["errors"])
            md.write_text(original.replace("锚点：", "锚点：9"), encoding="utf-8")
            bad = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("prose_json_anchor_mismatch", {e["code"] for e in bad["errors"]})
            # Trailing parenthetical note on confidence line & bold-wrapped colon on diagnostic state must still be caught
            md_trail = original.replace(
                "- **最终评分**：`2.7`（锚点：`2` · 置信度：`high`）",
                "- **最终评分**：`2.7`\n- **锚点**：`2`（基线锚点）\n- **置信度：** `low`（因轨迹仅局部可见）",
            )
            md.write_text(md_trail, encoding="utf-8")
            bad_trail = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("prose_json_confidence_mismatch", {e["code"] for e in bad_trail["errors"]})
            md_bold_colon = original.replace("- 定性态：`solid`", "- **定性态：** `decisive_flaw`")
            md.write_text(md_bold_colon, encoding="utf-8")
            bad_diag = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("prose_json_diagnostic_mismatch", {e["code"] for e in bad_diag["errors"]})
            md.write_text(original, encoding="utf-8")
            for field, code in (("adjacent_lower", "adjacent_tier_mismatch"),
                                ("adjacent_higher", "adjacent_tier_mismatch"),
                                ("confidence", "prose_json_confidence_mismatch"),
                                ("state", "prose_json_diagnostic_mismatch")):
                score = copy.deepcopy(base)
                if field == "state":
                    score["capability_diagnostics"][0]["state"] = "decisive_flaw"
                elif field == "confidence":
                    score["ratings"][0][field] = "low" if base["ratings"][0][field] != "low" else "high"
                else:
                    score["ratings"][0].pop(field)
                write_json(w / "scores.json", score)
                chk = check_method_evaluation(w, view_dir=v, formal=True)
                self.assertIn(code, {e["code"] for e in chk["errors"]}, field)

    def test_08_capability_diagnostics_validation_and_no_score_cap(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-diag-") as td:
            root = Path(td)
            wdir, vdir, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="diag")
            base_sdoc = read_json(wdir / "scores.json")
            base_md = (wdir / "method_review.md").read_text(encoding="utf-8")
            # Positive coverage of all 5 allowed diagnostic states
            self.assertEqual({d["state"] for d in base_sdoc["capability_diagnostics"]}, set(ALLOWED_DIAGNOSTIC_STATES))
            self.assertTrue(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])

            # Crucial invariant: all 5 capability_diagnostics == "decisive_flaw" + overall score=3.0 MUST PASS!
            all_flaw = copy.deepcopy(base_sdoc)
            all_flaw["ratings"] = [_make_v2_overall_rating(score=3.0)]
            all_flaw["capability_diagnostics"] = _make_v2_diagnostics(
                state_by_cap={cap: "decisive_flaw" for cap in CAPABILITY_DIAGNOSTIC_KEYS}
            )
            write_json(wdir / "scores.json", all_flaw)
            (wdir / "method_review.md").write_text(
                _render_v2_review_md(all_flaw["ratings"][0], all_flaw["capability_diagnostics"], run_id=all_flaw["run_id"]),
                encoding="utf-8",
            )
            chk_no_cap = check_method_evaluation(wdir, view_dir=vdir, formal=True)
            self.assertTrue(chk_no_cap["ok"], f"Python illegally capped/blocked overall=3.0: {chk_no_cap['errors']}")
            sealed_no_cap = root / "sealed_no_cap"
            self.assertTrue(seal_method_evaluation(wdir, out_dir=sealed_no_cap, view_dir=vdir)["verified"])

            # Restore baseline md & test negative mutations
            (wdir / "method_review.md").write_text(base_md, encoding="utf-8")
            bad_cases: List[Tuple[str, Any, str]] = [
                ("missing_cap", lambda d: d["capability_diagnostics"].pop(), "missing_capability_diagnostics"),
                ("dup_cap", lambda d: d["capability_diagnostics"].append(copy.deepcopy(d["capability_diagnostics"][0])), "duplicate_capability_diagnostic"),
                ("unknown_cap", lambda d: d["capability_diagnostics"][0].__setitem__("capability", "invented_cap"), "unknown_capability_diagnostic"),
                ("invalid_state", lambda d: d["capability_diagnostics"][0].__setitem__("state", "weak"), "invalid_diagnostic_state"),
                ("broken_report_anchor", lambda d: d["capability_diagnostics"][0].__setitem__("report_ref", "method_review.md#missing_diag"), "broken_report_anchor"),
                ("broken_finding_ref", lambda d: d["capability_diagnostics"][0].__setitem__("findings", ["F999"]), "broken_finding_ref"),
                ("empty_summary", lambda d: d["capability_diagnostics"][0].__setitem__("summary", "   "), "empty_diagnostic_summary"),
                ("forbidden_score", lambda d: d["capability_diagnostics"][0].__setitem__("score", 2.0), "forbidden_diagnostic_score"),
            ]
            for label, mut_fn, exp_code in bad_cases:
                mut = copy.deepcopy(base_sdoc)
                mut_fn(mut)
                write_json(wdir / "scores.json", mut)
                chk = check_method_evaluation(wdir, view_dir=vdir, formal=True)
                self.assertFalse(chk["ok"], label)
                self.assertIn(exp_code, {e["code"] for e in chk["errors"]}, f"{label}: got {chk['errors']}")

    def test_09_observations_nine_relations_and_execution_hygiene(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-obs-") as td:
            root = Path(td)
            # Build all 9 orthogonal relations (6 single-run + 3 longitudinal)
            all_nine_obs = [
                {
                    "unit": f"unit_{rel}",
                    "root": f"root_{rel}",
                    "relation": rel,
                    "state": states[0],
                    "ref": "method_review.md#obs_notes",
                    "findings": ["F01"],
                }
                for rel, states in ALLOWED_OBSERVATION_RELATIONS.items()
            ]
            self.assertEqual(len(all_nine_obs), 9)
            wdir, vdir, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="obs",
                observations=all_nine_obs,
                execution_hygiene={
                    "human_involvement": "minimal",
                    "iteration_testable": False,
                    "resource_visibility": "partial",
                    "details": {"tool_calls": 12, "rework_rounds": 1},
                },
            )
            chk_all9 = check_method_evaluation(wdir, view_dir=vdir, formal=True)
            self.assertTrue(chk_all9["ok"], chk_all9["errors"])

            base_sdoc = read_json(wdir / "scores.json")

            # Empty observations list [] is valid
            mut_empty = copy.deepcopy(base_sdoc)
            mut_empty["observations"] = []
            write_json(wdir / "scores.json", mut_empty)
            self.assertTrue(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])

            # Negative observation & execution_hygiene cases
            bad_cases: List[Tuple[str, Any, str]] = [
                ("bad_relation", lambda d: d["observations"][0].__setitem__("relation", "made_up_relation"), "invalid_observation_relation"),
                ("bad_state_single", lambda d: d["observations"][3].__setitem__("state", "not_a_claim_state"), "invalid_observation_state"),
                ("bad_state_long", lambda d: d["observations"][-1].__setitem__("state", "severe"), "invalid_observation_state"),
                ("broken_ref", lambda d: d["observations"][0].__setitem__("ref", "method_review.md#no_such_anchor"), "broken_report_anchor"),
                ("broken_finding", lambda d: d["observations"][0].__setitem__("findings", ["F404"]), "broken_finding_ref"),
                ("obs_score", lambda d: d["observations"][0].__setitem__("score", 1.0), "forbidden_observation_numeric"),
                ("obs_weight", lambda d: d["observations"][0].__setitem__("weight", 0.5), "forbidden_observation_numeric"),
                ("hygiene_nested_score", lambda d: d["execution_hygiene"]["details"].__setitem__("score", 3.0), "forbidden_execution_hygiene_score"),
                ("hygiene_list_nested_score", lambda d: d["execution_hygiene"].__setitem__("items", [{"score": 2.0}]), "forbidden_execution_hygiene_score"),
                ("hygiene_non_dict", lambda d: d.__setitem__("execution_hygiene", ["bad"]), "invalid_execution_hygiene"),
            ]
            for label, mut_fn, exp_code in bad_cases:
                mut = copy.deepcopy(base_sdoc)
                mut_fn(mut)
                write_json(wdir / "scores.json", mut)
                chk = check_method_evaluation(wdir, view_dir=vdir, formal=True)
                self.assertFalse(chk["ok"], label)
                self.assertIn(exp_code, {e["code"] for e in chk["errors"]}, f"{label}: got {chk['errors']}")


if __name__ == "__main__":
    unittest.main()
