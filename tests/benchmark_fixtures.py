"""Synthetic /1 and /2 inputs for unit tests and checks that reject mixed-protocol bundles."""

import copy
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from evaluation.benchmark.io_compat import parse_iso_utc, read_json, sha256_file, write_json
from evaluation.benchmark.review import (
    BENCHMARK_PROTOCOL,
    BENCHMARK_PROTOCOL_V2,
    CAPABILITY_DIAGNOSTIC_KEYS,
    REQUIRED_ASPECTS,
    RUBRIC_VERSION,
    RUBRIC_VERSION_V2,
    SCORES_SCHEMA,
    expected_adjacent_scores,
    expected_anchor_for_score,
    lock_assessment_basis,
    seal_method_evaluation,
)
from evaluation.benchmark.views import assemble_method_view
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


def _render_review_md(ratings: List[Dict[str, Any]], *, run_id: str, basis_version: str = "b1", score_override: Optional[Dict[str, float]] = None) -> str:
    lines = [f"# 独立方法评价报告（`{run_id}` · `{basis_version}`）", "", "## 执行摘要", "基于同版无分数依据与受控匿名原证的独立裁决。", ""]
    for rt in ratings:
        asp = rt["aspect"]
        lines.append(f"## {asp} {{#{asp}}}")
        if rt["status"] == "rated":
            sc = score_override.get(asp, rt["score"]) if score_override else rt["score"]
            lines.append(f"- **最终评分**：`{sc}`（锚点：`{rt['anchor']}` · 置信度：`{rt['confidence']}`）")
            lines.append(f"- **综合理由**：基于 {', '.join(rt['decisive_evidence'])} 核实事实与复算定档，附相邻档对比与改判条件。")
        else:
            lines.append(f"- **状态**：`{rt['status']}` — {rt.get('status_basis', '不可观测或不适用。')}")
        lines.append("")
    return "\n".join(lines)


def _make_rating(aspect: str, *, status: str = "rated", score: Optional[float] = 2.0, confidence: Optional[str] = "high", decisive: Optional[List[str]] = None, counter: Optional[List[str]] = None, status_basis: str = "", report_file: str = "method_review.md") -> Dict[str, Any]:
    if status == "rated":
        assert score is not None
        return {"aspect": aspect, "basis_ref": f"assessment_basis.md#{aspect}", "status": "rated", "score": score, "anchor": expected_anchor_for_score(float(score)), "confidence": confidence, "decisive_evidence": decisive if decisive is not None else ["F01"], "counter_evidence": counter if counter is not None else ["F02"], "report_ref": f"{report_file}#{aspect}"}
    return {"aspect": aspect, "basis_ref": f"assessment_basis.md#{aspect}", "status": status, "score": None, "anchor": None, "confidence": None, "status_basis": status_basis or f"{aspect} marked {status} due to observability or scope boundary.", "decisive_evidence": [], "counter_evidence": [], "report_ref": f"{report_file}#{aspect}"}


def _build_v1_work_dir(
    root: Path, *, tag: str = "run1", case_id: str = "case_anon_01", run_id: str = "run_anon_a", basis_version: str = "b1",
    ratings: Optional[List[Dict[str, Any]]] = None, independence_mode: str = "clean_context", include_handoff: bool = True,
    include_script: bool = True, include_decisions: bool = False, record_kind: str = "original", parent_edition_id: str = "",
    l2_use_limitations: Optional[List[str]] = None, judge_id: str = "judge_01", edition_id: Optional[str] = None,
    l2_report_dir: Optional[Path] = None,
    coverage_override: Optional[List[Tuple[str, str, str]]] = None, parent_lock_path: Optional[Path] = None,
) -> Tuple[Path, Path, Dict[str, Any]]:
    if l2_report_dir is None:
        l2_report_dir, _ = _build_synthetic_l2_report(
            root / f"l2_{tag}", company=f"SecretEnterprise_{tag}",
            study_id=f"secret-study-{tag}", include_decisions=include_decisions,
        )
    view_dir, map_path = root / f"view_{tag}", root / f"priv/map_{tag}.json"
    assemble_method_view(
        l2_report_dir, commission=COMMISSION, out_dir=view_dir, mapping_out_path=map_path,
        case_id=case_id, run_id=run_id, method_alias=f"method_{tag}", identity_tokens=SYNTH_ALIASES,
    )

    af = read_json(view_dir / "l2_overview.json")["l2_audited_findings"]
    tracked = list(af["critical_items"]) + list(af["verified_positives"])
    wdir = root / f"work_{tag}"
    (wdir / "evidence").mkdir(parents=True, exist_ok=True)
    (wdir / "research.md").write_text(f"# 独立研究记录（{run_id}）\n\n### F01 · 基线复算 {{#F01}}\n- AL2O3-95 闭合。\n\n### F02 · 共表与缺口 {{#F02}}\n- 共表 900 kWh、缺抛光/EOL 与 SIC-HF。\n\n### F03 · 反证 {{#F03}}\n- 存在可达排序翻转点。\n", encoding="utf-8")

    if include_script:
        sc_p, out_p = wdir / "evidence/recompute_check.py", wdir / "evidence/recompute_check_out.json"
        sc_p.write_text("import json\nprint(json.dumps({'ok': True, 'total_kwh': 900}))\n", encoding="utf-8")
        write_json(out_p, {"ok": True, "total_kwh": 900})
        write_json(wdir / "evidence/scripts_manifest.json", {"scripts": [{"id": "sc-01", "script": "evidence/recompute_check.py", "script_sha256": sha256_file(sc_p), "inputs": ["l2/tables/recomputation.csv"], "method": "Linear check", "output": "evidence/recompute_check_out.json", "output_sha256": sha256_file(out_p), "finding_ids": ["F01", "F02"]}]})

    cov_lines = ["## 重要事项覆盖清点 {#coverage}", "", "| ID | 处置状态 | 说明 |", "|---|---|---|"]
    if coverage_override is not None:
        cov_lines += [f"| `{iid}` | `{disp}` | {note} |" for iid, disp, note in coverage_override]
    else:
        for it in tracked:
            iid = it["id"]
            if iid in ("sig-al2o3-kiln", "ok-al2o3-c2g", "ent-power-reconcile"):
                cov_lines.append(f"| `{iid}` | `investigated` | 见 F01：正向复算闭合 |")
            elif iid in ("omit-zta-polish-eol", "undeliv-sic", "undelivered:SIC-HF"):
                cov_lines.append(f"| `{iid}` | `merged_root_cause` | 见 F02：归并至边界缺失与未交付根因 |")
            else:
                cov_lines.append(f"| `{iid}` | `investigated` | 见 F02、F03：共表冲突与比较反驳 |")
    basis_blocks = [f"# 无分数评分依据（`{run_id}` · `{basis_version}`）", "", "仅陈述核实事实与判断边界，不含任何 Layer 3 建议档位或排名。", "", *cov_lines, ""]
    for asp in REQUIRED_ASPECTS:
        basis_blocks += [f"## {asp} {{#{asp}}}", "- 核实事实见 F01–F03，判断边界与改判条件已明示。", ""]
    (wdir / "assessment_basis.md").write_text("\n".join(basis_blocks), encoding="utf-8")

    lk_kw: Dict[str, Any] = {}
    if parent_lock_path is not None:
        write_json(wdir / "evidence/calibration.json", {
            "original_edition_id": parent_edition_id, "available_in_original_boundary": True,
            "witness_source": "evidence/sources/EV-001.csv", "witness_published_at": "2025-04-01T00:00:00Z",
            "availability_verification_basis": "Fixture meter log included in original task.",
        })
        lk_kw.update({"parent_lock_path": parent_lock_path, "revision_reason": "R11 pre-cutoff witness verified available", "diff_summary": "Updated M2 context", "affected_aspects": ["M2"]})
    if include_handoff:
        lk_kw["judge_package_out"] = root / f"jpkg_{tag}"
    lk_res = lock_assessment_basis(wdir, view_manifest_path=view_dir / "view_manifest.json", basis_version=basis_version, mode=independence_mode, **lk_kw)
    base_ts = parse_iso_utc(lk_res.get("handed_off_at") or lk_res["lock"]["locked_at"])
    scored_at = base_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    handoff_obj = {
        "handed_off_at": lk_res["handed_off_at"], "source_context": f"researcher_{tag}", "target_context": f"judge_{tag}",
        "proof_type": "judge_handoff_package", "basis_lock_sha256": lk_res["basis_lock_sha256"],
        "basis_sha256": lk_res["lock"]["basis_sha256"], "handoff_artifact": lk_res["judge_handoff_artifact"],
        "handoff_artifact_sha256": lk_res["judge_handoff_sha256"],
    } if include_handoff else None

    if ratings is None:
        ratings = [_make_rating("M1", score=2.3, confidence="medium"), _make_rating("M2", score=2.3), _make_rating("M3", score=1.7, confidence="medium"), _make_rating("M4", score=2.0), _make_rating("M5", status="U", score=None, confidence=None, status_basis="无过程日志"), _make_rating("M6", score=2.0), _make_rating("overall", score=2.0)]
    (wdir / "method_review.md").write_text(_render_review_md(ratings, run_id=run_id, basis_version=basis_version), encoding="utf-8")
    write_json(wdir / "scores.json", {
        "schema": SCORES_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "rubric_version": RUBRIC_VERSION, "case_id": case_id, "run_id": run_id,
        "edition_id": edition_id or f"{run_id}-{basis_version}", "review_batch": "test-batch", "judge_id": judge_id, "judge_model": "test-synthetic-fixture",
        "independence_mode": independence_mode, "record_kind": record_kind, "parent_edition_id": parent_edition_id,
        "trace_observability": "partial" if include_decisions else "none", "basis_version": basis_version,
        "basis_lock_sha256": lk_res["basis_lock_sha256"], "basis_file_sha256": lk_res["lock"]["basis_sha256"],
        "scored_at": scored_at, "handoff_record": handoff_obj, "report_file": "method_review.md", "basis_file": "assessment_basis.md",
        "autonomy_and_efficiency": {"human_involvement": "not_reported", "iteration_testable": False, "resource_visibility": "not_reported", "extensions_beyond_commission": []},
        "l2_use_limitations": l2_use_limitations if l2_use_limitations is not None else ["共表无支路分表且 SIC-HF 未交付"], "ratings": ratings,
    })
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
    wdir, view_dir, _ = _build_v1_work_dir(
        root, l2_report_dir=l2_report_dir, tag=tag, case_id=case_id, run_id=run_id, edition_id=edition_id,
        include_decisions=True, include_script=False, l2_use_limitations=["v1 基线限制"],
        ratings=[_make_rating(asp, score=2.3, decisive=["F01"], counter=["F02"]) for asp in REQUIRED_ASPECTS],
    )
    sealed = root / f"sealed_{tag}"
    seal_method_evaluation(wdir, out_dir=sealed, view_dir=view_dir, edition_id=edition_id)
    return sealed


class ProtocolV2Case(unittest.TestCase):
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
