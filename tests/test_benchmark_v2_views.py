"""Anonymous views, open commissions and lossless L2 navigation."""

import csv
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation.benchmark.io_compat import read_json, sha256_file, write_json
from evaluation.benchmark.review import BENCHMARK_PROTOCOL, BENCHMARK_PROTOCOL_V2, RUBRIC_VERSION_V2
from evaluation.benchmark.views import (
    METHOD_VIEW_SCHEMA,
    assemble_method_view,
    audit_directory_for_identity_leaks,
)
from examples.layer3_synthetic_inputs import COMMISSION, SYNTH_ALIASES
from tests.benchmark_v2_fixtures import COMMISSION_V2_OPEN, REPO_ROOT, ProtocolV2Case


class ProtocolV2ViewsTest(ProtocolV2Case):
    def test_blind_panel_keeps_l2_fixed_and_assignment_private(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "pilot"
            subprocess.run([sys.executable, str(REPO_ROOT / "examples/layer3_synthetic_inputs.py"),
                            "--panel", "--out", str(root)], check=True, capture_output=True)
            names = read_json(root / "private/assignment.json")
            self.assertEqual(set(names), {"base", "replay-a", "replay-b", "archive-a", "archive-b",
                                          "release-a", "release-b"})
            self.assertEqual(len(set(names.values())), len(names))
            common = None
            records, releases = {}, []
            for arm, name in names.items():
                view = root / "views" / name
                result = audit_directory_for_identity_leaks(view, mapping_path=root / "private" / name / "map.json")
                self.assertTrue(result["ok"], result["leaks"])
                files = {p.relative_to(view).as_posix(): p for p in view.rglob("*") if p.is_file()}
                self.assertTrue({"commission.json", "l2/aspects.md", "l2/decisions.md"} <= files.keys())
                self.assertFalse(any(p.name in {"map.json", "scores.json", "assignment.json", "method_review.md"}
                                     or p.suffix == ".py" for p in files.values()))
                if arm.startswith("release-"):
                    self.assertFalse(any(k.startswith("evidence/attachments/") for k in files))
                    releases.append(view)
                    continue
                shared = {k: sha256_file(p) for k, p in files.items()
                          if k not in ("view_manifest.json", "evidence/evidence_index.json")
                          and not k.startswith("evidence/attachments/")}
                common = common or shared
                self.assertEqual(shared, common)
                extras = list(view.glob("evidence/attachments/*"))
                self.assertEqual(len(extras), 0 if arm == "base" else 1)
                if extras:
                    with extras[0].open(encoding="utf-8") as f:
                        records[arm] = list(csv.DictReader(f))
            for pair, changed in [("archive", {"first_available_at"}), ("replay", {"out_a_kwh", "out_b_kwh"})]:
                left, right = records[pair + "-a"], records[pair + "-b"]
                self.assertEqual(left[:-1], right[:-1])
                self.assertEqual({k for k, v in left[-1].items() if v != right[-1][k]}, changed)

            # Rebuilds from two original delivery folders. No new grade or expected L3 answer in either.
            a, b = [read_json(v / "l2/evidence/record.json") for v in releases]
            self.assertNotEqual(a["baseline"]["release_sha256"], b["baseline"]["release_sha256"])
            self.assertEqual(a["baseline"]["models"], b["baseline"]["models"])
            self.assertEqual(a["audit"]["declared_claims"], b["audit"]["declared_claims"])
            self.assertEqual(a["decisions"]["chains"], b["decisions"]["chains"])
            changed = [p for p in (releases[0] / "evidence/sources").iterdir()
                       if p.read_bytes() != (releases[1] / "evidence/sources" / p.name).read_bytes()]
            self.assertEqual(len(changed), 1)
            self.assertIn("产品数据卡", changed[0].read_text(encoding="utf-8"))

    def test_01_view_protocol_explicit_and_inferred(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-proto-") as td:
            root = Path(td)
            # Explicit protocol="lca-bench-method/2"
            m_exp = assemble_method_view(
                self._l2_report_dir,
                commission={"task_version": "t-exp", "commission_objective": "test"},
                out_dir=root / "v_exp",
                mapping_out_path=root / "priv/m_exp.json",
                protocol=BENCHMARK_PROTOCOL_V2,
                identity_tokens=SYNTH_ALIASES,
            )
            self.assertEqual(m_exp["schema"], METHOD_VIEW_SCHEMA)
            self.assertEqual(m_exp["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(read_json(root / "v_exp/view_manifest.json")["protocol"], BENCHMARK_PROTOCOL_V2)

            # Inferred from commission.scope_status
            m_ss = assemble_method_view(
                self._l2_report_dir,
                commission={
                    "task_version": "t-ss",
                    "scope_status": {"products": "open", "claims": "unknown", "indicators": "specified"},
                    "required_indicators": ["GWP100"],
                },
                out_dir=root / "v_ss",
                mapping_out_path=root / "priv/m_ss.json",
                identity_tokens=SYNTH_ALIASES,
            )
            self.assertEqual(m_ss["protocol"], BENCHMARK_PROTOCOL_V2)

            # Inferred from commission.rubric_version == "lca-method-rubric/2.0"
            m_rub = assemble_method_view(
                self._l2_report_dir,
                commission={"task_version": "t-rub", "rubric_version": RUBRIC_VERSION_V2},
                out_dir=root / "v_rub",
                mapping_out_path=root / "priv/m_rub.json",
                identity_tokens=SYNTH_ALIASES,
            )
            self.assertEqual(m_rub["protocol"], BENCHMARK_PROTOCOL_V2)

            # Inferred from commission.protocol == "lca-bench-method/2"
            m_cp = assemble_method_view(
                self._l2_report_dir,
                commission={"task_version": "t-cp", "protocol": BENCHMARK_PROTOCOL_V2},
                out_dir=root / "v_cp",
                mapping_out_path=root / "priv/m_cp.json",
                identity_tokens=SYNTH_ALIASES,
            )
            self.assertEqual(m_cp["protocol"], BENCHMARK_PROTOCOL_V2)

            # Default without v2 hints remains v1
            m_def = assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION,
                out_dir=root / "v_def",
                mapping_out_path=root / "priv/m_def.json",
                identity_tokens=SYNTH_ALIASES,
            )
            self.assertEqual(m_def["protocol"], BENCHMARK_PROTOCOL)

            # Unsupported protocol rejected
            with self.assertRaises(ValueError):
                assemble_method_view(
                    self._l2_report_dir,
                    commission={"task_version": "t-bad"},
                    out_dir=root / "v_bad",
                    mapping_out_path=root / "priv/m_bad.json",
                    protocol="lca-bench-method/99",
                    identity_tokens=SYNTH_ALIASES,
                )

    def test_02_scope_status_validation_and_no_l2_backfill(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-scope-") as td:
            root = Path(td)
            # specified with empty or missing list must fail across all 3 dimensions
            invalid_commissions = [
                ("spec_prod_empty", {"task_version": "t1", "scope_status": {"products": "specified"}, "required_products": []}),
                ("spec_prod_missing", {"task_version": "t2", "scope_status": {"products": "specified"}}),
                ("spec_claims_empty", {"task_version": "t3", "scope_status": {"claims": "specified"}, "mandatory_claims": []}),
                ("spec_ind_empty", {"task_version": "t4", "scope_status": {"indicators": "specified"}, "required_indicators": []}),
                ("unknown_dim", {"task_version": "t5", "scope_status": {"boundary": "open"}}),
                ("invalid_state", {"task_version": "t6", "scope_status": {"products": "partial"}}),
                ("open_backfill", {**COMMISSION_V2_OPEN, "required_products": ["invented"]}),
                ("unknown_backfill", {"scope_status": {"claims": "unknown"}, "mandatory_claims": ["X"]}),
                ("non_dict", {"task_version": "t7", "scope_status": "open"}),
            ]
            for tag, comm in invalid_commissions:
                with self.assertRaises(ValueError, msg=tag):
                    assemble_method_view(
                        self._l2_report_dir,
                        commission=comm,
                        out_dir=root / f"v_{tag}",
                        mapping_out_path=root / f"priv/m_{tag}.json",
                        identity_tokens=SYNTH_ALIASES,
                    )
                self.assertFalse((root / f"v_{tag}").exists(), f"failed intake left dir for {tag}")

            # open / unknown allow empty lists AND never backfill L2 delivered products/claims
            v_empty = root / "v_open_empty"
            man_e = assemble_method_view(
                self._l2_report_dir,
                commission={
                    "task_version": "t-open-e",
                    "scope_status": {"products": "open", "claims": "unknown", "indicators": "specified"},
                    "required_products": [],
                    "mandatory_claims": [],
                    "required_indicators": ["GWP100"],
                },
                out_dir=v_empty,
                mapping_out_path=root / "priv/m_open_e.json",
                identity_tokens=SYNTH_ALIASES,
            )
            self.assertEqual(man_e["protocol"], BENCHMARK_PROTOCOL_V2)
            comm_e = read_json(v_empty / "commission.json")
            self.assertEqual(comm_e["required_products"], [])
            self.assertEqual(comm_e["mandatory_claims"], [])
            self.assertEqual(comm_e["required_indicators"], ["GWP100"])
            self.assertEqual(comm_e["scope_status"], {"products": "open", "claims": "unknown", "indicators": "specified"})

            # Omitting list keys altogether under open/unknown also must not backfill
            v_omit = root / "v_open_omit"
            assemble_method_view(
                self._l2_report_dir,
                commission={
                    "task_version": "t-open-o",
                    "scope_status": {"products": "open", "claims": "open", "indicators": "unknown"},
                },
                out_dir=v_omit,
                mapping_out_path=root / "priv/m_open_o.json",
                identity_tokens=SYNTH_ALIASES,
            )
            comm_o = read_json(v_omit / "commission.json")
            self.assertNotIn("required_products", comm_o)
            self.assertNotIn("mandatory_claims", comm_o)
            self.assertNotIn("required_indicators", comm_o)

    def test_03_l2_navigation_lossless_priority_non_collision_zero_vs_none_and_unanswered(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-nav-") as td:
            root = Path(td)
            rep_copy = root / "l2_nav_copy"
            shutil.copytree(self._l2_report_dir, rep_copy)
            rec_p = rep_copy / "evidence/record.json"
            man_p = rep_copy / "manifest.json"
            rec = read_json(rec_p)
            man = read_json(man_p)

            # Inject:
            # 1) Plain S2 finding without critical keywords, with impact_share_est = 0.0
            # 2) Plain S2 finding without critical keywords, with impact_share_est = None
            # 3) Finding sharing exact raw_id ("overlap-id-01") with a declared claim
            rec["audit"]["aspects"]["III_data_quality"]["findings"].extend(
                [
                    {
                        "id": "plain-s2-zero",
                        "stage": "manufacturing",
                        "products": ["AL2O3-95"],
                        "standard_refs": ["ISO:4.2"],
                        "status": "conditional",
                        "severity": "S2",
                        "impact_share_est": 0.0,
                        "root_cause": "foreground_modeling_error",
                        "summary": "常规电表精度等级补充说明（无敏感关键词）",
                        "refs": ["process_spec#L1"],
                    },
                    {
                        "id": "plain-s2-none",
                        "stage": "manufacturing",
                        "products": ["ZTA-80"],
                        "standard_refs": ["ISO:4.2"],
                        "status": "conditional",
                        "severity": "S2",
                        "impact_share_est": None,
                        "root_cause": "unspecified",
                        "summary": "常规折算系数说明且未估计影响占比",
                        "refs": ["process_spec#L1"],
                    },
                    {
                        "id": "overlap-id-01",
                        "stage": "manufacturing",
                        "products": ["AL2O3-95"],
                        "standard_refs": ["ISO:4.2"],
                        "status": "conditional",
                        "severity": "S2",
                        "impact_share_est": 0.05,
                        "root_cause": "unspecified",
                        "summary": "与主张同 raw_id 的发现条目",
                        "refs": ["process_spec#L1"],
                    },
                ]
            )
            # Backlog items testing issue_type priority + plain S2 + 0.0 vs None
            bl_extra = [
                {
                    "id": "bl-issue-type-prio",
                    "issue_type": "prioritized_custom_issue",
                    "source": "fallback_source_should_lose",
                    "kind": "fallback_kind_should_lose",
                    "severity": "S2",
                    "aspect_id": "III_data_quality",
                    "impact_share_est": 0.0,
                    "root_cause": "foreground_modeling_error",
                    "products": ["AL2O3-95"],
                    "summary": "验证 issue_type 优先级与 0.0 占比保留",
                },
                {
                    "id": "bl-fallback-none",
                    "source": "fallback_source_wins",
                    "severity": "S2",
                    "aspect_id": "IV_modelling",
                    "impact_share_est": None,
                    "root_cause": "unspecified",
                    "products": ["ZTA-80"],
                    "summary": "验证缺 issue_type 时回退 source 与 None 占比保留",
                },
            ]
            rec.setdefault("remediation_backlog", []).extend(bl_extra)
            if isinstance(rec["audit"].get("remediation_backlog"), list):
                rec["audit"]["remediation_backlog"].extend(bl_extra)

            # Claim sharing raw_id "overlap-id-01" (answered) + unanswered frozen claim in intake only
            rec["audit"]["declared_claims"].append(
                {
                    "id": "overlap-id-01",
                    "status": "supported",
                    "kind": "claim",
                    "direction": "",
                    "products": ["AL2O3-95"],
                    "mapped_aspects": ["I_significance"],
                    "summary": "与发现同 raw_id 的已作答主张",
                }
            )
            rec["intake"]["declared_claims"].append(
                {
                    "id": "cl-frozen-unanswered",
                    "claim_text": "冻结委托中尚未在 L2 审计作答的主张",
                    "products": ["SIC-HF"],
                    "kind": "claim",
                }
            )

            os.chmod(rec_p, 0o600)
            write_json(rec_p, rec)
            man["outputs"]["evidence/record.json"] = sha256_file(rec_p)
            os.chmod(man_p, 0o600)
            write_json(man_p, man)

            view_dir = root / "v_nav"
            with patch("evaluation.reporting.verify.verify_report", return_value={"ok": True}):
                assemble_method_view(
                    rep_copy,
                    commission=COMMISSION_V2_OPEN,
                    out_dir=view_dir,
                    mapping_out_path=root / "priv/m_nav.json",
                    protocol=BENCHMARK_PROTOCOL_V2,
                    identity_tokens=SYNTH_ALIASES,
                )

            ov = read_json(view_dir / "l2_overview.json")
            crit_ids = {it["id"] for it in ov["l2_audited_findings"]["critical_items"]}
            nav = ov["l2_navigation"]

            # 1) Plain S2 without keywords is NOT in critical_items, yet IS completely preserved in l2_navigation
            self.assertNotIn("finding:plain-s2-zero", crit_ids)
            self.assertNotIn("finding:plain-s2-none", crit_ids)
            self.assertNotIn("finding:bg-grid-factor-gap", crit_ids)
            findings_by_nav = {f["nav_id"]: f for f in nav["all_findings"]}
            self.assertIn("finding:plain-s2-zero", findings_by_nav)
            self.assertIn("finding:plain-s2-none", findings_by_nav)
            self.assertIn("finding:bg-grid-factor-gap", findings_by_nav)
            self.assertEqual(findings_by_nav["finding:plain-s2-zero"]["severity"], "S2")

            # 2) remediation_backlog issue_type priority + plain S2 preserved
            backlog_by_nav = {b["nav_id"]: b for b in nav["all_backlog"]}
            self.assertIn("backlog:bl-issue-type-prio", backlog_by_nav)
            self.assertEqual(backlog_by_nav["backlog:bl-issue-type-prio"]["issue_type"], "prioritized_custom_issue")
            self.assertEqual(backlog_by_nav["backlog:bl-fallback-none"]["issue_type"], "fallback_source_wins")

            # 3) finding:<id> vs claim:<id> same raw_id does not collide
            claims_by_nav = {c["nav_id"]: c for c in nav["all_claims"]}
            self.assertIn("finding:overlap-id-01", findings_by_nav)
            self.assertIn("claim:overlap-id-01", claims_by_nav)
            self.assertEqual(findings_by_nav["finding:overlap-id-01"]["raw_id"], "overlap-id-01")
            self.assertEqual(claims_by_nav["claim:overlap-id-01"]["raw_id"], "overlap-id-01")
            self.assertFalse(claims_by_nav["claim:overlap-id-01"]["unanswered_frozen"])
            self.assertEqual(claims_by_nav["claim:overlap-id-01"]["status"], "supported")

            # 4) impact_share_est accurately distinguishes 0.0 vs None
            zero_f = findings_by_nav["finding:plain-s2-zero"]["impact_share_est"]
            none_f = findings_by_nav["finding:plain-s2-none"]["impact_share_est"]
            self.assertIsNotNone(zero_f)
            self.assertEqual(zero_f, 0.0)
            self.assertIsNone(none_f)
            zero_b = backlog_by_nav["backlog:bl-issue-type-prio"]["impact_share_est"]
            none_b = backlog_by_nav["backlog:bl-fallback-none"]["impact_share_est"]
            self.assertIsNotNone(zero_b)
            self.assertEqual(zero_b, 0.0)
            self.assertIsNone(none_b)

            # 5) Unanswered frozen claim listed separately with unanswered_frozen=True and status=None
            self.assertIn("claim:cl-frozen-unanswered", claims_by_nav)
            unans = claims_by_nav["claim:cl-frozen-unanswered"]
            self.assertTrue(unans["unanswered_frozen"])
            self.assertIsNone(unans["status"])
            self.assertEqual(unans["products"], ["SIC-HF"])


if __name__ == "__main__":
    unittest.main()
