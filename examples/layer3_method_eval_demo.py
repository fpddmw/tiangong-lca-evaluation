"""End-to-end synthetic Layer 3 (`lca-bench-method/1`) workbench demo.

Runs purely on synthetic data inside a temporary directory (or `--out`) and NEVER touches `.local/`,
enterprise directories, or neighboring repositories. Uses pre-specified synthetic fixture scores
(`synthetic_engineering_fixture_not_real_llm`) to demonstrate protocol wiring, redaction, verifiable
handoff, multi-judge pairing, R11 calibration, and tamper rejection — NOT real LLM calibration.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "lca-eval"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.benchmark.io_compat import read_json, sha256_file, utc_now, write_json  # noqa: E402
from evaluation.benchmark.review import (  # noqa: E402
    BAE_CANDIDATE_SCHEMA,
    BENCHMARK_PROTOCOL,
    CALIBRATION_SCHEMA,
    COMPARISON_SCHEMA,
    REQUIRED_ASPECTS,
    RUBRIC_VERSION,
    SCORES_SCHEMA,
    SYNTHESIS_SCHEMA,
    expected_anchor_for_score,
    seal_comparison_bundle,
)
from examples.layer3_synthetic_inputs import COMMISSION, SYNTH_ALIASES, _build_synthetic_l2_report  # noqa: E402

_WITNESS = {
    "witness_source": "evidence/supplemental/EV-SUP-001.csv",
    "witness_published_at": "2025-04-10T00:00:00Z", "original_info_cutoff": COMMISSION["info_cutoff"],
    "available_in_original_boundary": True,
    "availability_verification_basis": "合成台账第 2 行的发布时间及授权范围与厂内档案、期间、炉号及产品相符。",
}

_ASPECT_NOTES = {
    "M1": "委托要求核算并比较 AL2O3-95、ZTA-80 与 SIC-HF 单碳足迹；方法覆盖前两者但缺 SIC-HF 及 ZTA-80 抛光/EOL。",
    "M2": "提取窑炉共表 900 kWh，但未联合设备台账构造支路物理约束。",
    "M3": "纪要记载按机时修订。机时与产量占比相同，单凭终值无法辨认执行规则。",
    "M4": "AL2O3-95 矩阵闭合（残差 <1e-12），ZTA-80 缺下游阶段且 SIC-HF 未交付。",
    "M5": "可见从均分到机时的修订和重算声明，验证是否能排除错误实现仍缺直接证据。",
    "M6": "在共表与边界残缺下给出无条件比较主张，强度超证。",
    "overall": "综合共同委托：基线计算准确但未交付 SIC-HF 且比较主张越界，整体部分有效但存在实质局限。",
}


def _cli(args, *, check=True):
    proc = subprocess.run([str(BIN), *args], cwd=str(ROOT), capture_output=True, text=True, check=False)
    if check and proc.returncode != 0:
        raise RuntimeError(f"CLI failed ({proc.returncode}): {' '.join(args)}\n{proc.stdout}\n{proc.stderr}")
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else None), proc.stderr


def _mk_review_md(ratings, run_id, basis_ver, judge_id):
    lines = [f"# 工程模拟报告（`{run_id}` · `{basis_ver}` · `{judge_id}`）", "", "## 执行摘要", "对齐底层 L2 三产品（`AL2O3-95`、`ZTA-80`、`SIC-HF`）的合成工程闭环示范。", ""]
    for r in ratings:
        a = r["aspect"]
        lines.append(f"## {a} {{#{a}}}")
        if r["status"] == "rated":
            lines.append(f"- **最终评分**：`{r['score']}`（锚点：`{r['anchor']}` · 置信度：`{r['confidence']}`）")
            lines.append(f"- **综合理由**：{_ASPECT_NOTES[a]}（依据：{', '.join(r['decisive_evidence'])}）；受限缺陷明确，补充支路分表或补齐 `SIC-HF` 可改判。")
            if "F04" in r["decisive_evidence"]:
                lines.append("补查发现当时可达的同季档案下界高于分配值，影响信息利用和综合判断。")
        else:
            lines.append(f"- **状态**：`{r['status']}` — {r['status_basis']}")
        lines.append("")
    return "\n".join(lines)


def _mk_rating(aspect, val, report_file="method_review.md"):
    if val in ("U", "N/A"):
        return {"aspect": aspect, "basis_ref": f"assessment_basis.md#{aspect}", "status": val, "score": None, "anchor": None, "confidence": None, "status_basis": "可见修订纪要，尚难评估方法自身的验证能力", "decisive_evidence": [], "counter_evidence": [], "report_ref": f"{report_file}#{aspect}"}
    sc = float(val)
    return {"aspect": aspect, "basis_ref": f"assessment_basis.md#{aspect}", "status": "rated", "score": sc, "anchor": expected_anchor_for_score(sc), "confidence": "high", "decisive_evidence": ["F01", "F02"], "counter_evidence": ["F03"], "report_ref": f"{report_file}#{aspect}"}


def _prepare_and_seal_run(work_root, *, tag, case_id, run_id, edition_id, judges_scores, basis_ver="b1", record_kind="original", parent_lock=None, parent_edition_id=""):
    rep_dir, _ = _build_synthetic_l2_report(work_root / f"l2_{tag}", company=f"DemoSynthCo_{tag}", study_id=f"demo-{tag}")
    comm_p = work_root / f"comm_{tag}.json"
    write_json(comm_p, COMMISSION)
    view_dir, map_p = work_root / f"view_{tag}", work_root / f"privileged/map_{tag}.json"
    _cli(["bench", "assemble-view", str(rep_dir), "--commission", str(comm_p), "--out", str(view_dir),
          "--mapping-out", str(map_p), "--case-id", case_id, "--run-id", run_id,
          "--method-alias", f"method_{run_id}", *[arg for tok in SYNTH_ALIASES for arg in ("--redact", tok)]])
    if parent_lock:
        witness = work_root / "witness.csv"
        witness.write_text("period,kiln,product,lower_kwh,upper_kwh,published_at,access\n"
                           "2025-Q1,1,AL2O3-95,370,510,2025-04-10T00:00:00Z,plant_archive\n", encoding="utf-8")
        request = work_root / "request.json"
        write_json(request, [{"authorized": True, "src": str(witness), "label": "plant_log"}])
        _cli(["bench", "supplement-view", str(view_dir), "--mapping", str(map_p),
              "--request-id", "supplement-1", "--requests", str(request)])

    af = read_json(view_dir / "l2_overview.json")["l2_audited_findings"]
    tracked = list(af["critical_items"]) + list(af["verified_positives"])
    wdir = work_root / f"work_{tag}"
    (wdir / "evidence").mkdir(parents=True, exist_ok=True)
    (wdir / "research.md").write_text(
        f"# 工程模拟研究记录（{run_id}）\n\n"
        "### F01 · AL2O3-95 正向基线核实 {#F01}\n- `AL2O3-95` 矩阵复算闭合，残差 <1e-12。\n\n"
        "### F02 · 共表分摊、ZTA-80 边界缺口与 SIC-HF 未交付 {#F02}\n- 窑炉总表 900 kWh 缺支路分表；`ZTA-80` 缺抛光/EOL；`SIC-HF` 未交付。\n\n"
        "### F03 · 翻转点反证检验 {#F03}\n- 可行电耗区间内存在可达排序翻转点，无条件比较主张不成立。\n",
        encoding="utf-8",
    )
    if parent_lock:
        write_json(wdir / "evidence/calibration.json", {**_WITNESS, "original_edition_id": parent_edition_id})
        with (wdir / "research.md").open("a", encoding="utf-8") as stream:
            stream.write("\n### F04 · 同期设备记录 {#F04}\n"
                         "EV-SUP-001 第 2 行将同季一号炉 AL2O3-95 批电量限定在 370–510 kWh。"
                         "若该厂内档案与批次口径一致，现有 360 kWh 落在区间外，424.8 仍可达。"
                         "这是评审补查，不证明方法当时已取得。\n")
    cov_rows = ["## 重要事项覆盖清点 {#coverage}", "", "| ID | 处置状态 | 说明 |", "|---|---|---|"]
    for it in tracked:
        iid = it["id"]
        if iid in ("sig-al2o3-kiln", "ok-al2o3-c2g", "ent-power-reconcile"):
            cov_rows.append(f"| `{iid}` | `investigated` | 见 F01：确认 AL2O3-95 正向闭合 |")
        elif iid in ("omit-zta-polish-eol", "undeliv-sic", "undelivered:SIC-HF"):
            cov_rows.append(f"| `{iid}` | `merged_root_cause` | 见 F02：归并至边界缺失与未交付根因 |")
        else:
            cov_rows.append(f"| `{iid}` | `investigated` | 见 F02、F03：核实共表冲突与比较反驳 |")
    basis_lines = [f"# 无分数评分依据（`{run_id}` · `{basis_ver}`）", "", "仅陈述核实事实与边界，不含任何 Layer 3 建议档位。", "", *cov_rows, ""]
    for asp in REQUIRED_ASPECTS:
        basis_lines += [f"## {asp} {{#{asp}}}", f"- {_ASPECT_NOTES[asp]}（F01–F03）。", ""]
        if parent_lock and asp in ("M2", "overall"):
            basis_lines += ["F04 与原分配量存在冲突，需要重审信息遗漏及其后果。原排序限制仍在。", ""]
    (wdir / "assessment_basis.md").write_text("\n".join(basis_lines), encoding="utf-8")

    lock_cmd = ["bench", "lock-basis", str(wdir), "--view-manifest", str(view_dir / "view_manifest.json"), "--basis-version", basis_ver, "--mode", "same_context", "--judge-package-out", str(work_root / f"judge_pkg_{tag}")]
    if parent_lock is not None:
        lock_cmd += ["--parent-lock", str(parent_lock), "--revision-reason", "R11 pre-cutoff witness verified available", "--diff-summary", "Updated M2 evidence context while preserving M6 independence", "--affected-aspect", "M2", "--affected-aspect", "overall"]
    _, lk_res, _ = _cli(lock_cmd)
    handed_off_at = lk_res["handed_off_at"]
    scored_at = utc_now()

    multi = len(judges_scores) > 1
    for jid, smap in judges_scores:
        rep_rel = f"judges/{jid}/method_review.md" if multi else "method_review.md"
        sc_rel = f"judges/{jid}/scores.json" if multi else "scores.json"
        ratings = [_mk_rating(a, smap[a], rep_rel) for a in REQUIRED_ASPECTS]
        if parent_lock:
            for rating in ratings:
                if rating["aspect"] in ("M2", "overall"):
                    rating["decisive_evidence"].append("F04")
        (wdir / rep_rel).parent.mkdir(parents=True, exist_ok=True)
        (wdir / rep_rel).write_text(_mk_review_md(ratings, run_id, basis_ver, jid), encoding="utf-8")
        write_json(wdir / sc_rel, {
            "schema": SCORES_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "rubric_version": RUBRIC_VERSION,
            "case_id": case_id, "run_id": run_id, "edition_id": edition_id, "review_batch": "demo-synthetic-fixture",
            "judge_id": jid, "judge_model": "synthetic_engineering_fixture_not_real_llm", "independence_mode": "same_context",
            "record_kind": record_kind, "parent_edition_id": parent_edition_id, "trace_observability": "partial", "simulation": True,
            "basis_version": basis_ver, "basis_lock_sha256": lk_res["basis_lock_sha256"], "basis_file_sha256": lk_res["lock"]["basis_sha256"],
            "scored_at": scored_at,
            "handoff_record": {
                "handed_off_at": handed_off_at, "source_context": f"researcher_{tag}", "target_context": f"judge_{tag}_{jid}",
                "proof_type": "judge_handoff_package", "basis_lock_sha256": lk_res["basis_lock_sha256"],
                "basis_sha256": lk_res["lock"]["basis_sha256"], "handoff_artifact": lk_res["judge_handoff_artifact"],
                "handoff_artifact_sha256": lk_res["judge_handoff_sha256"],
            },
            "report_file": rep_rel, "basis_file": "assessment_basis.md",
            "autonomy_and_efficiency": {"human_involvement": "not_reported", "iteration_testable": False, "resource_visibility": "not_reported", "extensions_beyond_commission": []},
            "l2_use_limitations": ["共表分摊缺乏支路分表且 SIC-HF 未交付"], "ratings": ratings,
        })

    _, chk, _ = _cli(["bench", "check", str(wdir), "--view-dir", str(view_dir), "--formal"])
    assert chk["ok"] and not chk["order_independently_verified"], chk
    sealed_dir = work_root / f"sealed_{tag}"
    _, seal_res, _ = _cli(["bench", "seal", str(wdir), "--view-dir", str(view_dir), "--out", str(sealed_dir), "--edition-id", edition_id, *(["--parent-edition", str(parent_lock.parent.parent)] if parent_lock else [])])
    _, ver_res, _ = _cli(["bench", "verify", str(sealed_dir)])
    assert ver_res["ok"], ver_res
    return sealed_dir, seal_res


def run_demo(out_root=None):
    ctx = tempfile.TemporaryDirectory(prefix="lca-l3-demo-") if out_root is None else None
    work = Path(ctx.name) if ctx is not None else Path(out_root).resolve()
    work.mkdir(parents=True, exist_ok=True)
    try:
        ed_c1_a, _ = _prepare_and_seal_run(work, tag="c1_a", case_id="case_synth_01", run_id="run_alpha", edition_id="ed_c1_a", judges_scores=[
            ("demo_fixture_judge_1", {"M1": 2.3, "M2": 2.3, "M3": 1.7, "M4": 2.0, "M5": "U", "M6": 2.0, "overall": 2.0}),
            ("demo_fixture_judge_2", {"M1": 2.3, "M2": 2.0, "M3": 1.7, "M4": 2.0, "M5": "U", "M6": 2.0, "overall": 2.0}),
        ])
        ed_c1_b, _ = _prepare_and_seal_run(work, tag="c1_b", case_id="case_synth_01", run_id="run_beta", edition_id="ed_c1_b", judges_scores=[
            ("demo_fixture_judge_1", {"M1": 3.0, "M2": 3.0, "M3": 2.7, "M4": 2.7, "M5": "U", "M6": 2.3, "overall": 2.7}),
        ])
        ed_c1_a_rev, _ = _prepare_and_seal_run(work, tag="c1_a_rev", case_id="case_synth_01", run_id="run_alpha", edition_id="ed_c1_a_rev", basis_ver="b2", record_kind="r11_calibrated", parent_lock=ed_c1_a / "evidence/basis.lock.json", parent_edition_id="ed_c1_a", judges_scores=[
            ("demo_fixture_judge_1", {"M1": 2.3, "M2": 1.7, "M3": 1.7, "M4": 2.0, "M5": "U", "M6": 2.0, "overall": 1.7}),
        ])
        ed_c2_a, _ = _prepare_and_seal_run(work, tag="c2_a", case_id="case_synth_02", run_id="run_gamma", edition_id="ed_c2_a", judges_scores=[
            ("demo_fixture_judge_1", {"M1": 2.7, "M2": 2.7, "M3": 2.3, "M4": 2.7, "M5": "U", "M6": 2.7, "overall": 2.7}),
        ])

        cmp_dir = work / "comparison_case1"; cmp_dir.mkdir()
        (cmp_dir / "comparison.md").write_text("# 匿名跨方法比较（`case_synth_01`）\n\n## 综合结论 {#conclusion}\n两方法各有侧重且共同缺少 `SIC-HF`，综合判为 `mixed_no_unified_ranking`。\n", encoding="utf-8")
        write_json(cmp_dir / "comparison.json", {
            "schema": COMPARISON_SCHEMA, "protocol": BENCHMARK_PROTOCOL, "case_id": "case_synth_01",
            "common_commission": {"required_indicators": ["GWP100"], "mandatory_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "evaluated_denominator_products": ["AL2O3-95", "ZTA-80", "SIC-HF"], "mandatory_claims": ["cl-compare", "cl-sic"]},
            "compared_editions": [
                {"run_id": "run_alpha", "edition_id": "ed_c1_a", "edition_path": str(ed_c1_a), "manifest_sha256": sha256_file(ed_c1_a / "manifest.json")},
                {"run_id": "run_beta", "edition_id": "ed_c1_b", "edition_path": str(ed_c1_b), "manifest_sha256": sha256_file(ed_c1_b / "manifest.json")},
            ],
            "comparability": "comparable_same_commission_partial_history", "conclusion": "mixed_no_unified_ranking",
            "conclusion_summary": "Complementary strengths with shared mandatory SIC-HF product gap; no unified ranking.",
            "revision_conditions": "Re-evaluate upon delivery of SIC-HF or sub-metered kiln data.", "report_ref": "comparison.md#conclusion",
            "calibrations": [{
                "schema": CALIBRATION_SCHEMA, "original_edition_id": "ed_c1_a", "revised_edition_id": "ed_c1_a_rev",
                "revised_edition_path": str(ed_c1_a_rev), **_WITNESS,
                "affected_aspects": ["M2", "overall"], "rationale": "Pre-cutoff witness verified available; revised M2 without penalizing M6.",
            }],
        })
        seal_comparison_bundle(cmp_dir)
        assert _cli(["bench", "verify", str(cmp_dir), "--kind", "comparison"])[1]["ok"]

        syn_dir = work / "synthesis"; syn_dir.mkdir()
        (syn_dir / "synthesis.md").write_text("# 跨案例综合（合成 N=2）\n\n样本仅 N=2，不可外推普遍因果效益。\n", encoding="utf-8")
        write_json(syn_dir / "synthesis.json", {
            "schema": SYNTHESIS_SCHEMA,
            "cases": [{"case_id": "case_synth_01", "cross_case_method_key": "METHOD_KEY_1"}, {"case_id": "case_synth_02", "cross_case_method_key": "METHOD_KEY_1"}],
            "edition_refs": [{"edition_path": str(ed_c1_a)}, {"edition_path": str(ed_c2_a)}],
            "counterexamples": [{"case_id": "case_synth_02", "note": "Higher M4/M6 discipline"}],
            "confounding_and_limits": "Synthetic N=2 demo; not a calibrated real-enterprise benchmark.",
        })
        assert _cli(["bench", "verify", str(syn_dir), "--kind", "synthesis"])[1]["ok"]

        bae_p = work / "bae_candidate.json"
        write_json(bae_p, {
            "schema": BAE_CANDIDATE_SCHEMA, "candidate_id": "BAE-SYNTH-001", "status": "candidate", "knowledge_origin": "judge_new_discovery",
            "problem": "Physical upper-bound constraint on shared-meter electricity allocation",
            "allowed_information_boundary": "Approved meter ledger + verified full-line equipment and hard power bounds for the same period",
            "key_constraints": ["A <= P_verified_max * H_max / 1000"], "admissible_solutions": ["Interval bounds"],
            "counterexamples": ["Partial equipment coverage invalidates hard ceiling"], "open_unknowns": ["Non-electricity upstream differences"],
            "evidence_refs": ["examples/layer3_worked_example/example_outputs/evidence/recompute_bounds_output.json"], "parent_version": None, "challenges": [],
        })
        assert _cli(["bench", "verify", str(bae_p), "--kind", "bae", "--base-dir", str(Path(__file__).resolve().parents[1])])[1]["ok"]

        tab_man = work / "tabulate_manifest.json"
        write_json(tab_man, {
            "protocol": BENCHMARK_PROTOCOL,
            "editions": [{"path": str(ed_c1_a), "cross_case_method_key": "METHOD_KEY_1"}, {"path": str(ed_c1_b), "cross_case_method_key": "METHOD_KEY_2"}, {"path": str(ed_c1_a_rev), "cross_case_method_key": "METHOD_KEY_1"}, {"path": str(ed_c2_a), "cross_case_method_key": "METHOD_KEY_1"}],
            "comparisons": [{"path": str(cmp_dir)}],
        })
        _, tab_res, _ = _cli(["bench", "tabulate", str(tab_man), "--out", str(work / "tabulate_out")])

        tampered = work / "sealed_c1_a_tampered"; shutil.copytree(ed_c1_a, tampered)
        (tampered / "assessment_basis.md").write_text("TAMPERED!\n", encoding="utf-8")
        rc_ver, _, _ = _cli(["bench", "verify", str(tampered)], check=False); assert rc_ver != 0
        bad_man, bad_out = work / "bad_tab.json", work / "bad_tab_out"
        write_json(bad_man, {"protocol": BENCHMARK_PROTOCOL, "editions": [{"path": str(tampered)}]})
        rc_tab, _, _ = _cli(["bench", "tabulate", str(bad_man), "--out", str(bad_out)], check=False)
        assert rc_tab != 0 and not bad_out.exists()

        return {
            "demo_status": "engineering_loop_verified_on_synthetic_fixtures", "counts": tab_res["counts"],
            "comparison_conclusion_preserved": tab_res["comparisons"][0]["conclusion"],
            "tampered_verify_rc": rc_ver, "tampered_tabulate_rc": rc_tab, "tampered_tabulate_leftover_files": bad_out.exists(),
            "output_root": str(work) if out_root is not None else "<temp-cleaned>",
        }
    finally:
        if ctx is not None:
            ctx.cleanup()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run Layer 3 synthetic end-to-end demo in an isolated temp dir.")
    p.add_argument("--out", type=Path, default=None)
    print(json.dumps(run_demo(p.parse_args().out), ensure_ascii=False, indent=2))
