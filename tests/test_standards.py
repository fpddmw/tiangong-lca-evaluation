"""Stage 1 tests: decoupled pure LCA math kernel & Hard Invariant 1 (Fact-to-Standard Premise Binding)."""

import math
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from evaluation.analysis import CALCULATORS, calculator
from evaluation.analysis import data_quality as dq
from evaluation.analysis import exchange_quality as eq
from evaluation.locators import lookup, read_locator, validate_locator, write_json
from evaluation.standards_eval import (
    ASPECTS_META,
    ASPECTS_ORDER,
    ROOT_CAUSES,
    evaluate_standards,
    load_standards_registry,
)
from evaluation.units import convert


class UnitsAndLocatorsTest(unittest.TestCase):
    def test_unit_conversion_exact_and_guards(self):
        self.assertEqual(convert(0.1, "kWh", "MJ", "energy"), 0.36)
        self.assertEqual(convert(2.5, "t", "kg", "mass"), 2500.0)
        self.assertEqual(convert(1.5, "m³", "L", "volume"), 1500.0)
        with self.assertRaises(ValueError):
            convert(10, "kg", "kWh")
        with self.assertRaises(ValueError):
            convert(10, "bananas", "bananas", quantity="mass")
        with self.assertRaises(ValueError):
            convert(10, "", "")

    def test_locator_security_and_rfc6901(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            root.mkdir()
            outside = Path(tmp) / "secret.txt"
            outside.write_text("top-secret\n", encoding="utf-8")
            (root / "link_dir").symlink_to(tmp)
            write_json(root / "ledger.json", {"plant": {"power_kwh": 900}, "a/b": [10, 20]})
            (root / "flows.csv").write_text("item,amount\nfurnace,360\n", encoding="utf-8")
            (root / "notes.md").write_text("line1\x0cline2\nline3\n", encoding="utf-8")
            docs = {
                "ledger": {"file": "ledger.json"},
                "flows": {"file": "flows.csv"},
                "notes": {"file": "notes.md"},
                "abs": {"file": str(outside)},
                "trav": {"file": "../secret.txt"},
                "sym": {"file": "link_dir/secret.txt"},
            }
            self.assertEqual(read_locator(root, docs, "ledger#/plant/power_kwh"), 900)
            self.assertEqual(read_locator(root, docs, "ledger#/a~1b/1"), 20)
            self.assertEqual(read_locator(root, docs, "flows#L2!amount"), 360.0)
            # Form-feed \x0c splits consistently in both validate_locator and read_locator
            self.assertEqual(read_locator(root, docs, "notes#L3"), "line3")
            # Security: reject absolute path, .., symlinked directory, and root=None
            for bad in ("abs#L1", "trav#L1", "sym#L1"):
                with self.assertRaises(ValueError):
                    read_locator(root, docs, bad)
            with self.assertRaises(ValueError):
                read_locator(None, docs, "notes#L1")
            with self.assertRaises(ValueError):
                validate_locator("notes", "L99", docs["notes"], root)
            # RFC 6901: reject leading zero and non-ASCII digits
            with self.assertRaises(ValueError):
                lookup({"x": [1, 2]}, "#/x/01")
            with self.assertRaises(ValueError):
                lookup({"x": [1, 2]}, "#/x/١")


class StandardsInvariantTest(unittest.TestCase):
    def test_band_helpers_bounds_and_fractions(self):
        self.assertEqual(dq.pef_band(1.5), 1)
        self.assertEqual(dq.pef_band(Fraction(3, 2)), 1)
        self.assertEqual(dq.pef_band(1.5001), 2)
        self.assertEqual(dq.pef_band(4.9), 5)
        self.assertEqual(dq.ilcd_band(Fraction(8, 5)), "high")
        self.assertEqual(dq.ilcd_band(3.0), "basic")
        self.assertEqual(dq.ilcd_band(4.1), "outside_table")
        self.assertEqual(dq.epa_completeness_band(85.7143), 1)
        self.assertIsNone(dq.epa_completeness_band(80.0))
        for fn, bad in (
            (dq.pef_band, 0.5),
            (dq.pef_band, 5.5),
            (dq.ilcd_band, -1),
            (dq.ilcd_band, 6),
            (dq.epa_completeness_band, -1),
            (dq.epa_completeness_band, 101),
        ):
            with self.assertRaises(ValueError):
                fn(bad)

    def test_epa_multi_fact_missing_dominates_and_boundary_years(self):
        """P0-3: 'missing' fact must not be overwritten by subsequent 'allocated_by_runtime' fact;
        temporal conflict still detected on same record (including years=15 boundary_review)."""
        facts = [
            dict(
                id="f-miss",
                object="kiln-A@1/2",
                fact_type="missing",
                summary="缺分表原始读数",
                measured_year=2010,
                target_year=2025,
                refs=["meter#L1"],
            ),
            dict(
                id="f-alloc",
                object="kiln-A@1/2",
                fact_type="allocated_by_runtime",
                summary="按机时推算",
                independent_verified=False,
                refs=["meter#L4"],
            ),
        ]
        standards = dict(
            epa=dict(
                flows=[
                    dict(
                        id="epa-kiln-power",
                        target="kiln-A@1/2",
                        product="A",
                        basis="原卡声明实测",
                        source="verified_measure",
                        years=1,
                        geography="same",
                        technology=[True, True, True, True],
                        market_share=0.85,
                        adequate_period=True,
                        refs=["card#L10"],
                    )
                ]
            )
        )
        res = evaluate_standards(standards, facts=facts)
        flow = res["epa"]["flows"][0]
        self.assertEqual(flow["premise_status"], "conflict")
        self.assertIsNone(flow["conditional_result"]["overrides"]["source"])
        self.assertIsNone(flow["conditional_result"]["result"]["reliability"])
        self.assertEqual(flow["conditional_result"]["overrides"]["years"], 15)
        self.assertIn("temporal", flow["conditional_result"]["result"]["boundaries"])

    def test_pef_row_level_fact_and_unverified_detection(self):
        """P0-2: Row-level facts (bound to row.id) and unverified_calculation must trigger conflicts & conditional rescore."""
        facts = [
            dict(
                id="f-row-unver",
                object="row-power",
                fact_type="unverified_calculation",
                summary="未经复核的推算电量",
                refs=["doc#L2"],
            )
        ]
        standards = dict(
            pef=dict(
                datasets=[
                    dict(
                        id="ds-kiln",
                        product="A",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=100,
                        no_direct_basis="无直接排放",
                        basis="企业运营工艺",
                        rows=[
                            dict(
                                id="row-power",
                                kind="activity",
                                impact=100,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="external",
                                basis="原卡声明外部核验",
                            )
                        ],
                    )
                ]
            )
        )
        res = evaluate_standards(standards, facts=facts)
        ds = res["pef"]["datasets"][0]
        self.assertEqual(ds["premise_status"], "conflict")
        self.assertEqual(ds["premise_conflicts"][0]["field"], "row:row-power.precision")
        self.assertEqual(ds["conditional_result"]["result"]["dimensions"]["P"], 3.0)
        self.assertGreater(ds["conditional_result"]["result"]["dqr"], ds["result"]["dqr"])

    def test_ilcd_zero_masking_caught_and_conditional_rescored(self):
        """P1-2: Setting C=0 cannot hide a verified 'missing' fact; unverified_measure conflicts with P=1."""
        facts = [
            dict(id="f-m", object="ds-1", fact_type="missing", summary="缺废渣流", refs=["doc#L1"]),
            dict(id="f-u", object="ds-1", fact_type="unverified_measure", summary="未核实读数", refs=["doc#L2"]),
        ]
        standards = dict(
            ilcd=dict(
                datasets=[
                    dict(
                        id="ds-1",
                        target="ds-1",
                        ratings=dict(TeR=1, GR=1, TiR=1, C=0, P=1, M=1),
                        basis={k: "原卡评级" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                    )
                ]
            )
        )
        res = evaluate_standards(standards, facts=facts)
        ds = res["ilcd"]["datasets"][0]
        self.assertEqual(ds["premise_status"], "conflict")
        fields = {c["field"] for c in ds["premise_conflicts"]}
        self.assertEqual(fields, {"C", "P"})
        self.assertGreater(ds["conditional_result"]["result"]["dqr"], ds["result"]["dqr"])

    def test_ecoinvent_order_independence_and_dedup_when_add_anyway_false(self):
        """P0-3 & P0-4: ecoinvent conflict detection is order-independent, and add_pedigree_anyway=False deduplicates primary result."""
        f_alloc = dict(id="f1", object="ex-1", fact_type="allocated_by_runtime", summary="机时分配", refs=["doc#L1"])
        f_proxy = dict(id="f2", object="ex-1", fact_type="industry_proxy", summary="行业代理", refs=["doc#L2"])
        ex_base = dict(
            id="eco-1",
            target="ex-1",
            database_version="ecoinvent 3.9.1",
            unit="kWh",
            central_value=10.0,
            base_variance=0.0006,
            already_included=["completeness"],
            add_pedigree_anyway=False,
            ratings=dict(reliability=1, completeness=4, temporal=2, geographic=1, technology=1),
            basis={k: "谱系评级" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
            propagated=True,
        )
        r1 = evaluate_standards(dict(ecoinvent=dict(exchanges=[ex_base])), facts=[f_alloc, f_proxy])
        r2 = evaluate_standards(dict(ecoinvent=dict(exchanges=[ex_base])), facts=[f_proxy, f_alloc])
        e1, e2 = r1["ecoinvent"]["exchanges"][0], r2["ecoinvent"]["exchanges"][0]
        # Primary result MUST already have deduplicated completeness (0.0 instead of 0.002)
        self.assertEqual(e1["excluded_overlap"], ["completeness"])
        self.assertEqual(e1["result"]["pedigree"]["additional"]["completeness"], 0.0)
        self.assertAlmostEqual(e1["result"]["lognormal"]["log_variance"], 0.0006 + 0.0002)
        # Order independence: identical conflict counts, all reporting claimed=1
        self.assertEqual(len(e1["premise_conflicts"]), len(e2["premise_conflicts"]))
        rel_conflicts = [c for c in e1["premise_conflicts"] if c["field"] == "reliability"]
        self.assertEqual(len(rel_conflicts), 2)
        self.assertTrue(all(c["claimed"] == 1 for c in rel_conflicts))
        self.assertEqual(e1["conditional_result"]["ratings"]["reliability"], 4)
        self.assertEqual(e2["conditional_result"]["ratings"]["reliability"], 4)

    def test_normative_scope_only_forgery_blocked(self):
        """P0-5: scope-only standard cannot forge depth='full_text_verified' without authorized_text_refs."""
        standards = dict(
            normative=[
                dict(
                    code="ISO",
                    depth="full_text_verified",
                    clauses=[dict(clause="4.3.4", topic="分配", state="supported", basis="自称合规", refs=["doc#L1"])],
                )
            ]
        )
        res = evaluate_standards(standards)
        iso = res["normative"][0]
        self.assertEqual(iso["depth"], "scope_only")
        self.assertEqual(iso["clauses"][0]["state"], "scope_checked")
        # With explicit authorized_text_refs, full_text_verified is allowed
        standards["normative"][0]["authorized_text_refs"] = ["iso14044#page=24"]
        res2 = evaluate_standards(standards)
        self.assertEqual(res2["normative"][0]["depth"], "full_text_verified")
        self.assertEqual(res2["normative"][0]["clauses"][0]["state"], "supported")

    def test_input_type_guards(self):
        """P1-3: reject bool as years, bare string as products/applies_to, and None==None product bleed."""
        with self.assertRaises(ValueError):
            evaluate_standards(dict(epa=dict(flows=[])), facts=[dict(id="f1", object="x", fact_type="metered", years=True)])
        with self.assertRaises(ValueError):
            evaluate_standards({}, lifecycle_findings=[dict(id="o1", products="S2", status="omitted")])
        # None product dataset must NOT bleed conflicts into study without matching id
        res = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds-other",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=10,
                            no_direct_basis="无",
                            basis="b",
                            rows=[dict(id="r1", kind="activity", impact=10, period=1, technology="exact", geography="exact", precision="external", basis="b")],
                        ),
                        dict(
                            id="p1",
                            product="S-clean",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=10,
                            no_direct_basis="无",
                            basis="b",
                            rows=[dict(id="r-clean", kind="activity", impact=10, period=1, technology="exact", geography="exact", precision="external", basis="b")],
                        ),
                    ],
                    study=[
                        dict(
                            id="S-clean",
                            basis="b",
                            single_score=True,
                            relevant=["p1"],
                            rows=[dict(id="p1", weight=10, basis="b")],
                        )
                    ],
                )
            ),
            facts=[dict(id="f1", object="r1", fact_type="industry_proxy", summary="代理")],
        )
        self.assertEqual(res["pef"]["study"][0]["premise_conflicts"], [])
        self.assertTrue(res["pef"]["study"][0]["unconditional_eligible"])

    def test_enterprise_wide_omission_new_fact_types_ecoinvent_double_count_and_registry(self):
        """P0-2, P0-3, P1-6, P2-3: enterprise-wide omission flags PEF study; allocated_by_output &
        literature_default accepted; ecoinvent double-count & reference_product flagged; clean registry."""
        reg = load_standards_registry()
        self.assertNotIn("LOCAL", reg)
        for v in reg.values():
            self.assertNotIn("checks", v)
            self.assertNotIn("case_id", v)

        res = evaluate_standards(
            dict(
                pef=dict(
                    study=[
                        dict(
                            id="A",
                            product="A",
                            basis="已建范围",
                            single_score=True,
                            relevant=["p1"],
                            rows=[dict(id="p1", weight=10, TeR=1.2, TiR=1.2, GeR=1.2, P=1.2, basis="b")],
                        )
                    ]
                ),
                epa=dict(
                    flows=[
                        dict(id="f-out", target="o1", product="A", basis="b", source="verified_measure", years=1, geography="same", technology=[True, True, True, True], market_share=0.9, adequate_period=True),
                        dict(id="f-lit", target="o2", product="A", basis="b", source="verified_measure", years=1, geography="same", technology=[True, True, True, True], market_share=0.9, adequate_period=True),
                    ]
                ),
                ecoinvent=dict(
                    exchanges=[
                        dict(
                            id="eco-ref",
                            target="o1",
                            product="A",
                            database_version="ecoinvent 3.9.1",
                            exchange_type="reference_product",
                            basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                            ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                            already_included=["reliability"],
                            add_pedigree_anyway=True,
                            propagated=False,
                        )
                    ]
                ),
            ),
            facts=[
                dict(id="fa1", object="o1", fact_type="allocated_by_output", summary="按产量分摊"),
                dict(id="fa2", object="o2", fact_type="literature_default", summary="文献缺省值"),
            ],
            lifecycle_findings=[
                dict(id="eol-miss", stage="end_of_life", products=[], status="omitted", severity="S3", summary="全企业缺失生命末期处置")
            ],
        )
        # P0-3: enterprise-wide omission + unlinked p1 dataset MUST mark PEF study unresolved & unconditional_eligible=False!
        self.assertFalse(res["pef"]["study"][0]["unconditional_eligible"])
        self.assertEqual(res["pef"]["study"][0]["result"]["state"], "unresolved")
        self.assertIsNone(res["pef"]["study"][0]["result"].get("dqr"))
        self.assertTrue(any(c["id"] == "eol-miss" for c in res["pef"]["study"][0]["scope_caveats"]))
        self.assertTrue(any(c["id"] == "unlinked-p1" for c in res["pef"]["study"][0]["scope_caveats"]))
        # P0-2: allocated_by_output & literature_default trigger EPA conflicts cleanly
        self.assertEqual(res["epa"]["flows"][0]["premise_status"], "conflict")
        self.assertEqual(res["epa"]["flows"][1]["premise_status"], "conflict")
        # P1-6: ecoinvent reference_product + add_pedigree_anyway=True double-counting flagged
        eco_fields = {c["field"] for c in res["ecoinvent"]["exchanges"][0]["premise_conflicts"]}
        self.assertIn("exchange_type", eco_fields)
        self.assertIn("reliability", eco_fields)
        # Also test non-reference exchange with overlap + add_pedigree_anyway=True -> double_counting conflict
        res_dc = evaluate_standards(
            dict(
                ecoinvent=dict(
                    exchanges=[
                        dict(
                            id="eco-dc",
                            target="o1",
                            product="A",
                            database_version="ecoinvent 3.9.1",
                            exchange_type="intermediate",
                            basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                            ratings=dict(reliability=2, completeness=1, temporal=1, geographic=1, technology=1),
                            already_included=["reliability"],
                            add_pedigree_anyway=True,
                            propagated=False,
                        )
                    ]
                )
            )
        )
        dc_fields = {c["field"] for c in res_dc["ecoinvent"]["exchanges"][0]["premise_conflicts"]}
        self.assertIn("double_counting", dc_fields)

    def test_pef_study_derivation_table23_verified_calc_and_family_coverage(self):
        """External review fixes: PEF study DQR derived from datasets (both primary & conditional),
        unlinked datasets block unconditional_eligible, PEF Table 23 allows P=1 for externally
        verified calculations, and 5-family coverage explicitly tracks missing/not_applicable/insufficient."""
        # 1. PEF Table 23: verified_calculation + independent_verified=True -> P=1 allowed (ZERO conflict!)
        res_t23 = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds-ext-calc",
                            product="A",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=100,
                            no_direct_basis="无直接排放",
                            basis="经外部核验的计算数据",
                            rows=[dict(id="r-calc", kind="activity", impact=100, period=1, technology="exact", geography="exact", precision="external", basis="第三方核验")],
                        )
                    ],
                    study=[
                        dict(
                            id="A",
                            product="A",
                            basis="研究级自动从数据集派生",
                            single_score=True,
                            relevant=["ds-ext-calc"],
                            # Deliberately hand-type conflicting 4.0 to verify automatic derivation & conflict capture!
                            rows=[dict(id="ds-ext-calc", weight=100, TeR=4, TiR=4, GeR=4, P=4, basis="手填错误分")],
                        )
                    ],
                ),
                epa=dict(status="not_applicable", basis="仅作 PEF 表 23 专项测试"),
                ilcd=dict(status="not_applicable", basis="仅作 PEF 表 23 专项测试"),
                ecoinvent=dict(status="not_applicable", basis="仅作 PEF 表 23 专项测试"),
                normative=dict(status="not_applicable", basis="仅作 PEF 表 23 专项测试"),
            ),
            facts=[
                dict(id="f-vc", object="r-calc", fact_type="verified_calculation", independent_verified=True, summary="第三方鉴证覆盖原始输入与计算")
            ],
        )
        # Table 23: dataset has ZERO precision conflict AND honest premise_status='no_conflict_found' (matched fact exists!)
        self.assertEqual(res_t23["pef"]["datasets"][0]["premise_conflicts"], [])
        self.assertEqual(res_t23["pef"]["datasets"][0]["premise_status"], "no_conflict_found")
        self.assertEqual(res_t23["pef"]["datasets"][0]["matched_facts_count"], 1)
        self.assertEqual(res_t23["pef"]["datasets"][0]["result"]["dqr"], 1.0)
        # Study DQR MUST be derived as 1.0 (NOT hand-typed 4.0!) AND flag the derivation mismatch conflict!
        self.assertEqual(res_t23["pef"]["study"][0]["result"]["dqr"], 1.0)
        self.assertFalse(res_t23["pef"]["study"][0]["unconditional_eligible"])
        self.assertTrue(any("study_row:ds-ext-calc" in c["field"] for c in res_t23["pef"]["study"][0]["premise_conflicts"]))
        self.assertEqual(res_t23["summary"]["missing_families"], [])

        # 2. Single-axis climate-only model triggers EF axes scope caveat even if datasets are clean
        res_1ax = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds1",
                            product="A",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=100,
                            no_direct_basis="无",
                            basis="b",
                            rows=[dict(id="r1", kind="activity", impact=100, period=1, technology="exact", geography="exact", precision="external", basis="b")],
                        )
                    ],
                    study=[dict(id="A", product="A", basis="b", single_score=True, relevant=["ds1"], rows=[dict(id="ds1", weight=100, basis="b")])],
                )
            ),
            modeled_axes_by_product={"A": {"climate"}},
        )
        self.assertFalse(res_1ax["pef"]["study"][0]["unconditional_eligible"])
        self.assertTrue(any(c["id"] == "ef-axes-A" for c in res_1ax["pef"]["study"][0]["scope_caveats"]))
        self.assertEqual(set(res_1ax["summary"]["missing_families"]), {"epa", "ilcd", "ecoinvent", "normative"})

        # 3. P1-2: internal_reviewed (P=2) does NOT false-conflict with independent_verified=False;
        #    and an unresolved linked dataset blocks hand-typed study dimensions!
        res_p2 = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds-p2",
                            product="A",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=100,
                            no_direct_basis="无",
                            basis="内部复核",
                            rows=[dict(id="r-int", kind="activity", impact=100, period=1, technology="exact", geography="exact", precision="internal_reviewed", basis="内部复核")],
                        ),
                        dict(
                            id="ds-unres",
                            product="B",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=100,
                            basis="活动数据不足80%导致未解",
                            rows=[
                                dict(id="r-a", kind="activity", impact=40, period=1, technology="exact", geography="exact", precision="internal_reviewed", basis="a"),
                                dict(id="r-d", kind="direct", impact=60, period=1, technology="exact", geography="exact", precision="internal_reviewed", basis="d"),
                            ],
                        ),
                    ],
                    study=[
                        dict(
                            id="B",
                            product="B",
                            basis="尝试手填绕过未解数据集",
                            single_score=True,
                            relevant=["ds-unres"],
                            rows=[dict(id="ds-unres", weight=100, TeR=1, TiR=1, GeR=1, P=1, basis="手填")],
                        )
                    ],
                )
            ),
            facts=[dict(id="f-int", object="r-int", fact_type="verified_calculation", independent_verified=False, summary="内部核算复核")],
        )
        self.assertEqual(res_p2["pef"]["datasets"][0]["premise_conflicts"], [])
        self.assertEqual(res_p2["pef"]["study"][0]["result"]["state"], "unresolved")
        self.assertFalse(res_p2["pef"]["study"][0]["unconditional_eligible"])

        # 4. Blind-eval fixes:
        #    (a) Dataset-level 'missing' fact flags completeness WITHOUT downgrading precision on unrelated measured rows!
        #    (b) Same-product 'limit_exceeded' non-EF proxy omitted from study.rows blocks misleading foreground-only study DQR!
        res_blind = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds-fg",
                            product="P",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=100,
                            no_direct_basis="无",
                            basis="前景已实测用电但漏记厂区废水",
                            rows=[dict(id="r-elec", kind="activity", impact=100, period=1, technology="exact", geography="exact", precision="internal_reviewed", basis="内部复核")],
                        ),
                        dict(
                            id="ds-proxy-breach",
                            product="P",
                            path="secondary",
                            operated=False,
                            access=False,
                            ilcd_el=True,
                            combined_proxy_share=0.95,
                            proxy_basis="非 EF 代理超 10% 上限",
                            basis="代理超限",
                        ),
                    ],
                    study=[
                        dict(
                            id="study-P",
                            product="P",
                            basis="仅挂接前景而未挂接同产品代理超限数据集",
                            single_score=True,
                            relevant=["ds-fg"],
                            rows=[dict(id="ds-fg", weight=100, basis="前景")],
                        )
                    ],
                ),
                ilcd=dict(
                    datasets=[
                        dict(
                            id="ilcd-p",
                            target="ds-fg",
                            product="P",
                            ratings=dict(TeR=1, GR=1, TiR=1, C=1, P=2, M=2),
                            basis={k: "b" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                        )
                    ]
                ),
            ),
            facts=[dict(id="f-water-miss", object="ds-fg", fact_type="missing", summary="漏记厂区工业废水")],
        )
        fg_conflicts = [c["field"] for c in res_blind["pef"]["datasets"][0]["premise_conflicts"]]
        self.assertEqual(fg_conflicts, ["completeness"])
        self.assertIsNone(res_blind["pef"]["datasets"][0]["conditional_result"])
        ilcd_conflicts = [c["field"] for c in res_blind["ilcd"]["datasets"][0]["premise_conflicts"]]
        self.assertEqual(ilcd_conflicts, ["C"])
        # Study for P MUST be unresolved (not 1.25!) because same-product ds-proxy-breach is limit_exceeded!
        self.assertEqual(res_blind["pef"]["study"][0]["result"]["state"], "unresolved")
        self.assertTrue(any(c["id"] == "omitted-proxy-cap-ds-proxy-breach" for c in res_blind["pef"]["study"][0]["scope_caveats"]))

    def test_decoupled_exchange_quality_response(self):
        """P0-6: exchange_quality.response works cleanly with rows=None directly from native graph."""
        model = dict(
            panels=dict(climate=dict(net=10.0)),
            detail=dict(
                inventory=[dict(axis="co2@1", factors=dict(climate=1.0))],
                graph=dict(
                    ports=[dict(instance="i1", process="p@1", exchange="1", direction="Output", unit="kg", flow="co2@1", amount=10.0)],
                    connections=[],
                    columns=[dict(instance="i1", process="p@1", exchange="0")],
                    elementary={"0/0": 10.0},
                    activity=[1.0],
                    influences={},
                    link_review=[],
                ),
            ),
        )
        out = eq.response(
            dict(models=dict(m1=model)),
            dict(ports=[dict(case="m1", instance="i1", exchange="1", unit="kg", amount=10.0)]),
            None,
            dict(median=10.0, central_95=[8.0, 12.0]),
        )
        self.assertEqual(out["unresolved"], {})
        self.assertTrue(math.isclose(out["outputs"]["m1"]["axes"]["climate"]["log_slope"], 10.0))

    def test_calculator_strictly_pure(self):
        self.assertIn("pef-dqr", CALCULATORS)
        self.assertIn("power", CALCULATORS)
        with self.assertRaises(KeyError):
            calculator("II03")  # v5 137-item code must NOT leak into v6 calculator()
        reg = load_standards_registry()
        self.assertIn("ISO", reg)
        self.assertIn("CN", reg)
        self.assertNotIn("LOCAL", reg)

    def test_honest_3state_premise_status_and_ecoinvent_footnote6(self):
        """Distinguish conflict / no_conflict_found / unverified (NEVER print 'consistent' when 0 facts match!),
        and respect ecoinvent v3 Table 10.4 Footnote 6 (verified calculation from measured inputs may score 1)
        while US EPA Table 5 still strictly forbids Reliability=1 for calculations."""
        res_unv = evaluate_standards(
            dict(
                epa=dict(
                    flows=[
                        dict(
                            id="f-unv",
                            target="unbound-port",
                            product="A",
                            basis="未核查原件",
                            source="verified_measure",
                            years=1,
                            geography="same",
                            technology=[True, True, True, True],
                            market_share=0.9,
                            adequate_period=True,
                        )
                    ]
                ),
                ilcd=dict(
                    datasets=[
                        dict(
                            id="ilcd-unv",
                            target="unbound-ds",
                            product="A",
                            ratings=dict(TeR=1, GR=1, TiR=1, C=1, P=1, M=1),
                            basis={k: "b" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                        )
                    ]
                ),
            ),
            facts=[],
        )
        self.assertEqual(res_unv["epa"]["flows"][0]["premise_status"], "unverified")
        self.assertEqual(res_unv["epa"]["flows"][0]["matched_facts_count"], 0)
        self.assertEqual(res_unv["ilcd"]["datasets"][0]["premise_status"], "unverified")

        res_fn6 = evaluate_standards(
            dict(
                epa=dict(
                    flows=[
                        dict(
                            id="epa-vc",
                            target="ex-vc",
                            product="A",
                            basis="误标为实测",
                            source="verified_measure",
                            years=1,
                            geography="same",
                            technology=[True, True, True, True],
                            market_share=0.9,
                            adequate_period=True,
                        )
                    ]
                ),
                ecoinvent=dict(
                    exchanges=[
                        dict(
                            id="eco-vc",
                            target="ex-vc",
                            product="A",
                            database_version="ecoinvent 3.9.1",
                            exchange_type="elementary",
                            ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                            basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                            propagated=True,
                        ),
                        dict(
                            id="eco-alloc",
                            target="ex-alloc",
                            product="A",
                            database_version="ecoinvent 3.9.1",
                            exchange_type="intermediate",
                            ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                            basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                            propagated=True,
                        ),
                    ]
                ),
            ),
            facts=[
                dict(id="f-vc", object="ex-vc", fact_type="verified_calculation", independent_verified=True, summary="由实测燃料投入经化学计量计算并独立核验"),
                dict(id="f-alloc", object="ex-alloc", fact_type="allocated_by_runtime", summary="无分表按机时分摊"),
            ],
        )
        self.assertEqual(res_fn6["epa"]["flows"][0]["premise_status"], "conflict")
        self.assertEqual(res_fn6["ecoinvent"]["exchanges"][0]["premise_status"], "no_conflict_found")
        self.assertEqual(res_fn6["ecoinvent"]["exchanges"][0]["premise_conflicts"], [])
        self.assertEqual(res_fn6["ecoinvent"]["exchanges"][1]["premise_status"], "conflict")

        # 3. P0-1: PEF DNM 2.2 secondary dataset with GeR=1*0.7=0.7<1 ('unresolved' with 'dimensions' dict)
        # linked from study MUST yield study state='unresolved' instead of crashing in aggregate()!
        res_u22 = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds-sec-22",
                            product="A",
                            path="secondary",
                            operated=False,
                            access=True,
                            option="2",
                            ef_compliant=True,
                            disaggregated=True,
                            transport_distance_ref="t1",
                            transport_ref="t2",
                            power_ref="p1",
                            technology="exact",
                            valid_until="2026-12-31",
                            publication="2025-06-01",
                            original=dict(TeR=1, TiR=1, GeR=1, P=2),
                            basis="DNM 2.2 GeR=1*0.7<1 边界测试",
                        )
                    ],
                    study=[
                        dict(
                            id="A",
                            product="A",
                            basis="引用未解二级数据集",
                            single_score=True,
                            relevant=["ds-sec-22"],
                            rows=[dict(id="ds-sec-22", weight=100, basis="主要过程")],
                        )
                    ],
                )
            )
        )
        self.assertEqual(res_u22["pef"]["datasets"][0]["result"]["state"], "unresolved")
        self.assertEqual(res_u22["pef"]["study"][0]["result"]["state"], "unresolved")
        self.assertIsNone(res_u22["pef"]["study"][0]["result"].get("dqr"))

        # 4. P2-1: metered + independent_verified=False conflicts with ecoinvent reliability=1 (Weidema Table 10.4)
        res_unv_m = evaluate_standards(
            dict(
                ecoinvent=dict(
                    exchanges=[
                        dict(
                            id="eco-unv-m",
                            target="ex-m",
                            product="A",
                            database_version="ecoinvent 3.9.1",
                            exchange_type="intermediate",
                            ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                            basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                            propagated=False,
                        )
                    ]
                )
            ),
            facts=[dict(id="fm", object="ex-m", fact_type="metered", independent_verified=False, summary="有分表但未做核验")],
        )
        self.assertEqual(res_unv_m["ecoinvent"]["exchanges"][0]["premise_status"], "conflict")

    def test_v7_single_carbon_pef_auto_na_aspect_tagging_and_background_db_gap_no_exemption(self):
        """v7 standards: 6 aspects exported, single-carbon GWP100 auto-marks PEF not_applicable,
        all records & conflicts tagged with canonical aspect_id, and root_cause='background_db_gap'
        NEVER exempts or weakens premise conflicts or conditional rescores."""
        self.assertEqual(
            ASPECTS_ORDER,
            (
                "I_significance",
                "II_completeness",
                "III_data_quality",
                "IV_modelling",
                "V_uncertainty",
                "VI_enterprise_consistency",
            ),
        )
        self.assertEqual(set(ASPECTS_META.keys()), set(ASPECTS_ORDER))
        self.assertEqual(
            ROOT_CAUSES,
            {"foreground_evidence_gap", "foreground_modeling_error", "background_db_gap", "unspecified"},
        )

        # 1. Single-carbon GWP100 scope with empty PEF -> PEF auto-marked not_applicable while EPA/ILCD/ECO/normative evaluate cleanly
        facts = [
            dict(
                id="f-bg-proxy",
                object="bg-steel",
                fact_type="industry_proxy",
                root_cause="background_db_gap",
                summary="背景库缺失区域钢材数据，暂用行业代理",
                refs=["doc#L1"],
            )
        ]
        res_gwp = evaluate_standards(
            dict(
                epa=dict(
                    flows=[
                        dict(
                            id="epa-bg-steel",
                            target="bg-steel",
                            product="P1",
                            basis="声称实测且技术四项全匹配",
                            source="verified_measure",
                            years=1,
                            geography="same",
                            technology=[True, True, True, True],
                            market_share=0.9,
                            adequate_period=True,
                            root_cause="background_db_gap",
                        )
                    ],
                    processes=[
                        dict(
                            id="epa-proc-1",
                            target="proc-1",
                            product="P1",
                            scope="P1 主工艺",
                            basis="依据 EPA 表 12 预期流核查",
                            rows=[dict(id="inputs", weight=100, expected=5, evaluated=5, basis="全部核查")],
                        )
                    ],
                ),
                ilcd=dict(
                    datasets=[
                        dict(
                            id="ilcd-bg-steel",
                            target="bg-steel",
                            product="P1",
                            ratings=dict(TeR=1, GR=1, TiR=1, C=1, P=1, M=1),
                            basis={k: "b" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                        )
                    ]
                ),
                ecoinvent=dict(
                    exchanges=[
                        dict(
                            id="eco-bg-steel",
                            target="bg-steel",
                            product="P1",
                            database_version="ecoinvent 3.9.1",
                            exchange_type="intermediate",
                            ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                            basis={k: "b" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                            propagated=True,
                        )
                    ]
                ),
                normative=[
                    dict(code="ISO40", clauses=[dict(clause="4.2", topic="目标与范围", state="supported", basis="b")]),
                    dict(code="GBCFP", clauses=[dict(clause="6.3", topic="系统边界", state="supported", basis="b")]),
                    dict(code="CFP", clauses=[dict(clause="6.3", topic="边界", state="supported", basis="b")]),
                    dict(code="ISO", clauses=[dict(clause="4.3.4", topic="分配", state="conflict", basis="未按物理分配", root_cause="foreground_modeling_error")]),
                    dict(code="FORMAT", clauses=[dict(clause="5.1", topic="格式", state="supported", basis="b")]),
                    dict(code="TIDAS", clauses=[dict(clause="3.1", topic="结构", state="supported", basis="b")]),
                    dict(code="REVIEW", clauses=[dict(clause="4.1", topic="评审", state="supported", basis="b")]),
                ],
            ),
            facts=facts,
            indicators=["GWP100"],
            boundary="cradle-to-gate",
        )
        self.assertTrue(res_gwp["single_carbon_scope"])
        self.assertEqual(res_gwp["coverage"]["pef"]["status"], "not_applicable")
        self.assertEqual(res_gwp["summary"]["missing_families"], [])

        # Aspect tagging verified across all standard records & normative clauses
        self.assertEqual(res_gwp["epa"]["flows"][0]["aspect_id"], "III_data_quality")
        self.assertEqual(res_gwp["epa"]["processes"][0]["aspect_id"], "II_completeness")
        self.assertEqual(res_gwp["ilcd"]["datasets"][0]["aspect_id"], "III_data_quality")
        self.assertEqual(res_gwp["ecoinvent"]["exchanges"][0]["aspect_id"], "V_uncertainty")
        norm_aspects = {s["code"]: s["clauses"][0]["aspect_id"] for s in res_gwp["normative"]}
        self.assertEqual(norm_aspects["ISO40"], "I_significance")
        self.assertEqual(norm_aspects["GBCFP"], "II_completeness")
        self.assertEqual(norm_aspects["CFP"], "II_completeness")
        self.assertEqual(norm_aspects["ISO"], "IV_modelling")
        self.assertEqual(norm_aspects["FORMAT"], "III_data_quality")
        self.assertEqual(norm_aspects["TIDAS"], "IV_modelling")
        self.assertEqual(norm_aspects["REVIEW"], "VI_enterprise_consistency")

        # HARD RULE: root_cause='background_db_gap' NEVER exempts or weakens EPA / ILCD / ecoinvent premise conflicts!
        self.assertEqual(res_gwp["epa"]["flows"][0]["premise_status"], "conflict")
        self.assertIsNotNone(res_gwp["epa"]["flows"][0]["conditional_result"])
        self.assertEqual(res_gwp["epa"]["flows"][0]["premise_conflicts"][0]["root_cause"], "background_db_gap")
        self.assertEqual(res_gwp["ilcd"]["datasets"][0]["premise_status"], "conflict")
        self.assertIsNotNone(res_gwp["ilcd"]["datasets"][0]["conditional_result"])
        self.assertEqual(res_gwp["ecoinvent"]["exchanges"][0]["premise_status"], "conflict")
        self.assertEqual(res_gwp["ecoinvent"]["exchanges"][0]["conditional_result"]["ratings"]["reliability"], 4)
        self.assertEqual(res_gwp["ecoinvent"]["exchanges"][0]["conditional_result"]["ratings"]["technology"], 3)
        self.assertTrue(all(c["aspect_id"] in ASPECTS_META for c in res_gwp["premise_conflicts"]))

        # 2. If PEF cards ARE explicitly submitted under GWP100, still evaluate strictly with EF16 scope caveat!
        res_pef_gwp = evaluate_standards(
            dict(
                pef=dict(
                    datasets=[
                        dict(
                            id="ds1",
                            product="P1",
                            path="company",
                            operated=True,
                            access=True,
                            company_specific=True,
                            all_ef_categories=True,
                            complete_partition=True,
                            total_impact=100,
                            no_direct_basis="无",
                            basis="b",
                            rows=[dict(id="r1", kind="activity", impact=100, period=1, technology="exact", geography="exact", precision="external", basis="b")],
                        )
                    ],
                    study=[dict(id="P1", product="P1", basis="b", single_score=True, relevant=["ds1"], rows=[dict(id="ds1", weight=100, basis="b")])],
                )
            ),
            indicators=["GWP100"],
        )
        self.assertEqual(res_pef_gwp["coverage"]["pef"]["status"], "evaluated")
        self.assertFalse(res_pef_gwp["pef"]["study"][0]["unconditional_eligible"])
        self.assertTrue(any("ef-axes" in c["id"] for c in res_pef_gwp["pef"]["study"][0]["scope_caveats"]))


if __name__ == "__main__":
    unittest.main()
