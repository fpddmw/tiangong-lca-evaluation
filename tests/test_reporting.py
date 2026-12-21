"""Stage 4 tests: Publication-grade 4-part reports & Hard Invariant 3 (Independent Readback Verification)."""

import contextlib
from copy import deepcopy
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.__main__ import main as cli_main
from evaluation.frozen import sha
from evaluation.locators import read_json, write_json
from evaluation.reporting import render_report, verify_report
from evaluation.reporting.figures import fmt_num
from tests.test_audit_decisions import _make_two_product_study


def _reseal_manifest(report_dir):
    """Simulate a pre-seal renderer bug by recomputing manifest.json hashes AFTER tampering output files."""
    root = Path(report_dir)
    manifest = read_json(root / "manifest.json")
    manifest["outputs"] = {
        p.relative_to(root).as_posix(): sha(p.read_bytes())
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.name != "manifest.json"
    }
    manifest["record_sha256"] = manifest["outputs"]["evidence/record.json"]
    write_json(root / "manifest.json", manifest)


def _full_evaluation_and_decisions():
    ev = dict(
        facts=[
            dict(
                id="f-meter",
                object="kiln-A@1/1",
                fact_type="allocated_by_runtime",
                summary="两款共用同一只炉表，无分表，按 120:180 机时分摊",
                refs=["spec#L1", "meter#L2!kwh"],
            )
        ],
        lifecycle_audit=[
            dict(
                id="omit-polish-b",
                product="B",
                stage="manufacturing",
                status="omitted",
                severity="S3",
                summary="产品 B 缺失湿磨抛光及集尘泥处置工序",
                limitation="当前结果仅代表已建烧成小计",
                refs=["spec#L2"],
            ),
            dict(
                id="ok-kiln-a",
                product="A",
                stage="manufacturing",
                status="verified",
                severity="S0",
                summary="产品 A 烧成阶段原生矩阵可独立复算",
                refs=["native#/mA/panels/climate/net"],
            ),
        ],
        calculations=[
            dict(
                id="meter-bounds",
                tool="bounds",
                products=["A", "B"],
                basis="共表总电量 900 kWh，A-B 差值联合可行域",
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
            )
        ],
        standards=dict(
            pef=dict(
                datasets=[
                    dict(
                        id="ds-kiln-A",
                        product="A",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=100,
                        no_direct_basis="无直接排放",
                        basis="企业运营烧成数据集",
                        refs=["meter#L2!kwh"],
                        rows=[
                            dict(
                                id="r-pwr",
                                kind="activity",
                                impact=100,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="厂内台账核查",
                            )
                        ],
                    ),
                    dict(
                        id="ds-kiln-B",
                        product="B",
                        path="company",
                        operated=True,
                        access=True,
                        company_specific=True,
                        all_ef_categories=True,
                        complete_partition=True,
                        total_impact=100,
                        no_direct_basis="无直接排放",
                        basis="企业运营烧成数据集 B",
                        refs=["spec#L2"],
                        rows=[
                            dict(
                                id="r-pwr-b",
                                kind="activity",
                                impact=100,
                                period=1,
                                technology="exact",
                                geography="exact",
                                precision="internal_reviewed",
                                basis="厂内台账核查",
                            )
                        ],
                    ),
                ],
                study=[
                    dict(
                        id="B",
                        product="B",
                        modeled_scope="仅已建烧成小计，未含抛光与集尘泥处置",
                        basis="三轴已建范围",
                        single_score=True,
                        relevant=["ds-kiln-B"],
                        rows=[dict(id="ds-kiln-B", weight=100, basis="烧成")],
                        refs=["spec#L2"],
                    )
                ],
            ),
            epa=dict(
                flows=[
                    dict(
                        id="epa-kiln-A",
                        target="kiln-A@1/1",
                        product="A",
                        basis="原卡声明现场实测",
                        source="verified_measure",
                        years=1,
                        geography="same",
                        technology=[True, True, True, True],
                        market_share=0.85,
                        adequate_period=True,
                        refs=["meter#L2!kwh"],
                    )
                ],
                processes=[
                    dict(
                        id="epa-proc-B",
                        target="proc-B@1",
                        product="B",
                        scope="烧成预期流型",
                        basis="独立工艺清单",
                        refs=["spec#L2"],
                        rows=[
                            dict(id="reference", expected=1, evaluated=1, weight=10, basis="主产品"),
                            dict(id="energy", expected=1, evaluated=1, weight=10, basis="电力"),
                            dict(id="solid", expected=1, evaluated=0, weight=5, basis="缺失抛光泥"),
                        ],
                    )
                ],
            ),
            ilcd=dict(
                datasets=[
                    dict(
                        id="ilcd-A",
                        target="ds-A",
                        product="A",
                        ratings=dict(TeR=1, GR=2, TiR=1, C=2, P=2, M=2),
                        basis={k: "数据集评级依据" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                        refs=["spec#L1"],
                    )
                ]
            ),
            ecoinvent=dict(
                exchanges=[
                    dict(
                        id="eco-A-pwr",
                        target="ex-pwr",
                        product="A",
                        database_version="ecoinvent 3.9.1",
                        unit="kWh",
                        central_value=360.0,
                        base_variance=0.0006,
                        ratings=dict(reliability=2, completeness=2, temporal=1, geographic=2, technology=1),
                        basis={k: "谱系依据" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                        propagated=False,
                        refs=["meter#L2!kwh"],
                    )
                ]
            ),
            normative=[
                dict(
                    code="ISO",
                    depth="scope_only",
                    clauses=[
                        dict(clause="4.3.4", topic="多功能性分配层级", state="supported", basis="目录与物理依据核查", refs=["spec#L1"])
                    ],
                ),
                dict(
                    code="CN",
                    depth="public_guide",
                    clauses=[
                        dict(clause="附件8", topic="代表性与可追溯性", state="conditional", basis="电力分摊待补支路表计", refs=["meter#L2!kwh"])
                    ],
                ),
            ],
        ),
        verdicts=[
            dict(
                id="v-rep",
                question_id="reproduce",
                use="reproduce",
                products=["A", "B"],
                original_question="产品 A 与 B 的已建模型是否可独立复算？",
                level="L2",
                summary="A 与 B 已建模型矩阵均可独立复算，但 B 缺失抛光工序且 A 存在 EPA 实测前提冲突。",
                conditions="仅限已建烧成范围复算，不代表摇篮到坟墓完整或实测分表成立。",
                limitations="B 缺少湿磨抛光及集尘泥处置；A 炉电为机时推算而非分表实测。",
                upgrade_condition="补齐 B 抛光工序与 A/B 支路电表计量后复评。",
                evidence_refs=["native#/mA/panels/climate/net", "native#/mB/panels/climate/net", "spec#L2"],
            ),
            dict(
                id="v-cmp",
                question_id="cmp-ab",
                use="compare_ab",
                products=["A", "B"],
                original_question="在全部合理分摊条件下，产品 A 是否始终优于产品 B？",
                level="L4",
                summary="在全部合理观测约束下，无法得出 A 始终优于 B，原全称优胜命题被可行反例推翻。",
                counterexample="A=550 kWh、B=350 kWh 满足总表 900 kWh 与单线边界，此时 A 用电反超 B。",
                upgrade_condition="安装并核验 A/B 独立支路电表，并补齐 B 抛光工序。",
                evidence_refs=["calc#/meter-bounds/result/layers/HE", "meter#L2!kwh"],
                scoped_alternative=dict(
                    scope="仅在 120:180 机时分摊情景假设下",
                    level="L2",
                    summary="按机时分摊账面 A 低于 B，但对分摊假设高度敏感。",
                    evidence_refs=["spec#L1"],
                ),
            ),
        ],
    )
    dec = dict(
        scope=dict(summary="完整梳理共表电量分摊决策脉络"),
        chains=[
            dict(
                id="dc-meter",
                topic="共表电炉分摊从均分改为机时比例",
                products=["A", "B"],
                context="初期缺少支路电表暂按 50/50 均分，随后获取机时记录 120:180。",
                alternatives=[dict(option="50/50 均分", disposition="rejected", reason="未反映两款实际烧成时长差异")],
                decision="改用 120:180 机时分摊共用炉表总量 900 kWh。",
                implementation=dict(status="model_updated", target="mA / mB", before_value=450, after_value=360, unit="kWh", notes="已进入复算模型"),
                refs=["h1.e1", "h1.e2", "meter#L2!kwh", "native#/mA/detail/graph/columns/0/instance"],
            )
        ],
    )
    return ev, dec


class Stage4ReportingAndVerifyTest(unittest.TestCase):
    def test_full_4book_report_generation_and_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root)
            ev, dec = _full_evaluation_and_decisions()
            store.save_evaluation(ev)
            store.save_decisions(dec)

            info = render_report(store)
            self.assertEqual(info["status"], "ready")
            self.assertTrue(info["verified"])
            rep_dir = Path(info["directory"])

            # Verify all 4 HTML + 4 Markdown + locations + replay exist & contain inline SVG charts
            for fname in ("index.html", "standards.html", "technical.html", "decisions.html", "report.md", "standards.md", "technical.md", "decisions.md"):
                self.assertTrue((rep_dir / fname).is_file())
            self.assertIn("<svg", (rep_dir / "index.html").read_text(encoding="utf-8"))
            self.assertIn("<svg", (rep_dir / "technical.html").read_text(encoding="utf-8"))
            self.assertIn("dc-meter", (rep_dir / "decisions.html").read_text(encoding="utf-8"))

            ver = verify_report(rep_dir)
            self.assertTrue(ver["ok"], ver["errors"])
            self.assertIn("pef-study.csv", ver["checked_tables"])
            self.assertIn("epa-flows.csv", ver["checked_tables"])
            self.assertIn("decisions.csv", ver["checked_tables"])

            # CLI verify exits 0 on valid report
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(cli_main(["verify", str(rep_dir)]), 0)

    def test_hard_invariant_3_pre_seal_and_post_seal_tamper_rejected(self):
        """Hard Invariant 3: Even when manifest.json is re-sealed AFTER tampering (simulating pre-seal
        renderer corruption), verify_report MUST reject every single defect!"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root)
            ev, dec = _full_evaluation_and_decisions()
            info = render_report(store, evaluation=ev, decisions=dec)
            clean_dir = Path(info["directory"])

            # 1. Pre-seal tamper: DQR changed to 4.9 while keeping band=1 / Excellent!
            d1 = root / "tamper-dqr"
            shutil.copytree(clean_dir, d1)
            pef_csv = d1 / "tables" / "pef-study.csv"
            pef_csv.write_text(pef_csv.read_text(encoding="utf-8-sig").replace(",1.25,", ",4.9,"), encoding="utf-8-sig")
            _reseal_manifest(d1)
            v1 = verify_report(d1)
            self.assertFalse(v1["ok"])
            self.assertTrue(any("DQR" in e or "档位" in e for e in v1["errors"]))

            # 2. Pre-seal tamper: drop pef-study.csv and re-seal manifest!
            d2 = root / "tamper-drop-table"
            shutil.copytree(clean_dir, d2)
            (d2 / "tables" / "pef-study.csv").unlink()
            _reseal_manifest(d2)
            v2 = verify_report(d2)
            self.assertFalse(v2["ok"])
            self.assertTrue(any("pef-study.csv" in e for e in v2["errors"]))

            # 3. Pre-seal tamper: hide EPA premise conflict count (1 -> 0) and re-seal manifest!
            d3 = root / "tamper-epa"
            shutil.copytree(clean_dir, d3)
            epa_csv = d3 / "tables" / "epa-flows.csv"
            epa_csv.write_text(epa_csv.read_text(encoding="utf-8-sig").replace(",conflict,1,", ",consistent,0,"), encoding="utf-8-sig")
            _reseal_manifest(d3)
            v3 = verify_report(d3)
            self.assertFalse(v3["ok"])
            self.assertTrue(any("epa-flows.csv" in e for e in v3["errors"]))

            # 4. Pre-seal tamper: escalate scope_only ISO clause to 'supported' and re-seal manifest!
            d4 = root / "tamper-norm"
            shutil.copytree(clean_dir, d4)
            nc = d4 / "tables" / "normative-clauses.csv"
            nc.write_text(nc.read_text(encoding="utf-8-sig").replace("scope_checked", "supported"), encoding="utf-8-sig")
            _reseal_manifest(d4)
            v4 = verify_report(d4)
            self.assertFalse(v4["ok"])
            self.assertTrue(any("scope_only" in e or "normative-clauses.csv" in e for e in v4["errors"]))

            # 5. Pre-seal tamper: broken evidence anchor in index.html + re-seal manifest!
            d5 = root / "tamper-anchor"
            shutil.copytree(clean_dir, d5)
            idx = d5 / "index.html"
            idx.write_text(idx.read_text(encoding="utf-8") + '<a href="evidence/locations.html#loc-deadbeef000000">bad</a>', encoding="utf-8")
            _reseal_manifest(d5)
            v5 = verify_report(d5)
            self.assertFalse(v5["ok"])
            self.assertTrue(any("loc-deadbeef000000" in e for e in v5["errors"]))

            # 6. Post-seal tamper: edit report.md without updating manifest -> CLI verify returns 1!
            d6 = root / "tamper-post"
            shutil.copytree(clean_dir, d6)
            (d6 / "report.md").write_text("# tampered\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(cli_main(["verify", str(d6)]), 1)

            # 7. Pre-seal tamper of HTML books (index.html, standards.html, technical.html, decisions.html)
            for label, rel, old, new in [
                ("index-verdict", "index.html", "L4 已证实缺陷/反驳", "L1 可用"),
                ("standards-dqr", "standards.html", "1.25", "4.9"),
                ("technical-net", "technical.html", "12.5", "999.9"),
                ("decisions-impl", "decisions.html", "声明已落地（附模型/执行引用）", "仅讨论未落地"),
            ]:
                d = root / f"tamper-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8")
                self.assertIn(old, txt, f"fixture missing {old} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed pre-seal tamper in {label}")

            # 8. Pre-seal tamper of Markdown books (report.md, standards.md, technical.md, decisions.md)
            for label, rel, old, new in [
                ("md-report", "report.md", "L4 已证实缺陷/反驳", "L1 可用"),
                ("md-standards", "standards.md", "scope_checked", "supported"),
                ("md-technical", "technical.md", "| 12.5 |", "| 999.9 |"),
                ("md-decisions", "decisions.md", "声明已落地（附模型/执行引用）", "仅讨论未落地"),
            ]:
                d = root / f"tamper-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8")
                self.assertIn(old, txt, f"fixture missing {old} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed pre-seal tamper in {label}")

            # 9. Pre-seal tamper of lifecycle-audit.csv & previously unchecked CSV columns
            for label, rel, old, new in [
                ("csv-lifecycle", "tables/lifecycle-audit.csv", ",S3,", ",S0,"),
                ("csv-use-cond", "tables/use-matrix.csv", "仅限已建烧成范围复算", "已通过全部认证"),
                ("csv-recomp-pos", "tables/recomputation.csv", ",12.5,12.5,", ",12.5,0.0,"),
                ("csv-dec-before", "tables/decisions.csv", ",450,360,", ",999,360,"),
            ]:
                d = root / f"tamper-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8-sig")
                self.assertIn(old, txt, f"fixture missing {old} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8-sig")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed pre-seal tamper in {label}")

            # 10. Pre-seal tamper of evidence/record.json internal invariants (Hard Invariants 1 & 2)
            d_rec = root / "tamper-record-l1"
            shutil.copytree(clean_dir, d_rec)
            rec_obj = read_json(d_rec / "evidence" / "record.json")
            rec_obj["audit"]["verdicts"][0]["level"] = "L1"
            write_json(d_rec / "evidence" / "record.json", rec_obj)
            _reseal_manifest(d_rec)
            v_rec = verify_report(d_rec)
            self.assertFalse(v_rec["ok"])
            self.assertTrue(any("L1" in e or "edition" in e for e in v_rec["errors"]))

            # 11. Pre-seal tamper of return backlink inside evidence/locations.html
            d_ret = root / "tamper-return-link"
            shutil.copytree(clean_dir, d_ret)
            loc_fp = d_ret / "evidence" / "locations.html"
            loc_fp.write_text(
                loc_fp.read_text(encoding="utf-8").replace('href="../index.html#verdict-v-rep"', 'href="../index.html#verdict-does-not-exist"'),
                encoding="utf-8",
            )
            _reseal_manifest(d_ret)
            v_ret = verify_report(d_ret)
            self.assertFalse(v_ret["ok"])
            self.assertTrue(any("verdict-does-not-exist" in e for e in v_ret["errors"]))

            # 12. Strict JSON rejects NaN even if manifest hashes match
            d_nan = root / "tamper-nan"
            shutil.copytree(clean_dir, d_nan)
            rec_p = d_nan / "evidence" / "record.json"
            rec_p.write_text(rec_p.read_text(encoding="utf-8").replace("12.5", "NaN", 1), encoding="utf-8")
            _reseal_manifest(d_nan)
            v_nan = verify_report(d_nan)
            self.assertFalse(v_nan["ok"])
            self.assertTrue(any("非有限数值" in e or "NaN" in e for e in v_nan["errors"]))

            # 13. Duplicate data-table injection & truncated Markdown row return ok=False without crashing
            d_dup = root / "tamper-dup-table"
            shutil.copytree(clean_dir, d_dup)
            st_html_p = d_dup / "standards.html"
            st_html_p.write_text(
                st_html_p.read_text(encoding="utf-8").replace(
                    '<table data-table="pef-study">',
                    '<table data-table="pef-study"><tr><td>fake</td></tr></table><table data-table="pef-study">',
                    1,
                ),
                encoding="utf-8",
            )
            _reseal_manifest(d_dup)
            v_dup = verify_report(d_dup)
            self.assertFalse(v_dup["ok"])
            self.assertTrue(any("重复的 data-table" in e for e in v_dup["errors"]))

            d_short = root / "tamper-short-md"
            shutil.copytree(clean_dir, d_short)
            rep_md_p = d_short / "report.md"
            rep_md_p.write_text(rep_md_p.read_text(encoding="utf-8").replace("| v-rep |", "| v-rep | truncated |\n| drop |", 1), encoding="utf-8")
            _reseal_manifest(d_short)
            v_short = verify_report(d_short)
            self.assertFalse(v_short["ok"])

            # 14. Printprobe counterexamples: KPI card tamper, report.md summary bullet tamper,
            # and decisions.html / decisions.md prose tamper ('改用' -> '放弃') + reseal MUST ALL fail!
            for label, rel, old, new in [
                ("kpi-conflicts", "index.html", '<div class="kpi" data-kpi="conflicts"><div class="label">标准事实前提冲突</div><div class="value">1</div>', '<div class="kpi" data-kpi="conflicts"><div class="label">标准事实前提冲突</div><div class="value">0</div>'),
                ("md-summary-models", "report.md", "已复算模型 2 个", "已复算模型 3 个"),
                ("html-dec-prose", "decisions.html", "改用 120:180 机时分摊", "放弃 120:180 机时分摊"),
                ("md-dec-prose", "decisions.md", "改用 120:180 机时分摊", "放弃 120:180 机时分摊"),
            ]:
                d = root / f"tamper-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8")
                self.assertIn(old, txt, f"fixture missing {old} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed printprobe tamper {label}")

    def test_full_pef_epa_reviews_history_slice_and_atomic_rebuild(self):
        """Verify PEF DNM/hotspots/cutoffs/CFF, EPA Table-10 reviews, history handle slices,
        figures formatting edge cases, and non-destructive atomic rebuild."""
        self.assertEqual(fmt_num(0.001, 2), "0.001")
        self.assertEqual(fmt_num(1.23e6, 3), "1.23e+06")
        self.assertEqual(fmt_num(float("nan")), "—")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root)
            # Add a SHA-pinned local history handle inside store.history_dir for handle-slice routing test
            work_notes = store.history_dir / "handle-work_notes.md"
            notes_raw = "line1: 初期拟定 50/50 均分\nline2: 后改 120:180 机时分摊\n".encode("utf-8")
            work_notes.write_bytes(notes_raw)
            tl = store.load_history_packet()
            tl["handles"]["work_notes"] = dict(
                path="history/work_notes.md",
                local_file="handle-work_notes.md",
                sha256=sha(notes_raw),
                role="history_doc",
            )
            store.save_history_packet(tl)

            ev, dec = _full_evaluation_and_decisions()
            # Add full PEF DNM, hotspots, cutoffs, CFF & EPA Table 10 reviews
            ev["standards"]["pef"]["dnm"] = dict(
                processes=[dict(id="p1", operated=True, access=True, relevant=True, tier="1", basis="企业自营核心工序")]
            )
            ev["standards"]["pef"]["hotspots"] = [
                dict(
                    id="hs-A",
                    product="A",
                    basis="EF 3.1 完整三类别测试",
                    method_version="EF 3.1",
                    use_stage="use_maintenance",
                    expected_categories=["climate", "acid", "water"],
                    categories=[
                        dict(
                            id="climate",
                            unit="kg CO2e",
                            normalisation=100.0,
                            weight=0.5,
                            total=100.0,
                            processes=[dict(stage="manufacturing", process="kiln", impact=100.0, flows={"co2": 100.0})],
                        ),
                        dict(
                            id="acid",
                            unit="mol H+ eq",
                            normalisation=10.0,
                            weight=0.3,
                            total=2.0,
                            processes=[dict(stage="manufacturing", process="kiln", impact=2.0, flows={"so2": 2.0})],
                        ),
                        dict(
                            id="water",
                            unit="m3 eq",
                            normalisation=50.0,
                            weight=0.2,
                            total=5.0,
                            processes=[dict(stage="manufacturing", process="kiln", impact=5.0, flows={"h2o": 5.0})],
                        ),
                    ],
                    refs=["spec#L1"],
                )
            ]
            ev["standards"]["pef"]["cutoffs"] = [
                dict(
                    id="co-A",
                    product="A",
                    scope="final_exclusions",
                    denominator_basis="完整单件质量",
                    exclusion_basis="仅排除微量粘结剂",
                    closure_basis="按配方差额核对",
                    categories=["climate"],
                    process_and_flows=dict(
                        mass=dict(total=100.0, excluded=[0.0, 1.5], numerator_unit="kg", denominator_unit="kg", basis="配方质量", resolved=True),
                    ),
                    process=dict(
                        mass=dict(total=100.0, excluded=[0.0, 1.0], numerator_unit="kg", denominator_unit="kg", basis="单工序质量", resolved=True),
                    ),
                    refs=["spec#L1"],
                )
            ]
            ev["standards"]["pef"]["cff"] = [
                dict(
                    id="cff-A",
                    product="A",
                    unit="kg CO2e",
                    basis="再生陶瓷碎料 CFF",
                    quality_basis="PEF Annex C 缺省参数",
                    A=0.5,
                    B=0.0,
                    R1=0.2,
                    R2=0.5,
                    R3=0.0,
                    heat=0.0,
                    electricity=0.0,
                    Qin_over_Qp=1.0,
                    Qout_over_Qp=0.9,
                    Ev=10.0,
                    Erecycled=4.0,
                    ErecyclingEoL=3.0,
                    Ev_star=10.0,
                    Eer=0.0,
                    Eheat=0.0,
                    Eelectricity=0.0,
                    LHV=0.0,
                    Ed=1.0,
                    refs=["spec#L1"],
                )
            ]
            ev["standards"]["epa"]["reviews"] = [
                dict(
                    id="rev-A",
                    product="A",
                    target="kiln-A@1",
                    scope="烧成单元过程评审",
                    basis="同行外部评审记录",
                    reviews=[dict(type="external_peer", third_party=True, evidence="第三方评审意见书")],
                    refs=["spec#L1"],
                )
            ]
            # Add balance calc (P1-1: lo/hi rendered, NOT '—') & inapplicable normative conflict (P0-4: no verify false positive)
            ev["calculations"].append(
                dict(
                    id="mass-bal",
                    tool="balance",
                    products=["A"],
                    basis="烧成质量守恒复核",
                    refs=["spec#L1"],
                    input=dict(
                        basis="单件质量平衡",
                        rows=[
                            dict(id="in", role="input", quantity="mass", unit="kg", boundary="kiln", interval=[10.0, 10.0], basis="入料"),
                            dict(id="out", role="output", quantity="mass", unit="kg", boundary="kiln", interval=[9.8, 10.1], basis="出料"),
                        ],
                    ),
                )
            )
            ev["standards"]["normative"].append(
                dict(
                    code="EPD",
                    applicable=False,
                    applicability_basis="内部核算不对外发布 EPD",
                    depth="scope_only",
                    clauses=[dict(clause="6.1", topic="外部声明", state="conflict", basis="未发布", refs=["spec#L1"])],
                )
            )
            # Reference history handle slice (work_notes#L1-L2) in decision chain!
            dec["chains"][0]["refs"].append("work_notes#L1-L2")

            target = root / "out-report"
            info = render_report(store, evaluation=ev, decisions=dec, out_dir=target)
            self.assertTrue(info["verified"])
            ver = verify_report(target)
            self.assertTrue(ver["ok"], ver["errors"])
            self.assertIn("epa-reviews.csv", ver["checked_tables"])
            # P1-1: balance lo/hi interval is rendered in technical.md & technical.html (not '—')
            tech_md = (target / "technical.md").read_text(encoding="utf-8")
            self.assertIn("[-0.1, 0.2]", tech_md)
            # History handle slice must route to replay.html, NOT locations.html!
            dec_html = (target / "decisions.html").read_text(encoding="utf-8")
            self.assertIn("evidence/replay.html#", dec_html)
            replay_html = (target / "evidence" / "replay.html").read_text(encoding="utf-8")
            self.assertIn("work_notes#L1-L2", replay_html)
            self.assertIn("120:180", replay_html)
            # PEF DNM/hotspots/cutoffs/CFF & EPA reviews rendered in standards.html
            std_html = (target / "standards.html").read_text(encoding="utf-8")
            self.assertIn('data-table="pef-dnm"', std_html)
            self.assertIn('data-table="pef-hotspots"', std_html)
            self.assertIn('data-table="pef-cutoffs"', std_html)
            self.assertIn('data-table="pef-cff"', std_html)
            self.assertIn('data-table="epa-reviews"', std_html)

            # Atomic rebuild on existing target_dir succeeds cleanly
            info2 = render_report(store, evaluation=ev, decisions=dec, out_dir=target)
            self.assertTrue(info2["verified"])

            # Target overlapping study directory is rejected
            with self.assertRaises(ValueError):
                render_report(store, evaluation=ev, decisions=dec, out_dir=store.path / "evidence")

    def test_single_product_monte_carlo_and_pef_boundary_rounding_verify(self):
        """Stage 6 P1-1 & P1-2: single-product monte-carlo central_95 renders cleanly, and
        PEF study DQR just above 1.5 (rounds to '1.5' at 5 decimals, exact band=2) passes verify."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root)
            ev, dec = _full_evaluation_and_decisions()
            # Boundary-adjacent PEF study DQR = (1000000*1.5 + 1*5.0)/1000001 ≈ 1.5000035 -> exact band=2!
            # Provide real underlying secondary datasets p1 (DQR=1.5) & p2 (DQR=5.0) so study derives per §4.6.5.8!
            ev["standards"]["pef"]["datasets"].extend(
                [
                    dict(
                        id="p1",
                        product="A",
                        path="secondary",
                        operated=False,
                        access=False,
                        ef_compliant=True,
                        aggregated=True,
                        most_relevant=False,
                        original=dict(TeR=1.5, TiR=1.5, GeR=1.5, P=1.5),
                        basis="主过程二级数据集",
                        refs=["spec#L1"],
                    ),
                    dict(
                        id="p2",
                        product="A",
                        path="secondary",
                        operated=False,
                        access=False,
                        ef_compliant=True,
                        aggregated=True,
                        most_relevant=False,
                        original=dict(TeR=5.0, TiR=5.0, GeR=5.0, P=5.0),
                        basis="次过程二级数据集",
                        refs=["spec#L1"],
                    ),
                ]
            )
            ev["standards"]["pef"]["study"].append(
                dict(
                    id="A",
                    product="A",
                    basis="边界邻近精度测试",
                    single_score=True,
                    relevant=["p1", "p2"],
                    rows=[
                        dict(id="p1", weight=1000000, basis="主过程"),
                        dict(id="p2", weight=1, basis="次过程"),
                    ],
                    refs=["spec#L1"],
                )
            )
            # Single-product monte-carlo (only left, no right -> central_95 list, no threshold)
            mc_input = read_json(Path(__file__).resolve().parent.parent / "examples" / "methods" / "monte-carlo.json")
            mc_input.pop("right", None)
            ev["calculations"].append(
                dict(
                    id="mc-single",
                    tool="monte-carlo",
                    products=["A"],
                    basis="单产品配对矩阵不确定性",
                    refs=["spec#L1"],
                    input=mc_input,
                )
            )
            target = root / "out-boundary"
            info = render_report(store, evaluation=ev, decisions=dec, out_dir=target)
            self.assertTrue(info["verified"])
            ver = verify_report(target)
            self.assertTrue(ver["ok"], ver["errors"])
            rec_b = read_json(target / "evidence" / "record.json")
            study_a = next(s for s in rec_b["audit"]["standards"]["pef"]["study"] if s["id"] == "A")
            self.assertEqual(study_a["result"]["band"], 2)
            self.assertIn("Very good", (target / "standards.html").read_text(encoding="utf-8"))
            self.assertIn("95%=[", (target / "technical.md").read_text(encoding="utf-8"))
            self.assertNotIn(") (", (target / "technical.html").read_text(encoding="utf-8"))

    def test_null_fields_crlf_prose_coverage_callout_and_anchored_tamper_checks(self):
        """P0-2, P1-1, P1-3: null optional fields & CRLF decision prose verify cleanly;
        exempt family callout renders in Book 2; verdict summary & appended decision prose tampers rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root)
            ev, dec = _full_evaluation_and_decisions()
            # Inject null optional fields & CRLF newlines into decision prose + mark ilcd not_applicable
            ev["verdicts"][0]["limitations"] = None
            ev["verdicts"][1]["conditions"] = None
            ev["verdicts"][1]["limitations"] = None
            ev["standards"]["ilcd"] = dict(status="not_applicable", basis="本项目不适用 ILCD 数据集级评级", refs=["spec#L1"])
            dec["chains"][0]["context"] = "第一行背景\r\n第二行补充"
            dec["chains"][0]["decision"] = "保留机时分摊\r\n并标注限制"
            dec["chains"][0]["implementation"]["target"] = None
            dec["chains"][0]["implementation"]["unit"] = None

            target = root / "out-null-crlf"
            info = render_report(store, evaluation=ev, decisions=dec, out_dir=target)
            self.assertTrue(info["verified"])
            ver = verify_report(target)
            self.assertTrue(ver["ok"], ver["errors"])
            self.assertIn("本项目不适用 ILCD 数据集级评级", (target / "standards.html").read_text(encoding="utf-8"))
            self.assertIn("本项目不适用 ILCD 数据集级评级", (target / "standards.md").read_text(encoding="utf-8"))

            # Anchored tamper checks:
            # 1) Append text to decisions.md decision line
            t1 = root / "t-dec-append"
            shutil.copytree(target, t1)
            dm = t1 / "decisions.md"
            dm.write_text(dm.read_text(encoding="utf-8").replace("并标注限制", "并标注限制（已撤销）", 1), encoding="utf-8")
            _reseal_manifest(t1)
            self.assertFalse(verify_report(t1)["ok"])

            # 2) Rewrite verdict summary in index.html
            t2 = root / "t-verdict-summary"
            shutil.copytree(target, t2)
            ih = t2 / "index.html"
            orig_ih = ih.read_text(encoding="utf-8")
            v0_sum = ev["verdicts"][0]["summary"]
            self.assertIn(v0_sum, orig_ih)
            ih.write_text(orig_ih.replace(v0_sum, "完全无限制达标", 1), encoding="utf-8")
            _reseal_manifest(t2)
            self.assertFalse(verify_report(t2)["ok"])

            # Slim record.json strips heavy `detail` & `process_exchanges`, pins `baseline_sha256`
            rec = read_json(target / "evidence" / "record.json")
            self.assertTrue(rec["baseline"].get("baseline_sha256"))
            self.assertNotIn("process_exchanges", rec["baseline"])
            for m in rec["baseline"]["models"].values():
                self.assertNotIn("detail", m)


            # 10. Transparent blank-reporting: zero lifecycle_audit -> 6 stages show 未核查;
            # missing product A in pef.study -> standards.html & standards.md explicitly show 未评价!
            ev_blank = deepcopy(ev)
            ev_blank["lifecycle_audit"] = []
            # Remove conditional/L1 conflicts if any; verdicts stay L2/L4
            dec_empty = dict(scope=dict(summary="无新增建模决策变更"), chains=[])
            info_blank = render_report(store, evaluation=ev_blank, decisions=dec_empty, out_dir=root / "blank-report")
            self.assertTrue(info_blank["verified"])
            blank_dir = Path(info_blank["directory"])
            tech_html = (blank_dir / "technical.html").read_text(encoding="utf-8")
            tech_md = (blank_dir / "technical.md").read_text(encoding="utf-8")
            std_html_b = (blank_dir / "standards.html").read_text(encoding="utf-8")
            std_md_b = (blank_dir / "standards.md").read_text(encoding="utf-8")
            self.assertEqual(tech_md.count("| 未核查 |"), 6)
            self.assertIn('data-table="stage-coverage"', tech_html)
            self.assertIn("未评价", std_html_b)
            self.assertIn("| — | A | — | — | 未评价 |", std_md_b)
            self.assertTrue(verify_report(blank_dir)["ok"])

            # 11. Tamper stage-coverage (hide 未核查 -> 已核查) and re-seal -> verify MUST catch it!
            d_cov = root / "tamper-stage-cov"
            shutil.copytree(blank_dir, d_cov)
            (d_cov / "technical.md").write_text(
                (d_cov / "technical.md").read_text(encoding="utf-8").replace("| 未核查 |", "| 已核查 |", 1),
                encoding="utf-8",
            )
            _reseal_manifest(d_cov)
            v_cov = verify_report(d_cov)
            self.assertFalse(v_cov["ok"])
            self.assertTrue(any("六阶段核查覆盖" in e for e in v_cov["errors"]))

            # 12. Check empty-decisions report + panels-only unverified KPI honesty!
            dec_panel_only = dict(
                scope=dict(summary="仅引顶层净值"),
                chains=[
                    dict(
                        id="dc-panel",
                        topic="宣称电量改为 800 kWh 但只引碳足迹净值",
                        products=["A"],
                        context="无分表",
                        decision="调整为 800 kWh",
                        implementation=dict(status="model_updated", target="mA", before_value=360, after_value=800, unit="kWh"),
                        refs=["native#/mA/panels/climate/net"],
                    )
                ],
            )
            info_po = render_report(store, evaluation=ev, decisions=dec_panel_only, out_dir=root / "panel-only-report")
            self.assertTrue(info_po["verified"])
            po_idx = (Path(info_po["directory"]) / "index.html").read_text(encoding="utf-8")
            po_md = (Path(info_po["directory"]) / "report.md").read_text(encoding="utf-8")
            self.assertIn("附模型/执行引用 0 · 仅改文稿 0 · 待补证 1", po_idx)
            self.assertIn("附模型/执行引用 0 / 仅改文稿 0 / 待补模型证据 1", po_md)
            self.assertIn("声明已落地（待补模型/执行证据）", (Path(info_po["directory"]) / "decisions.md").read_text(encoding="utf-8"))

            # 13. P1-3: when PEF is marked not_applicable, Book 2 must NOT contradictorily print '未评价' product rows!
            ev_na = deepcopy(ev)
            ev_na["standards"]["pef"] = dict(status="not_applicable", basis="仅按 EPA 与国标口径评测", refs=["spec#L1"])
            info_na = render_report(store, evaluation=ev_na, decisions=dec_empty, out_dir=root / "pef-na-report")
            self.assertTrue(info_na["verified"])
            self.assertNotIn("未评价", (Path(info_na["directory"]) / "standards.html").read_text(encoding="utf-8"))
            self.assertIn("本期核查范围内无建模决策变更链记录", (Path(info_na["directory"]) / "decisions.html").read_text(encoding="utf-8"))
            self.assertIn("无新增建模决策变更", (Path(info_na["directory"]) / "decisions.html").read_text(encoding="utf-8"))

            # 14. P0-2: Forging matched_facts_count=1 & premise_status='no_conflict_found' when facts=[] rejected!
            ev_nofact = deepcopy(ev)
            ev_nofact["facts"] = []
            info_nf = render_report(store, evaluation=ev_nofact, decisions=dec_empty, out_dir=root / "nofact-report")
            d_nf = root / "tamper-matched-facts"
            shutil.copytree(Path(info_nf["directory"]), d_nf)
            rec_nf = read_json(d_nf / "evidence" / "record.json")
            rec_nf["audit"]["standards"]["epa"]["flows"][0]["matched_facts_count"] = 1
            rec_nf["audit"]["standards"]["epa"]["flows"][0]["premise_status"] = "no_conflict_found"
            write_json(d_nf / "evidence" / "record.json", rec_nf)
            _reseal_manifest(d_nf)
            v_nf = verify_report(d_nf)
            self.assertFalse(v_nf["ok"])
            self.assertTrue(any("matched_facts_count" in e for e in v_nf["errors"]))

    def test_human_in_the_loop_and_evolution_report_render_and_tamper_verification(self):
        """Book 4 renders longitudinal evolution + Human-in-the-Loop table/CSV and Hard Invariant 3 catches tampers."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root)
            ev, dec = _full_evaluation_and_decisions()
            dec["scope"]["starting_point"] = "v1 (2025-05-01)"
            dec["scope"]["version_span"] = "v1 → v2"
            dec["chains"][0]["evolution"] = [
                dict(version="v1", at="2025-05-01T08:00:00Z", actor="assistant", summary="初版采用 50/50 均分电表", refs=["h1.e1"]),
                dict(version="v2", at="2025-05-02T09:00:00Z", actor="modeler", summary="改按 120:180 机时分摊", refs=["h1.e2"]),
            ]
            dec["chains"][0]["human_interventions"] = [
                dict(
                    actor="用户（项目负责人）",
                    version="v2",
                    at="2025-05-02T09:00:00Z",
                    intervention="驳回 50/50 均分，要求按烧成机时 120:180 分摊并校验总表闭合",
                    response="已更新模型机时分摊权重并重新求解",
                    landed="model_updated",
                    refs=["h1.e2", "h1.e3"],
                )
            ]
            dec["chains"].append(
                dict(
                    id="dc2",
                    topic="废瓷回收情景补充（仅口头响应未落地）",
                    products=["A", "B"],
                    context="终稿评审前用户提出补充回收情景",
                    decision="口头答应但尚未写入矩阵",
                    human_interventions=[
                        dict(
                            actor="用户（项目负责人）",
                            version="v2",
                            at="2025-05-03T10:00:00Z",
                            intervention="请补充生命末期回收情景敏感性",
                            response="建模侧回复将补充，但未修改矩阵",
                            landed="discussed_only",
                            refs=["h1.e3"],
                        )
                    ],
                    implementation=dict(status="discussed_only", target="mA/mB"),
                    refs=["h1.e3"],
                )
            )
            rep_dir = root / "hitl-report"
            info = render_report(store, evaluation=ev, decisions=dec, out_dir=rep_dir)
            self.assertTrue(info["verified"])
            ver = verify_report(rep_dir)
            self.assertTrue(ver["ok"], ver["errors"])
            self.assertIn("human-interventions.csv", ver["checked_tables"])
            dec_html = (rep_dir / "decisions.html").read_text(encoding="utf-8")
            dec_md = (rep_dir / "decisions.md").read_text(encoding="utf-8")
            self.assertIn('data-table="human-interventions"', dec_html)
            self.assertIn("跨版本演进脉络", dec_html)
            self.assertIn("人工介入（Human-in-the-Loop）与最终落地核查总览", dec_md)
            self.assertIn("人工介入 2（已入矩阵 1）", (rep_dir / "report.md").read_text(encoding="utf-8"))
            self.assertIn("人工介入 2（已入矩阵 1）", (rep_dir / "index.html").read_text(encoding="utf-8"))

            # Tamper human-interventions.csv landed status and re-seal -> verify MUST reject!
            d_hi = root / "tamper-hi-csv"
            shutil.copytree(rep_dir, d_hi)
            (d_hi / "tables" / "human-interventions.csv").write_text(
                (d_hi / "tables" / "human-interventions.csv").read_text(encoding="utf-8-sig").replace("discussed_only", "model_updated", 1),
                encoding="utf-8-sig",
            )
            _reseal_manifest(d_hi)
            v_hi = verify_report(d_hi)
            self.assertFalse(v_hi["ok"])
            self.assertTrue(any("human-interventions.csv" in e for e in v_hi["errors"]))

            # Tamper decisions.html human-interventions table landed label and re-seal -> verify MUST reject!
            d_hh = root / "tamper-hi-html"
            shutil.copytree(rep_dir, d_hh)
            (d_hh / "decisions.html").write_text(
                (d_hh / "decisions.html").read_text(encoding="utf-8").replace("仅讨论未落地", "声明已落地（附模型/执行引用）", 1),
                encoding="utf-8",
            )
            _reseal_manifest(d_hh)
            v_hh = verify_report(d_hh)
            self.assertFalse(v_hh["ok"])
            self.assertTrue(any("decisions.html" in e for e in v_hh["errors"]))

            # P0-1 tamper checks:
            # (a) Tamper evolution text in decisions.html -> rejected!
            d_ev = root / "tamper-evo-html"
            shutil.copytree(rep_dir, d_ev)
            (d_ev / "decisions.html").write_text(
                (d_ev / "decisions.html").read_text(encoding="utf-8").replace("初版采用 50/50 均分电表", "初版已实测分表", 1),
                encoding="utf-8",
            )
            _reseal_manifest(d_ev)
            self.assertFalse(verify_report(d_ev)["ok"])

            # (b) Tamper human_interventions response column in decisions.md -> rejected!
            d_hr = root / "tamper-hi-resp-md"
            shutil.copytree(rep_dir, d_hr)
            (d_hr / "decisions.md").write_text(
                (d_hr / "decisions.md").read_text(encoding="utf-8").replace("建模侧回复将补充，但未修改矩阵", "已全面修改矩阵并核验", 1),
                encoding="utf-8",
            )
            _reseal_manifest(d_hr)
            self.assertFalse(verify_report(d_hr)["ok"])

            # (c) Forge human_interventions[0].execution_verified=True on dc2 (discussed_only, h1.e3 pointer-only) -> rejected!
            d_fh = root / "tamper-forge-hi-exec"
            shutil.copytree(rep_dir, d_fh)
            rec_fh = read_json(d_fh / "evidence" / "record.json")
            rec_fh["decisions"]["chains"][1]["human_interventions"][0]["landed"] = "model_updated"
            rec_fh["decisions"]["chains"][1]["human_interventions"][0]["execution_verified"] = True
            rec_fh["decisions"]["summary"]["human_interventions_landed"] = 2
            rec_fh["decisions"]["summary"]["human_interventions_unlanded"] = 0
            write_json(d_fh / "evidence" / "record.json", rec_fh)
            _reseal_manifest(d_fh)
            v_fh = verify_report(d_fh)
            self.assertFalse(v_fh["ok"])
            self.assertTrue(any("人工介入" in e and "execution_verified" in e for e in v_fh["errors"]))

            # (d) Forge chain execution_verified=True using plain chat/pointer history event h1.e1 -> rejected via replay cross-check!
            dec_chat = deepcopy(dec)
            dec_chat["chains"] = [
                dict(
                    id="dc-chat",
                    topic="仅引普通笔记宣称落地",
                    products=["A"],
                    context="初始笔记",
                    decision="宣称落地",
                    implementation=dict(status="model_updated", target="mA"),
                    refs=["h1.e1"],
                )
            ]
            rep_chat = root / "chat-report"
            info_ch = render_report(store, evaluation=ev, decisions=dec_chat, out_dir=rep_chat)
            self.assertTrue(info_ch["verified"])
            d_fc = root / "tamper-forge-chat-exec"
            shutil.copytree(rep_chat, d_fc)
            rec_fc = read_json(d_fc / "evidence" / "record.json")
            rec_fc["decisions"]["chains"][0]["implementation"]["execution_verified"] = True
            rec_fc["decisions"]["chains"][0]["resolved_refs"][0]["exec_proof"] = True
            rec_fc["decisions"]["summary"]["verified_model_updates"] = 1
            rec_fc["decisions"]["summary"]["unverified_model_updates"] = 0
            write_json(d_fc / "evidence" / "record.json", rec_fc)
            _reseal_manifest(d_fc)
            v_fc = verify_report(d_fc)
            self.assertFalse(v_fc["ok"])
            self.assertTrue(any("历史回放与模型引用均未证实执行落地" in e for e in v_fc["errors"]))


if __name__ == "__main__":
    unittest.main()
