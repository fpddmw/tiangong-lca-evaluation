# LCA 数据质量评测与方法科学基准工作台指南（Layer 2 v7.3 / Layer 3 v10）

**接手必读**　日常执行先读[第一性原理](../AGENTS.md#principles)、[项目用语](../GLOSSARY.md)与对应角色的 Skill，再按本手册操作；仅在修改研究口径或追溯历史决策时按需查阅[方法学总纲与设计决策记录](methodology.md)（涉及开放委托、必答主张和对照范围时核对[要求的来源](methodology.md#boundary)与[现有协议的限制](methodology.md#gaps)）。盲评者仅接收角色获准材料。

L1 是**科学计算与验证工具库**（不是评分表），分为**基础核对**与**科学推理**两类；先自主读原件和模型，按科学问题选用，六方面和五类标准在整理底账时用来查漏，无须运行全部工具。

| 想弄清什么 | 工具类别 | 可选方法 |
|---|---|---|
| 原模型能否复算、拓扑与引用是否一致 | 基础核对 | `baseline` 独立重解、`solve`、`graph-check` |
| 物料、能耗和企业总量能否对上 | 科学推理 | `balance`、`power`、`reconcile` |
| 未知量能被间接证据约束到什么范围 | 科学推理 | `bounds`、独立物理推导 |
| 主要负荷和两产品差额分别由什么决定 | 科学推理 | `contribution`、`difference` |
| 改变假设后主结论还成立吗 | 科学推理 | `scenarios`、`flip`、配对模拟 |
| 共用工艺和修订影响哪些产品 | 科学推理 | `shared-process`、`bench collateral-diff` |

## 一、六大评价方面（Ⅰ–Ⅵ）× 权威标准架构与两文件轻契约

工作台围绕每个冻结研究在 `.local/studies/<study_id>/`（`schema: "lca-eval-study/7"`）下管理不可变证据副本与版本化底稿，核心评审契约仅需两份结构化 JSON：

### 1. `evaluation.json`（`schema: "lca-eval/7"`，客观数据质量评测底稿）

报告首页直接显示审计者写的 `aspects.<方面>.summary`。用它说明哪些结果可以用、什么假设会改变判断、值得优先补查什么。每项发现可以同时保留 `limitation` 和 `remediation_action`。没有把握时如实说明，程序不会代写结论。

- **`facts`（原件核实事实台账）**：记录关键参数的真实来源类型 `fact_type`（15 类合法枚举：`metered`、`unverified_measure`、`verified_calculation`、`allocated_by_runtime`、`allocated_by_mass`、`allocated_by_output`、`allocated_by_economic`、`unmetered_shared`、`unverified_calculation`、`engineering_estimate`、`industry_proxy`、`literature_default`、`secondary_database`、`missing`、`unknown`）、可选宣称证据层级 `evidence_level_claimed`（`E1`–`E5`）、`independent_verified`、`years` / `geography_match`、非豁免根因路由 `root_cause`、原件定位 `refs` 及可选数值自动绑定 `value` + `value_ref`。
- **`calculations`** 记录按需调用的内置算子，例如守恒平衡、联合求界或多情景复算。可用 `source_bindings` 核对输入与原表数值。`bin/lca-eval standards` 列出 35 个可用算子。
- **`standards`（五类国际与国家标准独立核算）**：`pef`、`epa`、`ilcd`、`ecoinvent`、`normative`（覆盖 `ISO40`、`ISO`、`CFP`、`GB`、`GBCFP`、`FORMAT`、`GHG`、`EPD`、`REVIEW`、`CN`、`TIDAS`）。
- **`aspects`（六大评价方面结构化发现）**：按以下六个规范键组织（也可在顶层 `findings` 附 `aspect` 字段；方面级状态 `clear` / `conditional` / `gaps_found` / `conflict` / `not_evaluated` / `not_applicable` 由系统自动派生，仅 `not_applicable` 可附非空 `basis` 显式声明）：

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
- 工具核对标注和数值。原文含义、范围是否等价、情景是否有代表性仍由研究者复核。旧报告用[原 Git 版本](archive/README.md)只读核验。新评测不要从旧版的 `met` 自动推断本版结论。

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
| `calc` | 按需选择一项计算或标准核查 | `bin/lca-eval calc pef-dqr input.json` |
| `read` | 精确定位读取核准原件、复算节点或检索/展开/对比授权历史（含 `--human`） | `bin/lca-eval read <study> spec#L1-L10`<br>`bin/lca-eval read <study> --human` |
| `check` | 按硬不变量 1 & 2 校验 `evaluation.json`（`lca-eval/7`）/ `decisions.json` 并可入库 | `bin/lca-eval check <study> --eval eval.json --decisions dec.json --save` |
| `report` | 生成 3 册统一离线报告、`remediation_backlog.json` 与 6 张标准分析 CSV 并自动核验 | `bin/lca-eval report <study> [--out <目录>]` |
| `verify` | 独立反向回读核验报告全文件指纹、科学不变量、6 张 CSV、3 册 HTML/MD 数值与正反向锚点 | `bin/lca-eval verify <report_dir>` |
| `diff` | 在同一评测口径下比较交付、模型、审计与整改变化 | `bin/lca-eval diff <before> <after>` |
| `archive` | 只读列出现行研究的快照与报告 | `bin/lca-eval archive <study>` |
| `standards` | 列出内置权威标准注册表、六大方面元数据、`root_causes` 枚举与全部 35 个纯算子 | `bin/lca-eval standards` |

> 所有命令支持全局选项 `--base <studies_dir>`、环境变量 `TIANGONG_LCA_STUDIES_DIR`（或 `.env`）指定独立研究根目录（默认 `.local/studies`）。

---

## 三、双模式数据接收、`self_eval/` 隔离与范围自适应

- **模式 A：生产仓冻结发布（`--company`）**：读取 `lca-handoff/1` 与 `lca-release/1`，强制校验发布清单与快照 SHA-256，分离模型三件套、数值声明与原件证据，顺时序串联历史轨迹快照。生产仓 `projects/` 路径按 `--projects` > `TIANGONG_LCA_PROJECTS_DIR`（或 `LCA_PROJECTS_DIR`）> `.env` > 相邻含 `projects/.release-index` 仓库自动发现。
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
- 冻结的 `intake.declared_claims` 原文一字不得篡改、产品范围不得删减、比较方向不得反转；存在未作答冻结主张或六方面全未实质评估时，检查状态自动锁定为 `draft`（未选用的标准体系记入提示，不再强锁 `draft`）。
- 存在以下任一情形时（对 `background_db_gap` **零豁免**），程序硬性阻断 `status: "met"`（触发 `illegal_claim_met`）：
  - 覆盖产品未交付、原生矩阵复算失败、存在缺件排除模型、或存在声明/TIDAS 引用与解析冲突；
  - 存在企业级 `S3`/`SU` 缺陷，或关联方面存在 `S3`/`SU` 缺陷或直接冲突（`conflict`）（次要 `S0–S2` 非冲突缺口不连坐阻断）；
  - 关联标准存在前提冲突、规范冲突或 PEF 研究级范围限制（`E1` 分摊/推算跨口径词义差异单列提示，不按虚标硬冲突阻断）；
  - 关联嵌入计算失败或存在物理/对账冲突；
  - 比较型主张缺少同范围、同单位、方向支持原话的复算，或同范围区间跨零/不可行/情景未定/翻转点可达/配对存在翻转或平局；
  - 缺少正向已核实证据（`facts` 为空或关联方面缺少针对覆盖产品的 `verified` 发现）；
  - 映射标准全部仅为 `scope_only` 或未实质评估（须判 `scope_only` 或 `conditional`）。

### 3. 硬不变量 3：离线报告独立反向回读核验（`bin/lca-eval verify`）
- 独立解析全部 3 册 HTML、3 册 Markdown、6 张标准化 CSV、`remediation_backlog.json`、`evidence/record.json` 内部科学不变量、双向定位锚点及 `manifest.json` SHA-256 指纹，同时拦截封存前渲染失真与封存后手工篡改。

---

## 五、两套产出定位：面向人类阅读的报告/看板 + 面向机器审计的证据底账

每次 `bin/lca-eval report <study>` 在独立版次目录生成一套离线可复核的评测套装，严格服务两类不同读者：
- **给人看的科学结论视图**：先交代企业生产特征、学到了什么物理认识、哪些结论稳健可用、哪些地方算歪了（现行 3 册 HTML/Markdown 报告，后续可按人类报告模板接入专门的科学看板视图，共用同一份已核验底账）；
- **给机器审计的证据底账**：`evidence/record.json`、`remediation_backlog.json`、6 张标准化 CSV、`locations.html`/`replay.html` 与 `manifest.json`（全量 SHA-256 封存与双向回链，保证零失真可复核）。

1. **三册统一报告（HTML + SVG + Markdown，正文科学认识、附录底账）**
   - **第 1 册 · 研究结论与适用范围**：`index.html` / `report.md`（正文先呈现“这份研究能说明什么”核心认识综述、主要产品基线复算总览与交付声明核验边界；附录收拢交付分母、六大评价方面态势、五类标准对标汇总、实质缺口与下一版补强清单及 CSV 链接）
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

## 六、对照交付与查看研究快照

- 用 `diff` 判断两次交付的差异来自模型、原件还是两者。它分别列出交付版本和评测器版本，只在单位、需求量和方法一致时算差额，并显示六方面、标准、整改项和主张的变化。两次研究都须用当前评测器完成。
- 用 `archive` 查看指定研究的底稿快照与报告列表。要按新规则重评同一交付，另取研究代号执行 `intake`。复核原结论则按[历史版本索引](archive/README.md)回到原版本。

---

## 七、Layer 3 方法评价工作台（v10，`lca-bench-method/3`）

[研究者](../.agents/skills/lca-benchmark/SKILL.md)从真实委托、L2 成果与决策记录出发，自主选择问题和证据，直接从单次运行内的决策与自检记录评价迭代纠错（不再虚设跨版本“第 2 列纵向演进”）。[评委](../.agents/skills/lca-benchmark-judge/SKILL.md)独立形成无分判断，再按[冻结五档量表](../.agents/skills/lca-benchmark/references/rubric.md)（`0–4` + `U`/`N/A`，无小数与紧邻档）给出一次执行的整体评价。[比较与综合](../.agents/skills/lca-benchmark-comparison/SKILL.md)等所有单评核验完成后再开始，允许胜、负、实质相当、各有优势、证据不足，不强行排名；R11 以查明更多科学事实、发现共同盲区和遗漏证据为主要目的，不以挑错数量评价方法；Bradley-Terry 降为可选探索统计（`--exploratory-bt`），不作为小样本核心结论。

Python 核对材料、复算、匿名处理、封存和出表。它不从标签推算分数，不把诊断或观察折成分数，也不按分差判胜。`U`、`N/A` 和 `unreviewed` 保留原义。

| 子命令 | 用途与关键护栏 |
|---|---|
| `bench assemble-view` | 独立核验 L2 报告，照录委托，生成匿名只读材料、原件索引和完整 L2 导航。映射另存，准备者复核残留身份线索。新委托默认使用现行 `lca-bench-method/3` 协议，明确声明旧协议或旧量表会被拒绝。 |
| `bench redact-view` | 对已有匿名视图执行受控二次脱敏（追加 `--redact` 标识词，保护物理单位与纯数值）或重编中性代号（`--case-id` / `--run-id` / `--method-alias`），自动校验科学值保真并同步重算 `evidence_index.json` 与全部 `visible_files` 的 SHA-256 摘要，原子输出新版视图与派生私有映射（绝不覆盖父视图或父映射）。 |
| `bench supplement-view` | 受控处理研究者对未引用原件/完整矩阵/历史的补查申请，沿用显式/自动标识词表完成脱敏后生成新视图版次（保留已锁父视图）；未授权或不可获得时记录缺失范围与 R11 提示，不阻断其余可完成判断。 |
| `bench lock-basis` | 核验视图，检查 `#overall` 非空和研究稿无预打分，锁定研究、依据、脚本清单、量表摘要和修订关系。用 `--judge-package-out` 生成独立交接包。 |
| `bench check` | 按 `lca-bench-check/4` 核对五档整数 `overall`（拒绝小数与邻档字段）、5 项非数值诊断、观察、依据引用、材料摘要、时序与独立性记录。使用 `--formal` 时必须附带匿名视图并完整交代覆盖情况。 |
| `bench seal` | 强制要求附带已验证匿名 L2 视图并通过 `--formal` 检查，对齐 `edition_id` 与协议三元组，原子写入不可变新封存版次（绝不覆盖已有目录），生成全量 SHA-256 `manifest.json` 并自动执行独立回读。 |
| `bench verify` | 独立从磁盘回读核验封存方法包（`--kind method`）、比较包（`comparison`，核验 `scope_status`、`compared_questions`、可选 `pairwise_outcomes` 五态与 `r11_discoveries`、禁挑错计分、禁自比较与跨协议混比）、跨案例综合包（`synthesis`）或动态 BAE 候选（`bae`）。 |
| `bench tabulate` | 逐版核验封存清单，防止同一评委重复计数，自动输出科学正文优先、评分置入附录的 `benchmark_report.html`、`benchmark_summary.md` 与明细 CSV（含可选 `pairwise_outcomes.csv`）。可选 `--exploratory-bt` 仅作探索统计，默认关闭。旧协议、未封存记录和核验失败的材料均不能出表。 |
| `bench drivers` / `collateral-diff` | 保留为自选 Layer 1 确定性计算算子（主张驱动反算、建模/抽样自反探针与确有两版交付时的跨版伴随偏移）。 |

### 主持一次方法评审

冻结委托时仅照录真实发生过的委托条款，记录 `protocol: "lca-bench-method/3"`、`rubric_version: "lca-method-rubric/3.0"`、`scope_status`（`products`、`claims`、`indicators` 各自标注 `specified | open | unknown`；`specified` 维必须非空并保留原 ID，`open`/`unknown` 维如实留空、严禁评测方事后补造产品或主张清单）、用途、功能单位、边界、资源和 `info_cutoff`。真实名称和映射只由准备者掌握。核对可见文件全集、单位和数值，人工再查未知别名及文风线索。附件默认 `source_document`，文件获准查阅不代表其中每句都已核实。

1. 研究者从匿名委托、三册、表、底稿与获准原件出发，开放首读并合并回溯 L2 成果审计与独立决策记录（首次接触材料时不预看量表与旧分）。先提炼值得核实的科学判断，直接考察运行内部的调研、自检、纠错与落地情况，再按模板查漏；严格区分 `已核实事实 / 条件推断 / 待验证假说`，并区隔外部给定约束与原方法自主选择。交付 `research.md`，再按[模板](../.agents/skills/lca-benchmark/references/templates.md)写无分数 `assessment_basis.md`（在 `{#overall}` 内按四小节防过度压缩结构组织，并在 `{#coverage}` 或单源 `evidence/coverage_index.json` 完成 L2 重要事项清点且二者零冲突）。
2. 主持者锁定依据，只将交接包、同版只读匿名视图和 [Judge 指引](../.agents/skills/lca-benchmark-judge/SKILL.md)交给独立新会话。Judge 先直读 L2 与原件以及完整 `research.md`，质疑研究者并严审事实与假说边界（严禁以待验证假说扣分），先形成无分数科学判断副本。保存无分稿后，主持者另交五档量表与模板，评委再映射到 `lca-method-rubric/3.0`，写出**正文写科学认识、附录放五档评分（`0–4`）与五项能力定性诊断及工程记录**的 `method_review.md` 与 `scores.json`。多位 Judge 分别写 `judges/<id>/`，互不见稿。`U`、`N/A` 与草稿 `unreviewed` 分开保存、零折算。
3. 时间顺序和摘要仅验证制品。当前最高披露为 `declared_independent`。同会话探索标 `same_context`，工程模拟另标 `simulation: true`，两者都不参加独立双评统计。单 Run 双评仅记五档差与诊断一致数（绝不算 κ），跨案五档线性加权 κ 仅在独立案例数 ≥ 2 时按每案至多一组独立配对计算。历史盲评走 SDK `build_blind_decision_view` → `lock_blind_decision_record` → `verify_blind_decision_lock`。泄漏审计 `audit_directory_for_identity_leaks` 仅对合法 `lca-bench-scores/1` 中的 `judge_model` 元数据豁免同名模型词误报。

### 补查和追溯

先查 `evidence/evidence_index.json`。在 `items` 中按 `rel` 阅读获准原件或节选，留意 `clean_mode`。视图把 L2 已登记、未随报告打包的材料列在 `requestable`。研究者可按匿名编号申请。权限不足或材料不可得时，查 `view_manifest.json` 的 `unavailable_evidence_requests`。隔离材料不进入申请目录。

准备者核对可披露范围，已获准的材料可在首次分发前补齐。SDK 的 `extra_attachments` 只接收准备者已核准的材料，明确标为未授权的附件会被拒绝。下例为仅准备者可见的 `requests.json`，用真实申请编号与原 L2 研究目录替换示意值。正文交付前核对原件摘要。未获准填 `false`，其他新增材料仍可按 `src` 和 `label` 提交。分别写清原研究、L2 和 L3 在何时能看到哪些材料。

```json
[{"doc_alias":"UNPACKAGED_004","authorized":true,"study_dir":"path/to/study"}]
```

保留父版视图与封存目录，使用新视图与新工作目录编写修订研究。以下目录都是示意，`b1`、`b2` 为同级封存目录（修订在 `--affected-aspect` 中填 `overall`，并在 `diff-summary` 与 `rationale` 中区隔具体能力诊断与发现）。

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

比较必须在全部参与单方法版次完成独立评审并封存核验之后开展，采用先物理遮分比底账与 R11 信息池化、再揭分对照原评与能力诊断的两阶段顺序。比较研究者写 `comparison.md` 和 `comparison.json`（推荐填写 UTC `compared_at`）：按 `common_commission.scope_status` 逐维保底（`specified` 维完整保留原冻结要求与显式别名映射，`open`/`unknown` 维强制提供非空 `compared_questions` 防空壳比较），可在 `pairwise_outcomes[]` 记录五种非强制两两结果（`run_a_better` / `run_b_better` / `substantially_equivalent` / `mixed_strengths` / `insufficient_evidence`），在 `r11_discoveries[]` 与 `shared_blind_spots[]` 记录查明的科学事实、共同盲区与遗漏证据（严禁以挑错数评价方法）。用 SDK `seal_comparison_bundle(Path("comparison"), base_dir=Path("."))` 绑定比较正文与版次摘要，执行 `bench verify comparison --kind comparison --base-dir .` 回读。跨案例综合（`synthesis.md` + `synthesis.json`）须覆盖 ≥ 2 个同协议已核验独立案例，将先导/开发案例与正式批次明确分开，**严禁计算企业均分**。`bench tabulate` 的 JSON 清单示例为 `{"protocol":"lca-bench-method/3","editions":["b1","b2"]}`，附比较时另列 `comparisons`；如需探索性 Bradley-Terry 统计可显式加 `--exploratory-bt`（默认关闭，不作小样本核心结论）。

**如何读出表与研究分母**

- `benchmark_report.html` 与 `benchmark_summary.md` 均以跨方法科学比较结论、R11 信息池化发现与用途边界为正文，将五档单评分数、五项能力诊断与一致性表置入附录。
- `original_method_scores.csv` 和 `calibrated_revisions.csv` 分列原评与修订，记录五档整数 `overall_score`（无小数与邻档列），缺测时见 `overall_status_basis`。`pairwise_outcomes.csv` 逐对保留非强制两两比较结论与科学依据。
- `capability_diagnostics.csv` 和 `observation_evidence.csv` 保留各版原始条目，两表的 `in_original_summary` 标明是否进入原评统计。`observations_summary.csv` 仅统计非模拟、声明独立的原评。
- `inter_rater_summary.csv` 有配对时出表，按相同 Judge 对与同方法配置分层计算五档线性加权 κ（单 Run 不算 κ）。
- `make demo-l3` 以 `same_context` 和 `simulation: true` 演示完整五档流程与出表。

### 识别现行结果

[版本定义](../evaluation/versions.py)集中记录 L2 评测器 `7.3.0` 和 L3 程序 `10.0.0`。L3 清单的 `protocol` 必须是 `lca-bench-method/3`，量表为 `lca-method-rubric/3.0`，核验策略为 `lca-bench-check/4`。新组装匿名视图、`bench redact-view`/`supplement-view`/`lock-basis`/`check`/`seal` 均严格要求当前 L2 `7.3.0` 与 L3 `/3`；已封存版次在只读 `bench verify` 与 `bench tabulate` 中兼容 `7.1.0`、`7.2.0` 与 `7.3.0` L2 视图（并在 CSV 中记录 `l2_evaluator_version`）。`schema` 单独标记文件格式，不要手改这些字段。

新委托可以省略 `--protocol`，也可以明确写 `--protocol lca-bench-method/3`。SDK 可读取 `CURRENT_PROTOCOL`。`--rubric-file` 只接受与冻结量表逐字节一致的副本。**历史 `/1` 与 `/2`（13 档）研究材料完整保留，复核时取出[原 Git 提交](archive/README.md)；按新五档量表重评须重新绑定无分数依据并独立评分，严禁直接换算旧分或混入当前统计。**
