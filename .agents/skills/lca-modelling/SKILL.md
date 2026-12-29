---
name: lca-modelling
description: 方面 Ⅳ（IV_modelling · 前景过程结构、多功能性与分配）专业核查清单。依据 ISO 14044/GB/T 24044 分配层级、EU PEF §4.4–4.5/CFF、ILCD、GHG 第 9 章、生态环境部 2025 指引附件 9 与 TIDAS 核查前景建模结构、共表拆分、替代信用与循环足迹公式。
---

# 方面 Ⅳ：前景过程结构、多功能性与分配核查清单 (`aspects.IV_modelling`)

本清单直接对应 `evaluation.json`（`lca-eval/7`）中的 `aspects.IV_modelling`、标准组 `ISO`（ISO 14044 分配层级）/ `PEF`（§4.4–4.5 / CFF）/ `ILCD` / `GB`（GB/T 24044）/ `GHG`（Ch.9）/ `CN`（2025 指引附件 9 八大模块与唯一标识互引）/ `TIDAS`。

## 核查重点

> 本清单仅作查漏参考，先回答下方核心科学问题，不要求逐条打勾。

模型保留了哪些重要的物理关系？换一种合理简化或分摊后，核心结论是否改变？

1. **区分真联产与共用仪表/公用工程**：
   - 共用电表、锅炉、空压机或厂务公用系统不属于物理/化学不可分的真联产；应优先核查支路分表计量、物理细分与联合物理约束可辨识区间（`bounds`），严禁将粗略机时/产量分摊直接视作一手实测。
2. **ISO 14044 / GB/T 24044 / EU PEF §4.5 / ILCD / GHG Ch.9 多功能性分配层级**：
   - 对真联产与循环过程依次核验：**① 细分（Subdivision）→ ② 系统扩展/替代（System Expansion / Substitution）→ ③ 物理因果关系分配（质量/能量/化学计量等）→ ④ 经济价值或其他合理关系分配**。
   - 核查跳过高优先级路径（如可细分却直接按产值分配）是否具备原件依据，可用 `allocation` 等方法量化不同合理分摊口径下的结果变动区间。
3. **系统扩展与替代信用**：
   - 替代对象的功能等价性、替代比例、边际/平均背景系统及避免排放边界必须有原件与方法学依据；缺依据或双重计入的负信用须在 `aspects.IV_modelling.findings` 中单列警示并标明 `impact_share_est` 与 `remediation_action`。
4. **生命末期与 EU PEF §4.4.8 循环足迹公式（CFF）**：
   - 核查材料项（`A`、`R1`、`R2`、`Qs/Qp`）、能量回收项（`B`、`R3`、`LHV`、热电效率）与处置项（`1-R2-R3`）参数来源及取值范围（`0.2 ≤ A ≤ 0.8`、`R2 + R3 ≤ 1`），结果写入 `standards.pef.cff`（自动归属 `IV_modelling`）。
5. **前景过程结构与 TIDAS / 生态环境部附件 9 互引一致性**：
   - 结合 `baseline.json` 核验过程端口、基准流方向、单位换算、UUID@version 引用完整性与八大模块规范化结构；结构性错误标注 `root_cause: "foreground_modeling_error"` 并给出明确整改动作。

## 对应纯算子 (`bin/lca-eval calc`)
- `multifunctionality`：ISO/PEF 多功能性层级核查
- `allocation`：共用设施/共表多方案分摊敏感性
- `substitution`：系统扩展替代信用核算
- `cff`：EU PEF 循环足迹公式核算
- `bounds`：共表/共享池联合物理约束可行域（LP）
