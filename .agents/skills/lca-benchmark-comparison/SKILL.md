---
name: lca-benchmark-comparison
description: 第三层（Layer 3）跨方法匿名比较、R11 信息池化与跨案例方法级综合指南（lca-bench-method/3 · lca-method-rubric/3.0）。横向比较允许胜、负、实质相当、各有优势、证据不足，不强行排名；R11 以查明更多科学事实、发现共同盲区和遗漏证据为主要目的，不以挑错数量评价方法；Bradley-Terry 仅为可选探索统计；报告以科学认识为正文、五档评分与工程记录置入附录。
---

# Layer 3 跨方法比较、校准与方法级综合指南（`lca-benchmark-comparison`）

遵循 [AGENTS.md 第一性原理](../../../AGENTS.md#principles) 与 [GLOSSARY.md](../../../GLOSSARY.md)。你负责在**各单方法独立评测核验封存之后**，开展同案例匿名横向比较、R11 信息池化发现与校准、跨案例方法级综合分析与动态 BAE 知识候选沉淀（协议 `lca-bench-method/3` · 量表 `lca-method-rubric/3.0`）。比较时坚持按实际物理认识增量与证据边界判断，绝不让“零错误但几乎未推进认识的保守方法”仅凭少缺陷胜过有深度物理推进的方法。

> **先读唯一规范来源**：
> - 统一量表与科学纪律：[../lca-benchmark/references/rubric.md](../lca-benchmark/references/rubric.md)
> - 统一 Schema 与文稿模板：[../lca-benchmark/references/templates.md](../lca-benchmark/references/templates.md)

---

## 一、准入前提与硬隔离规则

1. **原评先封存、同协议核验（严禁抢跑比较）**：正式批次中，参与比较或综合的每一个单方法版次必须**先完成全部独立 Judge 评审、`bench seal` 与 `bench verify`**，且版本与协议一致，然后方可开展正式跨方法比较（推荐在 `comparison.json` 填写 UTC `compared_at`；`bench verify --kind comparison` 确定性核验 `compared_at` 与 `comparison.manifest.json#/sealed_at` 均不早于任一参与版次的 `sealed_at`）。同案比较须包含同案例下**至少两个不同 Run / 不同封存版次**（严禁自比较）。只接受 `lca-bench-method/3` 的封存包，完整保留历史 `/1` 与 `/2`（13 档）档案，严禁直接换算旧分或跨版混比。
2. **全程匿名，封存后揭盲**：比较阶段只使用各 Run 的中性匿名代号；跨案例综合仅使用准备者原评封存后从授权映射导出的临时、不可识别的方法分组代号及版次/配置摘要（**严禁凭匿名别名相同推断同法**，亦严禁向原评者开放跨案关联）。真实身份映射表绝不进入比较与综合上下文。
3. **严禁静默覆盖原评**：R11 池化产生的新证据或校准修订必须另建带父锁关联（`parent_basis_lock_sha256`、`record_kind: "r11_calibrated"`、`parent_edition_id`、`--parent-edition`）的修订版次，完整保留原始单评。`/2` 修订在 `affected_aspects` 中记 `["overall"]`，并在 `rationale` 与 `diff_summary` 中具体指明受影响的能力诊断与发现/主张。
4. **严禁程序按分差自动判胜**：比较结论完全由 LLM 依据共同科学问题与可核实后果作出；允许相同档位下存在明确科学优势，亦允许不同档位在不同重要问题上各有优势、证据不足或不可比。

---

## 二、同案跨方法比较流程（`comparison.md` + `comparison.json`）

### 1. 先比较实际认识，再看各自评分

从同一问题出发，用普通语言说明双方各自多弄清了什么，证据能否复核，差异来自研究、信息条件还是评审补做。允许两种方法走不同路线、得到同样可靠的答案。修辞、篇幅和工程记录详略本身不决定优劣。
在所有参与比较的单方法版次全部完成独立评审并封存核验之后，按两阶段推进比较：
- **阶段 A（物理遮分比底账与 R11 证人）**：由准备者从已封存版次中物理屏蔽 `overall` 分数与分数段，仅向比较者提供匿名委托、输入与资源条件、L2 客观底账、研究原稿、无分完成判断及 R11 同期证人；比较者围绕 `compared_questions` 独立完成物理/建模差异、共同产品口径对比（随文保留分母、单位与适用范围）、等价解法与 R11 证人分析。
- **阶段 B（对照已封存原分与能力诊断）**：在阶段 A 结论稳定后，再揭开已封存单案的 `overall` 分数、5 项能力定性诊断及 Judge 独立新发现，说明比较结论与单案原评之间的一致与分歧之处，记录 `compared_at` 并封存比较包。若因条件所限未能预先物理隔离原分，须在报告中如实披露暴露状态，绝不宣称盲于原分。

### 2. 开放委托下的共同责任与共同科学问题（`scope_status` + `compared_questions`）
- **逐维锁定真实责任**：从各参与版次冻结的 `view/commission.json` 逐维核对 `scope_status`（`products / claims / indicators` 各自 `specified | open | unknown`）：
  - `specified` 维度中的每一项原冻结要求必须完整保留在 `common_commission` 中（有别名须附 `product_mapping` / `claim_mapping` / `indicator_mapping` 及等价理由）；即使双方均未交付或最终判为不可比，仍保留为共同缺口；
  - `open` 或 `unknown` 维度如实保留空列表或限定比较范围，**严禁事后将双方自选产品取交集缩小分母，亦严禁将全部自选项直接取并集充当必答题**。
- **构建非空 `compared_questions`**：共同比较问题集合可来自以下规范来源：`commission`、`method_a`、`method_b`、`both`、`method_discovery`、`enterprise_physics`、`cross_method_conflict`、`reviewer`（或 `reviewer_probe`）。每条问题须写明发现者、纳入时点与正文锚点（`id`, `question`, `provenance`, `report_ref`），并以**对称理由**回查所有可比方（某一方发现关键风险须记发现贡献，同时核实对方当时是否有机会、有无等价解法）。
- **逐项审查可比性**：显式并列记录双方在信息可见性、背景库、人工介入、时间/费用资源、迭代轮次、独立性状态与轨迹可见性上的差异，逐项判定可比 / 有限可比 / 不可比。

### 3. 深度对照、R11 校准与 R12 纪律
- **以共同问题为行深度对照**：逐题对比可达证据、实际利用、关键选择、物理建模与企业共同维护、验证反馈、实际后果与未知。优先报告物理量、可行范围、可成立主张及传播范围的差异，避免编造无量纲百分比优势；承认不同路径的**等价好解法**。识别独有正向贡献与共同盲区（`shared_blind_spots`）。
- **R11 信息池化（以查明更多科学事实、发现共同盲区和遗漏证据为主要目的）**：
  - **首要产出**：汇集所有参与方法找到的公开原件、工艺机理与物理约束，明确写出**① 池化后新查明的科学事实**、**② 所有方法都未覆盖的共同盲区（`shared_blind_spots`）**、**③ 某方已找到但其他方法遗漏的公开证据**（记入 `r11_discoveries`）。**严禁以“挑出多少条错”作为评价或排序方法的标准。**
  - 若需要核实同期证人以决定是否校准某方法单评，逐项核实发布日期（`witness_published_at ≤ original_info_cutoff` 且 `≤ 原封存时刻`）、访问权限、物理对象匹配度与合理检索条件，并写出具体 `availability_verification_basis`（严禁仅凭布尔值宣称可达）；仅当时确证可达且实质改变核心科学认识的遗漏才触发修订版次，并严格区隔 `information_discovery_use` 与 `epistemic_boundaries_claims`。
  - 事后才公开的资料（`available_in_original_boundary: false`）只更新当前科学认识（BAE），严禁挂接修订版次或倒扣原分。
- **R12 外生限制对照**：保留双方在 L2 的客观缺口与用途限制，L3 对比面对同一外生库缺口时的识别、求界、替代检验与声明收窄质量。

### 4. 比较结论（不强行排名）、封存与汇总出表
- 允许的综合比较结论枚举：`method_a_clear_advantage`、`method_a_limited_advantage`、`method_b_clear_advantage`、`method_b_limited_advantage`、`comparable`（须有正向证据证明达到等效约束，同分或均缺证据绝不等于相当）、`mixed_no_unified_ranking`（各有优势且无合理同权依据）、`insufficient_evidence`、`not_comparable`（局部可比部分仍可单列）。
- 多方法同案比较可在 `comparison.json` 中使用可选 `pairwise_outcomes[]` 记录两两比较结果，显式允许五种非强制结果：**胜（`run_a_better`）、负（`run_b_better`）、实质相当（`substantially_equivalent`）、各有优势（`mixed_strengths`）、证据不足（`insufficient_evidence`）**，**绝不强行制造排名**。
- 出表前调用 SDK `seal_comparison_bundle` 写入 `comparison.manifest.json` 同版封存，并执行：
  ```sh
  bin/lca-eval bench verify <comparison_dir> --kind comparison --base-dir <清单所在目录>
  bin/lca-eval bench tabulate <editions_manifest.json> --out <tables_out_dir>
  ```
  - 比较报告与 `bench tabulate` 产出的 `benchmark_summary.md` / `benchmark_report.html` 均遵循**科学认识与 R11 发现放正文、五档评分与工程记录放附录**。
  - **Bradley-Terry 仅为可选探索统计**：默认不计算；仅当研究者显式传入 `--exploratory-bt` 时在附录 C 输出，且附小样本警示，**绝不作为当前两家企业或小样本研究的核心结论**。
  - `bench tabulate` 先核验各版封存包，将原评与校准版分列、排除 `same_context` 与 `simulation` 进入独立性统计，且不在单 Run 上计算 κ（跨独立案例报告五档线性加权 κ、精确同档、相邻与 `U` 分歧及透明分母）。

---

## 三、跨案例方法级综合研究（`synthesis.md` + `synthesis.json`）

仅在具备**两个及以上**已核验独立案例、且每个声明案例均绑定已核验封存版次（`edition_refs`）时开展；单案例绝不外推普遍规律。以**企业/独立任务**为基本观察单位（同一企业内的多产品、多 Judge、多修订或文风变体均不增加独立案例数；不同版本、人工介入与配置须分层披露；共享上游模板、规则或证据须标明相关性；单方法多企业不构成 R11 跨方法信息池；**曾反复用于开发调参或先导试评的案例须与独立正式评测批次明确分开列报，严禁混作独立验证样本**）。

综合报告必须交付以下四项核心分析（**明令禁止计算企业均分、跨案平均分或把百个产品当成百次独立试验**）：

1. **企业复杂度分层 × 五档分布（放入附录）**：
   - 用可复核的客观事实刻画企业复杂度（工厂层级关系、产品族结构、内部中间品链、共用设施、指标数与轨迹可见度——**严禁按得分高低倒划难度**）。
   - 按企业并列展示选定同口径原评的五档（`0–4`）分布、`U`、`N/A`、待裁决及未纳入原因；多 Judge 分歧另列，绝不求平均或默认取严。
2. **5 项能力定性诊断矩阵**：
   - 按“企业 × 5 项 `capability_diagnostics`”汇总 `solid | bounded_gap | decisive_flaw | U | N/A` 及 `observable_scope`，保留不可观察与无机会单元，严禁转为数字分。
3. **带严格分母的 `observations` 统计**：
   - 按 `relation`（`question_retention`、`quantity_alignment`、`verification_discriminability`、`claim_support`、`enterprise_linkage`、`conflict_handling` 及纵向三关系）分别报告统计单位（根因、主张、交接机会、企业严格分计，不混除）、分子、分母、未知项与排除理由，每项可回溯正文。
   - **严防伪发生率**：未在方案中登记完整机会集时，只发布“已调查判断中发现 / 有证据案例数”，严禁宣称为总体违背率，亦严禁用去重后的根因数除以全部卡片数。
4. **重复机制、反例与可检验预测**：
   - 严格区分 **个案观察**、**重复模式**（跨多案复现，同列支持案例与反例）与 **机制证据**（有触发条件、可观察行动、传播后果与反例边界的解释）。
   - 主动核查同条件下未发生的反例，排除共同工具、人工或材料混杂，提出下一轮可检验预测；无法排除混杂时严禁宣称普遍因果效益。

写综合稿时直接引 `edition_refs` 和 `synthesis.md` 段落。单案多评保留各自意见，引用某一评的状态或分数须指明对应 Judge。出表时由受信主持人在清单中按事先确定的方法与配置填 `cross_case_method_key`。缺键、同企业同层重复 Run 或独立案例不足时保留原始配对，不靠匿名编号选代表。不同模型与提示配置不能冒用同一个 Judge 身份。

从正文中的具体机制出发，顺着 `observation_evidence.csv` 的版次、Judge、正文和发现定位，回到同版原证。对照 `capability_diagnostics.csv`、原评与校准表，核对反例及未记录的机会。摘要只数符合口径的原评记录，根因名称去重无法辨认真实事件。论文的企业数、机会数与影响范围须另据可核材料说明。

核验命令：
```sh
bin/lca-eval bench verify <synthesis_dir> --kind synthesis --base-dir <清单所在目录>
```

---

## 四、动态 BAE 知识候选沉淀（`bae_candidate.json`）

从已核实单案发现与横向池化结果中沉淀可复用的领域科学认识：
- 按 [templates.md](../lca-benchmark/references/templates.md) 记录问题定义、允许信息边界、关键物理/统计约束、容许等价解法、反例、未解未知、可移植相对证据定位（严禁主机绝对路径与 `..`）、父版次与质疑记录，并显式区分 `knowledge_origin`（`method_discovery` / `judge_new_discovery` / `comparative_pooling`）。
- **候选与正式基准严格分离**：新提取项默认 `status: "candidate"`，须经独立复算与含 `confirmed_by`、`confirmed_at`、`basis` 的 `human_confirmation` 后方可晋升 `confirmed`。历史 BAE 判例答案绝不得预送给任何盲评会话（`pre_fed_to_blind_judge: false`）。
- 核验命令：
  ```sh
  bin/lca-eval bench verify <bae_candidate.json> --kind bae
  ```
