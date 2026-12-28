"""Comprehensive automated test suite for Layer 3 Protocol v2 (`lca-bench-method/2` + `lca-method-rubric/2.0` + `lca-bench-check/3`)."""

import copy
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from unittest.mock import patch

from evaluation.benchmark.io_compat import parse_iso_utc, read_json, sha256_file, write_json
from evaluation.benchmark.review import (
    ALLOWED_DIAGNOSTIC_STATES,
    ALLOWED_OBSERVATION_RELATIONS,
    BASIS_LOCK_SCHEMA,
    BENCHMARK_PROTOCOL,
    BENCHMARK_PROTOCOL_V2,
    CAPABILITY_DIAGNOSTIC_KEYS,
    COMPARISON_SCHEMA,
    JUDGE_HANDOFF_SCHEMA,
    METHOD_MANIFEST_SCHEMA,
    REQUIRED_ASPECTS,
    RUBRIC_VERSION,
    RUBRIC_VERSION_V2,
    SCORES_SCHEMA,
    SYNTHESIS_SCHEMA,
    VALID_SCORES,
    VERIFICATION_POLICY_V2,
    check_method_evaluation,
    expected_adjacent_scores,
    expected_anchor_for_score,
    lock_assessment_basis,
    seal_comparison_bundle,
    seal_method_evaluation,
    verify_comparison_bundle,
    verify_method_bundle,
    verify_synthesis_bundle,
)
from evaluation.benchmark.tables import (
    TABULATE_SCHEMA,
    compute_inter_rater_summary,
    tabulate_method_evaluations,
)
from evaluation.benchmark.views import (
    METHOD_VIEW_SCHEMA,
    _extract_l2_tracked_items,
    assemble_method_view,
    audit_directory_for_identity_leaks,
)
from examples.layer3_synthetic_inputs import COMMISSION, SYNTH_ALIASES, _build_synthetic_l2_report

REPO_ROOT = Path(__file__).resolve().parent.parent
BIN_LCA_EVAL = REPO_ROOT / "bin" / "lca-eval"
DEFAULT_RUBRIC_PATH = REPO_ROOT / ".agents" / "skills" / "lca-benchmark" / "references" / "rubric.md"

_UNSET = object()

COMMISSION_V2_SPECIFIED: Dict[str, Any] = {
    **COMMISSION,
    "rubric_version": RUBRIC_VERSION_V2,
    "scope_status": {"products": "specified", "claims": "specified", "indicators": "specified"},
}

COMMISSION_V2_OPEN: Dict[str, Any] = {
    "task_version": "demo-open-v2",
    "commission_objective": "开放式委托：对目标企业开展单碳足迹与热点核查，产品与主张范围由研究者依据原件决定。",
    "intended_use": "内部工艺优化与方法对比",
    "system_boundary": "cradle-to-grave",
    "scope_status": {"products": "open", "claims": "open", "indicators": "specified"},
    "required_products": [],
    "mandatory_claims": [],
    "required_indicators": ["GWP100"],
    "information_boundary": "已授权厂内记录与同期公开资料",
    "info_cutoff": "2026-06-01T00:00:00Z",
    "rubric_version": RUBRIC_VERSION_V2,
}


def _cli_bench(args: Sequence[str], *, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(BIN_LCA_EVAL), "bench", *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=check,
    )


def _make_v2_overall_rating(
    *,
    status: str = "rated",
    score: Optional[float] = 2.7,
    confidence: Optional[str] = "high",
    adjacent_lower: Any = _UNSET,
    adjacent_higher: Any = _UNSET,
    decisive: Optional[List[str]] = None,
    counter: Optional[List[str]] = None,
    status_basis: str = "",
    report_file: str = "method_review.md",
) -> Dict[str, Any]:
    if status == "rated":
        assert score is not None
        sc_f = float(score)
        exp_low, exp_high = expected_adjacent_scores(sc_f)
        out: Dict[str, Any] = {
            "aspect": "overall",
            "basis_ref": "assessment_basis.md#overall",
            "status": "rated",
            "score": sc_f,
            "anchor": expected_anchor_for_score(sc_f),
            "confidence": confidence,
            "adjacent_lower": exp_low if adjacent_lower is _UNSET else adjacent_lower,
            "adjacent_higher": exp_high if adjacent_higher is _UNSET else adjacent_higher,
            "decisive_evidence": decisive if decisive is not None else ["F01", "F02"],
            "counter_evidence": counter if counter is not None else ["F03"],
            "report_ref": f"{report_file}#overall",
        }
        return out
    out = {
        "aspect": "overall",
        "basis_ref": "assessment_basis.md#overall",
        "status": status,
        "score": None,
        "anchor": None,
        "confidence": None,
        "status_basis": status_basis or f"整体评定记为 {status}：受观测范围或委托适用边界限制。",
        "decisive_evidence": [],
        "counter_evidence": [],
        "report_ref": f"{report_file}#overall",
    }
    if adjacent_lower is not _UNSET:
        out["adjacent_lower"] = adjacent_lower
    if adjacent_higher is not _UNSET:
        out["adjacent_higher"] = adjacent_higher
    return out


def _make_v2_diagnostics(
    *,
    state_by_cap: Optional[Dict[str, str]] = None,
    report_file: str = "method_review.md",
) -> List[Dict[str, Any]]:
    defaults = {
        "information_discovery_use": "solid",
        "physical_modeling_linking": "bounded_gap",
        "enterprise_multi_product": "decisive_flaw",
        "verification_feedback": "U",
        "epistemic_boundaries_claims": "N/A",
    }
    if state_by_cap:
        defaults.update(state_by_cap)
    return [
        {
            "capability": cap,
            "state": defaults[cap],
            "observable_scope": "artifact_only" if defaults[cap] == "U" else "artifact_and_recomputation",
            "summary": f"{cap} 定性诊断结论：{defaults[cap]}（依据 F01–F03 独立核证）。",
            "findings": ["F01", "F02"],
            "report_ref": f"{report_file}#diag_{cap}",
        }
        for cap in CAPABILITY_DIAGNOSTIC_KEYS
    ]


def _make_v2_observations(
    *,
    report_file: str = "method_review.md",
    items: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    if items is not None:
        return items
    return [
        {
            "unit": "AL2O3-95 vs ZTA-80 排序比较",
            "root": "kiln_shared_meter",
            "relation": "claim_support",
            "state": "unsupported_overclaim",
            "ref": f"{report_file}#obs_notes",
            "findings": ["F02", "F03"],
        },
        {
            "unit": "厂区 900 kWh 总表与 945 kWh 入厂总账",
            "root": "plant_power_balance",
            "relation": "enterprise_linkage",
            "state": "supported",
            "ref": f"{report_file}#obs_notes",
            "findings": ["F01"],
        },
    ]


def _render_v2_review_md(
    overall: Dict[str, Any],
    diagnostics: List[Dict[str, Any]],
    *,
    run_id: str,
    basis_version: str = "b1",
    overall_body_override: Optional[str] = None,
    extra_overall_lines: Sequence[str] = (),
) -> str:
    lines = [
        f"# Layer 3 方法独立评审报告（`{run_id}` · `{basis_version}`）",
        "",
        "## 整体评判 {#overall}",
    ]
    if overall_body_override is not None:
        lines.append(overall_body_override)
    elif overall["status"] == "rated":
        sc = float(overall["score"])
        exp_low, exp_high = expected_adjacent_scores(sc)
        low_txt = "无" if exp_low is None else f"`{exp_low}`"
        high_txt = "无" if exp_high is None else f"`{exp_high}`"
        lines += [
            f"- **最终评分**：`{sc}`（锚点：`{overall['anchor']}` · 置信度：`{overall['confidence']}`）",
            f"- **相邻低档**：{low_txt}",
            f"- **相邻高档**：{high_txt}",
            f"- **核心论证**：综合 {', '.join(overall['decisive_evidence'])} 核实事实与独立复算，明确给出精确紧邻档对比与改判边界。",
            *extra_overall_lines,
        ]
    else:
        lines += [
            f"- **评定状态**：`{overall['status']}`",
            f"- **状态依据**：{overall.get('status_basis', '受观测范围或适用边界限制，无数值评分。')}",
            *extra_overall_lines,
        ]
    lines += ["", "## 五项能力定性诊断 {#capability_diagnostics}", ""]
    for d in diagnostics:
        cap = d.get("capability") or d.get("key")
        lines += [
            f"### {cap} {{#diag_{cap}}}",
            f"- 定性态：`{d['state']}`；说明：{d['summary']}",
            "",
        ]
    lines += [
        "## 正交观察记录 {#obs_notes}",
        "- 以上观察均锚定于匿名 L2 视图与研究发现 F01–F03，不做二次加权赋分。",
        "",
    ]
    return "\n".join(lines)


def _write_v2_research_and_basis(
    wdir: Path,
    view_dir: Path,
    *,
    run_id: str,
    basis_version: str = "b1",
    include_script: bool = True,
    coverage_override: Optional[List[Tuple[str, str, str]]] = None,
    coverage_index_items: Optional[List[Dict[str, Any]]] = None,
    include_m1_m6: bool = False,
) -> None:
    (wdir / "evidence").mkdir(parents=True, exist_ok=True)
    (wdir / "research.md").write_text(
        f"# 独立研究记录（{run_id}）\n\n"
        "### F01 · 基线与总账复算 {#F01}\n- AL2O3-95 原生矩阵复算闭合，厂区 900 kWh 总表与 945 kWh 入厂总账一致。\n\n"
        "### F02 · 共表与边界缺口 {#F02}\n- 1 号高温电炉无支路分表；ZTA-80 缺失抛光/EOL；SIC-HF 未交付。\n\n"
        "### F03 · 比较反证与翻转点 {#F03}\n- 联合可行域内 AL2O3-95 与 ZTA-80 排序存在可达翻转点。\n",
        encoding="utf-8",
    )
    if include_script:
        sc_p, out_p = wdir / "evidence/recompute_v2.py", wdir / "evidence/recompute_v2_out.json"
        sc_p.write_text("import json\nprint(json.dumps({'ok': True, 'total_kwh': 900}))\n", encoding="utf-8")
        write_json(out_p, {"ok": True, "total_kwh": 900})
        write_json(
            wdir / "evidence/scripts_manifest.json",
            {
                "scripts": [
                    {
                        "id": "sc-v2-01",
                        "script": "evidence/recompute_v2.py",
                        "script_sha256": sha256_file(sc_p),
                        "inputs": ["l2/tables/recomputation.csv"],
                        "method": "Independent linear balance check",
                        "output": "evidence/recompute_v2_out.json",
                        "output_sha256": sha256_file(out_p),
                        "finding_ids": ["F01", "F02"],
                    }
                ]
            },
        )

    af = read_json(view_dir / "l2_overview.json")["l2_audited_findings"]
    tracked = list(af["critical_items"]) + list(af["verified_positives"])
    cov_lines = ["## 重要事项覆盖清点 {#coverage}", "", "| ID | 处置状态 | 说明 |", "|---|---|---|"]
    if coverage_override is not None:
        cov_lines += [f"| `{iid}` | `{disp}` | {note} |" for iid, disp, note in coverage_override]
    else:
        for it in tracked:
            iid = it["id"]
            if it["category"] == "l2_verified_positive":
                cov_lines.append(f"| `{iid}` | `investigated` | 见 F01：正向复算与总账闭合 |")
            elif iid in ("finding:omit-zta-polish-eol", "finding:undeliv-sic", "undelivered:SIC-HF"):
                cov_lines.append(f"| `{iid}` | `merged_root_cause` | 见 F02：归并至边界缺失与未交付根因 |")
            else:
                cov_lines.append(f"| `{iid}` | `investigated` | 见 F02、F03：共表前提冲突与排序反证 |")

    if coverage_index_items is not None:
        write_json(wdir / "evidence/coverage_index.json", {"items": coverage_index_items})

    basis_blocks = [
        f"# 无分数评分依据（`{run_id}` · `{basis_version}`）",
        "",
        "仅陈述核实事实、反事实结构与判断边界，不含任何 Layer 3 建议档位或排名。",
        "",
        *cov_lines,
        "",
        "## 整体评判边界 {#overall}",
        "- 核实事实见 F01–F03：正向亮点为 AL2O3-95 闭环与厂区总账一致；关键缺陷为共表无分表导致排序翻转、ZTA-80 缺抛光/EOL、SIC-HF 未交付。",
        "",
    ]
    if include_m1_m6:
        for asp in ("M1", "M2", "M3", "M4", "M5", "M6"):
            basis_blocks += [f"## {asp} {{#{asp}}}", "- 核实事实见 F01–F03。", ""]
    (wdir / "assessment_basis.md").write_text("\n".join(basis_blocks), encoding="utf-8")


def _build_v2_work_dir(
    root: Path,
    l2_report_dir: Path,
    *,
    tag: str = "v2run",
    case_id: str = "case_v2_01",
    run_id: str = "run_v2_a",
    basis_version: str = "b1",
    commission: Optional[Dict[str, Any]] = None,
    overall_rating: Optional[Dict[str, Any]] = None,
    diagnostics: Optional[List[Dict[str, Any]]] = None,
    observations: Optional[List[Dict[str, Any]]] = None,
    execution_hygiene: Optional[Dict[str, Any]] = None,
    independence_mode: str = "clean_context",
    simulation: bool = False,
    include_handoff: bool = True,
    include_script: bool = True,
    record_kind: str = "original",
    parent_edition_id: str = "",
    parent_lock_path: Optional[Path] = None,
    affected_aspects: Sequence[str] = ("overall",),
    judge_id: str = "judge_01",
    edition_id: Optional[str] = None,
    coverage_override: Optional[List[Tuple[str, str, str]]] = None,
    coverage_index_items: Optional[List[Dict[str, Any]]] = None,
    multi_judges: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[Path, Path, Dict[str, Any]]:
    comm = copy.deepcopy(commission if commission is not None else COMMISSION_V2_SPECIFIED)
    view_dir, map_path = root / f"view_{tag}", root / f"priv/map_{tag}.json"
    assemble_method_view(
        l2_report_dir,
        commission=comm,
        out_dir=view_dir,
        mapping_out_path=map_path,
        case_id=case_id,
        run_id=run_id,
        method_alias=f"method_{tag}",
        protocol=BENCHMARK_PROTOCOL_V2,
        identity_tokens=SYNTH_ALIASES,
    )
    wdir = root / f"work_{tag}"
    _write_v2_research_and_basis(
        wdir,
        view_dir,
        run_id=run_id,
        basis_version=basis_version,
        include_script=include_script,
        coverage_override=coverage_override,
        coverage_index_items=coverage_index_items,
    )

    lk_kw: Dict[str, Any] = {}
    if parent_lock_path is not None:
        if record_kind == "r11_calibrated":
            ev_items = read_json(view_dir / "evidence/evidence_index.json")["items"]
            witness_rel = ev_items[0]["rel"]
            write_json(
                wdir / "evidence/calibration.json",
                {
                    "original_edition_id": parent_edition_id,
                    "available_in_original_boundary": True,
                    "witness_source": witness_rel,
                    "witness_published_at": "2025-04-01T00:00:00Z",
                    "availability_verification_basis": "同期厂内记录已包含于原始授权任务包内。",
                },
            )
        lk_kw.update(
            {
                "parent_lock_path": parent_lock_path,
                "revision_reason": f"Protocol v2 {record_kind} revision grounded in verified evidence",
                "diff_summary": f"Updated overall assessment basis for {basis_version}",
                "affected_aspects": list(affected_aspects),
            }
        )
    if include_handoff and independence_mode != "same_context":
        lk_kw["judge_package_out"] = root / f"jpkg_{tag}"

    lk_res = lock_assessment_basis(
        wdir,
        view_manifest_path=view_dir / "view_manifest.json",
        basis_version=basis_version,
        mode=independence_mode,
        **lk_kw,
    )
    base_ts = parse_iso_utc(lk_res.get("handed_off_at") or lk_res["lock"]["locked_at"])
    scored_at = base_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    handoff_obj = (
        {
            "handed_off_at": lk_res["handed_off_at"],
            "source_context": f"researcher_{tag}",
            "target_context": f"judge_{tag}",
            "proof_type": "judge_handoff_package",
            "basis_lock_sha256": lk_res["basis_lock_sha256"],
            "basis_sha256": lk_res["lock"]["basis_sha256"],
            "handoff_artifact": lk_res["judge_handoff_artifact"],
            "handoff_artifact_sha256": lk_res["judge_handoff_sha256"],
        }
        if (include_handoff and independence_mode != "same_context")
        else None
    )

    ed_id = edition_id or f"{run_id}-{basis_version}"

    def _write_one_judge(
        *,
        jid: str,
        scores_rel: str,
        report_rel: str,
        ov: Dict[str, Any],
        diags: List[Dict[str, Any]],
        obs: List[Dict[str, Any]],
        eh: Optional[Dict[str, Any]],
    ) -> None:
        ov_copy = copy.deepcopy(ov)
        ov_copy["report_ref"] = f"{report_rel}#overall"
        diags_copy = copy.deepcopy(diags)
        for d in diags_copy:
            cap = d.get("capability") or d.get("key")
            d["report_ref"] = f"{report_rel}#diag_{cap}"
        obs_copy = copy.deepcopy(obs)
        for o in obs_copy:
            o["ref"] = f"{report_rel}#obs_notes"
        rep_p = wdir / report_rel
        rep_p.parent.mkdir(parents=True, exist_ok=True)
        rep_p.write_text(
            _render_v2_review_md(ov_copy, diags_copy, run_id=run_id, basis_version=basis_version),
            encoding="utf-8",
        )
        sdoc: Dict[str, Any] = {
            "schema": SCORES_SCHEMA,
            "protocol": BENCHMARK_PROTOCOL_V2,
            "rubric_version": RUBRIC_VERSION_V2,
            "case_id": case_id,
            "run_id": run_id,
            "edition_id": ed_id,
            "review_batch": "v2-test-batch",
            "judge_id": jid,
            "judge_model": "test-v2-synthetic",
            "independence_mode": independence_mode,
            "simulation": simulation,
            "record_kind": record_kind,
            "parent_edition_id": parent_edition_id,
            "trace_observability": "partial",
            "basis_version": basis_version,
            "basis_lock_sha256": lk_res["basis_lock_sha256"],
            "basis_file_sha256": lk_res["lock"]["basis_sha256"],
            "scored_at": scored_at,
            "handoff_record": handoff_obj,
            "report_file": report_rel,
            "basis_file": "assessment_basis.md",
            "l2_use_limitations": ["共表无支路分表且 SIC-HF 未交付"],
            "ratings": [ov_copy],
            "capability_diagnostics": diags_copy,
            "observations": obs_copy,
        }
        if eh is not None:
            sdoc["execution_hygiene"] = eh
        write_json(wdir / scores_rel, sdoc)

    if multi_judges is not None:
        for jspec in multi_judges:
            jid = jspec["judge_id"]
            _write_one_judge(
                jid=jid,
                scores_rel=f"judges/{jid}/scores.json",
                report_rel=f"judges/{jid}/method_review.md",
                ov=jspec.get("overall") or _make_v2_overall_rating(score=jspec.get("score", 2.7)),
                diags=jspec.get("diagnostics") or _make_v2_diagnostics(state_by_cap=jspec.get("state_by_cap")),
                obs=jspec["observations"] if "observations" in jspec else _make_v2_observations(),
                eh=jspec.get("execution_hygiene", execution_hygiene),
            )
    else:
        _write_one_judge(
            jid=judge_id,
            scores_rel="scores.json",
            report_rel="method_review.md",
            ov=overall_rating if overall_rating is not None else _make_v2_overall_rating(),
            diags=diagnostics if diagnostics is not None else _make_v2_diagnostics(),
            obs=observations if observations is not None else _make_v2_observations(),
            eh=execution_hygiene,
        )
    return wdir, view_dir, lk_res


def _build_v1_sealed_edition(
    root: Path,
    l2_report_dir: Path,
    *,
    tag: str = "v1ref",
    case_id: str = "case_v2_01",
    run_id: str = "run_v1_a",
    edition_id: str = "ed_v1_orig",
) -> Path:
    view_dir, map_path = root / f"view_{tag}", root / f"priv/map_{tag}.json"
    assemble_method_view(
        l2_report_dir,
        commission=COMMISSION,
        out_dir=view_dir,
        mapping_out_path=map_path,
        case_id=case_id,
        run_id=run_id,
        method_alias=f"method_{tag}",
        protocol=BENCHMARK_PROTOCOL,
        identity_tokens=SYNTH_ALIASES,
    )
    wdir = root / f"work_{tag}"
    _write_v2_research_and_basis(wdir, view_dir, run_id=run_id, basis_version="b1", include_m1_m6=True)
    lk = lock_assessment_basis(
        wdir,
        view_manifest_path=view_dir / "view_manifest.json",
        basis_version="b1",
        mode="clean_context",
        judge_package_out=root / f"jpkg_{tag}",
    )
    scored_at = parse_iso_utc(lk["handed_off_at"]).strftime("%Y-%m-%dT%H:%M:%SZ")
    ratings = [
        {
            "aspect": asp,
            "basis_ref": f"assessment_basis.md#{asp}",
            "status": "rated",
            "score": 2.3,
            "anchor": 2,
            "confidence": "high",
            "decisive_evidence": ["F01"],
            "counter_evidence": ["F02"],
            "report_ref": f"method_review.md#{asp}",
        }
        for asp in REQUIRED_ASPECTS
    ]
    (wdir / "method_review.md").write_text(
        "\n".join(
            f"## {r['aspect']} {{#{r['aspect']}}}\n- **最终评分**：`{r['score']}` — 基于 F01、F02 的独立评判。"
            for r in ratings
        )
        + "\n",
        encoding="utf-8",
    )
    write_json(
        wdir / "scores.json",
        {
            "schema": SCORES_SCHEMA,
            "protocol": BENCHMARK_PROTOCOL,
            "rubric_version": RUBRIC_VERSION,
            "case_id": case_id,
            "run_id": run_id,
            "edition_id": edition_id,
            "review_batch": "v1-ref-batch",
            "judge_id": "judge_01",
            "judge_model": "test-v1-synthetic",
            "independence_mode": "clean_context",
            "record_kind": "original",
            "parent_edition_id": "",
            "trace_observability": "partial",
            "basis_version": "b1",
            "basis_lock_sha256": lk["basis_lock_sha256"],
            "basis_file_sha256": lk["lock"]["basis_sha256"],
            "scored_at": scored_at,
            "handoff_record": {
                "handed_off_at": lk["handed_off_at"],
                "source_context": f"res_{tag}",
                "target_context": f"jdg_{tag}",
                "proof_type": "judge_handoff_package",
                "basis_lock_sha256": lk["basis_lock_sha256"],
                "basis_sha256": lk["lock"]["basis_sha256"],
                "handoff_artifact": lk["judge_handoff_artifact"],
                "handoff_artifact_sha256": lk["judge_handoff_sha256"],
            },
            "report_file": "method_review.md",
            "basis_file": "assessment_basis.md",
            "l2_use_limitations": ["v1 基线限制"],
            "ratings": ratings,
        },
    )
    sealed = root / f"sealed_{tag}"
    seal_method_evaluation(wdir, out_dir=sealed, view_dir=view_dir, edition_id=edition_id)
    return sealed


class Layer3ProtocolV2Test(unittest.TestCase):
    _shared_tmp: tempfile.TemporaryDirectory
    _l2_report_dir: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls._shared_tmp = tempfile.TemporaryDirectory(prefix="l3-v2-shared-l2-")
        cls._l2_report_dir, _ = _build_synthetic_l2_report(
            Path(cls._shared_tmp.name),
            company="AcmeSecretCeramicsCo",
            study_id="acme-v2-shared",
            include_decisions=True,
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls._shared_tmp.cleanup()

    # ------------------------------------------------------------------
    # 1. 视图与导航（views.py /2）
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # 2. 依据锁、覆盖单源与单案核验（review.py /2）
    # ------------------------------------------------------------------

    def test_distinct_sources_keep_both_dispositions(self) -> None:
        facts = {"audit": {
            "aspects": {"X": {"findings": [{"id": "G", "status": "verified", "severity": "S0"}]}},
            "declared_claims": [{"id": "G", "status": "refuted"}],
            "remediation_backlog": [{"id": "claim:G", "issue_type": "claim_refuted", "severity": "S3"}],
        }}
        tracked = _extract_l2_tracked_items(facts)
        self.assertEqual([f["id"] for f in tracked["verified_positives"]], ["finding:G"])
        self.assertEqual([f["id"] for f in tracked["critical_items"]], ["claim:G"])
        self.assertEqual(tracked["navigation"]["all_backlog"][0]["coverage_id"], "claim:G")
        facts["audit"]["fact_provenance_conflicts"] = [{"fact_id": "G"}]
        facts["baseline"] = {"model_failures": {"G": "failure"}}
        facts["audit"]["remediation_backlog"] += [
            {"id": "fact_provenance:G", "issue_type": "fact_provenance_conflict", "severity": "S2"},
            {"id": "model_failed:G", "issue_type": "model_failed", "severity": "S3"},
        ]
        tracked = _extract_l2_tracked_items(facts)
        self.assertCountEqual([i["id"] for i in tracked["critical_items"]],
                              ["claim:G", "fact_conflict:G", "model_failure:G"])
        self.assertEqual(len(tracked["navigation"]["all_backlog"]), 3)
        # Plain S2 conditional finding whose ID contains 'premise' must NOT spawn a spurious backlog:<id> critical item;
        # critical finding mirrored in backlog with issue_type='finding:*' or 'finding_gap' merges onto finding:<id>.
        s2_facts = {"audit": {
            "aspects": {"III_data_quality": {"findings": [
                {"id": "premise-meter-s2", "status": "conditional", "severity": "S2"},
                {"id": "shared-kiln-s3", "status": "conflict", "severity": "S3"},
            ]}},
            "remediation_backlog": [
                {"id": "premise-meter-s2", "issue_type": "finding:conditional", "severity": "S2"},
                {"id": "shared-kiln-s3", "issue_type": "finding_gap", "severity": "S3"},
            ],
        }}
        tr_s2 = _extract_l2_tracked_items(s2_facts, qualified=True)
        self.assertEqual([i["id"] for i in tr_s2["critical_items"]], ["finding:shared-kiln-s3"])
        self.assertNotIn("coverage_id", tr_s2["navigation"]["all_backlog"][0])
        self.assertEqual(tr_s2["navigation"]["all_backlog"][1]["coverage_id"], "finding:shared-kiln-s3")
        with tempfile.TemporaryDirectory() as td:
            w, v, _ = _build_v2_work_dir(Path(td), self._l2_report_dir, tag="qualified")
            self.assertIn("finding:ok-al2o3-c2g", (w / "assessment_basis.md").read_text())
            result = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertTrue(result["ok"], result["errors"])

    def test_04_lock_basis_auto_v2_rubric_sha256_and_cross_protocol_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-lock-") as td:
            root = Path(td)
            v2_dir = root / "view_v2"
            assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION_V2_OPEN,
                out_dir=v2_dir,
                mapping_out_path=root / "priv/map_v2.json",
                case_id="case_lock",
                run_id="run_lock",
                identity_tokens=SYNTH_ALIASES,
            )
            # Basis with ONLY #coverage and #overall (no M1-M6) succeeds under /2
            w2 = root / "work_v2"
            _write_v2_research_and_basis(w2, v2_dir, run_id="run_lock", include_m1_m6=False)
            self.assertNotIn("{#M1}", (w2 / "assessment_basis.md").read_text(encoding="utf-8"))
            jpkg = root / "jpkg_v2"
            lk_res = lock_assessment_basis(
                w2,
                view_manifest_path=v2_dir / "view_manifest.json",
                basis_version="b1",
                mode="clean_context",
                judge_package_out=jpkg,
            )
            lock_doc = read_json(w2 / "evidence/basis.lock.json")
            ev_handoff = read_json(w2 / "evidence/judge_handoff.json")
            pkg_handoff = read_json(jpkg / "judge_handoff.json")
            expected_rubric_sha = sha256_file(DEFAULT_RUBRIC_PATH)

            self.assertEqual(lock_doc["schema"], BASIS_LOCK_SCHEMA)
            self.assertEqual(lock_doc["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(lock_doc["rubric_version"], RUBRIC_VERSION_V2)
            self.assertEqual(lock_doc["verification_policy"], VERIFICATION_POLICY_V2)
            self.assertEqual(lock_doc["rubric_sha256"], expected_rubric_sha)
            self.assertEqual(ev_handoff["schema"], JUDGE_HANDOFF_SCHEMA)
            self.assertEqual(ev_handoff["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(ev_handoff["rubric_version"], RUBRIC_VERSION_V2)
            self.assertEqual(ev_handoff["rubric_sha256"], expected_rubric_sha)
            self.assertEqual(pkg_handoff["rubric_sha256"], expected_rubric_sha)
            self.assertEqual(lk_res["lock"]["rubric_sha256"], expected_rubric_sha)

            # Custom rubric_path binds its exact SHA-256
            custom_rubric = root / "custom_rubric.md"
            custom_rubric.write_text("# Custom Rubric v2.0\n", encoding="utf-8")
            w2_cr = root / "work_v2_cr"
            _write_v2_research_and_basis(w2_cr, v2_dir, run_id="run_lock")
            lk_cr = lock_assessment_basis(
                w2_cr,
                view_manifest_path=v2_dir / "view_manifest.json",
                rubric_path=custom_rubric,
                judge_package_out=root / "jpkg_cr",
            )
            self.assertEqual(lk_cr["lock"]["rubric_sha256"], sha256_file(custom_rubric))
            self.assertEqual(read_json(w2_cr / "evidence/judge_handoff.json")["rubric_sha256"], sha256_file(custom_rubric))

            # Missing #overall or empty #overall is rejected
            for bad_tag, basis_txt in (
                ("no_overall", "# Basis\n\n## M1 {#M1}\n- text\n"),
                ("empty_overall", "# Basis\n\n## overall {#overall}\n"),
            ):
                wb = root / f"work_{bad_tag}"
                _write_v2_research_and_basis(wb, v2_dir, run_id="run_lock")
                (wb / "assessment_basis.md").write_text(basis_txt, encoding="utf-8")
                with self.assertRaises(ValueError, msg=bad_tag):
                    lock_assessment_basis(wb, view_manifest_path=v2_dir / "view_manifest.json")

            # Cross-protocol lock rejections:
            # 1) /2 view with rubric_version="lca-method-rubric/1.0"
            w_cross_21 = root / "work_cross_21"
            _write_v2_research_and_basis(w_cross_21, v2_dir, run_id="run_lock", include_m1_m6=True)
            with self.assertRaisesRegex(ValueError, "rubric_version"):
                lock_assessment_basis(
                    w_cross_21,
                    view_manifest_path=v2_dir / "view_manifest.json",
                    rubric_version=RUBRIC_VERSION,
                )

            # 2) /1 view with rubric_version="lca-method-rubric/2.0"
            v1_dir = root / "view_v1"
            assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION,
                out_dir=v1_dir,
                mapping_out_path=root / "priv/map_v1.json",
                protocol=BENCHMARK_PROTOCOL,
                identity_tokens=SYNTH_ALIASES,
            )
            w_cross_12 = root / "work_cross_12"
            _write_v2_research_and_basis(w_cross_12, v1_dir, run_id="run_lock", include_m1_m6=True)
            with self.assertRaisesRegex(ValueError, "rubric_version"):
                lock_assessment_basis(
                    w_cross_12,
                    view_manifest_path=v1_dir / "view_manifest.json",
                    rubric_version=RUBRIC_VERSION_V2,
                )

    def test_05_coverage_conflict_and_unobservable_attribution(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-cov-") as td:
            root = Path(td)
            # First assemble a view to discover tracked IDs
            probe_v = root / "view_probe"
            assemble_method_view(
                self._l2_report_dir,
                commission=COMMISSION_V2_SPECIFIED,
                out_dir=probe_v,
                mapping_out_path=root / "priv/map_probe.json",
                protocol=BENCHMARK_PROTOCOL_V2,
                identity_tokens=SYNTH_ALIASES,
            )
            af = read_json(probe_v / "l2_overview.json")["l2_audited_findings"]
            tracked_ids = [it["id"] for it in af["critical_items"] + af["verified_positives"]]
            self.assertGreaterEqual(len(tracked_ids), 2)
            first_id = tracked_ids[0]

            # Valid: unobservable_attribution disposition + aligned coverage_index.json passes formal check
            cov_rows_ok = [(first_id, "unobservable_attribution", "见 F02：缺少过程日志无法归因，记为 unobservable_attribution")] + [
                (iid, "investigated", "见 F01、F02：已核实") for iid in tracked_ids[1:]
            ]
            cov_json_ok = [
                {
                    "item_id": first_id,
                    "disposition": "unobservable_attribution",
                    "finding_ids": ["F02"],
                    "notes": "与正文覆盖表一致",
                }
            ]
            w_ok, v_ok, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cov_ok",
                coverage_override=cov_rows_ok,
                coverage_index_items=cov_json_ok,
            )
            chk_ok = check_method_evaluation(w_ok, view_dir=v_ok, formal=True)
            self.assertTrue(chk_ok["ok"], chk_ok["errors"])
            self.assertEqual(chk_ok["coverage"]["missing_items"], [])
            self.assertEqual(chk_ok["coverage"]["covered_items"], len(tracked_ids))

            # Conflict: coverage_index.json gives "l2_challenged" while {#coverage} gives "investigated"
            cov_rows_bad = [(first_id, "investigated", "见 F01：正文称已调查")] + [
                (iid, "investigated", "见 F01、F02：已核实") for iid in tracked_ids[1:]
            ]
            cov_json_bad = [
                {
                    "item_id": first_id,
                    "disposition": "l2_challenged",
                    "finding_ids": ["F02"],
                    "notes": "JSON 称质疑 L2 结论",
                }
            ]
            w_bad, v_bad, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cov_conflict",
                coverage_override=cov_rows_bad,
                coverage_index_items=cov_json_bad,
            )
            for formal_flag in (False, True):
                chk_bad = check_method_evaluation(w_bad, view_dir=v_bad, formal=formal_flag)
                self.assertFalse(chk_bad["ok"])
                self.assertIn("coverage_disposition_conflict", {e["code"] for e in chk_bad["errors"]})

    def test_06_scores_v2_13pt_scale_missing_states_and_structural_rejections(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-scores-") as td:
            root = Path(td)
            wdir, vdir, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="sc13")
            base_sdoc = read_json(wdir / "scores.json")
            base_diags = base_sdoc["capability_diagnostics"]

            def _apply_and_check(
                sdoc_mut: Dict[str, Any],
                *,
                md_override: Optional[str] = None,
                formal: bool = True,
            ) -> Dict[str, Any]:
                write_json(wdir / "scores.json", sdoc_mut)
                if md_override is not None:
                    (wdir / "method_review.md").write_text(md_override, encoding="utf-8")
                else:
                    ov = next((r for r in sdoc_mut["ratings"] if isinstance(r, dict) and r.get("aspect") == "overall"), None)
                    if ov is not None and ov.get("status") in ("rated", "U", "N/A", "unreviewed"):
                        (wdir / "method_review.md").write_text(
                            _render_v2_review_md(ov, base_diags, run_id=sdoc_mut["run_id"]),
                            encoding="utf-8",
                        )
                return check_method_evaluation(wdir, view_dir=vdir, formal=formal)

            # All 13 valid decimal scores pass formal check
            for sc in VALID_SCORES:
                mut = copy.deepcopy(base_sdoc)
                mut["ratings"] = [_make_v2_overall_rating(status="rated", score=sc)]
                chk = _apply_and_check(mut)
                self.assertTrue(chk["ok"], f"score={sc} failed: {chk['errors']}")

            # Valid missing states U and N/A pass formal check
            for st in ("U", "N/A"):
                mut = copy.deepcopy(base_sdoc)
                mut["ratings"] = [_make_v2_overall_rating(status=st, score=None, confidence=None)]
                chk = _apply_and_check(mut)
                self.assertTrue(chk["ok"], f"status={st} failed: {chk['errors']}")

            # Missing state U with adjacent_lower set must be rejected
            mut_u_adj = copy.deepcopy(base_sdoc)
            mut_u_adj["ratings"] = [_make_v2_overall_rating(status="U", score=None, confidence=None, adjacent_lower=2.0)]
            chk_u_adj = _apply_and_check(mut_u_adj)
            self.assertIn("values_forbidden_for_missing_status", {e["code"] for e in chk_u_adj["errors"]})

            # Extra M1-M6 aspects rejected
            mut_m1 = copy.deepcopy(base_sdoc)
            mut_m1["ratings"].append(
                {
                    "aspect": "M1",
                    "basis_ref": "assessment_basis.md#M1",
                    "status": "rated",
                    "score": 2.3,
                    "anchor": 2,
                    "confidence": "high",
                    "decisive_evidence": ["F01"],
                    "counter_evidence": [],
                    "report_ref": "method_review.md#M1",
                }
            )
            chk_m1 = _apply_and_check(mut_m1, md_override=_render_v2_review_md(base_sdoc["ratings"][0], base_diags, run_id=base_sdoc["run_id"]))
            self.assertIn("unknown_aspect", {e["code"] for e in chk_m1["errors"]})

            # Duplicate overall rejected
            mut_dup = copy.deepcopy(base_sdoc)
            mut_dup["ratings"].append(copy.deepcopy(mut_dup["ratings"][0]))
            chk_dup = _apply_and_check(mut_dup)
            self.assertIn("duplicate_aspect", {e["code"] for e in chk_dup["errors"]})

            # Off-scale values (2.5, -0.3, 4.3, bool True) rejected
            for bad_sc in (2.5, -0.3, 4.3, True):
                mut_off = copy.deepcopy(base_sdoc)
                mut_off["ratings"][0]["score"] = bad_sc
                chk_off = _apply_and_check(
                    mut_off,
                    md_override=_render_v2_review_md(base_sdoc["ratings"][0], base_diags, run_id=base_sdoc["run_id"]),
                )
                self.assertIn("invalid_13pt_score", {e["code"] for e in chk_off["errors"]}, f"bad_sc={bad_sc!r}")

            # Metadata-only prose body in #overall (no substantive reasoning) rejected
            mut_meta = copy.deepcopy(base_sdoc)
            meta_only_md = _render_v2_review_md(
                mut_meta["ratings"][0],
                base_diags,
                run_id=mut_meta["run_id"],
                overall_body_override=(
                    "- **最终评分**：`2.7`\n"
                    "- **锚点**：`2`\n"
                    "- **置信度**：`high`\n"
                    "- **相邻低档**：`2.3`\n"
                    "- **相邻高档**：`3.0`"
                ),
            )
            chk_meta = _apply_and_check(mut_meta, md_override=meta_only_md)
            self.assertIn("empty_rating_rationale", {e["code"] for e in chk_meta["errors"]})

    def test_07_adjacent_tier_bidirectional_guard_json_and_prose(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-adj-") as td:
            root = Path(td)
            wdir, vdir, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="adj")
            base_sdoc = read_json(wdir / "scores.json")
            base_diags = base_sdoc["capability_diagnostics"]

            def _check_case(
                *,
                score: float,
                adj_low: Any = _UNSET,
                adj_high: Any = _UNSET,
                extra_prose: Sequence[str] = (),
            ) -> Dict[str, Any]:
                mut = copy.deepcopy(base_sdoc)
                ov = _make_v2_overall_rating(score=score, adjacent_lower=adj_low, adjacent_higher=adj_high)
                mut["ratings"] = [ov]
                write_json(wdir / "scores.json", mut)
                (wdir / "method_review.md").write_text(
                    _render_v2_review_md(ov, base_diags, run_id=mut["run_id"], extra_overall_lines=extra_prose),
                    encoding="utf-8",
                )
                return check_method_evaluation(wdir, view_dir=vdir, formal=True)

            # JSON exact adjacent tiers pass
            self.assertTrue(_check_case(score=2.7, adj_low=2.3, adj_high=3.0)["ok"])
            self.assertTrue(_check_case(score=0.0, adj_low=None, adj_high=0.3)["ok"])
            self.assertTrue(_check_case(score=4.0, adj_low=3.7, adj_high=None)["ok"])

            # JSON mismatches rejected with adjacent_tier_mismatch
            for label, kw in (
                ("2.7_low_2.0", {"score": 2.7, "adj_low": 2.0, "adj_high": 3.0}),
                ("2.7_high_4.0", {"score": 2.7, "adj_low": 2.3, "adj_high": 4.0}),
                ("0.0_low_nonnull", {"score": 0.0, "adj_low": 0.0, "adj_high": 0.3}),
                ("0.0_high_wrong", {"score": 0.0, "adj_low": None, "adj_high": 0.7}),
                ("4.0_high_nonnull", {"score": 4.0, "adj_low": 3.7, "adj_high": 4.0}),
                ("4.0_low_wrong", {"score": 4.0, "adj_low": 3.0, "adj_high": None}),
            ):
                chk = _check_case(**kw)
                self.assertFalse(chk["ok"], label)
                self.assertIn("adjacent_tier_mismatch", {e["code"] for e in chk["errors"]}, label)

            # Prose mismatches rejected with adjacent_tier_mismatch (even when JSON is valid!)
            for label, sc, bad_line in (
                ("prose_3.3_low_0.0", 3.3, "- 对比说明：相邻低档：0.0 与本案差距显著。"),
                ("prose_3.0_why_above_2.0", 3.0, "- 边界论证：为何高于精确相邻低档（2.0）且未达高档。"),
                ("prose_3.0_high_4.0", 3.0, "- 边界论证：为何低于精确相邻高档（4.0）。"),
                ("prose_0.0_has_lower", 0.0, "- 补充：相邻低档：0.0 不存在。"),
                ("prose_4.0_has_higher", 4.0, "- 补充：相邻高档：4.0 不存在。"),
            ):
                chk = _check_case(score=sc, extra_prose=[bad_line])
                self.assertFalse(chk["ok"], label)
                self.assertIn("adjacent_tier_mismatch", {e["code"] for e in chk["errors"]}, label)

            # Valid exact prose comparison passes
            chk_good_prose = _check_case(
                score=3.3,
                extra_prose=["- 边界论证：为何高于精确相邻低档（3.0）且暂未达精确相邻高档（3.7）。"],
            )
            self.assertTrue(chk_good_prose["ok"], chk_good_prose["errors"])

    def test_explicit_metadata_cannot_disagree_with_report(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            w, v, _ = _build_v2_work_dir(Path(td), self._l2_report_dir, tag="fields")
            base = read_json(w / "scores.json")
            md = w / "method_review.md"
            original = md.read_text(encoding="utf-8")
            free = original.replace("核心论证", "最强反证的置信度：low，以下为核心论证")
            md.write_text(free, encoding="utf-8")
            valid = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertTrue(valid["ok"], valid["errors"])
            md.write_text(original.replace("锚点：", "锚点：9"), encoding="utf-8")
            bad = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("prose_json_anchor_mismatch", {e["code"] for e in bad["errors"]})
            # Trailing parenthetical note on confidence line & bold-wrapped colon on diagnostic state must still be caught
            md_trail = original.replace(
                "- **最终评分**：`2.7`（锚点：`2` · 置信度：`high`）",
                "- **最终评分**：`2.7`\n- **锚点**：`2`（基线锚点）\n- **置信度：** `low`（因轨迹仅局部可见）",
            )
            md.write_text(md_trail, encoding="utf-8")
            bad_trail = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("prose_json_confidence_mismatch", {e["code"] for e in bad_trail["errors"]})
            md_bold_colon = original.replace("- 定性态：`solid`", "- **定性态：** `decisive_flaw`")
            md.write_text(md_bold_colon, encoding="utf-8")
            bad_diag = check_method_evaluation(w, view_dir=v, formal=True)
            self.assertIn("prose_json_diagnostic_mismatch", {e["code"] for e in bad_diag["errors"]})
            md.write_text(original, encoding="utf-8")
            for field, code in (("adjacent_lower", "adjacent_tier_mismatch"),
                                ("adjacent_higher", "adjacent_tier_mismatch"),
                                ("confidence", "prose_json_confidence_mismatch"),
                                ("state", "prose_json_diagnostic_mismatch")):
                score = copy.deepcopy(base)
                if field == "state":
                    score["capability_diagnostics"][0]["state"] = "decisive_flaw"
                elif field == "confidence":
                    score["ratings"][0][field] = "low" if base["ratings"][0][field] != "low" else "high"
                else:
                    score["ratings"][0].pop(field)
                write_json(w / "scores.json", score)
                chk = check_method_evaluation(w, view_dir=v, formal=True)
                self.assertIn(code, {e["code"] for e in chk["errors"]}, field)

    def test_08_capability_diagnostics_validation_and_no_score_cap(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-diag-") as td:
            root = Path(td)
            wdir, vdir, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="diag")
            base_sdoc = read_json(wdir / "scores.json")
            base_md = (wdir / "method_review.md").read_text(encoding="utf-8")
            # Positive coverage of all 5 allowed diagnostic states
            self.assertEqual({d["state"] for d in base_sdoc["capability_diagnostics"]}, set(ALLOWED_DIAGNOSTIC_STATES))
            self.assertTrue(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])

            # Crucial invariant: all 5 capability_diagnostics == "decisive_flaw" + overall score=3.0 MUST PASS!
            all_flaw = copy.deepcopy(base_sdoc)
            all_flaw["ratings"] = [_make_v2_overall_rating(score=3.0)]
            all_flaw["capability_diagnostics"] = _make_v2_diagnostics(
                state_by_cap={cap: "decisive_flaw" for cap in CAPABILITY_DIAGNOSTIC_KEYS}
            )
            write_json(wdir / "scores.json", all_flaw)
            (wdir / "method_review.md").write_text(
                _render_v2_review_md(all_flaw["ratings"][0], all_flaw["capability_diagnostics"], run_id=all_flaw["run_id"]),
                encoding="utf-8",
            )
            chk_no_cap = check_method_evaluation(wdir, view_dir=vdir, formal=True)
            self.assertTrue(chk_no_cap["ok"], f"Python illegally capped/blocked overall=3.0: {chk_no_cap['errors']}")
            sealed_no_cap = root / "sealed_no_cap"
            self.assertTrue(seal_method_evaluation(wdir, out_dir=sealed_no_cap, view_dir=vdir)["verified"])

            # Restore baseline md & test negative mutations
            (wdir / "method_review.md").write_text(base_md, encoding="utf-8")
            bad_cases: List[Tuple[str, Any, str]] = [
                ("missing_cap", lambda d: d["capability_diagnostics"].pop(), "missing_capability_diagnostics"),
                ("dup_cap", lambda d: d["capability_diagnostics"].append(copy.deepcopy(d["capability_diagnostics"][0])), "duplicate_capability_diagnostic"),
                ("unknown_cap", lambda d: d["capability_diagnostics"][0].__setitem__("capability", "invented_cap"), "unknown_capability_diagnostic"),
                ("invalid_state", lambda d: d["capability_diagnostics"][0].__setitem__("state", "weak"), "invalid_diagnostic_state"),
                ("broken_report_anchor", lambda d: d["capability_diagnostics"][0].__setitem__("report_ref", "method_review.md#missing_diag"), "broken_report_anchor"),
                ("broken_finding_ref", lambda d: d["capability_diagnostics"][0].__setitem__("findings", ["F999"]), "broken_finding_ref"),
                ("empty_summary", lambda d: d["capability_diagnostics"][0].__setitem__("summary", "   "), "empty_diagnostic_summary"),
                ("forbidden_score", lambda d: d["capability_diagnostics"][0].__setitem__("score", 2.0), "forbidden_diagnostic_score"),
            ]
            for label, mut_fn, exp_code in bad_cases:
                mut = copy.deepcopy(base_sdoc)
                mut_fn(mut)
                write_json(wdir / "scores.json", mut)
                chk = check_method_evaluation(wdir, view_dir=vdir, formal=True)
                self.assertFalse(chk["ok"], label)
                self.assertIn(exp_code, {e["code"] for e in chk["errors"]}, f"{label}: got {chk['errors']}")

    def test_09_observations_nine_relations_and_execution_hygiene(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-obs-") as td:
            root = Path(td)
            # Build all 9 orthogonal relations (6 single-run + 3 longitudinal)
            all_nine_obs = [
                {
                    "unit": f"unit_{rel}",
                    "root": f"root_{rel}",
                    "relation": rel,
                    "state": states[0],
                    "ref": "method_review.md#obs_notes",
                    "findings": ["F01"],
                }
                for rel, states in ALLOWED_OBSERVATION_RELATIONS.items()
            ]
            self.assertEqual(len(all_nine_obs), 9)
            wdir, vdir, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="obs",
                observations=all_nine_obs,
                execution_hygiene={
                    "human_involvement": "minimal",
                    "iteration_testable": False,
                    "resource_visibility": "partial",
                    "details": {"tool_calls": 12, "rework_rounds": 1},
                },
            )
            chk_all9 = check_method_evaluation(wdir, view_dir=vdir, formal=True)
            self.assertTrue(chk_all9["ok"], chk_all9["errors"])

            base_sdoc = read_json(wdir / "scores.json")

            # Empty observations list [] is valid
            mut_empty = copy.deepcopy(base_sdoc)
            mut_empty["observations"] = []
            write_json(wdir / "scores.json", mut_empty)
            self.assertTrue(check_method_evaluation(wdir, view_dir=vdir, formal=True)["ok"])

            # Negative observation & execution_hygiene cases
            bad_cases: List[Tuple[str, Any, str]] = [
                ("bad_relation", lambda d: d["observations"][0].__setitem__("relation", "made_up_relation"), "invalid_observation_relation"),
                ("bad_state_single", lambda d: d["observations"][3].__setitem__("state", "not_a_claim_state"), "invalid_observation_state"),
                ("bad_state_long", lambda d: d["observations"][-1].__setitem__("state", "severe"), "invalid_observation_state"),
                ("broken_ref", lambda d: d["observations"][0].__setitem__("ref", "method_review.md#no_such_anchor"), "broken_report_anchor"),
                ("broken_finding", lambda d: d["observations"][0].__setitem__("findings", ["F404"]), "broken_finding_ref"),
                ("obs_score", lambda d: d["observations"][0].__setitem__("score", 1.0), "forbidden_observation_numeric"),
                ("obs_weight", lambda d: d["observations"][0].__setitem__("weight", 0.5), "forbidden_observation_numeric"),
                ("hygiene_nested_score", lambda d: d["execution_hygiene"]["details"].__setitem__("score", 3.0), "forbidden_execution_hygiene_score"),
                ("hygiene_list_nested_score", lambda d: d["execution_hygiene"].__setitem__("items", [{"score": 2.0}]), "forbidden_execution_hygiene_score"),
                ("hygiene_non_dict", lambda d: d.__setitem__("execution_hygiene", ["bad"]), "invalid_execution_hygiene"),
            ]
            for label, mut_fn, exp_code in bad_cases:
                mut = copy.deepcopy(base_sdoc)
                mut_fn(mut)
                write_json(wdir / "scores.json", mut)
                chk = check_method_evaluation(wdir, view_dir=vdir, formal=True)
                self.assertFalse(chk["ok"], label)
                self.assertIn(exp_code, {e["code"] for e in chk["errors"]}, f"{label}: got {chk['errors']}")

    # ------------------------------------------------------------------
    # 3. 封存、回读、修订、开放比较、综合与出表（review.py + tables.py + cli.py /2）
    # ------------------------------------------------------------------

    def test_10_cli_end_to_end_closed_loop_and_tamper_rejection(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-cli-") as td:
            root = Path(td)
            comm_p = root / "commission.json"
            write_json(comm_p, COMMISSION_V2_OPEN)
            view_dir = root / "view_cli"
            map_p = root / "priv/map_cli.json"

            # 1) assemble-view --protocol lca-bench-method/2
            av_args = [
                "assemble-view", str(self._l2_report_dir),
                "--commission", str(comm_p),
                "--out", str(view_dir),
                "--mapping-out", str(map_p),
                "--case-id", "case_cli_01",
                "--run-id", "run_cli_a",
                "--method-alias", "method_cli_a",
                "--protocol", BENCHMARK_PROTOCOL_V2,
            ]
            for tok in SYNTH_ALIASES:
                av_args += ["--redact", tok]
            av_out = json.loads(_cli_bench(av_args).stdout)
            self.assertEqual(av_out["protocol"], BENCHMARK_PROTOCOL_V2)

            # 2) lock-basis
            wdir = root / "work_cli"
            _write_v2_research_and_basis(wdir, view_dir, run_id="run_cli_a", basis_version="b1")
            jpkg = root / "jpkg_cli"
            lk_out = json.loads(
                _cli_bench([
                    "lock-basis", str(wdir),
                    "--view-manifest", str(view_dir / "view_manifest.json"),
                    "--basis-version", "b1",
                    "--mode", "clean_context",
                    "--judge-package-out", str(jpkg),
                ]).stdout
            )
            self.assertEqual(lk_out["lock"]["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(lk_out["lock"]["rubric_version"], RUBRIC_VERSION_V2)
            self.assertEqual(lk_out["lock"]["verification_policy"], VERIFICATION_POLICY_V2)
            self.assertTrue(lk_out["lock"].get("rubric_sha256"))

            # Write v2 scores.json & method_review.md
            ov = _make_v2_overall_rating(score=2.7)
            diags = _make_v2_diagnostics()
            obs = _make_v2_observations()
            (wdir / "method_review.md").write_text(
                _render_v2_review_md(ov, diags, run_id="run_cli_a", basis_version="b1"),
                encoding="utf-8",
            )
            scored_at = parse_iso_utc(lk_out["handed_off_at"]).strftime("%Y-%m-%dT%H:%M:%SZ")
            write_json(
                wdir / "scores.json",
                {
                    "schema": SCORES_SCHEMA,
                    "protocol": BENCHMARK_PROTOCOL_V2,
                    "rubric_version": RUBRIC_VERSION_V2,
                    "case_id": "case_cli_01",
                    "run_id": "run_cli_a",
                    "edition_id": "ed_cli_01",
                    "review_batch": "cli-batch",
                    "judge_id": "judge_cli",
                    "judge_model": "test-cli-model",
                    "independence_mode": "clean_context",
                    "record_kind": "original",
                    "parent_edition_id": "",
                    "trace_observability": "partial",
                    "basis_version": "b1",
                    "basis_lock_sha256": lk_out["basis_lock_sha256"],
                    "basis_file_sha256": lk_out["lock"]["basis_sha256"],
                    "scored_at": scored_at,
                    "handoff_record": {
                        "handed_off_at": lk_out["handed_off_at"],
                        "source_context": "cli_researcher",
                        "target_context": "cli_judge",
                        "proof_type": "judge_handoff_package",
                        "basis_lock_sha256": lk_out["basis_lock_sha256"],
                        "basis_sha256": lk_out["lock"]["basis_sha256"],
                        "handoff_artifact": lk_out["judge_handoff_artifact"],
                        "handoff_artifact_sha256": lk_out["judge_handoff_sha256"],
                    },
                    "report_file": "method_review.md",
                    "basis_file": "assessment_basis.md",
                    "l2_use_limitations": ["单碳范围限制"],
                    "ratings": [ov],
                    "capability_diagnostics": diags,
                    "observations": obs,
                    "execution_hygiene": {"human_involvement": "not_reported", "iteration_testable": False},
                },
            )

            # 3) check --formal
            ck_out = json.loads(_cli_bench(["check", str(wdir), "--view-dir", str(view_dir), "--formal"]).stdout)
            self.assertTrue(ck_out["ok"])
            self.assertEqual(ck_out["protocol"], BENCHMARK_PROTOCOL_V2)

            # 4) seal
            sealed_dir = root / "sealed_cli"
            sl_out = json.loads(
                _cli_bench([
                    "seal", str(wdir),
                    "--out", str(sealed_dir),
                    "--view-dir", str(view_dir),
                    "--edition-id", "ed_cli_01",
                ]).stdout
            )
            self.assertTrue(sl_out["verified"])
            self.assertEqual(sl_out["protocol"], BENCHMARK_PROTOCOL_V2)
            sealed_man = read_json(sealed_dir / "manifest.json")
            self.assertEqual(sealed_man["schema"], METHOD_MANIFEST_SCHEMA)
            self.assertEqual(sealed_man["verification_policy"], VERIFICATION_POLICY_V2)
            self.assertEqual(sealed_man["rubric_sha256"], lk_out["lock"]["rubric_sha256"])

            # 5) verify
            vf_out = json.loads(_cli_bench(["verify", str(sealed_dir), "--kind", "method"]).stdout)
            self.assertTrue(vf_out["ok"])
            self.assertEqual(vf_out["protocol"], BENCHMARK_PROTOCOL_V2)

            # 6) tabulate
            tab_man = root / "tab_manifest.json"
            tab_out_dir = root / "tab_cli_out"
            write_json(tab_man, {"protocol": BENCHMARK_PROTOCOL_V2, "editions": [{"path": str(sealed_dir)}]})
            tb_out = json.loads(_cli_bench(["tabulate", str(tab_man), "--out", str(tab_out_dir)]).stdout)
            self.assertEqual(tb_out["schema"], TABULATE_SCHEMA)
            self.assertEqual(tb_out["protocol"], BENCHMARK_PROTOCOL_V2)
            for fn in ("original_method_scores.csv", "capability_diagnostics.csv", "observations_summary.csv", "benchmark_summary.md"):
                self.assertTrue((tab_out_dir / fn).is_file(), f"missing {fn}")

            # 7) Tamper rejection via independent verify
            (sealed_dir / "method_review.md").write_text("tampered content\n", encoding="utf-8")
            vf_bad = _cli_bench(["verify", str(sealed_dir), "--kind", "method"], check=False)
            self.assertNotEqual(vf_bad.returncode, 0)
            bad_doc = json.loads(vf_bad.stdout)
            self.assertFalse(bad_doc["ok"])
            self.assertTrue(any("tampered" in e for e in bad_doc["errors"]), bad_doc["errors"])

    def test_11_v2_revision_chains_and_cross_protocol_parent_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-rev-") as td:
            root = Path(td)
            editions_dir = root / "editions"
            editions_dir.mkdir()

            # Seal original v2 edition
            w_orig, v_orig, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="rev_orig",
                case_id="case_rev",
                run_id="run_rev",
                basis_version="b1",
                edition_id="ed_rev_orig",
            )
            ed_orig = editions_dir / "ed_rev_orig"
            seal_method_evaluation(w_orig, out_dir=ed_orig, view_dir=v_orig, edition_id="ed_rev_orig")

            # Reject v1 capability aspect M2 in v2 lock revision
            w_bad_aff = root / "work_bad_aff"
            _write_v2_research_and_basis(w_bad_aff, v_orig, run_id="run_rev", basis_version="b2")
            with self.assertRaises(ValueError):
                lock_assessment_basis(
                    w_bad_aff,
                    view_manifest_path=v_orig / "view_manifest.json",
                    basis_version="b2",
                    parent_lock_path=ed_orig / "evidence/basis.lock.json",
                    revision_reason="bad aspect test",
                    diff_summary="attempting M2 under v2",
                    affected_aspects=["M2"],
                )

            # Valid evidence_revised with affected_aspects=["overall"]
            w_evr, v_evr, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="rev_evr",
                case_id="case_rev",
                run_id="run_rev",
                basis_version="b2",
                record_kind="evidence_revised",
                parent_edition_id="ed_rev_orig",
                parent_lock_path=ed_orig / "evidence/basis.lock.json",
                affected_aspects=("overall",),
                overall_rating=_make_v2_overall_rating(score=2.3),
                edition_id="ed_rev_evr",
            )
            ed_evr = editions_dir / "ed_rev_evr"
            seal_method_evaluation(w_evr, out_dir=ed_evr, view_dir=v_evr, edition_id="ed_rev_evr", parent_edition=ed_orig)
            ver_evr = verify_method_bundle(ed_evr)
            self.assertTrue(ver_evr["ok"], ver_evr["errors"])
            self.assertEqual(ver_evr["protocol"], BENCHMARK_PROTOCOL_V2)

            # Valid r11_calibrated with affected_aspects=["overall"]
            w_r11, v_r11, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="rev_r11",
                case_id="case_rev",
                run_id="run_rev",
                basis_version="b3",
                record_kind="r11_calibrated",
                parent_edition_id="ed_rev_orig",
                parent_lock_path=ed_orig / "evidence/basis.lock.json",
                affected_aspects=("overall",),
                overall_rating=_make_v2_overall_rating(score=2.0),
                edition_id="ed_rev_r11",
            )
            ed_r11 = editions_dir / "ed_rev_r11"
            seal_method_evaluation(w_r11, out_dir=ed_r11, view_dir=v_r11, edition_id="ed_rev_r11", parent_edition=ed_orig)
            ver_r11 = verify_method_bundle(ed_r11)
            self.assertTrue(ver_r11["ok"], ver_r11["errors"])
            self.assertEqual(ver_r11["protocol"], BENCHMARK_PROTOCOL_V2)

            # Cross-protocol parent revision (/1 parent with /2 child) rejected at lock time
            ed_v1_parent = _build_v1_sealed_edition(
                root,
                self._l2_report_dir,
                tag="v1_parent",
                case_id="case_rev",
                run_id="run_rev",
                edition_id="ed_v1_parent",
            )
            w_cross = root / "work_cross_parent"
            _write_v2_research_and_basis(w_cross, v_orig, run_id="run_rev", basis_version="b4")
            with self.assertRaises(ValueError):
                lock_assessment_basis(
                    w_cross,
                    view_manifest_path=v_orig / "view_manifest.json",
                    basis_version="b4",
                    parent_lock_path=ed_v1_parent / "evidence/basis.lock.json",
                    revision_reason="cross-protocol revision attempt",
                    diff_summary="mixing v1 parent into v2 child",
                    affected_aspects=["overall"],
                )

            # Also rejected at verify_method_bundle if manifest.parent is tampered to point at /1 sibling
            shutil.copytree(ed_v1_parent, editions_dir / "ed_v1_sib")
            ed_tamp = editions_dir / "ed_rev_cross_tamp"
            shutil.copytree(ed_evr, ed_tamp)
            tman = read_json(ed_tamp / "manifest.json")
            tman["parent"] = {
                "directory": "ed_v1_sib",
                "manifest_sha256": sha256_file(editions_dir / "ed_v1_sib/manifest.json"),
            }
            write_json(ed_tamp / "manifest.json", tman)
            ver_tamp = verify_method_bundle(ed_tamp)
            self.assertFalse(ver_tamp["ok"])
            self.assertTrue(any("protocol" in e for e in ver_tamp["errors"]), ver_tamp["errors"])

    def test_12_open_scope_comparison_seal_verify_and_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-cmp-") as td:
            root = Path(td)
            wa, va, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cmp_a",
                case_id="case_open_cmp",
                run_id="run_open_a",
                commission=COMMISSION_V2_OPEN,
                overall_rating=_make_v2_overall_rating(score=3.0),
                edition_id="ed_open_a",
            )
            wb, vb, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="cmp_b",
                case_id="case_open_cmp",
                run_id="run_open_b",
                commission=COMMISSION_V2_OPEN,
                overall_rating=_make_v2_overall_rating(score=2.3),
                edition_id="ed_open_b",
            )
            sa, sb = root / "sa", root / "sb"
            seal_method_evaluation(wa, out_dir=sa, view_dir=va, edition_id="ed_open_a")
            seal_method_evaluation(wb, out_dir=sb, view_dir=vb, edition_id="ed_open_b")

            comp_md = (
                "# 开放委托同案比较\n\n"
                "## 问题 1 {#q1}\n- 共表 900 kWh 电炉分摊对排序的决定性影响对比。\n\n"
                "## 问题 2 {#q2}\n- ZTA-80 抛光与 EOL 边界完整性差异对比。\n\n"
                "## 问题 3 {#q3}\n- SIC-HF 未交付产品在企业分母中的透明披露对比。\n\n"
                "## 结论 {#conclusion}\n- 两者在核心问题上呈现显著差异，综合判定为有界优势。\n"
            )
            base_cmp: Dict[str, Any] = {
                "schema": COMPARISON_SCHEMA,
                "protocol": BENCHMARK_PROTOCOL_V2,
                "case_id": "case_open_cmp",
                "common_commission": {
                    "mandatory_products": [],
                    "mandatory_claims": [],
                    "required_indicators": ["GWP100"],
                },
                "compared_editions": [
                    {"run_id": "run_open_a", "edition_id": "ed_open_a", "edition_path": str(sa), "manifest_sha256": sha256_file(sa / "manifest.json")},
                    {"run_id": "run_open_b", "edition_id": "ed_open_b", "edition_path": str(sb), "manifest_sha256": sha256_file(sb / "manifest.json")},
                ],
                "compared_questions": [
                    {"id": "Q1", "question": "共表电炉分摊边界是否支持跨产品排序", "provenance": "method_discovery", "report_ref": "comparison.md#q1"},
                    {"id": "Q2", "question": "ZTA-80 抛光与 EOL 缺失是否守恒闭环", "provenance": "enterprise_physics", "report_ref": "comparison.md#q2"},
                    {"id": "Q3", "question": "未交付产品是否从企业分母静默移除", "provenance": "reviewer", "report_ref": "comparison.md#q3"},
                ],
                "conclusion": "method_a_limited_advantage",
                "conclusion_summary": "A 在边界透明与共表反转提示上更完整。",
                "report_ref": "comparison.md#conclusion",
            }

            # 1) Missing compared_questions under open scope is rejected
            c_no_q = root / "cmp_no_q"
            c_no_q.mkdir()
            (c_no_q / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_no_q = copy.deepcopy(base_cmp)
            doc_no_q.pop("compared_questions")
            write_json(c_no_q / "comparison.json", doc_no_q)
            ver_no_q = verify_comparison_bundle(c_no_q)
            self.assertFalse(ver_no_q["ok"])
            self.assertTrue(any("compared_questions" in e for e in ver_no_q["errors"]), ver_no_q["errors"])

            for patch_comm in ({"mandatory_products": ["invented"], "mandatory_claims": ["unrequested"]},
                               {"evaluated_denominator_claims": ["invented"]},
                               {"required_indicators": ["GWP100", "invented"]},
                               {"scope_status": {"products": "specified"}}):
                doc = copy.deepcopy(base_cmp)
                doc["common_commission"].update(patch_comm)
                write_json(c_no_q / "comparison.json", doc)
                self.assertFalse(verify_comparison_bundle(c_no_q)["ok"], patch_comm)
            doc_no_q["common_commission"].update(mandatory_products=["invented"], mandatory_claims=["unrequested"])
            write_json(c_no_q / "comparison.json", doc_no_q)
            with self.assertRaises(ValueError):
                seal_comparison_bundle(c_no_q)

            # 2) Valid open-scope comparison with compared_questions & GWP100 seals and verifies
            c_ok = root / "cmp_ok"
            c_ok.mkdir()
            (c_ok / "comparison.md").write_text(comp_md, encoding="utf-8")
            write_json(c_ok / "comparison.json", base_cmp)
            ver_ok = verify_comparison_bundle(c_ok)
            self.assertTrue(ver_ok["ok"], ver_ok["errors"])
            seal_comparison_bundle(c_ok)
            ver_sealed = verify_comparison_bundle(c_ok, require_seal=True)
            self.assertTrue(ver_sealed["ok"], ver_sealed["errors"])
            self.assertEqual(ver_sealed["protocol"], BENCHMARK_PROTOCOL_V2)

            # 2a) Comparison-relative edition_path (../../ed_*) verifies both standalone and via dict-manifest tabulate
            c_rel = root / "comparisons" / "cmp_rel"
            c_rel.mkdir(parents=True)
            (c_rel / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_rel = copy.deepcopy(base_cmp)
            doc_rel["compared_editions"][0]["edition_path"] = f"../../{sa.name}"
            doc_rel["compared_editions"][1]["edition_path"] = f"../../{sb.name}"
            write_json(c_rel / "comparison.json", doc_rel)
            seal_comparison_bundle(c_rel)
            self.assertTrue(verify_comparison_bundle(c_rel, require_seal=True)["ok"])
            tab_rel = tabulate_method_evaluations(
                {
                    "protocol": BENCHMARK_PROTOCOL_V2,
                    "editions": [{"path": str(sa)}, {"path": str(sb)}],
                    "comparisons": [{"path": str(c_rel)}],
                },
                out_dir=root / "tab_rel_cmp",
            )
            self.assertEqual(tab_rel["counts"]["comparisons"], 1)

            # 2a) Post-seal timestamp enforcement on comparison.json#/compared_at & comparison.manifest.json#/sealed_at
            c_ts = root / "cmp_ts"
            c_ts.mkdir()
            (c_ts / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_ts = copy.deepcopy(base_cmp)
            doc_ts["compared_at"] = "2020-01-01T00:00:00Z"
            write_json(c_ts / "comparison.json", doc_ts)
            ver_pre = verify_comparison_bundle(c_ts)
            self.assertFalse(ver_pre["ok"])
            self.assertTrue(any("precedes compared edition seal" in e for e in ver_pre["errors"]), ver_pre["errors"])
            doc_ts["compared_at"] = "2099-01-01T00:00:00Z"
            write_json(c_ts / "comparison.json", doc_ts)
            seal_comparison_bundle(c_ts)
            self.assertTrue(verify_comparison_bundle(c_ts, require_seal=True)["ok"])
            cman_ts = read_json(c_ts / "comparison.manifest.json")
            cman_ts["sealed_at"] = "2020-01-01T00:00:00Z"
            write_json(c_ts / "comparison.manifest.json", cman_ts)
            ver_pre_seal = verify_comparison_bundle(c_ts, require_seal=True)
            self.assertFalse(ver_pre_seal["ok"])
            self.assertTrue(any("precedes compared edition seal" in e for e in ver_pre_seal["errors"]), ver_pre_seal["errors"])

            # 2b) Invalid compared_questions provenance or broken report_ref rejected
            for bad_q_tag, q_patch in (
                ("bad_prov", {"provenance": "invented_provenance"}),
                ("no_anchor", {"report_ref": "no-such-file.md"}),
                ("bad_qref", {"report_ref": "comparison.md#nonexistent_q"}),
            ):
                c_bq = root / f"cmp_{bad_q_tag}"
                c_bq.mkdir()
                (c_bq / "comparison.md").write_text(comp_md, encoding="utf-8")
                doc_bq = copy.deepcopy(base_cmp)
                doc_bq["compared_questions"][0].update(q_patch)
                write_json(c_bq / "comparison.json", doc_bq)
                self.assertFalse(verify_comparison_bundle(c_bq)["ok"], bad_q_tag)

            # 3) Secretly dropping specified required_indicators ("GWP100") is rejected
            for tag, ind_patch in (
                ("drop_req_ind", {"required_indicators": []}),
                ("drop_eval_ind", {"required_indicators": ["GWP100"], "evaluated_denominator_indicators": ["EF3.1"]}),
            ):
                c_ind = root / f"cmp_{tag}"
                c_ind.mkdir()
                (c_ind / "comparison.md").write_text(comp_md, encoding="utf-8")
                doc_ind = copy.deepcopy(base_cmp)
                doc_ind["common_commission"].update(ind_patch)
                write_json(c_ind / "comparison.json", doc_ind)
                ver_ind = verify_comparison_bundle(c_ind)
                self.assertFalse(ver_ind["ok"], tag)
                self.assertTrue(any("required_indicators dropped: GWP100" in e for e in ver_ind["errors"]), ver_ind["errors"])

            # 4) Mixing /1 and /2 editions in comparison is rejected
            s_v1 = _build_v1_sealed_edition(
                root,
                self._l2_report_dir,
                tag="cmp_v1",
                case_id="case_open_cmp",
                run_id="run_v1_mix",
                edition_id="ed_v1_mix",
            )
            c_mix = root / "cmp_mix"
            c_mix.mkdir()
            (c_mix / "comparison.md").write_text(comp_md, encoding="utf-8")
            doc_mix = copy.deepcopy(base_cmp)
            doc_mix["compared_editions"][1] = {
                "run_id": "run_v1_mix",
                "edition_id": "ed_v1_mix",
                "edition_path": str(s_v1),
                "manifest_sha256": sha256_file(s_v1 / "manifest.json"),
            }
            write_json(c_mix / "comparison.json", doc_mix)
            ver_mix = verify_comparison_bundle(c_mix)
            self.assertFalse(ver_mix["ok"])
            self.assertTrue(any("protocol" in e for e in ver_mix["errors"]), ver_mix["errors"])

    def test_13_cross_case_synthesis_v2_and_mixed_protocol_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-syn-") as td:
            root = Path(td)
            w1, v1, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="syn1", case_id="case_s1", run_id="run_s1", edition_id="ed_s1")
            w2, v2, _ = _build_v2_work_dir(root, self._l2_report_dir, tag="syn2", case_id="case_s2", run_id="run_s2", edition_id="ed_s2")
            s1, s2 = root / "s1", root / "s2"
            seal_method_evaluation(w1, out_dir=s1, view_dir=v1, edition_id="ed_s1")
            seal_method_evaluation(w2, out_dir=s2, view_dir=v2, edition_id="ed_s2")

            # Valid v2 synthesis across 2 distinct cases with method_groups (dict form)
            syn_ok = root / "syn_ok"
            syn_ok.mkdir()
            (syn_ok / "synthesis.md").write_text("# 跨案例方法综合\n两案均暴露共表与边界敏感性，附反例说明。\n", encoding="utf-8")
            write_json(
                syn_ok / "synthesis.json",
                {
                    "schema": SYNTHESIS_SCHEMA,
                    "protocol": BENCHMARK_PROTOCOL_V2,
                    "cases": [{"case_id": "case_s1"}, {"case_id": "case_s2"}],
                    "edition_refs": [
                        {"edition_path": str(s1), "edition_id": "ed_s1", "cross_case_method_key": "method_family_X"},
                        {"edition_path": str(s2), "edition_id": "ed_s2", "cross_case_method_key": "method_family_X"},
                    ],
                    "method_groups": {"method_family_X": ["ed_s1", "ed_s2"]},
                    "counterexamples": [{"case_id": "case_s2", "summary": "边界反例"}],
                    "confounding_and_limits": "N=2 独立案例，不做跨企业均分排名。",
                },
            )
            ver_ok = verify_synthesis_bundle(syn_ok)
            self.assertTrue(ver_ok["ok"], ver_ok["errors"])
            self.assertEqual(ver_ok["protocol"], BENCHMARK_PROTOCOL_V2)
            self.assertEqual(ver_ok["case_count"], 2)

            original = read_json(syn_ok / "synthesis.json")
            actual = read_json(s1 / "scores.json")
            first = actual["ratings"][0]
            for changes in ({"edition_id": "unknown"}, {"edition_id": "ed_s2"}, {"run_id": "other"},
                            {"judge_id": "other"}, {"overall_score": 4 if first["score"] != 4 else 0},
                            {"overall_status": "U"}, {"record_kind": "evidence_revised"}):
                modified = copy.deepcopy(original)
                modified["cases"][0].update({"edition_id": "ed_s1", "judge_id": actual["judge_id"],
                                              "overall_score": first["score"], "overall_status": first["status"]})
                write_json(syn_ok / "synthesis.json", modified)
                self.assertTrue(verify_synthesis_bundle(syn_ok)["ok"])
                modified["cases"][0].update(changes)
                write_json(syn_ok / "synthesis.json", modified)
                self.assertFalse(verify_synthesis_bundle(syn_ok)["ok"], changes)
            for change in ({"report_ref": "synthesis.md#missing"}, {"method_group_key": "wrong"}):
                write_json(syn_ok / "synthesis.json", {**original, **change})
                self.assertFalse(verify_synthesis_bundle(syn_ok)["ok"], change)

            # Valid v2 synthesis with list-form method_groups
            syn_list = root / "syn_list"
            syn_list.mkdir()
            (syn_list / "synthesis.md").write_text("# 跨案例综合（列表分组）\n说明。\n", encoding="utf-8")
            write_json(
                syn_list / "synthesis.json",
                {
                    "schema": SYNTHESIS_SCHEMA,
                    "protocol": BENCHMARK_PROTOCOL_V2,
                    "cases": [{"case_id": "case_s1"}, {"case_id": "case_s2"}],
                    "edition_refs": [{"edition_path": str(s1)}, {"edition_path": str(s2)}],
                    "method_groups": [{"cross_case_method_key": "method_family_X", "edition_ids": ["ed_s1", "ed_s2"]}],
                },
            )
            self.assertTrue(verify_synthesis_bundle(syn_list)["ok"])

            # Mixing /1 and /2 editions in synthesis must be rejected
            s_v1 = _build_v1_sealed_edition(root, self._l2_report_dir, tag="syn_v1", case_id="case_s2", run_id="run_v1", edition_id="ed_v1_s2")
            for tag, proto_val in (("mix_declared_v2", BENCHMARK_PROTOCOL_V2), ("mix_omitted_proto", None)):
                syn_mix = root / f"syn_{tag}"
                syn_mix.mkdir()
                (syn_mix / "synthesis.md").write_text("# 混装协议测试\n不应通过。\n", encoding="utf-8")
                sdoc: Dict[str, Any] = {
                    "schema": SYNTHESIS_SCHEMA,
                    "cases": [{"case_id": "case_s1"}, {"case_id": "case_s2"}],
                    "edition_refs": [{"edition_path": str(s1)}, {"edition_path": str(s_v1)}],
                }
                if proto_val is not None:
                    sdoc["protocol"] = proto_val
                write_json(syn_mix / "synthesis.json", sdoc)
                ver_mix = verify_synthesis_bundle(syn_mix)
                self.assertFalse(ver_mix["ok"], tag)
                self.assertTrue(any("protocol" in e for e in ver_mix["errors"]), ver_mix["errors"])

    def test_open_indicator_needs_a_real_question(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            comm = copy.deepcopy(COMMISSION_V2_SPECIFIED)
            comm["required_indicators"] = []
            comm["scope_status"]["indicators"] = "open"
            refs = []
            for t in ("a", "b"):
                w, v, _ = _build_v2_work_dir(d, self._l2_report_dir, tag=t, run_id=t, commission=comm, edition_id=t)
                seal_method_evaluation(w, out_dir=d / t, view_dir=v, edition_id=t)
                refs.append({"edition_path": t})
            (d / "comparison.md").write_text("## Comparison {#q1}\nScope of the supporting evidence.\n")
            doc = {
                "schema": COMPARISON_SCHEMA, "protocol": BENCHMARK_PROTOCOL_V2, "compared_editions": refs,
                "common_commission": {"mandatory_products": comm["required_products"],
                                      "mandatory_claims": [c["id"] for c in comm["mandatory_claims"]]},
                "conclusion": "insufficient_evidence", "conclusion_summary": "No independent cases.",
            }
            write_json(d / "comparison.json", doc)
            self.assertFalse(verify_comparison_bundle(d)["ok"])
            doc["compared_questions"] = [{"id": "Q", "question": "Which results survive?", "provenance": "reviewer",
                                            "report_ref": "comparison.md#q1"}]
            write_json(d / "comparison.json", doc)
            result = verify_comparison_bundle(d)
            self.assertTrue(result["ok"], result["errors"])

    def test_cross_case_agreement_invariant_under_anonymous_renaming(self) -> None:
        def pair(case, method, scores):
            return [{"case_id": case, "run_id": method, "cross_case_method_key": method,
                     "materials_sha256": case + method, "judge_id": judge, "rubric_version": RUBRIC_VERSION_V2,
                     "overall": {"status": "rated", "score": value},
                     "capability_diagnostics": {c: {"state": "solid"} for c in CAPABILITY_DIAGNOSTIC_KEYS}}
                    for judge, value in zip(("J1", "J2"), scores)]

        rows = pair("C1", "a", (1, 1)) + pair("C1", "b", (1, 3)) + pair("C2", "a", (3, 3))
        def cross(data):
            return [r for r in compute_inter_rater_summary(data) if r["level"] == "cross_case"]

        first = cross(rows)
        self.assertEqual(len(first), 1)
        self.assertEqual((first[0]["cross_case_method_key"], first[0]["exact_match"], first[0]["weighted_kappa"]),
                         ("a", 1.0, 1.0))
        renamed = [{**r, "run_id": {"a": "b", "b": "a"}[r["run_id"]]} if r["case_id"] == "C1" else r for r in rows]
        self.assertEqual(cross(renamed[::-1]), first)
        other = [{**r, "run_id": "repeat"} for r in rows[:2]]
        duplicated = compute_inter_rater_summary(rows + other)
        self.assertEqual(len(duplicated), 4)
        self.assertTrue(all(r["pooling"] == "repeated_case" for r in duplicated if r["cross_case_method_key"] == "a"))
        self.assertEqual(cross([{**r, "cross_case_method_key": ""} for r in rows]), [])
        self.assertEqual(cross(rows + [{**r, "record_kind": "evidence_revised"} for r in other]), first)
        self.assertEqual(cross(rows[:4] + [{**r, "rubric_sha256": "other"} for r in rows[4:]]), [])
        missing = rows[:4] + [rows[4], {**rows[5], "overall": {"status": "U", "score": None}}]
        limited = cross(missing)[0]
        self.assertEqual((limited["n_rated_pairs"], limited["missing_disagreement"], limited["weighted_kappa"]),
                         (1, 1, None))

    def test_14_tabulate_v2_mixed_rejected_csv_schemas_and_inter_rater_kappa(self) -> None:
        with tempfile.TemporaryDirectory(prefix="l3-v2-tab-") as td:
            root = Path(td)

            # Case 1: 2 independent judges on same locked basis (judge_a=2.7, judge_b=3.0)
            obs_a = [
                {
                    "unit": "排序声明",
                    "root": "kiln_shared_meter",
                    "relation": "claim_support",
                    "state": "unsupported_overclaim",
                    "ref": "judges/judge_a/method_review.md#obs_notes",
                    "findings": ["F02", "F03"],
                },
                {
                    "unit": "ZTA-80 边界声明",
                    "root": "zta_polish_eol",
                    "relation": "claim_support",
                    "state": "unsupported_overclaim",
                    "ref": "judges/judge_a/method_review.md#obs_notes",
                    "findings": ["F02"],
                },
            ]
            obs_b = [
                {
                    "unit": "排序声明",
                    "root": "kiln_shared_meter",
                    "relation": "claim_support",
                    "state": "unsupported_overclaim",
                    "ref": "judges/judge_b/method_review.md#obs_notes",
                    "findings": ["F02", "F03"],
                },
                {
                    "unit": "厂区电力总账",
                    "root": "plant_power_balance",
                    "relation": "enterprise_linkage",
                    "state": "supported",
                    "ref": "judges/judge_b/method_review.md#obs_notes",
                    "findings": ["F01"],
                },
            ]
            w_c1, v_c1, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="tab_c1",
                case_id="case_ir_01",
                run_id="run_ir_1",
                edition_id="ed_ir_c1",
                multi_judges=[
                    {"judge_id": "judge_a", "score": 2.7, "observations": obs_a},
                    {"judge_id": "judge_b", "score": 3.0, "observations": obs_b},
                ],
            )
            ed_c1 = root / "ed_ir_c1"
            seal_method_evaluation(w_c1, out_dir=ed_c1, view_dir=v_c1, edition_id="ed_ir_c1")

            # 1) Mixing /1 and /2 editions in tabulate raises ValueError and writes no output dir
            ed_v1 = _build_v1_sealed_edition(root, self._l2_report_dir, tag="tab_v1", case_id="case_ir_01", run_id="run_v1", edition_id="ed_v1_mix")
            with self.assertRaisesRegex(ValueError, "protocol"):
                tabulate_method_evaluations(
                    {"editions": [{"path": str(ed_c1)}, {"path": str(ed_v1)}]},
                    out_dir=root / "tab_mix_fail",
                )
            self.assertFalse((root / "tab_mix_fail").exists())

            # 2) Single-case tabulate: check CSV schemas, pure counts, and single_run_no_kappa
            out_single = root / "tab_single"
            tab1 = tabulate_method_evaluations(
                {"protocol": BENCHMARK_PROTOCOL_V2, "editions": [{"path": str(ed_c1), "cross_case_method_key": "M_X"}]},
                out_dir=out_single,
            )
            self.assertEqual(tab1["protocol"], BENCHMARK_PROTOCOL_V2)

            # Verify original_method_scores.csv columns
            with (out_single / "original_method_scores.csv").open(encoding="utf-8", newline="") as f:
                score_reader = csv.DictReader(f)
                score_cols = list(score_reader.fieldnames or [])
                score_rows = list(score_reader)
            self.assertEqual(len(score_rows), 2)
            self.assertNotIn("M1_score", score_cols)
            self.assertNotIn("descriptive_m1_m6_mean_non_ranking", score_cols)
            self.assertIn("overall_score", score_cols)
            for cap in CAPABILITY_DIAGNOSTIC_KEYS:
                self.assertIn(f"diag_{cap}", score_cols)

            # Verify capability_diagnostics.csv
            with (out_single / "capability_diagnostics.csv").open(encoding="utf-8", newline="") as f:
                diag_rows = list(csv.DictReader(f))
            self.assertEqual(len(diag_rows), 2 * len(CAPABILITY_DIAGNOSTIC_KEYS))
            self.assertEqual({r["capability"] for r in diag_rows}, set(CAPABILITY_DIAGNOSTIC_KEYS))

            # Verify observations_summary.csv (pure counts, exact header & deduplicated run/root counts)
            with (out_single / "observations_summary.csv").open(encoding="utf-8", newline="") as f:
                obs_reader = csv.DictReader(f)
                self.assertEqual(
                    list(obs_reader.fieldnames or []),
                    ["relation", "state", "observation_count", "unique_run_count", "unique_root_count"],
                )
                obs_rows = {(r["relation"], r["state"]): r for r in obs_reader}
            self.assertEqual(obs_rows[("claim_support", "unsupported_overclaim")]["observation_count"], "3")
            self.assertEqual(obs_rows[("claim_support", "unsupported_overclaim")]["unique_run_count"], "1")
            self.assertEqual(obs_rows[("claim_support", "unsupported_overclaim")]["unique_root_count"], "2")
            self.assertEqual(obs_rows[("enterprise_linkage", "supported")]["observation_count"], "1")
            self.assertEqual(obs_rows[("enterprise_linkage", "supported")]["unique_run_count"], "1")
            self.assertEqual(obs_rows[("enterprise_linkage", "supported")]["unique_root_count"], "1")

            with (out_single / "observation_evidence.csv").open(encoding="utf-8", newline="") as f:
                raw = list(csv.DictReader(f))
            self.assertEqual(len(raw), tab1["counts"]["total_observations"])
            self.assertTrue(all(r["in_original_summary"] == "True" for r in raw))
            self.assertEqual(raw[0]["manifest_sha256"], sha256_file(ed_c1 / "manifest.json"))
            self.assertTrue(raw[0]["research_refs"].startswith("research.md#"))
            self.assertIn("#", raw[0]["report_ref"])
            self.assertEqual(score_rows[0]["adjacent_lower"], "2.3")
            self.assertEqual(float(score_rows[0]["adjacent_higher"]), 3.0)
            self.assertIn("#overall", score_rows[0]["basis_ref"])
            self.assertIn("#overall", score_rows[0]["report_ref"])
            self.assertTrue(score_rows[0]["decisive_evidence"].startswith("research.md#"))

            # Verify single-case inter-rater summary: weighted_kappa is None & single_run_no_kappa
            self.assertEqual(len(tab1["inter_rater_summary"]), 1)
            ir1 = tab1["inter_rater_summary"][0]
            self.assertEqual(ir1["level"], "run_pair")
            self.assertIsNone(ir1["weighted_kappa"])
            self.assertEqual(ir1["kappa_caveat"], "single_run_no_kappa")
            self.assertEqual(ir1["overall_step_diff"], 1)
            self.assertFalse(ir1["exact_match"])
            self.assertTrue(ir1["adjacent_match"])

            # 3) Second independent case with same judge pair (judge_a=1.7, judge_b=2.0) -> cross_case 13-pt linear weighted kappa
            w_c2, v_c2, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="tab_c2",
                case_id="case_ir_02",
                run_id="run_ir_2",
                edition_id="ed_ir_c2",
                multi_judges=[
                    {"judge_id": "judge_a", "score": 1.7, "observations": []},
                    {"judge_id": "judge_b", "score": 2.0, "observations": []},
                ],
            )
            ed_c2 = root / "ed_ir_c2"
            seal_method_evaluation(w_c2, out_dir=ed_c2, view_dir=v_c2, edition_id="ed_ir_c2")

            # A synthesis may link the edition as a whole but cannot attribute a score to an unspecified judge.
            syn = root / "multiple_judges"
            syn.mkdir()
            (syn / "synthesis.md").write_text("## 同案分歧 {#differences}\n对比两位评审的意见。\n", encoding="utf-8")
            doc = {"schema": SYNTHESIS_SCHEMA, "protocol": BENCHMARK_PROTOCOL_V2,
                   "cases": [{"case_id": "case_ir_01", "edition_id": ed_c1.name, "overall_score": 2.7},
                             {"case_id": "case_ir_02", "edition_id": ed_c2.name}],
                   "report_ref": "synthesis.md#differences",
                   "edition_refs": [{"edition_path": str(d), "edition_id": d.name} for d in (ed_c1, ed_c2)],
                   "counterexamples": [], "confounding_and_limits": "同一试件，仅检验索引。"}
            write_json(syn / "synthesis.json", doc)
            self.assertFalse(verify_synthesis_bundle(syn)["ok"])
            doc["cases"][0]["judge_id"] = "judge_a"
            write_json(syn / "synthesis.json", doc)
            verified = verify_synthesis_bundle(syn)
            self.assertTrue(verified["ok"], verified["errors"])

            out_two = root / "tab_two_cases"
            tab2 = tabulate_method_evaluations(
                {
                    "protocol": BENCHMARK_PROTOCOL_V2,
                    "editions": [
                        {"path": str(ed_c1), "cross_case_method_key": "M_X"},
                        {"path": str(ed_c2), "cross_case_method_key": "M_X"},
                    ],
                },
                out_dir=out_two,
            )
            run_ir = [r for r in tab2["inter_rater_summary"] if r["level"] == "run_pair"]
            cross_ir = [r for r in tab2["inter_rater_summary"] if r["level"] == "cross_case"]
            self.assertEqual(len(run_ir), 2)
            self.assertTrue(all(r["weighted_kappa"] is None and r["kappa_caveat"] == "single_run_no_kappa" for r in run_ir))
            self.assertEqual(len(cross_ir), 1)
            cc = cross_ir[0]
            self.assertEqual(cc["level"], "cross_case")
            self.assertEqual(cc["n_cases"], 2)
            self.assertEqual(cc["kappa_weights"], "linear_13pt_ordinal")
            self.assertAlmostEqual(cc["weighted_kappa"], 0.5, places=4)
            self.assertEqual(cc["kappa_caveat"], "small_sample_not_calibrated")
            self.assertEqual(cc["confusion_counts"], {"1.7->2.0": 1, "2.7->3.0": 1})
            self.assertTrue((out_two / "inter_rater_summary.csv").is_file())
            with (out_two / "inter_rater_summary.csv").open(encoding="utf-8", newline="") as f:
                ir_csv_rows = list(csv.DictReader(f))
            rp_rows = [r for r in ir_csv_rows if r["level"] == "run_pair"]
            cc_rows = [r for r in ir_csv_rows if r["level"] == "cross_case"]
            self.assertEqual(len(rp_rows), 2)
            self.assertEqual(len(cc_rows), 1)
            for rr in rp_rows:
                self.assertIn(rr["exact_match"], ("True", "False"))
                self.assertEqual(rr["exact_match_rate"], "")
                self.assertEqual(rr["adjacent_match_rate"], "")
                self.assertEqual(rr["missing_disagreement_count"], "")
                self.assertEqual(rr["mean_diagnostic_exact"], "")
            self.assertEqual(cc_rows[0]["exact_match"], "")
            self.assertEqual(cc_rows[0]["adjacent_match"], "")
            self.assertEqual(cc_rows[0]["missing_disagreement"], "")
            self.assertEqual(cc_rows[0]["diagnostic_exact_count"], "")
            self.assertEqual(cc_rows[0]["exact_match_rate"], "0.0")
            self.assertEqual(cc_rows[0]["adjacent_match_rate"], "1.0")
            self.assertEqual(cc_rows[0]["missing_disagreement_count"], "0")
            self.assertEqual(cc_rows[0]["mean_diagnostic_exact"], "5.0")

            # 4) same_context and simulation records excluded from inter-rater pairing
            self.assertEqual(
                compute_inter_rater_summary(
                    [
                        {"case_id": "c1", "run_id": "r1", "rubric_version": RUBRIC_VERSION_V2, "judge_id": "ja", "simulation": True, "independence_mode": "same_context", "overall": {"status": "rated", "score": 2.7}},
                        {"case_id": "c1", "run_id": "r1", "rubric_version": RUBRIC_VERSION_V2, "judge_id": "jb", "simulation": True, "independence_mode": "same_context", "overall": {"status": "rated", "score": 3.0}},
                        {"case_id": "c2", "run_id": "r2", "rubric_version": RUBRIC_VERSION_V2, "judge_id": "ja", "simulation": False, "independence_mode": "same_context", "overall": {"status": "rated", "score": 2.0}},
                        {"case_id": "c2", "run_id": "r2", "rubric_version": RUBRIC_VERSION_V2, "judge_id": "jb", "simulation": False, "independence_mode": "same_context", "overall": {"status": "rated", "score": 2.3}},
                    ]
                ),
                [],
            )
            w_sim, v_sim, _ = _build_v2_work_dir(
                root,
                self._l2_report_dir,
                tag="tab_sim",
                case_id="case_sim_01",
                run_id="run_sim_1",
                edition_id="ed_sim_1",
                independence_mode="same_context",
                simulation=True,
                include_handoff=False,
                multi_judges=[
                    {"judge_id": "judge_a", "score": 2.7, "observations": obs_a},
                    {"judge_id": "judge_b", "overall": _make_v2_overall_rating(status="U", score=None), "observations": []},
                ],
            )
            ed_sim = root / "ed_sim_1"
            seal_method_evaluation(w_sim, out_dir=ed_sim, view_dir=v_sim, edition_id="ed_sim_1")
            tab_sim = tabulate_method_evaluations(
                {"protocol": BENCHMARK_PROTOCOL_V2, "editions": [{"path": str(ed_sim)}]},
                out_dir=root / "tab_sim_out",
            )
            self.assertEqual(tab_sim["inter_rater_summary"], [])
            self.assertEqual(tab_sim["counts"]["simulated_records"], 2)
            self.assertEqual(tab_sim["counts"]["summarized_original_judgments"], 0)
            with (root / "tab_sim_out/original_method_scores.csv").open(encoding="utf-8", newline="") as stream:
                u = next(row for row in csv.DictReader(stream) if row["overall_status"] == "U")
            self.assertEqual(u["overall_score"], "")
            self.assertTrue(u["overall_status_basis"])
            self.assertEqual(tab_sim["observation_counts"], [])
            out = root / "tab_mixed_provenance"
            tab = tabulate_method_evaluations({"editions": [str(ed_sim), str(ed_c1)]}, out_dir=out)
            self.assertEqual(tab["observation_counts"], tab1["observation_counts"])
            self.assertEqual(tab["counts"]["all_observation_rows"], 6)
            with (out / "observation_evidence.csv").open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["edition_id"] for r in rows if r["in_original_summary"] == "False"],
                             ["ed_sim_1", "ed_sim_1"])


if __name__ == "__main__":
    unittest.main()
