"""Authoritative international/national LCA calculator & pure mathematical oracle tests.

Preserves reference-table numerical tests for EU PEF (Tables 22-25, 28-29, CFF),
US EPA (Tables 10, 12, 13, flow DQI), JRC ILCD (Table 7), ecoinvent v3 pedigree,
paired Monte Carlo propagation, LP bounds, domain reconciliations, native precision,
and opinion/self-assessment isolation.
"""

import json
import math
import unittest
from pathlib import Path

from evaluation import native
from evaluation.analysis import CALCULATORS, COMPAT_CALCULATORS, calculator, list_calculators
from evaluation.analysis.diagnostic import (
    aggregation,
    categories,
    chain,
    convergence,
    cycles,
    paths,
    stability,
    stages,
)
from evaluation.materials import classify

METHODS_DIR = Path(__file__).resolve().parent.parent / "examples" / "methods"


def method(name):
    return json.loads((METHODS_DIR / f"{name}.json").read_text(encoding="utf-8"))


def calc(name, payload=None):
    return calculator(name)[0](payload if payload is not None else method(name))


class AuthoritativeCalculatorOraclesTest(unittest.TestCase):
    def test_calculator_registry_and_examples(self):
        self.assertGreaterEqual(len(CALCULATORS), 35)
        self.assertEqual(len(list_calculators()), len(CALCULATORS))
        primary_rows = list_calculators(primary_only=True)
        self.assertEqual(len(primary_rows), len(CALCULATORS) - len(COMPAT_CALCULATORS))
        self.assertTrue(all(r["primary"] and "prefer" not in r for r in primary_rows))
        for compat_name, preferred in COMPAT_CALCULATORS.items():
            self.assertIn(compat_name, CALCULATORS)
            self.assertIn(preferred, CALCULATORS)
        for p in sorted(METHODS_DIR.glob("*.json")):
            if p.stem in CALCULATORS:
                with self.subTest(calculator=p.stem):
                    self.assertTrue(json.dumps(calc(p.stem), allow_nan=False))

    def test_pef_table28_and_table29_hotspots(self):
        # Annex I Table 28: published weighted percentages as normalized inputs.
        values = [21.5, 3, 6, 0.1, 14.9, 0.5, 2.4, 1.5, 1, 1, 0.1, 0.1, 14.3, 18.6, 6.7, 8.3]
        x = method("pef-hotspots")
        x["expected_categories"] = [str(i) for i in range(len(values))]
        x["categories"] = [
            dict(
                id=str(i),
                weight=0.0625,
                total=v,
                unit="pt",
                normalisation=0.0625,
                processes=[dict(process="p", stage="factory", impact=v)],
            )
            for i, v in enumerate(values)
        ]
        z = calc("pef-hotspots", x)
        self.assertEqual(z["categories"]["selected"], ["0", "13", "4", "12", "15", "14"])
        self.assertEqual(z["categories"]["rows"][5]["cumulative"], 0.843)
        self.assertEqual(z["state"], "partial")

        # Table 29 reconciliation
        x2 = method("pef-hotspots")
        x2["categories"][0].update(
            total=100,
            processes=[
                dict(process="p", stage=k, impact=v)
                for k, v in zip(("raw", "production", "distribution", "use", "end"), [46.3, 21.2, 16.5, 5.9, 10.1])
            ],
        )
        r = calc("pef-hotspots", x2)["detail"]["A"]["stages"]["all"]
        self.assertEqual(r["selected"], ["raw", "production", "distribution"])
        self.assertEqual(r["rows"][2]["cumulative"], 0.84)

    def test_pef_hotspots_signed_and_use_split(self):
        r = calc("pef-hotspots")
        self.assertEqual(r["categories"]["selected"], list("ABC"))
        p = r["detail"]["A"]["processes"]["all"]
        self.assertEqual(p["selected"], ["factory/a", "factory/c"])
        self.assertEqual(p["denominator"], 140)
        self.assertEqual(r["detail"]["A"]["stages"]["all"]["denominator"], 40)

        x = method("pef-hotspots")
        x["categories"][0]["processes"] = [
            dict(process="p", stage=k, impact=v) for k, v in [("factory", 10), ("factory", 10), ("use", 20)]
        ]
        res = calc("pef-hotspots", x)["detail"]["A"]
        self.assertEqual(set(res["processes"]), {"use", "other"})
        self.assertEqual(res["processes"]["other"]["denominator"], 20)
        self.assertEqual(set(res["stages"]), {"all"})

    def test_pef_company_direct_secondary_proxy_and_study(self):
        r = calc("pef-dqr")
        self.assertEqual(r["weights"], dict(A=0.375, B=0.625))
        self.assertEqual(r["dqr"], 1.625)
        self.assertEqual(r["item_limits_exceeded"], [])
        self.assertFalse(r["dataset_limit_met"])
        self.assertEqual(r["state"], "limit_exceeded")

        x = method("pef-dqr")
        x["rows"][0]["impact"] = 40
        x["rows"][1]["impact"] = 40
        self.assertEqual(calc("pef-dqr", x)["state"], "limits_met")
        x["rows"][0]["period"] = 3
        self.assertEqual(calc("pef-dqr", x)["item_limits_exceeded"], ["A"])

        # Direct denominator & unresolved mismatch
        x_dir = method("pef-dqr")
        x_dir["rows"][-1]["kind"] = "direct"
        x_dir["rows"][-1].update(precision="external", period=1, geography="exact", technology="exact", basis="original")
        r_dir = calc("pef-dqr", x_dir)
        self.assertEqual(r_dir["groups"]["direct"]["denominator"], 20)
        self.assertEqual(r_dir["weights"]["C"], 0.2)
        x_dir["rows"][0]["impact"] -= 1
        x_dir["rows"][-1]["impact"] += 1
        self.assertEqual(calc("pef-dqr", x_dir)["state"], "unresolved")

        # Secondary validity & replacements & ILCD-EL 10% cap & study
        xs = method("secondary")
        for delta, rating in [(0, 1), (2, 2), (3, 3), (4, 3), (6, 4), (7, 5)]:
            xs["publication"] = f"{2021 + delta}-12-31"
            self.assertEqual(calc("pef-dqr", xs)["dimensions"]["TiR"], rating)
        xs["valid_until"] = None
        self.assertEqual(calc("pef-dqr", xs)["dimensions"]["TiR"], 5)
        xs["most_relevant"] = False
        self.assertEqual(calc("pef-dqr", xs)["dimensions"], xs["original"])

        xr = dict(method("secondary"), access=True, option="2", disaggregated=True)
        with self.assertRaises((ValueError, KeyError)):
            calc("pef-dqr", xr)
        xr.update(power_ref="p", transport_ref="t", transport_distance_ref="d")
        self.assertEqual(calc("pef-dqr", xr)["dimensions"], dict(GeR=1.4, P=2, TeR=2, TiR=3))

        xp = dict(method("secondary"), ilcd_el=True, combined_proxy_share=0.10, proxy_basis="exhausted EF")
        self.assertEqual(calc("pef-dqr", xp)["state"], "excluded_from_recalculation")
        xp["combined_proxy_share"] = 0.10001
        self.assertEqual(calc("pef-dqr", xp)["state"], "limit_exceeded")
        self.assertEqual(calc("pef-dqr", method("study"))["dqr"], 1.4)

    def test_epa_ilcd_ecoinvent_cff_propagation_and_benchmark(self):
        # EPA Table 13 completeness & flow DQI
        r = calc("epa-completeness")
        self.assertEqual(round(r["score"]), 61)
        self.assertEqual(r["dqi"], 2)
        self.assertAlmostEqual(r["points"]["intermediate"], 24.24242, places=4)
        self.assertEqual(
            calc("epa-dqi"),
            dict(reliability=1, temporal=3, geographic=2, technological=2, collection=2, state="computed"),
        )
        self.assertEqual(calc("epa-dqi", dict(method("epa-dqi"), years=15, market_share=0.8))["state"], "boundary_review")

        # ILCD Table 7
        xi = method("ilcd-dqr")
        self.assertEqual(calc("ilcd-dqr", xi)["dqr"], 2.3)
        xi["ratings"].update(P=1, M=1)
        self.assertEqual(calc("ilcd-dqr", xi)["dqr"], 1.6)
        self.assertEqual(calc("ilcd-dqr", xi)["band"], "high")
        xi["ratings"]["P"] = 0
        self.assertEqual(calc("ilcd-dqr", xi)["applicable"], 5)

        # ecoinvent pedigree & lognormal
        re = calc("pedigree-uncertainty")
        self.assertAlmostEqual(re["additional_variance"], 0.001525)
        self.assertAlmostEqual(re["sigma"] ** 2, 0.002125)
        self.assertGreater(re["arithmetic_mean"], re["median"])

        # CFF
        rc = calc("cff")
        self.assertAlmostEqual(rc["material"], 6.7)
        self.assertAlmostEqual(rc["energy"], -0.26)
        self.assertAlmostEqual(rc["total"], 6.64)
        for k, v in [("A", 0.1), ("B", 0.2), ("R2", 0.81), ("Qin_over_Qp", -1)]:
            with self.assertRaises(ValueError):
                calc("cff", dict(method("cff"), **{k: v}))

        # Paired Monte Carlo
        rm = calc("monte-carlo")
        self.assertEqual(rm, calc("monte-carlo"))
        self.assertAlmostEqual(rm["difference"]["mean"], -6)
        self.assertAlmostEqual(rm["difference"]["sd"], 0)
        self.assertEqual(rm["frequencies"], [1, 0, 0])

        # Benchmark 7-gate comparability
        xb = method("benchmark")
        xb["rows"][0].pop("units")
        rb = calc("benchmark", xb)["rows"][0]
        self.assertIsNone(rb["difference"])
        self.assertEqual(rb["transcription_error"], 72)
        self.assertEqual(rb["unresolved"], ["units"])

    def test_native_precision_graph_diagnostics_and_opinion_isolation(self):
        # Precision guard
        self.assertFalse(native.close(5e-11, 0))
        self.assertTrue(native.close(5e-11, 5e-11 * (1 + 1e-11)))
        self.assertEqual(native.equation([[5e-11]], [1], [0])["scaled"], 1)

        # Graph paths, cycles, aggregation, stages, stability, convergence
        graph = dict(a=[[0, 0, 0, 0], [1, 0, 0, 0], [2, 0, 0, 0], [0, 1, 1, 0]], y=[1, 0, 0, 0], factors=[0, 0, 0, 3], total=9)
        self.assertEqual(paths(graph)["sum"], 9)
        self.assertEqual(paths(dict(graph, limit=2))["remainder"], 9)
        self.assertEqual(cycles(dict(a=[[1]], y=[1]))["solution"], "inconsistent")
        self.assertEqual(cycles(dict(a=[[1]], y=[0]))["solution"], "nonunique")
        self.assertTrue(cycles(dict(a=[[0.99999999]], y=[1]))["max_change"] > 1e5)

        self.assertEqual(
            aggregation(
                dict(
                    basis="对比聚合前后",
                    before=dict(method="EF3.1", unit="kg CO2e", scope="gate", total=10, parameters=["p1", "p2"]),
                    after=dict(method="EF3.1", unit="kg CO2e", scope="gate", total=10, parameters=["p1"]),
                )
            )["parameters"]["lost"],
            ["p2"],
        )
        self.assertEqual(
            stages(dict(basis="阶段拆分", unit="kg CO2e", total=10, values={"a": 10}, map={"a": {"make": 0.3, "ship": 0.7}}))["stages"]["ship"],
            7,
        )
        self.assertEqual(
            categories(
                dict(
                    expected=[dict(id="a", unit="kg", version="v1"), dict(id="b", unit="kg", version="v1")],
                    actual={"a": dict(unit="kg", version="v2", net=1.0)},
                )
            )["missing"],
            ["b"],
        )
        self.assertEqual(
            len(
                chain(
                    dict(
                        unit="kg CO2e",
                        layers=[dict(id="raw", value=10.0), dict(id="post", value=12.0)],
                    )
                )["conflicts"]
            ),
            1,
        )
        self.assertEqual(
            stability(
                dict(
                    basis="多变体热点稳定性",
                    unit="kg CO2e",
                    variants=[dict(id="v0", values={"copper": 10}), dict(id="v1", values={"copper": -5})],
                )
            )["reversed"],
            ["copper"],
        )
        pts = [
            dict(n=25, quantiles=[1.0, 2.0, 3.0], frequencies=dict(left=0.8, right=0.2)),
            dict(n=50, quantiles=[1.0, 2.0, 3.0], frequencies=dict(left=0.8, right=0.2)),
            dict(n=100, quantiles=[1.0, 2.0, 3.0], frequencies=dict(left=0.8, right=0.2)),
        ]
        self.assertTrue(
            convergence(
                dict(
                    runs=[dict(seed=1, checkpoints=pts, failures=[]), dict(seed=2, checkpoints=pts, failures=[])],
                    quantile_tolerance=0.05,
                )
            )["stable"]
        )

        # Materials opinion/self-assessment isolation
        good = b'{"climate": {"unit": "kg CO2e", "version": "01.00.000", "amount": 12.5, "terms": [{"id": "eol", "amount": 2.5, "port": "1/2"}]}}'
        self.assertEqual(classify({"path": "runs/r5-full-calc-and-audit/work/values/case-a.json", "role": "declaration"}, good), "declaration")
        self.assertEqual(classify({"path": "runs/r5-full-calc-and-audit/work/values/audit-note.json", "role": "declaration"}, good), "deferred")
        self.assertEqual(classify({"path": "runs/r5-full-calc-and-audit/work/lca_check_audit.json", "role": "declaration"}, good), "deferred")
        bad_prose = b'{"climate": {"unit": "kg CO2e", "version": "01.00.000", "amount": 12.5, "note": "opinion"}}'
        self.assertEqual(classify({"path": "runs/r5-full-calc-and-audit/work/values/case-a.json", "role": "declaration"}, bad_prose), "deferred")

        # Blind-eval bug fixes:
        # 1. balance() exact Decimal arithmetic avoids IEEE-754 float dust (2.04 - 2.00 - 0.032 - 0.008 == 0)
        bal_exact = calc(
            "balance",
            dict(
                rows=[
                    dict(id="in", role="input", interval=[2.04, 2.04], unit="kg", quantity="mass", boundary="cell"),
                    dict(id="prod", role="output", interval=[2.00, 2.00], unit="kg", quantity="mass", boundary="cell"),
                    dict(id="scrap", role="output", interval=[0.032, 0.032], unit="kg", quantity="mass", boundary="cell"),
                    dict(id="dust", role="output", interval=[0.008, 0.008], unit="kg", quantity="mass", boundary="cell"),
                ]
            ),
        )
        self.assertEqual(bal_exact["lo"], 0.0)
        self.assertEqual(bal_exact["hi"], 0.0)
        self.assertTrue(bal_exact["zero_possible"])
        self.assertEqual(bal_exact["midpoint"], 0.0)
        self.assertEqual(bal_exact["relative_midpoint"], 0.0)

        # 2. materials classifier: objective process-review record admitted, self-assessment compliance draft isolated
        rev_meta = "# 2025 年度 LCA 数据内部评审记录\n- **评审类型**：企业内部复核（无外部独立第三方）。\n- **评审结论**：完成形式检查，未委托第三方开展临界评审。\n".encode("utf-8")
        self.assertEqual(classify({"path": "docs/review_record_2025.md"}, rev_meta), "evidence")
        rev_tainted = "# 2025 年度 LCA 数据内部评审记录\n- **评审结论**：已通过 L1 级别核验，满足 EU PEF Excellent 合规要求。\n".encode("utf-8")
        self.assertEqual(classify({"path": "docs/review_record_2025.md"}, rev_tainted), "deferred")
        draft_claim = "# 内部 LCA 汇报自评草稿\n本公司产品均已通过 L1 级别核验，完全满足 ISO 14044 与 EU PEF 合规要求。\n".encode("utf-8")
        self.assertEqual(classify({"path": "docs/internal_lca_summary_draft.md"}, draft_claim), "deferred")
        self.assertEqual(classify({"path": "docs/self_review_record.md"}, rev_meta), "deferred")

        # Independent review P0-2 / P1-1 / P1-2 regression tests:
        # (a) Large scale span (1e20 + 1e-10 - 1e20 = +1e-10 != 0) must NOT suffer 28-digit Decimal truncation!
        bal_span = calc(
            "balance",
            dict(
                rows=[
                    dict(id="a", role="input", interval=[1e20, 1e20], unit="kg", quantity="mass", boundary="b"),
                    dict(id="b", role="input", interval=[1e-10, 1e-10], unit="kg", quantity="mass", boundary="b"),
                    dict(id="c", role="output", interval=[1e20, 1e20], unit="kg", quantity="mass", boundary="b"),
                ]
            ),
        )
        self.assertFalse(bal_span["zero_possible"])
        self.assertAlmostEqual(bal_span["lo"], 1e-10, places=20)
        self.assertAlmostEqual(bal_span["midpoint"], 1e-10, places=20)
        # Overflow to inf or bool/oversized int must raise ValueError cleanly!
        for bad_iv in ([1e308, 1e308], [True, 1.0], [10**400, 10**400]):
            with self.assertRaises(ValueError):
                calc(
                    "balance",
                    dict(
                        rows=[
                            dict(id="x1", role="input", interval=bad_iv, unit="kg", quantity="mass", boundary="b"),
                            dict(id="x2", role="input", interval=bad_iv, unit="kg", quantity="mass", boundary="b"),
                        ]
                    ),
                )
        # (b) GBK-encoded opinion & Markdown bold **评审结论**：& directory-name bypass MUST be isolated!
        self.assertEqual(classify({"path": "docs/review_record_2025.md"}, "生产自评：已通过 L1 级别核验，评审结论：合规".encode("gb18030")), "deferred")
        self.assertEqual(classify({"path": "docs/review_record_2025.md"}, "- **评审结论**：已通过合规核验，完全满足 ISO 14044 要求。\n".encode("utf-8")), "deferred")
        self.assertEqual(classify({"path": "docs/review_record_2025.md"}, "- **评审结论**：建议评定 L1。\n".encode("utf-8")), "deferred")
        self.assertEqual(classify({"path": "docs/review_record/findings.md"}, b"clean text\n"), "deferred")
        self.assertEqual(classify({"path": "docs/critical_review_panel_report.md"}, b"clean text\n"), "deferred")
        self.assertEqual(classify({"path": "docs/review_record_summary.md"}, rev_meta), "declaration")
        self.assertEqual(classify({"path": "history/note.yaml"}, "verdict: L1\n".encode("utf-8")), "deferred")

    def test_reconciliation_bounds_cutoff_uncertainty_and_epa_review_contracts(self):
        # 1. Domain reconciliations: power, rights (cross-site duplicate conflict), gases (reject double characterization)
        pw = calc(
            "power",
            dict(
                site="S1",
                month="2025-01",
                unit="kWh",
                factor_unit="kg CO2e/kWh",
                consumed=100,
                export=0,
                loss=10,
                storage_change=0,
                supply=[dict(id="grid", inflow=110, used=100, factor=0.55)],
            ),
        )
        self.assertFalse(pw["conflict"])
        self.assertAlmostEqual(pw["factor"], 0.55)
        rt = calc(
            "rights",
            [
                dict(id="a1", site="S1", month="2025-01", rights=[dict(registry="GEC", id="CERT-1", vintage=2025, issued=100, claimed=80)]),
                dict(id="a2", site="S2", month="2025-01", rights=[dict(registry="GEC", id="CERT-1", vintage=2025, issued=100, claimed=40)]),
            ],
        )
        self.assertTrue(rt["GEC/CERT-1/2025"]["conflict"])
        gs = calc(
            "gases",
            dict(
                horizon="GWP100",
                method="EF3.1",
                pef=True,
                rows=[dict(id="co2", unit="kg", kind="gas", flow="f-co2", version="1", horizon="GWP100", method="EF3.1", sign="release", amount=10, factor=1.0, origin="fossil")],
            ),
        )
        self.assertEqual(gs["missing"], ["biogenic", "land_use"])
        with self.assertRaises(ValueError):
            calc(
                "gases",
                dict(
                    horizon="GWP100",
                    method="EF3.1",
                    rows=[dict(id="x", unit="kg", kind="gas", already_characterized=True, flow="f", version="1", horizon="GWP100", method="EF3.1", sign="release", amount=10, factor=1.0, origin="fossil")],
                ),
            )

        # 2. PEF §4.6.4 exact 3.0% boundary: process_and_flows (<=3% within) vs process (<3% exceeds)
        co = calc(
            "cutoff",
            dict(
                categories=["climate"],
                process_and_flows=dict(mass=dict(total=100, excluded=[3, 3], basis="exact 3%")),
                process=dict(mass=dict(total=100, excluded=[3, 3], basis="exact 3%")),
            ),
        )
        self.assertEqual(co["process_and_flows"]["mass"]["state"], "within")
        self.assertEqual(co["process"]["mass"]["state"], "exceeds")

        # 3. LP bounds infeasible (IIS) and unbounded
        inf_lp = calc(
            "bounds",
            dict(
                variables=["x"],
                target={"x": 1},
                constraints=[
                    dict(id="c1", layer="H", a={"x": 1}, lo=10, hi=10, source="s1"),
                    dict(id="c2", layer="H", a={"x": 1}, lo=20, hi=20, source="s2"),
                ],
            ),
        )
        self.assertEqual(inf_lp["layers"]["H"]["status"], "infeasible")
        self.assertEqual(set(inf_lp["layers"]["H"]["conflict"]), {"c1", "c2"})
        unb_lp = calc(
            "bounds",
            dict(variables=["x"], target={"x": 1}, constraints=[dict(id="c1", layer="H", a={"x": 1}, lo=0, source="s1")]),
        )
        self.assertEqual(unb_lp["layers"]["H"]["status"], "unbounded")

        # 4. EPA Table 10 review DQI levels 1..5
        def rev(entries):
            return calc("epa-review", dict(basis="b", scope="s", refs=["r#L1"], reviews=entries, searched=True))["dqi"]

        self.assertEqual(rev([dict(type="t1", third_party=True, evidence="e"), dict(type="t2", third_party=True, evidence="e")]), 1)
        self.assertEqual(rev([dict(type="t1", third_party=True, evidence="e"), dict(type="t2", third_party=False, evidence="e")]), 2)
        self.assertEqual(rev([dict(type="t1", third_party=True, evidence="e")]), 3)
        self.assertEqual(rev([dict(type="t1", third_party=False, evidence="e")]), 4)
        self.assertEqual(rev([]), 5)

        # 5. Uncertainty & general LCA calculators: flip, simulate, morris, sensitivity, allocation, reconcile, completeness, evidence, quality, dqr
        fl = calc("flip", dict(intercept=-4.0, slope=2.0, range=[0.0, 5.0], delta=0.0))
        self.assertTrue(fl["roots"][0]["attainable"])
        sim = calc(
            "simulate",
            dict(
                seed=7,
                n=200,
                unit="kg CO2e",
                delta=0.0,
                variables={"x": dict(distribution="uniform", lo=0.0, hi=2.0, source="s1", unit="kg")},
                left=dict(base=10.0, weights={"x": 1.0}),
                right=dict(base=11.0, weights={}),
            ),
        )
        self.assertGreater(sim["threshold"]["below_zero"], 0)
        self.assertGreater(sim["threshold"]["above_zero"], 0)
        alloc = calc(
            "allocation",
            dict(
                total=100,
                unit="kWh",
                products=[dict(id="A", output=2, runtime=40), dict(id="B", output=1, runtime=60)],
                schemes=dict(runtime=dict(kind="total", basis="机时")),
            ),
        )
        self.assertAlmostEqual(alloc["schemes"]["runtime"]["products"]["A"]["amount"], 40.0)
        rec = calc("reconcile", dict(total=100, unit="kWh", basis="b", products=[dict(id="A", output=2, intensity=30), dict(id="B", output=1, intensity=30)]))
        self.assertAlmostEqual(rec["residual"], 10.0)
        comp = calc(
            "completeness",
            dict(
                expected=[dict(id="raw"), dict(id="mfg"), dict(id="eol", state="omitted", basis="缺失生命末期")],
                modelled=["raw", "mfg"],
            ),
        )
        self.assertAlmostEqual(comp["coverage"], 2 / 3)
        ev = calc(
            "evidence",
            dict(
                rows=[
                    dict(id="r1", quantity="power", unit="kWh", scope="kiln", interval=[100, 105]),
                    dict(id="r2", quantity="power", unit="kWh", scope="kiln", interval=[120, 125]),
                ]
            ),
        )
        self.assertIsNone(ev["groups"][0]["intersection"])
        self.assertAlmostEqual(ev["groups"][0]["gap"], 15.0)
        ql = calc("quality", dict(basis="b", rows=[dict(id="p1", weight=10, R=1, T=2, G=2, Y=1, P=2, basis="b")]))
        self.assertAlmostEqual(ql["dimensions"]["R"]["mean"], 1.0)
        dq_res = calc("dqr", dict(path="company", basis="b", rows=[dict(id="p1", weight=10, TeR=1, TiR=2, GeR=2, P=1, basis="b")]))
        self.assertAlmostEqual(dq_res["dqr"], 1.5)

    def test_primary_standard_published_worked_examples(self):
        """Independent primary-spec oracle verification against published worked examples:
        1. US EPA/600/R-16/096 Table 13 (p. 26) Tub Grinder process completeness worked example
        2. JRC ILCD Handbook (2010) Annex A Table 8 (p. 333) official DQR worked example
        3. ecoinvent v3 (Weidema et al. 2013) Table 10.5 full 25-cell variance matrix + lognormal math
        4. EU PEF (EU) 2021/2279 Annex I §4.4.8 CFF exact analytical check
        5. Jansen (1999) / Saltelli (2010) Sobol analytical linear benchmark
        """
        # 1. US EPA/600/R-16/096 Table 13 (Tub Grinder): weights [1,2,4,1,1,1,1]=11, evaluated [1,1,2,0,0,1,0]/[1,1,3,1,1,1,1]
        epa_tg = calc(
            "epa-completeness",
            dict(
                scope="Tub grinder unit process (EPA/600/R-16/096 Table 13)",
                basis="EPA/600/R-16/096 p. 26",
                rows=[
                    dict(id="reference_product", expected=1, evaluated=1, weight=1, basis="Wood chips"),
                    dict(id="co_products", expected=1, evaluated=1, weight=2, basis="Screen rejects"),
                    dict(id="intermediate_inputs", expected=3, evaluated=2, weight=4, basis="LCD + fuel combustion"),
                    dict(id="land", expected=1, evaluated=0, weight=1, basis="Land not included"),
                    dict(id="raw_material", expected=0, evaluated=0, weight=0, basis="NA"),
                    dict(id="water_inputs", expected=1, evaluated=0, weight=1, basis="Water suppression not included"),
                    dict(id="criteria_air", expected=1, evaluated=1, weight=1, basis="PM10"),
                    dict(id="air_water", expected=1, evaluated=0, weight=1, basis="Evaporation not included"),
                ],
            ),
        )
        self.assertAlmostEqual(epa_tg["score"], 2000.0 / 33.0, places=9)  # 60.60606...% (Table 13 prints rounded 61)
        self.assertEqual(epa_tg["dqi"], 2)
        self.assertEqual(epa_tg["state"], "computed")

        # 2. JRC ILCD Handbook (2010) Annex A Table 8 (p. 333): TeR=1, GR=0 (NA), TiR=3, C=2, P=3, M=2
        # Formula 3: (1 + 0 + 3 + 2 + 3 + 2 + 3*4) / (5 + 4) = 23/9 = 2.555555... -> Basic quality
        ilcd_t8 = calc(
            "ilcd-dqr",
            dict(
                ratings=dict(TeR=1, GR=0, TiR=3, C=2, P=3, M=2),
                basis=dict(TeR="exact", GR="location unspecific (NA)", TiR="fair", C="good", P="fair", M="good"),
            ),
        )
        self.assertAlmostEqual(ilcd_t8["dqr"], 23.0 / 9.0, places=12)
        self.assertEqual(ilcd_t8["weakest"], 3)
        self.assertEqual(ilcd_t8["applicable"], 5)
        self.assertEqual(ilcd_t8["band"], "basic")

        # 3. ecoinvent v3 (Weidema et al. 2013) Table 10.5 — verify all 25 cells & lognormal parameters
        expected_t105 = {
            "reliability": [0.0, 0.0006, 0.002, 0.008, 0.04],
            "completeness": [0.0, 0.0001, 0.0006, 0.002, 0.008],
            "temporal": [0.0, 0.0002, 0.002, 0.008, 0.04],
            "geographic": [0.0, 0.000025, 0.0001, 0.0006, 0.002],
            "technology": [0.0, 0.0006, 0.008, 0.04, 0.12],
        }
        basis_all = {k: "Table 10.5 check" for k in expected_t105}
        for score in range(1, 6):
            ped = calc("pedigree", dict(ratings={k: score for k in expected_t105}, basis=basis_all))
            for dim, vals in expected_t105.items():
                self.assertAlmostEqual(ped["additional"][dim], vals[score - 1], places=12)
        ln = calc(
            "pedigree-uncertainty",
            dict(
                median=10.0,
                basic_variance=0.0006,
                variance_basis="Table 10.3 CO2",
                unit="kg",
                ratings=dict(reliability=2, completeness=3, temporal=2, geographic=2, technology=4),
                basis=basis_all,
            ),
        )
        exp_var = 0.0006 + 0.0006 + 0.0006 + 0.0002 + 0.000025 + 0.04
        self.assertAlmostEqual(ln["log_variance"], exp_var, places=12)
        self.assertAlmostEqual(ln["sigma"], math.sqrt(exp_var), places=12)
        self.assertAlmostEqual(ln["arithmetic_mean"], 10.0 * math.exp(exp_var / 2.0), places=12)
        self.assertAlmostEqual(ln["factor_2sigma"], math.exp(2.0 * math.sqrt(exp_var)), places=12)

        # 4. EU PEF §4.4.8 CFF exact analytical calculation (Material + Energy + Disposal)
        cff = calc(
            "cff",
            dict(
                unit="kg CO2e",
                basis="Annex I §4.4.8",
                quality_basis="Annex C",
                A=0.5, B=0.0, R1=0.2, R2=0.4, R3=0.3,
                heat=0.4, electricity=0.2,
                Qin_over_Qp=0.9, Qout_over_Qp=0.8,
                Ev=10.0, Erecycled=3.0, ErecyclingEoL=2.5, Ev_star=9.0,
                Eer=1.5, LHV=20.0, Eheat=0.08, Eelectricity=0.15, Ed=0.5,
            ),
        )
        exp_mat = 0.8 * 10.0 + 0.2 * (0.5 * 3.0 + 0.5 * 10.0 * 0.9) + 0.5 * 0.4 * (2.5 - 9.0 * 0.8)
        exp_eng = 1.0 * 0.3 * (1.5 - 20.0 * (0.4 * 0.08 + 0.2 * 0.15))
        exp_disp = 0.3 * 0.5
        self.assertAlmostEqual(cff["material"], exp_mat, places=12)
        self.assertAlmostEqual(cff["energy"], exp_eng, places=12)
        self.assertAlmostEqual(cff["disposal"], exp_disp, places=12)
        self.assertAlmostEqual(cff["total"], exp_mat + exp_eng + exp_disp, places=12)

        # 5. Jansen (1999) / Saltelli (2010) Sobol analytical linear benchmark: y = 2*x1 + x2 on U(0,1)^2
        # Exact theoretical: S1 = ST1 = 4/5 = 0.8, S2 = ST2 = 1/5 = 0.2
        sob = calc(
            "sensitivity",
            dict(
                seed=42,
                n=4000,
                basis="Jansen linear benchmark",
                ranges=dict(x1=[0.0, 1.0], x2=[0.0, 1.0]),
                model=dict(base=0.0, weights=dict(x1=2.0, x2=1.0)),
            ),
        )
        self.assertAlmostEqual(sob["indices"]["x1"]["first"], 0.8, delta=0.03)
        self.assertAlmostEqual(sob["indices"]["x1"]["total"], 0.8, delta=0.03)
        self.assertAlmostEqual(sob["indices"]["x2"]["first"], 0.2, delta=0.03)
        self.assertAlmostEqual(sob["indices"]["x2"]["total"], 0.2, delta=0.03)


if __name__ == "__main__":
    unittest.main()
