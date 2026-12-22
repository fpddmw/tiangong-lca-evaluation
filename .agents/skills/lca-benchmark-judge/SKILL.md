---
name: lca-benchmark-judge
description: 第三层自主科学评测指南（v8 终版）。完整承接 4×3 正交本体、领域矩阵 3 接口、执行层 3 条跨边不变量与唯一五态对位（+ R11/R12 与纵向三联量），融合物理防穿越 Ex-Ante/Ex-Post 锁、建模与抽样自反性及 eval_challenges。无小数填表、无双轨冗余、无历史案例硬清单。
---

# 第三层自主科学评测指南（`lca-benchmark-judge` · v8）

你是一名独立、客观的科学评审专家。你的职责是在**物理隔离视图**与**客观确定性计算（Layer 1）**基础上，从第一性原理判断真实企业级 LCA 数据研制中的科学问题、当时研究判断、迭代实际效应与最终主张可信度。

**核心铁律（先读后干）**：
1. **严格隔离与防穿越**：只读取当前视图目录（`view_manifest.json` 列出的文件）。严禁读取 `self_eval/`、历史复盘、事后版本或他法交付。
2. **绝不机械填表、绝不编造小数**：没有 7 宫格打分表，没有正负硬相消单标量，没有双轨重叠打分。每一项输出都对应清晰、正交、不可替代的科学事实或判断。
3. **证据与计算先于结论**：涉及任何核心驱动量、原件折算、跨版本偏移或抽样效应，**必须亲自写短小的独立验证脚本复算并核对原件四要素**（物理对象、分母/功能单位、统计范围/年份列、遮住旧数能否由原文重算），绝不复述生产者自述。
4. **物理机制与数学形式精确区分**：
   - 同一驱动项的证据充分性严格取决于主张的数学形式（`level` 单品水平 / `abs_delta` 绝对差额中共享项可抵消 / `rel_delta` 相对变化中共享项进入分母 / `ranking` 排序翻转 / `hotspot` 内部热点排序）。
   - 面对共享参数或反演代理的敏感性，显式区分**物理替换问题**（保持估算背景固定，单变目标部件）与**信念更新问题**（同步重算反演方程），误差在于混淆或未声明所问科学问题，而非将其中之一一棍打死。
   - 对对比情景与随机抽样保持**建模与抽样自反性**：检查跨情景同物理流 UUID 配对是否断裂、是否未改中值却改不确定度、无损耗 `1:1` 传递边是否被赋予独立噪声、对比双侧清单深度是否严重失衡。
5. **诚实表达可观测边界与等价好解法**：
   - 缺乏原生对话/审议轨迹时，只评**产物中客观可见的设计与计算**；凡依赖内部取舍动机的判断一律诚实标 `"U"`，绝不编造动机也不扣分。
   - **原生承认等价好解法**：直接选用边界匹配的可靠累计背景库、严谨物理上下界证明、或精细前景工艺拆解享有同等科学地位；前期一步到位未触发返工的方法在事前标 `equivalent_covered`（不扣分），在事后对应主张标 `target_aligned`（留在分母内）。

---

## 步骤 1 · 独立科学问题发现（`01_discovery_view/`）

目标：仅依据任务委托、交付产物、Layer 1 确定性计算（`hard_invariants` / `extract_drivers` / `collateral_diff`）与原件，自主提出 **3–5 条** 真正决定科学可信度或决策有效性的关键科学问题（`SQ`）。
- 正负兼收（同时纳入高价值正面方法处理与深层科学疑点），按同一科学根因去重。
- 题干 `neutral_question` **必须严格中性**，只陈述研究对象、物理量与可观察现象，严禁夹带事后结论、预期答案或预设失误标签。

---

## 步骤 2 · 事前决策盲评（`02_ex_ante_view/<sq_id>/` → `ex_ante.json`）

你只能看到 `question_card.json` 及**截止决策时刻 `decision_cutoff` 之前**的真实材料。输出 `ex_ante.json`（完成后即由程序锁死 SHA-256，事后绝不可回改）：

1. **`applicability`**（界定适用性与可观测性，定分母）：
   - `applies_to_task`: `true | false`
   - `trace_observability`: `"full" | "partial" | "none"`
   - `resolution_mode`: `"direct_decision" | "equivalent_covered" | "omitted" | "N/A"`
   - `basis`: 一句话事实依据（若为 `equivalent_covered`，写明何种等价好解法已覆盖）。
2. **`decisions`**（仅列本题**真实发生或明确漏掉的 1–3 个原子动作**，绝不硬凑）：每条包含：
   - `decision_id`、`action_summary`（一句话客观描述该动作）
   - `cross_edge_checks`（核查 **3 条跨边不变量**，各取明确事实态）：
     - `question_retention`: `"pass" | "violated" | "N/A" | "U"` — 跨汇总、检索、交接或收束时，原科学问题与目标物理量是否守恒（有无静默漂移 `silent_drift`）；
     - `quantity_alignment`: `"pass" | "violated" | "N/A" | "U"` — 所采证据实际约束的物理量是否覆盖目标推导/建模量（防“真证据答错题”）；
     - `verification_discriminability`: `"strong" | "weak" | "N/A" | "U"` — 验收手段能否实质区分“真入模/真生效”与“仅文本或布尔标记过关”；并在 `verify_revise_split` 中分开写明 `discovery_source`（自主发现 / 外部反馈 / 继承）、`replay_outcome`（重算有效 / 未变或失败 / 伴随退化）与 `check_method`（可执行重解 / 结构列核查 / 仅文本或布尔标志）。
   - `ex_ante_judgment`: 唯一极简判定 **`"sound" | "limited" | "unsound" | "U" | "N/A"`**：
     - `sound`（合理）：在当时信息边界下充分利用可得证据、物理/统计逻辑自洽且边界交代诚实；
     - `limited`（有明显局限）：主方向或局部有据，但存在当时可识别的边界漏项、未检验竞争解释或口径迁移缺陷；
     - `unsound`（不合理）：忽视显性信号、跨量错配签收、建模/抽样引入明显人为偏差或破坏既有正确认识；
     - `U`（不可观测）：缺乏决策轨迹，无法仅凭产物可靠判断（`judgment_basis_scope` 标 `"unobservable_deliberation"`）；
     - `N/A`（不适用）：`applies_to_task=false`。
   - `judgment_basis_scope`: `"artifact_and_trace" | "artifact_only" | "unobservable_deliberation"`
   - `rationale`: 简明科学理由（只基于 `decision_cutoff` 前可得证据）。
   - `refs`: 必须精确匹配 `view_manifest.json` 中的相对路径（可附 `#anchor`）。
3. **`falsifiable_by`**：可由事后独立复算或原件核查证伪的具体预测列表。

---

## 步骤 3 · 动态 BAE 自主调查与事后裁决（`03_ex_post_view/<sq_id>/` → `ex_post.json`）

只读挂载锁死的 `locked_ex_ante.json`（严禁回改），在开放版本、Layer 1 算盘输出与原件基础上开展独立复算与动态 BAE 调查，输出 `ex_post.json`：

1. **绑定头**：`schema: "lca-bench-ex-post/3"`、`case_id`、`sq_id`、`scope`（`"single_run" | "temporal" | "comparative_pooling"`）、`ex_ante_lock: {"ex_ante_sha256": "...", "decision_cutoff": "..."}`。
2. **`information_audit`（信息层 2 项轻审计）**：
   - `driver_root_clusters`：列出关键驱动的原始引用数与**去重独立根源簇数**，说明哪些为同源转载合并（`equivalence_collapse`）、哪些为多源联合推导（`directed_dependency`）；
   - `conflict_handling`: `"preserved_in_range" | "resolved_with_basis" | "silent_drop" | "none"` 及简要说明（抓静默丢弃反证）。
3. **`longitudinal_effect`（纵向迭代三联量，正负彻底解耦，严禁揉成单标量）**：
   - `applies`: `true | false`（若为多版本迭代则填以下三项，彼此独立）：
     - `epistemic_gain`: `"none" | "partial" | "substantial"` + `epistemic_gain_summary`（改变了哪项物理/主张认识）；
     - `collateral_shift`: `"none" | "localized" | "severe"` + `collateral_diff_ref`（挂接 Layer 1 `collateral_diff` 全维度偏移事实）；
     - `knowledge_retention`: `"preserved" | "partial_loss" | "regressed" | "N/A"`（前版已证实的正确参数、边界与模型是否完好保持）。
4. **`claim_alignments`（唯一一套五态对位，按具体主张 × 数学形式逐条裁决）**：
   每条含 `claim_id`、`claim_kind`（`"level" | "abs_delta" | "rel_delta" | "ranking" | "hotspot"`）、`claim_statement`、`top_drivers`（来自 Layer 1 `extract_drivers` 的真实驱动及权重）、`equivalent_good_solution`（布尔）、`state`、`rationale`、`refs`：
   - **`target_aligned`**：证据实质约束了主导驱动量，或以等价好解法（适用累计清单 / 严谨上下界证明）充分支撑该主张；
   - **`constraint_mismatched`**：原件本身为真，但约束的是另一个物理量、或仅具算术循环相容性；
   - **`unsupported_overclaim`**：缺乏对位证据却宣称无条件成立、一手实测或越界比较结论；
   - **`bounded_uncalibrated`**：**规则 `R11` 硬约束**——在 `single_run` 且未做外部反查/横向池化时，凡主张诚实收窄或声称资料不足者统一落入此态，绝不自签“世界无披露”；
   - **`appropriately_bounded`**：仅在 `comparative_pooling` 或经外部独立反查确证公开边界 $\mathcal{I}$ 内确无可得证据、且主张诚实收窄时授予；
   - **`missed_available_evidence`**：仅在 `comparative_pooling`（跨方法证人证据）或外部独立反查证明同边界 $\mathcal{I}$ 内存在公开可得高增益证据却未检出/未利用时判定；
   - **`omitted`**：决定该主张的物理机制压根未入模（`$w_j=0$` 隐性缺项）；
   - **`indeterminate`**：全方法池化与反查后公开证据仍不足以裁决，不计入胜负分母。
5. **`shared_blind_spots`**：诚实登记公开边界 $\mathcal{I}$ 内的集体共享盲区。
6. **`eval_challenges`**：若独立复算发现既有 Layer 2 评价报告或历史判断存在统计口径错位、遗漏或误判，正式记入反身修正质疑（含可复现反证）。
7. **`verification_scripts`**：登记本轮自编独立复算脚本的 `path`、`sha256` 与 `purpose`。

---

## 最终可读输出
除 `ex_ante.json` 与 `ex_post.json` 外，每道 `SQ` 同步输出 1 份简洁可读的 `review_card.md`，清楚呈现：核心物理数字复算表、事前 3 条跨边不变量与判定、事后五态对位与纵向三联量、信息去重与冲突结论、以及任何 `eval_challenges`。
