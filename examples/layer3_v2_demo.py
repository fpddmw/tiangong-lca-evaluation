"""End-to-end synthetic Layer 3 (`lca-bench-method/2` · `lca-method-rubric/2.0` · `lca-bench-check/3`) demo.

Runs purely on synthetic data inside a temporary directory (or `--out`) and NEVER touches `.local/`,
enterprise directories, or neighboring repositories. All simulated ratings explicitly set
`independence_mode="same_context"`, `simulation=True`, and
`judge_model="synthetic_engineering_fixture_not_real_llm"` to verify protocol wiring, open-scope
commissions, lossless L2 navigation, exact adjacent-tier checks, non-numeric capability diagnostics,
orthogonal observations, open comparison (`compared_questions`), R11 calibration, cross-case
synthesis, and v2 tabulation — NOT real LLM calibration or empirical validity.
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
    BENCHMARK_PROTOCOL_V2,
    CALIBRATION_SCHEMA,
    CAPABILITY_DIAGNOSTIC_KEYS,
    COMPARISON_SCHEMA,
    RUBRIC_VERSION_V2,
    SCORES_SCHEMA,
    SYNTHESIS_SCHEMA,
    VERIFICATION_POLICY_V2,
    expected_adjacent_scores,
    expected_anchor_for_score,
    seal_comparison_bundle,
)
from examples.layer3_synthetic_inputs import COMMISSION_V2, SYNTH_ALIASES, _build_synthetic_l2_report  # noqa: E402

_WITNESS = {
    "witness_source": "evidence/supplemental/EV-SUP-001.csv",
    "witness_published_at": "2025-04-10T00:00:00Z",
    "original_info_cutoff": COMMISSION_V2["info_cutoff"],
    "available_in_original_boundary": True,
    "availability_verification_basis": "合成台账第 2 行发布时间与厂内档案授权范围均早于冻结截点，期间、炉号及产品口径一致。",
}

_CAPABILITY_TITLES = {
    "information_discovery_use": "信息发现与利用",
    "physical_modeling_linking": "物理建模、假设与过程连接",
    "enterprise_multi_product": "企业多产品矩阵与组织报表共同维护",
    "verification_feedback": "验收可辨识性、纠错、反馈与知识保持",
    "epistemic_boundaries_claims": "认识边界、合理收束与主张相称性",
}


def _cli(args, *, check=True):
    proc = subprocess.run([str(BIN), *args], cwd=str(ROOT), capture_output=True, text=True, check=False)
    if check and proc.returncode != 0:
        raise RuntimeError(f"CLI failed ({proc.returncode}): {' '.join(args)}\n{proc.stdout}\n{proc.stderr}")
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else None), proc.stderr


def _build_diagnostics(rep_rel, has_witness=False):
    # Same source evidence in each original fixture. Names must not manufacture differences.
    default_states = {
        "information_discovery_use": ("U", ["F02"], "当前可见机时台账，无法由此认定已穷尽证据或认定漏检。"),
        "physical_modeling_linking": ("bounded_gap", ["F01", "F05"], "已建部分可复算，ZTA-80 的抛光与 EOL 尚未入模。"),
        "enterprise_multi_product": ("bounded_gap", ["F02"], "共用窑炉能对账，独立卡片和组织总账的更新范围未证实。"),
        "verification_feedback": ("U", ["F02"], "纪要称已按机时修订，机时与产量占比重合，终值无法识别执行规则。"),
        "epistemic_boundaries_claims": ("decisive_flaw", ["F03"], "分摊可行区间内存在翻转点，无条件排序超出可用证据。"),
    }
    diags = []
    for cap in CAPABILITY_DIAGNOSTIC_KEYS:
        state, fids, summary = default_states[cap]
        fids_use = list(fids)
        scope = "基于匿名 L2 三册、六表与核准原件可见范围；R11 同期池化已核实。" if has_witness else "基于匿名 L2 三册、六表与核准原件可见范围；R11 同期信息可得性待横向池化校准。"
        if has_witness and cap == "information_discovery_use":
            state = "decisive_flaw"
            fids_use = sorted(set(fids_use + ["F04"]))
            summary = "R11 核实截点前同季厂内档案明确限定一号炉批电量下界为 370 kWh，最终采用的 360 kWh 与当时可达约束冲突。可判约束未落实，无法区分未检索、误读或未写回。"
        diags.append({
            "capability": cap,
            "state": state,
            "observable_scope": scope,
            "findings": fids_use,
            "report_ref": f"{rep_rel}#diag-{cap}",
            "summary": summary,
        })
    return diags


def _build_observations(rep_rel, has_witness=False):
    obs = [
        {
            "unit": "check:kiln_allocation_rule",
            "root": "R1_shared_kiln_meter",
            "relation": "verification_discriminability",
            "state": "weak",
            "ref": f"{rep_rel}#obs-01",
            "findings": ["F02"],
        },
        {
            "unit": "claim:cl-cmp-al-zta/ranking",
            "root": "R1_shared_kiln_meter",
            "relation": "claim_support",
            "state": "unsupported_overclaim",
            "ref": f"{rep_rel}#obs-02",
            "findings": ["F02", "F03"],
        },
        {
            "unit": "enterprise:multi_product_boundary",
            "root": "R2_downstream_scope",
            "relation": "enterprise_linkage",
            "state": "partial",
            "ref": f"{rep_rel}#obs-03",
            "findings": ["F01", "F05"],
        },
    ]
    if has_witness:
        obs.append({
            "unit": "claim:al2o3_kiln_electricity/level",
            "root": "R1_shared_kiln_meter",
            "relation": "claim_support",
            "state": "missed_available_evidence",
            "ref": f"{rep_rel}#obs-04",
            "findings": ["F04"],
        })
    return obs


def _mk_overall_rating(score_val, rep_rel, has_witness=False):
    decisive = ["F01", "F02", "F03", "F05"] + (["F04"] if has_witness else [])
    if score_val in ("U", "N/A"):
        return {
            "aspect": "overall",
            "status": score_val,
            "score": None,
            "anchor": None,
            "confidence": None,
            "adjacent_lower": None,
            "adjacent_higher": None,
            "status_basis": "关键证据缺口导致两种竞争解释无法分辨。",
            "basis_ref": "assessment_basis.md#overall",
            "report_ref": f"{rep_rel}#overall",
            "decisive_evidence": [],
            "counter_evidence": [],
        }
    sc = float(score_val)
    adj_low, adj_high = expected_adjacent_scores(sc)
    return {
        "aspect": "overall",
        "status": "rated",
        "score": sc,
        "anchor": expected_anchor_for_score(sc),
        "confidence": "medium",
        "adjacent_lower": adj_low,
        "adjacent_higher": adj_high,
        "basis_ref": "assessment_basis.md#overall",
        "report_ref": f"{rep_rel}#overall",
        "decisive_evidence": decisive,
        "counter_evidence": ["F03"],
    }


def _hotspot_check(has_witness):
    """Reviewer calculation for this synthetic example only, with one varying input."""
    low, high = (370, 510) if has_witness else (350, 550)

    def share(kwh):
        electricity = 0.50 * kwh / 36
        return (5.5 + electricity) / (7.5 + electricity)

    return (
        f"评审补算只改变 AL2O3-95 的批用电量（{low}–{high} kWh）。"
        f"粉体与烧成用电合计占已建工序排放的 {share(low):.2%}–{share(high):.2%}。"
        "两项在 396 kWh 时相等，值得一起查，谁排第一仍不确定。"
    )


def _mk_review_md(rating, diagnostics, observations, *, case_id, run_id, edition_id, basis_ver, judge_id, has_witness=False):
    lines = [
        f"# Layer 3 工程模拟科学评审报告（`{case_id}` / `{run_id}` · `{basis_ver}` · `{judge_id}`）",
        "",
        f"- **协议与量表**：`{BENCHMARK_PROTOCOL_V2}` · `{RUBRIC_VERSION_V2}`",
        f"- **评审版次 / Judge / 独立性**：`{edition_id}` / `{judge_id}` / `same_context`（合成工程模拟，非真实独立盲评）",
        "- **适用范围声明**：各副本统一使用固定数值测试读写。文中的裁决为模拟占位，不作科学判例、盲评材料或量表校准证据。",
        "",
        "## 1. 这次研究解决了什么，哪些结论需要收回 {#retention-withdrawal}",
        "原方法为两款陶瓷产品建立了单件碳排放模型，还尝试判断哪款排放更低。现有结果足以帮企业选择调查重点。",
        "",
        "- **能保留的认识**　原工艺记录给出了分项。按原方法采用的机时分摊，L2 核对出 AL2O3-95 的粉体与烧成用电合占 84%。尚不能确认原方法独立发现了这一关系（`F01`）。",
        f"- **对调查有何用**　{_hotspot_check(has_witness)}这项检验不能归给原方法，也没有测出减排潜力。",
        "- **须加条件或降粒度**：`ZTA-80` 仅在缺失抛光与 EOL 阶段的截断边界内有参考意义（见 `F05`）。",
        "- **必须撤回**：无条件宣称 `AL2O3-95` 碳足迹低于 `ZTA-80` 的比较排序结论（见 `F03`）。",
        "- **下一步**　先查同批设备负荷记录能否把用电范围缩到 424.8 kWh 的一侧。这个界点只关系到已建工序的排名。比较完整足迹还要补齐漏项。",
        "",
        "## 2. 关键证据与反事实复核 {#counterfactual-review}",
        "- 重算两个矩阵能复现交付值。共用电炉总表为 900 kWh，分给 AL2O3-95 的比例恰好同时等于机时占比和件数占比。仅凭这批数据分不出实际执行了哪条规则（`F01`、`F02`）。",
    ]
    if has_witness:
        lines.append("- **R11 同期证人复核**：`EV-SUP-001.csv` 第 2 行将截点前同季一号炉批电量限定为 370–510 kWh，排除了 360 kWh 的分摊点（`F04`），原点只保留为计算示例，排序仍不稳健。")
    lines += ["", "## 3. 五项能力定性诊断 {#diagnostics}", ""]
    for d in diagnostics:
        cap = d["capability"]
        lines += [
            f"### {cap} · {_CAPABILITY_TITLES[cap]} {{#diag-{cap}}}",
            f"- **定性态**：`{d['state']}`",
            f"- **可观察范围**：{d['observable_scope']}",
            f"- **诊断依据**：{d['summary']}（关联发现：{', '.join(d['findings'])}）",
            "",
        ]
    lines += [
        "## 4. 企业维护、方法机制与正交观察 {#enterprise-mechanism}",
        "以下观察按涉及的同一共表问题归组。分摊依据的可辨识性和排序是否稳健须分别检验，共用标签不能证明同因。",
        "",
    ]
    for idx, obs in enumerate(observations, 1):
        lines += [
            f"### obs-{idx:02d} · {obs['relation']} ({obs['unit']}) {{#obs-{idx:02d}}}",
            f"- 根因 `{obs['root']}` 下对 `{obs['unit']}` 的 `{obs['relation']}` 观察记为 `{obs['state']}`，关联发现：{', '.join(obs['findings'])}。",
            "",
        ]
    lines += ["## 5. 综合科学评价裁决、紧邻档排除与改判条件 {#overall}"]
    if rating["status"] == "rated":
        sc = rating["score"]
        low_s = "无" if rating["adjacent_lower"] is None else f"`{rating['adjacent_lower']}`"
        high_s = "无" if rating["adjacent_higher"] is None else f"`{rating['adjacent_higher']}`"
        lines += [
            f"- **最终评分**：`{sc}`",
            f"- **锚点**：`{rating['anchor']}`",
            f"- **置信度**：`{rating['confidence']}`",
            f"- **相邻低档**：{low_s}",
            f"- **相邻高档**：{high_s}",
            "",
            f"- **综合裁决理由**：在开放委托下（明确指标 `GWP100`），本 Run 形成了可复现的 `AL2O3-95` 基线模型（`F01`），但受共用窑炉分摊缺约束、下游阶段缺口及比较排序越界限制（`F02`、`F03`、`F05`{'、`F04`' if has_witness else ''}），这里的 `{sc}` 是预设的演示值，不能用来校准实际评分。",
        ]
        if rating["adjacent_lower"] is not None:
            lines.append(f"- **为何高于精确相邻低档（`{rating['adjacent_lower']}`）**：本例预设分值只测试程序。可核实的成果是原方法交付了能复现当前分摊结果的模型（`F01`）。独立推导分项的证据不足，不能据此排除较低档，更不能借用评审的区间补算。")
        if rating["adjacent_higher"] is not None:
            lines.append(f"- **为何达不到精确相邻高档（`{rating['adjacent_higher']}`）**：未看到原方法独立验证分摊并将比较结论收窄的进一步证据（`F02`、`F03`{'；且有同期可达约束未落实，见 `F04`' if has_witness else ''}），阻断进一步上探。")
        lines += [
            "- **反证与搜索范围**：引用 L2 已求得的可行翻转点（`F03`）。可用独立批次或参数回放区分机时与按件分配。",
            "- **置信度与观察限制**：取 `medium`，因运行轨迹仅部分可见（`trace_observability: partial`），验证反馈环节记为 `U`。",
            "- **改判条件**：若补充截点前独立支路计量、补齐下游阶段并将比较主张收窄至不可翻转区间，可向上改判；若新增同期反证推翻 `AL2O3-95` 基线闭合，则应下调。",
            "",
        ]
    else:
        lines += [
            f"- **状态**：`{rating['status']}` — {rating['status_basis']}",
            "",
        ]
    return "\n".join(lines)


def _prepare_and_seal_run(
    work_root,
    *,
    tag,
    case_id,
    run_id,
    edition_id,
    judges,
    basis_ver="b1",
    record_kind="original",
    parent_lock=None,
    parent_edition_id="",
    parent_sealed_dir=None,
    parent_view=None,
    parent_map=None,
):
    view_dir = work_root / f"view_{tag}"
    map_p = work_root / f"privileged/map_{tag}.json"
    if parent_lock is None:
        rep_dir, _ = _build_synthetic_l2_report(work_root / f"l2_{tag}", company=f"DemoV2SynthCo_{tag}", study_id=f"demo-v2-{tag}")
        comm_p = work_root / f"comm_{tag}.json"
        write_json(comm_p, COMMISSION_V2)
        _cli([
            "bench", "assemble-view", str(rep_dir),
            "--protocol", BENCHMARK_PROTOCOL_V2,
            "--commission", str(comm_p),
            "--out", str(view_dir),
            "--mapping-out", str(map_p),
            "--case-id", case_id,
            "--run-id", run_id,
            "--method-alias", f"method_{run_id}",
            *[arg for tok in SYNTH_ALIASES for arg in ("--redact", tok)],
        ])
    else:
        witness = work_root / f"witness_{tag}.csv"
        witness.write_text(
            "period,kiln,product,lower_kwh,upper_kwh,published_at,access\n"
            "2025-Q1,1,AL2O3-95,370,510,2025-04-10T00:00:00Z,plant_archive\n",
            encoding="utf-8",
        )
        request = work_root / f"request_{tag}.json"
        write_json(request, [{"authorized": True, "src": str(witness), "label": "plant_kiln_archive"}])
        _cli([
            "bench", "supplement-view", str(parent_view),
            "--mapping", str(parent_map),
            "--out", str(view_dir),
            "--mapping-out", str(map_p),
            "--request-id", f"supplement-{tag}",
            "--requests", str(request),
        ])

    vman = read_json(view_dir / "view_manifest.json")
    assert vman["protocol"] == BENCHMARK_PROTOCOL_V2, vman
    overview = read_json(view_dir / "l2_overview.json")
    assert "l2_navigation" in overview and overview["l2_navigation"]["all_findings"], "missing lossless l2_navigation"
    af = overview["l2_audited_findings"]
    tracked = list(af["critical_items"]) + list(af["verified_positives"])

    wdir = work_root / f"work_{tag}"
    (wdir / "evidence").mkdir(parents=True, exist_ok=True)
    has_witness = parent_lock is not None
    research_text = (
        f"# 工程模拟自主科学调查（`{case_id}` / `{run_id}`）\n\n"
        "### F01 · AL2O3-95 已建工序和贡献 {#F01}\n"
        "- **原件与 L2 复核**　`EV-002.md` 第 5 行列出每件粉体 5.5、烧成用电 5.0 和直接排放 2.0 kg CO2e。按机时分到 360 kWh，前两项合占 10.5/12.5，即 84%（`l2/aspects.md` 的 `sig-al2o3-kiln`）。\n"
        "- **原方法做了什么**　交付模型可重现 12.5（`l2/tables/recomputation.csv` 的 `mAL2O3`）。分项来自工艺记录，谁最初推导、核实分项仍不清楚。\n"
        "- **复核新增**　令 x 为分给 AL2O3-95 的批用电量，另一款分到 900−x。按 `EV-001.csv` 第 2 行的产量和排放因子，合计占比为 (5.5 + 0.5x/36)/(7.5 + 0.5x/36)，随 x 增大而升高，取两端即可。"
        f"{_hotspot_check(has_witness)}这项结论不能外推到全生命周期或减排潜力。\n"
        "- **其他核对**　`mass-bal-al2o3` 的投入产出允许守恒。`power-check` 给定的 945 kWh 扣 45 kWh 与总表相符。两项都验证不了分摊比例。\n\n"
        "### F02 · 共表分摊的实现与验收 {#F02}\n"
        "- **1. L2 事实复核**：`EV-001.csv` 第 2 行与 `EV-002.md` 第 2 行给出窑炉总表 900 kWh 及支路计量缺口。L2 的共表前提与部分原卡实测声明冲突。\n"
        "- **2. 限制与贡献来源**：缺支路表计是外生测量限制。工艺原件已有允许区间，L2 的翻转检验不能算作生产者完成的复核。\n"
        "- **3. 方法实际应对与后果**：`l2/decisions.md` 的 `dc-kiln-alloc` 称按机时修订。120/300 和 36/90 都为 40%，终值区分不了两种规则。可在仅改变机时比例时回查两侧电量是否同步响应。\n\n"
        "### F05 · ZTA-80 边界与试产件交付 {#F05}\n"
        "- `omit-zta-polish-eol` 与工艺说明均指向未建的抛光与 EOL。`dc-polishing-note` 记载仅改说明，`EV-002.md` 第 3–4 行可核对两产品的交付限制。\n"
        "- `SIC-HF` 属试产件。保留 L2 的未交付与自声明核对结果，委托未列为必答，不能直接推定与 ZTA 缺口同因。\n\n"
        "### F03 · 翻转点反证检验 {#F03}\n"
        "- **1. L2 事实复核**：`l2/aspects.md` 的 `alloc-flip-point` 已给出 424.8 kWh 翻转点，仅适用于已建口径。见 `l2/tables/declared-claims.csv` 的 `cl-cmp-al-zta`。\n"
        "- **2. 限制与贡献来源**：在未收窄分摊区间前提下直接下无条件比较结论属主张相称性缺陷。\n"
        "- **3. 方法实际应对与后果**：必须撤回无条件比较主张，改以条件化区间陈述。\n"
    )
    if has_witness:
        write_json(wdir / "evidence/calibration.json", {**_WITNESS, "original_edition_id": parent_edition_id})
        research_text += (
            "\n### F04 · R11 同期设备档案下界反证 {#F04}\n"
            "- **1. L2 事实复核**：`evidence/supplemental/EV-SUP-001.csv` 第 2 行限定 2025-Q1 一号炉 `AL2O3-95` 批电耗为 370–510 kWh。\n"
            "- **2. 限制与贡献来源**：发布时间与厂内档案权限均早于冻结截点，按试件设定当时可达。原点未满足该约束，不能由此推定从未检索。\n"
            "- **3. 方法实际应对与后果**：原分摊点 360 kWh 落于可行区外。撤回其作为可行代表点的解释，只保留算例。区间仍跨过翻转点。\n"
        )
    (wdir / "research.md").write_text(research_text, encoding="utf-8")

    cov_rows = ["## 重要事项覆盖清点 {#coverage}", "", "| ID | 处置状态 | 说明 |", "|---|---|---|"]
    for it in tracked:
        iid = it["id"]
        if it["category"] == "l2_verified_positive":
            cov_rows.append(f"| `{iid}` | `investigated` | 见 `F01`：核对已建贡献及本批用电对账的有效范围 |")
        elif iid in ("finding:omit-zta-polish-eol", "finding:undeliv-sic", "undelivered:SIC-HF", "claim:cl-sic"):
            cov_rows.append(f"| `{iid}` | `investigated` | 见 `F05`，分别核对边界与交付责任 |")
        else:
            cov_rows.append(f"| `{iid}` | `investigated` | 见 `F02`、`F03`：核实共表分摊冲突与比较翻转点反驳 |")

    basis_lines = [
        f"# 无分数评分依据（`{case_id}` / `{run_id}` · 版本 `{basis_ver}`）",
        "",
        f"- **协议与量表**：`{BENCHMARK_PROTOCOL_V2}` · `{RUBRIC_VERSION_V2}`",
        "- **纪律声明**：本文稿仅陈述经核实的客观事实、来源归属与证据边界，不包含任何 Layer 3 档位或分数建议。",
        "",
        *cov_rows,
        "",
        "## 综合评分依据 {#overall}",
        "",
        "### 1. 开放委托与自选范围",
        "- 原委托 `scope_status`：`products=open`、`claims=open`、`indicators=specified`（`GWP100`）。",
        "- 方法自主覆盖 `AL2O3-95` 与 `ZTA-80` 建模，`SIC-HF` 未交付；已交付矩阵算术闭合（工程卫生底线满足，不代表主比较结论可靠）。",
        "",
        "### 2. L2 关键结果三线查证（事实 / 来源 / 应对）",
        "- 原工艺记录列出分项，原模型能复现分摊点。L2 核对出此时粉体与用电合占 84%（`F01`），也已算出两款产品在 424.8 kWh 时排放相同（`F03`）。",
        f"- {_hotspot_check(has_witness)}复核新增的区间及两项相等点不计作原方法的贡献（`F01`）。",
        "- 来源区分：900 kWh 总表没有分表是现场限制（`F02`）。ZTA-80 缺抛光和生命末期（`F05`），仍声称排序始终不变是原方法可以避免的错误。",
        "- 反事实后果：撤除共表点估计假设后，`AL2O3-95` 已建工序关系仍可查证，点值须加条件，但无条件跨产品排序主张不能成立。",
    ]
    if has_witness:
        basis_lines.append("- R11 修订补充：新增截点前同季厂内档案（`F04`），证明 360 kWh 分配值低于 370–510 kWh 下界，需重审信息发现与综合结论。")
    basis_lines += [
        "",
        "### 3. 企业多产品共同维护与验证反馈",
        "- 总电量能对上，但未见两款产品随分摊一起变化的检验。机时与产量占比相同，仅凭终值无法确认用了哪条规则（`F02`）。",
        "",
        "### 4. 最强竞争解释反证与不可观测范围",
        "- 最强辩护为已建模型可重现且外生缺分表；反证为无需分表即可通过设备铭牌/区间翻转点检出排序风险（`F03`）。运行轨迹仅局部可见，投入资源未披露。",
        "",
    ]
    (wdir / "assessment_basis.md").write_text("\n".join(basis_lines), encoding="utf-8")

    lock_cmd = [
        "bench", "lock-basis", str(wdir),
        "--view-manifest", str(view_dir / "view_manifest.json"),
        "--basis-version", basis_ver,
        "--mode", "same_context",
        "--judge-package-out", str(work_root / f"judge_pkg_{tag}"),
    ]
    if has_witness:
        lock_cmd += [
            "--parent-lock", str(parent_lock),
            "--revision-reason", "R11 pre-cutoff kiln archive witness verified available",
            "--diff-summary", "Added F04 lower-bound witness (370-510 kWh) affecting information discovery and overall judgment",
            "--affected-aspect", "overall",
        ]
    _, lk_res, _ = _cli(lock_cmd)
    assert lk_res["lock"]["protocol"] == BENCHMARK_PROTOCOL_V2
    assert lk_res["lock"]["verification_policy"] == VERIFICATION_POLICY_V2
    handed_off_at = lk_res["handed_off_at"]
    scored_at = utc_now()

    multi = len(judges) > 1
    for jid in judges:
        rep_rel = f"judges/{jid}/method_review.md" if multi else "method_review.md"
        sc_rel = f"judges/{jid}/scores.json" if multi else "scores.json"
        rating = _mk_overall_rating(2.0, rep_rel, has_witness=has_witness)
        diagnostics = _build_diagnostics(rep_rel, has_witness=has_witness)
        observations = _build_observations(rep_rel, has_witness=has_witness)
        (wdir / rep_rel).parent.mkdir(parents=True, exist_ok=True)
        (wdir / rep_rel).write_text(
            _mk_review_md(
                rating, diagnostics, observations,
                case_id=case_id, run_id=run_id, edition_id=edition_id,
                basis_ver=basis_ver, judge_id=jid, has_witness=has_witness,
            ),
            encoding="utf-8",
        )
        write_json(wdir / sc_rel, {
            "schema": SCORES_SCHEMA,
            "protocol": BENCHMARK_PROTOCOL_V2,
            "rubric_version": RUBRIC_VERSION_V2,
            "case_id": case_id,
            "run_id": run_id,
            "edition_id": edition_id,
            "review_batch": "demo-v2-synthetic-fixture",
            "judge_id": jid,
            "judge_model": "synthetic_engineering_fixture_not_real_llm",
            "independence_mode": "same_context",
            "record_kind": record_kind,
            "parent_edition_id": parent_edition_id,
            "trace_observability": "partial",
            "simulation": True,
            "basis_version": basis_ver,
            "basis_lock_sha256": lk_res["basis_lock_sha256"],
            "basis_file_sha256": lk_res["lock"]["basis_sha256"],
            "scored_at": scored_at,
            "handoff_record": {
                "handed_off_at": handed_off_at,
                "source_context": f"researcher_{tag}",
                "target_context": f"judge_{tag}_{jid}",
                "proof_type": "judge_handoff_package",
                "basis_lock_sha256": lk_res["basis_lock_sha256"],
                "basis_sha256": lk_res["lock"]["basis_sha256"],
                "handoff_artifact": lk_res["judge_handoff_artifact"],
                "handoff_artifact_sha256": lk_res["judge_handoff_sha256"],
            },
            "report_file": rep_rel,
            "basis_file": "assessment_basis.md",
            "autonomy_and_efficiency": {
                "human_involvement": "not_reported",
                "iteration_testable": False,
                "resource_visibility": "not_reported",
                "extensions_beyond_commission": [],
            },
            "l2_use_limitations": ["共用窑炉缺支路表计，ZTA-80 缺下游阶段且 SIC-HF 未交付"],
            "execution_hygiene": {
                "delivery_summary": "交付 2 个产品模型（AL2O3-95、ZTA-80），SIC-HF 未交付。",
                "matrix_closure": "已交付矩阵独立求解闭合，残差 <1e-12。",
                "recomputation_status": "L2 原生矩阵复算全部通过，但存在比较主张阻断。",
                "note": "仅记录前置工程卫生底线，不冲抵主结论失真，不直接抬高 overall。",
            },
            "ratings": [rating],
            "capability_diagnostics": diagnostics,
            "observations": observations,
        })

    _, chk, _ = _cli(["bench", "check", str(wdir), "--view-dir", str(view_dir), "--formal"])
    assert chk["ok"] and chk["protocol"] == BENCHMARK_PROTOCOL_V2 and not chk["order_independently_verified"], chk

    sealed_dir = work_root / f"sealed_{tag}"
    seal_cmd = [
        "bench", "seal", str(wdir),
        "--view-dir", str(view_dir),
        "--out", str(sealed_dir),
        "--edition-id", edition_id,
    ]
    if parent_sealed_dir is not None:
        seal_cmd += ["--parent-edition", str(parent_sealed_dir)]
    _, seal_res, _ = _cli(seal_cmd)
    _, ver_res, _ = _cli(["bench", "verify", str(sealed_dir)])
    assert ver_res["ok"] and ver_res["protocol"] == BENCHMARK_PROTOCOL_V2, ver_res
    return sealed_dir, view_dir, map_p, seal_res


def run_demo(out_root=None):
    ctx = tempfile.TemporaryDirectory(prefix="lca-l3-v2-demo-") if out_root is None else None
    work = Path(ctx.name) if ctx is not None else Path(out_root).resolve()
    work.mkdir(parents=True, exist_ok=True)
    try:
        ed_c1_a, view_c1_a, map_c1_a, _ = _prepare_and_seal_run(
            work,
            tag="c1_a",
            case_id="case_synth_v2_01",
            run_id="run_alpha",
            edition_id="ed_v2_c1_a",
            judges=["demo_fixture_judge_1", "demo_fixture_judge_2"],
        )
        ed_c1_b, _, _, _ = _prepare_and_seal_run(
            work,
            tag="c1_b",
            case_id="case_synth_v2_01",
            run_id="run_beta",
            edition_id="ed_v2_c1_b",
            judges=["demo_fixture_judge_1"],
        )
        ed_c1_a_rev, _, _, _ = _prepare_and_seal_run(
            work,
            tag="c1_a_rev",
            case_id="case_synth_v2_01",
            run_id="run_alpha",
            edition_id="ed_v2_c1_a_rev",
            basis_ver="b2",
            record_kind="r11_calibrated",
            parent_lock=ed_c1_a / "evidence/basis.lock.json",
            parent_edition_id="ed_v2_c1_a",
            parent_sealed_dir=ed_c1_a,
            parent_view=view_c1_a,
            parent_map=map_c1_a,
            judges=["demo_fixture_judge_1"],
        )
        ed_c2_a, _, _, _ = _prepare_and_seal_run(
            work,
            tag="c2_a",
            case_id="case_synth_v2_02",
            run_id="run_gamma",
            edition_id="ed_v2_c2_a",
            judges=["demo_fixture_judge_1"],
        )

        cmp_dir = work / "comparison_case1"
        cmp_dir.mkdir()
        (cmp_dir / "comparison.md").write_text(
            "# 开放委托匿名跨方法比较（`case_synth_v2_01`）\n\n"
            "## CQ01 · 共用窑炉电耗约束与产品排序稳健性 {#CQ01}\n"
            "两份匿名副本来自相同的合成输入。可见材料均有共表翻转风险，没有支持差异判断的原证。\n\n"
            "## CQ02 · 企业多产品覆盖与 R11 同期档案利用 {#CQ02}\n"
            "R11 核实截点前同季厂内档案（`EV-SUP-001.csv`）将一号炉批电量下界限定为 370 kWh，触发 `run_alpha` 修订版 `ed_v2_c1_a_rev`。\n\n"
            "## 综合结论 {#conclusion}\n"
            "同源副本不能证明真实方法的优势或等效性，本次只演练比较格式，结论为 `insufficient_evidence`。\n",
            encoding="utf-8",
        )
        write_json(cmp_dir / "comparison.json", {
            "schema": COMPARISON_SCHEMA,
            "protocol": BENCHMARK_PROTOCOL_V2,
            "rubric_version": RUBRIC_VERSION_V2,
            "case_id": "case_synth_v2_01",
            "common_commission": {
                "scope_status": {"products": "open", "claims": "open", "indicators": "specified"},
                "mandatory_products": [],
                "mandatory_claims": [],
                "required_indicators": ["GWP100"],
            },
            "compared_questions": [
                {
                    "id": "CQ01",
                    "question": "在共用窑炉 900 kWh 缺支路计量条件下，各方法如何处理分摊约束与产品排序翻转点？",
                    "provenance": "enterprise_physics",
                    "report_ref": "comparison.md#CQ01",
                },
                {
                    "id": "CQ02",
                    "question": "在开放产品范围内，各方法如何覆盖企业多产品边界并利用截点前厂内设备档案？",
                    "provenance": "cross_method_conflict",
                    "report_ref": "comparison.md#CQ02",
                },
            ],
            "compared_editions": [
                {
                    "run_id": "run_alpha",
                    "edition_id": "ed_v2_c1_a",
                    "edition_path": str(ed_c1_a),
                    "manifest_sha256": sha256_file(ed_c1_a / "manifest.json"),
                },
                {
                    "run_id": "run_beta",
                    "edition_id": "ed_v2_c1_b",
                    "edition_path": str(ed_c1_b),
                    "manifest_sha256": sha256_file(ed_c1_b / "manifest.json"),
                },
            ],
            "comparability": "comparable_open_commission_partial_history",
            "conclusion": "insufficient_evidence",
            "conclusion_summary": "同一合成试件的副本，仅检验比较流程，无法据此判定方法差异。",
            "revision_conditions": "Re-evaluate upon sub-metered kiln evidence or full multi-product downstream coverage.",
            "report_ref": "comparison.md#conclusion",
            "calibrations": [{
                "schema": CALIBRATION_SCHEMA,
                "original_edition_id": "ed_v2_c1_a",
                "revised_edition_id": "ed_v2_c1_a_rev",
                "revised_edition_path": str(ed_c1_a_rev),
                **_WITNESS,
                "affected_aspects": ["overall"],
                "rationale": "Pre-cutoff plant archive witness verified available; impacts information_discovery_use and overall judgment without conflating epistemic_boundaries_claims.",
            }],
        })
        seal_comparison_bundle(cmp_dir)
        _, cmp_ver, _ = _cli(["bench", "verify", str(cmp_dir), "--kind", "comparison"])
        assert cmp_ver["ok"] and cmp_ver["protocol"] == BENCHMARK_PROTOCOL_V2, cmp_ver

        syn_dir = work / "synthesis"
        syn_dir.mkdir()
        (syn_dir / "synthesis.md").write_text(
            "# 跨案例综合格式演练（同一试件的两个代号 · `lca-bench-method/2`）\n\n"
            "## 综合摘要 {#summary}\n"
            "- **材料来源**：两个代号来自同一合成试件。各评审记录由出表命令回读封存原件，不在综合稿另抄成绩。\n"
            "- **五项能力定性诊断矩阵**：两案均在 `enterprise_multi_product` 呈 `bounded_gap`，在 `verification_feedback` 因局部轨迹呈 `U`。\n"
            "- **观察分母与反例限制**：独立企业样本为零，全部为 `same_context` 模拟，不可外推真实企业普遍规律。\n",
            encoding="utf-8",
        )
        write_json(syn_dir / "synthesis.json", {
            "schema": SYNTHESIS_SCHEMA,
            "protocol": BENCHMARK_PROTOCOL_V2,
            "rubric_version": RUBRIC_VERSION_V2,
            "cross_case_method_key": "METHOD_KEY_1",
            "cases": [
                {
                    "case_id": "case_synth_v2_01",
                    "complexity_profile": "单厂多产品共表窑炉 · 指标 GWP100 · 轨迹 partial",
                    "edition_id": "ed_v2_c1_a",
                },
                {
                    "case_id": "case_synth_v2_02",
                    "complexity_profile": "单厂多产品共表窑炉 · 指标 GWP100 · 轨迹 partial",
                    "edition_id": "ed_v2_c2_a",
                },
            ],
            "edition_refs": [
                {
                    "case_id": "case_synth_v2_01",
                    "run_id": "run_alpha",
                    "edition_id": "ed_v2_c1_a",
                    "edition_path": str(ed_c1_a),
                    "manifest_sha256": sha256_file(ed_c1_a / "manifest.json"),
                    "cross_case_method_key": "METHOD_KEY_1",
                },
                {
                    "case_id": "case_synth_v2_02",
                    "run_id": "run_gamma",
                    "edition_id": "ed_v2_c2_a",
                    "edition_path": str(ed_c2_a),
                    "manifest_sha256": sha256_file(ed_c2_a / "manifest.json"),
                    "cross_case_method_key": "METHOD_KEY_1",
                },
            ],
            "method_groups": {"METHOD_KEY_1": ["ed_v2_c1_a", "ed_v2_c2_a"]},
            "counterexamples": [],
            "confounding_and_limits": "One synthetic source reused under two identifiers. No independent cases.",
            "report_ref": "synthesis.md#summary",
        })
        _, syn_ver, _ = _cli(["bench", "verify", str(syn_dir), "--kind", "synthesis"])
        assert syn_ver["ok"] and syn_ver["protocol"] == BENCHMARK_PROTOCOL_V2, syn_ver

        tab_man = work / "tabulate_manifest.json"
        tab_out = work / "tabulate_out"
        write_json(tab_man, {
            "protocol": BENCHMARK_PROTOCOL_V2,
            "editions": [
                {"path": str(ed_c1_a), "cross_case_method_key": "METHOD_KEY_1"},
                {"path": str(ed_c1_b), "cross_case_method_key": "METHOD_KEY_2"},
                {"path": str(ed_c1_a_rev), "cross_case_method_key": "METHOD_KEY_1"},
                {"path": str(ed_c2_a), "cross_case_method_key": "METHOD_KEY_1"},
            ],
            "comparisons": [{"path": str(cmp_dir)}],
        })
        _, tab_res, _ = _cli(["bench", "tabulate", str(tab_man), "--out", str(tab_out)])
        tab_files = sorted(p.name for p in tab_out.iterdir() if p.is_file())
        for req_file in ("original_method_scores.csv", "capability_diagnostics.csv", "observations_summary.csv", "observation_evidence.csv", "benchmark_summary.md"):
            assert req_file in tab_files, f"missing expected tabulate output {req_file}: {tab_files}"

        tampered = work / "sealed_c1_a_tampered"
        shutil.copytree(ed_c1_a, tampered)
        (tampered / "assessment_basis.md").write_text("TAMPERED!\n", encoding="utf-8")
        rc_ver, _, _ = _cli(["bench", "verify", str(tampered)], check=False)
        assert rc_ver != 0

        return {
            "demo_status": "engineering_loop_verified_on_synthetic_v2_fixtures",
            "protocol": BENCHMARK_PROTOCOL_V2,
            "rubric_version": RUBRIC_VERSION_V2,
            "verification_policy": VERIFICATION_POLICY_V2,
            "counts": tab_res["counts"],
            "tabulate_output_files": tab_files,
            "comparison_conclusion_preserved": tab_res["comparisons"][0]["conclusion"],
            "synthesis_verified": syn_ver["ok"],
            "tampered_verify_rc": rc_ver,
            "output_root": str(work) if out_root is not None else "<temp-cleaned>",
        }
    finally:
        if ctx is not None:
            ctx.cleanup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Layer 3 v2 (`lca-bench-method/2`) synthetic end-to-end demo in an isolated temp dir.")
    parser.add_argument("--out", type=Path, default=None)
    print(json.dumps(run_demo(parser.parse_args().out), ensure_ascii=False, indent=2))
