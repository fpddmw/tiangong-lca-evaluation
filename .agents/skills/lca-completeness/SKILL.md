---
name: lca-completeness
description: 方面 Ⅱ（II_completeness · 系统边界、完整性与物理守恒）专业核查清单。严格对照已声明 boundary 与 indicators，依据 EU PEF §4.6.3–4.6.4、US EPA 表 12、ISO 14044/14067、GB/T 24044/24067-2024、ILCD 与生态环境部 2025 指引核查工序与流完整性、物理守恒及 3% 双分母截断。
---

# 方面 Ⅱ：系统边界、完整性与物理守恒核查清单 (`aspects.II_completeness`)

本清单直接对应 `evaluation.json`（`lca-eval/7`）中的 `aspects.II_completeness`、标准组 `PEF`（§4.6.3–4.6.4）/ `EPA`（表 12）/ `ISO` / `CFP` / `GB` / `GBCFP` / `ILCD` / `GHG` / `CN`。核查须严格尊重 `intake.json` 中声明的 `boundary`（如 `cradle-to-gate` 与 `cradle-to-grave`）和 `indicators`（如单碳足迹 `GWP100` 与多指标 `EF3.1-25`），既不越界苛求边界外阶段，也绝不放过边界内缺项。在单碳足迹（如 `["GWP100"]`）范围下，若底层引擎随盘联算输出了 EF 3.1 其余 24 项非气候轴，**非气候轴与非气候专属背景流/表征因子不属于完整性要求，绝不以非气候 `no_factor` 零轴、水稀缺/毒性缺流或非气候背景缺口判作完整性缺陷或扣分**；物理守恒核查聚焦与碳排放、主物料、能耗及核心工序直接相关的质量/能量/关键元素平衡。

## 核查重点

> 本清单仅作查漏参考，先回答下方核心科学问题，不要求逐条打勾。

对照实际工艺看缺了什么，估计缺项会改变哪些结论，哪些认识仍可用？

1. **声明边界内的阶段与工序覆盖**：
   - 在声明的 `boundary` 范围内，对照实际工艺核查原料获取（`raw_materials`）、上游与厂际运输（`transport`）、生产制造与公用工程（`manufacturing`）、包装与分销（`packaging_distribution`）、使用与维护（`use_maintenance`）、生命末期（`end_of_life`）的工序、辅料、三废处置与能源流完整性；若声明为 `cradle-to-gate`，须核查是否如实披露排除下游阶段的适用限制（ISO 14067 / GB/T 24067-2024 部分碳足迹要求）。
   - 发现缺工序、缺关键基本流/中间流、缺件排除模型或未交付产品时，写入 `aspects.II_completeness.findings`，标明 `stage`、`status`（`omitted`/`missing`/`incomplete`/`conflict`）、`severity`（核心工序缺失为 `S3`）、`impact_share_est`、`root_cause`（`background_db_gap` 不得豁免完整性缺陷）与 `remediation_action`。
2. **物理守恒硬检（质量 / 元素 / 能量 / 水量）**：
   - 对核心单元与全厂分别核查质量平衡、碳/关键元素守恒、能量平衡、水量与废料/良率收率；使用 `balance` 算子计算残差区间，当 `zero_possible: false`（区间不含零）时，如实记录物理不闭合冲突。自写脚本核查质量或水量平衡时，须先按 `prepared.json` 或流属性链核清每条交换的参考单位（如 EF 3.1 液态水常以 `m³` 计量、燃气以 `m³`/`MJ` 计量），严禁仅按 `unit == "kg"` 过滤求和而漏算 `m³` 液态水，或未换算直接将体积流当 `kg` 相加。
3. **技术系统图连接、截断端口与声明对账**：
   - 核对 `baseline.json` 中的截断端口（`cutoffs`）、根截断、不可达过程、连接冲突、循环回路及声明调整项；原生矩阵未闭环或求解失败差额不得伪装为合法 3% 截断。
4. **EU PEF §4.6.3–4.6.4 双分母 3% 截断与 US EPA 表 12 过程完整性**：
   - 严格区分 `process_and_flows`（累计 `≤3%`）与单过程 `process`（严格 `<3%`），确保分子与分母同单位、同全系统基准，结果写入 `standards.pef.cutoffs`（自动归属 `II_completeness`）。
   - 对核心单元过程执行 US EPA 表 12 预期流型完整性评估，结果写入 `standards.epa.processes`（自动归属 `II_completeness`）；若存在已核实缺流（`fact_type: "missing"`），不得宣称 100% 评估完成。

## 对应纯算子 (`bin/lca-eval calc`)
- `completeness`：预期工序覆盖率
- `balance`：质量/元素/能量/水量守恒残差区间
- `graph-check`：技术系统连接与可达性检查
- `omission-impact`：遗漏项影响占比上下界
- `cutoff-details`：PEF 3% 双分母截断核查（含分项明细与单位校验）
- `epa-completeness`：US EPA 表 12 过程预期流型完整性
