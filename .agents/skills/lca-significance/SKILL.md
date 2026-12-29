---
name: lca-significance
description: 方面 Ⅰ（I_significance · 重要性与关键议题）专业核查清单。依据 EU PEF §6.3、ISO 14040/14044、GB/T 24040/24044 与 GHG Protocol 第 6–7 章，识别重要影响类别、生命周期阶段、核心过程与基本流，核查正负抵消与跨产品差额主因。
---

# 方面 Ⅰ：重要性与关键议题核查清单 (`aspects.I_significance`)

本清单直接对应 `evaluation.json`（`lca-eval/7`）中的 `aspects.I_significance`、标准组 `PEF`（§6.3）/ `ISO40` / `ISO` / `GB` / `GHG`（Ch.6–7），用于确保重要贡献识别、正负抵消揭示与研究目的范围界定客观无偏。

## 核查重点

> 本清单仅作查漏参考，先回答下方核心科学问题，不要求逐条打勾。

主要负荷来自哪里？总量的主要来源和两种产品差异的主要来源可能不同；哪些主热点在宽幅扰动下仍保持稳健？

1. **研究目的、功能单位与指标范围对齐（ISO 14040/14044、GB/T 24040/24044、GHG Ch.6–7）**：
   - 核对 `intake.json` 声明的功能单位/声明单位、系统边界（`boundary`）与影响指标集（如单碳足迹 `GWP100` 与多指标 `EF3.1-25`）是否与待评模型实际输出轴（`baseline.json`）及报告声明一致。当 `intake.indicators` 仅为单碳足迹（如 `["GWP100"]`）而底层求解引擎顺带联算留存了其余非气候轴（如 EF 3.1 24 轴）时，仅核查目标碳指标（`GWP100`）的贡献、正负抵消与热点，**不对引擎附带留盘的非气候轴强求热点完整度或作缺陷扣分**（除非报告自身对非气候指标作出越界定量声明）。
2. **原生矩阵独立复算与正负抵消核查**：
   - 核对 `baseline.json` 中各类别的净值（`net`）、正贡献（`positive`）、负信用绝对值（`negative_magnitude`）及抵消度（`cancellation`）；存在大额回收/替代负项或生物源负排放时，绝不能仅按带符号净值做热点占比排序。
3. **EU PEF 附件 I §6.3 四层热点（适用于多指标 EF 范围）**：
   - 核查归一化与加权口径（版本、单位、权重之和为 1），按影响类别（`≥80%` 且不少于 3 类）→ 生命周期阶段（`>80%`，使用阶段 `>50%` 时拆分重算）→ 过程（`>80%` 绝对贡献，使用阶段 `<50%` 合并、`≥50%` 拆分）→ 基本流（`≥80%` 绝对值）四层识别，保留边界并列项，结果写入 `standards.pef.hotspots`（自动归属 `I_significance`）。
4. **跨产品/跨方案差额主因与遗漏项重要性筛查**：
   - 分解左右差额主导过程或参数前，先校验功能单位、基准流、系统边界与方法版本完全对齐；尽量估计未建工序或截断流的影响。只掌握已建小计时限定分母，不能外推到完整生命周期。
5. **结构化写入 `aspects.I_significance.findings`**：
   - 每条发现绑定 `standard_refs`、`severity`（`S0`–`S3`/`SU`）、`impact_share_est`（`0.0–1.0`）、`root_cause`（`foreground_evidence_gap` / `foreground_modeling_error` / `background_db_gap` / `unspecified`，零豁免）与可执行的 `remediation_action`。

## 对应纯算子 (`bin/lca-eval calc`)
- `solve`：独立技术矩阵重解（$Mx=f,\; g=Bx,\; h=Cg$）
- `contribution`：直接贡献、正负抵消与热点排序
- `pef-hotspots`：EU PEF §6.3 四层热点识别（含绝对值与使用阶段拆分）
- `difference`：跨产品/跨方案差额主因分解
