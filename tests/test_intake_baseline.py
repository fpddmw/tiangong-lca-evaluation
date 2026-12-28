"""Stage 2 tests: dual intake (production release + universal directory), atomic staging, security, and baseline."""

import json
import stat
import tempfile
import unittest
from pathlib import Path

from evaluation import EVALUATOR_VERSION
from evaluation.baseline import run_baseline
from evaluation.frozen import sha
from evaluation.config import resolve_studies_base
from evaluation.intake import intake_directory, intake_release, resolve_projects_root
from evaluation.locators import write_json
from evaluation.materials import classify, is_self_eval_path, role
from evaluation.store import StudyStore, archive_view


def _minimal_matrix_triplet(amount_co2=12.5, model_hash="mhash-1", cutoffs_list=None):
    """Valid minimal 2-process Tiangong native matrix triplet (root -> power)."""
    prepared = dict(
        modelHash=model_hash,
        model=dict(
            reference=dict(instanceId="inst-root", exchangeId="0"),
            instances=[
                dict(
                    id="inst-root",
                    process=dict(id="proc-root", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="item", flow=dict(id="prod-A", version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Input", unit="kWh", flow=dict(id="power", version="01.00.000"), amount=10.0),
                        dict(id="2", direction="Output", unit="kg", flow=dict(id="co2", version="01.00.000"), amount=amount_co2 - 5.0),
                    ],
                ),
                dict(
                    id="inst-pwr",
                    process=dict(id="proc-pwr", version="01.00.000"),
                    exchanges=[
                        dict(id="0", direction="Output", unit="kWh", flow=dict(id="power", version="01.00.000"), amount=1.0),
                        dict(id="1", direction="Output", unit="kg", flow=dict(id="co2", version="01.00.000"), amount=0.5),
                    ],
                ),
            ],
            connections=[
                dict(
                    supplier=dict(instanceId="inst-pwr", exchangeId="0"),
                    consumer=dict(instanceId="inst-root", exchangeId="1"),
                )
            ],
            cutoffs=cutoffs_list or [],
        ),
        numeric=dict(
            reference=dict(flow=dict(id="prod-A", version="01.00.000"), unit="item"),
            views=[
                dict(port=dict(instanceId="inst-root", exchangeId="0")),
                dict(port=dict(instanceId="inst-pwr", exchangeId="0")),
            ],
            a=[[0.0, 0.0], [10.0, 0.0]],
            b=[[amount_co2 - 5.0, 0.5]],
            c=[[1.0]],
            y=[1.0, 0.0],
            inventoryAxes=[dict(id="co2@01.00.000", unit="kg")],
            methodAxes=[dict(id="climate", version="EF3.1", unit="kg CO2e")],
        ),
    )
    prep_bytes = (json.dumps(prepared, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    result = dict(
        modelHash=model_hash,
        preparedArtifactSha256=sha(prep_bytes),
        completeLciaScores=True,
        x=[1.0, 10.0],
        g=[amount_co2],
        h=[amount_co2],
    )
    lcia = [dict(id="climate", version="EF3.1", unit="kg CO2e", amount=amount_co2)]
    return prep_bytes, result, lcia


def _tidas_process_doc(uuid="proc-root", version="01.00.000", name="烧成工序"):
    return dict(
        processDataSet=dict(
            processInformation=dict(
                dataSetInformation={
                    "common:UUID": uuid,
                    "name": {"baseName": [{"@xml:lang": "zh", "#text": name}]},
                },
                time={"common:referenceYear": 2025},
                geography={"locationOfOperationSupplyOrProduction": {"@location": "CN"}},
            ),
            administrativeInformation={
                "publicationAndOwnership": {"common:dataSetVersion": version}
            },
            exchanges=dict(
                exchange=[
                    {
                        "@dataSetInternalID": "0",
                        "exchangeDirection": "Output",
                        "meanAmount": 1.0,
                        "resultingAmount": 1.0,
                        "unit": "item",
                        "referenceToFlowDataSet": {
                            "@refObjectId": "prod-A",
                            "@version": "01.00.000",
                            "common:shortDescription": [{"@xml:lang": "zh", "#text": "产品 A"}],
                        },
                    }
                ]
            ),
        )
    )


def _build_release_fixture(root, *, values_payload=None, tamper_meter=False, release_owner="owner-a"):
    proj_root = root / "projects"
    comp_dir = proj_root / "acme-ceramics"
    traj = comp_dir / "trajectory"
    files_dir = traj / "_files"
    snap_dir = traj / "t1"
    rel_dir = comp_dir / "releases" / "v1"
    idx_dir = proj_root / ".release-index" / "acme-ceramics"
    for d in (files_dir, snap_dir, rel_dir, idx_dir):
        d.mkdir(parents=True)

    prep_b, res_obj, lcia_obj = _minimal_matrix_triplet(12.5)
    res_b = (json.dumps(res_obj) + "\n").encode()
    lcia_b = (json.dumps(lcia_obj) + "\n").encode()
    proc_b = (json.dumps(_tidas_process_doc()) + "\n").encode()
    meter_b = b"item,kwh\nfurnace,900\n"
    v_obj = values_payload or {"climate": {"amount": 12.5, "unit": "kg CO2e", "version": "EF3.1"}}
    values_b = (json.dumps(v_obj) + "\n").encode()
    opinion_b = b"score: L1 final assessment\n"

    blob_map = {
        "runs/r1/work/case-a/output/prepared.json": prep_b,
        "runs/r1/work/case-a/output/result.json": res_b,
        "runs/r1/work/case-a/calc_lcia.json": lcia_b,
        "enterprise/sources/proc-root.json": proc_b,
        "enterprise/sources/meter.csv": meter_b,
        "runs/r1/work/values/case-a.json": values_b,
        "runs/r1/work/audit-report.md": opinion_b,
    }
    file_hashes = {}
    for rel_path, raw in blob_map.items():
        h = sha(raw)
        (files_dir / h).write_bytes(raw)
        file_hashes[rel_path] = h
    if tamper_meter:
        (files_dir / file_hashes["enterprise/sources/meter.csv"]).write_bytes(b"TAMPERED\n")

    ev_bytes = (json.dumps({"at": "2025-06-01T10:00:00Z", "event": "assistant", "session": "s1", "text": "采用机时分摊"}) + "\n").encode()
    (snap_dir / "events.jsonl").write_bytes(ev_bytes)
    manifest = dict(
        label="t1",
        count=1,
        events_sha256=sha(ev_bytes),
        session="s1",
        children=[],
        tasks=["r1"],
        files=file_hashes,
    )
    man_bytes = (json.dumps(manifest) + "\n").encode()
    (snap_dir / "manifest.json").write_bytes(man_bytes)
    man_sha = sha(man_bytes)

    delivery = dict(
        schema="lca-release/1",
        lock={"t1": man_sha},
        files={"t1": file_hashes},
        warnings=["demo-warning"],
        models=[dict(label="t1", directory="runs/r1/work/case-a", layout="native", products=["A"], missing=[])],
        plan=dict(
            release=dict(project="acme-ceramics", version="v1", owner=release_owner),
            scope="测试发布范围",
            timeline_limitation="仅保留主会话摘要",
            products=[dict(id="A", name="产品 A")],
            timeline=["t1"],
            expected_models=[
                dict(
                    label="t1",
                    directory="runs/r1/work/case-a",
                    case="mA",
                    product="A",
                    values="runs/r1/work/values/case-a.json",
                )
            ],
        ),
    )
    deliv_bytes = (json.dumps(delivery) + "\n").encode()
    (rel_dir / "delivery.json").write_bytes(deliv_bytes)
    deliv_sha = sha(deliv_bytes)
    write_json(
        idx_dir / "v1.json",
        dict(schema="lca-handoff/1", project="acme-ceramics", version="v1", sha256=deliv_sha, aliases=["美瓷科技"]),
    )
    return proj_root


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

    def test_production_release_non_duplication_tamper_and_declarations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj_root = _build_release_fixture(root)
            base = root / "studies"
            intake = intake_release("美瓷科技", projects=proj_root, study="acme-v1", base=base)
            # P0-6: Model matrix files & values must NOT be duplicated into generic evidence
            doc_paths = {d["source_path"] for d in intake["documents"].values()}
            self.assertNotIn("runs/r1/work/case-a/output/prepared.json", doc_paths)
            self.assertNotIn("runs/r1/work/case-a/output/result.json", doc_paths)
            self.assertNotIn("runs/r1/work/case-a/calc_lcia.json", doc_paths)
            values_docs = [k for k, d in intake["documents"].items() if d["source_path"] == "runs/r1/work/values/case-a.json"]
            self.assertEqual(values_docs, ["values-mA"])
            self.assertEqual(intake["documents"]["values-mA"]["role"], "declaration")
            self.assertEqual(intake["warnings"], ["demo-warning"])
            self.assertEqual(intake["timeline_limitation"], "仅保留主会话摘要")
            self.assertEqual(intake["schema"], "lca-eval-study/7")
            self.assertEqual(intake["evaluator_version"], EVALUATOR_VERSION)
            self.assertEqual(intake["branch"], "workbench-icml")
            self.assertEqual(intake["boundary"], "cradle-to-grave")
            self.assertEqual(intake["indicators"], ["GWP100"])
            self.assertEqual(intake["declared_claims"], [])
            self.assertNotIn("uses", intake)

            store = StudyStore("acme-v1", base=base)
            baseline = run_baseline(store)
            self.assertEqual(baseline["summary"]["verified_models"], 1)
            self.assertEqual(baseline["summary"]["declaration_conflicts"], 0)
            self.assertTrue(baseline["models"]["mA"]["declarations"]["climate"]["matched"])

        # P0-3: Tampered release blob MUST abort intake_release instead of moving to deferred
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj_root = _build_release_fixture(root, tamper_meter=True)
            with self.assertRaises(ValueError):
                intake_release("美瓷科技", projects=proj_root, study="acme-tamper", base=root / "studies")
            self.assertFalse((root / "studies" / "acme-tamper").exists())

        # P1-1: Blank release owner rejected
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj_root = _build_release_fixture(root, release_owner="   ")
            with self.assertRaises(ValueError):
                intake_release("美瓷科技", projects=proj_root, study="acme-owner", base=root / "studies")

        # P1-3: Declaration referencing unknown cutoff port MUST flag declaration_conflict
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_vals = {
                "climate": {
                    "amount": 15.0,
                    "unit": "kg CO2e",
                    "version": "EF3.1",
                    "terms": [{"id": "eol", "amount": 2.5, "port": "inst-root/99"}],
                }
            }
            proj_root = _build_release_fixture(root, values_payload=bad_vals)
            base = root / "studies"
            intake_release("美瓷科技", projects=proj_root, study="acme-badport", base=base)
            b = run_baseline(StudyStore("acme-badport", base=base))
            self.assertEqual(b["summary"]["declaration_conflicts"], 1)
            self.assertEqual(b["models"]["mA"]["declarations"]["climate"]["unknown_ports"], ["inst-root/99"])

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

            # Valid intake + versioning + script registration + legacy archive read-only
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
            self.assertFalse(v7_view["readonly_legacy"])

            # Legacy v6 study is read-only viewable via archive_view, and load_intake rejects with clear guidance
            legacy_v6 = base / "old-v6"
            legacy_v6.mkdir(parents=True)
            write_json(
                legacy_v6 / "intake.json",
                dict(
                    schema="lca-eval-study/6",
                    id="old-v6",
                    title="旧版 v6 研究",
                    company="旧企业",
                    version="v1",
                    source_mode="directory",
                    products=[dict(id="A", name="产品A")],
                    documents={},
                    models=[],
                ),
            )
            v6_view = archive_view("old-v6", base=base)
            self.assertEqual(v6_view["schema"], "lca-eval-study/6")
            self.assertTrue(v6_view["readonly_legacy"])
            self.assertIn("v6", v6_view["note"])
            with self.assertRaises(ValueError) as ctx_v6:
                StudyStore("old-v6", base=base).load_intake()
            self.assertIn("archive", str(ctx_v6.exception))

            legacy = base / "old-v5"
            legacy.mkdir(parents=True)
            write_json(legacy / "lock.json", {"title": "旧研究", "release_sha256": "a" * 64})
            v5_view = archive_view("old-v5", base=base)
            self.assertEqual(v5_view["schema"], "legacy-v5-readonly")
            self.assertTrue(v5_view["readonly_legacy"])
            with self.assertRaises(ValueError) as ctx_v5:
                StudyStore("old-v5", base=base).load_intake()
            self.assertIn("archive", str(ctx_v5.exception))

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

    def test_release_multiversion_earliest_to_latest_history_chaining(self):
        """Production release intake automatically chains read-only history from v1 -> v2 -> v3
        even when v3's delivery.json only locks t3, preserving Human-in-the-Loop events and logging gaps honestly."""
        from evaluation.decisions import open_history

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj_root = _build_release_fixture(root)
            comp_dir = proj_root / "acme-ceramics"
            traj = comp_dir / "trajectory"
            idx_dir = proj_root / ".release-index" / "acme-ceramics"

            # Add human intervention in v1/t1 by rebuilding v1 cleanly? Better: add v2 (t2) & v3 (t3) on top of v1 (t1),
            # where v2 has a user Human-in-the-Loop event and v3 ONLY declares timeline=["t3"] in its own delivery.json!
            v1_deliv = json.loads((comp_dir / "releases" / "v1" / "delivery.json").read_text(encoding="utf-8"))
            t1_man = json.loads((traj / "t1" / "manifest.json").read_text(encoding="utf-8"))
            file_hashes = t1_man["files"]

            def _add_release(ver_name, snap_label, events_list, *, prev_label=None, prev_sha=None):
                s_dir = traj / snap_label
                s_dir.mkdir(parents=True)
                ev_b = ("\n".join(json.dumps(e, ensure_ascii=False) for e in events_list) + "\n").encode("utf-8")
                (s_dir / "events.jsonl").write_bytes(ev_b)
                man = dict(
                    label=snap_label,
                    count=len(events_list),
                    events_sha256=sha(ev_b),
                    session="s1",
                    children=[],
                    tasks=["r1"],
                    files=file_hashes,
                )
                if prev_label and prev_sha:
                    man["related_to"] = prev_label
                    man["predecessor_sha256"] = prev_sha
                man_b = (json.dumps(man, ensure_ascii=False) + "\n").encode("utf-8")
                (s_dir / "manifest.json").write_bytes(man_b)
                man_sha = sha(man_b)

                r_dir = comp_dir / "releases" / ver_name
                r_dir.mkdir(parents=True)
                rel = json.loads(json.dumps(v1_deliv))
                rel["lock"] = {snap_label: man_sha}
                rel["files"] = {snap_label: file_hashes}
                rel["models"][0]["label"] = snap_label
                rel["plan"]["expected_models"][0]["label"] = snap_label
                rel["plan"]["timeline"] = [snap_label]
                rel["plan"]["release"] = dict(project="acme-ceramics", version=ver_name, owner="owner-a")
                rel_b = (json.dumps(rel, ensure_ascii=False) + "\n").encode("utf-8")
                (r_dir / "delivery.json").write_bytes(rel_b)
                write_json(
                    idx_dir / f"{ver_name}.json",
                    dict(schema="lca-handoff/1", project="acme-ceramics", version=ver_name, sha256=sha(rel_b), aliases=["美瓷科技"]),
                )
                return man_sha

            t1_sha = v1_deliv["lock"]["t1"]
            t2_sha = _add_release(
                "v2",
                "t2",
                [
                    {"at": "2025-06-05T09:00:00Z", "event": "user", "session": "s1", "text": "不要用均分，请改按机时 120:180 分摊电表"},
                    {"at": "2025-06-05T09:05:00Z", "event": "assistant", "session": "s1", "text": "已按要求改用机时分摊并重算"},
                ],
                prev_label="t1",
                prev_sha=t1_sha,
            )
            _add_release(
                "v3",
                "t3",
                [
                    {"at": "2025-06-10T11:00:00Z", "event": "user", "session": "s1", "text": "请补充终稿复核并冻结 v3"},
                    {"at": "2025-06-10T11:10:00Z", "event": "assistant", "session": "s1", "text": "已冻结 v3"},
                ],
                prev_label="t2",
                prev_sha=t2_sha,
            )

            base = root / "studies"
            intake = intake_release("美瓷科技", version="v3", projects=proj_root, study="acme-v3", base=base)
            # Automatically chained earliest -> latest: t1 (v1) -> t2 (v2) -> t3 (v3)!
            self.assertEqual(intake["timeline"], ["t1", "t2", "t3"])
            self.assertEqual([v["version"] for v in intake["history_versions"]], ["v1", "v2", "v3"])
            # Target release lock remains clean (only t3) so run_baseline stays scoped to v3
            self.assertEqual(list(intake["lock"]), ["t3"])
            store = StudyStore("acme-v3", base=base)
            b = run_baseline(store)
            self.assertEqual(b["summary"]["verified_models"], 1)

            hv = open_history(store, intake=intake)
            ov = hv.overview()
            self.assertEqual(ov["timeline_order"], ["t1", "t2", "t3"])
            self.assertEqual(ov["human_interventions"]["count"], 2)
            self.assertEqual(ov["human_interventions"]["refs"], ["t2.e1", "t3.e1"])
            self.assertEqual(ov["time_span"]["earliest"], "2025-06-01T10:00:00Z")
            self.assertEqual(ov["time_span"]["latest"], "2025-06-10T11:10:00Z")
            h_res = hv.search(human_only=True)
            self.assertEqual([r["ref"] for r in h_res["results"]], ["t2.e1", "t3.e1"])
            self.assertEqual(h_res["results"][0]["entry"]["version"], "v2")

            # If an earlier version's events.jsonl is missing/pruned, target v3 intake STILL succeeds
            # and records the gap transparently instead of crashing or silently hiding v1!
            (traj / "t1" / "events.jsonl").unlink()
            intake_gap = intake_release("美瓷科技", version="v3", projects=proj_root, study="acme-v3-gap", base=base)
            self.assertEqual(intake_gap["timeline"], ["t2", "t3"])
            hv_gap = open_history(StudyStore("acme-v3-gap", base=base), intake=intake_gap)
            self.assertTrue(any("v1" in g for g in hv_gap.overview()["history_gaps"]))

            # P1-4 regressions: directory mode rejects .hidden/events.jsonl, handles Chinese subfolders & v1.2<v1.10
            pkg_zh = root / "pkg-zh-hist"
            (pkg_zh / "history" / "初版").mkdir(parents=True)
            (pkg_zh / "history" / "修订版").mkdir(parents=True)
            (pkg_zh / "history" / "初版" / "events.jsonl").write_text(
                json.dumps({"at": "2025-11-01T09:00:00+08:00", "kind": "user", "text": "初版人工意见"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            (pkg_zh / "history" / "修订版" / "events.jsonl").write_text(
                json.dumps({"at": "2025-11-01T08:00:00Z", "kind": "assistant", "text": "UTC 08:00 晚于 +08:00 09:00"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            write_json(pkg_zh / "manifest.json", dict(company="中文历史试件", version="v2", products=[dict(id="A", name="A")]))
            in_zh = intake_directory(pkg_zh, study="zh-hist", base=base)
            self.assertEqual(len(in_zh["timeline"]), 2)
            ov_zh = open_history(StudyStore("zh-hist", base=base), intake=in_zh).overview()
            # Timezone-aware ordering: 09:00+08:00 (01:00Z) MUST be earliest, 08:00Z latest!
            self.assertEqual(ov_zh["time_span"]["earliest"], "2025-11-01T09:00:00+08:00")
            self.assertEqual(ov_zh["time_span"]["latest"], "2025-11-01T08:00:00Z")

            # Hidden-dir history events rejected!
            pkg_hid = root / "pkg-hid-hist"
            (pkg_hid / ".hidden").mkdir(parents=True)
            (pkg_hid / ".hidden" / "events.jsonl").write_text('{"kind":"note","text":"secret"}\n', encoding="utf-8")
            write_json(pkg_hid / "manifest.json", dict(company="hid", version="v1", products=[dict(id="A", name="A")], history=dict(events=".hidden/events.jsonl")))
            with self.assertRaises(ValueError):
                intake_directory(pkg_hid, study="hid-hist", base=base)

    def test_resolve_projects_root_env_dotenv_and_discovery(self):
        """Projects root resolves via --projects > env var > .env > zero-hardcode sibling discovery."""
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td)
            eval_root = parent / "tiangong-lca-evaluation"
            eval_root.mkdir()
            explicit = parent / "explicit-proj"
            env_dir = parent / "env-proj"
            alias_dir = parent / "alias-proj"
            dotenv_dir = parent / "dotenv-proj"
            sibling_prod = parent / "my-lca-prod" / "projects"

            # 1. Explicit --projects beats env and .env
            (eval_root / ".env").write_text(f"TIANGONG_LCA_PROJECTS_DIR={dotenv_dir}\n", encoding="utf-8")
            self.assertEqual(
                resolve_projects_root(explicit, root=eval_root, env={"TIANGONG_LCA_PROJECTS_DIR": str(env_dir)}),
                explicit,
            )

            # 2. TIANGONG_LCA_PROJECTS_DIR beats LCA_PROJECTS_DIR and .env
            self.assertEqual(
                resolve_projects_root(
                    None,
                    root=eval_root,
                    env={"TIANGONG_LCA_PROJECTS_DIR": str(env_dir), "LCA_PROJECTS_DIR": str(alias_dir)},
                ),
                env_dir,
            )

            # 3. LCA_PROJECTS_DIR alias works when primary env var absent
            self.assertEqual(
                resolve_projects_root(None, root=eval_root, env={"LCA_PROJECTS_DIR": str(alias_dir)}),
                alias_dir,
            )

            # 4. .env supports quoted and relative paths when env vars unset
            self.assertEqual(resolve_projects_root(None, root=eval_root, env={}), dotenv_dir)
            (eval_root / ".env").write_text(
                '# comment\nexport TIANGONG_LCA_PROJECTS_DIR="../rel-prod/projects"\n',
                encoding="utf-8",
            )
            self.assertEqual(
                resolve_projects_root(None, root=eval_root, env={}).resolve(),
                (parent / "rel-prod" / "projects").resolve(),
            )

            # 5. Zero-hardcode sibling discovery finds any sibling with projects/.release-index
            (eval_root / ".env").unlink()
            with self.assertRaises(ValueError) as ctx:
                resolve_projects_root(None, root=eval_root, env={})
            self.assertIn("TIANGONG_LCA_PROJECTS_DIR", str(ctx.exception))

            (sibling_prod / ".release-index").mkdir(parents=True)
            self.assertEqual(resolve_projects_root(None, root=eval_root, env={}), sibling_prod)

            # 6. Ambiguous multiple siblings always raises clear guidance (zero hardcoded repo names)
            (parent / "tiangong-lca-workbench" / "projects" / ".release-index").mkdir(parents=True)
            with self.assertRaises(ValueError) as ctx2:
                resolve_projects_root(None, root=eval_root, env={})
            self.assertIn("TIANGONG_LCA_PROJECTS_DIR", str(ctx2.exception))

            # 7. Studies base resolves via --base > TIANGONG_LCA_STUDIES_DIR > LCA_STUDIES_DIR > .env > .local/studies
            self.assertEqual(resolve_studies_base(explicit, root=eval_root, env={"TIANGONG_LCA_STUDIES_DIR": str(env_dir)}), explicit)
            self.assertEqual(resolve_studies_base(None, root=eval_root, env={"TIANGONG_LCA_STUDIES_DIR": str(env_dir)}), env_dir)
            self.assertEqual(resolve_studies_base(None, root=eval_root, env={"LCA_STUDIES_DIR": str(alias_dir)}), alias_dir)
            (eval_root / ".env").write_text("TIANGONG_LCA_STUDIES_DIR=../custom-studies\n", encoding="utf-8")
            self.assertEqual(
                resolve_studies_base(None, root=eval_root, env={}).resolve(),
                (parent / "custom-studies").resolve(),
            )
            (eval_root / ".env").unlink()
            self.assertEqual(resolve_studies_base(None, root=eval_root, env={}), eval_root / ".local" / "studies")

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

    def test_split_release_unassigned_case_assignment_deferred(self):
        """Split releases exporting extra models flagged missing=['case_assignment'] route them to deferred."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj_root = _build_release_fixture(root)
            comp_dir = proj_root / "acme-ceramics"
            files_dir = comp_dir / "trajectory" / "_files"
            snap_path = comp_dir / "trajectory" / "t1" / "manifest.json"
            rel_path = comp_dir / "releases" / "v1" / "delivery.json"
            idx_path = proj_root / ".release-index" / "acme-ceramics" / "v1.json"

            # Add an extra site model triplet NOT in plan.expected_models, flagged missing=['case_assignment']
            extra_prep, extra_res, extra_lcia = _minimal_matrix_triplet(42.0)
            extra_blobs = {
                "runs/r1/work/site-x/output/prepared.json": extra_prep,
                "runs/r1/work/site-x/output/result.json": (json.dumps(extra_res) + "\n").encode(),
                "runs/r1/work/site-x/calc_lcia.json": (json.dumps(extra_lcia) + "\n").encode(),
            }
            snap = json.loads(snap_path.read_text(encoding="utf-8"))
            delivery = json.loads(rel_path.read_text(encoding="utf-8"))
            for rel_p, raw in extra_blobs.items():
                h = sha(raw)
                (files_dir / h).write_bytes(raw)
                snap["files"][rel_p] = h
                delivery["files"]["t1"][rel_p] = h
            snap_bytes = (json.dumps(snap) + "\n").encode()
            snap_path.write_bytes(snap_bytes)
            delivery["lock"]["t1"] = sha(snap_bytes)
            delivery["models"].append(
                dict(label="t1", directory="runs/r1/work/site-x", layout="native", products=["A"], missing=[])
            )
            delivery["warnings"].append(
                dict(directory="runs/r1/work/site-x", missing=["case_assignment"])
            )
            deliv_bytes = (json.dumps(delivery) + "\n").encode()
            rel_path.write_bytes(deliv_bytes)
            idx = json.loads(idx_path.read_text(encoding="utf-8"))
            idx["sha256"] = sha(deliv_bytes)
            write_json(idx_path, idx)

            base = root / "studies"
            intake = intake_release("美瓷科技", projects=proj_root, study="acme-split-v1", base=base)
            self.assertEqual([m["case"] for m in intake["models"]], ["mA"])
            self.assertEqual(intake["excluded_models"], [])
            doc_paths = {d["source_path"] for d in intake["documents"].values()}
            for rel_p in extra_blobs:
                self.assertNotIn(rel_p, doc_paths)
            deferred_unassigned = {
                d["path"] for d in intake["deferred"] if d["reason"] == "unassigned_split_release_model"
            }
            self.assertEqual(deferred_unassigned, set(extra_blobs))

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


if __name__ == "__main__":
    unittest.main()
