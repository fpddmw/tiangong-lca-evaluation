"""Declared claims, evidence reconciliation and the L2 audit safeguards."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from evaluation import EVALUATOR_VERSION
from evaluation.audit_check import check_evaluation
from evaluation.locators import write_json
from evaluation.reporting.build import render_report
from evaluation.reporting.verify import verify_report
from evaluation.standards_eval import ASPECTS_ORDER
from tests.l2_fixtures import _clean_epa_flow, _make_two_product_study


class HardInvariant2AuditV7Test(unittest.TestCase):
    def test_legacy_verdicts_and_lifecycle_audit_hard_rejected(self):
        """v7 MUST reject legacy verdicts / L1-L4 tables and legacy lifecycle_audit keys."""
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp))
            legacy_ev = dict(
                verdicts=[dict(id="v1", level="L1", products=["A"], summary="old L1", evidence_refs=["spec#L1"])],
                lifecycle_audit=[dict(id="la1", stage="manufacturing", products=["A"], status="verified", severity="S1", summary="old")],
            )
            res = check_evaluation(store, legacy_ev)
            self.assertEqual(res["schema"], "lca-check/7")
            self.assertEqual(res["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(res["status"], "blocked")
            codes = {e["code"] for e in res["errors"]}
            self.assertIn("legacy_verdicts_removed", codes)
            self.assertIn("legacy_lifecycle_audit_removed", codes)

    def test_claim_text_mismatch_missing_conditions_counterexample_and_scope_only_guard(self):
        """Hard Invariant 2: rewritten claim_text, missing conditions/counterexample,
        and scope_only-only standards cannot claim 'met'."""
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(
                Path(tmp),
                indicators=["GWP100"],
                declared_claims=[
                    dict(
                        id="cl-iso",
                        claim_text="产品 A 符合 GB/T 24067 与 ISO 14044 核算要求",
                        source_ref="spec#L1",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["GBCFP", "ISO"],
                    ),
                    dict(
                        id="cl-cond",
                        claim_text="产品 B 完整覆盖所有工序",
                        source_ref="spec#L2",
                        products=["B"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                    ),
                ],
            )
            ev = dict(
                schema="lca-eval/7",
                facts=[dict(id="f1", object="kiln-meter", fact_type="metered", evidence_level_claimed="E1", summary="实测", refs=["meter#L2!kwh"])],
                aspects=dict(
                    II_completeness=dict(
                        findings=[
                            dict(
                                id="f-ok-a",
                                stage="manufacturing",
                                products=["A"],
                                standard_refs=["GBCFP:6.3"],
                                status="verified",
                                severity="S0",
                                summary="产品 A 已核实",
                                refs=["meter#L2!kwh"],
                            )
                        ]
                    )
                ),
                standards=dict(
                    epa=dict(status="not_applicable", basis="仅测 scope_only 阻断"),
                    ilcd=dict(status="not_applicable", basis="仅测 scope_only 阻断"),
                    ecoinvent=dict(status="not_applicable", basis="仅测 scope_only 阻断"),
                    normative=[
                        dict(code="GBCFP", clauses=[dict(clause="6.3", topic="边界", state="supported", basis="无正文仅范围", refs=["spec#L1"])]),
                        dict(code="ISO", clauses=[dict(clause="4.2", topic="边界", state="supported", basis="无正文仅范围", refs=["spec#L1"])]),
                    ],
                ),
                declared_claims=[
                    dict(
                        id="cl-iso",
                        claim_text="产品 A 符合 GB/T 24067 与 ISO 14044 核算要求",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["GBCFP", "ISO"],
                        status="met",  # BLOCKED because both GBCFP and ISO are scope_only!
                        summary="宣称完全满足",
                        evidence_refs=["spec#L1"],
                    ),
                    dict(
                        id="cl-cond",
                        claim_text="产品 B 覆盖核心工序",  # REWRITTEN -> claim_text_mismatch!
                        products=["B"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                        status="conditional",  # MISSING conditions!
                        summary="有条件成立",
                        evidence_refs=["spec#L2"],
                    ),
                    dict(
                        id="cl-extra-refuted",
                        claim_text="额外主张未提供 source_ref 与 counterexample",
                        products=["B"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                        status="refuted",
                        summary="被推翻",
                        evidence_refs=["spec#L2"],
                    ),
                ],
            )
            res = check_evaluation(store, ev)
            self.assertEqual(res["status"], "blocked")
            codes = {e["code"] for e in res["errors"]}
            self.assertTrue(
                {"illegal_claim_met", "claim_text_mismatch", "missing_conditions", "missing_source_ref", "missing_counterexample"} <= codes
            )
            met_err = next(e["message"] for e in res["errors"] if e["code"] == "illegal_claim_met")
            self.assertIn("scope_only", met_err)

            # Changing cl-iso to 'scope_only' and fixing cl-cond passes cleanly as 'ready'!
            ev["declared_claims"] = [
                dict(
                    id="cl-iso",
                    claim_text="产品 A 符合 GB/T 24067 与 ISO 14044 核算要求",
                    products=["A"],
                    mapped_aspects=["II_completeness"],
                    mapped_standards=["GBCFP", "ISO"],
                    status="scope_only",
                    summary="缺授权正文，仅限公开范围核查",
                    evidence_refs=["spec#L1"],
                ),
                dict(
                    id="cl-cond",
                    claim_text="产品 B 完整覆盖所有工序",
                    products=["B"],
                    mapped_aspects=["II_completeness"],
                    mapped_standards=["EPA"],
                    status="conditional",
                    conditions="需补测抛光工序",
                    summary="核心烧成已覆盖，抛光缺失",
                    evidence_refs=["spec#L2"],
                ),
            ]
            res_ok = check_evaluation(store, ev)
            self.assertEqual(res_ok["status"], "ready")
            self.assertEqual(res_ok["standards"]["coverage"]["pef"]["status"], "not_applicable")
            self.assertEqual(res_ok["claims_denominator"]["expected"], 2)
            self.assertEqual(res_ok["claims_denominator"]["answered"], 2)

    def test_claim_met_blocked_by_background_db_gap_balance_normative_and_reversible_compare(self):
        """ZERO exemption for root_cause='background_db_gap', plus balance non-closure,
        normative conflict, and reversible comparison bounds/scenarios all block status='met'."""
        with tempfile.TemporaryDirectory() as tmp:
            store = _make_two_product_study(Path(tmp), indicators=["GWP100"])
            ev = dict(
                schema="lca-eval/7",
                facts=[
                    dict(
                        id="f-bg-gap",
                        object="kiln-A@1/1",
                        fact_type="industry_proxy",
                        root_cause="background_db_gap",
                        summary="背景库缺失区域电炉因子，暂用行业代理",
                        refs=["spec#L1"],
                    )
                ],
                findings=[
                    # Top-level findings merged cleanly into aspects!
                    dict(
                        id="find-bg-s3",
                        aspect="II_completeness",
                        stage="raw_materials",
                        products=["A"],
                        standard_refs=["EPA:5.2"],
                        status="incomplete",
                        severity="S3",
                        impact_share_est=0.42,
                        root_cause="background_db_gap",
                        remediation_action="替换为区域实测背景数据集",
                        summary="背景库关键原料代理缺口（占比约 42%）",
                        refs=["spec#L1"],
                    ),
                    dict(
                        id="find-polish-s2",
                        aspect="II_completeness",
                        stage="manufacturing",
                        products=["B"],
                        standard_refs=["GBCFP:6.3"],
                        status="omitted",
                        severity="S2",
                        impact_share_est=0.15,
                        root_cause="foreground_evidence_gap",
                        remediation_action="补测产品 B 抛光工序电耗",
                        summary="产品 B 遗漏抛光工序",
                        refs=["spec#L2"],
                    ),
                    dict(
                        id="find-small-s3",
                        aspect="IV_modelling",
                        stage="manufacturing",
                        products=["A", "B"],
                        standard_refs=["ISO:4.3.4"],
                        status="conflict",
                        severity="S3",
                        impact_share_est=0.12,
                        root_cause="foreground_modeling_error",
                        remediation_action="按物理机时重新分配共表电量",
                        summary="共表电量分配不符合物理关系",
                        refs=["spec#L1"],
                    ),
                ],
                calculations=[
                    dict(
                        id="meter-bounds",
                        tool="bounds",
                        aspect="IV_modelling",
                        products=["A", "B"],
                        basis="共表约束",
                        refs=["meter#L2!kwh"],
                        source_bindings=[dict(ref="meter#L2!kwh", path="/constraints/0/lo")],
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
                                id="epa-bg",
                                target="kiln-A@1/1",
                                product="A",
                                basis="声称实测",
                                source="verified_measure",
                                years=1,
                                geography="same",
                                technology=[True, True, True, True],
                                market_share=0.85,
                                adequate_period=True,
                                root_cause="background_db_gap",
                                refs=["meter#L2!kwh"],
                            )
                        ]
                    ),
                    ilcd=dict(status="not_applicable", basis="单测聚焦 EPA/ECO/GHG"),
                    ecoinvent=dict(
                        exchanges=[
                            dict(
                                id="eco-unprop",
                                target="kiln-A@1/1",
                                product="A",
                                database_version="ecoinvent 3.9.1",
                                exchange_type="intermediate",
                                ratings=dict(reliability=4, completeness=2, temporal=2, geographic=2, technology=3),
                                basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                                propagated=False,
                                root_cause="background_db_gap",
                                refs=["spec#L1"],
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
                declared_claims=[
                    dict(
                        id="cl-repro",
                        claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求",
                        products=["A", "B"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                        status="met",  # BLOCKED by background_db_gap S3 finding, EPA premise conflict, balance!
                        summary="可复算",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                    dict(
                        id="cl-cmp-ab",
                        claim_text="在全部合理分摊条件下，产品 A 碳足迹始终低于产品 B",
                        products=["A", "B"],
                        kind="compare",
                        direction="left-right",
                        mapped_aspects=["IV_modelling", "V_uncertainty"],
                        mapped_standards=["GHG", "ECO"],
                        status="met",  # BLOCKED by reversible bounds/scenarios (even without citing calc#/) + GHG conflict!
                        summary="A 优于 B",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                ],
            )
            res = check_evaluation(store, ev)
            self.assertEqual(res["status"], "blocked")
            illegal = {e["target"]: e["message"] for e in res["errors"] if e["code"] == "illegal_claim_met"}
            self.assertIn("cl-repro", illegal)
            self.assertIn("cl-cmp-ab", illegal)
            self.assertIn("find-bg-s3", illegal["cl-repro"])
            self.assertIn("EPA", illegal["cl-repro"])
            self.assertIn("物理不闭合", illegal["cl-repro"])
            self.assertIn("跨越零点", illegal["cl-cmp-ab"])
            self.assertIn("多情景检验 scen-ab", illegal["cl-cmp-ab"])
            self.assertIn("GHG", illegal["cl-cmp-ab"])

            # Verify 6-aspect profiles auto-derived deterministically
            self.assertEqual(list(res["aspect_profiles"].keys()), list(ASPECTS_ORDER))
            self.assertEqual(res["aspect_profiles"]["II_completeness"]["status"], "conflict")  # balance calc conflict
            self.assertEqual(res["aspect_profiles"]["III_data_quality"]["status"], "conflict")  # EPA premise conflict
            self.assertEqual(res["aspect_profiles"]["IV_modelling"]["status"], "conflict")  # GHG + finding conflict
            self.assertEqual(res["aspect_profiles"]["V_uncertainty"]["status"], "conditional")  # unpropagated eco exchange
            self.assertEqual(res["aspect_profiles"]["I_significance"]["status"], "not_evaluated")
            self.assertNotIn("PEF", res["aspect_profiles"]["III_data_quality"]["applicable_standards"])

            # Verify deterministic remediation_backlog priority sorting: S3 (impact_share_est desc, None last) > S2 > ...
            ev["declared_claims"][0]["status"] = "not_met"
            ev["declared_claims"][1]["status"] = "refuted"
            ev["declared_claims"][1]["counterexample"] = "观测区间 [-200, 200] 与情景 s2 均推翻 A 始终低于 B"
            res_ready = check_evaluation(store, ev)
            self.assertEqual(res_ready["status"], "ready")
            bl = res_ready["remediation_backlog"]
            # First two items MUST be S3 with impact_share_est 0.42 then 0.12!
            self.assertEqual(bl[0]["id"], "find-bg-s3")
            self.assertEqual(bl[0]["severity"], "S3")
            self.assertEqual(bl[0]["root_cause"], "background_db_gap")
            self.assertEqual(bl[1]["id"], "find-small-s3")
            self.assertEqual(bl[1]["severity"], "S3")
            # Next S3 items have impact_share_est=None, sorted by id (claim:cl-cmp-ab, claim:cl-repro, normative:GHG:Ch.9)
            s3_none_ids = [x["id"] for x in bl if x["severity"] == "S3" and x["impact_share_est"] is None]
            self.assertEqual(s3_none_ids, sorted(s3_none_ids))
            self.assertIn("normative:GHG:Ch.9", s3_none_ids)
            self.assertIn("claim:cl-cmp-ab", s3_none_ids)
            self.assertIn("claim:cl-repro", s3_none_ids)
            # S2 items come after S3: find-polish-s2 (0.15) BEFORE None-share S2 items (premise conflicts & unpropagated)!
            s2_items = [x for x in bl if x["severity"] == "S2"]
            self.assertEqual(s2_items[0]["id"], "find-polish-s2")
            self.assertTrue(any(x["id"] == "unpropagated:eco-unprop" for x in s2_items))

    def test_comparison_scope_and_sign_through_report(self):
        """A local contrast neither proves nor overturns a statement about the whole product."""
        total = "GWP100 已建工序合计，指定分配情景"
        unit = "kg CO2e/件"

        def contrast(cid, scope, values):
            return dict(
                id=cid, tool="scenarios", products=["A", "B"], comparison_scope=scope,
                basis=scope, refs=["meter#L2!kwh"],
                input=dict(unit=unit, delta=0, rows=[
                    dict(id=f"s{i}", basis=scope, difference=[x, x]) for i, x in enumerate(values)
                ]),
            )

        with tempfile.TemporaryDirectory() as tmp:
            for name, ids, relation, expected in (
                ("base", ["total"], "lower", True),
                ("extra", ["total", "power"], "lower", True),
                ("wrong-direction", ["total"], "higher", False),
                ("missing-total", ["other"], "lower", False),
                ("same-direction-extra", ["total", "other"], "lower", True),
                ("reversible", ["total"], "lower", False),
                ("unreported-reversal", ["other", "total"], "lower", False),
                ("opposite-uncited", ["total", "opposite"], "lower", False),
                ("extra-scenario", ["total"], "lower", True),
                ("touch-zero", ["total"], "lower", False),
            ):
                with self.subTest(case=name):
                    wording = "低于" if relation == "lower" else "高于"
                    claim = dict(
                        id="pair", claim_text=f"两个指定情景下已建工序单件碳足迹 A 均{wording} B",
                        products=["A", "B"], kind="compare", left="A", right="B", direction="left-right",
                        comparison_scope=total, relation=relation, unit=unit, scenario_ids=["s0", "s1"],
                        mapped_aspects=["V_uncertainty"], mapped_standards=["GHG"],
                    )
                    store = _make_two_product_study(
                        Path(tmp), name, indicators=["GWP100"], declared_claims=[claim],
                    )
                    # Shared 900 kWh, 36 and 54 units. The non-electric difference is -1.5 per unit.
                    flip = name in ("reversible", "missing-total", "unreported-reversal")
                    power = [0.5 * (x / 36 - (900 - x) / 54) for x in (351.36, 450 if flip else 403.2)]
                    calculations = {
                        "total": contrast("total", total, [x - 1.5 for x in power]),
                        "other": contrast("other", "仅非电工序", [-1.5, -1.5]),
                        "power": contrast("power", "仅烧成用电", power),
                        "opposite": contrast("opposite", total, [1, 2]),
                    }
                    if name == "extra-scenario":
                        calculations["total"]["input"]["rows"].append(
                            dict(id="s2", basis="另试一个未在声明中指定的情景", difference=[0.5, 1])
                        )
                    if name == "touch-zero":
                        calculations["total"]["input"]["rows"][1]["difference"] = [-0.3, 0]
                    refs = [f"calc#/{ids[0]}/result"]
                    evaluation = dict(
                        schema="lca-eval/7",
                        facts=[dict(id="meter", object="kiln", fact_type="metered", value=900,
                                    value_ref="meter#L2!kwh", summary="总表", refs=["meter#L2!kwh"])],
                        findings=[dict(id="paired", stage="cross_stage", aspect="V_uncertainty",
                                       products=["A", "B"], status="verified", severity="S0",
                                       summary="两情景已复算", refs=refs)],
                        standards=dict(
                            **{k: dict(status="not_applicable", basis="合成对照") for k in ("epa", "ilcd", "ecoinvent")},
                            normative=[dict(code="GHG", clauses=[dict(
                                clause="Ch.9", topic="分配", state="supported", basis="合成原卡", refs=["spec#L1"],
                            )])],
                        ),
                        calculations=[calculations[k] for k in ids],
                        declared_claims=[dict(id="pair", claim_text=claim["claim_text"], status="met",
                                              summary="核验成立", evidence_refs=refs)],
                    )
                    checked = check_evaluation(store, evaluation)
                    if expected:
                        self.assertEqual(checked["status"], "ready", checked["errors"])
                        report = Path(tmp) / f"report-{name}"
                        render_report(store, evaluation=evaluation, out_dir=report)
                        self.assertTrue(verify_report(report)["ok"])
                    else:
                        self.assertIn("illegal_claim_met", {e["code"] for e in checked["errors"]})

                    if name == "base":
                        original = calculations["total"]
                        for changed in (
                            dict(original, comparison_scope=None),
                            dict(original, input=dict(original["input"], unit="kg CO2e/kg")),
                            dict(original, input=dict(original["input"], rows=original["input"]["rows"][:1])),
                            dict(original, products=["B", "A"]),
                            dict(original, direction="right-left"),
                        ):
                            bad = check_evaluation(store, dict(evaluation, calculations=[changed]))
                            self.assertIn("illegal_claim_met", {e["code"] for e in bad["errors"]})
                        reversed_calc = dict(original, products=["B", "A"], direction="right-left")
                        ok = check_evaluation(store, dict(evaluation, calculations=[reversed_calc]))
                        self.assertEqual(ok["status"], "ready", ok["errors"])
                        for change in (dict(relation="higher"), dict(left="B", right="A"), dict(kind="claim")):
                            altered = dict(evaluation["declared_claims"][0], **change)
                            bad = check_evaluation(store, dict(evaluation, declared_claims=[altered]))
                            self.assertIn("comparison_mismatch", {e["code"] for e in bad["errors"]})
                        # Report verification must also check the frozen predicate, not trust 'met'.
                        record_path = report / "evidence/record.json"
                        record = json.loads(record_path.read_text())
                        record["audit"]["declared_claims"][0]["relation"] = "higher"
                        record_path.chmod(0o600)
                        write_json(record_path, record)
                        self.assertTrue(any("relation" in msg for msg in verify_report(report)["errors"]))

    def test_clean_claim_met_passes_and_source_value_binding_still_enforced(self):
        """A genuinely verified claim with positive facts, verified aspect finding,
        substantive standard evaluation, and unanimous comparison calc CAN pass as status='met';
        CSV value drift (900 -> 960) is still caught loudly."""
        with tempfile.TemporaryDirectory() as tmp:
            sample_claim = "在指定的 50 次配对模拟中，产品 A 的单件碳足迹每次都低于产品 B"
            store = _make_two_product_study(Path(tmp), indicators=["GWP100"], declared_claims=[
                dict(id="cl-repro", claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求", products=["A", "B"]),
                dict(id="cl-cmp-ab", claim_text=sample_claim, products=["A", "B"], kind="compare",
                     left="A", right="B", direction="left-right"),
            ])
            clean_ev = dict(
                schema="lca-eval/7",
                facts=[
                    dict(id="f-ok", object="kiln-meter", fact_type="metered", value=900, value_ref="meter#L2!kwh", summary="电表直测 900 kWh", refs=["meter#L2!kwh"])
                ],
                aspects=dict(
                    II_completeness=dict(
                        findings=[
                            dict(id="f-ii-ok", stage="manufacturing", products=["A", "B"], status="verified", severity="S0", summary="边界完整", refs=["meter#L2!kwh"])
                        ]
                    ),
                    IV_modelling=dict(
                        findings=[
                            dict(id="f-iv-ok", stage="manufacturing", products=["A", "B"], status="verified", severity="S0", summary="物理分配核实", refs=["spec#L1"])
                        ]
                    ),
                    V_uncertainty=dict(
                        findings=[
                            dict(id="f-v-ok", stage="cross_stage", products=["A", "B"], status="verified", severity="S0", summary="配对不确定性检验单向稳健", refs=["calc#/sim-ok/result/threshold"])
                        ]
                    ),
                    VI_enterprise_consistency=dict(status="not_applicable", basis="单测不涉及跨厂并账"),
                ),
                calculations=[
                    dict(
                        id="sim-ok",
                        comparison_scope="单件 GWP100，指定的 50 次配对模拟",
                        tool="simulate",
                        products=["A", "B"],
                        basis="全样本 A 严格低于 B（无等价/平局）",
                        refs=["spec#L1"],
                        input=dict(
                            seed=7,
                            n=50,
                            unit="kg CO2e",
                            delta=0.1,
                            variables={"u": dict(distribution="uniform", lo=-0.2, hi=0.2, source="spec#L1", unit="kg CO2e")},
                            left=dict(base=12.5, weights={"u": 1.0}),
                            right=dict(base=14.0, weights={}),
                        ),
                    )
                ],
                standards=dict(
                    epa=dict(flows=[_clean_epa_flow("kiln-meter", "A")]),
                    ilcd=dict(status="not_applicable", basis="单测聚焦 EPA/ECO/GHG"),
                    ecoinvent=dict(
                        exchanges=[
                            dict(
                                id="eco-ok",
                                target="kiln-meter",
                                product="A",
                                database_version="ecoinvent 3.9.1",
                                exchange_type="intermediate",
                                ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                                basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                                propagated=True,
                                refs=["meter#L2!kwh"],
                            )
                        ]
                    ),
                    normative=[
                        dict(code="GHG", clauses=[dict(clause="Ch.9", topic="分配", state="supported", basis="公开标准核实", refs=["spec#L1"])])
                    ],
                ),
                declared_claims=[
                    dict(
                        id="cl-repro",
                        claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求",
                        products=["A", "B"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                        status="met",
                        summary="全部核验通过",
                        evidence_refs=["native#/mA/panels/climate/net", "meter#L2!kwh"],
                    ),
                    dict(
                        id="cl-cmp-ab",
                        claim_text=sample_claim,
                        products=["A", "B"],
                        kind="compare",
                        comparison_scope="单件 GWP100，指定的 50 次配对模拟", unit="kg CO2e", relation="lower",
                        direction="left-right",
                        mapped_aspects=["IV_modelling", "V_uncertainty"],
                        mapped_standards=["GHG", "ECO"],
                        status="met",
                        summary="全样本单向成立",
                        evidence_refs=["calc#/sim-ok/result/threshold"],
                    ),
                ],
            )
            res = check_evaluation(store, clean_ev)
            self.assertEqual(res["errors"], [])
            self.assertEqual(res["status"], "ready")
            self.assertEqual(res["aspect_profiles"]["II_completeness"]["status"], "clear")
            self.assertEqual(res["aspect_profiles"]["VI_enterprise_consistency"]["status"], "not_applicable")
            self.assertEqual(res["summary"]["claim_statuses"], {"met": 2})

            # Source-value mismatch caught when fact or calc hardcodes 960 while CSV has 900!
            bad_val = dict(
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
            )
            chk_bv = check_evaluation(store, bad_val)
            self.assertEqual(chk_bv["status"], "blocked")
            mismatch_targets = {e["target"] for e in chk_bv["errors"] if e["code"] == "source_value_mismatch"}
            self.assertEqual(mismatch_targets, {"fact:f-m", "calc:b1"})

            # Omitting frozen claims keeps status='draft' with unanswered_declared_claims warning
            ev_unanswered = dict(clean_ev, declared_claims=[clean_ev["declared_claims"][0]])
            res_unans = check_evaluation(store, ev_unanswered)
            self.assertEqual(res_unans["status"], "draft")
            self.assertEqual(res_unans["claims_denominator"]["unanswered"], ["cl-cmp-ab"])
            self.assertTrue(any(w["code"] == "unanswered_declared_claims" for w in res_unans["warnings"]))

            # Baseline process_failures and simulate tolerance overlap block status='met'!
            base_pf = dict(store.load_baseline(), process_failures=[dict(source="bad_tidas", reason="broken json")])
            ev_tol = json.loads(json.dumps(clean_ev))
            ev_tol["calculations"][0]["input"]["delta"] = 5.0  # makes all samples equivalent!
            chk_pf = check_evaluation(store, ev_tol, baseline=base_pf)
            self.assertEqual(chk_pf["status"], "blocked")
            errs = {e["target"]: e["message"] for e in chk_pf["errors"] if e["code"] == "illegal_claim_met"}
            self.assertIn("TIDAS 过程文件解析失败", errs["cl-repro"])
            self.assertIn("配对不确定性传播", errs["cl-cmp-ab"])

            # undelivered claim honesty guard: delivered product cannot be marked 'undelivered'
            ev_undel = json.loads(json.dumps(clean_ev))
            ev_undel["declared_claims"][0]["status"] = "undelivered"
            chk_undel = check_evaluation(store, ev_undel)
            self.assertEqual(chk_undel["status"], "blocked")
            self.assertTrue(any(e["code"] == "invalid_undelivered" for e in chk_undel["errors"]))

            # Frozen claim without source_ref (e.g. from release README) is accepted without source_ref error
            store_nosrc = _make_two_product_study(
                Path(tmp) / "sub",
                study_id="nosrc-v1",
                indicators=["GWP100"],
                declared_claims=[
                    dict(
                        id="cl-readme",
                        claim_text="来自发布说明的总体碳足迹声明",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                    )
                ],
            )
            ev_nosrc = dict(
                schema="lca-eval/7",
                facts=[dict(id="f1", object="kiln-meter", fact_type="metered", summary="直测", refs=["meter#L2!kwh"])],
                aspects=dict(
                    II_completeness=dict(
                        findings=[dict(id="ok-a", stage="manufacturing", products=["A"], status="verified", severity="S0", summary="已核", refs=["meter#L2!kwh"])]
                    )
                ),
                standards=dict(
                    epa=dict(flows=[_clean_epa_flow("kiln-meter", "A")]),
                    ilcd=dict(status="not_applicable", basis="skip"),
                    ecoinvent=dict(status="not_applicable", basis="skip"),
                    normative=dict(status="not_applicable", basis="skip"),
                ),
                declared_claims=[
                    dict(
                        id="cl-readme",
                        claim_text="来自发布说明的总体碳足迹声明",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                        status="met",
                        summary="核验通过",
                        evidence_refs=["meter#L2!kwh"],
                    )
                ],
            )
            chk_nosrc = check_evaluation(store_nosrc, ev_nosrc)
            self.assertEqual(chk_nosrc["errors"], [])
            self.assertEqual(chk_nosrc["status"], "ready")

    def test_h2_m4_m5_hard_invariant_2_tightening_and_fact_evidence_level_reconciliation(self):
        """H2: empty mapped_standards + only scope_only normative (or all-inapplicable clauses) blocks 'met'.
        M4: left/right comparison without kind/direction requires robustness calc; status='unknown' & severity='SU' block 'met'.
        M5: evidence_level_claimed (E1-E5) vs fact_type deterministically flags fact_provenance_conflicts,
            surfaces in remediation_backlog under III_data_quality, and blocks 'met' on III_data_quality claims."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 1. H2: mapped_standards=[] with ONLY scope_only normative MUST block 'met'!
            store_h2 = _make_two_product_study(
                root / "h2",
                study_id="h2-scope-only",
                indicators=["GWP100"],
                declared_claims=[
                    dict(
                        id="cl-empty-std",
                        claim_text="产品 A 边界完整",
                        source_ref="spec#L1",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=[],
                    )
                ],
            )
            ev_h2 = dict(
                schema="lca-eval/7",
                facts=[dict(id="f1", object="kiln-meter", fact_type="metered", evidence_level_claimed="E1", summary="直测", refs=["meter#L2!kwh"])],
                aspects=dict(
                    II_completeness=dict(
                        findings=[dict(id="ok-a", stage="manufacturing", products=["A"], status="verified", severity="S0", summary="已核实", refs=["meter#L2!kwh"])]
                    )
                ),
                standards=dict(
                    epa=dict(status="not_applicable", basis="仅测 H2"),
                    ilcd=dict(status="not_applicable", basis="仅测 H2"),
                    ecoinvent=dict(status="not_applicable", basis="仅测 H2"),
                    normative=[
                        dict(code="ISO", clauses=[dict(clause="4.2", topic="边界", state="supported", basis="无正文仅范围", refs=["spec#L1"])])
                    ],
                ),
                declared_claims=[
                    dict(
                        id="cl-empty-std",
                        claim_text="产品 A 边界完整",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=[],
                        status="met",
                        summary="宣称满足",
                        evidence_refs=["meter#L2!kwh"],
                    )
                ],
            )
            res_h2 = check_evaluation(store_h2, ev_h2)
            self.assertEqual(res_h2["status"], "blocked")
            met_errs = [e["message"] for e in res_h2["errors"] if e["code"] == "illegal_claim_met"]
            self.assertTrue(met_errs and "scope_only" in met_errs[0])

            # H2b: public_guide standard whose ONLY clauses are state='inapplicable' also cannot satisfy substantive check!
            ev_h2["standards"]["normative"] = [
                dict(code="GHG", clauses=[dict(clause="Ch.6", topic="边界", state="inapplicable", basis="不适用", refs=["spec#L1"])])
            ]
            res_h2_inapp = check_evaluation(store_h2, ev_h2)
            self.assertEqual(res_h2_inapp["status"], "blocked")
            self.assertTrue(any(e["code"] == "illegal_claim_met" for e in res_h2_inapp["errors"]))
            ev_h2["declared_claims"][0]["mapped_standards"] = ["GHG"]
            res_h2_inapp_mapped = check_evaluation(store_h2, ev_h2)
            self.assertEqual(res_h2_inapp_mapped["status"], "blocked")
            self.assertTrue(any(e["code"] == "illegal_claim_met" for e in res_h2_inapp_mapped["errors"]))

            # 2. M4: left/right without kind/direction requires comparison calc; status='unknown' & severity='SU' block 'met'
            store_m4 = _make_two_product_study(
                root / "m4",
                study_id="m4-guards",
                indicators=["GWP100"],
                declared_claims=[
                    dict(
                        id="cl-lr-cmp",
                        claim_text="产品 A 低于产品 B（仅填 left/right）",
                        source_ref="spec#L3",
                        products=["A", "B"],
                        left="A",
                        right="B",
                        mapped_aspects=["IV_modelling"],
                        mapped_standards=["EPA"],
                    ),
                    dict(
                        id="cl-unk",
                        claim_text="产品 A 边界核查结论",
                        source_ref="spec#L1",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                    ),
                    dict(
                        id="cl-su",
                        claim_text="产品 B 质量核查结论",
                        source_ref="spec#L2",
                        products=["B"],
                        mapped_aspects=["III_data_quality"],
                        mapped_standards=["EPA"],
                    ),
                ],
            )
            ev_m4 = dict(
                schema="lca-eval/7",
                facts=[dict(id="f1", object="kiln-meter", fact_type="metered", summary="直测", refs=["meter#L2!kwh"])],
                aspects=dict(
                    II_completeness=dict(
                        findings=[
                            dict(id="ok-ii-a", stage="manufacturing", products=["A"], status="verified", severity="S0", summary="已核实", refs=["meter#L2!kwh"]),
                            dict(id="unk-ii-a", stage="end_of_life", products=["A"], status="unknown", severity="S1", summary="末期去向未知", refs=["spec#L1"]),
                        ]
                    ),
                    III_data_quality=dict(
                        findings=[
                            dict(id="ok-iii-b", stage="manufacturing", products=["B"], status="verified", severity="S0", summary="已核实", refs=["meter#L2!kwh"]),
                            dict(id="su-iii-b", stage="manufacturing", products=["B"], status="conditional", severity="SU", summary="严重度未判定高风险", refs=["spec#L2"]),
                        ]
                    ),
                    IV_modelling=dict(
                        findings=[
                            dict(id="ok-iv-ab", stage="manufacturing", products=["A", "B"], status="verified", severity="S0", summary="已核实", refs=["spec#L1"]),
                        ]
                    ),
                ),
                standards=dict(
                    epa=dict(flows=[_clean_epa_flow("kiln-meter", "A")]),
                    ilcd=dict(status="not_applicable", basis="skip"),
                    ecoinvent=dict(status="not_applicable", basis="skip"),
                    normative=dict(status="not_applicable", basis="skip"),
                ),
                declared_claims=[
                    dict(
                        id="cl-lr-cmp",
                        claim_text="产品 A 低于产品 B（仅填 left/right）",
                        products=["A", "B"],
                        left="A",
                        right="B",
                        mapped_aspects=["IV_modelling"],
                        mapped_standards=["EPA"],
                        status="met",
                        summary="宣称 A 低于 B",
                        evidence_refs=["native#/mA/panels/climate/net"],
                    ),
                    dict(
                        id="cl-unk",
                        claim_text="产品 A 边界核查结论",
                        products=["A"],
                        mapped_aspects=["II_completeness"],
                        mapped_standards=["EPA"],
                        status="met",
                        summary="宣称边界满足",
                        evidence_refs=["meter#L2!kwh"],
                    ),
                    dict(
                        id="cl-su",
                        claim_text="产品 B 质量核查结论",
                        products=["B"],
                        mapped_aspects=["III_data_quality"],
                        mapped_standards=["EPA"],
                        status="met",
                        summary="宣称质量满足",
                        evidence_refs=["spec#L2"],
                    ),
                ],
            )
            res_m4 = check_evaluation(store_m4, ev_m4)
            self.assertEqual(res_m4["status"], "blocked")
            m4_errs = {e["target"]: e["message"] for e in res_m4["errors"] if e["code"] == "illegal_claim_met"}
            self.assertIn("cl-lr-cmp", m4_errs)
            self.assertIn("比较型主张缺少覆盖全部待比产品的定量稳健性", m4_errs["cl-lr-cmp"])
            # Minor S1 unknown finding no longer guilt-by-association blocks an otherwise verified claim
            self.assertNotIn("cl-unk", m4_errs)
            self.assertIn("cl-su", m4_errs)
            self.assertIn("su-iii-b", m4_errs["cl-su"])

            # Direct conflict finding (even S2) OR explicit contradicts_claims (even S2 omitted) MUST block met
            ev_m4_ok = copy.deepcopy(ev_m4)
            ev_m4_ok["aspects"]["II_completeness"]["findings"].append(
                dict(id="conf-ii-a", stage="manufacturing", products=["A"], status="conflict", severity="S2", summary="直接矛盾", refs=["spec#L1"])
            )
            res_conf = check_evaluation(store_m4, ev_m4_ok)
            conf_errs = {e["target"]: e["message"] for e in res_conf["errors"] if e["code"] == "illegal_claim_met"}
            self.assertIn("cl-unk", conf_errs)
            self.assertIn("conf-ii-a", conf_errs["cl-unk"])

            ev_m4_contra = copy.deepcopy(ev_m4)
            ev_m4_contra["aspects"]["II_completeness"]["findings"].append(
                dict(
                    id="omit-polish-a",
                    stage="manufacturing",
                    products=["A"],
                    status="omitted",
                    severity="S2",
                    contradicts_claims=["cl-unk"],
                    summary="缺失主张声称覆盖的抛光工序",
                    refs=["spec#L1"],
                )
            )
            res_contra = check_evaluation(store_m4, ev_m4_contra)
            contra_errs = {e["target"]: e["message"] for e in res_contra["errors"] if e["code"] == "illegal_claim_met"}
            self.assertIn("cl-unk", contra_errs)
            self.assertIn("omit-polish-a", contra_errs["cl-unk"])

            store_flex = _make_two_product_study(root / "flex", study_id="flex-ready", indicators=["GWP100"], declared_claims=[])
            ev_flex = dict(
                schema="lca-eval/7",
                facts=[dict(id="f1", object="kiln-meter", products=["A"], fact_type="metered", summary="直测", refs=["meter#L2!kwh"])],
                aspects=dict(
                    I_significance=dict(
                        summary="电窑主导排放，稳健成立",
                        findings=[dict(id="ok-sig", stage="manufacturing", products=["A"], status="verified", severity="S0", summary="热点稳健", refs=["meter#L2!kwh"])],
                    )
                ),
                standards=dict(epa=dict(flows=[_clean_epa_flow("kiln-meter", "A")])),  # ilcd/ecoinvent/normative omitted
            )
            res_flex = check_evaluation(store_flex, ev_flex)
            self.assertEqual(res_flex["status"], "ready", res_flex["errors"])
            self.assertEqual(sorted(res_flex["standards"]["summary"]["missing_families"]), ["ecoinvent", "ilcd", "normative"])
            self.assertTrue(any(w["code"] == "missing_standard_family" for w in res_flex["warnings"]))

            # 3. M5: evidence_level_claimed (E1-E5) vs fact_type deterministic provenance conflicts
            store_m5 = _make_two_product_study(
                root / "m5",
                study_id="m5-provenance",
                indicators=["GWP100"],
                declared_claims=[
                    dict(
                        id="cl-dq",
                        claim_text="产品 A 数据质量满足一级实测要求",
                        source_ref="spec#L1",
                        products=["A"],
                        mapped_aspects=["III_data_quality"],
                        mapped_standards=["EPA"],
                    )
                ],
            )
            ev_m5 = dict(
                schema="lca-eval/7",
                facts=[
                    dict(id="f-ok-e1", object="kiln-meter", products=["A"], fact_type="metered", evidence_level_claimed="E1", summary="直测无冲突", refs=["meter#L2!kwh"]),
                    dict(id="f-e1-alloc", object="kiln-split", products=["A"], fact_type="allocated_by_runtime", evidence_level_claimed="E1", root_cause="foreground_evidence_gap", summary="原件已披露机时分摊，未宣称独立直测", refs=["spec#L1"]),
                    dict(id="f-e1-alloc-direct", object="kiln-direct-lie", products=["A"], fact_type="allocated_by_runtime", evidence_level_claimed="E1", claims_direct_metering=True, root_cause="foreground_evidence_gap", summary="机时分摊却宣称独立分表直测", refs=["spec#L1"]),
                    dict(id="f-e1-unverified", object="kiln-unver", products=["A"], fact_type="unverified_measure", evidence_level_claimed="E1", root_cause="foreground_evidence_gap", summary="未核实实测却宣称 E1", refs=["spec#L1"]),
                    dict(id="f-e2-proxy", object="grid-bg", products=["A"], fact_type="industry_proxy", evidence_level_claimed="E2", root_cause="background_db_gap", summary="行业代理却宣称 E2", refs=["spec#L1"]),
                    dict(id="f-e3-miss", object="waste-flow", products=["B"], fact_type="missing", evidence_level_claimed="E3", root_cause="foreground_evidence_gap", summary="缺失事实却宣称 E3", refs=["spec#L2"]),
                    dict(id="f-e5-miss-ok", object="minor-aux", products=["B"], fact_type="missing", evidence_level_claimed="E5", summary="缺失且如实标 E5 无冲突", refs=["spec#L2"]),
                ],
                aspects=dict(
                    III_data_quality=dict(
                        findings=[
                            dict(id="ok-dq-a", stage="manufacturing", products=["A"], status="verified", severity="S0", summary="已核实", refs=["meter#L2!kwh"])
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
                    dict(
                        id="cl-dq",
                        claim_text="产品 A 数据质量满足一级实测要求",
                        products=["A"],
                        mapped_aspects=["III_data_quality"],
                        mapped_standards=["EPA"],
                        status="met",  # BLOCKED by f-e1-alloc & f-e2-proxy!
                        summary="宣称一级实测",
                        evidence_refs=["meter#L2!kwh"],
                    )
                ],
            )
            res_m5 = check_evaluation(store_m5, ev_m5)
            self.assertEqual(res_m5["status"], "blocked")
            # Genuine overclaims (proxy/missing/unverified/explicit-direct-metering-lie) remain hard conflicts;
            # disclosed allocated->E1 without explicit direct-metering claim stays definition friction note
            fpc_ids = [c["fact_id"] for c in res_m5["fact_provenance_conflicts"]]
            self.assertEqual(fpc_ids, ["f-e1-alloc-direct", "f-e1-unverified", "f-e2-proxy", "f-e3-miss"])
            self.assertEqual([n["fact_id"] for n in res_m5["fact_provenance_notes"]], ["f-e1-alloc"])
            self.assertTrue(any(w["code"] == "evidence_level_definition_friction" for w in res_m5["warnings"]))
            self.assertEqual(res_m5["standards"]["fact_provenance_conflicts"], res_m5["fact_provenance_conflicts"])
            self.assertEqual(res_m5["aspect_profiles"]["III_data_quality"]["status"], "conflict")
            bl_by_id = {x["id"]: x for x in res_m5["remediation_backlog"]}
            self.assertNotIn("fact_provenance:f-e1-alloc", bl_by_id)
            self.assertIn("fact_provenance:f-e1-alloc-direct", bl_by_id)
            self.assertIn("fact_provenance:f-e1-unverified", bl_by_id)
            self.assertEqual(bl_by_id["fact_provenance:f-e2-proxy"]["aspect_id"], "III_data_quality")
            self.assertEqual(bl_by_id["fact_provenance:f-e2-proxy"]["severity"], "S2")
            self.assertEqual(bl_by_id["fact_provenance:f-e2-proxy"]["root_cause"], "background_db_gap")
            self.assertEqual(bl_by_id["fact_provenance:f-e3-miss"]["severity"], "S3")
            dq_err = next(e["message"] for e in res_m5["errors"] if e["code"] == "illegal_claim_met")
            self.assertNotIn("f-e1-alloc]", dq_err)
            self.assertIn("f-e1-alloc-direct", dq_err)
            self.assertIn("f-e1-unverified", dq_err)
            self.assertIn("f-e2-proxy", dq_err)
            self.assertNotIn("f-e3-miss", dq_err)  # scoped to product B, not A!


if __name__ == "__main__":
    unittest.main()
