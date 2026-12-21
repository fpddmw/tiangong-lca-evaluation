# 国际与国家 LCA 评价标准对标口径 (v6)

本工作台内置的五条权威标准路径严格遵守**原始标准版本、公式、分母与阈值**，各体系独立核算、独立呈现，**绝不跨体系换分、绝不合成无公信力的“综合总分”**。完整注册表见 [standards/sources.json](../standards/sources.json)，历史细分指标库保留于 [docs/reference/](./reference/) 供方法学检索。

---

## 一、五条独立标准路径

### 1. 基础标准、国家标准与碳足迹/声明规范（`normative`）
涵盖：
- **ISO**：ISO 14040:2006+Amd 1:2020、ISO 14044:2006+Amd 2:2020、ISO 14067:2018、ISO 14025:2026、ISO 14071:2024、ISO 14072:2024
- **国家标准与国内指引**：GB/T 24040、GB/T 24044、GB/T 24067-2024《温室气体 产品碳足迹 量化要求和指南》、GB/T 43620-2023、生态环境部《产品碳足迹因子数据库建设工作指引 (2025)》
- **温室气体核算与数据格式**：GHG Protocol Product Standard、TIDAS 数据集格式规范

**核查深度诚实原则**：
- 注册表中标注为“仅范围”的受版权保护标准，在未提供本地授权正文引用的情况下，严格锁定为 `depth: "scope_only"`，条款状态严禁标为 `supported`（允许 `scope_checked` / `conditional` / `conflict` / `unknown` / `inapplicable`）。
- 仅当明确附带核准正文定位（`authorized_text_refs`）或属于公开指南（`public_guide`）时，方可按条款原文核查。

### 2. 欧盟 EU PEF / PEFCR / EF（Commission Recommendation (EU) 2021/2279）
- **DNM 数据需求矩阵（`pef-dnm`）**：按企业运营权、数据可得性、过程重要性与层级，判定情形 `1` / `2.1` / `2.2` / `3` 及其 DQR 上限（`1.5` 或 `3.0`）。
- **数据集级与研究级 DQR（`pef-dqr`）**：使用精确有理数（`Fraction`）计算四维（`TeR`, `TiR`, `GeR`, `P`）及分档（`≤1.5` 极佳 / `≤2.0` 很好 / `≤3.0` 良好 / `≤4.0` 一般 / `>4.0` 较差）。研究级 DQR 按附件 I §4.6.5.8 **直接从对应数据集 DQR 派生**（同步生成原卡与条件重算双结果），缺失对应数据集明细或模型未覆盖完整 EF 16 类别时自动标记范围限制；按官方表 23，经外部核验的计算数据（`verified_calculation` 且 `independent_verified: true`）允许取 `P=1`。
- **范围缺口硬联动**：只要该产品（或全企业范围）存在 `omitted`/`missing`/`incomplete` 生命周期缺口，或存在未解前提冲突，研究级 DQR 自动标 `unconditional_eligible: false`，强制附带 `modeled_scope` 范围限制，不得宣称全周期无条件达标。
- **扩展专算**：§6.3 四层热点（`pef-hotspots`，含负信用绝对值处理与使用阶段 >50% 拆分）、§4.6.4 双分母 3% 截断（`cutoff-details`，区分 `process_and_flows ≤ 3%` 与 `process < 3%`）、循环足迹公式 CFF（`cff`）。

### 3. 美国 US EPA 数据质量指标（EPA/600/R-16/096）
- **流级五维 DQI（`epa-dqi`）**：流可靠性（Reliability 1–5）、时间相关性（TiR）、地域相关性（GeR）、技术相关性（TeR）、数据采集方法（Collection）；保留 15 年与 0.8 市场份额的边界复核状态（`boundary_review`）。
- **过程预期流型完整性（`epa-completeness`，表 12）**：基于独立工艺预期流清单按权重计算得分，80 分及未分档区间保留 `boundary_review`。
- **过程评审质量（`epa-review`，表 10）**：按独立第三方评审的**类型数**（而非签字人数）评定 1–5 档。

### 4. 欧盟 JRC ILCD 数据集评级（ILCD Handbook 附录 A 式 3）
- 六维评级（`TeR`, `GR`, `TiR`, `C`, `P`, `M`，`0` 表示不适用），公式：
  $$\mathrm{DQR} = \frac{\sum x_i + 4 \cdot X_w}{i + 4}$$
- **反掩饰约束**：若原件事实核实某维度存在缺失（`missing`），禁止用 `0`（不适用）将其踢出分母，程序自动标前提冲突并给出条件重算。

### 5. ecoinvent v3 谱系矩阵与不确定性（表 10.3–10.5）
- 按可靠性、完整性、时间、地域、技术 5 维（1–5）计算对数正态附加方差与总对数方差（`pedigree` / `pedigree-uncertainty`）。
- 显式区隔**原库已含基础方差**与**谱系附加方差**（防止重复加计），并强制登记 `propagated: true/false`（该方差是否已实际接入全模型矩阵重解）。

---

## 二、事实前提自动对账法则（硬不变量 1）

评审者在 `facts` 中核实并绑定到具体对象（`object`）或数据集行的真实来源类型，会由 `evaluation/standards_eval.py` 自动与五类标准原卡输入对账：

| 核实事实 (`fact_type`) | 触发冲突的典型原卡宣称 | 程序自动动作 |
|---|---|---|
| `allocated_by_runtime` / `allocated_by_output` / `allocated_by_mass` / `allocated_by_economic` / `unmetered_shared` | EPA 宣称 `verified_measure`；PEF 宣称实测精度；ecoinvent `reliability = 1` | 标记 `premise_status = "conflict"`，自动按实情重算条件分数（如 EPA R: 1→2/3，ecoinvent R: 1→2/3） |
| `unverified_measure` / `unverified_calculation` | 宣称已核验实测/外部核验 | 标记前提冲突并给出条件重算 |
| `engineering_estimate` / `industry_proxy` / `literature_default` / `secondary_database` | 宣称企业特定一手数据 / 同地域同工艺 | 标记前提冲突并在 PEF/EPA/ecoinvent 下条件降档重算 |
| `missing` / `unknown` | 宣称实测或用 ILCD `0` 掩饰 | 缺失事实优先于其他降级事实，强制触发前提冲突与最保守条件重算 |

---

## 三、产品 × 用途裁决等级定义（硬不变量 2）

| 等级 | 含义 | 硬性门控条件 |
|---|---|---|
| **`L1` 可用** | 满足该冻结用途的完整技术与质量要求 | 必须**同时无**：`S3` 缺陷、缺工序/漏流/冲突发现、标准前提或规范冲突、复算失败/排除/未交付模型、声明或引用冲突、跨零比较区间/未定情景/可达翻转点 |
| **`L2` 有条件可用** | 在明确限定的边界、假设或精度条件下可用 | 必须给出非空成立条件（`conditions`） |
| **`L3` 待补强** | 存在实质缺口，补齐特定证据或建模前不宜直接用于该用途 | 应明确指出改进所需补证（`upgrade_condition`） |
| **`L4` 已证实缺陷/反驳** | 冻结原命题已被可复现反例、物理违背或实证矛盾推翻 | 必须给出非空反例/反证（`counterexample`）；可在 `scoped_alternative` 单列较窄假设下的非 `L1` 结论 |
| **`U` 信息不足** | 关键凭证缺失或不可辨识，当前无法证实亦无法证伪 | 须写明缺失定位与补证条件 |
| **`undelivered` 未交付** | 该产品在交付包中缺失对应模型 | 保留在交付分母中显式展示 |
