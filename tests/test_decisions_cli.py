"""Decision history, version comparisons and the SDK and CLI entry points."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from evaluation import EVALUATOR_VERSION
from evaluation.__main__ import main as cli_main
from evaluation.audit_check import check_evaluation
from evaluation.baseline import run_baseline
from evaluation.decisions import check_decisions, open_history
from evaluation.diff import compare_studies
from evaluation.intake import intake_directory
from evaluation.locators import write_json
from evaluation.sdk import open_study
from evaluation.standards_eval import ASPECTS_ORDER
from evaluation.store import StudyStore
from tests.l2_fixtures import _clean_epa_flow, _make_two_product_study, _minimal_matrix_triplet


class DecisionChainDiffAndCLIV7Test(unittest.TestCase):
    def test_decisions_pointer_event_range_execution_proof_and_cross_snapshot_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp))
            # 1. Decision chain execution proof checks
            meter_only_dec = dict(
                chains=[
                    dict(
                        id="dc-meter-only",
                        topic="仅引电表宣称已进入模型求解",
                        products=["A", "B"],
                        context="拿到总电表 900 kWh",
                        decision="改用机时分摊",
                        implementation=dict(status="model_updated", target="mA"),
                        refs=["meter#L2!kwh", "baseline#/summary/documents"],
                    )
                ]
            )
            chk_dec = check_decisions(store, meter_only_dec)
            self.assertTrue(any(w["code"] == "weak_execution_evidence" for w in chk_dec["warnings"]))
            self.assertIs(chk_dec["chains"][0]["implementation"]["execution_verified"], False)

            chk_empty = check_decisions(store, dict(scope=dict(summary="本期无建模变更"), chains=[]))
            self.assertEqual(chk_empty["status"], "ready")
            self.assertEqual(chk_empty["summary"]["chains"], 0)

            panels_only_dec = dict(
                chains=[
                    dict(
                        id="dc-panels-only",
                        topic="电量改 800 kWh 但仅引顶层碳足迹净值",
                        products=["A"],
                        context="参数调整",
                        decision="改 800 kWh",
                        implementation=dict(status="model_updated", target="mA", before_value=360, after_value=800, unit="kWh"),
                        refs=["native#/mA/panels/climate/net"],
                    )
                ]
            )
            chk_po = check_decisions(store, panels_only_dec)
            self.assertTrue(any(w["code"] == "output_only_execution_ref" for w in chk_po["warnings"]))
            self.assertIs(chk_po["chains"][0]["implementation"]["execution_verified"], False)

            panels_only_dec["chains"][0]["refs"].append("native#/mA/detail/graph/columns/0/instance")
            chk_ok = check_decisions(store, panels_only_dec)
            self.assertEqual(chk_ok["warnings"], [])
            self.assertIs(chk_ok["chains"][0]["implementation"]["execution_verified"], True)

            # 2. Cross-snapshot packet search & alias expansion
            packet = dict(
                schema="lca-visible/3",
                aliases={"t2.e1": "t1.e2"},
                coverage=dict(t1=dict(recorded_events=2, visible_events=2), t2=dict(recorded_events=3, visible_events=3)),
                events={
                    "t1.e1": dict(row=1, session="s1", kind="note", text="起点", duplicates=[]),
                    "t1.e2": dict(row=2, session="s1", kind="note", text="重叠转折", duplicates=["t2.e1"]),
                    "t2.e2": dict(row=2, session="s1", kind="tool", tool="solve", call="c1", text="仅指针", duplicates=[]),
                    "t2.e3": dict(row=3, session="s1", kind="tool", tool="solve", call="c2", evidence=dict(action="execute", status="success", output=dict(bytes=120)), text="成功执行", duplicates=[]),
                },
                statements={"t1.h1": dict(topic="power", statement="自述已修改")},
                handles={},
                sessions={},
                changes=[],
            )
            store.save_history_packet(packet)
            hist = open_history(store)
            self.assertEqual(hist.search("重叠")["total"], 1)
            self.assertTrue(hist.has_ref("t1.e1-2"))
            self.assertEqual(hist.recall("t2.e1")["canonical"], "t1.e2")
            self.assertIn("t2.e2", hist.around("t2.e1", radius=1)["context"])

            dec = dict(
                scope=dict(summary="核查全部记录"),
                chains=[
                    dict(
                        id="dc1",
                        topic="分摊变更",
                        products=["A"],
                        context="无分表",
                        decision="改机时分摊",
                        implementation=dict(status="model_updated", target="mA", before_value=450, after_value=360, unit="kWh"),
                        refs=["t2.e2-2", "t1.h1"],
                    )
                ],
            )
            chk = check_decisions(store, dec)
            self.assertTrue(any(w["code"] == "weak_execution_evidence" for w in chk["warnings"]))
            dec["chains"][0]["refs"].append("t2.e3")
            chk2 = check_decisions(store, dec)
            self.assertEqual(chk2["warnings"], [])

    def test_v7_diff_version_separation_6_aspects_backlog_claims_sdk_and_cli(self):
        """v7 diff separates (production_version, evaluator_version), diffs 6 aspects, backlog & claims,
        preserves demand mismatch protection, and verifies SDK & CLI v7 outputs."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s1 = _make_two_product_study(root, "ceramics-v1", co2_a=12.5, co2_b=14.0, demand_a=1.0, indicators=["GWP100"])
            s2 = _make_two_product_study(root, "ceramics-v2", co2_a=11.0, co2_b=14.0, demand_a=2.0, indicators=["GWP100"])

            ev1 = dict(
                schema="lca-eval/7",
                facts=[dict(id="f1", object="kiln-meter", fact_type="metered", summary="电表", refs=["meter#L2!kwh"])],
                aspects=dict(
                    II_completeness=dict(
                        findings=[
                            dict(id="gap-1", stage="manufacturing", products=["B"], status="omitted", severity="S3", summary="漏抛光", refs=["spec#L2"])
                        ]
                    )
                ),
                standards=dict(
                    epa=dict(flows=[_clean_epa_flow("kiln-meter", "A")]),
                    ilcd=dict(status="not_applicable", basis="skip"),
                    ecoinvent=dict(status="not_applicable", basis="skip"),
                    normative=dict(status="not_applicable", basis="skip"),
                ),
                declared_claims=[
                    dict(id="cl-repro", claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求", products=["A", "B"], mapped_aspects=["II_completeness"], mapped_standards=["EPA"], status="not_met", summary="漏抛光", evidence_refs=["spec#L2"]),
                    dict(id="cl-cmp-ab", claim_text="在全部合理分摊条件下，产品 A 碳足迹始终低于产品 B", products=["A", "B"], kind="compare", direction="left-right", mapped_aspects=["IV_modelling", "V_uncertainty"], mapped_standards=["GHG", "ECO"], status="unknown", summary="待补算", evidence_refs=["spec#L1"]),
                ],
            )
            ev2 = json.loads(json.dumps(ev1))
            # In v2, gap-1 is closed and replaced by verified finding; cl-repro improves to conditional
            ev2["aspects"]["II_completeness"]["findings"] = [
                dict(id="ok-1", stage="manufacturing", products=["A", "B"], status="verified", severity="S0", summary="已补抛光", refs=["spec#L2"])
            ]
            ev2["declared_claims"][0]["status"] = "conditional"
            ev2["declared_claims"][0]["conditions"] = "已补抛光待第三方复核"
            ev2["declared_claims"][0]["summary"] = "已补齐抛光工序"
            s1.save_evaluation(ev1)
            s2.save_evaluation(ev2)

            diff = compare_studies("ceramics-v1", "ceramics-v2", base=root / "studies")
            self.assertEqual(diff["schema"], "lca-diff/7")
            self.assertEqual(diff["versions"]["before"]["production_version"], "ceramics-v1")
            self.assertEqual(diff["versions"]["before"]["evaluator_version"], EVALUATOR_VERSION)
            self.assertFalse(diff["evaluator_changed"])
            self.assertTrue(diff["models_changed"])
            self.assertEqual(diff["attribution"], "model_changed")
            a_delta = next(d for d in diff["model_deltas"] if d["product"] == "A")
            self.assertEqual(a_delta["status"], "basis_mismatch")
            self.assertIsNone(a_delta["delta"])

            # 6-aspect diff & backlog closed/added & claim transition
            self.assertEqual(diff["aspect_changes"]["II_completeness"]["before_status"], "gaps_found")
            self.assertEqual(diff["aspect_changes"]["II_completeness"]["after_status"], "clear")
            self.assertTrue(diff["aspect_changes"]["II_completeness"]["changed"])
            closed_ids = {x["id"] for x in diff["remediation_backlog"]["closed"]}
            self.assertEqual(closed_ids, {"gap-1", "claim:cl-repro"})
            self.assertEqual(diff["claim_changes"][0]["claim_id"], "cl-repro")
            self.assertEqual(diff["claim_changes"][0]["before_status"], "not_met")
            self.assertEqual(diff["claim_changes"][0]["after_status"], "conditional")

            # Same production snapshot re-evaluated under a bumped evaluator_version -> evaluator_version_changed!
            s3 = _make_two_product_study(root, "ceramics-v1-re", co2_a=12.5, co2_b=14.0, demand_a=1.0, indicators=["GWP100"])
            # Copy identical files? Actually make a direct clone of s1 with evaluator_version='7.1.0'
            import shutil

            s1_clone_dir = root / "studies" / "ceramics-v1-eval-next"
            shutil.copytree(s1.path, s1_clone_dir)
            clone_in = json.loads((s1_clone_dir / "intake.json").read_text(encoding="utf-8"))
            clone_in["id"] = "ceramics-v1-eval-next"
            clone_in["evaluator_version"] = "9.9.0"
            write_json(s1_clone_dir / "intake.json", clone_in)
            diff_ev = compare_studies("ceramics-v1", "ceramics-v1-eval-next", base=root / "studies")
            self.assertTrue(diff_ev["evaluator_changed"])
            self.assertFalse(diff_ev["models_changed"])
            self.assertFalse(diff_ev["evidence_changed"])
            self.assertEqual(diff_ev["attribution"], "evaluator_version_changed")
            self.assertEqual(diff_ev["versions"]["before"]["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(diff_ev["versions"]["after"]["evaluator_version"], "9.9.0")
            self.assertIsNotNone(s3)

            # SDK v7 properties & calculator
            wb = open_study("ceramics-v1", base=root / "studies")
            self.assertEqual(wb.branch, "external")
            self.assertEqual(wb.boundary, "cradle-to-grave")
            self.assertEqual(wb.indicators, ["GWP100"])
            self.assertEqual(len(wb.declared_claims), 2)
            self.assertAlmostEqual(wb.read("native#/mA/panels/climate/net"), 12.5)
            co = wb.calc(
                "cutoff-details",
                dict(
                    scope="final_exclusions",
                    denominator_basis="full",
                    exclusion_basis="verified",
                    closure_basis="closed",
                    categories=["climate"],
                    process_and_flows=dict(mass=dict(total=100, excluded=[1, 2], numerator_unit="kg", denominator_unit="kg", basis="b", resolved=True)),
                    process=dict(mass=dict(total=100, excluded=[1, 2], numerator_unit="kg", denominator_unit="kg", basis="b", resolved=True)),
                ),
            )
            self.assertEqual(co["process"]["mass"]["state"], "within")

            # CLI `check` returns exit code 1 on legacy verdicts!
            bad_ev = root / "bad_eval.json"
            write_json(bad_ev, dict(verdicts=[dict(id="v1", products=["A"], level="L1", summary="bad", evidence_refs=[])]))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--base", str(root / "studies"), "check", "ceramics-v1", "--eval", str(bad_ev)])
            self.assertEqual(rc, 1)

            # CLI `standards` emits v7 aspects + evaluator_version
            buf_s = io.StringIO()
            with contextlib.redirect_stdout(buf_s):
                rc_s = cli_main(["standards"])
            self.assertEqual(rc_s, 0)
            std_out = json.loads(buf_s.getvalue())
            self.assertEqual(std_out["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(set(std_out["aspects"].keys()), set(ASPECTS_ORDER))

            # CLI `read` supports native#/, baseline#/
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc2 = cli_main(["--base", str(root / "studies"), "read", "ceramics-v1", "native#/mA/panels/climate/net", "baseline#/summary/verified_models"])
            self.assertEqual(rc2, 0)
            read_out = json.loads(buf2.getvalue())
            self.assertAlmostEqual(read_out["native#/mA/panels/climate/net"], 12.5)
            self.assertEqual(read_out["baseline#/summary/verified_models"], 2)

    def test_directory_history_handles_auto_ingested_and_diffed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg-dir-hist"
            (pkg / "docs").mkdir(parents=True)
            (pkg / "history").mkdir(parents=True)
            (pkg / "docs" / "notes.md").write_text("evidence note\n", encoding="utf-8")
            (pkg / "history" / "notes.md").write_text("rev1: 50/50 split\n", encoding="utf-8")
            (pkg / "history" / "rev2.md").write_text("rev2: 120:180 runtime split\n", encoding="utf-8")
            (pkg / "history" / "self_review.md").write_text("This final verdict concludes L1 compliant.\n", encoding="utf-8")
            write_json(pkg / "manifest.json", dict(company="测试厂", version="v1", products=[dict(id="A", name="产品A")]))
            intake = intake_directory(pkg, study="dir-hist-v1", base=root / "studies")
            store = StudyStore("dir-hist-v1", base=root / "studies")
            hv = open_history(store, intake=intake)
            self.assertIsNotNone(hv)
            self.assertIn("notes", intake["documents"])
            self.assertNotIn("notes", hv.handles)
            self.assertEqual(len(hv.handles), 2)
            self.assertTrue(any("self_review.md" in d["path"] for d in intake["deferred"]))
            h_keys = sorted(hv.handles)
            self.assertGreater(hv.diff(h_keys[0], h_keys[1])["total"], 0)

    def test_multiversion_local_history_human_in_the_loop_cli_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg-hitl"
            (pkg / "models" / "A" / "output").mkdir(parents=True)
            (pkg / "docs").mkdir(parents=True)
            for v in ("v1", "v2", "v10"):
                (pkg / "history" / v).mkdir(parents=True)

            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5, model_hash="mh-hitl")
            (pkg / "models" / "A" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "models" / "A" / "output" / "result.json", res_obj)
            write_json(pkg / "models" / "A" / "calc_lcia.json", lcia_obj)
            (pkg / "docs" / "meter.csv").write_text("item,kwh\nkiln,900\n", encoding="utf-8")

            (pkg / "history" / "v1" / "events.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"at": "2025-11-01T08:00:00Z", "kind": "assistant", "text": "v1 初版按 50/50 均分电表"}, ensure_ascii=False),
                        json.dumps({"at": "2025-11-02T09:00:00Z", "kind": "user", "actor": "用户（项目负责人）", "text": "驳回均分，要求改按机时分摊"}, ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            (pkg / "history" / "v2" / "events.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"at": "2025-12-01T10:00:00Z", "kind": "tool", "tool": "solve", "call": "c2", "evidence": {"action": "solve", "status": "success", "exit_code": 0, "output": {"bytes": 64}}, "text": "v2 按机时重算"}, ensure_ascii=False),
                        json.dumps({"at": "2025-12-02T11:00:00Z", "kind": "human_intervention", "actor": "企业EHS工程师", "text": "请改用省网因子 0.625"}, ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            (pkg / "history" / "v10" / "events.jsonl").write_text(
                json.dumps({"at": "2026-01-05T15:00:00Z", "kind": "assistant", "text": "v10 合并模板重跑"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            write_json(
                pkg / "manifest.json",
                dict(
                    company="多版试件",
                    version="v10",
                    products=[dict(id="A", name="产品A")],
                    models=[dict(case="mA", product="A", directory="models/A")],
                ),
            )

            base = root / "studies"
            intake = intake_directory(pkg, study="hitl-v10", base=base)
            self.assertEqual(intake["timeline"], ["v1", "v2", "v10"])
            store = StudyStore("hitl-v10", base=base)
            run_baseline(store)

            hv = open_history(store, intake=intake)
            ov = hv.overview()
            self.assertEqual(ov["human_interventions"]["count"], 2)
            self.assertEqual(ov["human_interventions"]["refs"], ["v1.e2", "v2.e2"])

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--base", str(base), "read", "hitl-v10", "--human"])
            self.assertEqual(rc, 0)
            self.assertEqual([r["ref"] for r in json.loads(buf.getvalue())["results"]], ["v1.e2", "v2.e2"])

            dec_full = dict(
                scope=dict(summary="从 v1 至 v10 完整追溯", starting_point="v1 (2025-11-01)", version_span="v1 → v2 → v10"),
                chains=[
                    dict(
                        id="dc1",
                        topic="共用电表分摊切换",
                        products=["A"],
                        context="v1 初版缺少分表，暂用 50/50 均分",
                        decision="改按机时分摊并进入求解",
                        evolution=[
                            dict(version="v1", at="2025-11-01T08:00:00Z", actor="assistant", summary="初版采用 50/50 均分", refs=["v1.e1"]),
                            dict(version="v2", at="2025-12-01T10:00:00Z", actor="tool", summary="按机时重算并输出矩阵", refs=["v2.e1"]),
                        ],
                        human_interventions=[
                            dict(
                                actor="用户（项目负责人）",
                                version="v1",
                                at="2025-11-02T09:00:00Z",
                                intervention="驳回 50/50 均分，要求改按机时分摊",
                                response="v2 已按机时重算",
                                landed="model_updated",
                                refs=["v1.e2", "v2.e1"],
                            )
                        ],
                        implementation=dict(status="model_updated", target="mA"),
                        refs=["v1.e1", "v1.e2", "v2.e1", "native#/mA/detail/graph/columns/0/instance"],
                    ),
                    dict(
                        id="dc2",
                        topic="省网电力排放因子更新（v10 被覆盖回滚）",
                        products=["A"],
                        context="v2 期间 EHS 指出需换用省网因子",
                        decision="应改用 0.625，但 v10 合并模板后意外回退至 0.581",
                        evolution=[
                            dict(version="v2", at="2025-12-02T11:00:00Z", actor="企业EHS工程师", summary="提出改用省网因子 0.625", refs=["v2.e2"]),
                            dict(version="v10", at="2026-01-05T15:00:00Z", actor="assistant", summary="重跑模板时意外回滚为 0.581", refs=["v10.e1"]),
                        ],
                        human_interventions=[
                            dict(
                                actor="企业EHS工程师",
                                version="v2",
                                at="2025-12-02T11:00:00Z",
                                intervention="要求将电力因子由全国均价改为省网因子 0.625",
                                response="v2 曾响应，但 v10 重跑被旧模板覆盖",
                                landed="reverted",
                                refs=["v2.e2", "v10.e1"],
                            )
                        ],
                        implementation=dict(status="reverted", target="mA", before_value=0.625, after_value=0.581, unit="kg CO2e/kWh"),
                        refs=["v2.e2", "v10.e1"],
                    ),
                ],
            )
            chk_ok = check_decisions(store, dec_full)
            self.assertEqual(chk_ok["status"], "ready")
            self.assertEqual(chk_ok["warnings"], [])
            self.assertEqual(chk_ok["summary"]["human_interventions"], 2)

    def test_h1_decisions_explicit_aspect_id_preserved_and_invalid_rejected(self):
        """H1: check_decisions validates and preserves optional aspect_id (and alias aspect)
        into normalized chains and tables/decisions-effort.csv, rejecting invalid aspect_id."""
        from evaluation.reporting.tables import build_all_csv_tables

        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp), study_id="h1-dec-aspect")
            dec = dict(
                scope=dict(summary="验证显式 aspect_id 保留"),
                chains=[
                    dict(
                        id="dc-explicit",
                        # Topic contains '分配' (would heuristically infer IV_modelling),
                        # but explicit aspect_id MUST win!
                        topic="企业总账电力分配口径统一",
                        aspect_id="VI_enterprise_consistency",
                        products=["A", "B"],
                        context="多产品电表并账",
                        decision="统一按企业总账电力口径核算",
                        implementation=dict(status="document_only", target="总账说明"),
                        refs=["meter#L2!kwh"],
                    ),
                    dict(
                        id="dc-alias",
                        topic="通用边界说明",
                        aspect="II_completeness",
                        products=["A"],
                        context="边界界定",
                        decision="纳入全部主要工序",
                        implementation=dict(status="document_only", target="边界说明"),
                        refs=["spec#L1"],
                    ),
                ],
            )
            chk = check_decisions(store, dec)
            self.assertEqual(chk["status"], "ready")
            self.assertEqual(chk["chains"][0]["aspect_id"], "VI_enterprise_consistency")
            self.assertEqual(chk["chains"][1]["aspect_id"], "II_completeness")

            # Verify tables/decisions-effort.csv preserves the explicit aspect_id!
            bundle = dict(
                intake=store.load_intake(),
                baseline=store.load_baseline(),
                audit=check_evaluation(store, dict(schema="lca-eval/7")),
                decisions=chk,
            )
            _, dec_rows = build_all_csv_tables(bundle)["decisions-effort.csv"]
            self.assertEqual(dec_rows[0][3], "dc-explicit")
            self.assertEqual(dec_rows[0][5], "VI_enterprise_consistency")
            self.assertEqual(dec_rows[1][3], "dc-alias")
            self.assertEqual(dec_rows[1][5], "II_completeness")

            # Invalid aspect_id MUST block with code='invalid_aspect_id'
            bad_dec = dict(
                chains=[
                    dict(
                        id="dc-bad",
                        topic="非法方面编号",
                        aspect_id="VII_nonexistent",
                        products=["A"],
                        context="ctx",
                        decision="dec",
                        refs=["spec#L1"],
                    )
                ]
            )
            chk_bad = check_decisions(store, bad_dec)
            self.assertEqual(chk_bad["status"], "blocked")
            self.assertTrue(any(e["code"] == "invalid_aspect_id" and e["target"] == "dc-bad" for e in chk_bad["errors"]))


if __name__ == "__main__":
    unittest.main()
