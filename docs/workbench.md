# LCA 数据质量评测与 B³AE 科学基准工作台指南（v7.1 / v8）

本工作台整合三层能力：Layer 1 确定性矩阵/算子与防穿越隔离底座、Layer 2 主体中立数据质量盲评（`EVALUATOR_VERSION = 7.1.0`）以及 Layer 3 B³AE 跨方法科学基准（`BENCHMARK_VERSION = 8.0.0`，已承接原归档研究仓 `tiangong-lca-research`）。无论待评数据集由人类咨询团队、企业 ESG 团队还是 AI 代理产出，Layer 2 均执行一致的**六大评价方面（Ⅰ–Ⅵ）× 国际/国家权威标准**、原生技术矩阵复算、三项科学硬不变量与反向回读核验；Layer 3 则在物理隔离三视图上独立评估方法本身的认识论决策质量、纵向迭代效应与跨方法主张对齐度。

> **v7 架构演进说明**：v7 已彻底废除旧版自创 `L1–L4` / `V1–V4` 分级与 `verdicts` / `lifecycle_audit` 结构，改以**六大评价方面（Ⅰ–Ⅵ）直接映射国际/国家权威标准**、客观核验生产自声明主张（`declared_claims`），并导出可直接驱动下一版本迭代的 `remediation_backlog.json` 与 6 张标准化分析 CSV。历史 v6 / v5 研究保持只读归档，可通过 `archive` 无损查阅。

---

## 一、六大评价方面（Ⅰ–Ⅵ）× 权威标准架构与两文件轻契约

工作台围绕每个冻结研究在 `.local/studies/<study_id>/`（`schema: "lca-eval-study/7"`）下管理不可变证据副本与版本化底稿，核心评审契约仅需两份结构化 JSON：

### 1. `evaluation.json`（`schema: "lca-eval/7"`，客观数据质量评测底稿）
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

### 1. 硬不变量 1：事实—标准前提自动对账（`evaluation/standards_eval.py`）
- `facts` 中核实的原件事实（如 `allocated_by_*`、`unmetered_shared`、`unverified_*`、`engineering_estimate`、`industry_proxy`、`missing`、`unknown`，以及与生产宣称证据层级 `evidence_level_claimed` `E1–E5` 的对照）由程序自动与 PEF/EPA/ILCD/ecoinvent 原卡前提对账，标记三态 `premise_status`（`conflict` / `no_conflict_found` / `unverified`）并保留原卡 + 条件重算双结果。
- **非豁免根因路由（`root_cause`）**：所有事实、发现、标准条目与整改项均可标记根因分类——`foreground_evidence_gap`（前景一手凭证缺失）、`foreground_modeling_error`（前景建模/计算错误）、`background_db_gap`（背景数据库缺失/失配）或 `unspecified`。**硬铁律：`background_db_gap` 仅用于指引下一版整改归口，绝不豁免、削弱或屏蔽任何客观标准扣分、前提冲突、整改清单收录或主张阻断。**

### 2. 硬不变量 2：标准与 `declared_claims` 完整性守门（`evaluation/audit_check.py`）
- 硬性拒绝旧版 `verdicts`（`L1–L4`）与 `lifecycle_audit` 字段。
- 冻结的 `intake.declared_claims` 原文一字不得篡改、产品范围不得删减、比较方向不得反转；存在未作答冻结主张或缺失标准家族说明时，检查状态自动锁定为 `draft`。
- 存在以下任一情形时（对 `background_db_gap` **零豁免**），程序硬性阻断 `status: "met"`（触发 `illegal_claim_met`）：
  - 覆盖产品未交付、原生矩阵复算失败、存在缺件排除模型、或存在声明/TIDAS 引用与解析冲突；
  - 存在企业级 `S3` 缺陷，或关联方面存在 `S3` 缺陷或未解决缺口/冲突（`omitted`/`missing`/`incomplete`/`conflict`）；
  - 关联标准/方面存在前提冲突、规范冲突或 PEF 研究级范围限制；
  - 关联嵌入计算失败或存在物理/对账冲突；
  - 比较型主张缺少覆盖全部待比产品的定量稳健性复算，或区间跨零/不可行/情景未定/翻转点可达/配对存在翻转或平局；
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

## 七、Layer 3 B³AE 跨方法科学基准薄工具组（`bin/lca-eval bench` · v8）

Layer 3 位于 `evaluation/benchmark/`，坚持极薄确定性定位：Python 只负责矩阵反算、物理隔离锁与无畸变汇总，科学裁决与个案深挖由独立自主 Judge（遵循 `.agents/skills/lca-benchmark-judge/SKILL.md`）配合一次性复算脚本完成。三视图构建函数（`build_discovery_view` / `build_ex_ante_view` / `build_ex_post_view`）与换引检测（`detect_ref_swaps_without_value_change`）通过 Python API 调用，`bin/lca-eval bench` 保持 5 条薄子命令：

| 子命令 | 用途与关键护栏 |
|---|---|
| `bench drivers` | 反算 5 类主张形式（`level` / `hotspot` / `abs_delta` / `rel_delta` / `ranking`）的精确驱动权重与翻转临界值；加 `--reflexivity` 输出 1:1 传递边方差、双侧流深度与配对漂移（真实 `prepared.json` 缺少不确定度字段时诚实标注 `not_observable_in_prepared` 与 `None`）。 |
| `bench collateral-diff` | 全模型 × 全轴跨版本伴随偏移求差，区分声明修改范围与未说明伴随偏移，并统计位一致保留模型数（`prepared_sha256`）。 |
| `bench lock-ex-ante` | 强校验 `ex_ante.json` 结构、3 条跨边不变量枚举、必填 `judgment_basis_scope`、可观测边界（`U`/`N/A`）与 `view_manifest.json` 引用存在性，随后写入只读 SHA-256 锁（`ex_ante.lock.json`）。 |
| `bench verify-ex-post` | 核验 Ex-Ante 未被篡改、纵向三联量与信息冲突处理合法枚举、主张形式合法性、规则 `R11`（`single_run`/`temporal` 无外部反查禁止自签 `appropriately_bounded`/`missed_available_evidence`）、引用存在性与复算脚本 SHA-256。 |
| `bench tabulate` | 由已核验 SQ 清单生成透明 0–1 论文主表与诊断表（将无畸变的单轮核心 `L3 Core (Claim+Decision)` 与 `Iteration` / `L3 Full` 分列；按 `artifact_only` vs `artifact_and_trace` 分层报告 `Decision`；在 `(case_id, root_issue_id)` 根因聚类上执行 `Claim > Decision > Iteration` 成对比较）。 |
