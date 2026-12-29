"""Three report books, standard tables, remediation and independent verification."""

import contextlib
import csv
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from evaluation import EVALUATOR_VERSION
from evaluation.__main__ import main as cli_main
from evaluation.frozen import sha
from evaluation.inputs import digest
from evaluation.locators import read_json, write_json
from evaluation.reporting import render_report, verify_report
from evaluation.reporting.figures import fmt_num
from evaluation.reporting.tables import (
    ASPECTS_STANDARDS_HEADERS,
    DECISIONS_EFFORT_HEADERS,
    DECLARED_CLAIMS_HEADERS,
    FACTS_PREMISES_HEADERS,
    GAPS_BACKLOG_HEADERS,
    RECOMPUTATION_HEADERS,
)
from evaluation.standards_eval import ASPECTS_ORDER
from tests.l2_fixtures import _full_v7_evaluation_and_decisions, _make_two_product_study


def _reseal_manifest(report_dir, *, recompute_edition=False):
    """Simulate a pre-seal renderer bug by recomputing manifest.json hashes AFTER tampering output files."""
    root = Path(report_dir)
    manifest = read_json(root / "manifest.json")
    if recompute_edition:
        rec = read_json(root / "evidence" / "record.json")
        core = {
            k: rec[k]
            for k in ("schema", "evaluator_version", "intake", "baseline", "audit", "decisions", "scripts", "remediation_backlog")
            if k in rec
        }
        ed = f"{rec['audit']['status']}-{digest(core)[:12]}"
        rec["meta"]["edition"] = ed
        manifest["edition"] = ed
        write_json(root / "evidence" / "record.json", rec)
    manifest["outputs"] = {
        p.relative_to(root).as_posix(): sha(p.read_bytes())
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.name != "manifest.json"
    }
    manifest["record_sha256"] = manifest["outputs"]["evidence/record.json"]
    if "remediation_backlog.json" in manifest["outputs"]:
        manifest["remediation_backlog_sha256"] = manifest["outputs"]["remediation_backlog.json"]
    write_json(root / "manifest.json", manifest)


def _read_csv_headers_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


class V7ReportingAndVerifyTest(unittest.TestCase):
    def test_unsupported_evaluator_cannot_select_an_older_check(self):
        with tempfile.TemporaryDirectory() as td:
            store = _make_two_product_study(Path(td))
            ev, dec = _full_v7_evaluation_and_decisions()
            report = Path(render_report(store, evaluation=ev, decisions=dec)["directory"])
            manifest = report / "manifest.json"
            original = read_json(manifest)
            for version in ("7.1.0", "9.9.0", None):
                write_json(manifest, {**original, "evaluator_version": version})
                result = verify_report(report)
                self.assertFalse(result["ok"])
                self.assertIn("evaluator_version", result["errors"][0])
            write_json(manifest, original)
            record = report / "evidence/record.json"
            data = read_json(record)
            data["baseline"]["evaluator_version"] = "7.1.0"
            write_json(record, data)
            _reseal_manifest(report, recompute_edition=True)
            self.assertTrue(any("evaluator_version" in e for e in verify_report(report)["errors"]))

    def test_full_ef31_3book_report_generation_csvs_figures_and_cli_verify(self):
        """Full multi-product EF3.1-25 3-book report build, 6 core CSVs + detail CSVs,
        remediation_backlog.json, inline SVGs, zero legacy L1-L4 leakage, and CLI report/verify."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(
                root,
                indicators=["EF3.1-25"],
                branch="workbench-icml",
                boundary="cradle-to-grave",
            )
            ev, dec = _full_v7_evaluation_and_decisions()
            store.save_evaluation(ev)
            store.save_decisions(dec)

            info = render_report(store)
            self.assertEqual(info["schema"], "lca-report/7")
            self.assertEqual(info["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(info["status"], "ready")
            self.assertTrue(info["verified"])
            rep_dir = Path(info["directory"])

            # 3 HTML + 3 Markdown + standalone remediation_backlog.json + evidence + manifest
            for fname in (
                "index.html",
                "aspects.html",
                "decisions.html",
                "report.md",
                "aspects.md",
                "decisions.md",
                "remediation_backlog.json",
                "manifest.json",
                "style.css",
                "evidence/record.json",
                "evidence/locations.html",
                "evidence/replay.html",
            ):
                self.assertTrue((rep_dir / fname).is_file(), f"missing {fname}")

            # Legacy files MUST NOT exist
            for legacy in ("standards.html", "technical.html", "standards.md", "technical.md", "tables/use-matrix.csv"):
                self.assertFalse((rep_dir / legacy).exists(), f"legacy file leaked: {legacy}")

            # 6 standardized flat CSVs + exact column headers
            expected_core_csvs = {
                "aspects-standards.csv": ASPECTS_STANDARDS_HEADERS,
                "recomputation.csv": RECOMPUTATION_HEADERS,
                "gaps-backlog.csv": GAPS_BACKLOG_HEADERS,
                "facts-premises.csv": FACTS_PREMISES_HEADERS,
                "declared-claims.csv": DECLARED_CLAIMS_HEADERS,
                "decisions-effort.csv": DECISIONS_EFFORT_HEADERS,
            }
            for fname, want_hdr in expected_core_csvs.items():
                hdr, rows = _read_csv_headers_rows(rep_dir / "tables" / fname)
                self.assertEqual(hdr, want_hdr, f"header mismatch on {fname}")
                self.assertGreater(len(rows), 0, f"expected rows in {fname}")

            # Standalone remediation_backlog.json matches record.json and gaps-backlog.csv
            bl_doc = read_json(rep_dir / "remediation_backlog.json")
            rec_doc = read_json(rep_dir / "evidence" / "record.json")
            self.assertEqual(bl_doc["schema"], "lca-remediation-backlog/1")
            self.assertEqual(bl_doc["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(bl_doc["items"], rec_doc["audit"]["remediation_backlog"])
            self.assertEqual(bl_doc["items"], rec_doc["remediation_backlog"])
            self.assertEqual(rec_doc["schema"], "lca-report-record/7")
            self.assertNotIn("verdicts", rec_doc["audit"])

            # Inline SVG figures present in index.html & aspects.html, zero L1-L4 labels
            idx_html = (rep_dir / "index.html").read_text(encoding="utf-8")
            asp_html = (rep_dir / "aspects.html").read_text(encoding="utf-8")
            rep_md = (rep_dir / "report.md").read_text(encoding="utf-8")
            asp_md = (rep_dir / "aspects.md").read_text(encoding="utf-8")
            self.assertIn('data-figure="pef-dqr"', idx_html)
            self.assertIn('data-figure="aspect-gaps"', idx_html)
            self.assertIn('data-figure="recomputation-bar"', idx_html)
            self.assertLess(idx_html.index("这份研究能说明什么"), idx_html.index("appendix-divider"))
            self.assertLess(rep_md.index("这份研究能说明什么"), rep_md.index("## 附录"))
            self.assertIn('data-figure="interval-bounds"', asp_html)
            self.assertIn("background_db_gap", idx_html)
            for aid in ASPECTS_ORDER:
                self.assertIn(f'data-aspect="{aid}"', asp_html)
                self.assertIn(f"({aid})", asp_md)
            for bad_lbl in ("L1 可用", "L2 有条件可用", "L3 待补强", "L4 已证实缺陷"):
                self.assertNotIn(bad_lbl, idx_html)
                self.assertNotIn(bad_lbl, rep_md)
                self.assertNotIn(bad_lbl, asp_html)

            # Independent Hard Invariant 3 verification
            ver = verify_report(rep_dir)
            self.assertTrue(ver["ok"], ver["errors"])
            self.assertEqual(ver["schema"], "lca-verify/7")
            self.assertEqual(ver["report_dir"], str(rep_dir))
            self.assertGreater(ver["files_checked"], 15)
            self.assertTrue(ver["checks"]["manifest"])
            self.assertTrue(ver["checks"]["hard_invariant_1"])
            self.assertTrue(ver["checks"]["hard_invariant_2"])
            self.assertTrue(ver["checks"]["remediation_backlog"])
            self.assertTrue(ver["checks"]["html"])
            self.assertTrue(ver["checks"]["markdown"])
            self.assertTrue(ver["checks"]["anchors"])
            for tbl in ("aspects-standards.csv", "recomputation.csv", "gaps-backlog.csv", "facts-premises.csv", "declared-claims.csv", "decisions-effort.csv", "pef-study.csv", "epa-flows.csv"):
                self.assertIn(tbl, ver["checks"]["tables"])

            # End-to-end CLI report & verify
            cli_out = root / "cli-report"
            buf_rep = io.StringIO()
            with contextlib.redirect_stdout(buf_rep):
                rc_rep = cli_main(["--base", str(store.base), "report", store.id, "--out", str(cli_out)])
            self.assertEqual(rc_rep, 0)
            rep_payload = json.loads(buf_rep.getvalue())
            self.assertEqual(rep_payload["schema"], "lca-report/7")
            self.assertTrue(rep_payload["verified"])

            buf_ver = io.StringIO()
            with contextlib.redirect_stdout(buf_ver):
                rc_ver = cli_main(["verify", str(cli_out)])
            self.assertEqual(rc_ver, 0)
            ver_payload = json.loads(buf_ver.getvalue())
            self.assertEqual(ver_payload["schema"], "lca-verify/7")
            self.assertTrue(ver_payload["ok"])

    def test_single_indicator_gwp100_cradle_to_gate_and_empty_claims(self):
        """Single-indicator GWP100 cradle-to-gate study: PEF auto-marked not_applicable,
        GB/T 24067 / EPA / ILCD / ecoinvent rendered cleanly, empty declared_claims explicitly noted."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(
                root,
                study_id="gwp100-v1",
                indicators=["GWP100"],
                boundary="cradle-to-gate",
                branch="carbon-only",
                declared_claims=[],
            )
            ev = dict(
                schema="lca-eval/7",
                facts=[
                    dict(
                        id="f-pwr",
                        object="kiln-A@1/1",
                        products=["A"],
                        fact_type="metered",
                        evidence_level_claimed="E1",
                        root_cause="unspecified",
                        summary="产品 A 厂内独立分表实测电耗",
                        refs=["meter#L2!kwh"],
                    )
                ],
                aspects=dict(
                    II_completeness=dict(
                        summary="摇篮到大门边界核查完毕，包含主要生产耗电与原料。",
                        findings=[
                            dict(
                                id="c2g-ok-a",
                                stage="manufacturing",
                                products=["A"],
                                standard_refs=["GBCFP:6.3", "EPA:T12"],
                                status="verified",
                                severity="S0",
                                summary="产品 A 摇篮到大门边界完整可复算",
                                refs=["native#/mA/panels/climate/net"],
                            )
                        ],
                    ),
                    VI_enterprise_consistency=dict(
                        status="not_applicable",
                        basis="单产品摇篮到大门碳足迹核算，不涉及跨产品企业总账分摊",
                    ),
                ),
                standards=dict(
                    # pef omitted -> auto not_applicable for single-carbon GWP100!
                    epa=dict(
                        flows=[
                            dict(
                                id="epa-kiln-A",
                                target="kiln-A@1/1",
                                product="A",
                                basis="现场分表实测",
                                source="verified_measure",
                                years=1,
                                geography="same",
                                technology=[True, True, True, True],
                                market_share=0.9,
                                adequate_period=True,
                                refs=["meter#L2!kwh"],
                            )
                        ],
                        processes=[
                            dict(
                                id="epa-proc-A",
                                target="proc-A@1",
                                product="A",
                                scope="摇篮到大门制造工序",
                                basis="工艺清单",
                                refs=["spec#L1"],
                                rows=[
                                    dict(id="reference", expected=1, evaluated=1, weight=10, basis="主产品"),
                                    dict(id="energy", expected=1, evaluated=1, weight=10, basis="电力"),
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
                                ratings=dict(TeR=1, GR=1, TiR=1, C=1, P=1, M=1),
                                basis={k: "实测高代表性" for k in ("TeR", "GR", "TiR", "C", "P", "M")},
                                refs=["meter#L2!kwh"],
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
                                ratings=dict(reliability=1, completeness=1, temporal=1, geographic=1, technology=1),
                                basis={k: "实测谱系" for k in ("reliability", "completeness", "temporal", "geographic", "technology")},
                                propagated=True,
                                refs=["meter#L2!kwh"],
                            )
                        ]
                    ),
                    normative=[
                        dict(
                            code="GBCFP",
                            depth="scope_only",
                            clauses=[
                                dict(clause="6.3", topic="摇篮到大门系统边界", state="supported", basis="公开目录核查", refs=["spec#L1"])
                            ],
                        )
                    ],
                ),
                declared_claims=[],
            )

            out_dir = root / "gwp100-report"
            info = render_report(store, evaluation=ev, decisions=None, out_dir=out_dir)
            self.assertEqual(info["status"], "ready")
            self.assertTrue(info["verified"])

            ver = verify_report(out_dir)
            self.assertTrue(ver["ok"], ver["errors"])

            # Check PEF not_applicable & no spurious PEF '未评价' study table in aspects.html
            asp_html = (out_dir / "aspects.html").read_text(encoding="utf-8")
            idx_html = (out_dir / "index.html").read_text(encoding="utf-8")
            rep_md = (out_dir / "report.md").read_text(encoding="utf-8")
            self.assertNotIn('data-table="pef-study"', asp_html)
            self.assertNotIn("否（未评价）", asp_html)
            self.assertIn("EU PEF / PEFCR / EF 覆盖状态：不适用（已说明）", asp_html)
            self.assertIn("cradle-to-gate", idx_html)
            self.assertIn("GWP100", idx_html)
            self.assertIn('data-empty-claims="true"', idx_html)
            self.assertIn("未附带额外的对外比较或合规自声明主张", rep_md)

            # Check aspects-standards.csv contains PEF not_applicable & GBCFP scope_only
            _, as_rows = _read_csv_headers_rows(out_dir / "tables" / "aspects-standards.csv")
            pef_rows = [r for r in as_rows if r["standard_code"] == "PEF"]
            self.assertEqual(len(pef_rows), 1)
            self.assertEqual(pef_rows[0]["coverage_status"], "not_applicable")
            gb_rows = [r for r in as_rows if r["standard_code"] == "GBCFP"]
            self.assertEqual(len(gb_rows), 1)
            self.assertEqual(gb_rows[0]["native_band_or_state"], "scope_checked")

            # Empty decisions-effort.csv & declared-claims.csv still exist with exact headers
            hdr_dec, rows_dec = _read_csv_headers_rows(out_dir / "tables" / "decisions-effort.csv")
            self.assertEqual(hdr_dec, DECISIONS_EFFORT_HEADERS)
            self.assertEqual(rows_dec, [])
            hdr_cl, rows_cl = _read_csv_headers_rows(out_dir / "tables" / "declared-claims.csv")
            self.assertEqual(hdr_cl, DECLARED_CLAIMS_HEADERS)
            self.assertEqual(rows_cl, [])

    def test_hard_invariant_3_comprehensive_tamper_detection(self):
        """Hard Invariant 3: Post-seal AND pre-seal tampering across HTML, Markdown, CSVs,
        remediation_backlog.json, and record.json (Hard Invariants 1 & 2) MUST ALL fail verification!"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root, indicators=["EF3.1-25"])
            ev, dec = _full_v7_evaluation_and_decisions()
            info = render_report(store, evaluation=ev, decisions=dec)
            clean_dir = Path(info["directory"])
            self.assertTrue(verify_report(clean_dir)["ok"])

            # 1. Post-seal tamper: edit report.md without resealing -> CLI verify exits 1
            d_post = root / "t-post"
            shutil.copytree(clean_dir, d_post)
            (d_post / "report.md").write_text("# tampered\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(cli_main(["verify", str(d_post)]), 1)

            # 2. Pre-seal tamper of all 6 core CSVs + optional detail CSVs
            csv_tampers = [
                ("csv-aspects-std", "tables/aspects-standards.csv", ",epa-kiln-A:R:1→2,1,0,0", ",epa-kiln-A:R:1→2,0,0,0"),
                ("csv-recomp-net", "tables/recomputation.csv", ",12.5,12.5,", ",999.9,12.5,"),
                ("csv-backlog-sev", "tables/gaps-backlog.csv", ",S3,", ",S0,"),
                ("csv-facts-cnt", "tables/facts-premises.csv", ",allocated_by_runtime,", ",metered,"),
                ("csv-claims-st", "tables/declared-claims.csv", ",refuted,", ",met,"),
                ("csv-decisions-st", "tables/decisions-effort.csv", ",model_updated,", ",discussed_only,"),
                ("csv-pef-band", "tables/pef-study.csv", ",1.25,", ",4.9,"),
                ("csv-norm-scope", "tables/normative-clauses.csv", ",scope_checked,", ",supported,"),
            ]
            for label, rel, old, new in csv_tampers:
                d = root / f"t-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8-sig")
                self.assertIn(old, txt, f"fixture missing {old!r} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8-sig")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed tamper {label}")

            # 3. Drop remediation_backlog.json or modify item inside remediation_backlog.json + reseal
            d_bl = root / "t-backlog-json"
            shutil.copytree(clean_dir, d_bl)
            bl_obj = read_json(d_bl / "remediation_backlog.json")
            bl_obj["items"] = bl_obj["items"][1:]
            write_json(d_bl / "remediation_backlog.json", bl_obj)
            _reseal_manifest(d_bl)
            v_bl = verify_report(d_bl)
            self.assertFalse(v_bl["ok"])
            self.assertFalse(v_bl["checks"]["remediation_backlog"])

            # 4. Pre-seal tamper of HTML books (index.html, aspects.html, decisions.html) & return link
            html_tampers = [
                ("html-insight", "index.html", "开展 PEF 热点识别", "确认产品全生命周期更低"),
                ("html-limitation", "aspects.html", "当前结果仅代表已建烧成小计", "当前结果可代表全生命周期"),
                ("html-idx-meta", "index.html", 'data-meta="boundary">cradle-to-grave', 'data-meta="boundary">cradle-to-gate'),
                ("html-idx-claim", "index.html", "refuted 已被反证推翻", "met 满足"),
                ("html-idx-legacy", "index.html", "conditional 有条件成立", "L1 可用"),
                ("html-idx-backlog", "index.html", '<span class="badge foreground_evidence_gap">前景取证缺口</span>', '<span class="badge unspecified">未归类</span>'),
                ("html-asp-dqr", "aspects.html", ">1.25<", ">4.9<"),
                ("html-asp-net", "aspects.html", ">12.5<", ">999.9<"),
                ("html-dec-prose", "decisions.html", "改用 120:180 机时分摊", "放弃 120:180 机时分摊"),
                ("html-ret-link", "evidence/locations.html", 'href="../index.html#claim-cl-repro"', 'href="../index.html#claim-nonexistent"'),
            ]
            for label, rel, old, new in html_tampers:
                d = root / f"t-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8")
                self.assertIn(old, txt, f"fixture missing {old!r} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed HTML tamper {label}")

            # 5. Pre-seal tamper of Markdown books (report.md, aspects.md incl. facts & findings, decisions.md)
            md_tampers = [
                ("md-insight", "report.md", "开展 PEF 热点识别", "确认产品全生命周期更低"),
                ("md-limitation", "aspects.md", "当前结果仅代表已建烧成小计", "当前结果可代表全生命周期"),
                ("md-rep-bullet", "report.md", "已复算模型 2 个", "已复算模型 9 个"),
                ("md-rep-claim", "report.md", "refuted 已被反证推翻", "met 满足"),
                ("md-asp-norm", "aspects.md", "| scope_checked |", "| supported |"),
                ("md-asp-net", "aspects.md", "| 12.5 |", "| 999.9 |"),
                ("md-asp-facts", "aspects.md", "| allocated_by_runtime | E2 |", "| metered | E1 |"),
                ("md-asp-findings", "aspects.md", "| omitted | S3 | 14.0% |", "| verified | S0 | 14.0% |"),
                ("md-asp-heading", "aspects.md", "## VI. 企业多产品一致性、组织总账与外部参照 (VI_enterprise_consistency)", "## VI. 已删节"),
                ("md-dec-prose", "decisions.md", "改用 120:180 机时分摊", "放弃 120:180 机时分摊"),
            ]
            for label, rel, old, new in md_tampers:
                d = root / f"t-{label}"
                shutil.copytree(clean_dir, d)
                fp = d / rel
                txt = fp.read_text(encoding="utf-8")
                self.assertIn(old, txt, f"fixture missing {old!r} in {rel}")
                fp.write_text(txt.replace(old, new, 1), encoding="utf-8")
                _reseal_manifest(d)
                vr = verify_report(d)
                self.assertFalse(vr["ok"], f"verify_report missed MD tamper {label}")

            # 6. Pre-seal tamper of record.json: smuggle illegal 'met' claim (even recomputing edition digest!)
            d_met = root / "t-record-met"
            shutil.copytree(clean_dir, d_met)
            rec = read_json(d_met / "evidence" / "record.json")
            rec["audit"]["declared_claims"][0]["status"] = "met"
            rec["audit"]["declared_claims"][0]["blockers"] = []
            write_json(d_met / "evidence" / "record.json", rec)
            _reseal_manifest(d_met, recompute_edition=True)
            v_met = verify_report(d_met)
            self.assertFalse(v_met["ok"])
            self.assertFalse(v_met["checks"]["hard_invariant_2"])
            self.assertTrue(any("禁止判为 met" in e or "blockers" in e for e in v_met["errors"]))

            # 7. Pre-seal tamper of record.json: hide EPA premise conflict (even recomputing edition digest!)
            d_hi1 = root / "t-record-hide-premise"
            shutil.copytree(clean_dir, d_hi1)
            rec = read_json(d_hi1 / "evidence" / "record.json")
            rec["audit"]["standards"]["epa"]["flows"][0]["premise_conflicts"] = []
            rec["audit"]["standards"]["epa"]["flows"][0]["conditional_result"] = None
            rec["audit"]["standards"]["epa"]["flows"][0]["premise_status"] = "no_conflict_found"
            rec["audit"]["standards"]["epa"]["premise_conflicts"] = []
            rec["audit"]["standards"]["premise_conflicts"] = [
                c for c in rec["audit"]["standards"]["premise_conflicts"] if c.get("family") != "EPA"
            ]
            rec["audit"]["standards"]["summary"]["epa"]["premise_conflicts"] = 0
            rec["audit"]["standards"]["summary"]["total_premise_conflicts"] = len(rec["audit"]["standards"]["premise_conflicts"])
            write_json(d_hi1 / "evidence" / "record.json", rec)
            _reseal_manifest(d_hi1, recompute_edition=True)
            v_hi1 = verify_report(d_hi1)
            self.assertFalse(v_hi1["ok"])
            self.assertFalse(v_hi1["checks"]["hard_invariant_1"])
            self.assertTrue(any("EPA flow" in e and "事实重对账" in e for e in v_hi1["errors"]))

            # 8. Strict JSON rejects NaN & duplicate data-table rejected
            d_nan = root / "t-nan"
            shutil.copytree(clean_dir, d_nan)
            rp = d_nan / "evidence" / "record.json"
            rp.write_text(rp.read_text(encoding="utf-8").replace("12.5", "NaN", 1), encoding="utf-8")
            _reseal_manifest(d_nan)
            v_nan = verify_report(d_nan)
            self.assertFalse(v_nan["ok"])
            self.assertTrue(any("非有限数值" in e or "NaN" in e for e in v_nan["errors"]))

            d_dup = root / "t-dup-table"
            shutil.copytree(clean_dir, d_dup)
            ap = d_dup / "aspects.html"
            ap.write_text(
                ap.read_text(encoding="utf-8").replace(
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

    def test_full_pef_extras_boundary_rounding_hitl_history_slice_and_atomic_rebuild(self):
        """Test PEF DNM/hotspots/cutoffs/CFF, boundary-adjacent PEF DQR rounding (1.5000035 -> band 2),
        EPA Table-10 reviews, balance + single-product monte-carlo, history handle slices, HITL replay check,
        CRLF prose, and non-destructive atomic rebuild."""
        self.assertEqual(fmt_num(0.001, 2), "0.001")
        self.assertEqual(fmt_num(1.23e6, 3), "1.23e+06")
        self.assertEqual(fmt_num(float("nan")), "—")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root, indicators=["EF3.1-25"])

            # Add SHA-pinned local history handle inside store.history_dir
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

            ev, dec = _full_v7_evaluation_and_decisions()
            # Full PEF DNM, hotspots, cutoffs, CFF + boundary-adjacent study A (exact band=2!)
            ev["standards"]["pef"]["dnm"] = dict(
                processes=[dict(id="p1", operated=True, access=True, relevant=True, tier="1", basis="企业自营核心工序")]
            )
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
            ev["calculations"].append(
                dict(
                    id="mass-bal",
                    tool="balance",
                    aspect="II_completeness",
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
            mc_input = read_json(Path(__file__).resolve().parent.parent / "examples" / "methods" / "monte-carlo.json")
            mc_input.pop("right", None)
            ev["calculations"].append(
                dict(
                    id="mc-single",
                    tool="monte-carlo",
                    aspect="V_uncertainty",
                    products=["A"],
                    basis="单产品配对矩阵不确定性",
                    refs=["spec#L1"],
                    input=mc_input,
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

            # Enrich decisions with CRLF prose, handle slice, evolution & HITL
            dec["scope"]["starting_point"] = "v1 (2025-05-01)"
            dec["scope"]["version_span"] = "v1 → v2"
            dec["chains"][0]["context"] = "初期缺少支路电表暂按 50/50 均分\r\n随后获取机时记录 120:180。"
            dec["chains"][0]["refs"].append("work_notes#L1-L2")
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

            target = root / "out-full"
            info = render_report(store, evaluation=ev, decisions=dec, out_dir=target)
            self.assertTrue(info["verified"])
            ver = verify_report(target)
            self.assertTrue(ver["ok"], ver["errors"])
            self.assertIn("epa-reviews.csv", ver["checks"]["tables"])
            self.assertIn("human-interventions.csv", ver["checks"]["tables"])

            asp_html = (target / "aspects.html").read_text(encoding="utf-8")
            asp_md = (target / "aspects.md").read_text(encoding="utf-8")
            self.assertIn('data-table="pef-dnm"', asp_html)
            self.assertIn('data-table="pef-hotspots"', asp_html)
            self.assertIn('data-table="pef-cutoffs"', asp_html)
            self.assertIn('data-table="pef-cff"', asp_html)
            self.assertIn('data-table="epa-reviews"', asp_html)
            self.assertIn("Very good", asp_html)
            self.assertIn("[-0.1, 0.2]", asp_md)
            self.assertIn("95%=[", asp_md)

            # History handle slice routed to replay.html
            dec_html = (target / "decisions.html").read_text(encoding="utf-8")
            self.assertIn("evidence/replay.html#", dec_html)
            replay_html = (target / "evidence" / "replay.html").read_text(encoding="utf-8")
            self.assertIn("work_notes#L1-L2", replay_html)
            self.assertIn("120:180", replay_html)

            # Atomic rebuild on existing target_dir succeeds cleanly
            info2 = render_report(store, evaluation=ev, decisions=dec, out_dir=target)
            self.assertTrue(info2["verified"])

            # Target overlapping study directory is rejected
            with self.assertRaises(ValueError):
                render_report(store, evaluation=ev, decisions=dec, out_dir=store.path / "evidence")

            # Forging chain execution_verified=True on plain chat event rejected via replay cross-check!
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
            d_fc = root / "t-forge-chat-exec"
            shutil.copytree(rep_chat, d_fc)
            rec_fc = read_json(d_fc / "evidence" / "record.json")
            rec_fc["decisions"]["chains"][0]["implementation"]["execution_verified"] = True
            rec_fc["decisions"]["chains"][0]["resolved_refs"][0]["exec_proof"] = True
            rec_fc["decisions"]["summary"]["verified_model_updates"] = 1
            rec_fc["decisions"]["summary"]["unverified_model_updates"] = 0
            write_json(d_fc / "evidence" / "record.json", rec_fc)
            _reseal_manifest(d_fc, recompute_edition=True)
            v_fc = verify_report(d_fc)
            self.assertFalse(v_fc["ok"])
            self.assertTrue(any("历史回放与模型引用均未证实执行落地" in e for e in v_fc["errors"]))

    def test_draft_unanswered_claims_scripts_legacy_smuggle_and_bin_cli(self):
        """Test draft mode (unanswered declared claims), registered verification scripts appendix,
        legacy 'verdicts' smuggling rejection in record.json, and bin/lca-eval CLI report+verify."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root, study_id="draft-cli-v1", indicators=["EF3.1-25"])

            # Register an independent reviewer verification script
            (store.scripts_dir / "check_meter.py").write_text("print('ok')\n", encoding="utf-8")
            write_json(store.scripts_dir / "check_meter_out.json", dict(total_kwh=900.0))
            store.register_script(
                dict(
                    id="chk-meter",
                    title="电表总账独立脚本",
                    script="check_meter.py",
                    result="check_meter_out.json",
                    reproduce="python3 check_meter.py",
                    basis="独立核对总电表 900 kWh",
                    refs=["meter#L2!kwh"],
                )
            )

            ev, dec = _full_v7_evaluation_and_decisions()
            # Drop second declared claim -> draft report with 1 unanswered frozen claim!
            ev["declared_claims"] = [ev["declared_claims"][0]]
            store.save_evaluation(ev)
            store.save_decisions(dec)

            # Run actual bin/lca-eval executable end-to-end!
            bin_exe = Path(__file__).resolve().parent.parent / "bin" / "lca-eval"
            cli_out = root / "bin-report"
            p_rep = subprocess.run(
                [str(bin_exe), "--base", str(store.base), "report", store.id, "--out", str(cli_out)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_rep.returncode, 0, p_rep.stderr)
            rep_obj = json.loads(p_rep.stdout)
            self.assertEqual(rep_obj["schema"], "lca-report/7")
            self.assertEqual(rep_obj["status"], "draft")
            self.assertTrue(rep_obj["verified"])

            p_ver = subprocess.run(
                [str(bin_exe), "verify", str(cli_out)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_ver.returncode, 0, p_ver.stderr)
            ver_obj = json.loads(p_ver.stdout)
            self.assertEqual(ver_obj["schema"], "lca-verify/7")
            self.assertTrue(ver_obj["ok"], ver_obj["errors"])

            # Verify unanswered claim row + registered script Appendix B rendered
            self.assertIn("待核验", (cli_out / "index.html").read_text(encoding="utf-8"))
            self.assertIn("待核验", (cli_out / "report.md").read_text(encoding="utf-8"))
            self.assertIn('data-table="scripts"', (cli_out / "aspects.html").read_text(encoding="utf-8"))
            self.assertIn("chk-meter", (cli_out / "aspects.md").read_text(encoding="utf-8"))

            # Smuggling legacy 'verdicts' into record.json (even with reseal) MUST be rejected!
            d_leg = root / "t-legacy-verdicts"
            shutil.copytree(cli_out, d_leg)
            rec = read_json(d_leg / "evidence" / "record.json")
            rec["audit"]["verdicts"] = [dict(id="v1", level="L1")]
            write_json(d_leg / "evidence" / "record.json", rec)
            _reseal_manifest(d_leg, recompute_edition=True)
            v_leg = verify_report(d_leg)
            self.assertFalse(v_leg["ok"])
            self.assertFalse(v_leg["checks"]["hard_invariant_2"])
            self.assertTrue(any("verdicts" in e for e in v_leg["errors"]))

    def test_m5_fact_provenance_conflict_reporting_csv_backlog_and_verify_tamper(self):
        """M5 + H1 end-to-end: fact evidence_level_claimed vs fact_type conflicts surface in
        tables/facts-premises.csv, remediation_backlog.json, tables/gaps-backlog.csv, and
        pre-seal suppression in record.json is caught by verify_report."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = _make_two_product_study(root, study_id="m5-rep-v1", indicators=["EF3.1-25"])
            ev, dec = _full_v7_evaluation_and_decisions()
            # allocated_by_runtime -> E1 records cross-definition friction note (not hard conflict),
            # while industry_proxy -> E1 triggers genuine hard fact_provenance_conflict!
            ev["facts"][0]["evidence_level_claimed"] = "E1"
            ev["facts"].append(
                dict(
                    id="f-proxy-e1",
                    object="grid-proxy",
                    products=["A"],
                    fact_type="industry_proxy",
                    evidence_level_claimed="E1",
                    root_cause="background_db_gap",
                    summary="行业代理却宣称 E1",
                    refs=["spec#L1"],
                )
            )
            # Set explicit aspect_id on decision chain (H1)
            dec["chains"][0]["aspect_id"] = "VI_enterprise_consistency"

            out_dir = root / "m5-report"
            info = render_report(store, evaluation=ev, decisions=dec, out_dir=out_dir)
            self.assertTrue(info["verified"])
            ver = verify_report(out_dir)
            self.assertTrue(ver["ok"], ver["errors"])

            # Verify facts-premises.csv surfaces the genuine E1 overclaim conflict on f-proxy-e1
            _, fp_rows = _read_csv_headers_rows(out_dir / "tables" / "facts-premises.csv")
            fp_by_id = {r["fact_id"]: r for r in fp_rows}
            self.assertEqual(set(fp_by_id), {"f-meter", "f-proxy-e1"})
            self.assertEqual(fp_by_id["f-meter"]["evidence_level_claimed"], "E1")
            self.assertEqual(fp_by_id["f-proxy-e1"]["evidence_level_claimed"], "E1")
            self.assertGreaterEqual(int(fp_by_id["f-proxy-e1"]["premise_conflicts_count"]), 1)

            # Verify remediation_backlog.json includes fact_provenance:f-proxy-e1 (and NOT friction-only f-meter)
            bl_doc = read_json(out_dir / "remediation_backlog.json")
            self.assertEqual([x for x in bl_doc["items"] if x["id"] == "fact_provenance:f-meter"], [])
            fp_bl = [x for x in bl_doc["items"] if x["id"] == "fact_provenance:f-proxy-e1"]
            self.assertEqual(len(fp_bl), 1)
            self.assertEqual(fp_bl[0]["aspect_id"], "III_data_quality")
            self.assertEqual(fp_bl[0]["issue_type"], "fact_provenance_conflict")

            # Verify decisions-effort.csv preserved explicit aspect_id
            _, dec_rows = _read_csv_headers_rows(out_dir / "tables" / "decisions-effort.csv")
            self.assertEqual(dec_rows[0]["aspect_id"], "VI_enterprise_consistency")

            # Pre-seal tamper: erasing fact_provenance_conflicts in record.json MUST be caught!
            d_tamper = root / "t-hide-fpc"
            shutil.copytree(out_dir, d_tamper)
            rec = read_json(d_tamper / "evidence" / "record.json")
            rec["audit"]["fact_provenance_conflicts"] = []
            rec["audit"]["standards"]["fact_provenance_conflicts"] = []
            write_json(d_tamper / "evidence" / "record.json", rec)
            _reseal_manifest(d_tamper, recompute_edition=True)
            vr = verify_report(d_tamper)
            self.assertFalse(vr["ok"])
            self.assertFalse(vr["checks"]["hard_invariant_1"])
            self.assertTrue(any("fact_provenance_conflicts" in e for e in vr["errors"]))


if __name__ == "__main__":
    unittest.main()
