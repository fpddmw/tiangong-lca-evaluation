"""Stage 3 tests (v7): 6-Aspect × Authoritative Standards, Hard Invariant 2 (Declared Claims Guard),
Remediation Backlog, Decision Chains, History Alias Expansion, Versioned Diff, SDK & CLI."""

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
from evaluation.reporting.build import render_report
from evaluation.reporting.verify import verify_report
from evaluation.sdk import open_study
from evaluation.standards_eval import ASPECTS_ORDER
from evaluation.store import StudyStore
from tests.test_intake_baseline import _minimal_matrix_triplet


def _make_two_product_study(
    root,
    study_id="ceramics-v1",
    *,
    co2_a=12.5,
    co2_b=14.0,
    demand_a=1.0,
    indicators=None,
    boundary="cradle-to-grave",
    branch="external",
    declared_claims=None,
):
    pkg = root / f"pkg-{study_id}"
    (pkg / "models" / "A" / "output").mkdir(parents=True)
    (pkg / "models" / "B" / "output").mkdir(parents=True)
    (pkg / "docs").mkdir(parents=True)
    (pkg / "history").mkdir(parents=True)

    for prod, co2, dem in (("A", co2_a, demand_a), ("B", co2_b, 1.0)):
        prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(co2, model_hash=f"mh-{prod}")
        if dem != 1.0:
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
    (pkg / "docs" / "spec.md").write_text(
        "产品A和产品B共用电炉，无分表，按机时分配。\n产品B缺少抛光工序。\n声明：产品A碳足迹低于产品B。\n",
        encoding="utf-8",
    )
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
    default_claims = [
        dict(
            id="cl-repro",
            claim_text="产品 A 与 B 的已建模型可独立复算且符合清单边界要求",
            source_ref="spec#L1",
            products=["A", "B"],
            kind="claim",
            mapped_aspects=["II_completeness"],
            mapped_standards=["EPA"],
        ),
        dict(
            id="cl-cmp-ab",
            claim_text="在全部合理分摊条件下，产品 A 碳足迹始终低于产品 B",
            source_ref="spec#L3",
            products=["A", "B"],
            kind="compare",
            left="A",
            right="B",
            direction="left-right",
            mapped_aspects=["IV_modelling", "V_uncertainty"],
            mapped_standards=["GHG", "ECO"],
        ),
    ]
    manifest = dict(
        company="澄湾试件",
        version=study_id,
        branch=branch,
        boundary=boundary,
        products=[dict(id="A", name="陶瓷内衬 A"), dict(id="B", name="陶瓷内衬 B")],
        declared_claims=default_claims if declared_claims is None else declared_claims,
        models=[
            dict(case="mA", product="A", directory="models/A"),
            dict(case="mB", product="B", directory="models/B"),
        ],
    )
    if indicators is not None:
        manifest["indicators"] = indicators
    write_json(pkg / "manifest.json", manifest)
    base = root / "studies"
    intake_directory(pkg, study=study_id, base=base)
    store = StudyStore(study_id, base=base)
    run_baseline(store)
    return store


def _clean_epa_flow(target="kiln-meter", product="A"):
    return dict(
        id=f"epa-{target}",
        target=target,
        product=product,
        basis="实测电表",
        source="verified_measure",
        years=1,
        geography="same",
        technology=[True, True, True, True],
        market_share=0.9,
        adequate_period=True,
        refs=["meter#L2!kwh"],
    )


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
            self.assertIn("cl-unk", m4_errs)
            self.assertIn("unk-ii-a", m4_errs["cl-unk"])
            self.assertIn("cl-su", m4_errs)
            self.assertIn("su-iii-b", m4_errs["cl-su"])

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
                    dict(id="f-e1-alloc", object="kiln-split", products=["A"], fact_type="allocated_by_runtime", evidence_level_claimed="E1", root_cause="foreground_evidence_gap", summary="机时分摊却宣称 E1", refs=["spec#L1"]),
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
            fpc_ids = [c["fact_id"] for c in res_m5["fact_provenance_conflicts"]]
            self.assertEqual(fpc_ids, ["f-e1-alloc", "f-e2-proxy", "f-e3-miss"])
            self.assertEqual(res_m5["standards"]["fact_provenance_conflicts"], res_m5["fact_provenance_conflicts"])
            self.assertEqual(res_m5["aspect_profiles"]["III_data_quality"]["status"], "conflict")
            bl_by_id = {x["id"]: x for x in res_m5["remediation_backlog"]}
            self.assertEqual(bl_by_id["fact_provenance:f-e1-alloc"]["aspect_id"], "III_data_quality")
            self.assertEqual(bl_by_id["fact_provenance:f-e1-alloc"]["severity"], "S2")
            self.assertEqual(bl_by_id["fact_provenance:f-e2-proxy"]["root_cause"], "background_db_gap")
            self.assertEqual(bl_by_id["fact_provenance:f-e3-miss"]["severity"], "S3")
            dq_err = next(e["message"] for e in res_m5["errors"] if e["code"] == "illegal_claim_met")
            self.assertIn("f-e1-alloc", dq_err)
            self.assertIn("f-e2-proxy", dq_err)
            self.assertNotIn("f-e3-miss", dq_err)  # scoped to product B, not A!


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
