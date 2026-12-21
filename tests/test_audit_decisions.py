"""Stage 3 tests: Hard Invariant 2 (Claim/Use Alignment & L1 Guard), Decision Chains, History Alias Expansion, Diff, SDK & CLI."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from evaluation.__main__ import main as cli_main
from evaluation.audit_check import check_evaluation
from evaluation.baseline import run_baseline
from evaluation.decisions import check_decisions, open_history
from evaluation.diff import compare_studies
from evaluation.intake import intake_directory
from evaluation.locators import write_json
from evaluation.sdk import open_study
from evaluation.store import StudyStore
from tests.test_intake_baseline import _minimal_matrix_triplet


def _make_two_product_study(root, study_id="ceramics-v1", *, co2_a=12.5, co2_b=14.0, demand_a=1.0):
    pkg = root / f"pkg-{study_id}"
    (pkg / "models" / "A" / "output").mkdir(parents=True)
    (pkg / "models" / "B" / "output").mkdir(parents=True)
    (pkg / "docs").mkdir(parents=True)
    (pkg / "history").mkdir(parents=True)

    for prod, co2, dem in (("A", co2_a, demand_a), ("B", co2_b, 1.0)):
        prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(co2, model_hash=f"mh-{prod}")
        if dem != 1.0:
            # Adjust demand & scaled outputs consistently
            p_obj = json.loads(prep_b)
            p_obj["numeric"]["y"] = [dem, 0.0]
            prep_b = (json.dumps(p_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            from evaluation.frozen import sha

            res_obj["preparedArtifactSha256"] = sha(prep_b)
            res_obj["x"] = [dem, 10.0 * dem]
            res_obj["g"] = [co2 * dem]
            res_obj["h"] = [co2 * dem]
            lcia_obj[0]["amount"] = co2 * dem
        (pkg / "models" / prod / "output" / "prepared.json").write_bytes(prep_b)
        write_json(pkg / "models" / prod / "output" / "result.json", res_obj)
        write_json(pkg / "models" / prod / "calc_lcia.json", lcia_obj)

    (pkg / "docs" / "meter.csv").write_text("item,kwh\nshared_kiln,900\n", encoding="utf-8")
    (pkg / "docs" / "spec.md").write_text("产品A和产品B共用电炉，无分表，按机时分配。\n产品B缺少抛光工序。\n", encoding="utf-8")
    (pkg / "history" / "events.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"at": "2025-05-01T08:00:00Z", "kind": "note", "session": "s1", "text": "初期暂按 50/50 均分电表"}, ensure_ascii=False),
                json.dumps({"at": "2025-05-02T09:00:00Z", "kind": "note", "session": "s1", "text": "拿到机时单，改为 120:180 分摊"}, ensure_ascii=False),
                json.dumps({"at": "2025-05-03T10:00:00Z", "kind": "tool", "session": "s1", "tool": "solve", "call": "c1", "text": "触发求解"}, ensure_ascii=False),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    write_json(
        pkg / "manifest.json",
        dict(
            company="澄湾试件",
            version=study_id,
            boundary="cradle-to-grave",
            products=[dict(id="A", name="陶瓷内衬 A"), dict(id="B", name="陶瓷内衬 B")],
            uses=[
                dict(
                    id="reproduce",
                    title="数值复算与可重现性",
                    question="产品 A 与 B 的已建模型是否可独立复算？",
                    products=["A", "B"],
                ),
                dict(
                    id="compare_ab",
                    title="跨产品优劣比较",
                    question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                    products=["A", "B"],
                    compare=[
                        dict(
                            id="cmp-ab",
                            left="A",
                            right="B",
                            direction="left-right",
                            products=["A", "B"],
                            question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                        )
                    ],
                ),
            ],
            models=[
                dict(case="mA", product="A", directory="models/A"),
                dict(case="mB", product="B", directory="models/B"),
            ],
        ),
    )
    base = root / "studies"
    intake_directory(pkg, study=study_id, base=base)
    store = StudyStore(study_id, base=base)
    run_baseline(store)
    return store


class HardInvariant2AuditTest(unittest.TestCase):
    def test_swapped_question_unbound_verdict_and_scoped_alt_l1_blocked(self):
        """P0-3 & P1-3: Swapped question, unbound L1 verdict, and scoped_alternative=L1 are ALL blocked."""
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp))
            bad_eval = dict(
                verdicts=[
                    dict(
                        id="v-rep",
                        question_id="reproduce",
                        use="reproduce",
                        products=["A", "B"],
                        original_question="产品 A 与 B 的已建模型是否可独立复算？",
                        level="L1",
                        summary="两款模型均可独立复算。",
                        evidence_refs=["native#/mA/panels/climate/net", "native#/mB/panels/climate/net"],
                    ),
                    dict(
                        id="v-cmp",
                        question_id="cmp-ab",
                        use="compare_ab",
                        products=["A", "B"],
                        original_question="产品 A 与 B 的已建模型是否可独立复算？",  # SWAPPED!
                        level="L4",
                        summary="弱命题替换",
                        counterexample="反例",
                        evidence_refs=["native#/mA/panels/climate/net"],
                        scoped_alternative=dict(scope="局部", level="L1", summary="偷换 L1"),  # ILLEGAL!
                    ),
                    dict(
                        id="v-smuggle",
                        use="compare_ab",  # Not in frozen_qs -> unbound!
                        products=["A"],
                        level="L1",
                        summary="偷渡的未绑定 L1",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                ]
            )
            res = check_evaluation(store, bad_eval)
            self.assertEqual(res["status"], "blocked")
            codes = {e["code"] for e in res["errors"]}
            self.assertTrue({"question_mismatch", "invalid_scoped_alternative", "unbound_verdict"} <= codes)

    def test_l1_blocked_by_scenarios_unresolved_omitted_calc_normative_unscoped_and_balance(self):
        """P0-1 & P0-2: Omitting calc#/ ref cannot bypass zero-spanning bounds or unresolved scenarios;
        normative conflict, unscoped EPA conflict, and non-closing balance all block L1."""
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp))
            ev = dict(
                facts=[
                    dict(id="f-shared", object="kiln-A@1/1", fact_type="allocated_by_runtime", summary="机时推算", refs=["spec#L1"])
                ],
                calculations=[
                    dict(
                        id="meter-bounds",
                        tool="bounds",
                        products=["A", "B"],
                        basis="共表约束",
                        refs=["meter#L2!kwh"],
                        input=dict(
                            variables=["A", "B"],
                            target={"A": 1, "B": -1},
                            constraints=[
                                dict(id="sum", layer="H", a={"A": 1, "B": 1}, lo=900, hi=900, source="meter#L2!kwh"),
                                dict(id="a_rng", layer="E", a={"A": 1}, lo=350, hi=550, group="g1", source="spec#L1"),
                                dict(id="b_rng", layer="E", a={"B": 1}, lo=350, hi=550, group="g2", source="spec#L1"),
                            ],
                        ),
                    ),
                    dict(
                        id="scen-ab",
                        tool="scenarios",
                        products=["A", "B"],
                        basis="多情景对比",
                        refs=["spec#L1"],
                        input=dict(
                            unit="kg CO2e",
                            delta=1.0,
                            rows=[
                                dict(id="s1", difference=[-2.0, -2.0], basis="情景1"),
                                dict(id="s2", difference=[2.0, 2.0], basis="情景2"),
                            ],
                        ),
                    ),
                    dict(
                        id="bal-a",
                        tool="balance",
                        products=["A"],
                        basis="质量不闭合",
                        refs=["meter#L2!kwh"],
                        input=dict(
                            rows=[
                                dict(id="in", role="input", interval=[100, 100], unit="kg", quantity="mass", boundary="kiln"),
                                dict(id="out", role="output", interval=[80, 80], unit="kg", quantity="mass", boundary="kiln"),
                            ]
                        ),
                    ),
                ],
                standards=dict(
                    epa=dict(
                        flows=[
                            dict(
                                id="epa-unscoped",
                                target="kiln-A@1/1",
                                # product intentionally omitted -> study-wide blocker!
                                basis="原卡声称实测",
                                source="verified_measure",
                                years=1,
                                geography="same",
                                technology=[True, True, True, True],
                                market_share=0.85,
                                adequate_period=True,
                                refs=["meter#L2!kwh"],
                            )
                        ]
                    ),
                    normative=[
                        dict(
                            code="GHG",
                            clauses=[dict(clause="Ch.9", topic="分配", state="conflict", basis="未按物理关系分摊", refs=["spec#L1"])],
                        )
                    ],
                ),
                verdicts=[
                    dict(
                        id="v-rep",
                        question_id="reproduce",
                        use="reproduce",
                        products=["A", "B"],
                        original_question="产品 A 与 B 的已建模型是否可独立复算？",
                        level="L1",
                        summary="可复算",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                    dict(
                        id="v-cmp",
                        question_id="cmp-ab",
                        use="compare_ab",
                        products=["A", "B"],
                        original_question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                        level="L1",
                        summary="A 优于 B",
                        # Deliberately omit calc#/ refs to test omission bypass resistance!
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                ],
            )
            res = check_evaluation(store, ev)
            self.assertEqual(res["status"], "blocked")
            illegal = {e["target"]: e["message"] for e in res["errors"] if e["code"] == "illegal_L1"}
            self.assertIn("v-rep", illegal)
            self.assertIn("v-cmp", illegal)
            self.assertIn("物理不闭合", illegal["v-rep"])
            self.assertIn("GHG", illegal["v-rep"])
            self.assertIn("跨越零点", illegal["v-cmp"])
            self.assertIn("多情景检验 scen-ab", illegal["v-cmp"])

            # Honest L2 + L4 with conditions & counterexample, but 4 missing standard families -> DRAFT (not READY)!
            ev["verdicts"][0]["level"] = "L2"
            ev["verdicts"][0]["conditions"] = "仅限已建模型数值重解，存在质量残差与前提冲突"
            ev["verdicts"][1]["level"] = "L4"
            ev["verdicts"][1]["counterexample"] = "观测约束区间 [-200, 200] 与情景 s2 均推翻 A 始终优于 B"
            res_draft = check_evaluation(store, ev)
            self.assertEqual(res_draft["status"], "draft")
            self.assertTrue(any(w["code"] == "missing_standard_family" for w in res_draft["warnings"]))
            # Explicitly accounting for remaining 4 families -> READY!
            for fam in ("pef", "epa", "ilcd", "ecoinvent"):
                ev["standards"][fam] = dict(status="not_applicable", basis="单测专注比较与规范冲突路径")
            res_ok = check_evaluation(store, ev)
            self.assertEqual(res_ok["status"], "ready")

    def test_sufficiency_gates_source_value_binding_and_meter_only_decision_warning(self):
        """External review counterexamples:
        1. Verdicts-only / empty standards cannot pass as 'ready' OR claim L1!
        2. CSV value mutation (900 -> 960) caught by source_bindings / value_ref!
        3. Decision chain claiming model_updated with ONLY meter CSV ref triggers weak_execution_evidence & execution_verified=False!
        """
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp))
            # 1. Verdicts-only with 2 L1 claims and empty standards/facts/lifecycle -> BLOCKED!
            verdicts_only = dict(
                verdicts=[
                    dict(
                        id="v-rep",
                        question_id="reproduce",
                        use="reproduce",
                        products=["A", "B"],
                        original_question="产品 A 与 B 的已建模型是否可独立复算？",
                        level="L1",
                        summary="可复算",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                    dict(
                        id="v-cmp",
                        question_id="cmp-ab",
                        use="compare_ab",
                        products=["A", "B"],
                        original_question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                        level="L1",
                        summary="A 优于 B",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                ]
            )
            chk_vo = check_evaluation(store, verdicts_only)
            self.assertEqual(chk_vo["status"], "blocked")
            errs = {e["target"]: e["message"] for e in chk_vo["errors"] if e["code"] == "illegal_L1"}
            self.assertIn("缺少五类标准评价记录", errs["v-rep"])
            self.assertIn("缺少已核实（verified）的全生命周期技术审计记录", errs["v-rep"])
            self.assertIn("比较型命题缺少覆盖全部待比产品的定量稳健性", errs["v-cmp"])

            # 1b. P0-1 & P0-3 bypass attempts:
            #     (a) all 5 standard families marked not_applicable -> blocked from L1!
            #     (b) empty pef.dnm (processes=[]) -> NOT counted as evaluated!
            #     (c) single-product calc or point-only 'difference' or 'equivalent' scenarios -> blocked from comparative L1!
            bypass_ev = dict(
                facts=[dict(id="f-ok", object="kiln", fact_type="metered", summary="直测", refs=["meter#L2!kwh"])],
                lifecycle_audit=[dict(id="la-ok", stage="manufacturing", products=["A", "B"], status="verified", severity="S1", summary="已核实", refs=["spec#L1"])],
                calculations=[
                    dict(
                        id="pt-diff",
                        tool="difference",
                        products=["A", "B"],
                        basis="点差值",
                        refs=["native#/mA/panels/climate/net"],
                        input=dict(left={"co2": 10.0}, right={"co2": 14.0}, basis="点差值", unit="kg CO2e"),
                    ),
                    dict(
                        id="eq-scen",
                        tool="scenarios",
                        products=["A", "B"],
                        basis="等价区间情景",
                        refs=["spec#L1"],
                        input=dict(unit="kg CO2e", delta=0.5, rows=[dict(id="s1", basis="b", difference=[0.05, 0.10])]),
                    ),
                ],
                standards=dict(
                    pef=dict(status="not_applicable", basis="skip"),
                    epa=dict(status="not_applicable", basis="skip"),
                    ilcd=dict(status="not_applicable", basis="skip"),
                    ecoinvent=dict(status="not_applicable", basis="skip"),
                    normative=dict(status="not_applicable", basis="skip"),
                ),
                verdicts=[
                    dict(
                        id="v-cmp",
                        question_id="cmp-ab",
                        use="compare_ab",
                        products=["A", "B"],
                        original_question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                        level="L1",
                        summary="A 优于 B",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    )
                ],
            )
            chk_bp = check_evaluation(store, bypass_ev)
            self.assertEqual(chk_bp["status"], "blocked")
            bp_msg = next(e["message"] for e in chk_bp["errors"] if e["code"] == "illegal_L1")
            self.assertIn("均无实质评价记录", bp_msg)
            self.assertIn("equivalent", bp_msg)

            # 2. Source-value mismatch caught when fact or calculation hardcodes 960 while CSV has 900!
            bad_val_ev = dict(
                facts=[dict(id="f-m", object="kiln", fact_type="allocated_by_runtime", summary="总电表", value=960, value_ref="meter#L2!kwh", refs=["meter#L2!kwh"])],
                calculations=[
                    dict(
                        id="b1",
                        tool="bounds",
                        products=["A", "B"],
                        basis="总电量约束",
                        refs=["meter#L2!kwh"],
                        source_bindings=[dict(ref="meter#L2!kwh", path="/constraints/0/lo")],
                        input=dict(
                            variables=["A", "B"],
                            target={"A": 1, "B": -1},
                            constraints=[dict(id="sum", layer="H", a={"A": 1, "B": 1}, lo=960, hi=960, source="meter#L2!kwh")],
                        ),
                    )
                ],
                verdicts=[],
            )
            chk_bv = check_evaluation(store, bad_val_ev)
            self.assertEqual(chk_bv["status"], "blocked")
            mismatch_targets = {e["target"] for e in chk_bv["errors"] if e["code"] == "source_value_mismatch"}
            self.assertEqual(mismatch_targets, {"fact:f-m", "calc:b1"})

            # 3. Decision chain claiming model_updated with ONLY raw meter CSV or non-model baseline# ref -> execution_verified=False!
            meter_only_dec = dict(
                chains=[
                    dict(
                        id="dc-meter-only",
                        topic="仅引电表或非模型基线元数据宣称已进入模型求解",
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
            self.assertEqual(chk_dec["summary"]["verified_model_updates"], 0)
            self.assertEqual(chk_dec["summary"]["unverified_model_updates"], 1)

            # 4. Empty chains=[] must NOT crash with UnboundLocalError!
            chk_empty = check_decisions(store, dict(scope=dict(summary="本期无建模变更"), chains=[]))
            self.assertEqual(chk_empty["status"], "ready")
            self.assertEqual(chk_empty["errors"], [])
            self.assertEqual(chk_empty["summary"]["chains"], 0)

            # 5. Decision chain citing ONLY top-level panels output (e.g. climate net) cannot verify a specific
            # input parameter change (e.g. 360 -> 800 kWh): triggers output_only_execution_ref & execution_verified=False!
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
            self.assertEqual(chk_po["summary"]["verified_model_updates"], 0)
            self.assertEqual(chk_po["summary"]["unverified_model_updates"], 1)

            # Plain metadata ref like native#/mA/product must NOT pass structural whitelist either!
            meta_only_dec = dict(
                chains=[
                    dict(
                        id="dc-meta-only",
                        topic="仅引产品名元数据",
                        products=["A"],
                        context="参数调整",
                        decision="改参数",
                        implementation=dict(status="model_updated", target="mA"),
                        refs=["native#/mA/product"],
                    )
                ]
            )
            chk_mo = check_decisions(store, meta_only_dec)
            self.assertIs(chk_mo["chains"][0]["implementation"]["execution_verified"], False)
            self.assertTrue(any(w["code"] == "weak_execution_evidence" for w in chk_mo["warnings"]))

            # Adding a model structure / process reference grants execution_verified=True
            panels_only_dec["chains"][0]["refs"].append("native#/mA/detail/graph/columns/0/instance")
            chk_ok = check_decisions(store, panels_only_dec)
            self.assertEqual(chk_ok["warnings"], [])
            self.assertIs(chk_ok["chains"][0]["implementation"]["execution_verified"], True)
            self.assertEqual(chk_ok["summary"]["verified_model_updates"], 1)


class DecisionChainDiffAndCLITest(unittest.TestCase):
    def test_decisions_pointer_event_range_and_cross_snapshot_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp))
            # Cross-snapshot packet (t1 + t2, NOT matching intake["timeline"]=['h1'])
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
            # P1-2: search finds events across t1/t2 even when intake["timeline"] == ["h1"]
            self.assertEqual(hist.search("重叠")["total"], 1)
            self.assertTrue(hist.has_ref("t1.e1-2"))
            self.assertEqual(hist.recall("t2.e1")["canonical"], "t1.e2")
            self.assertIn("t2.e2", hist.around("t2.e1", radius=1)["context"])

            # P1-2: pointer-only event_range and author statement MUST still trigger weak_execution_evidence!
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
            # Adding real verified execute event clears warning!
            dec["chains"][0]["refs"].append("t2.e3")
            chk2 = check_decisions(store, dec)
            self.assertEqual(chk2["warnings"], [])

    def test_diff_demand_mismatch_model_attribution_and_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_two_product_study(root, "ceramics-v1", co2_a=12.5, co2_b=14.0, demand_a=1.0)
            _make_two_product_study(root, "ceramics-v2", co2_a=11.0, co2_b=14.0, demand_a=2.0)

            diff = compare_studies("ceramics-v1", "ceramics-v2", base=root / "studies")
            self.assertTrue(diff["models_changed"])
            a_delta = next(d for d in diff["model_deltas"] if d["product"] == "A")
            # P0-5: Different demands (1.0 vs 2.0) MUST NOT subtract net values directly!
            self.assertEqual(a_delta["status"], "basis_mismatch")
            self.assertIsNone(a_delta["delta"])

            # P0-6: cutoff-details works via 1-arg SDK & CLI calc
            wb = open_study("ceramics-v1", base=root / "studies")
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

            # P1-1: CLI `check` returns exit code 1 when blocked!
            bad_ev = root / "bad_eval.json"
            write_json(bad_ev, dict(verdicts=[dict(id="v1", use="reproduce", products=["A"], level="L1", summary="bad", evidence_refs=[])]))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--base", str(root / "studies"), "check", "ceramics-v1", "--eval", str(bad_ev)])
            self.assertEqual(rc, 1)

            # P1-2: CLI `read` supports native#/, baseline#/ just like SDK!
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc2 = cli_main(["--base", str(root / "studies"), "read", "ceramics-v1", "native#/mA/panels/climate/net", "baseline#/summary/verified_models"])
            self.assertEqual(rc2, 0)
            read_out = json.loads(buf2.getvalue())
            self.assertAlmostEqual(read_out["native#/mA/panels/climate/net"], 12.5)
            self.assertEqual(read_out["baseline#/summary/verified_models"], 2)

            # P1-3 & P1-4: simulate with equivalent>0 (tolerance overlap) AND baseline process_failures block L1
            store_v1 = StudyStore("ceramics-v1", base=root / "studies")
            base_v1 = store_v1.load_baseline()
            base_pf = dict(base_v1, process_failures=[dict(source="bad_tidas", reason="broken json")])
            ev_pf = dict(
                verdicts=[
                    dict(
                        id="v-rep",
                        question_id="reproduce",
                        use="reproduce",
                        products=["A", "B"],
                        original_question="产品 A 与 B 的已建模型是否可独立复算？",
                        level="L1",
                        summary="尝试 L1",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                    dict(
                        id="v-cmp",
                        question_id="cmp-ab",
                        use="compare_ab",
                        products=["A", "B"],
                        original_question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                        level="L1",
                        summary="尝试在容差重叠下判 L1",
                        evidence_refs=["calc#/sim-eq/result/threshold"],
                    ),
                ],
                calculations=[
                    dict(
                        id="sim-eq",
                        tool="simulate",
                        products=["A", "B"],
                        basis="容差 1.0 下全部样本落在等价区间 [0.1, 0.5]",
                        refs=["spec#L1"],
                        input=dict(
                            seed=3,
                            n=100,
                            unit="kg CO2e",
                            delta=1.0,
                            variables={"u": dict(distribution="uniform", lo=0.1, hi=0.5, source="spec#L1", unit="kg CO2e")},
                            left=dict(base=10.0, weights={"u": 1.0}),
                            right=dict(base=10.0, weights={}),
                        ),
                    )
                ],
            )
            chk_pf = check_evaluation(store_v1, ev_pf, baseline=base_pf)
            self.assertEqual(chk_pf["status"], "blocked")
            err_by_target = {e["target"]: e["message"] for e in chk_pf["errors"] if e["code"] == "illegal_L1"}
            self.assertIn("TIDAS 过程文件解析失败", err_by_target.get("v-rep", ""))
            self.assertIn("配对不确定性传播", err_by_target.get("v-cmp", ""))

    def test_directory_history_handles_auto_ingested_and_diffed(self):
        """P1-6: intake_directory auto-admits history/*.md as SHA-pinned handles, isolates opinions, and supports HistoryView.diff."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg-dir-hist"
            (pkg / "docs").mkdir(parents=True)
            (pkg / "history").mkdir(parents=True)
            (pkg / "docs" / "notes.md").write_text("evidence note\n", encoding="utf-8")
            (pkg / "history" / "notes.md").write_text("rev1: 50/50 split\n", encoding="utf-8")
            (pkg / "history" / "rev2.md").write_text("rev2: 120:180 runtime split\n", encoding="utf-8")
            (pkg / "history" / "self_review.md").write_text("This final verdict concludes L1 compliant.\n", encoding="utf-8")
            write_json(
                pkg / "manifest.json",
                dict(company="测试厂", version="v1", products=[dict(id="A", name="产品A")]),
            )
            intake = intake_directory(pkg, study="dir-hist-v1", base=root / "studies")
            store = StudyStore("dir-hist-v1", base=root / "studies")
            hv = open_history(store, intake=intake)
            self.assertIsNotNone(hv)
            # docs/notes.md got 'notes', so history/notes.md MUST get a non-colliding alias!
            self.assertIn("notes", intake["documents"])
            self.assertNotIn("notes", hv.handles)
            self.assertEqual(len(hv.handles), 2)
            # self_review.md with verdict/opinion prose must be isolated!
            self.assertTrue(any("self_review.md" in d["path"] for d in intake["deferred"]))
            # Unified diff across the two local history handles works!
            h_keys = sorted(hv.handles)
            diff = hv.diff(h_keys[0], h_keys[1])
            self.assertGreater(diff["total"], 0)
            # Blind-eval UX fixes: diff across bare study.documents aliases & compact overview!
            (pkg / "docs" / "notes_v2.md").write_text("evidence note v2\n", encoding="utf-8")
            intake2 = intake_directory(pkg, study="dir-hist-v2", base=root / "studies")
            hv2 = open_history(StudyStore("dir-hist-v2", base=root / "studies"), intake=intake2)
            doc_diff = hv2.diff("notes", "notes_v2")
            self.assertGreater(doc_diff["total"], 0)
            ov_compact = hv2.overview()
            self.assertIsInstance(ov_compact["changes"], dict)
            self.assertIsInstance(hv2.overview(include_changes=True)["changes"], list)

    def test_multiversion_local_history_human_in_the_loop_cli_and_validation(self):
        """Auto-discover history/v1..v10 in numeric order, query --human/--actor via CLI,
        validate evolution + human_interventions (incl. reverted/partially_landed), and emit
        non-blocking warning when raw human interventions are unreferenced."""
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
                json.dumps({"at": "2026-01-05T15:00:00Z", "kind": "assistant", "text": "v10 合并模板重跑（省网因子被旧模板覆盖回 0.581）"}, ensure_ascii=False) + "\n",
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
            # Numeric natural order: v1 -> v2 -> v10 (NOT lexicographic v1 -> v10 -> v2!)
            self.assertEqual(intake["timeline"], ["v1", "v2", "v10"])
            store = StudyStore("hitl-v10", base=base)
            run_baseline(store)

            hv = open_history(store, intake=intake)
            ov = hv.overview()
            self.assertEqual(ov["timeline_order"], ["v1", "v2", "v10"])
            self.assertEqual(ov["human_interventions"]["count"], 2)
            self.assertEqual(ov["human_interventions"]["refs"], ["v1.e2", "v2.e2"])
            self.assertEqual(ov["time_span"], dict(earliest="2025-11-01T08:00:00Z", latest="2026-01-05T15:00:00Z"))

            # CLI `read --human` and `--actor`
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--base", str(base), "read", "hitl-v10", "--human"])
            self.assertEqual(rc, 0)
            cli_hits = json.loads(buf.getvalue())
            self.assertEqual([r["ref"] for r in cli_hits["results"]], ["v1.e2", "v2.e2"])

            buf_a = io.StringIO()
            with contextlib.redirect_stdout(buf_a):
                rc_a = cli_main(["--base", str(base), "read", "hitl-v10", "--actor", "EHS"])
            self.assertEqual(rc_a, 0)
            self.assertEqual([r["ref"] for r in json.loads(buf_a.getvalue())["results"]], ["v2.e2"])

            # 1. Omitting human_interventions when raw history has 2 human events -> non-blocking warning, still ready!
            dec_no_hi = dict(
                scope=dict(summary="仅写结论未填人工介入"),
                chains=[
                    dict(
                        id="dc1",
                        topic="电表分摊",
                        products=["A"],
                        context="无分表",
                        decision="按机时分摊",
                        implementation=dict(status="model_updated", target="mA"),
                        refs=["v1.e1", "v2.e1"],
                    )
                ],
            )
            chk_warn = check_decisions(store, dec_no_hi)
            self.assertEqual(chk_warn["status"], "ready")
            self.assertTrue(any(w["code"] == "unreferenced_human_interventions" for w in chk_warn["warnings"]))

            # 2. Complete longitudinal evolution + Human-in-the-Loop (1 landed + 1 reverted) -> clean & verified!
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
            self.assertEqual(chk_ok["summary"]["human_interventions_landed"], 1)
            self.assertEqual(chk_ok["summary"]["human_interventions_unlanded"], 1)
            self.assertEqual(chk_ok["summary"]["reverted"], 1)
            self.assertEqual(chk_ok["summary"]["evolution_steps"], 4)

            # 3. Broken ref inside evolution or human_interventions MUST be blocked!
            dec_bad = json.loads(json.dumps(dec_full))
            dec_bad["chains"][0]["human_interventions"][0]["refs"].append("v99.e99")
            chk_bad = check_decisions(store, dec_bad)
            self.assertEqual(chk_bad["status"], "blocked")
            self.assertTrue(any(e["code"] == "bad_ref" for e in chk_bad["errors"]))

            # 4. P1-5 & P1-6 regressions:
            # (a) Reverted parent chain citing native structure ref MUST NOT leak execution_verified=True to child hi!
            dec_leak = json.loads(json.dumps(dec_full))
            dec_leak["chains"][1]["refs"].append("native#/mA/detail/graph/columns/0/instance")
            dec_leak["chains"][1]["human_interventions"][0]["landed"] = "model_updated"
            dec_leak["chains"][1]["human_interventions"][0]["refs"] = ["v2.e2"]
            chk_leak = check_decisions(store, dec_leak)
            self.assertIs(chk_leak["chains"][1]["human_interventions"][0]["execution_verified"], False)
            self.assertTrue(any(w["code"] == "weak_human_intervention_proof" for w in chk_leak["warnings"]))

            # (b) chains=[] with raw human events still emits non-blocking unreferenced_human_interventions warning!
            chk_empty_hi = check_decisions(store, dict(scope=dict(summary="空链"), chains=[]))
            self.assertEqual(chk_empty_hi["status"], "ready")
            self.assertTrue(any(w["code"] == "unreferenced_human_interventions" for w in chk_empty_hi["warnings"]))

            # (c) is_human_event false-positive / false-negative matrix + Chinese --actor filter!
            from evaluation.frozen import is_human_event

            self.assertFalse(is_human_event({"actor": "企业ERP系统", "kind": "note"}))
            self.assertFalse(is_human_event({"actor": "企业AI助手", "kind": "assistant"}))
            self.assertFalse(is_human_event({"actor": "system_prompt", "kind": "prompt"}))
            self.assertFalse(is_human_event({"actor": "modeler", "kind": "feedback"}))
            self.assertTrue(is_human_event({"actor": "senior_engineer", "kind": "note"}))
            self.assertTrue(is_human_event({"actor": "lead_reviewer", "kind": "note"}))
            self.assertTrue(is_human_event({"kind": "user_prompt", "text": "纠偏"}))
            self.assertEqual(len(hv.search(actor="用户")["results"]), 2)


if __name__ == "__main__":
    unittest.main()
