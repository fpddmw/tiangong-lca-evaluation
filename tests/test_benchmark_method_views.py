"""Acceptance tests A1–A5 & adversarial probes 01/13/14 for Layer 3 views & time isolation."""

import csv
import os
import re
import tempfile
import unittest
from pathlib import Path

from evaluation.benchmark.io import read_json, sha256_file, write_json
from evaluation.benchmark.views import (
    BLIND_DECISION_LOCK_SCHEMA,
    BLIND_DECISION_VIEW_SCHEMA,
    METHOD_VIEW_SCHEMA,
    PRIVILEGED_MAPPING_SCHEMA,
    assemble_method_view,
    audit_directory_for_identity_leaks,
    build_blind_decision_view,
    derive_redacted_view,
    lock_blind_decision_record,
    revoke_anonymized_view,
    supplement_method_view,
    verify_blind_decision_lock,
    verify_view_files_on_disk,
)
from examples.layer3_synthetic_inputs import (
    COMMISSION_V2,
    SYNTH_ALIASES,
    _build_synthetic_l2_report,
)


class Layer3MethodViewsAcceptanceTest(unittest.TestCase):
    def test_a1_l2_verified_intake_with_and_without_decisions_and_damaged_table_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-a1-") as td:
            root = Path(td)
            comm = {"task_version": "t-a1-v1", "commission_objective": "核算多产品单碳足迹", "required_indicators": ["GWP100"], "required_products": ["AL2O3-95", "ZTA-80", "SIC-HF"]}
            rep_with, _ = _build_synthetic_l2_report(root, study_id="s-with-dec", include_decisions=True)
            v_with, map_with = root / "view_with", root / "priv/map_with.json"
            man_with = assemble_method_view(rep_with, commission=comm, out_dir=v_with, mapping_out_path=map_with, identity_tokens=["TEAM_PHOENIX_SECRET"])
            self.assertEqual(man_with["schema"], METHOD_VIEW_SCHEMA)
            self.assertTrue(man_with["has_decisions"])
            for rel in ("l2/report.md", "l2/aspects.md", "l2/decisions.md", "l2/tables/aspects-standards.csv", "l2/tables/recomputation.csv", "l2/tables/gaps-backlog.csv", "l2/tables/facts-premises.csv", "l2/tables/declared-claims.csv", "l2/tables/decisions-effort.csv", "l2/remediation_backlog.json", "l2/evidence/record.json", "l2_overview.json"):
                self.assertTrue((v_with / rel).is_file(), f"missing {rel}")
            self.assertEqual(read_json(map_with)["schema"], PRIVILEGED_MAPPING_SCHEMA)

            rep_no, _ = _build_synthetic_l2_report(root, study_id="s-no-dec", include_decisions=False)
            v_no, map_no = root / "view_no", root / "priv/map_no.json"
            man_no = assemble_method_view(rep_no, commission=comm, out_dir=v_no, mapping_out_path=map_no, identity_tokens=["TEAM_PHOENIX_SECRET"])
            self.assertFalse(man_no["has_decisions"])
            self.assertIsNone(read_json(v_no / "l2/evidence/record.json")["decisions"])

            recomp = rep_with / "tables/recomputation.csv"
            os.chmod(recomp, 0o600); recomp.write_text("corrupted,header\n1,2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                assemble_method_view(rep_with, commission=comm, out_dir=root / "v_bad", mapping_out_path=root / "priv/m_bad.json")

    def test_anonymous_fixture_without_decision_or_history(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rep, _ = _build_synthetic_l2_report(root, include_decisions=False, include_history=False)
            v = root / "view"
            man = assemble_method_view(rep, commission=COMMISSION_V2, out_dir=v,
                                       mapping_out_path=root / "priv/map.json", identity_tokens=SYNTH_ALIASES)
            audit = read_json(v / "l2_overview.json")["l2_audit_status"]
            self.assertFalse(audit["has_decisions"] or audit["has_history"])
            for item in man["visible_files"]:
                self.assertNotRegex((v / item["rel"]).read_text(encoding="utf-8"),
                                    r"(?i)华衡|huaheng|acmesecret|team_phoenix|human-team|modeling_log|dc-kiln|2025-04-20")

    def test_a2_zero_identity_leak_preservation_binary_attachment_and_revocation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-a2-") as td:
            root, secret, comp = Path(td), "TEAM_PHOENIX_SECRET", "AcmeSecretCeramicsCo"
            rep_dir, _ = _build_synthetic_l2_report(root, company=comp, study_id="acme-secret-run", extra_identity_marker=secret)
            sub = root / f"sub_{secret}"; sub.mkdir()
            txt_att, pdf_att = sub / f"{secret}_notes.txt", sub / f"{secret}_invoice.pdf"
            txt_att.write_text(f"Note from {comp} ({secret}) https://docs.{secret}.local/p#id\n", encoding="utf-8")
            pdf_att.write_bytes(b"%PDF-1.4\n/Author (AcmeSecretCeramicsCo TEAM_PHOENIX_SECRET)\n")
            comm = {"task_version": "t-a2", f"note_{secret}": f"For {comp} {secret}", "required_indicators": ["GWP100"], "required_products": ["AL2O3-95", "ZTA-80", "SIC-HF"]}
            view_dir, map_path = root / "anon_view", root / "priv/mapping_secret.json"
            with self.assertRaises(ValueError):
                assemble_method_view(rep_dir, commission=comm, out_dir=view_dir, mapping_out_path=view_dir / "mapping.json", identity_tokens=[secret])

            man = assemble_method_view(rep_dir, commission=comm, out_dir=view_dir, mapping_out_path=map_path, identity_tokens=[secret, "华衡精陶制造有限公司", "华衡精陶", "华衡一厂"], extra_attachments=[
                {"src": txt_att, "label": f"{secret}_notes.txt"},
                {"src": pdf_att, "label": f"{secret}_invoice.pdf", "vetted_excerpt": f"900 kWh verified for {comp}", "masked_scope": "Header masked"},
            ])
            self.assertTrue(man["preservation_check"]["ok"])
            forbidden = ["华衡", secret.lower(), comp.lower(), "acme-secret-run", "mapping_secret.json", "%pdf-1.4"]
            for cur, dirs, files in os.walk(view_dir):
                for name in dirs + files:
                    self.assertFalse(any(tok in name.lower() for tok in forbidden))
                for fn in files:
                    txt = (Path(cur) / fn).read_bytes().decode("utf-8", errors="ignore").lower()
                    self.assertFalse(any(tok in txt for tok in forbidden), f"leak in {fn}")
            index = read_json(view_dir / "evidence/evidence_index.json")["items"]
            self.assertTrue(all(i["provenance"] == "source_document" for i in index))
            self.assertEqual({i["source_kind"] for i in index}, {"l2_packaged", "extra_attachment"})
            refs = read_json(view_dir / "l2_overview.json")["research_sources"]["decisions"]
            self.assertIn("dc-kiln-alloc", refs["refs_by_chain"])
            orig_rec, anon_rec = read_json(rep_dir / "evidence/record.json"), read_json(view_dir / "l2/evidence/record.json")
            self.assertEqual(orig_rec["baseline"]["models"]["mAL2O3"]["panels"]["climate"]["net"], anon_rec["baseline"]["models"]["mAL2O3"]["panels"]["climate"]["net"])
            self.assertEqual([c["id"] for c in orig_rec["audit"]["declared_claims"]], [c["id"] for c in anon_rec["audit"]["declared_claims"]])
            self.assertTrue(revoke_anonymized_view(view_dir, mapping_path=map_path, reason="leak_test", exposed_sessions=["sess-A"])["revoked"])
            self.assertTrue(read_json(map_path)["revoked"])

    def test_a3_blocks_scripts_self_eval_traversal_symlinks_and_never_executes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-a3-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, study_id="s-a3")
            comm = {"task_version": "t-a3", "required_indicators": ["GWP100"], "required_products": ["AL2O3-95"]}
            sentinel, evil_py = root / "pwned.txt", root / "deliverable_script.py"
            evil_py.write_text(f"open({str(sentinel)!r}, 'w').write('EXECUTED')\n", encoding="utf-8")
            se_file = root / "self_eval/draft.md"; se_file.parent.mkdir(); se_file.write_text("self eval\n", encoding="utf-8")
            legit, sym = root / "legit.txt", root / "sym.txt"; legit.write_text("ok\n", encoding="utf-8"); sym.symlink_to(legit)
            for tag, att in (("py", {"src": evil_py}), ("se", {"src": se_file, "label": "self_eval/draft.md"}), ("sym", {"src": sym})):
                with self.assertRaises(ValueError):
                    assemble_method_view(rep_dir, commission=comm, out_dir=root / f"v_{tag}", mapping_out_path=root / f"priv/m_{tag}.json", extra_attachments=[att])
            self.assertFalse(sentinel.exists())
            with self.assertRaises(ValueError):
                build_blind_decision_view(root / "bd_trav", case_id="c1", run_id="r1", decision_id="d1", neutral_question="q", mode="retrospective_snapshot", material_specs=[{"rel_dst": "../escape.json", "payload": {"x": 1}, "availability_class": "obtained_pre_cutoff"}])

    def test_a4_time_isolation_six_material_classes_and_lock_binding(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-a4-") as td:
            root, cutoff = Path(td), "2026-06-01T12:00:00Z"
            pre_obt, pre_pub, nested_fut = root / "obt.json", root / "pub.json", root / "nested.json"
            write_json(pre_obt, {"at": "2026-05-20T08:00:00Z", "value": 42})
            write_json(pre_pub, {"published_at": "2026-05-01T00:00:00Z"})
            write_json(nested_fut, {"wrap": [{"deep": {"recorded_at": "2026-06-02T00:00:00Z"}}]})
            v_ok = root / "bd_ok"
            man = build_blind_decision_view(v_ok, case_id="case_t", run_id="run_t", decision_id="dec_01", neutral_question="q", mode="strict_ex_ante", decision_cutoff=cutoff, material_specs=[
                {"rel_dst": "ev/obt.json", "src": pre_obt, "availability_class": "obtained_pre_cutoff", "available_at": "2026-05-20T08:00:00Z", "time_basis": "frozen_event_log_utc"},
                {"rel_dst": "ev/pub.json", "src": pre_pub, "availability_class": "public_unobtained_pre_cutoff", "available_at": "2026-05-01T00:00:00Z", "time_basis": "official_pub_date"},
            ])
            self.assertEqual((man["schema"], man["ex_ante_eligibility"]), (BLIND_DECISION_VIEW_SCHEMA, "strict_ex_ante_eligible"))
            for idx, bad in enumerate((
                {"rel_dst": "ev/post.json", "payload": {"v": 1}, "availability_class": "post_cutoff", "available_at": "2026-06-10T00:00:00Z", "time_basis": "pub"},
                {"rel_dst": "ev/unk.json", "payload": {"v": 1}, "availability_class": "unknown_time", "available_at": "2026-05-01T00:00:00Z", "time_basis": "unk"},
                {"rel_dst": "ev/mt.json", "payload": {"v": 1}, "availability_class": "obtained_pre_cutoff", "available_at": "2026-05-01T00:00:00Z", "time_basis": "file mtime"},
                {"rel_dst": "ev/lt.json", "payload": {"v": 1}, "availability_class": "obtained_pre_cutoff", "available_at": "2026-05-01T00:00:00Z", "time_basis": "latest"},
                {"rel_dst": "ev/nf.json", "src": nested_fut, "availability_class": "obtained_pre_cutoff", "available_at": "2026-05-20T08:00:00Z", "time_basis": "header"},
            )):
                with self.assertRaises(ValueError):
                    build_blind_decision_view(root / f"bd_bad_{idx}", case_id="case_t", run_id="run_t", decision_id="dec_01", neutral_question="q", mode="strict_ex_ante", decision_cutoff=cutoff, material_specs=[bad])
            v_retro = root / "bd_retro"
            self.assertEqual(build_blind_decision_view(v_retro, case_id="case_t", run_id="run_t", decision_id="dec_r", neutral_question="q", mode="retrospective_snapshot", material_specs=[{"rel_dst": "ev/f.json", "payload": {"v": 1}, "availability_class": "unknown_time"}])["ex_ante_eligibility"], "retrospective_only_not_ex_ante")
            bad_r = root / "bad_r.json"; write_json(bad_r, {"case_id": "case_t", "run_id": "run_t", "decision_id": "dec_r", "claimed_strict_ex_ante": True})
            with self.assertRaises(ValueError):
                lock_blind_decision_record(bad_r, view_manifest_path=v_retro / "view_manifest.json")

            rec_p = root / "bd_rec.json"
            write_json(rec_p, {"case_id": "case_t", "run_id": "run_t", "decision_id": "dec_01", "decision_cutoff": cutoff, "judgment": "sound", "rationale": "Pre-cutoff meter log supports split.", "refs": ["ev/obt.json"]})
            self.assertEqual(lock_blind_decision_record(rec_p, view_manifest_path=v_ok / "view_manifest.json")["schema"], BLIND_DECISION_LOCK_SCHEMA)
            lk_p = rec_p.with_name("blind_decision.lock.json")
            self.assertTrue(verify_blind_decision_lock(rec_p, lock_path=lk_p, expected_case_id="case_t", expected_run_id="run_t", expected_decision_id="dec_01", expected_cutoff=cutoff, view_manifest_path=v_ok / "view_manifest.json")["ok"])
            self.assertFalse(verify_blind_decision_lock(rec_p, lock_path=lk_p, expected_case_id="wrong", expected_run_id="run_t", expected_decision_id="dec_01", expected_cutoff=cutoff)["ok"])
            self.assertFalse(verify_blind_decision_lock(rec_p, lock_path=lk_p, expected_case_id="case_t", expected_run_id="run_t", expected_decision_id="dec_01", expected_cutoff="2026-06-02T00:00:00Z")["ok"])
            os.chmod(rec_p, 0o600); rec_p.write_text(rec_p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            self.assertFalse(verify_blind_decision_lock(rec_p, lock_path=lk_p, expected_case_id="case_t", expected_run_id="run_t", expected_decision_id="dec_01", expected_cutoff=cutoff)["ok"])

    def test_a5_controlled_supplemental_evidence_and_unauthorized_gap_preserved(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-a5-") as td:
            root = Path(td)
            rep_dir, study_dir = _build_synthetic_l2_report(root, company="AcmeSecretCeramicsCo", study_id="s-a5")
            view_dir, map_path = root / "view_a5", root / "priv/map_a5.json"
            assemble_method_view(rep_dir, commission={"task_version": "t-a5"}, out_dir=view_dir, mapping_out_path=map_path, identity_tokens=["TEAM_PHOENIX_SECRET"])
            res = supplement_method_view(view_dir, mapping_path=map_path, request_id="REQ-001", requests=[
                {"authorized": True, "study_dir": study_dir, "doc_alias": "unreferenced_equipment_log", "label": "equip_log"},
                {"authorized": False, "scope": "未授权供应商内部电费单"},
            ])
            self.assertEqual((res["view_revision"], res["added_evidence_ids"], res["unavailable_requests"][0]["reason"]), (2, ["EV-SUP-001"], "unauthorized"))
            sup_txt = (view_dir / "evidence/supplemental/EV-SUP-001.csv").read_text(encoding="utf-8")
            self.assertIn("80.0", sup_txt); self.assertNotIn("AcmeSecretCeramicsCo", sup_txt)
            old_manifest = (view_dir / "view_manifest.json").read_bytes()
            old_mapping = map_path.read_bytes()
            new = root / "new"
            supplement_method_view(view_dir, mapping_path=map_path, request_id="REQ-002",
                                   out_dir=new, mapping_out_path=root / "priv/new.json",
                                   requests=[{"authorized": False, "scope": "不可见"}])
            self.assertEqual(old_manifest, (view_dir / "view_manifest.json").read_bytes())
            self.assertEqual(old_mapping, map_path.read_bytes())
            self.assertEqual(read_json(new / "view_manifest.json")["view_revision"], 3)
            self.assertEqual(read_json(new / "evidence/evidence_index.json")["items"][-1]["provenance"], "source_document")

    def test_uncited_documents_can_be_requested_by_anonymous_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = None
            for limit in (405, 510):
                root = Path(tmp) / str(limit)
                report, study = _build_synthetic_l2_report(root, equipment_limit=limit)
                view, mapping = root / "view", root / "mapping.json"
                assemble_method_view(report, commission=COMMISSION_V2, out_dir=view,
                                     mapping_out_path=mapping, identity_tokens=SYNTH_ALIASES)
                index = read_json(view / "evidence/evidence_index.json")
                audited = read_json(view / "l2/evidence/record.json")["audit"]
                comparison = next(c for c in audited["declared_claims"] if c["kind"] == "compare")
                self.assertEqual((comparison["relation"], comparison["unit"]), ("lower", "kg CO2e/件"))
                self.assertFalse(any("meter-bounds" in reason for reason in comparison["blockers"]))
                self.assertTrue(any("alloc-flip-point" in reason for reason in comparison["blockers"]))
                self.assertEqual(len(index["requestable"]), 1)
                key, metadata = next(iter(index["requestable"].items()))
                self.assertTrue(key.startswith("UNPACKAGED_"))
                self.assertEqual(metadata, {"label": "unreferenced_equipment_log", "role": "evidence"})
                self.assertNotIn("full_batch_load_bound", "".join(
                    p.read_text() for p in view.rglob("*") if p.is_file()
                ))
                # Same L2 findings and visible originals. The authorized equipment record changes the answer.
                visible = (read_json(view / "l2_overview.json")["l2_audited_findings"],
                           [(view / item["rel"]).read_bytes() for item in index["items"]])
                if first is None:
                    first = visible
                    first_study = study
                    doc = read_json(study / "intake.json")["documents"][metadata["label"]]
                    attachment = {"src": study / "evidence" / doc["file"]}
                    with self.assertRaisesRegex(ValueError, "not authorized"):
                        assemble_method_view(report, commission=COMMISSION_V2, out_dir=root / "refused",
                                             mapping_out_path=root / "refused.json", identity_tokens=SYNTH_ALIASES,
                                             extra_attachments=[dict(attachment, authorized=False)])
                    self.assertFalse((root / "refused").exists())
                    ready = root / "ready"
                    assemble_method_view(report, commission=COMMISSION_V2, out_dir=ready,
                                         mapping_out_path=root / "ready.json", identity_tokens=SYNTH_ALIASES,
                                         extra_attachments=[attachment])
                    upfront = read_json(ready / "evidence/evidence_index.json")
                    self.assertNotIn(key, upfront["requestable"])
                    self.assertEqual(upfront["items"][-1]["document_id"], key)
                self.assertEqual(first, visible)
                parent = sha256_file(view / "view_manifest.json")

                def supplement(tag, authorized, directory):
                    return supplement_method_view(
                        view, mapping_path=mapping, request_id=tag,
                        requests=[dict(authorized=authorized, doc_alias=key, study_dir=directory)],
                        out_dir=root / tag, mapping_out_path=root / f"{tag}.json",
                    )

                denied = supplement("denied", False, study)
                self.assertEqual(denied["unavailable_requests"][0]["reason"], "unauthorized")
                self.assertEqual(denied["unavailable_requests"][0]["scope_missing"], key)
                self.assertEqual(denied["added_evidence_ids"], [])
                if limit == 510:
                    mismatch = supplement("different-revision", True, first_study)
                    self.assertEqual(mismatch["added_evidence_ids"], [])
                    self.assertEqual(mismatch["unavailable_requests"][0]["reason"], "not_available")
                supplement("granted", True, study)
                updated = read_json(root / "granted/evidence/evidence_index.json")
                self.assertNotIn(key, updated["requestable"])
                item = updated["items"][-1]
                self.assertEqual(item["document_id"], key)
                with (root / "granted" / item["rel"]).open() as fp:
                    row = next(csv.DictReader(fp))
                self.assertNotIn("AcmeSecretCeramicsCo", row["site"])
                high = float(row["certified_high"])
                self.assertEqual(high, limit)
                self.assertEqual(-1.5 + 0.5 * (high / 36 - (900 - high) / 54) < 0, limit == 405)
                self.assertEqual(sha256_file(view / "view_manifest.json"), parent)

    def test_probe01_assemble_view_refuses_existing_nonempty_dir_and_existing_mapping(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p01-dir-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, study_id="s-p01")
            comm = {"task_version": "t-p01", "required_products": ["AL2O3-95"]}
            existing_dir = root / "existing_research_dir"; existing_dir.mkdir()
            sentinel = existing_dir / "existing.txt"; sentinel.write_text("precious research note\n", encoding="utf-8")
            for force_flag in (False, True):
                with self.assertRaises(ValueError):
                    assemble_method_view(rep_dir, commission=comm, out_dir=existing_dir, mapping_out_path=root / f"priv/map_{force_flag}.json", force=force_flag)
                self.assertEqual(sentinel.read_text(encoding="utf-8"), "precious research note\n")
            existing_map = root / "priv/existing_map.json"; existing_map.parent.mkdir(parents=True, exist_ok=True); existing_map.write_text('{"keep": true}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                assemble_method_view(rep_dir, commission=comm, out_dir=root / "fresh_view", mapping_out_path=existing_map, force=False)
            self.assertEqual(read_json(existing_map), {"keep": True}); self.assertFalse((root / "fresh_view").exists())
            with self.assertRaises(ValueError):
                assemble_method_view(rep_dir, commission=comm, out_dir=rep_dir.parent, mapping_out_path=root / "priv/map_parent.json")

    def test_probe01_short_and_composite_identity_tokens_redacted_while_units_preserved(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p01-red-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, study_id="s-p01-red")
            comm = {"task_version": "t-p01-red", "task": "M1 与 RP02；M1 生产，面积 10 m2，颗粒 PM1 / M10，对比 M2 与 M2_v1", "model": "M1", "note": "RP02_test", "required_products": ["AL2O3-95", "ZTA-80", "SIC-HF"]}
            view_dir, map_p = root / "view_red", root / "priv/map_red.json"
            assemble_method_view(rep_dir, commission=comm, out_dir=view_dir, mapping_out_path=map_p, identity_tokens=["M1", "M2", "RP02", "TEAM_PHOENIX_SECRET"])
            c_out = read_json(view_dir / "commission.json")
            self.assertIsNone(re.search(r"(?<![A-Za-z0-9])M1(?![A-Za-z0-9])", c_out["task"]))
            self.assertIsNone(re.search(r"(?<![A-Za-z0-9])M2(?![A-Za-z0-9])", c_out["task"]))
            self.assertNotIn("RP02", c_out["task"]); self.assertNotIn("RP02", c_out["note"]); self.assertIn("_test", c_out["note"])
            for keep in ("10 m2", "PM1", "M10"):
                self.assertIn(keep, c_out["task"])
            self.assertNotEqual(c_out["model"], "M1")
            with self.assertRaises(ValueError):
                assemble_method_view(rep_dir, commission={"task_version": "t-unit"}, out_dir=root / "view_unit", mapping_out_path=root / "priv/map_unit.json", identity_tokens=["kg"])
            work = root / "review"
            work.mkdir()
            note = work / "method_review.md"
            note.write_text("10 m2, PM1, M10")
            self.assertTrue(audit_directory_for_identity_leaks(work, mapping_path=map_p)["ok"])
            for code in ("M1", "M2"):
                note.write_text(f"Method {code}")
                self.assertFalse(audit_directory_for_identity_leaks(work, mapping_path=map_p)["ok"])
            extra_f = root / "extra_note.txt"
            extra_f.write_text("M1 与 RP02_test 实测 10 m2 耗电 80 kW\n", encoding="utf-8")
            supplement_method_view(view_dir, mapping_path=map_p, request_id="REQ-RED", extra_identity_tokens=["M5"], requests=[{"authorized": True, "src": extra_f, "label": "note"}])
            note.write_text("Method M5")
            self.assertFalse(audit_directory_for_identity_leaks(work, mapping_path=map_p)["ok"])
            sup_txt = (view_dir / "evidence/supplemental/EV-SUP-001.txt").read_text(encoding="utf-8")
            self.assertNotIn("M1", sup_txt); self.assertNotIn("RP02", sup_txt); self.assertIn("10 m2", sup_txt); self.assertIn("80 kW", sup_txt)

    def test_probe13_l2_tracked_items_canonically_deduplicated(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p13-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, study_id="s-p13")
            vdir, mp = root / "view_p13", root / "priv/map_p13.json"
            assemble_method_view(rep_dir, commission={"task_version": "t-p13", "required_products": ["AL2O3-95", "ZTA-80", "SIC-HF"]}, out_dir=vdir, mapping_out_path=mp, identity_tokens=["TEAM_PHOENIX_SECRET"])
            af = read_json(vdir / "l2_overview.json")["l2_audited_findings"]
            ids = [it["id"] for it in af["critical_items"] + af["verified_positives"]]
            self.assertEqual(len(ids), len(set(ids)), f"duplicate tracked IDs found: {ids}")
            self.assertGreaterEqual(len({it["id"]: it for it in af["critical_items"]}["finding:omit-zta-polish-eol"]["source_channels"]), 2)

    def test_generic_doc_names_and_edition_dir_do_not_self_collide(self) -> None:
        from evaluation.benchmark.io import sha256_file
        from evaluation.benchmark.views import audit_directory_for_identity_leaks
        with tempfile.TemporaryDirectory(prefix="l3-generic-") as td:
            root = Path(td)
            raw_rep, _ = _build_synthetic_l2_report(root, study_id="s-gen")
            rep_dir = root / "ready-deadbeef1234"
            raw_rep.rename(rep_dir)
            man_p = rep_dir / "manifest.json"
            rec_p = rep_dir / "evidence/record.json"
            man, rec = read_json(man_p), read_json(rec_p)
            man["edition"] = rep_dir.name
            for alias, fname, body in (
                ("report", "report.md", "# pkg report\n"),
                ("overview", "overview.md", "# pkg overview\n"),
                ("products", "products.csv", "id\nAL2O3-95\n"),
                ("epd_comparison", "epd_comparison.json", '{"note": "ok"}\n'),
            ):
                src_p = rep_dir / "evidence" / f"source-{fname}"
                src_p.write_text(body, encoding="utf-8")
                rec["intake"]["documents"][alias] = {"file": fname, "sha256": sha256_file(src_p)}
                man["outputs"][f"evidence/source-{fname}"] = sha256_file(src_p)
            if rec["audit"].get("declared_claims"):
                rec["audit"]["declared_claims"][0]["kind"] = "epd_comparison_limit"
            os.chmod(rec_p, 0o600); write_json(rec_p, rec)
            man["outputs"]["evidence/record.json"] = sha256_file(rec_p)
            os.chmod(man_p, 0o600); write_json(man_p, man)
            vdir, mp = root / "v_gen", root / "priv/m_gen.json"
            from unittest.mock import patch
            with patch("evaluation.reporting.verify.verify_report", return_value={"ok": True}):
                vman = assemble_method_view(rep_dir, commission={"task_version": "t-gen", "required_products": ["AL2O3-95"]}, out_dir=vdir, mapping_out_path=mp, run_id="run_gen", identity_tokens=["TEAM_PHOENIX_SECRET"])
            self.assertTrue(vman["preservation_check"]["ok"])
            ov = read_json(vdir / "l2_overview.json")
            self.assertEqual(ov["l2_report_integrity"]["original_l2_edition"], "run_gen")
            out_rec = read_json(vdir / "l2/evidence/record.json")
            if out_rec["audit"].get("declared_claims"):
                self.assertEqual(out_rec["audit"]["declared_claims"][0]["kind"], "epd_comparison_limit")
            self.assertTrue(audit_directory_for_identity_leaks(vdir, mapping_path=mp)["ok"])

    def test_probe14_strict_ex_ante_rejects_empty_materials_and_shell_record(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-p14-") as td:
            root, cutoff = Path(td), "2026-06-01T12:00:00Z"
            with self.assertRaises(ValueError):
                build_blind_decision_view(root / "bd_empty", case_id="case", run_id="run", decision_id="dec", neutral_question="q", mode="strict_ex_ante", decision_cutoff=cutoff, material_specs=())
            self.assertFalse((root / "bd_empty").exists())
            v_ok = root / "bd_valid"
            build_blind_decision_view(v_ok, case_id="case", run_id="run", decision_id="dec", neutral_question="q", mode="strict_ex_ante", decision_cutoff=cutoff, material_specs=[{"rel_dst": "ev/log.json", "payload": {"at": "2026-05-01T00:00:00Z", "kwh": 900}, "availability_class": "obtained_pre_cutoff", "available_at": "2026-05-01T00:00:00Z", "time_basis": "frozen_event_log_utc"}])
            for fname, payload in (("shell.json", {"case_id": "case", "run_id": "run", "decision_id": "dec", "decision_cutoff": cutoff}), ("qc_only.json", {"case_id": "case", "run_id": "run", "decision_id": "dec", "decision_cutoff": cutoff, "judgment": "sound", "rationale": "Only citing question card", "refs": ["question_card.json"]})):
                p = root / fname; write_json(p, payload)
                with self.assertRaises(ValueError):
                    lock_blind_decision_record(p, view_manifest_path=v_ok / "view_manifest.json")
            good_rec = root / "good.json"
            write_json(good_rec, {"case_id": "case", "run_id": "run", "decision_id": "dec", "decision_cutoff": cutoff, "judgment": "sound", "rationale": "Grounded in pre-cutoff meter log.", "refs": ["ev/log.json"]})
            lock_blind_decision_record(good_rec, view_manifest_path=v_ok / "view_manifest.json")
            (v_ok / "ev/log.json").write_text('{"tampered": true}\n', encoding="utf-8")
            self.assertFalse(verify_blind_decision_lock(good_rec, lock_path=good_rec.with_name("blind_decision.lock.json"), expected_case_id="case", expected_run_id="run", expected_decision_id="dec", expected_cutoff=cutoff, view_manifest_path=v_ok / "view_manifest.json")["ok"])

    def test_derive_redacted_view_recomputes_digests_preserves_science_and_cli(self) -> None:
        import subprocess
        with tempfile.TemporaryDirectory(prefix="l3-redact-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, study_id="s-red")
            note = root / "extra_note.txt"
            note.write_text("Produced by RP-v0.2 ticker 300274.SZ SubBrandAlpha, mass 10 kg.\n", encoding="utf-8")
            comm = {
                "protocol": "lca-bench-method/3",
                "rubric_version": "lca-method-rubric/3.0",
                "task_version": "t-red",
                "task_text": "Open task for SubBrandAlpha (300274.SZ) using RP-v0.2",
                "scope_status": {"products": "open", "claims": "open", "indicators": "specified"},
                "required_indicators": ["GWP100"],
            }
            v1, m1 = root / "view_v1", root / "priv/map_v1.json"
            man1 = assemble_method_view(
                rep_dir, commission=comm, out_dir=v1, mapping_out_path=m1,
                case_id="case_orig", run_id="run_orig", method_alias="method_orig",
                identity_tokens=SYNTH_ALIASES, extra_attachments=[{"src": note, "label": "note.txt"}],
            )
            self.assertTrue(man1.get("residual_anonymity_risk"))
            orig_vman_bytes = (v1 / "view_manifest.json").read_bytes()
            orig_map_bytes = m1.read_bytes()
            orig_recomp = (v1 / "l2/tables/recomputation.csv").read_text(encoding="utf-8")

            # Overwriting source mapping or redacting protected unit / bare number must fail
            with self.assertRaises(ValueError):
                derive_redacted_view(v1, mapping_path=m1, out_dir=root / "v_bad", mapping_out_path=m1, extra_identity_tokens=["RP-v0.2"])
            for protected_tok in ("kg", "300274"):
                with self.assertRaises(ValueError):
                    derive_redacted_view(v1, mapping_path=m1, out_dir=root / f"v_bad_{protected_tok}", mapping_out_path=root / f"priv/m_bad_{protected_tok}.json", extra_identity_tokens=[protected_tok])

            v2, m2 = root / "view_v2", root / "priv/map_v2.json"
            man2 = derive_redacted_view(
                v1, mapping_path=m1, out_dir=v2, mapping_out_path=m2,
                extra_identity_tokens=["RP-v0.2", "300274.SZ", "SubBrandAlpha"],
                case_id="case_k1", run_id="run_k1", method_alias="method_k1",
            )
            self.assertEqual(man2["view_revision"], 2)
            self.assertEqual(man2["parent_view_manifest_sha256"], sha256_file(v1 / "view_manifest.json"))
            self.assertEqual(man2["case_id"], "case_k1")
            self.assertEqual(man2["run_id"], "run_k1")
            self.assertEqual(man2["method_alias"], "method_k1")
            self.assertTrue(man2["preservation_check"]["ok"])
            self.assertEqual(verify_view_files_on_disk(v2, man2), [])
            self.assertTrue(audit_directory_for_identity_leaks(v2, mapping_path=m2)["ok"])
            new_recomp = (v2 / "l2/tables/recomputation.csv").read_text(encoding="utf-8")
            self.assertEqual(new_recomp, orig_recomp.replace("run_orig", "run_k1").replace("[case_orig]", "[case_k1]"))
            self.assertEqual((v1 / "view_manifest.json").read_bytes(), orig_vman_bytes)
            self.assertEqual(m1.read_bytes(), orig_map_bytes)

            c2 = read_json(v2 / "commission.json")
            self.assertEqual((c2["case_id"], c2["run_id"], c2["method_alias"]), ("case_k1", "run_k1", "method_k1"))
            for tok in ("RP-v0.2", "300274.SZ", "SubBrandAlpha", "run_orig"):
                self.assertNotIn(tok, c2["task_text"])
            ev_items = read_json(v2 / "evidence/evidence_index.json")["items"]
            for it in ev_items:
                self.assertEqual(it["sha256"], sha256_file(v2 / it["rel"]))

            # CLI `bench redact-view` end-to-end check
            v3, m3 = root / "view_v3", root / "priv/map_v3.json"
            cli_path = Path(__file__).resolve().parents[1] / "bin/lca-eval"
            proc = subprocess.run(
                [str(cli_path), "bench", "redact-view", str(v2),
                 "--mapping", str(m2), "--out", str(v3), "--mapping-out", str(m3),
                 "--redact", "ExtraTokenZ", "--run-id", "run_k2"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            man3 = read_json(v3 / "view_manifest.json")
            self.assertEqual(man3["view_revision"], 3)
            self.assertEqual(man3["run_id"], "run_k2")
            self.assertEqual(verify_view_files_on_disk(v3, man3), [])

    def test_leak_audit_exempts_scores_judge_model_only(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-jm-leak-") as td:
            root = Path(td)
            rep_dir, _ = _build_synthetic_l2_report(root, study_id="s-jm")
            vdir, mp = root / "view_jm", root / "priv/map_jm.json"
            assemble_method_view(
                rep_dir, commission={"task_version": "t-jm"}, out_dir=vdir, mapping_out_path=mp,
                identity_tokens=[*SYNTH_ALIASES, "deepseek"],
            )
            work = root / "work_jm"
            work.mkdir()
            (work / "method_review.md").write_text("# 评审报告\n无真实身份泄漏。\n", encoding="utf-8")
            base_score = {
                "schema": "lca-bench-scores/1",
                "protocol": "lca-bench-method/3",
                "judge_id": "judge_a",
                "judge_model": "deepseek-reasoner",
                "autonomy_and_efficiency": {"human_involvement": "未知"},
            }
            write_json(work / "scores.json", base_score)
            res_ok = audit_directory_for_identity_leaks(work, mapping_path=mp)
            self.assertTrue(res_ok["ok"], res_ok["leaks"])

            write_json(work / "scores.json", {**base_score, "protocol": "lca-bench-method/2"})
            self.assertFalse(audit_directory_for_identity_leaks(work, mapping_path=mp)["ok"])

            # Host path inside judge_model must STILL be caught
            write_json(work / "scores.json", {**base_score, "judge_model": "/Users/alice/deepseek-reasoner"})
            self.assertFalse(audit_directory_for_identity_leaks(work, mapping_path=mp)["ok"])

            # Redacted token in any non-judge_model field of scores.json must STILL be caught
            write_json(work / "scores.json", {**base_score, "autonomy_and_efficiency": {"human_involvement": "deepseek agent"}})
            self.assertFalse(audit_directory_for_identity_leaks(work, mapping_path=mp)["ok"])

            # Redacted token in method_review.md must STILL be caught
            write_json(work / "scores.json", base_score)
            (work / "method_review.md").write_text("# 评审报告\n疑似 deepseek 生成。\n", encoding="utf-8")
            self.assertFalse(audit_directory_for_identity_leaks(work, mapping_path=mp)["ok"])


if __name__ == "__main__":
    unittest.main()
