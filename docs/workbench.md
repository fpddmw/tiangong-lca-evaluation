# LCA 数据质量评测与方法科学基准工作台指南（Layer 2 v7.2 / Layer 3 v9）

**接手必读**　先读[方法学总纲与设计决策记录](methodology.md)，再按本手册操作。涉及开放委托、必答主张和对照范围时，先核对[要求的来源](methodology.md#boundary)与[现有协议的限制](methodology.md#gaps)。盲评者仅接收角色获准材料。

[第一性原理](../AGENTS.md#principles)与[用语](../GLOSSARY.md)说明研究目的。先自主读原件和模型，按问题选工具。下表是 L1 入口，六方面和标准在整理结果时用来查漏。无需运行全部工具。

| 想弄清什么 | 可选方法 |
|---|---|
| 原模型能否复算 | `baseline` 独立重解，并核对原声明 |
| 物料、能耗和企业总量能否对上 | `balance`、`power`、`reconcile` |
| 未知量能被约束到什么范围 | `bounds`、独立推导 |
| 主要负荷和产品差额分别由什么决定 | `contribution`、`difference` |
| 改变假设后结论还成立吗 | `scenarios`、`flip`、配对模拟 |
| 共用工艺和修订影响哪些产品 | `shared-process`、`bench collateral-diff` |

## 一、六大评价方面（Ⅰ–Ⅵ）× 权威标准架构与两文件轻契约

工作台围绕每个冻结研究在 `.local/studies/<study_id>/`（`schema: "lca-eval-study/7"`）下管理不可变证据副本与版本化底稿，核心评审契约仅需两份结构化 JSON：

### 1. `evaluation.json`（`schema: "lca-eval/7"`，客观数据质量评测底稿）

报告首页直接显示审计者写的 `aspects.<方面>.summary`。用它说明哪些结果可以用、什么假设会改变判断、值得优先补查什么。每项发现可以同时保留 `limitation` 和 `remediation_action`。没有把握时如实说明，程序不会代写结论。


- **`facts`（原件核实事实台账）**：记录关键参数的真实来源类型 `fact_type`（15 类合法枚举：`metered`、`unverified_measure`、`verified_calculation`、`allocated_by_runtime`、`allocated_by_mass`、`allocated_by_output`、`allocated_by_economic`、`unmetered_shared`、`unverified_calculation`、`engineering_estimate`、`industry_proxy`、`literature_default`、`secondary_database`、`missing`、`unknown`）、可选宣称证据层级 `evidence_level_claimed`（`E1`–`E5`）、`independent_verified`、`years` / `geography_match`、非豁免根因路由 `root_cause`、原件定位 `refs` 及可选数值自动绑定 `value` + `value_ref`。
- **`calculations`（嵌入纯 LCA 算子复算）**：由程序确定性执行内置纯算子（35 个推荐主算子 + 4 个向后兼容子入口，共 39 个可调用算子：LP 联合可行域、守恒平衡、多情景、配对蒙特卡洛、电力/权益/温室气体对账等），支持自动归属至方面 Ⅰ–Ⅵ 及 `source_bindings` 原件实值核验。
- **`standards`（五类国际与国家标准独立核算）**：`pef`、`epa`、`ilcd`、`ecoinvent`、`normative`（覆盖 `ISO40`、`ISO`、`CFP`、`GB`、`GBCFP`、`FORMAT`、`GHG`、`EPD`、`REVIEW`、`CN`、`TIDAS`）。
- **`aspects`（六大评价方面结构化发现）**：按以下六个规范键组织（亦兼容顶层 `findings` 附 `aspect` 字段；方面级状态 `clear` / `conditional` / `gaps_found` / `conflict` / `not_evaluated` / `not_applicable` 由系统自动派生，仅 `not_applicable` 可附非空 `basis` 显式声明）：

| 评价方面键 (`aspect_id`) | 中文名称 | 映射国际/国家权威标准 | 核心内置纯算子 |
|---|---|---|---|
| **`I_significance`** | Ⅰ. 重要性与关键议题 | EU PEF §6.3、ISO 14040/14044、GB/T 24040/24044、GHG Ch.6–7 | `solve`, `contribution`, `pef-hotspots`, `difference` |
| **`II_completeness`** | Ⅱ. 系统边界、完整性与物理守恒 | EU PEF §4.6.3–4.6.4、US EPA 表 12、ISO 14044/14067、GB/T 24044/24067-2024、ILCD、GHG、CN 2025 | `completeness`, `balance`, `graph-check`, `omission-impact`, `cutoff-details`, `epa-completeness` |
| **`III_data_quality`** | Ⅲ. 数据质量、代表性与可辨识性 | EU PEF DNM/DQR（单碳 `GWP100` 自动 `not_applicable`）、US EPA DQI/表 10、JRC ILCD DQR、CN 2025 附件 8、GB/T 43620 / ISO 14048 | `pef-dnm`, `pef-dqr`, `epa-dqi`, `epa-review`, `ilcd-dqr`, `evidence`, `quality`, `bounds` |
| **`IV_modelling`** | Ⅳ. 前景过程结构、多功能性与分配 | ISO 14044 / GB/T 24044 分配层级、EU PEF §4.4–4.5 / CFF、ILCD、GHG Ch.9、CN 2025 附件 9、TIDAS | `multifunctionality`, `allocation`, `substitution`, `cff`, `bounds` |
| **`V_uncertainty`** | Ⅴ. 不确定性、敏感性与结论稳健性 | ecoinvent v3 Pedigree (§10.1–2 表 10.3–10.5，显式 `propagated`)、ISO 14044 / ISO/TS 14074、GB/T 24044、GHG Ch.10 | `pedigree-uncertainty`, `monte-carlo`, `simulate`, `scenarios`, `flip`, `morris`, `sensitivity` |
| **`VI_enterprise_consistency`** | Ⅵ. 企业多产品一致性、组织总账与外部参照 | ISO 14072 组织总账、ISO 14071 评审独立性、ISO 14025/14027 EPD/PCR 可比性、GHG Ch.11–13、CN 2025 附件 1–7 | `reconcile`, `shared-process`, `power`, `rights`, `gases`, `benchmark` |

  每条 finding 包含 `id`、`stage`、`products`、`standard_refs`、`status`（`verified`/`conditional`/`omitted`/`missing`/`incomplete`/`conflict`/`unknown`/`inapplicable`）、`severity`（`S0`–`S3`/`SU`）、`impact_share_est`（`[0.0, 1.0]`）、非豁免根因 `root_cause`、`remediation_action`、`summary`、`limitation`、`refs` 及可选 `recompute_ref`。
- **`declared_claims`（生产自声明主张客观核验，可选；若 `intake.declared_claims` 非空则须逐条作答）**：状态取 `met`、`conditional`、`not_met`、`refuted`、`unknown`、`scope_only`、`undelivered`，显式绑定 `mapped_aspects` 与 `mapped_standards`。

#### 比较主张怎样核实（L2 7.2）

普通发现、探索性计算和未判成立的主张沿用原格式。只有准备把严格大小比较判为 `met` 时，才要把原话与差值计算对上。示意片段如下。

```json
{
  "kind": "compare", "products": ["A", "B"], "left": "A", "right": "B",
  "comparison_scope": "GWP100，已建工序合计，指定两种分配", "unit": "kg CO2e/件",
  "relation": "lower", "scenario_ids": ["按机时", "按产量"],
  "evidence_refs": ["calc#/total/result"]
}
```

- `relation` 描述原话中左方相对右方是较低（`lower`）还是较高（`higher`）。`direction` 只描述减法顺序。接收时已有的限定不可改写，原件仅有文字时由研究者在核验稿中补明，原文不变。不能确认含义就保留未决。
- `comparison_scope` 用一句话标明指标、系统范围和适用条件。核实同一问题的计算使用同一句话，分项另写。用户明确指定离散情景时，用 `scenario_ids` 列出对应的 `scenarios` 行 ID。情景表中的其他行仍可探索，不改变这个限定主张。抽样不能证明全部可行条件都成立。
- 计算按输入左右顺序列 `products`。差值默认第一项减第二项，反向时在计算上标 `direction: "right-left"`。配对模拟以算子实际输出为准。未输出单位的算子在计算上填 `unit`。引用计算结果。同范围反证即使未引用也检查。涉及双方而未说明范围的比较计算不能用来绕过反证检查。
- 工具核对标注和数值。原文含义、范围是否等价、情景是否有代表性仍由研究者复核。旧报告按原版本只读核验。新评测不要从旧版的 `met` 自动推断本版结论。

### 2. `decisions.json`（建模决策链脉络，可选）
- `scope`：整理范围、时间起点、版本跨度与可见性限制
- `chains`：按关键建模问题组织的决策链，支持可选 `aspect_id`（`I_significance`–`VI_enterprise_consistency`）关联至六大方面，含跨版本 `evolution`、`human_interventions`（HITL）、备选方案 `alternatives`、最终决定与实际落地状态（`model_updated` / `document_only` / `discussed_only` / `reverted` / `partially_landed` / `unconfirmed`）及原始定位引用。

评审者亦可随时编写独立 Python 验证脚本，通过 `study.register_script(...)` 登记脚本 SHA-256、复现命令、结果摘要与原件定位。

---

## 二、十条核心 CLI 命令 (`bin/lca-eval`)

| 命令 | 用途 | 典型调用 |
|---|---|---|
| `intake` | 接收冻结发布或本地数据集目录（原子暂存、隔离 `self_eval/`、校验摘要、锁定 `boundary`/`indicators`） | `bin/lca-eval intake --dir <目录> --study <代号>`<br>`bin/lca-eval intake --company <企业> [--version v1]` |
| `baseline` | 独立重解原生矩阵（$Mx=f,\; g=Bx,\; h=Cg$）、对账声明值与 TIDAS 过程 | `bin/lca-eval baseline <study>` |
| `calc` | 运行任意 39 个内置纯 LCA 数学或权威标准算子 | `bin/lca-eval calc pef-dqr input.json` |
| `read` | 精确定位读取核准原件、复算节点或检索/展开/对比授权历史（含 `--human`） | `bin/lca-eval read <study> spec#L1-L10`<br>`bin/lca-eval read <study> --human` |
| `check` | 按硬不变量 1 & 2 校验 `evaluation.json`（`lca-eval/7`）/ `decisions.json` 并可入库 | `bin/lca-eval check <study> --eval eval.json --decisions dec.json --save` |
| `report` | 生成 3 册统一离线报告、`remediation_backlog.json` 与 6 张标准分析 CSV 并自动核验 | `bin/lca-eval report <study> [--out <目录>]` |
| `verify` | 独立反向回读核验报告全文件指纹、科学不变量、6 张 CSV、3 册 HTML/MD 数值与正反向锚点 | `bin/lca-eval verify <report_dir>` |
| `diff` | 对照两个冻结研究，清晰区隔 `(production_version, evaluator_version)` 变更、文档更名、模型差额、六方面画像、标准分、整改清单与主张变化 | `bin/lca-eval diff <before> <after>` |
| `archive` | 只读查看任意 v7 研究或旧版 v6 / v5 历史归档（不改写原文件） | `bin/lca-eval archive <study>` |
| `standards` | 列出内置权威标准注册表、六大方面元数据、`root_causes` 枚举与全部 39 个纯算子 | `bin/lca-eval standards` |

> 所有命令支持全局选项 `--base <studies_dir>`、环境变量 `TIANGONG_LCA_STUDIES_DIR`（或 `.env`）指定独立研究根目录（默认 `.local/studies`）。

---

## 三、双模式数据接收、`self_eval/` 隔离与范围自适应

- **模式 A：生产仓冻结发布（`--company`）**：兼容 `lca-handoff/1` 与 `lca-release/1`，强制校验发布清单与快照 SHA-256，分离模型三件套、数值声明与原件证据，顺时序串联历史轨迹快照。生产仓 `projects/` 路径按 `--projects` > `TIANGONG_LCA_PROJECTS_DIR`（或 `LCA_PROJECTS_DIR`）> `.env` > 相邻含 `projects/.release-index` 仓库自动发现。
- **模式 B：通用本地目录（`--dir`）**：面向人类团队或第三方提交的冻结文件夹，通过 `manifest.json` 声明 `company`、`branch`、`boundary`、`indicators`、`background_db`、`products`、`declared_claims`、`models` 与 `history`（无 `manifest.json` 时亦可自动发现矩阵与原件），并自动纳入 `history/events.jsonl`（含多版本 `history/<ver>/events.jsonl`）与 SHA-256 锁定的本地历史笔记。
- **`self_eval/` 强制隔离**：凡路径任意层级包含 `self_eval` 或 `self-eval`（不区分大小写）的目录及文件，以及含自评意见关键词的文稿与可执行脚本，在 `intake` 阶段一律拒绝作为模型、证据或历史输入，仅透明记入 `intake.deferred`（原因 `self_eval_directory_isolated` 等），保障审计上下文绝对干净。
- **单碳足迹（`GWP100`）与多指标（`EF3.1-25`）自适应**：`intake` 优先读取显式声明的 `indicators` 与 `boundary`；未显式提供时，若全部交付模型均仅含单气候变化轴则自动推断为 `["GWP100"]`，否则默认为 `["EF3.1-25"]`。单碳足迹范围下，未提交的 EU PEF 多类别 DQR 自动标为 `not_applicable` 而非 `missing`。

---

## 四、三项不可破坏的科学硬不变量与非豁免根因路由

### 1. 硬不变量 1：事实与标准前提自动对账（[标准计算](../evaluation/standards_eval.py)与[事实核对](../evaluation/premises.py)）
- `facts` 中核实的原件事实（如 `allocated_by_*`、`unmetered_shared`、`unverified_*`、`engineering_estimate`、`industry_proxy`、`missing`、`unknown`，以及与生产宣称证据层级 `evidence_level_claimed` `E1–E5` 的对照）由程序自动与 PEF/EPA/ILCD/ecoinvent 原卡前提对账，标记三态 `premise_status`（`conflict` / `no_conflict_found` / `unverified`）并保留原卡 + 条件重算双结果。
- **非豁免根因路由（`root_cause`）**：所有事实、发现、标准条目与整改项均可标记根因分类——`foreground_evidence_gap`（前景一手凭证缺失）、`foreground_modeling_error`（前景建模/计算错误）、`background_db_gap`（背景数据库缺失/失配）或 `unspecified`。**硬铁律：`background_db_gap` 仅用于指引下一版整改归口，绝不豁免、削弱或屏蔽任何客观标准扣分、前提冲突、整改清单收录或主张阻断。**

### 2. 硬不变量 2：[审计核查](../evaluation/audit_check.py)与[交付主张](../evaluation/claims.py)的完整性
- 硬性拒绝旧版 `verdicts`（`L1–L4`）与 `lifecycle_audit` 字段。
- 冻结的 `intake.declared_claims` 原文一字不得篡改、产品范围不得删减、比较方向不得反转；存在未作答冻结主张或缺失标准家族说明时，检查状态自动锁定为 `draft`。
- 存在以下任一情形时（对 `background_db_gap` **零豁免**），程序硬性阻断 `status: "met"`（触发 `illegal_claim_met`）：
  - 覆盖产品未交付、原生矩阵复算失败、存在缺件排除模型、或存在声明/TIDAS 引用与解析冲突；
  - 存在企业级 `S3` 缺陷，或关联方面存在 `S3` 缺陷或未解决缺口/冲突（`omitted`/`missing`/`incomplete`/`conflict`）；
  - 关联标准/方面存在前提冲突、规范冲突或 PEF 研究级范围限制；
  - 关联嵌入计算失败或存在物理/对账冲突；
  - 比较型主张缺少同范围、同单位、方向支持原话的复算，或同范围区间跨零/不可行/情景未定/翻转点可达/配对存在翻转或平局；
  - 缺少正向已核实证据（`facts` 为空或关联方面缺少针对覆盖产品的 `verified` 发现）；
  - 映射标准全部仅为 `scope_only` 或未实质评估（须判 `scope_only` 或 `conditional`）。

### 3. 硬不变量 3：离线报告独立反向回读核验（`bin/lca-eval verify`）
- 独立解析全部 3 册 HTML、3 册 Markdown、6 张标准化 CSV、`remediation_backlog.json`、`evidence/record.json` 内部科学不变量、双向定位锚点及 `manifest.json` SHA-256 指纹，同时拦截封存前渲染失真与封存后手工篡改。

---

## 五、三册统一离线报告、`remediation_backlog.json` 与 6 张标准化分析 CSV

每次 `bin/lca-eval report <study>` 在独立版次目录生成一套可直接离线阅读、归档与机器消费的评测套装：

1. **三册统一报告（HTML + SVG + Markdown）**
   - **第 1 册 · 执行摘要与总览**：`index.html` / `report.md`（研究范围与元数据、六大评价方面 Ⅰ–Ⅵ 画像总览、五类标准对标汇总、自声明主张核验与高优先级整改摘要）
   - **第 2 册 · 六大方面 × 国际/国家标准与技术复算全量专章**：`aspects.html` / `aspects.md`（按方面 Ⅰ–Ⅵ 统一展开原生矩阵复算、正负抵消、物理守恒、图拓扑、TIDAS 核验、PEF/EPA/ILCD/ecoinvent/规范标准明细、前提冲突与条件重算、联合约束区间与独立验证脚本）
   - **第 3 册 · 建模决策链、人工介入与投入追溯**：`decisions.html` / `decisions.md`（跨版本决策演进、HITL 介入明细、真实落地状态分布与 `aspect_id` 关联视图）
2. **面向下一版本迭代的整改清单**
   - **`remediation_backlog.json`**：按严重度（`S3 > SU > S2 > S1 > S0`）、影响占比估算（`impact_share_est` 降序）与编号确定性排序的结构化整改队列，汇总全部开放发现、前提冲突、规范冲突、未传播 ecoinvent 交换、失败/排除/未交付模型及 `not_met`/`refuted` 主张，并携带 `aspect_id`、`standard_refs`、`root_cause` 与 `remediation_action`。
3. **六张标准化分析 CSV（`tables/*.csv`）**
   - `tables/aspects-standards.csv`：六大方面 × 权威标准对标汇总与状态明细
   - `tables/recomputation.csv`：全部模型 × 影响类别原生复算净值、正负抵消与求解残差
   - `tables/gaps-backlog.csv`：跨方面缺口与优先级整改清单（含 `root_cause`、`impact_share_est`、`remediation_action`）
   - `tables/facts-premises.csv`：原件核实事实台账（`fact_type`、`evidence_level_claimed`、`root_cause`）与标准前提冲突
   - `tables/declared-claims.csv`：生产自声明主张核验结果、成立条件、反证与阻断项
   - `tables/decisions-effort.csv`：建模决策链、人工介入落地状态及关联 `aspect_id` 的投入演变表
4. **可追溯离线附件**
   - `evidence/locations.html`（原件摘录与双向回链）、`evidence/replay.html`（授权历史回放）、`evidence/record.json`（完整结构化底稿）、`manifest.json`（全量 SHA-256 封存清单）。

---

## 六、跨版本对照 (`diff`) 与历史归档只读兼容 (`archive`)

- **`diff`（`lca-diff/7`）**：在 `versions.before` 与 `versions.after` 中独立记录 `production_version`、`evaluator_version`、`study_schema`、`branch`、`boundary`、`indicators`，清晰区分 `evaluator_version_changed` 与生产侧 `model_and_evidence_changed` / `model_changed` / `evidence_changed` / `re_evaluation_only`；自动识别更名文档，在单位/需求量/方法版本一致前提下计算模型差额，并逐项输出六大方面状态变化、标准摘要对比、整改清单收敛情况（`closed` / `added` / `persisting`）及 `declared_claims` 状态演变。
- **`archive`**：无损只读查看任意 v7 研究或旧版 v6（`lca-eval-study/6`，历史归档）/ v5（`lock.json`）研究目录元数据与报告列表；工作台严禁改写历史归档，重评旧数据须另立研究代号执行全新 v7 `intake`。

---

## 七、Layer 3 方法评价工作台（`lca-bench-method/2` · v9，保留 `/1` 与 `legacy_v8` 分域只读兼容）

Layer 3 位于 `evaluation/benchmark/`，配合三份角色分明的研究 Skill（[lca-benchmark](../.agents/skills/lca-benchmark/SKILL.md)、[lca-benchmark-judge](../.agents/skills/lca-benchmark-judge/SKILL.md)、[lca-benchmark-comparison](../.agents/skills/lca-benchmark-comparison/SKILL.md) 与单一权威量表 [rubric.md](../.agents/skills/lca-benchmark/references/rubric.md)）。核心权责边界：
- **LLM 负责**：按真实开放委托（`scope_status`）与全量无损 L2 导航自主科学调查（无固定 SQ 题数配额）、在 `assessment_basis.md` 中固化 `#overall` 四小节防过度压缩无分数评分依据与单源 `#coverage` 清点、在干净上下文中签发单 Run 唯一 13 档细分小数 **`overall`**（`0, 0.3, 0.7, ..., 4.0` + 精确紧邻档排除 + `U`/`N/A`，彻底取消孤立 `M1–M6` 数字分）、5 项非数值 **`capability_diagnostics`**（`information_discovery_use`、`physical_modeling_linking`、`enterprise_multi_product`、`verification_feedback`、`epistemic_boundaries_claims` ∈ `solid | bounded_gap | decisive_flaw | U | N/A`）、根因正交 **`observations[]`** 与纯底线 **`execution_hygiene`**、撰写权威正式报告 `method_review.md`，以及开展开放比较（`comparison.md` + `compared_questions`）、R11 校准、无企业均分的跨案例综合（`synthesis.md`）与动态 BAE 候选提炼。
- **Python 负责**（CLI `bin/lca-eval bench` 与同源 SDK 共用同一实现）：受信 L2 原版核验只读接入、全量无损 L2 导航生成、已知标识与主机路径确定性脱敏防漏检与外部私有映射、受控补查增补、时间边界隔离、按协议分派的无分数依据锁（`/2` 绑定 `rubric_sha256` 与 `lca-bench-check/3`）与交接包完整性核验、精确紧邻档与非数值字段防呆校验、草稿/正式检查、原子封存、独立反向回读核验、强制核验后无畸变出表，以及 Layer 1 确定性计算。Python **绝不从标签推分、绝不向能力诊断/观察/底线赋分或求均值、绝不在单 Run 上计算 κ、绝不按分差自动判胜、绝不将 `U`/`N/A`/`unreviewed` 折算为 `0` 或 `2`**。

| 子命令 | 用途与关键护栏 |
|---|---|
| `bench assemble-view` | 先在指定 L2 报告原版调用 `verify_report`（失败即拒绝），支持 `--protocol lca-bench-method/2`（校验开放委托 `scope_status` 并输出全量无损来源前缀 `l2_navigation`），只读接入三册、六表、`remediation_backlog.json`、`evidence/record.json` 与核准原件，按显式/自动标识词表完成脱敏（支持 `M1`/`RP02` 等短代号与复合标识符并保护物理单位）及科学值保真校验，在清单中诚实记录 `residual_anonymity_risk`，默认拒绝覆盖已有非空目录与映射文件；未知别名或产品系列指纹仍须材料准备者复核。 |
| `bench redact-view` | 对已有匿名视图执行受控二次脱敏（追加 `--redact` 标识词，保护物理单位与纯数值）或重编中性代号（`--case-id` / `--run-id` / `--method-alias`），自动校验科学值保真并同步重算 `evidence_index.json` 与全部 `visible_files` 的 SHA-256 摘要，原子输出新版视图与派生私有映射（绝不覆盖父视图或父映射）。 |
| `bench supplement-view` | 受控处理研究者对未引用原件/完整矩阵/历史的补查申请，沿用显式/自动标识词表完成脱敏后生成新视图版次（保留已锁父视图）；未授权或不可获得时记录缺失范围与 R11 提示，不阻断其余可完成判断。 |
| `bench lock-basis` | 锁定前逐项重验视图磁盘文件哈希、按协议校验必需锚点（`/2` 要求 `#overall` 非空且无预打分泄漏；`/1` 要求 `M1–M6` + `overall`），绑定 `view_manifest.json`、`research.md`、`scripts_manifest.json`、`/2` 量表摘要 `rubric_sha256` 与可选父版修订链，写入只读 `evidence/basis.lock.json`；传 `--judge-package-out` 时原子导出干净评分交接包及可核验 `judge_handoff.json`。 |
| `bench check` | 对工作目录执行草稿或 `--formal` 严格分域检查（`/2` 执行 `lca-bench-check/3`：单条 `overall` 13 档及 `adjacent_lower`/`adjacent_higher` 精确紧邻档防呆校验、5 项非数值 `capability_diagnostics`、根因正交 `observations[]`、纯底线 `execution_hygiene`、单源 `#coverage` 与 `coverage_index.json` 零冲突、依据锁与视图防篡改、单调时序 `locked_at ≤ handed_off_at ≤ scored_at`、独立性诚实披露及正文与索引对账；`/1` 按 `lca-bench-check/2` 原口径检查），不回写文件、不代判分数。 |
| `bench seal` | 强制要求附带已验证匿名 L2 视图并通过 `--formal` 检查，对齐 `edition_id` 与协议三元组，原子写入不可变新封存版次（绝不覆盖已有目录），生成全量 SHA-256 `manifest.json` 并自动执行独立回读。 |
| `bench verify` | 独立从磁盘回读核验封存方法包（`--kind method`，含全量视图文件与清单身份交叉对账）、比较包（`comparison`，`/2` 按 `scope_status` 校验开放比较非空 `compared_questions` 防空壳、`specified` 冻结责任保底及比较/封存时刻不早于参与单评 `sealed_at`，禁自比较、禁跨协议混比、禁越界 R11 证人）、跨案例综合包（`synthesis`，须逐案例绑定同协议已核验版次）或动态 BAE 候选（`bae`），绝不信任缓存标志。 |
| `bench tabulate` | 接收显式同协议封存清单，先保护已有非空输出目录，再逐版独立运行 `verify` 并按依据内容摘要防同 Judge 重复计数后原子导出无畸变表与 `benchmark_summary.md`（`/2` 可追溯到每个 Judge 的诊断、观察及原文，跨案配对口径见下文）；拒绝空壳、篡改、未审或任何跨协议（`/2` 与 `/1` 或旧版 `records`）混表，失败不留伪正式表。 |
| `bench drivers` / `collateral-diff` | 保留为自选 Layer 1 确定性计算算子（主张驱动反算、建模/抽样自反探针与跨版伴随偏移）。 |
| `bench legacy-tabulate` / `lock-ex-ante` / `verify-ex-post` | **显式旧版 v8 只读兼容入口**（`--inspect` 可只读检视旧 `lca-bench-tables/2`），绝不由 `/2` 或 `/1` 自动回退调用，亦不将旧版 0–1 分数跨口径换算为 13 档。 |

### 主持一次方法评审

冻结委托时仅照录真实发生过的委托条款，记录 `protocol: "lca-bench-method/2"`、`rubric_version: "lca-method-rubric/2.0"`、`scope_status`（`products`、`claims`、`indicators` 各自标注 `specified | open | unknown`；`specified` 维必须非空并保留原 ID，`open`/`unknown` 维如实留空、严禁评测方事后补造产品或主张清单）、用途、功能单位、边界、资源和 `info_cutoff`。真实名称和映射只由准备者掌握。核对可见文件全集、单位和数值，人工再查未知别名及文风线索。附件默认 `source_document`，文件获准查阅不代表其中每句都已核实。

1. 研究者从匿名委托、三册、表、底稿与获准原件出发，开放首读并合并回溯 L2 成果审计与独立决策记录（首次接触材料时不预看量表与旧分）。先提炼值得核实的判断，再按模板查漏；严格区分 `已核实事实 / 条件推断 / 待验证假说`，并区隔外部给定约束与原方法自主选择。`l2_overview.json` 的 `refs_by_chain` 可定位已解析引用，不保证本视图附有历史事件或模型端口。说明亲见材料、记录者陈述及自己的新推断，有辨别力的缺件可按需补查。新视图清点沿用本版带来源的 ID，同一整改事项看 `coverage_id`，旧版锁不重写。按科学问题三线查证（L2 事实 / 限制与贡献来源 / 方法应对与后果），尝试反驳首选解释。交付 `research.md`，再按[模板](../.agents/skills/lca-benchmark/references/templates.md)写无分数 `assessment_basis.md`（在 `{#overall}` 内按完成导向的四小节防过度压缩结构组织，并在 `{#coverage}` 或单源 `evidence/coverage_index.json` 完成 L2 事项清点且二者零冲突）。正文允许定性发现、相互冲突的证词和无法辨别的机制。复算是可选的，需留存时登记脚本、输入、输出及发现引用。
2. 主持者锁定依据，只将交接包、同版只读匿名视图和 [Judge 指引](../.agents/skills/lca-benchmark-judge/SKILL.md)交给独立新会话。Judge 先直读 L2 与原件以及完整 `research.md`（不仅看压缩依据），质疑研究者并严审事实与假说边界（严禁以待验证假说扣分），经反事实撤除先形成无分数五问科学完成程度判断（分四类明确原样沿用/条件沿用/撤回重做/明示未答并剥离评审补做）。保存无分稿后，主持者另交量表与模板，评委再映射到冻结的 `lca-method-rubric/2.0` 量表，写出可独立阅读的完整 `method_review.md` 及 `scores.json`（单条 13 档 `overall` + 精确紧邻档论证与改判条件 + 5 项非数值 `capability_diagnostics` + 根因正交 `observations[]`〔须指向独立标题锚点〕+ 纯底线 `execution_hygiene`）。多位 Judge 分别写 `judges/<id>/`，互不见稿。`U`、`N/A` 与草稿 `unreviewed` 分开保存、零折算。发现足以改变事实前提的新证据时退回研究者修订重锁。
3. 时间顺序和摘要仅验证制品。当前最高披露为 `declared_independent`。同会话探索标 `same_context`，工程模拟另标 `simulation: true`，两者都不参加独立双评统计。单 Run 双评仅记档差与诊断一致数（绝不算 κ），跨案 13 档线性加权 κ 仅在独立案例数 ≥ 2 时按每案至多一组独立配对计算。历史盲评走 SDK `build_blind_decision_view` → `lock_blind_decision_record` → `verify_blind_decision_lock`，先封存当时预测，再打开后见材料。泄漏审计 `audit_directory_for_identity_leaks` 仅对合法 `lca-bench-scores/1` 中的 `judge_model` 元数据豁免同名模型词误报（仍拦截主机路径与其余字段泄漏）。

### 补查和追溯

先查 `evidence/evidence_index.json`。在 `items` 中按 `rel` 阅读获准原件或节选，留意 `clean_mode`。新建的 `/2` 视图还把 L2 已登记、未随报告打包的材料列在 `requestable`。研究者可按匿名编号申请。权限不足或材料不可得时，查 `view_manifest.json` 的 `unavailable_evidence_requests`。旧视图可查 `l2/evidence/record.json` 中的原件目录。隔离材料不进入申请目录。

准备者核对可披露范围，已获准的材料可在首次分发前补齐。SDK 的 `extra_attachments` 只接收准备者已核准的材料，明确标为未授权的附件会被拒绝。下例为仅准备者可见的 `requests.json`，用真实申请编号与原 L2 研究目录替换示意值。正文交付前核对原件摘要。未获准填 `false`，其他新增材料仍可按 `src` 和 `label` 提交。分别写清原研究、L2 和 L3 在何时能看到哪些材料。

```json
[{"doc_alias":"UNPACKAGED_004","authorized":true,"study_dir":"path/to/study"}]
```

保留旧版视图与封存目录，使用新视图与新工作目录编写修订研究。以下目录都是示意，`b1`、`b2` 为同级封存目录（`/2` 修订在 `--affected-aspect` 中填 `overall`，并在 `diff-summary` 与 `rationale` 中区隔具体能力诊断与发现）。

```sh
bin/lca-eval bench supplement-view view1 --mapping priv/v1.json --requests requests.json \
  --request-id recheck --out view2 --mapping-out priv/v2.json
# 完成新的无分数依据后，按实际发生的变化填写说明和受影响方面（/2 为 overall）
bin/lca-eval bench lock-basis work2 --view-manifest view2/view_manifest.json --basis-version b2 \
  --parent-lock b1/evidence/basis.lock.json --revision-reason "$REASON" --diff-summary "$DIFF" \
  --affected-aspect overall --judge-package-out judge2
# 新 Judge 写出评分与报告，索引中填写 parent_edition_id 和 record_kind
bin/lca-eval bench seal work2 --view-dir view2 --edition-id "$EDITION" --parent-edition b1 --out b2
bin/lca-eval bench verify b2
```

一般证据修订记 `evidence_revised`。R11 信息池化修订记 `r11_calibrated`，锁前写 `evidence/calibration.json`。记录 `original_edition_id`、`original_info_cutoff`、`witness_source`（相对新视图的 `evidence/` 下原证）、`witness_published_at`、`available_in_original_boundary` 与 `availability_verification_basis`。以父版委托的截止时间为准，研究者论证当时权限、适用性和可获得性，并在分析中区隔 `information_discovery_use` 与 `epistemic_boundaries_claims`。迟到材料只更新事后认识（BAE），严禁挂接修订版次。

比较必须在全部参与单方法版次完成独立评审并封存核验之后开展，采用先物理遮分比底账与 R11 同期证人、再揭分对照原评与能力诊断的两阶段顺序。比较研究者写 `comparison.md` 和 `comparison.json`（推荐填写 UTC `compared_at`）：`/2` 按 `common_commission.scope_status` 逐维保底（`specified` 维完整保留原冻结要求与显式别名映射，`open`/`unknown` 维强制提供非空 `compared_questions` 防空壳比较）。用 SDK `seal_comparison_bundle(Path("comparison"), base_dir=Path("."))` 绑定比较正文与版次摘要，执行 `bench verify comparison --kind comparison --base-dir .` 回读（同时校验 `compared_at` 与 `comparison.manifest.json#/sealed_at` 均不早于参与单评 `sealed_at`）。跨案例综合（`synthesis.md` + `synthesis.json`）须覆盖 ≥ 2 个同协议已核验独立案例，将先导/开发案例与正式批次明确分开，按复杂度分层 × 13 档分布、5 项能力诊断矩阵、带严格分母的观察统计与反例呈现，**严禁计算企业均分**。`bench tabulate` 的 JSON 清单示例为 `{"protocol":"lca-bench-method/2","editions":["b1","b2"]}`，附比较时另列 `comparisons`。BAE 原证路径相对于候选文件目录或显式 `--base-dir`，程序验证可达性，科学适用性和确认由人负责。

**如何读出表与研究分母**

- `original_method_scores.csv` 和 `calibrated_revisions.csv` 分列原评与修订。用版次、Judge、`manifest_sha256` 及 `basis_ref`、`report_ref`、决定证据和反证回查同版正文。数值档位附两侧邻档，缺测时见 `overall_status_basis`。综合稿宜只引版次和正文段落，多评中若重复某一分数须明确 Judge。比较时不得把分析所得问题加入原冻结必答分母。
- `capability_diagnostics.csv` 和 `observation_evidence.csv` 保留各版原始条目，两表的 `in_original_summary` 标明是否进入原评统计，观察明细的 `report_ref`、`research_refs` 分别指向评审、发现。`observations_summary.csv` 和诊断计数仅统计未标为模拟或同上下文的原评。原始、纳入的观察行数分别见 `all_observation_rows`、`total_observations`。根因标识在案例与 Run 内去重，仅作导航。双评不等于两次独立事件，摘要没有总体发生率含义。
- `inter_rater_summary.csv` 有配对时出表。同一案例、Run、材料、记录类型和量表分组配对。跨案再按相同 Judge 对和主持人声明的同方法配置分层，例如清单条目 `{"path":"b1","cross_case_method_key":"group_x"}`。缺键、同案重复、单案和非原评保留配对及 `pooling` 原因，不自动选代表。单 Run 行写布尔列 `exact_match` / `adjacent_match` / `missing_disagreement` 与 `diagnostic_exact_count`，跨案行分列数值汇总 `exact_match_rate` / `adjacent_match_rate` / `missing_disagreement_count` / `mean_diagnostic_exact`（分母为 `n_rated_pairs`，`adjacent_match*` 含同档，U、N/A 分歧单列），避免单列混装布尔与比率。单 Run 不算 κ，样本不足或不可估计时留空。身份键、实际独立性及相关性由主持人核实。
- `make demo-l3` 运行当前 `/2` 工程闭环，`make demo-l3-v1` 复现旧 `/1`。两者均为 `same_context` 与 `simulation: true`。准备未给分的材料请用[科学试评手册](layer3-scientific-pilot.md)中的 `--panel`，仅分发指定匿名视图。手册、演示、条件分组均不得送入盲评会话。

### 新评测与旧版复核

[版本定义](../evaluation/versions.py)集中记录评测器版本、协议和量表的对应关系。L2 现在使用 7.2.0。复核旧报告时按原版核验，不给旧交付追加 7.2 的比较要求。L3 的程序版本是 9.0.0，判断评分口径还要看封存清单的 `protocol`。例如 `schema` 为 `lca-bench-method/1` 的清单也可以记录 `/2` 的评审。

| 用途 | 协议 | 量表与核验策略 |
|---|---|---|
| 新研究 | `lca-bench-method/2` | [量表 2.0](../.agents/skills/lca-benchmark/references/rubric.md)，`lca-bench-check/3` |
| 复核旧版 v9 | `lca-bench-method/1` | [量表 1.0](../.agents/skills/lca-benchmark/references/rubric-v1.0.md)，`lca-bench-check/2` |
| 复核 v8 | `legacy_v8`（8.0.0） | 旧命令 `bench legacy-tabulate`、`lock-ex-ante`、`verify-ex-post` |

新研究在 `bench assemble-view` 明写 `--protocol lca-bench-method/2`。SDK 使用 `CURRENT_PROTOCOL`。为兼容原调用，旧常量 `BENCHMARK_PROTOCOL` 仍指向 `/1`。省略参数时先看委托的协议，其次看量表 2.0 或 `scope_status`，没有版本线索的旧委托按 `/1` 读取。

三种口径分别核验、比较、综合和出表，禁止跨版换算。缺核验策略的早期 v9 快照只能原样查阅，不能事后补填。按 D33 冻结量表 2.0，先导案例与正式批次分开统计。评委间分歧和量表校准仍需真实研究检验。
