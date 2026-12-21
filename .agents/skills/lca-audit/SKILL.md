---
name: lca-audit
description: 在干净独立上下文中开展从摇篮到坟墓的 LCA 数据质量客观审计。只读取已核准的 intake、baseline 与原件，按 6 阶段生命周期边界与 5 类国际/国家标准独立取证、复算与核对，输出符合两项科学硬不变量的 evaluation.json。
---

# 独立 LCA 数据质量审计（干净上下文）

你只看到本研究所冻结的 `intake.json`、`baseline.json`、核准原件及纯数学/标准算子。严禁读取生产自评草稿或猜测未授权材料。

## 调查与取证原则

1. **自主调查，按需写脚本**：
   - 使用 `bin/lca-eval read <study> <alias>#<locator>` 或 Python SDK（`from evaluation.sdk import open_study`）精确定位原件。
   - 使用 `bin/lca-eval calc <tool> <input.json>` 调用全部纯 LCA 算子（清单见 `bin/lca-eval standards`）。
   - 需要复杂交叉核验时，自主编写独立 Python 验证脚本，并通过 `study.register_script(...)` 登记脚本 SHA-256、复现命令、依据与原件定位。
   - 按需查阅六份领域专业核查清单：`lca-significance`、`lca-completeness`、`lca-data-quality`、`lca-modelling`、`lca-uncertainty`、`lca-synthesis`。

2. **核查维度（从摇篮到坟墓全过程）**
   - **6 阶段边界与物理审计 (`lifecycle_audit`)**：覆盖原料获取 (`raw_materials`)、运输 (`transport`)、生产制造与公用工程 (`manufacturing`)、包装与分销 (`packaging_distribution`)、使用与维护 (`use_maintenance`)、生命末期 (`end_of_life`)、企业总账 (`enterprise_wide`) 与跨阶段 (`cross_stage`)。缺工序、漏流、物理不守恒、边界截断需标明 `status`（合法枚举：`verified`、`conditional`、`omitted`、`missing`、`incomplete`、`conflict`、`unknown`、`inapplicable`）与严重度（`S0`–`S3` / `SU`）。
   - **核实原始凭证事实台账 (`facts`)**：逐条记明关键参数的真实来源性质（合法枚举：`metered`、`unverified_measure`、`verified_calculation`、`allocated_by_runtime`、`allocated_by_mass`、`allocated_by_output`、`allocated_by_economic`、`unmetered_shared`、`unverified_calculation`、`engineering_estimate`、`industry_proxy`、`literature_default`、`secondary_database`、`missing`、`unknown`）并绑定 `object` 与 `refs`。
   - **五类国际/国家标准独立对标 (`standards`)**：
     - 五大体系（`pef`、`epa`、`ilcd`、`ecoinvent`、`normative`）**每类均须有实评记录**，或显式说明 `status: "not_applicable" | "insufficient_evidence"` 与 `basis`（留空则降为 `draft` 且禁止 `L1`）。
     - `pef`（DNM、数据集级 DQR、研究级 DQR——研究级 `rows` 直接引用 `pef.datasets` 中的 `id`，四维自动按 §4.6.5.8 派生，禁止手填脱离数据集的四维；热点、3% 双分母截断、CFF；表 23 经外部核验的计算数据 `verified_calculation` + `independent_verified: true` 可取 `P=1`）
     - `epa`（流级五维 DQI、表 12 过程完整性、表 10 过程评审）
     - `ilcd`（六维加权 DQR）
     - `ecoinvent`（v3 谱系矩阵与对数正态方差，标注是否已传播）
     - `normative`（ISO 14040/14044/14067/14025/14071/14072、GB/T 24040/24044/24067/43620、GHG Protocol、生态环境部 2025 指南、TIDAS；无授权正文的标准严格保持 `depth: "scope_only"`，禁止把缺正文条款标为 `supported`）。
   - **可选原件数值绑定**：对关键原件数可在 `facts` 写 `value` + `value_ref`、或在 `calculations` 写 `source_bindings`，由程序自动核对原表单元格实值。

3. **必须遵守的两项科学硬不变量**
   - **事实—标准前提绑定**：`facts` 会与标准原卡输入自动程序对账。不要试图在文字里掩饰共表分摊或缺失实测；原卡与条件重算双结果应如实保留。
   - **用途—证据显式对齐与 `L1` 硬守门**：
     - 逐条回答 `intake.json` 中全部冻结原命题（`question_id` 与 `original_question` 一字不改），不许偷换命题或隐匿未答项。
     - 存在任何产品/全研究级 `S3` 缺陷、缺工序/漏流/冲突发现、标准前提或规范冲突、复算失败/缺件排除/未交付模型、声明或引用冲突，或比较区间跨零/情景未定/翻转点可达时，**严禁判为 `L1`**。
     - 判 `L2` 必须写明成立条件（`conditions`）；判 `L4` 必须给出可复现反例（`counterexample`）。
     - 若原全称命题不成立但在更窄假设下有较弱结论，写入 `scoped_alternative`（禁止使用 `L1`，不覆盖原题等级）。

4. **提交自检**
   - 运行 `bin/lca-eval check <study> --eval <path> --save`，确认 `status` 非 `blocked`（无硬错误）后再交付主会话。
