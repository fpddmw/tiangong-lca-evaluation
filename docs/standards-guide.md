# 国际与国家 LCA 评价标准对标口径 (v7)

本工作台（v7）以**六大评价方面（Ⅰ–Ⅵ）**为科学骨架，直接映射**五条权威国际/国家标准路径**，严格遵守原始标准版本、公式、分母与阈值，各体系独立核算、独立呈现，**绝不跨体系换分、绝不合成无公信力的“综合总分”**，并彻底废除旧版自创的 `L1–L4` / `V1–V4` 评级标签。完整标准注册表见 [standards/sources.json](../standards/sources.json)，历史 v1 方法规范归档留存于 [docs/reference/](./reference/) 供学术检索。

---

## 一、六大评价方面（Ⅰ–Ⅵ）与权威标准映射矩阵

| 评价方面 | `aspect_id` | 映射标准代码与核心条款 | 核心审计聚焦 |
|---|---|---|---|
| **方面 Ⅰ · 重要性与关键议题** | `I_significance` | `PEF` (§6.3 四层热点)、`ISO40`、`ISO`、`GB`、`GHG` (Ch.6–7) | 功能单位/边界/指标集一致性、正负抵消、四层热点、跨产品差额主因 |
| **方面 Ⅱ · 系统边界、完整性与物理守恒** | `II_completeness` | `PEF` (§4.6.3–4.6.4 3% 截断)、`EPA` (表 12)、`ISO`、`CFP`、`GB`、`GBCFP`、`ILCD`、`GHG`、`CN` | 声明 `boundary` 内工序与流完整覆盖、质量/元素/能量/水量守恒、图拓扑与截断端口 |
| **方面 Ⅲ · 数据质量、代表性与可辨识性** | `III_data_quality` | `PEF` (DNM/表 20–25 DQR)、`EPA` (流级五维/表 10)、`ILCD` (六维 DQR)、`CN` (附件 8)、`FORMAT` (GB/T 43620 / ISO 14048) | 原件核实事实与 `evidence_level_claimed` (`E1–E5`) 对照、五类独立 DQR/DQI 与前提对账、参数可辨识区间 |
| **方面 Ⅳ · 前景过程结构、多功能性与分配** | `IV_modelling` | `ISO` / `GB` 分配层级、`PEF` (§4.4–4.5 / CFF)、`ILCD`、`GHG` (Ch.9)、`CN` (附件 9)、`TIDAS` | 共表拆分与真联产区分、分配层级合规性、替代信用依据、CFF 参数、TIDAS 结构与互引 |
| **方面 Ⅴ · 不确定性、敏感性与结论稳健性** | `V_uncertainty` | `ECO` (ecoinvent v3 §10.1–2 表 10.3–10.5)、`ISO`、`GB`、`EPD` (ISO/TS 14074)、`GHG` (Ch.10) | 谱系方差叠加与传播标志（`propagated`）、共享参数配对抽样、多情景/翻转点/LP 稳健性、全局敏感性 |
| **方面 Ⅵ · 企业多产品一致性、组织总账与外部参照** | `VI_enterprise_consistency` | `REVIEW` (ISO 14071/14072)、`EPD` (ISO 14025/14027)、`GHG` (Ch.11–13)、`CN` (附件 1–7) | 企业组织总账封闭、共享过程版本一致、电力/绿电权益/温室气体分项对账、七项外部可比性门控与独立评审 |

---

## 二、五条独立权威标准路径

### 1. 基础标准、国家标准与碳足迹/声明规范（`normative`）
涵盖 11 个已注册规范代码：
- **ISO 基础与专门标准**：`ISO40`（ISO 14040:2006+Amd 1:2020）、`ISO`（ISO 14044:2006+Amd 2:2020）、`CFP`（ISO 14067:2018）、`EPD`（ISO 14025:2026 · ISO/TS 14027:2017 · ISO/TS 14074:2022）、`REVIEW`（ISO 14071:2024 · ISO 14072:2024）
- **国家标准与国内指引**：`GB`（GB/T 24040-2008 · GB/T 24044-2008）、`GBCFP`（GB/T 24067-2024）、`FORMAT`（GB/T 43620-2023 · ISO/TS 14048:2002）、`CN`（生态环境部《产品碳足迹因子数据库建设工作指引 (2025)》）
- **温室气体核算与数据格式**：`GHG`（GHG Protocol Product Standard 2011）、`TIDAS`（天工数据结构规范）

**核查深度诚实原则**：
- 注册表中标注为“仅范围”的受版权保护标准，在未提供本地授权正文定位（`authorized_text_refs`）的情况下，严格锁定为 `depth: "scope_only"`，条款状态严禁标为 `supported`（程序自动将 `supported` 降级为 `scope_checked`，其余允许 `conditional` / `conflict` / `unknown` / `inapplicable`）。
- 仅当明确附带核准正文定位或属于公开指南（`public_guide`，如 `GHG`、`CN`）时，方可按条款原文核查；每条规范条款均显式或自动映射至对应的 `aspect_id`（Ⅰ–Ⅵ）。

### 2. 欧盟 EU PEF / PEFCR / EF（Commission Recommendation (EU) 2021/2279）
- **单碳足迹（`GWP100`）vs 多指标（`EF3.1-25`）范围自适应**：当 `intake.indicators` 仅包含单碳足迹指标（如 `["GWP100"]`）且未提交 `standards.pef` 时，系统自动将 `pef` 覆盖状态设为 `not_applicable`；若在单碳或不足 EF 16 类的模型上显式评定研究级 DQR，程序自动挂载 EF 类别范围限制（`scope_caveats`）并置 `unconditional_eligible: false`。
- **DNM 数据需求矩阵（`pef-dnm` → 方面 Ⅲ）**：按企业运营权、数据可得性、过程重要性与层级，判定情形 `1` / `2.1` / `2.2` / `3` 及其 DQR 上限（`1.5` 或 `3.0`）。
- **数据集级与研究级 DQR（`pef-dqr` → 方面 Ⅲ）**：采用精确有理数（`Fraction`）计算四维（`TeR`, `TiR`, `GeR`, `P`）及分档（`≤1.5` 极佳 / `≤2.0` 很好 / `≤3.0` 良好 / `≤4.0` 一般 / `>4.0` 较差）。研究级 DQR 按 §4.6.5.8 **强制由底层 `pef.datasets` 派生**（同步输出原卡与条件重算双结果），并拦截超 10% 非 EF 代理（§4.6.5.5）或漏列同产品数据集的局部挑拣；按表 23，经外部核验的计算数据（`verified_calculation` + `independent_verified: true`）允许取 `P=1`。
- **范围缺口硬联动**：只要该产品（或全企业范围）存在 `omitted`/`missing`/`incomplete` 缺口或未解前提冲突，研究级 DQR 自动标 `unconditional_eligible: false`。
- **跨方面扩展专算**：§6.3 四层热点（`pef-hotspots` → 方面 Ⅰ）、§4.6.4 双分母 3% 截断（`cutoff-details` → 方面 Ⅱ，严格区分 `process_and_flows ≤ 3%` 与 `process < 3%`）、§4.4.8 循环足迹公式 CFF（`cff` → 方面 Ⅳ）。

### 3. 美国 US EPA 数据质量指标（EPA/600/R-16/096）
- **流级五维 DQI（`epa-dqi` → 方面 Ⅲ）**：流可靠性（Reliability 1–5，计算与模型严禁评 1 分）、时间相关性（TiR）、地域相关性（GeR）、技术相关性（TeR）、数据采集方法（Collection）；保留 15 年与 0.8 市场份额的 `boundary_review`。
- **过程预期流型完整性（`epa-completeness`，表 12 → 方面 Ⅱ）**：按适用流型重归一权重计分，保留 `(79, 80]` 与 `(59, 60)` 的 `boundary_review`。
- **过程评审质量（`epa-review`，表 10 → 方面 Ⅲ）**：按独立第三方评审的**专家类型数**评定 1–5 档。

### 4. 欧盟 JRC ILCD 数据集评级（ILCD Handbook 附录 A 式 3 → 方面 Ⅲ）
- 六维评级（`TeR`, `GR`, `TiR`, `C`, `P`, `M`，`0` 表示有据不适用）：
  $$\mathrm{DQR} = \frac{\sum x_i + 4 \cdot X_w}{i + 4}$$
- **反掩饰约束**：若原件事实核实存在缺失（`missing`）或活跃限制，严禁用 `0`（不适用）将其踢出分母，程序自动标前提冲突并给出条件重算。

### 5. ecoinvent v3 谱系矩阵与不确定性（§10.1–2 表 10.3–10.5 → 方面 Ⅴ）
- 按可靠性、完整性、时间、地域、技术 5 维（1–5）计算对数正态附加方差与总对数方差（`pedigree` / `pedigree-uncertainty`）；严禁对 `reference_product` 叠加谱系或对 `already_included` 维度双计；遵循表 10.4 脚注 6（`verified_calculation` + `independent_verified: true` 可评可靠性 1 分）。
- 强制登记 `propagated: true/false`（该方差是否已接入全模型不确定性传播）；未传播项自动进入 `remediation_backlog.json`。

---

## 三、事实前提自动对账法则（硬不变量 1）与非豁免根因路由

评审者在 `facts` 中核实并绑定到具体对象（`object` / `applies_to`）的真实来源类型（以及生产侧宣称证据层级 `evidence_level_claimed` `E1–E5`），由 `evaluation/standards_eval.py` 自动与标准原卡输入对账：

| 核实事实 (`fact_type`) | 触发冲突的典型原卡宣称 | 程序自动动作 |
|---|---|---|
| `allocated_by_runtime` / `allocated_by_output` / `allocated_by_mass` / `allocated_by_economic` / `unmetered_shared` | EPA 宣称 `verified_measure`；PEF 宣称外部核验精度 `P=1`；ecoinvent `reliability = 1`；宣称 `evidence_level_claimed: "E1"` | 标记 `premise_status = "conflict"`，自动按实情重算条件分数（如 EPA R: 1→2/3，ecoinvent R: 1→2/3） |
| `unverified_measure` / `unverified_calculation` | 宣称已核验实测 / 外部核验 / 第三方评审 | 标记前提冲突并给出条件重算 |
| `engineering_estimate` / `industry_proxy` / `literature_default` / `secondary_database` | 宣称企业专属一手数据 / 技术四项全匹配 / 同地域 | 标记前提冲突并在 PEF / EPA / ILCD / ecoinvent 下条件降档重算 |
| `missing` / `unknown` | 宣称实测、100% 完整评估或用 ILCD `0` 掩饰 | 缺失事实优先触发前提冲突与最保守条件重算，并按 `S3` 纳入整改清单 |

**非豁免 `root_cause` 路由铁律**：
- 合法根因枚举：`foreground_evidence_gap`（前景证据缺口）、`foreground_modeling_error`（前景建模/计算错误）、`background_db_gap`（背景数据库缺口）、`unspecified`。
- **`background_db_gap` 永不豁免**：无论缺陷根因为前景还是背景库，均须按同一权威标准如实计入前提冲突、标准条件降档、`remediation_backlog.json` 与 `declared_claims` 阻断项。

---

## 四、生产自声明主张客观核验状态定义（硬不变量 2）

v7 不再设置自创 `L1–L4` / `V1–V4` 总分级；对生产方在报告或交付计划中显式提出的主张（`declared_claims`），按客观证据与六方面标准结果核验为以下七类客观状态之一：

| 状态 (`status`) | 含义 | 硬性门控规则 |
|---|---|---|
| **`met`** | 原主张在声明范围内得到充分客观证据与标准支持 | 必须**同时满足全部正向与负向门槛**：有已核实 `facts` 与关联方面 `verified` 发现；**无**覆盖产品未交付/失败/排除/声明或引用冲突；**无**企业级或关联方面 `S3` 缺陷及未解缺口/冲突；**无**前提冲突、规范冲突、计算冲突或 PEF 范围限制；比较主张须有[同范围复算](workbench.md)支持原文的大小关系，并排除同范围跨零、翻转和平局；映射标准不得全为 `scope_only`；**对 `background_db_gap` 零豁免** |
| **`conditional`** | 仅在显式限定的边界、参数阈值或分摊前提下成立 | 必须提供非空 `conditions` 写明成立条件，并建议填写 `upgrade_condition` |
| **`not_met`** | 未达到原主张所需证据深度或权威标准要求 | 自动收录进 `remediation_backlog.json`（`S3`），须给出明确 `summary` 与改进路径 |
| **`refuted`** | 原主张被可复现反例、物理守恒违背或实证矛盾直接推翻 | 必须提供非空可复现 `counterexample`，自动收录进 `remediation_backlog.json`（`S3`） |
| **`unknown`** | 关键原始凭证缺失或参数不可辨识，当前既不能证实亦不能证伪 | 须写明缺失定位与补证条件 |
| **`scope_only`** | 关联标准均缺授权正文，仅完成了公开范围核查 | 禁止越权标为 `met`；待补齐授权标准原文或实质量化标准后再升级 |
| **`undelivered`** | 覆盖产品均未交付对应计算模型 | 仅当覆盖产品全部位于 `baseline.products.undelivered` 时允许使用（复算失败模型不得标为 `undelivered`） |
