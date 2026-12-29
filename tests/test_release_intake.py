"""Frozen releases, project selection, delivery integrity and cross-version history."""

import json
import tempfile
import unittest
from pathlib import Path

from evaluation import EVALUATOR_VERSION
from evaluation.baseline import run_baseline
from evaluation.config import resolve_studies_base
from evaluation.frozen import sha
from evaluation.intake import intake_directory, intake_release, resolve_projects_root
from evaluation.locators import write_json
from evaluation.store import StudyStore
from tests.l2_fixtures import _build_release_fixture, _minimal_matrix_triplet


class ReleaseIntakeTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
