"""Directory intake, atomic staging, evidence isolation and independent recalculation."""

import json
import stat
import tempfile
import unittest
from pathlib import Path

from evaluation import EVALUATOR_VERSION
from evaluation.baseline import run_baseline
from evaluation.frozen import sha
from evaluation.intake import intake_directory
from evaluation.locators import write_json
from evaluation.materials import classify, is_self_eval_path, role
from evaluation.store import StudyStore, archive_view
from tests.l2_fixtures import _minimal_matrix_triplet, _tidas_process_doc


class Stage2DualIntakeTest(unittest.TestCase):
    def test_directory_intake_baseline_and_security(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "human-lca-pkg"
            (pkg / "models" / "A" / "output").mkdir(parents=True)
            (pkg / "docs").mkdir(parents=True)
            (pkg / "history").mkdir(parents=True)

            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5)
            (pkg / "models" / "A" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "models" / "A" / "output" / "result.json", res_obj)
            write_json(pkg / "models" / "A" / "calc_lcia.json", lcia_obj)

            write_json(pkg / "docs" / "proc-root.json", _tidas_process_doc())
            # Second TIDAS file with same UUID@version but different content -> conflict preserved without overwriting exchanges
            write_json(pkg / "docs" / "proc-root-dup.json", _tidas_process_doc(name="烧成工序-副本"))
            # Non-UTF-8 GBK CSV must not crash run_baseline
            (pkg / "docs" / "meter-gbk.csv").write_bytes("项目,电量\n电炉,900\n".encode("gbk"))
            (pkg / "docs" / "helper.py").write_text("print('hi')\n", encoding="utf-8")
            (pkg / "docs" / "self-audit-note.md").write_text("self verdict: L1\n", encoding="utf-8")
            (pkg / "history" / "events.jsonl").write_text(
                json.dumps({"at": "2025-06-01T08:00:00Z", "kind": "note", "text": "改用机时分配共表电量"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            write_json(
                pkg / "manifest.json",
                dict(
                    company="清源陶瓷",
                    version="v2",
                    boundary="cradle-to-grave",
                    products=[dict(id="A", name="陶瓷内衬 A"), dict(id="B", name="陶瓷内衬 B")],
                    models=[dict(case="mA", product="A", directory="models/A")],
                ),
            )

            base = root / "studies"
            intake = intake_directory(pkg, study="qingyuan-v2", base=base)
            self.assertEqual(intake["source_mode"], "directory")
            self.assertEqual(len(intake["tidas_processes"]), 2)
            self.assertNotIn("helper", intake["documents"])
            self.assertNotIn("self-audit-note", intake["documents"])

            store = StudyStore("qingyuan-v2", base=base)
            # Check strict 0600 permissions on copied evidence
            ev_file = store.evidence_dir / intake["documents"]["meter-gbk"]["file"]
            self.assertEqual(stat.S_IMODE(ev_file.stat().st_mode), 0o600)

            baseline = run_baseline(store)
            self.assertEqual(baseline["summary"]["verified_models"], 1)
            self.assertEqual(baseline["products"]["undelivered"], ["B"])
            self.assertEqual(baseline["products"]["verified_only"], ["A"])
            self.assertEqual(baseline["summary"]["reference_conflicts"], 1)
            self.assertEqual(len(baseline["process_exchanges"]), 2)  # Not overwritten!

            # P0-4: Tampering a copied model matrix file MUST abort run_baseline loudly, NOT swallow into model_failures!
            (store.models_dir / "mA" / "prepared.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                run_baseline(store)

    def test_manifest_traversal_atomic_cleanup_and_legacy_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret = root / "outside.json"
            secret.write_text('{"secret": 1}\n', encoding="utf-8")
            base = root / "studies"

            # P0-2: Existing legacy v5 directory MUST NOT be overwritten
            legacy = base / "legacy-v5"
            legacy.mkdir(parents=True)
            write_json(legacy / "lock.json", {"title": "旧研究", "release_sha256": "a" * 64})
            pkg_ok = root / "pkg-ok"
            pkg_ok.mkdir()
            (pkg_ok / "a.txt").write_text("hello\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                intake_directory(pkg_ok, study="legacy-v5", base=base)
            self.assertFalse((legacy / "intake.json").exists())

            # P0-1 & P0-2: Manifest document traversal aborts AND leaves ZERO partial directory
            pkg_bad = root / "pkg-bad"
            pkg_bad.mkdir()
            write_json(pkg_bad / "manifest.json", dict(documents=dict(leak="../outside.json")))
            with self.assertRaises(ValueError):
                intake_directory(pkg_bad, study="bad-trav", base=base)
            self.assertFalse((base / "bad-trav").exists())

            # P0-1: Hidden-dir symlink bypass via manifest rejected
            (pkg_bad / ".hidden").mkdir()
            (pkg_bad / ".hidden" / "sym.json").symlink_to(secret)
            write_json(pkg_bad / "manifest.json", dict(documents=dict(leak=".hidden/sym.json")))
            with self.assertRaises(ValueError):
                intake_directory(pkg_bad, study="bad-hidden", base=base)

            # P0-1: History traversal rejected
            write_json(pkg_bad / "manifest.json", dict(history=dict(events="../outside.json")))
            with self.assertRaises(ValueError):
                intake_directory(pkg_bad, study="bad-hist", base=base)

    def test_auto_discovery_output_named_dir_and_flat_layout(self):
        """P1-5: Flat dataset directory literally named 'output' must not walk above src."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_dir = root / "output"
            out_dir.mkdir()
            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5)
            (out_dir / "prepared.json").write_bytes(prep_b)
            write_json(out_dir / "result.json", res_obj)
            write_json(out_dir / "lcia_25.json", lcia_obj)
            base = root / "studies"
            intake = intake_directory(out_dir, study="flat-out", base=base)
            self.assertEqual(len(intake["models"]), 1)
            self.assertEqual(intake["models"][0]["layout"], "flat")
            baseline = run_baseline(StudyStore("flat-out", base=base))
            self.assertEqual(baseline["summary"]["verified_models"], 1)

    def test_duplicate_cases_undeclared_product_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg"
            (pkg / "m1").mkdir(parents=True)
            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5)
            (pkg / "m1" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "m1" / "result.json", res_obj)
            write_json(pkg / "m1" / "calc_lcia.json", lcia_obj)
            base = root / "studies"

            # Duplicate case_id rejected
            write_json(
                pkg / "manifest.json",
                dict(
                    products=[dict(id="A", name="A")],
                    models=[dict(case="m1", product="A", directory="m1"), dict(case="m1", product="A", directory="m1")],
                ),
            )
            with self.assertRaises(ValueError):
                intake_directory(pkg, study="dup-case", base=base)

            # Undeclared model product rejected
            write_json(
                pkg / "manifest.json",
                dict(products=[dict(id="A", name="A")], models=[dict(case="m1", product="UNKNOWN", directory="m1")]),
            )
            with self.assertRaises(ValueError):
                intake_directory(pkg, study="bad-prod", base=base)

            # Valid intake + versioning + script registration + read-only study summary
            write_json(
                pkg / "manifest.json",
                dict(products=[dict(id="A", name="A")], models=[dict(case="m1", product="A", directory="m1")]),
            )
            (pkg / "data.csv").write_text("k,v\nx,10\n", encoding="utf-8")
            intake_directory(pkg, study="ok-study", base=base)
            store = StudyStore("ok-study", base=base)
            r1 = store.save_evaluation({"v": 1})
            r2 = store.save_evaluation({"v": 2})
            self.assertNotEqual(r1["sha256"], r2["sha256"])
            self.assertEqual(len(list(store.versions_dir.glob("evaluation-*.json"))), 2)

            (store.scripts_dir / "check.py").write_text("print(10)\n", encoding="utf-8")
            write_json(store.scripts_dir / "out.json", {"x": 10})
            entry = store.register_script(
                dict(
                    id="s1",
                    title="独立脚本核查",
                    basis="独立重算",
                    reproduce="python check.py",
                    script="check.py",
                    result="out.json",
                    refs=["data#L2!v"],
                    products=["A"],
                )
            )
            self.assertEqual(entry["outputs"]["x"], 10)
            v7_view = archive_view("ok-study", base=base)
            self.assertEqual(v7_view["schema"], "lca-eval-study/7")
            self.assertEqual(v7_view["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(len(v7_view["versions"]), 2)

            # Unsupported studies are neither opened nor changed by current tools.
            for name, filename, content in (
                ("old-v5", "lock.json", {}),
                ("old-v6", "intake.json", {"schema": "lca-eval-study/6"}),
                ("old-v7", "intake.json", {"schema": StudyStore.SCHEMA, "evaluator_version": "7.1.0"}),
                ("unversioned", "intake.json", {"schema": StudyStore.SCHEMA}),
            ):
                old = base / name
                old.mkdir()
                write_json(old / filename, content)
                before = (old / filename).read_bytes()
                with self.subTest(study=name):
                    with self.assertRaises(ValueError):
                        archive_view(name, base=base)
                    with self.assertRaises(ValueError):
                        run_baseline(StudyStore(name, base=base))
                    self.assertEqual(list(old.iterdir()), [old / filename])
                    self.assertEqual((old / filename).read_bytes(), before)

    def test_tidas_formatting_vs_semantic_conflicts_and_ef31_names(self):
        """Blind-eval fixes: 1-byte newline duplicate -> formatting_duplicates (not reference_conflicts);
        exchanges mutation -> semantic reference_conflicts(exchanges_changed); EF 3.1 UUID -> readable name."""
        from evaluation.baseline import resolve_axis_name

        self.assertEqual(resolve_axis_name("6209b35f-9447-40b5-b68c-a1099e3674a0"), "Climate change (total)")
        self.assertEqual(resolve_axis_name("b2ad66ce-c78d-11e6-9d9d-cec0c932ce01"), "Water use (AWARE)")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg-tidas"
            (pkg / "docs").mkdir(parents=True)
            proc = dict(
                processDataSet=dict(
                    processInformation=dict(
                        dataSetInformation={"common:UUID": "aaaa0000-0000-0000-0000-000000000001", "name": {"baseName": [{"@xml:lang": "zh", "#text": "过程A"}]}},
                        time={"common:referenceYear": 2025},
                        geography={"locationOfOperationSupplyOrProduction": {"@location": "CN"}},
                    ),
                    administrativeInformation={"publicationAndOwnership": {"common:dataSetVersion": "01.00.000"}},
                    exchanges=dict(exchange=[{"@dataSetInternalID": "0", "exchangeDirection": "Output", "meanAmount": 1.0, "resultingAmount": 1.0, "unit": "kg", "referenceToFlowDataSet": {"@refObjectId": "f1", "@version": "01.00.000"}}]),
                )
            )
            raw_json = json.dumps(proc, ensure_ascii=False, indent=2)
            # Duplicate 1: identical canonical JSON, differs ONLY by trailing newline!
            (pkg / "docs" / "p_fmt_1.json").write_text(raw_json + "\n", encoding="utf-8")
            (pkg / "docs" / "p_fmt_2.json").write_text(raw_json, encoding="utf-8")
            # Duplicate 2: same UUID@version with mutated exchange amount!
            proc2 = json.loads(raw_json)
            proc2["processDataSet"]["processInformation"]["dataSetInformation"]["common:UUID"] = "bbbb0000-0000-0000-0000-000000000002"
            (pkg / "docs" / "p_sem_1.json").write_text(json.dumps(proc2, ensure_ascii=False), encoding="utf-8")
            proc2["processDataSet"]["exchanges"]["exchange"][0]["meanAmount"] = 2.0
            (pkg / "docs" / "p_sem_2.json").write_text(json.dumps(proc2, ensure_ascii=False), encoding="utf-8")
            write_json(pkg / "manifest.json", dict(company="试件", version="v1", products=[dict(id="A", name="A")]))
            intake_directory(pkg, study="tidas-diff", base=root / "studies")
            b = run_baseline(StudyStore("tidas-diff", base=root / "studies"))
            self.assertEqual(len(b["formatting_duplicates"]), 1)
            self.assertEqual(b["formatting_duplicates"][0]["id"], "aaaa0000-0000-0000-0000-000000000001@01.00.000")
            self.assertEqual(len(b["reference_conflicts"]), 1)
            self.assertEqual(b["reference_conflicts"][0]["id"], "bbbb0000-0000-0000-0000-000000000002@01.00.000")
            self.assertEqual(b["reference_conflicts"][0]["change_scope"], "exchanges_changed")

    def test_v7_self_eval_isolation_gwp100_metadata_and_raw_session_sha(self):
        """v7 core: self_eval/ isolation (auto + explicit manifest rejection), V1-V4 opinion scan,
        no fabricated DEFAULT_USES, GWP100 1-axis intake/baseline, and raw_session_sha256 preservation."""
        # 1. materials.py role & classify hard isolation on self_eval / self-eval & V1-V4 / L1-L4 regex
        for p in ("self_eval/note.md", "runs/t1/self_eval/meter.csv", "a/self-eval/values.json"):
            self.assertTrue(is_self_eval_path(p))
            self.assertEqual(role(p), "deferred")
            self.assertEqual(classify(dict(path=p, role="evidence"), b"item,val\na,1\n"), "deferred")
            self.assertEqual(classify(dict(path=p, role="declaration"), b'{"a":{"amount":1,"unit":"kg","version":"1"}}'), "deferred")
        self.assertEqual(classify(dict(path="docs/note.md"), b"recommended_level: V1\n"), "deferred")
        self.assertEqual(classify(dict(path="docs/note.md"), "已通过 V2 级别核验\n".encode("utf-8")), "deferred")
        self.assertEqual(classify(dict(path="docs/note.md"), b"rating: L1\n"), "deferred")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "gwp-pkg"
            (pkg / "models" / "P1" / "output").mkdir(parents=True)
            (pkg / "docs").mkdir(parents=True)
            (pkg / "self_eval").mkdir(parents=True)
            (pkg / "runs" / "t1" / "self-eval").mkdir(parents=True)
            (pkg / "history").mkdir(parents=True)

            # Single-axis GWP100 model (cradle-to-gate)
            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(8.25, model_hash="mh-gwp")
            p_obj = json.loads(prep_b)
            p_obj["numeric"]["methodAxes"] = [dict(id="GWP100", name="IPCC AR6 GWP100", version="AR6", unit="kg CO2e")]
            prep_b = (json.dumps(p_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            res_obj["preparedArtifactSha256"] = sha(prep_b)
            lcia_obj = [dict(id="GWP100", name="IPCC AR6 GWP100", version="AR6", unit="kg CO2e", amount=8.25)]
            (pkg / "models" / "P1" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "models" / "P1" / "output" / "result.json", res_obj)
            write_json(pkg / "models" / "P1" / "calc_lcia.json", lcia_obj)

            (pkg / "docs" / "bom.csv").write_text("item,kg\nsteel,10\n", encoding="utf-8")
            (pkg / "docs" / "readme.md").write_text("产品 P1 碳足迹满足 GB/T 24067 要求。\n", encoding="utf-8")
            (pkg / "self_eval" / "draft.md").write_text("完全正常无敏感词但位于 self_eval 目录\n", encoding="utf-8")
            (pkg / "runs" / "t1" / "self-eval" / "leak.csv").write_text("a,b\n1,2\n", encoding="utf-8")
            (pkg / "history" / "events.jsonl").write_text(
                json.dumps({"at": "2026-02-01T09:00:00Z", "kind": "note", "text": "冻结 GWP100 模型"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            raw_sha = "b" * 64
            write_json(
                pkg / "manifest.json",
                dict(
                    company="碳核科技",
                    version="v1",
                    branch="external-gwp",
                    boundary="cradle-to-gate",
                    background_db=dict(name="CLCD-China", version="2024"),
                    products=[dict(id="P1", name="单碳产品 P1", boundary="cradle-to-gate")],
                    models=[dict(case="m1", product="P1", directory="models/P1", stage="cradle-to-gate")],
                    declared_claims=[
                        dict(
                            id="cl-gbcfp",
                            claim_text="产品 P1 碳足迹满足 GB/T 24067 要求",
                            source_ref="readme#L1",
                            products=["P1"],
                            mapped_aspects=["II_completeness"],
                            mapped_standards=["GBCFP"],
                        )
                    ],
                    history=dict(raw_session_sha256=raw_sha),
                ),
            )
            base = root / "studies"
            intake = intake_directory(pkg, study="gwp-v1", base=base)
            self.assertEqual(intake["schema"], "lca-eval-study/7")
            self.assertEqual(intake["evaluator_version"], EVALUATOR_VERSION)
            self.assertNotIn("uses", intake)
            self.assertEqual(intake["branch"], "external-gwp")
            self.assertEqual(intake["boundary"], "cradle-to-gate")
            # Auto-inferred single-carbon indicator from 1-axis GWP100 model!
            self.assertEqual(intake["indicators"], ["GWP100"])
            self.assertEqual(intake["background_db"], dict(name="CLCD-China", version="2024"))
            self.assertEqual(len(intake["declared_claims"]), 1)
            self.assertEqual(intake["declared_claims"][0]["id"], "cl-gbcfp")

            # self_eval/ files MUST be skipped before admission with exact reason
            self.assertNotIn("draft", intake["documents"])
            self.assertNotIn("leak", intake["documents"])
            self_eval_def = {d["path"]: d["reason"] for d in intake["deferred"] if "self" in d["path"]}
            self.assertEqual(self_eval_def.get("self_eval/draft.md"), "self_eval_directory_isolated")
            self.assertEqual(self_eval_def.get("runs/t1/self-eval/leak.csv"), "self_eval_directory_isolated")

            # raw_session_sha256 preserved inside history/packet.json
            store = StudyStore("gwp-v1", base=base)
            pkt = store.load_history_packet()
            self.assertEqual(pkt["raw_session_sha256"], raw_sha)

            # 1-axis GWP100 baseline solves cleanly
            b = run_baseline(store)
            self.assertEqual(b["schema"], "lca-baseline/7")
            self.assertEqual(b["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(b["indicators"], ["GWP100"])
            self.assertEqual(b["models"]["m1"]["axis_count"], 1)
            self.assertEqual(b["models"]["m1"]["axes"], ["GWP100"])
            self.assertEqual(b["models"]["m1"]["panels"]["GWP100"]["name"], "IPCC AR6 GWP100")
            self.assertAlmostEqual(b["models"]["m1"]["panels"]["GWP100"]["net"], 8.25)

            # Explicit manifest.documents pointing into self_eval/ MUST be rejected!
            pkg_bad_se = root / "pkg-bad-se"
            (pkg_bad_se / "self_eval").mkdir(parents=True)
            (pkg_bad_se / "self_eval" / "smuggle.csv").write_text("k,v\na,1\n", encoding="utf-8")
            write_json(pkg_bad_se / "manifest.json", dict(documents=dict(smuggle="self_eval/smuggle.csv")))
            with self.assertRaises(ValueError) as ctx_se:
                intake_directory(pkg_bad_se, study="bad-se", base=base)
            self.assertIn("self_eval", str(ctx_se.exception))

    def test_c1_delivery_pkg_dict_raw_session_sha256_with_and_without_history(self):
        """C1: lca-delivery-pkg/1 manifest.history.raw_session_sha256 accepts dict[str, str]
        both with include_history=True and include_history=False, while rejecting invalid shapes."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "delivery-pkg-1"
            (pkg / "models" / "A" / "output").mkdir(parents=True)
            (pkg / "history").mkdir(parents=True)

            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5, model_hash="mh-c1")
            (pkg / "models" / "A" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "models" / "A" / "output" / "result.json", res_obj)
            write_json(pkg / "models" / "A" / "calc_lcia.json", lcia_obj)
            (pkg / "history" / "events.jsonl").write_text(
                json.dumps({"at": "2026-03-01T10:00:00Z", "kind": "note", "text": "交付包轨迹事件"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

            sha_map = {"t1": "a" * 64, "t2": "b" * 64}
            manifest = dict(
                schema="lca-delivery-pkg/1",
                company="交付包试件",
                version="v1",
                products=[dict(id="A", name="产品 A")],
                models=[dict(case="mA", product="A", directory="models/A")],
                history=dict(raw_session_sha256=sha_map),
            )
            write_json(pkg / "manifest.json", manifest)
            base = root / "studies"

            # 1. With history enabled: dict preserved cleanly in history/packet.json
            in_with = intake_directory(pkg, study="pkg-with-hist", base=base, include_history=True)
            self.assertTrue(in_with["has_history"])
            pkt = StudyStore("pkg-with-hist", base=base).load_history_packet()
            self.assertEqual(pkt["raw_session_sha256"], sha_map)

            # 2. With --no-history (include_history=False): must NOT fail on valid dict!
            in_no = intake_directory(pkg, study="pkg-no-hist", base=base, include_history=False)
            self.assertFalse(in_no["has_history"])
            self.assertIsNone(StudyStore("pkg-no-hist", base=base).load_history_packet())

            # 3. Invalid raw_session_sha256 shapes rejected cleanly
            for idx, bad_sha in enumerate([{}, {"t1": ""}, {"": "a" * 64}, {"t1": 123}, "   ", ["a" * 64]], 1):
                manifest["history"]["raw_session_sha256"] = bad_sha
                write_json(pkg / "manifest.json", manifest)
                with self.assertRaises(ValueError):
                    intake_directory(pkg, study=f"pkg-bad-sha-{idx}", base=base)

    def test_h3_directory_intake_binds_values_json_and_baseline_reconciles(self):
        """H3: intake_directory binds models/<case>/values.json (auto-detected & explicit) as
        declarations without admitting it as generic evidence, and run_baseline reconciles matching & conflicting values."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "studies"

            # Case 1: Auto-detected models/cradle-to-gate/values.json (matching) + explicit values (conflicting)
            pkg = root / "pkg-vals"
            (pkg / "models" / "cradle-to-gate" / "output").mkdir(parents=True)
            (pkg / "models" / "B" / "output").mkdir(parents=True)
            (pkg / "custom_vals").mkdir(parents=True)

            prep_a, res_a, lcia_a = _minimal_matrix_triplet(12.5, model_hash="mh-val-a")
            pa_obj = json.loads(prep_a)
            pa_obj["model"]["instances"][0]["exchanges"].append(
                dict(id="9", direction="Input", unit="kg", flow=dict(id="scrap", version="01.00.000"), amount=1.0)
            )
            pa_obj["model"]["cutoffs"].append(dict(port=dict(instanceId="inst-root", exchangeId="9")))
            prep_a = (json.dumps(pa_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            res_a["preparedArtifactSha256"] = sha(prep_a)
            (pkg / "models" / "cradle-to-gate" / "output" / "prepared.json").write_bytes(prep_a)
            write_json(pkg / "models" / "cradle-to-gate" / "output" / "result.json", res_a)
            write_json(pkg / "models" / "cradle-to-gate" / "calc_lcia.json", lcia_a)
            # Auto-detected values.json with valid cutoff adjustment term (12.5 + 1.5 = 14.0)
            write_json(
                pkg / "models" / "cradle-to-gate" / "values.json",
                {
                    "climate": {
                        "amount": 14.0,
                        "unit": "kg CO2e",
                        "version": "EF3.1",
                        "terms": [{"id": "scrap_adj", "port": "inst-root/9", "amount": 1.5}],
                    }
                },
            )

            prep_b, res_b, lcia_b = _minimal_matrix_triplet(10.0, model_hash="mh-val-b")
            (pkg / "models" / "B" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "models" / "B" / "output" / "result.json", res_b)
            write_json(pkg / "models" / "B" / "calc_lcia.json", lcia_b)
            # Explicit values file with conflicting declared value (15.0 != 10.0)
            write_json(
                pkg / "custom_vals" / "b_decl.json",
                {"climate": {"amount": 15.0, "unit": "kg CO2e", "version": "EF3.1"}},
            )

            write_json(
                pkg / "manifest.json",
                dict(
                    company="声明对账试件",
                    version="v1",
                    products=[dict(id="A", name="产品 A"), dict(id="B", name="产品 B")],
                    models=[
                        dict(case="mA", product="A", directory="models/cradle-to-gate"),
                        dict(case="mB", product="B", directory="models/B", values="custom_vals/b_decl.json"),
                    ],
                ),
            )

            intake = intake_directory(pkg, study="vals-dir-v1", base=base)
            # Claimed exclusively as declaration documents, NEVER duplicated as generic evidence!
            self.assertEqual(intake["documents"]["values-mA"]["role"], "declaration")
            self.assertEqual(intake["documents"]["values-mA"]["file"], "values-mA.json")
            self.assertEqual(intake["documents"]["values-mB"]["role"], "declaration")
            self.assertEqual(intake["documents"]["values-mB"]["file"], "values-mB.json")
            self.assertNotIn("values", intake["documents"])
            self.assertNotIn("b_decl", intake["documents"])

            m_by_case = {m["case"]: m for m in intake["models"]}
            self.assertEqual(m_by_case["mA"]["declarations"]["climate"]["source"], "values-mA#/climate/amount")
            self.assertEqual(m_by_case["mB"]["declarations"]["climate"]["source"], "values-mB#/climate/amount")

            store = StudyStore("vals-dir-v1", base=base)
            baseline = run_baseline(store)
            self.assertEqual(baseline["summary"]["verified_models"], 2)
            self.assertTrue(baseline["models"]["mA"]["declarations"]["climate"]["matched"])
            self.assertEqual(baseline["models"]["mA"]["declaration_conflicts"], [])
            self.assertFalse(baseline["models"]["mB"]["declarations"]["climate"]["matched"])
            self.assertEqual(baseline["models"]["mB"]["declaration_conflicts"], ["climate"])
            self.assertEqual(baseline["summary"]["declaration_conflicts"], 1)

            # Case 2: self_eval/ values path MUST be rejected
            pkg_se = root / "pkg-vals-se"
            (pkg_se / "models" / "A" / "output").mkdir(parents=True)
            (pkg_se / "self_eval").mkdir(parents=True)
            (pkg_se / "models" / "A" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg_se / "models" / "A" / "output" / "result.json", res_b)
            write_json(pkg_se / "models" / "A" / "calc_lcia.json", lcia_b)
            write_json(pkg_se / "self_eval" / "values.json", {"climate": {"amount": 10.0, "unit": "kg CO2e", "version": "EF3.1"}})
            write_json(
                pkg_se / "manifest.json",
                dict(
                    company="se",
                    version="v1",
                    products=[dict(id="A", name="A")],
                    models=[dict(case="mA", product="A", directory="models/A", values="self_eval/values.json")],
                ),
            )
            with self.assertRaises(ValueError) as ctx_vse:
                intake_directory(pkg_se, study="vals-se-bad", base=base)
            self.assertIn("self_eval", str(ctx_vse.exception))

            # Case 3: unit mismatch / extra prose key in values.json MUST be rejected
            pkg_bad = root / "pkg-vals-bad"
            (pkg_bad / "models" / "A" / "output").mkdir(parents=True)
            (pkg_bad / "models" / "A" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg_bad / "models" / "A" / "output" / "result.json", res_b)
            write_json(pkg_bad / "models" / "A" / "calc_lcia.json", lcia_b)
            write_json(
                pkg_bad / "models" / "A" / "values.json",
                {"climate": {"amount": 10.0, "unit": "g CO2e", "version": "EF3.1"}},
            )
            write_json(
                pkg_bad / "manifest.json",
                dict(company="bad", version="v1", products=[dict(id="A", name="A")], models=[dict(case="mA", product="A", directory="models/A")]),
            )
            with self.assertRaises(ValueError):
                intake_directory(pkg_bad, study="vals-bad-unit", base=base)

    def test_delivery_pkg_metadata_and_zero_reason_axes(self):
        """lca-delivery-pkg/1 source_schema/source_release_sha256 preserved & zero_reason distinguishes no_factor/no_active_inventory/cancellation."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg-zero"
            base = root / "studies"
            (pkg / "models" / "A").mkdir(parents=True)

            # 2-process, 2-elementary-flow, 4-axis model:
            # axis 0 (climate): active positive -> zero_reason=None
            # axis 1 (cancer): all-zero CF row -> zero_reason="no_factor"
            # axis 2 (mineral): nonzero CF on flow 1, but flow 1 has zero inventory -> zero_reason="no_active_inventory"
            # axis 3 (water): +5.0 from p1 and -5.0 from p2 -> net 0 -> zero_reason="cancellation"
            prepared_obj = {
                "modelHash": "mh-zero-4axis",
                "model": {
                    "reference": {"instanceId": "i1", "exchangeId": "1"},
                    "instances": [
                        {
                            "id": "i1",
                            "process": {"id": "p1", "version": "01.00.000"},
                            "exchanges": [
                                {"id": "1", "flow": {"id": "prod-a", "version": "01.00.000"}, "direction": "Output", "amount": 1.0, "unit": "kg"},
                                {"id": "2", "flow": {"id": "mid-b", "version": "01.00.000"}, "direction": "Input", "amount": 1.0, "unit": "kg"},
                            ],
                        },
                        {
                            "id": "i2",
                            "process": {"id": "p2", "version": "01.00.000"},
                            "exchanges": [
                                {"id": "1", "flow": {"id": "mid-b", "version": "01.00.000"}, "direction": "Output", "amount": 1.0, "unit": "kg"},
                            ],
                        },
                    ],
                    "connections": [
                        {
                            "supplier": {"instanceId": "i2", "exchangeId": "1"},
                            "consumer": {"instanceId": "i1", "exchangeId": "2"},
                        }
                    ],
                    "cutoffs": [],
                },
                "numeric": {
                    "reference": {"flow": {"id": "prod-a", "version": "01.00.000"}, "unit": "kg"},
                    "views": [
                        {"port": {"instanceId": "i1", "exchangeId": "1"}},
                        {"port": {"instanceId": "i2", "exchangeId": "1"}},
                    ],
                    "inventoryAxes": ["co2", "cu-ore", "water-in"],
                    "methodAxes": [
                        {"id": "6209b35f-9447-40b5-b68c-a1099e3674a0", "version": "01.00.000", "unit": "kg CO2e"},
                        {"id": "2299222a-bbd8-474f-9d4f-4dd1f18aea7c", "version": "01.00.000", "unit": "CTUh"},
                        {"id": "b2ad6494-c78d-11e6-9d9d-cec0c932ce01", "version": "01.00.000", "unit": "kg Sb eq"},
                        {"id": "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01", "version": "01.00.000", "unit": "m3 world eq"},
                    ],
                    "a": [[0.0, 0.0], [1.0, 0.0]],
                    "b": [[10.0, 0.0], [0.0, 0.0], [5.0, -5.0]],
                    "c": [
                        [1.0, 0.0, 0.0],
                        [0.0, 0.0, 0.0],
                        [0.0, 1.37e-3, 0.0],
                        [0.0, 0.0, 1.0],
                    ],
                    "y": [1.0, 0.0],
                },
            }
            prep_bytes = (json.dumps(prepared_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            (pkg / "models" / "A" / "prepared.json").write_bytes(prep_bytes)
            write_json(
                pkg / "models" / "A" / "result.json",
                {
                    "modelHash": "mh-zero-4axis",
                    "preparedArtifactSha256": sha(prep_bytes),
                    "completeLciaScores": True,
                    "x": [1.0, 1.0],
                    "g": [10.0, 0.0, 0.0],
                    "h": [10.0, 0.0, 0.0, 0.0],
                },
            )
            write_json(
                pkg / "models" / "A" / "calc_lcia.json",
                {
                    "count": 4,
                    "items": [
                        {"id": "6209b35f-9447-40b5-b68c-a1099e3674a0", "version": "01.00.000", "unit": "kg CO2e", "amount": 10.0},
                        {"id": "2299222a-bbd8-474f-9d4f-4dd1f18aea7c", "version": "01.00.000", "unit": "CTUh", "amount": 0.0},
                        {"id": "b2ad6494-c78d-11e6-9d9d-cec0c932ce01", "version": "01.00.000", "unit": "kg Sb eq", "amount": 0.0},
                        {"id": "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01", "version": "01.00.000", "unit": "m3 world eq", "amount": 0.0},
                    ],
                },
            )
            write_json(
                pkg / "manifest.json",
                {
                    "schema": "lca-delivery-pkg/1",
                    "company": "零值诊断试件",
                    "version": "v1",
                    "release_sha256": "a" * 64,
                    "products": [{"id": "A", "name": "产品 A"}],
                    "models": [{"case": "mA", "product": "A", "directory": "models/A"}],
                },
            )

            intake = intake_directory(pkg, study="zero-diag-v1", base=base)
            self.assertEqual(intake["source_schema"], "lca-delivery-pkg/1")
            self.assertEqual(intake["source_release_sha256"], "a" * 64)

            baseline = run_baseline(StudyStore("zero-diag-v1", base=base))
            mA = baseline["models"]["mA"]
            panels = mA["panels"]
            self.assertIsNone(panels["6209b35f-9447-40b5-b68c-a1099e3674a0"]["zero_reason"])
            self.assertEqual(panels["2299222a-bbd8-474f-9d4f-4dd1f18aea7c"]["zero_reason"], "no_factor")
            self.assertEqual(panels["2299222a-bbd8-474f-9d4f-4dd1f18aea7c"]["cf_nonzero"], 0)
            self.assertEqual(panels["b2ad6494-c78d-11e6-9d9d-cec0c932ce01"]["zero_reason"], "no_active_inventory")
            self.assertEqual(panels["b2ad6494-c78d-11e6-9d9d-cec0c932ce01"]["cf_nonzero"], 1)
            self.assertEqual(panels["b2ad6494-c78d-11e6-9d9d-cec0c932ce01"]["active_cf"], 0)
            self.assertEqual(panels["b2ad66ce-c78d-11e6-9d9d-cec0c932ce01"]["zero_reason"], "cancellation")
            self.assertEqual(mA["graph_summary"]["zero_cf_axes"], ["2299222a-bbd8-474f-9d4f-4dd1f18aea7c"])

            # Within-process elementary-flow cancellation & same-PID multi-instance cancellation
            pkg_wc = root / "pkg-within-cancel"
            (pkg_wc / "models" / "B").mkdir(parents=True)
            prep_wc = {
                "modelHash": "mh-wc",
                "model": {
                    "reference": {"instanceId": "i1", "exchangeId": "1"},
                    "instances": [
                        {
                            "id": "i1",
                            "process": {"id": "same-pid", "version": "01.00.000"},
                            "exchanges": [
                                {"id": "1", "flow": {"id": "prod-b", "version": "01.00.000"}, "direction": "Output", "amount": 1.0, "unit": "kg"},
                                {"id": "2", "flow": {"id": "mid-b", "version": "01.00.000"}, "direction": "Input", "amount": 1.0, "unit": "kg"},
                            ],
                        },
                        {
                            "id": "i2",
                            "process": {"id": "same-pid", "version": "01.00.000"},
                            "exchanges": [
                                {"id": "1", "flow": {"id": "mid-b", "version": "01.00.000"}, "direction": "Output", "amount": 1.0, "unit": "kg"},
                            ],
                        },
                    ],
                    "connections": [
                        {"supplier": {"instanceId": "i2", "exchangeId": "1"}, "consumer": {"instanceId": "i1", "exchangeId": "2"}}
                    ],
                    "cutoffs": [],
                },
                "numeric": {
                    "reference": {"flow": {"id": "prod-b", "version": "01.00.000"}, "unit": "kg"},
                    "views": [
                        {"port": {"instanceId": "i1", "exchangeId": "1"}},
                        {"port": {"instanceId": "i2", "exchangeId": "1"}},
                    ],
                    "inventoryAxes": ["co2-bio-in", "co2-bio-out", "shared-water"],
                    "methodAxes": [
                        {"id": "706261af-a357-4cc0-a50a-f3033fcbd556", "version": "01.00.000", "unit": "kg CO2e"},
                        {"id": "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01", "version": "01.00.000", "unit": "m3 world eq"},
                    ],
                    "a": [[0.0, 0.0], [1.0, 0.0]],
                    # Axis 0: within-process cancellation on i1 (+4.0 * 1.0 + 4.0 * -1.0 = 0)
                    # Axis 1: same-PID multi-instance cancellation (i1: +3.0, i2: -3.0 on shared-water -> g=0)
                    "b": [[4.0, 0.0], [4.0, 0.0], [3.0, -3.0]],
                    "c": [[1.0, -1.0, 0.0], [0.0, 0.0, 1.0]],
                    "y": [1.0, 0.0],
                },
            }
            prep_wc_bytes = (json.dumps(prep_wc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            (pkg_wc / "models" / "B" / "prepared.json").write_bytes(prep_wc_bytes)
            write_json(
                pkg_wc / "models" / "B" / "result.json",
                {
                    "modelHash": "mh-wc",
                    "preparedArtifactSha256": sha(prep_wc_bytes),
                    "completeLciaScores": True,
                    "x": [1.0, 1.0],
                    "g": [4.0, 4.0, 0.0],
                    "h": [0.0, 0.0],
                },
            )
            write_json(
                pkg_wc / "models" / "B" / "calc_lcia.json",
                {
                    "count": 2,
                    "items": [
                        {"id": "706261af-a357-4cc0-a50a-f3033fcbd556", "version": "01.00.000", "unit": "kg CO2e", "amount": 0.0},
                        {"id": "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01", "version": "01.00.000", "unit": "m3 world eq", "amount": 0.0},
                    ],
                },
            )
            write_json(
                pkg_wc / "manifest.json",
                {
                    "schema": "lca-delivery-pkg/1",
                    "company": "进程内抵消试件",
                    "version": "v1",
                    "products": [{"id": "B", "name": "产品 B"}],
                    "models": [{"case": "mB", "product": "B", "directory": "models/B"}],
                },
            )
            intake_directory(pkg_wc, study="within-cancel-v1", base=base)
            b_wc = run_baseline(StudyStore("within-cancel-v1", base=base))
            self.assertEqual(b_wc["models"]["mB"]["panels"]["706261af-a357-4cc0-a50a-f3033fcbd556"]["zero_reason"], "cancellation")
            self.assertEqual(b_wc["models"]["mB"]["panels"]["b2ad66ce-c78d-11e6-9d9d-cec0c932ce01"]["zero_reason"], "cancellation")

    def test_yaml_inputs_admitted_and_redacted_in_anonymous_view(self):
        """YAML evidence files in lca-delivery-pkg/1 flow through intake -> L2 report -> anonymized L3 view."""
        from evaluation.benchmark.views import assemble_method_view
        from evaluation.reporting.build import render_report

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            company = "星辰材料股份有限公司"
            pkg = root / "yaml-pkg"
            (pkg / "models" / "A" / "output").mkdir(parents=True)
            inputs_dir = pkg / "evidence" / "runs" / "main" / "work" / "inputs"
            (inputs_dir / "evidence").mkdir(parents=True)

            prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5)
            (pkg / "models" / "A" / "output" / "prepared.json").write_bytes(prep_b)
            write_json(pkg / "models" / "A" / "output" / "result.json", res_obj)
            write_json(pkg / "models" / "A" / "calc_lcia.json", lcia_obj)

            ctx_yaml = f"enterprise: {company}\nboundary: cradle-to-gate\nunit: item\n"
            idx_yaml = f"sources:\n  - id: ev-1\n    owner: {company}\n    file: catalog.csv\n"
            (inputs_dir / "enterprise-context.yaml").write_text(ctx_yaml, encoding="utf-8")
            (inputs_dir / "evidence" / "shared-evidence-index.yaml").write_text(idx_yaml, encoding="utf-8")
            (inputs_dir / "catalog.csv").write_text("product,unit\nA,item\n", encoding="utf-8")

            write_json(
                pkg / "manifest.json",
                {
                    "schema": "lca-delivery-pkg/1",
                    "company": company,
                    "version": "v1",
                    "boundary": "cradle-to-gate",
                    "products": [{"id": "A", "name": "产品 A"}],
                    "models": [{"case": "mA", "product": "A", "directory": "models/A"}],
                },
            )

            base = root / "studies"
            intake = intake_directory(pkg, study="yaml-study-v1", base=base)
            by_src = {doc["source_path"]: doc for doc in intake["documents"].values()}
            ctx_rel = "evidence/runs/main/work/inputs/enterprise-context.yaml"
            idx_rel = "evidence/runs/main/work/inputs/evidence/shared-evidence-index.yaml"
            cat_rel = "evidence/runs/main/work/inputs/catalog.csv"
            for rel in (ctx_rel, idx_rel, cat_rel):
                self.assertIn(rel, by_src, f"missing admitted doc: {rel}")
            self.assertEqual(intake["deferred"], [])

            store = StudyStore("yaml-study-v1", base=base)
            run_baseline(store)
            rep_dir = root / "report_yaml_study_v1"
            render_report(
                store,
                evaluation={
                    "schema": "lca-eval/7",
                    "facts": [
                        {
                            "id": "f-yaml-context",
                            "object": "enterprise",
                            "products": ["A"],
                            "fact_type": "metered",
                            "evidence_level_claimed": "E1",
                            "root_cause": "unspecified",
                            "summary": "Enterprise context and shared evidence index in YAML format",
                            "refs": [
                                f"{by_src[ctx_rel]['alias']}#L1",
                                f"{by_src[idx_rel]['alias']}#L1",
                            ],
                        }
                    ],
                },
                out_dir=rep_dir,
            )

            view_dir = root / "l3_view"
            map_path = root / "priv" / "mapping.json"
            assemble_method_view(
                rep_dir,
                commission={
                    "task_version": "yaml-e2e-v1",
                    "commission_objective": "核算产品 A 碳足迹",
                    "required_indicators": ["GWP100"],
                    "required_products": ["A"],
                },
                out_dir=view_dir,
                mapping_out_path=map_path,
            )

            ev_index = json.loads((view_dir / "evidence" / "evidence_index.json").read_text(encoding="utf-8"))
            yaml_items = [item for item in ev_index["items"] if item["rel"].endswith(".yaml")]
            self.assertEqual(len(yaml_items), 2)
            combined_yaml = ""
            for item in yaml_items:
                self.assertTrue(item["rel"].startswith("evidence/sources/"))
                self.assertEqual(item["clean_mode"], "text_anonymized")
                text = (view_dir / item["rel"]).read_text(encoding="utf-8")
                self.assertNotIn(company, text)
                combined_yaml += "\n" + text
            self.assertIn("boundary: cradle-to-gate", combined_yaml)
            self.assertIn("file: catalog.csv", combined_yaml)

    def test_storage_cow_clone_venv_exclusion_dedup_and_compact_packet(self):
        """Storage hardening: intake_directory skips Python venvs, deduplicates byte-identical evidence,
        uses non-symlink CoW clone_or_copy_file with 0600 perms, and writes compact history/packet.json."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg-storage"
            (pkg / "docs").mkdir(parents=True)
            (pkg / "subdocs").mkdir(parents=True)
            (pkg / "venv" / "lib").mkdir(parents=True)
            (pkg / "custom_env").mkdir(parents=True)
            (pkg / "history").mkdir(parents=True)

            # Virtualenv dirs (both named venv/ and custom dir with pyvenv.cfg) MUST be skipped completely
            (pkg / "venv" / "lib" / "junk.json").write_text('{"junk": true}\n', encoding="utf-8")
            (pkg / "custom_env" / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
            (pkg / "custom_env" / "junk2.txt").write_text("ignore me\n", encoding="utf-8")

            # Byte-identical evidence files under two paths deduplicate into 1 archived file with duplicate_paths
            payload = "指标,数值\n电耗,123.45\n"
            (pkg / "docs" / "shared.csv").write_text(payload, encoding="utf-8")
            (pkg / "subdocs" / "shared_copy.csv").write_text(payload, encoding="utf-8")
            (pkg / "history" / "events.jsonl").write_text(
                json.dumps({"at": "2026-01-01T00:00:00Z", "kind": "note", "text": "check compact packet"}) + "\n",
                encoding="utf-8",
            )
            write_json(pkg / "manifest.json", dict(company="存贮测试", version="v1", products=[dict(id="A", name="A")]))

            intake = intake_directory(pkg, study="storage-v1", base=root / "studies")
            docs = intake["documents"]
            self.assertEqual(len(docs), 1)
            only_doc = next(iter(docs.values()))
            self.assertEqual(only_doc["duplicate_paths"], ["subdocs/shared_copy.csv"])
            # Neither venv junk file enters documents or deferred
            all_paths = [only_doc["source_path"], *only_doc["duplicate_paths"], *(d["path"] for d in intake["deferred"])]
            self.assertFalse(any("venv" in p or "custom_env" in p for p in all_paths))

            store = StudyStore("storage-v1", base=root / "studies")
            ev_path = store.evidence_dir / only_doc["file"]
            self.assertTrue(ev_path.is_file() and not ev_path.is_symlink())
            self.assertEqual(stat.S_IMODE(ev_path.stat().st_mode), 0o600)
            pkt_raw = (store.history_dir / "packet.json").read_text(encoding="utf-8")
            self.assertEqual(len(pkt_raw.splitlines()), 1)  # compact single-line JSON
            self.assertEqual(json.loads(pkt_raw)["schema"], "lca-visible/3")


if __name__ == "__main__":
    unittest.main()
