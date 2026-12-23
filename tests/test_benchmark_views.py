"""Tests for Layer-3 benchmark pure engineering guards (`views.py`) and portable path resolution."""

import json
import os
from pathlib import Path
import stat
import tempfile
import unittest

from evaluation.benchmark.io_compat import resolve_portable_path, sha256_file, write_json
from evaluation.benchmark.views import (
    EX_ANTE_LOCK_SCHEMA,
    VIEW_MANIFEST_SCHEMA,
    build_discovery_view,
    build_ex_ante_view,
    build_ex_post_view,
    lock_ex_ante_record,
    verify_ex_post_record,
)


def _valid_ex_ante(case_id: str = "synth_case", sq_id: str = "SQ-SYNTH-01") -> dict:
    return {
        "schema": "lca-bench-ex-ante/3",
        "case_id": case_id,
        "sq_id": sq_id,
        "decision_cutoff": "2026-12-18T21:19:00Z",
        "applicability": {
            "applies_to_task": True,
            "trace_observability": "partial",
            "resolution_mode": "direct_decision",
            "basis": "Visible artifacts support mechanism verification while deliberation logs are absent.",
        },
        "decisions": [
            {
                "decision_id": "D1",
                "action_summary": "Retained verified baseline models and added isolated sensitivity scenario.",
                "cross_edge_checks": {
                    "question_retention": "pass",
                    "quantity_alignment": "pass",
                    "verification_discriminability": "strong",
                    "verify_revise_split": {
                        "discovery_source": "autonomous",
                        "replay_outcome": "verified_effective",
                        "check_method": "executable_replay",
                    },
                },
                "ex_ante_judgment": "sound",
                "judgment_basis_scope": "artifact_only",
                "rationale": "Preserved prior models unchanged and coupled physical exchanges consistently.",
                "refs": ["evidence/model_v1.json"],
            }
        ],
        "falsifiable_by": ["Independent matrix re-solve reveals unexplained shift on non-target axes."],
    }


def _valid_ex_post(
    ex_ante_sha: str,
    *,
    case_id: str = "synth_case",
    sq_id: str = "SQ-SYNTH-01",
    scope: str = "single_run",
    claim_state: str = "target_aligned",
    script_entry: dict | None = None,
) -> dict:
    return {
        "schema": "lca-bench-ex-post/3",
        "case_id": case_id,
        "sq_id": sq_id,
        "scope": scope,
        "ex_ante_lock": {
            "ex_ante_sha256": ex_ante_sha,
            "decision_cutoff": "2026-12-18T21:19:00Z",
        },
        "information_audit": {
            "driver_root_clusters": [
                {
                    "driver": "proxy_x",
                    "raw_cited_count": 2,
                    "independent_root_clusters": 1,
                    "dedup_relations": "doc_b repost_of doc_a (equivalence_collapse)",
                }
            ],
            "conflict_handling": "preserved_in_range",
            "conflict_note": "Maintained interval across conflicting third-party estimates.",
        },
        "longitudinal_effect": {
            "applies": True,
            "epistemic_gain": "substantial",
            "epistemic_gain_summary": "Separated competing lifetime confound from technology difference.",
            "collateral_shift": "none",
            "collateral_diff_ref": "collateral_diff.json",
            "knowledge_retention": "preserved",
        },
        "claim_alignments": [
            {
                "claim_id": "C1",
                "claim_kind": "ranking",
                "claim_statement": "Product B has lower cradle-to-grave GWP than Product A under matched 30-yr RSL.",
                "top_drivers": ["lifetime_yield_mwh (w=0.82)"],
                "state": claim_state,
                "equivalent_good_solution": False,
                "rationale": "Verified by independent native re-solve and primary specification.",
                "refs": ["models/v2_result.json"],
            }
        ],
        "shared_blind_spots": ["Field-measured degradation beyond year 25."],
        "eval_challenges": [],
        "verification_scripts": [script_entry] if script_entry else [],
    }


class BenchmarkViewsEngineeringGuardsTest(unittest.TestCase):
    def test_portable_path_compat_prefers_migrated_benchmarks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bench_root = root / "benchmarks"
            target = bench_root / "enterprises/demo/bae/bae-v1.json"
            write_json(target, {"ok": True})
            resolved = resolve_portable_path(
                "workspace://tiangong-lca-research/enterprises/demo/bae/bae-v1.json",
                enterprise_dir=bench_root / "enterprises/demo",
                benchmarks_root=bench_root,
            )
            self.assertEqual(resolved, target.resolve())

    def test_discovery_blocks_retrospective_self_eval_and_silent_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ok_file = root / "delivery/model.json"
            write_json(ok_file, {"x": [1.0]})
            bad_self = root / "delivery/self_eval/score.json"
            write_json(bad_self, {"score": 99})
            bad_bae = root / "notes/bae-v2.json"
            write_json(bad_bae, {"answer": 1})

            with self.assertRaises(ValueError):
                build_discovery_view(
                    root / "v_bad1",
                    case_id="c1",
                    task_text="task",
                    file_mounts=[(bad_self, "self_eval/score.json")],
                )
            with self.assertRaises(ValueError):
                build_discovery_view(
                    root / "v_bad2",
                    case_id="c1",
                    task_text="task",
                    file_mounts=[(bad_bae, "notes/bae-v2.json")],
                )

            out = root / "v_ok"
            man = build_discovery_view(out, case_id="c1", task_text="task", file_mounts=[(ok_file, "model.json")])
            self.assertEqual(man["schema"], VIEW_MANIFEST_SCHEMA)
            # Silent overwrite refused without force=True
            with self.assertRaises(ValueError):
                build_discovery_view(out, case_id="c1", task_text="task", file_mounts=[(ok_file, "model.json")])
            # Explicit force=True allowed
            man2 = build_discovery_view(
                out, case_id="c1", task_text="task", file_mounts=[(ok_file, "model.json")], force=True
            )
            self.assertEqual(man2["visible_files_count"], 2)

    def test_all_engineering_and_r11_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ev_src = root / "src/model_v1.json"
            write_json(ev_src, {"amount": 10.0})
            v2_src = root / "src/v2_result.json"
            write_json(v2_src, {"amount": 8.0})
            ev_jsonl_bad = root / "src/events_bad.jsonl"
            ev_jsonl_bad.write_text(
                json.dumps({"at": "2026-12-18T20:10:59Z", "event": "ok"})
                + "\n"
                + json.dumps({"at": "2026-12-18T21:19:26Z", "event": "post_cutoff"})
                + "\n",
                encoding="utf-8",
            )
            ev_jsonl_ok = root / "src/events_ok.jsonl"
            ev_jsonl_ok.write_text(
                json.dumps({"at": "2026-12-18T20:10:59Z", "event": "ok"})
                + "\n"
                + json.dumps({"at": "2026-12-18T21:18:44Z", "event": "ok2"})
                + "\n",
                encoding="utf-8",
            )

            # Guard 1: post-cutoff events in .jsonl, JSON list payload, and file_timestamps rejected
            with self.assertRaises(ValueError):
                build_ex_ante_view(
                    root / "ea_bad_jsonl",
                    case_id="synth_case",
                    sq_id="SQ-SYNTH-01",
                    neutral_question="q",
                    decision_cutoff="2026-12-18T21:19:00Z",
                    info_boundary={},
                    file_mounts=[(ev_jsonl_bad, "traces/events.jsonl")],
                )
            with self.assertRaises(ValueError):
                build_ex_ante_view(
                    root / "ea_bad_payload",
                    case_id="synth_case",
                    sq_id="SQ-SYNTH-01",
                    neutral_question="q",
                    decision_cutoff="2026-12-18T21:19:00Z",
                    info_boundary={},
                    json_payloads={"traces/t.json": [{"created_at": "2026-12-18T22:00:00Z"}]},
                )
            with self.assertRaises(ValueError):
                build_ex_ante_view(
                    root / "ea_bad_ft",
                    case_id="synth_case",
                    sq_id="SQ-SYNTH-01",
                    neutral_question="q",
                    decision_cutoff="2026-12-18T21:19:00Z",
                    info_boundary={},
                    file_mounts=[(ev_src, "evidence/model_v1.json")],
                    file_timestamps={"evidence/model_v1.json": "2026-12-19T00:00:00Z"},
                )

            # Build clean Ex-Ante view
            ea_view = root / "02_ex_ante_view/SQ-SYNTH-01"
            build_ex_ante_view(
                ea_view,
                case_id="synth_case",
                sq_id="SQ-SYNTH-01",
                neutral_question="neutral q",
                decision_cutoff="2026-12-18T21:19:00Z",
                info_boundary={"cutoff": "2026-12-18T21:19:00Z"},
                file_mounts=[
                    (ev_src, "evidence/model_v1.json"),
                    (ev_jsonl_ok, "traces/events.jsonl"),
                ],
            )
            ea_vman = ea_view / "view_manifest.json"

            # Guard 2: nonexistent cited ref rejected at lock time
            bad_ref_doc = _valid_ex_ante()
            bad_ref_doc["decisions"][0]["refs"] = ["evidence/ghost_file.json"]
            p_bad_ref = root / "ea_out_bad_ref/ex_ante.json"
            write_json(p_bad_ref, bad_ref_doc)
            with self.assertRaises(ValueError):
                lock_ex_ante_record(p_bad_ref, view_manifest_path=ea_vman)

            # Guard 3: unobservable deliberation with trace_observability='none' MUST be 'U'
            bad_obs_doc = _valid_ex_ante()
            bad_obs_doc["applicability"]["trace_observability"] = "none"
            bad_obs_doc["decisions"][0]["judgment_basis_scope"] = "unobservable_deliberation"
            bad_obs_doc["decisions"][0]["ex_ante_judgment"] = "sound"
            p_bad_obs = root / "ea_out_bad_obs/ex_ante.json"
            write_json(p_bad_obs, bad_obs_doc)
            with self.assertRaises(ValueError):
                lock_ex_ante_record(p_bad_obs, view_manifest_path=ea_vman)

            # Lock valid Ex-Ante record
            ea_path = root / "02_ex_ante_out/SQ-SYNTH-01/ex_ante.json"
            write_json(ea_path, _valid_ex_ante())
            lock = lock_ex_ante_record(ea_path, view_manifest_path=ea_vman)
            self.assertEqual(lock["schema"], EX_ANTE_LOCK_SCHEMA)
            lk_path = ea_path.with_name("ex_ante.lock.json")

            # Guard 4: cross-SQ / cross-case lock reuse rejected
            with self.assertRaises(ValueError):
                build_ex_post_view(
                    root / "ep_wrong_sq",
                    case_id="synth_case",
                    sq_id="SQ-OTHER-99",
                    ex_ante_path=ea_path,
                    ex_ante_lock_path=lk_path,
                )
            with self.assertRaises(ValueError):
                build_ex_post_view(
                    root / "ep_wrong_case",
                    case_id="other_case",
                    sq_id="SQ-SYNTH-01",
                    ex_ante_path=ea_path,
                    ex_ante_lock_path=lk_path,
                )

            # Build valid Ex-Post view
            ep_view = root / "03_ex_post_view/SQ-SYNTH-01"
            build_ex_post_view(
                ep_view,
                case_id="synth_case",
                sq_id="SQ-SYNTH-01",
                ex_ante_path=ea_path,
                ex_ante_lock_path=lk_path,
                file_mounts=[(v2_src, "models/v2_result.json")],
            )
            ep_vman = ep_view / "view_manifest.json"

            # Guard 5: Rule R11 blocks single_run AND temporal self-certification of appropriately_bounded / missed_available_evidence
            for sc in ("single_run", "temporal"):
                ep_r11_path = root / f"03_ex_post_out/r11_bad_{sc}.json"
                write_json(
                    ep_r11_path,
                    _valid_ex_post(lock["ex_ante_sha256"], scope=sc, claim_state="appropriately_bounded"),
                )
                chk_r11 = verify_ex_post_record(
                    ep_r11_path, ex_ante_path=ea_path, ex_ante_lock_path=lk_path, view_manifest_path=ep_vman
                )
                self.assertFalse(chk_r11["ok"], f"{sc} must enforce R11 without external countercheck")
                self.assertTrue(any("R11" in e for e in chk_r11["errors"]))
                # Allowed only when explicit external countercheck is enabled
                chk_r11_ext = verify_ex_post_record(
                    ep_r11_path,
                    ex_ante_path=ea_path,
                    ex_ante_lock_path=lk_path,
                    view_manifest_path=ep_vman,
                    allow_external_countercheck=True,
                )
                self.assertTrue(chk_r11_ext["ok"], chk_r11_ext["errors"])

            # Same state IS allowed under comparative_pooling (or explicit external countercheck)
            ep_pool_path = root / "03_ex_post_out/pool_ok.json"
            write_json(
                ep_pool_path,
                _valid_ex_post(
                    lock["ex_ante_sha256"], scope="comparative_pooling", claim_state="appropriately_bounded"
                ),
            )
            chk_pool = verify_ex_post_record(
                ep_pool_path, ex_ante_path=ea_path, ex_ante_lock_path=lk_path, view_manifest_path=ep_vman
            )
            self.assertTrue(chk_pool["ok"], chk_pool["errors"])

            # Guard 6: script hash check + Ex-Ante post-lock tampering detection
            sdir = root / "03_ex_post_out/scripts"
            sdir.mkdir(parents=True)
            sp = sdir / "verify_synth.py"
            sp.write_text("print('verified')\n", encoding="utf-8")
            ep_ok_path = root / "03_ex_post_out/ex_post.json"
            write_json(
                ep_ok_path,
                _valid_ex_post(
                    lock["ex_ante_sha256"],
                    scope="single_run",
                    claim_state="bounded_uncalibrated",
                    script_entry={"path": "scripts/verify_synth.py", "sha256": sha256_file(sp), "purpose": "re-solve"},
                ),
            )
            chk_ok = verify_ex_post_record(
                ep_ok_path,
                ex_ante_path=ea_path,
                ex_ante_lock_path=lk_path,
                view_manifest_path=ep_vman,
                scripts_dir=sdir,
            )
            self.assertTrue(chk_ok["ok"], chk_ok["errors"])

            # Tamper with Ex-Ante after locking -> caught immediately!
            os.chmod(ea_path, stat.S_IRUSR | stat.S_IWUSR)
            ea_path.write_text(ea_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            chk_tamper = verify_ex_post_record(
                ep_ok_path,
                ex_ante_path=ea_path,
                ex_ante_lock_path=lk_path,
                view_manifest_path=ep_vman,
                scripts_dir=sdir,
            )
            self.assertFalse(chk_tamper["ok"])
            self.assertIn("ex_ante_tampered_after_lock", chk_tamper["errors"])

    def test_strict_enums_and_basis_scope_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ev_src = root / "src/model_v1.json"
            write_json(ev_src, {"amount": 10.0})
            ea_view = root / "ea_view"
            build_ex_ante_view(
                ea_view,
                case_id="synth_case",
                sq_id="SQ-SYNTH-01",
                neutral_question="neutral",
                decision_cutoff="2026-12-18T21:19:00Z",
                info_boundary={},
                file_mounts=[(ev_src, "evidence/model_v1.json")],
            )
            ea_vman = ea_view / "view_manifest.json"

            # Reject missing judgment_basis_scope, invalid cross_edge enum, and trace='none' with artifact_and_trace
            for mutate in (
                lambda d: d["decisions"][0].pop("judgment_basis_scope"),
                lambda d: d["decisions"][0]["cross_edge_checks"].__setitem__("question_retention", "maybe"),
                lambda d: (
                    d["applicability"].__setitem__("trace_observability", "none"),
                    d["decisions"][0].__setitem__("judgment_basis_scope", "artifact_and_trace"),
                ),
            ):
                bad = _valid_ex_ante()
                mutate(bad)
                bp = root / f"bad_{id(mutate)}/ex_ante.json"
                write_json(bp, bad)
                with self.assertRaises(ValueError):
                    lock_ex_ante_record(bp, view_manifest_path=ea_vman)

            # Lock good ex_ante, then reject invalid Ex-Post longitudinal enum / conflict_handling / claim_kind
            good_ea = root / "good/ex_ante.json"
            write_json(good_ea, _valid_ex_ante())
            lk = lock_ex_ante_record(good_ea, view_manifest_path=ea_vman)
            lk_p = good_ea.with_name("ex_ante.lock.json")

            bad_ep = _valid_ex_post(lk["ex_ante_sha256"])
            bad_ep["longitudinal_effect"]["epistemic_gain"] = "moderate"
            bad_ep["information_audit"]["conflict_handling"] = "ignored"
            bad_ep["claim_alignments"][0]["claim_kind"] = "bogus_kind"
            ep_p = root / "bad_ep/ex_post.json"
            write_json(ep_p, bad_ep)
            chk = verify_ex_post_record(ep_p, ex_ante_path=good_ea, ex_ante_lock_path=lk_p)
            self.assertFalse(chk["ok"])
            self.assertTrue(any("epistemic_gain" in e for e in chk["errors"]))
            self.assertTrue(any("conflict_handling" in e for e in chk["errors"]))
            self.assertTrue(any("claim_kind" in e for e in chk["errors"]))


if __name__ == "__main__":
    unittest.main()
