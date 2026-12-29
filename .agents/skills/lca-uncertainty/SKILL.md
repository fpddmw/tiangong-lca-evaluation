---
name: lca-uncertainty
description: 方面 Ⅴ（V_uncertainty · 不确定性、敏感性与结论稳健性）专业核查清单。依据 ecoinvent v3 谱系矩阵（§10.1–2 表 10.3–10.5，显式 propagated 标志）、ISO 14044/ISO/TS 14074 比较稳健性与 GHG 第 10 章，评估方差传播、配对抽样、多情景与翻转点，严格守卫 declared_claims 客观状态。
---

# 方面 Ⅴ：不确定性、敏感性与结论稳健性核查清单 (`aspects.V_uncertainty`)

本清单直接对应 `evaluation.json`（`lca-eval/7`）中的 `aspects.V_uncertainty`、标准组 `ECO`（ecoinvent v3 Pedigree §10.1–10.2 表 10.3–10.5）/ `ISO`（ISO 14044）/ `GB`（GB/T 24044）/ `EPD`（ISO/TS 14074 结果解释与比较稳健性）/ `GHG`（Ch.10）。

## 核查重点

> 本清单仅作查漏参考，先回答下方核心科学问题，不要求逐条打勾。

哪些假设改变会翻转判断，哪些核心认识在宽幅不确定性下仍然稳健可靠？选择能区分这些情况的检验。

1. **ecoinvent v3 谱系矩阵与方差传播状态（`standards.ecoinvent.exchanges`）**：
   - 按表 10.3–10.5 区分**基础方差**与**五维谱系附加方差**（可靠性、完整性、时间、地域、技术），拦截对 `reference_product` 叠加谱系及 `already_included` 重复双计；注意表 10.4 脚注 6（基于实测输入的外部核验计算 `verified_calculation + independent_verified: true` 可评可靠性 1 分，共表分摊/未核实计算不得评 1 分）。
   - **强制显式标注 `propagated: true | false`**：若谱系方差仅停留在表格而未接入全模型矩阵重解（`propagated: false`），系统自动将其纳入 `remediation_backlog.json` 并限制方面 Ⅴ 及相关主张状态。
2. **共享参数配对传播、抽样结构核验与多维度不确定性区分**：
   - 采用抽样比较两个产品或方案时，共享的电网因子、共用公用工程参数或背景库系数必须**配对同步抽样**（`monte-carlo` / `simulate`），严禁独立抽样掩盖相关性或制造虚假显著性。
   - **严禁仅凭生产方提交的 MC 汇总表认可稳健性**：独立审计须核查四类高频抽样结构缺陷：① 单因素派生情景是否因更换过程 UUID 破坏了基线配对，或静默改写了未变交换的原 `RSD95`（纯增正排放投入却算出接近 50% 增排概率即为典型断裂信号）；② 技术矩阵中 1∶1 实物阶段交接边（无显式损耗率）是否被当作独立随机变量扰动，导致过程切分粒度操控排序概率；③ 过程内部全部交换是否共用单一 `RSD95`（缺乏逐交换独立取证）；④ 主导两方案绝对差额的关键前景实物量（如 BOM 用量、能耗、寿命）是否被锁死未进入抽样，同时将微小差额换算为现场可核实的物理临界量。
   - **区分交付可见性与科学缺失**：核查 `intake.deferred` 确认生产方 MC 回执或 `gate` 过程是被准入规则隔离还是确实未交付，不得把路径隔离误记为生产未交付。
   - 明确区分参数随机波动与模型结构/分配/背景库选择不确定性：蒙特卡洛仅刻画已建模参数分布，分配方案、边界取舍与背景库版本差异应另行检验，可按问题选择情景、翻转点、联合约束或其他可靠方法。
3. **比较型与稳健性 `declared_claims` 客观状态守门（硬不变量 2）**：
   - **禁止判 `met`**：凡比较型生产自声明主张（`kind: "compare"` 或含 `direction`），若缺少支持原话方向、同范围同单位且覆盖全部待比产品的定量稳健性复算（`bounds`/`scenarios`/`flip`/`simulate`/`monte-carlo`），或同范围联合可行域（`HE`/`H`）跨零/不可行/无界、多情景为 `unresolved`/`equivalent`/跨零、翻转点分析检出物理可达翻转点（`attainable: true`）、或配对模拟存在方向翻转/零点平局/容差等价，**程序硬性阻断 `status: "met"`**（且 `background_db_gap` 不构成任何豁免）。
   - **判 `refuted`**：当可构造满足全部已核实物理约束的具体反例使声明方向反转或矛盾时，判为 `refuted` 并填写可复现的 `counterexample`。
   - **判 `conditional`**：若原主张仅在显式限定的边界、分摊口径或参数阈值区间内成立，判为 `conditional` 并写明非空 `conditions` 及 `upgrade_condition`。
   - **判 `not_met` / `unknown`**：当缺乏关键稳健性证据或未满足标准比较前提时如实判为 `not_met` 或 `unknown`，并在 `aspects.V_uncertainty.findings` 记录 `root_cause` 与 `remediation_action`。
4. **全局与局部敏感性筛选**：
   - 使用 `morris` 与 `sensitivity` 识别主导不确定性来源，将高敏感参数直接回链至 `remediation_backlog.json` 作为下一版本优先补测对象。

## 对应纯算子 (`bin/lca-eval calc`)
- `pedigree-uncertainty`：ecoinvent v3 交换流对数正态完整参数（基础+谱系）
- `monte-carlo`：技术矩阵级配对蒙特卡洛传播（`Mx=f` 重解）
- `simulate`：显式参数公式配对模拟传播（非矩阵）
- `scenarios`：多情景差值区间与方向稳健性
- `flip`：结论翻转点求解
- `morris` / `sensitivity`：Morris 全局筛选与局部/一阶/总效敏感性分析
- `bounds`：联合物理约束可行域（LP）
