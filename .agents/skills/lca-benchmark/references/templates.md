# Layer 3 统一 Schema 与文稿模板（`lca-bench-method/3`）

**核心原则：科学内容只写一次，按稳定 ID 与显式锚点引用。报告正文以科学认识为主体，五档评分、能力诊断与工程记录置入附录。** 正文允许自然段落、表格、公式与专题分析；结构化 JSON 仅承担定位、绑定、校验与统计职能，不复制大段散文，亦不以词数阈值或关键词正则替代同行评审。

> 此模板使用 `lca-bench-method/3`、`lca-method-rubric/3.0` 与 `lca-bench-check/4`。`protocol` 指明评审规则，`schema` 标记文件格式。两者分别编号。

---

先调查，后整理。主持人用第一节，研究者在自主阅读同版 L2 后用第二、三节，Judge 复核事实和保留范围后再用第四节。各角色按授权查阅。下面的尖括号是说明，交付时用真实值替换，切勿照抄字段顺序暗示的结论。正文结构允许合并，技术锚点保留。

## 一、开放委托与匿名视图入口（`commission.json` 与 L2 底账）

### 1. 真实委托格式（`commission.json`）

只冻结真实发生过的委托条款；未指定的维度保留 `"open"`（须有委托原件依据，绝不因读取失败默认开放），不可恢复的标 `"unknown"`，明确指定的标 `"specified"` 并列出原 ID。

```json
{
  "protocol": "lca-bench-method/3",
  "rubric_version": "lca-method-rubric/3.0",
  "task_version": "v1",
  "task_text": "<原委托原文摘录>",
  "task_ref": "evidence/attachments/EV-001.txt#L1",
  "info_cutoff": "2026-01-01T00:00:00Z",
  "scope_status": {
    "products": "open",
    "claims": "open",
    "indicators": "specified"
  },
  "required_products": [],
  "mandatory_claims": [],
  "required_indicators": ["GWP100"],
  "indicator_ref": "evidence/attachments/EV-001.txt#L2"
}
```

### 2. L2 底账与原件入口（只读匿名视图）

`l2_overview.json` 提供分组导航而非研究边界；同名不同类对象采用来源限定定位（如 `finding:<id>` 与 `claim:<id>` 不得因裸 ID 相同而合并）。

| 视图入口 | 可取得内容 | 重点连接与核查 |
|---|---|---|
| `commission.json`、`l2_overview.json` | 真实委托（含 `scope_status`）、信息截点、L2 审计状态与全来源导航 | 分开理解报告完整性、L2 审计状态与被审成果实际质量 |
| `l2/report.md`、`l2/tables/declared-claims.csv` | 交付与未交付分母、原话、量词、用途、七态判定、反例与限制 | 按主张数学形式倒追关键驱动，核查未答差集与条件性主张 |
| `l2/aspects.md`、`l2/tables/aspects-standards.csv` | 六方面 × 五类标准原卡、适用性、前提冲突、条件重算与已核实优点 | 辨别同根冲突与跨方面交互，查标准未问及的科学问题 |
| `l2/tables/facts-premises.csv`、`l2/evidence/record.json` | `fact_id`、证据声明、原值、假设、`audit.facts` 与 `audit.calculations` | 核对物理量、单位、期间、分母与总账；区分审计复算与生产者自检 |
| `l2/tables/recomputation.csv`、底稿 `baseline.models` | 参考流、模型、指标、情景、声明值与独立重解值、残差 | 算术闭合仅作工程卫生底线，不能排除错误物理机制 |
| `l2/decisions.md`、`l2/tables/decisions-effort.csv` | `chain_id`、事件、备选、落地声明、人工贡献与可见性限制 | 双向连接决策声明与模型真实输入/输出，保留不可见边界 |
| `l2/remediation_backlog.json`、`l2/tables/gaps-backlog.csv` | 缺口、原始严重度、`impact_share_est`、影响对象与整改路径 | 不把事后整改建议倒填为当时已知信息；普通 S2 仍须回看 |
| `evidence/evidence_index.json`、`evidence/sources/`、获准补件 | 可读材料、可申请编号、节选与遮蔽说明 | 区分原研究当时可见、L2 引用、L3 后获。同源转载仍是一份证据 |

---

若引用写作 `别名#位置`，可先在 `l2/evidence/record.json` 的 `intake.documents` 对照别名、EV 编号和 `packaged_in_l2`，再从 `evidence/evidence_index.json` 查匿名相对路径。没有实际文件时说明缺项，不能从一条已解析引用推断看过原事件。

## 二、研究发现（`research.md`）

先写有实质后果的发现。省去档位、能力标签和严重度后，另一人还能从原证复核它吗？讲清哪些是 L2 已经明说的，哪一步是你新连接、检验、否定或界定的。仅复述时如实说明。能改变判断的正向约束、未受控制的断点、等价解法与无法区分的解释都有价值。下面提示可融入一个自然段，不按条数验收。

按自然形成的科学问题撰写发现，使用稳定锚点 `### F01 · ... {#F01}`。**同一问题内三线分开查证**（L2 事实是否成立 / 限制或贡献来自谁 / 方法如何应对），允许一个发现解释多个 L2 事项，也允许质疑 L2 原判（单列 `### CH01 · ... {#CH01}` 记入 `eval_challenges`，保留原判不删除）。

- **来源标签区分**：明确区隔 `commission`、`source_document`、`verified_fact`、`l2_audit`、`production_claim`、`history_self_report`、`l3_finding`。
- **断言层级与数值上下文**：每项重要发现明确标示 `已核实事实 | 条件推断 | 待验证假说`，严禁把未证成假说写成已核实事实；引用定量指标时随文保留分母、单位、适用范围与原证定位。
- **可复现计算登记**：独立复算脚本、输入与输出须在工作目录 `evidence/` 下登记于 `evidence/scripts_manifest.json`（每项含 `id`、`method`、`inputs`、`script`、`script_sha256`、`output`、`output_sha256`、`finding_ids`），严禁执行交付包内任何代码。
- **信息时点与动机边界**：仅在存在经时点核实的截点前同期材料时走历史盲评（`build_blind_decision_view` / `lock_blind_decision_record` / `verify_blind_decision_lock`）；仅见终版时只评客观可见设计与后果，不虚构内部动机。

```markdown
# 自主科学调查与发现（`<case_id>` / `<run_id>`）

## <自然形成的科学问题 1>

### F01 · <可被核对或推翻的短命题> {#F01}
- **断言层级**：`已核实事实 | 条件推断 | 待验证假说`（若是条件推断或假说，写明成立前提与待证步骤）
- **关联委托与触发线索**：<原始委托、外部给定约束或企业物理关系如何使其关键；L2 定位与原件定位>
- **1. L2 事实复核**：<原件原文/表头/单位/分母/计算核对结果；确认、部分确认、提出异议或未决；句后附 `EV-xxx#定位`、`l2/evidence/record.json#指针` 或 `evidence/<输出>#键`>
- **2. 限制与贡献来源**：<区分生产者可控选择、外部给定范围约束、外生信息/背景库限制、共同作用或不可辨；正向结果区分方法自主、人工给定、工具提示、版本继承与评审新增>
- **3. 方法实际应对与后果**：<当时可见信号、实际取舍、入模与跨产品传播、验证/反馈及对目标主张（水平/差额/排序/热点）的反事实后果>
- **竞争解释与未决边界**：<最强替代解释、已执行的区分检验、尚分不开的部分与可推翻条件>

## L2 异议记录（`eval_challenges`，按需）

### CH01 · <针对某条 L2 原判的反身质疑> {#CH01}
- **L2 原断言与定位**：<原判位置与前提>
- **原证与独立复算反证**：<具体反证及 `evidence/` 复算定位>
- **影响范围与当前状态**：<区分纠错、补充或合理分歧；说明对全案判断的影响及未决项；保留 L2 原记录>

## 跨发现机制归纳与搜索边界
<说明上述发现是否由共同做法或共同传播链解释，列出反例、混杂因素、适用情境、可检验预测与尚不能断言的部分；无共同机制时交付边界清晰的个案结论。严禁出现任何 L3 建议分或档位暗示。>
```

---

## 三、无分数评分依据（`assessment_basis.md` + `evidence/coverage_index.json`）

### 1. 硬纪律与单源覆盖规则

- **无分数纪律**：固化前严禁出现任何 L3 建议档位、推荐分数、变相分数暗示、胜负结论、预设排名、方法真实身份或他法成绩；保留带来源标签的 L2 标准数值、物理量值与既有结论。
- **必需锚点**：`assessment_basis.md` 必须包含实质非空的 `{#overall}`，以及 `{#coverage}`（或同步维护 `evidence/coverage_index.json`）。
- **单源覆盖防冲突**：若使用 `evidence/coverage_index.json` 作为唯一机器索引，正文 `{#coverage}` 仅作叙述说明或回指，**二者绝不得对同一 `item_id` 给出冲突处置**。处置枚举：`investigated | merged_root_cause | external_limit_confirmed | not_applicable_explained | l2_challenged | unobservable_attribution | unreviewed`（正式封存严禁残留 `unreviewed`；已调查但归因不可辨者可用 `unobservable_attribution` 或在 `investigated` 下引 `Fxx` 说明缺口，避免误标 `external_limit_confirmed`）。
- **`{#overall}` 紧凑四小节防过度压缩**：防止整理依据时抹掉决定性证据、企业联动或反证。

### 2. `assessment_basis.md` 模板

覆盖清点放在调查之后。复制本视图 `l2_audited_findings.critical_items` 及 `verified_positives` 的 `id`。新 /2 视图按来源区分 `finding:`、`claim:` 等，整改表重复行若有 `coverage_id` 则回指该项，普通导航条目无须逐条填表。存量视图沿用当时的 ID，不修改旧锁。

```markdown
# 无分数评分依据（`<case_id>` / `<run_id>` · 版本 `<basis_version>`）

- **协议与量表**：`lca-bench-method/3` · `lca-method-rubric/3.0`
- **匿名对象**：`<case_id>` / `<run_id>`（`<method_alias>`）
- **委托版本与信息截点**：`<task_version>` / `<info_cutoff>`
- **材料视图摘要**：`<view_manifest_sha256>`
- **轨迹与材料可见性**：`full | partial | none`（写明可见与不可见范围）
- **修订说明**（仅修订版填写）：父版 `<parent_basis_version>`、触发原因、差异摘要、受影响对象

## 重要事项覆盖清点 {#coverage}

> 若已维护 `evidence/coverage_index.json` 为单一机器索引，本节仅作汇总叙述与 L2 之外新发现回指，不与机器索引冲突。

| 来源对象 ID | 来源类别 | 根因 / 影响范围 | 处置状态 | 关联发现与说明 |
|---|---|---|---|---|
| `<source_qualified_id>` | `<finding / claim / gap / positive>` | `<影响范围>` | `investigated` | 见 `F01`，<处置理由> |

## 综合评分依据 {#overall}

### 1. 受托工作、外部约束与实际研究重心
<照录原委托 `scope_status`。说明哪些产品、主张、指标由外部指定，哪些是原方法自选。写清交付、未交付和工程核验结果。>

### 2. 原方法独立得出的结论和依据
<读者要能复述一项具体认识、成立条件和实际用途。指出原证或复算、对应的 Fxx / CHxx、哪些由原方法独立完成，哪些由外部或评审新增。分清事实、条件推断与待验证假说。>

### 3. 哪些结论受到影响，修订有没有生效
<哪些结论须收窄或撤回？共用前提改变后，追查受影响的产品、指标和企业报表是否一起更新。说明保留的例外及原因，检查是否仍回答原问题、物理量是否用对、验证能否发现具体错误。有前后版时说明改正、保留和新增的影响。>

### 4. 整体完成程度与可能改变判断的证据
<综合交代该企业研究工作完成到了哪里、接手同行可直接沿用或须重做什么；列出最能为被评方法辩护的证据与等价好解法、足以推翻现有解释的检验或反例、尚未分辨的竞争解释、轨迹与原件观测局限、资源与人工投入边界（未知标未知，不填零），以及仍待外部校准（R11）的边界。>
```

### 3. 单一机器覆盖索引（`evidence/coverage_index.json`，可选但推荐与正文保持单源一致）

```json
{
  "schema": "lca-bench-coverage-index/1",
  "items": [
    {
      "item_id": "<tracked_item_id>",
      "disposition": "investigated",
      "finding_ids": ["F01"],
      "merged_into": "<仅当 disposition=merged_root_cause 时填写 research.md 发现锚点 ID（如 F01），勿填 L2 条目 ID；其余处置留空字符串>",
      "notes": "<简要说明处理依据与受影响对象>"
    }
  ]
}
```

---

## 四、独立评分报告与结构索引（`method_review.md` + `scores.json`）

### 1. 权威正式报告（`method_review.md`）

**正文以科学认识为主体，五档评分、能力诊断与工程记录置入附录。** 读者无需打开任何 JSON，甚至完全不看文末附录的分数，即可完整复核对企业生产与环境影响形成了哪些认识、哪些选择与反证改变了结论，以及原方法与评审各自贡献了什么。

- **主锚点 `{#overall}`（置于附录 A）**：位于独立二级标题下，内含与 `scores.json` 严格一致的元数据行：
  - 已评（`status: "rated"`）：`最终评分`（五档整数 `0 / 1 / 2 / 3 / 4`，严禁小数）与 `置信度`（`high | medium | low`）；不再填写 `相邻低档` / `相邻高档`。
  - 缺测（`status: "U" | "N/A"`）：`状态：U` 或 `状态：N/A`，严禁出现数值分或置信度。
- **能力诊断子锚点（置于附录 B）**：为 5 项能力诊断各设稳定子锚点 `{#diag-<capability>}`（使用 `定性态：` 标示 `solid | bounded_gap | decisive_flaw | U | N/A`，不映射数字分），供 `capability_diagnostics[].report_ref` 精确回指。

```markdown
# Layer 3 方法科学评审报告（`<case_id>` / `<run_id>`）

- **协议与量表**：`lca-bench-method/3` · `lca-method-rubric/3.0`
- **评审版次 / Judge / 独立性**：`<edition_id>` / `<judge_id>` / `declared_independent | same_context`
- **适用范围声明**：本裁决仅适用于本次冻结执行及其声明的信息与任务边界，不构成企业评分或合规签发。

> <用一段大白话直接说明：原方法让我们对这家企业多懂了什么？哪些科学结论站得住、用到哪里？最值得优先补查什么？（此处不放分数，评分与工程记录见附录。）>

## 1. 对企业生产与环境影响形成了哪些认识 {#retention-withdrawal}
<区分原委托、外部约束和自选范围。去掉不成立的前提和评审补做，写清：① 哪些科学认识可以独立保留并直接沿用；② 哪些结论须加条件或降粒度；③ 哪些主干结论因机理/建模硬错必须撤回或重建（严格区分推翻主干的硬错与不改变主结论的次要工程/格式瑕疵，严禁把极小量级或非核心同步瑕疵塞进必须撤回）；④ 哪些承诺未答或未交付，及下一步最值得补查什么。>

## 2. 哪些建模选择与反证改变了结论，贡献归属于谁 {#counterfactual-review}
<回到 L2 原件，说明如何复核研究稿与 L2 异议（`eval_challenges`）。哪些关键选择改变了结果格局？运行内是否发现并修正了实质错误，修改实际影响了哪些产品、指标或企业报表？写出最有力的替代解释和独立复算依据。严格分清已核实事实、条件推断与待验证假说（假说不得扣分），明确原方法、外部约束、人工与评审各自做了什么。>

---

## 附录 A · 五档科学完成程度评定（0–4）{#overall}
<有数值时填写下列两行。不可辨或不适用时整块替换为状态与依据。>
- **最终评分**：`<0 | 1 | 2 | 3 | 4>`
- **置信度**：`<high | medium | low>`

- **裁决理由与档位分界**：<依据无分判断概括原方法独立回答了哪些主要问题、错误影响和可保留成果，引用 `Fxx`，按 `lca-method-rubric/3.0` 解释为何落入该整档而非更低或更高档。假说不能用来扣分。>
- **反证与搜索范围**：<说明已查的反证或搜索边界，不得为凑栏杜撰反证。>
- **置信度与观察限制**：<说明为何取 `high | medium | low` 及具体观测限制。>
- **改判条件**：<写明何种可核实新证据、同期证人或独立复算会促使档位上调、下调或改判 `U`。>

## 附录 B · 五项能力定性诊断 {#diagnostics}

### information_discovery_use · 信息发现与利用 {#diag-information_discovery_use}
- **定性态**：`solid | bounded_gap | decisive_flaw | U | N/A`
- **可观察范围**：<可见与不可见边界；注明 R11 是否待校准>
- **诊断依据**：<绑定 `Fxx` 与原证，交代正反事实与反例>

### physical_modeling_linking · 物理建模、假设与过程连接 {#diag-physical_modeling_linking}
- **定性态**：`solid | bounded_gap | decisive_flaw | U | N/A`
- **可观察范围**：<...>
- **诊断依据**：<...>

### enterprise_multi_product · 企业多产品矩阵与组织报表共同维护 {#diag-enterprise_multi_product}
- **定性态**：`solid | bounded_gap | decisive_flaw | U | N/A`
- **可观察范围**：<无跨产品机会时写明原因并标 `N/A`>
- **诊断依据**：<...>

### verification_feedback · 自检纠错与运行内迭代 {#diag-verification_feedback}
- **定性态**：`solid | bounded_gap | decisive_flaw | U | N/A`
- **可观察范围**：<直接说明单次运行内可观察到的自检、纠错与迭代证据>
- **诊断依据**：<...>

### epistemic_boundaries_claims · 认识边界、合理收束与主张相称性 {#diag-epistemic_boundaries_claims}
- **定性态**：`solid | bounded_gap | decisive_flaw | U | N/A`
- **可观察范围**：<...>
- **诊断依据**：<...>

## 附录 C · 工程卫生、企业维护机制、观察记录与研究局限 {#enterprise-mechanism}
<单列工程交付卫生（`execution_hygiene`：交付率、矩阵闭合、算术残差，仅作底线事实，不冲抵主结论失真）；总结企业级多产品联动与共同维护表现、贡献归属、人工介入、资源投入、残余匿名风险与 L2 用途限制。若在 `scores.json` 中登记 `observations[]`，在下方使用独立子标题锚点（勿置于列表行内）：>

#### O01 · <具体观察对象与关系主题> {#obs-01}
<写出对应 `unit`、`root`、`relation`、`state`、原证定位及定量上下文（分母/单位/适用范围），供 `observations[].ref`（`method_review.md#obs-01`）精确回指。>
```

### 2. 结构索引（`scores.json`）

下例只展示字段。把 `<...>` 替换为真实元数据和已完成的裁决。数值位置写整数 `0–4` 或 `null`，布尔位置写 `true` 或 `false`，禁止保留示意字符串。状态缺测时补 `status_basis`。每个发现 ID 均来自本版原稿，空反证列表和空观察列表可保留。

```json
{
  "schema": "lca-bench-scores/1",
  "protocol": "lca-bench-method/3",
  "rubric_version": "lca-method-rubric/3.0",
  "case_id": "case_anon_01",
  "run_id": "run_alpha",
  "edition_id": "ed_run_alpha_b1",
  "review_batch": "batch-01",
  "judge_id": "judge_01",
  "judge_model": "<judge_model_id>",
  "independence_mode": "clean_context",
  "record_kind": "original",
  "trace_observability": "<full|partial|none>",
  "basis_version": "b1",
  "basis_lock_sha256": "<64-hex>",
  "basis_file_sha256": "<64-hex>",
  "scored_at": "<实际评分 UTC 时刻>",
  "handoff_record": {
    "handed_off_at": "<同版交接包中的 UTC 时刻>",
    "source_context": "researcher_session_id",
    "target_context": "judge_session_id",
    "proof_type": "judge_handoff_package",
    "basis_lock_sha256": "<64-hex>",
    "basis_sha256": "<64-hex>",
    "handoff_artifact": "evidence/judge_handoff.json",
    "handoff_artifact_sha256": "<64-hex>"
  },
  "report_file": "method_review.md",
  "basis_file": "assessment_basis.md",
  "autonomy_and_efficiency": {
    "human_involvement": "<原件能证实的人工参与程度或未知>",
    "resource_visibility": "<资源披露范围或未知>",
    "extensions_beyond_commission": []
  },
  "l2_use_limitations": ["<保留来源定位与适用范围>"],
  "execution_hygiene": {
    "delivery_summary": "<交付与未交付分母客观摘要>",
    "matrix_closure": "<算术闭合与质量/能量守恒残差摘要>",
    "recomputation_status": "<L2 原生矩阵独立复算状态摘要>",
    "note": "仅记录前置工程卫生底线，不冲抵主结论失真，不直接抬高 overall。"
  },
  "ratings": [
    {
      "aspect": "overall",
      "status": "<rated|U|N/A>",
      "score": "<0|1|2|3|4|null>",
      "confidence": "<high|medium|low|null>",
      "basis_ref": "assessment_basis.md#overall",
      "report_ref": "method_review.md#overall",
      "decisive_evidence": ["<本版决定性发现 ID>"],
      "counter_evidence": []
    }
  ],
  "capability_diagnostics": [
    {
      "capability": "information_discovery_use",
      "state": "<独立定性判断>",
      "observable_scope": "<可观察范围与 R11 边界>",
      "findings": ["<本版关联发现 ID>"],
      "report_ref": "method_review.md#diag-information_discovery_use",
      "summary": "<一两句非数值定性摘要>"
    },
    {
      "capability": "physical_modeling_linking",
      "state": "<独立定性判断>",
      "observable_scope": "<可观察范围>",
      "findings": ["<本版关联发现 ID>"],
      "report_ref": "method_review.md#diag-physical_modeling_linking",
      "summary": "<一两句非数值定性摘要>"
    },
    {
      "capability": "enterprise_multi_product",
      "state": "<独立定性判断>",
      "observable_scope": "<跨产品联动可见范围；无机会标 N/A>",
      "findings": ["<本版关联发现 ID>"],
      "report_ref": "method_review.md#diag-enterprise_multi_product",
      "summary": "<一两句非数值定性摘要>"
    },
    {
      "capability": "verification_feedback",
      "state": "<独立定性判断>",
      "observable_scope": "<运行内自检与迭代可见范围>",
      "findings": ["<本版关联发现 ID>"],
      "report_ref": "method_review.md#diag-verification_feedback",
      "summary": "<一两句非数值定性摘要>"
    },
    {
      "capability": "epistemic_boundaries_claims",
      "state": "<独立定性判断>",
      "observable_scope": "<主张与收束可见范围>",
      "findings": ["<本版关联发现 ID>"],
      "report_ref": "method_review.md#diag-epistemic_boundaries_claims",
      "summary": "<一两句非数值定性摘要>"
    }
  ],
  "observations": []
}
```

**字段与枚举规范（`scores.json` · `/3`）**：
- `ratings`：有且仅有 **1 条**对象，`aspect` 固定为 `"overall"`。
  - `status: "rated"` 时：`score` 取五档整数 `0 | 1 | 2 | 3 | 4` 之一（严禁小数），`confidence` 取 `high | medium | low`，`decisive_evidence` 非空；不填写 `adjacent_lower` / `adjacent_higher`。
  - `status` 为 `"U"`、`"N/A"` 或草稿 `"unreviewed"` 时：`score`、`confidence` 均为 `null`，并必填非空 `status_basis`。
- `capability_diagnostics`：固定 **5 项**，覆盖 5 个规范键且不重复；`state` 仅允许 `solid | bounded_gap | decisive_flaw | U | N/A`（严禁填数字）。
- 如需要记录观察，在数组内按需加入 `{"unit":"<对象>","root":"<本案根因标识>","relation":"<已辨明的关系>","state":"<该关系的合法状态>","ref":"method_review.md#<段落锚点>","findings":["<发现 ID>"]}`。仍有竞争解释时在正文保留，不能为出表强行合并根因。
- `observations`：评审已裁决的根因正交观察数组（无批量观察统计需求时可为 `[]`，严禁包含 `score` 或 `weight`）。`unit` 为同版观察对象，`root` 仅在本 Run 内标示有据共同根因（无法确定时不强并），合法 6 类 `relation` 与 `state` 配对如下：
  - `question_retention` / `quantity_alignment` → `state` ∈ `{supported, violated, pass, U, N/A}`
  - `verification_discriminability` → `state` ∈ `{supported, violated, strong, weak, U, N/A}`
  - `claim_support` → `state` ∈ `{target_aligned, appropriately_bounded, bounded_uncalibrated, missed_available_evidence, constraint_mismatched, unsupported_overclaim, omitted, indeterminate}`
  - `enterprise_linkage` → `state` ∈ `{supported, violated, partial, U, N/A}`
  - `conflict_handling` → `state` ∈ `{preserved_in_range, resolved_with_basis, silent_drop, none, U, N/A}`
- 多 Judge 同版评审各自写入 `judges/<judge_id>/method_review.md` 与 `judges/<judge_id>/scores.json`，`report_file` 与 `report_ref` 均相对工作目录根起算。

---

## 五、同案比较、R11 校准、跨案综合与动态 BAE 最小结构

### 1. 同案跨方法比较（`comparison.md` + `comparison.json`）

- `comparison.md` **正文以科学认识为主体**：先按 `compared_questions` 对照各方在真实工艺、关键驱动、物理约束与企业共同维护上的认识差异与等价解法，再单列 R11 信息池化查明的新科学事实、共同盲区与遗漏公开证据（不以挑错数评价方法），给出不强行排名的综合结论与两两配对说明；将单案原评五档分数、能力诊断对照、可比性条件与 R11 修订链置入文末附录。
- `comparison.json`（`protocol: "lca-bench-method/3"`）必须绑定至少两个**不同**已核验封存单方法版次（同案例、同协议、禁自比较），支持 `common_commission.scope_status`、非空 `compared_questions`、可选 `pairwise_outcomes`（五种非强制结果：`run_a_better | run_b_better | substantially_equivalent | mixed_strengths | insufficient_evidence`）与可选 `r11_discoveries` / `shared_blind_spots`；出表前经 `seal_comparison_bundle` 写入 `comparison.manifest.json` 封存。

```json
{
  "schema": "lca-bench-comparison/1",
  "protocol": "lca-bench-method/3",
  "rubric_version": "lca-method-rubric/3.0",
  "case_id": "<共同案例 ID>",
  "compared_at": "<全部单方法版次封存完成之后的 UTC 时刻（推荐填写，校验不早于各参与版次 sealed_at）>",
  "common_commission": {
    "scope_status": {
      "products": "open",
      "claims": "open",
      "indicators": "specified"
    },
    "mandatory_products": [],
    "mandatory_claims": [],
    "required_indicators": ["GWP100"]
  },
  "compared_questions": [
    {
      "id": "CQ01",
      "question": "<共同科学问题陈述>",
      "provenance": "commission | method_a | method_b | both | method_discovery | enterprise_physics | cross_method_conflict | reviewer | reviewer_probe",
      "report_ref": "comparison.md#CQ01"
    }
  ],
  "compared_editions": [
    {"run_id": "<A>", "edition_id": "<版次 A>", "edition_path": "<目录 A>", "manifest_sha256": "<摘要 A>"},
    {"run_id": "<B>", "edition_id": "<版次 B>", "edition_path": "<目录 B>", "manifest_sha256": "<摘要 B>"}
  ],
  "pairwise_outcomes": [
    {
      "run_a": "<A>",
      "run_b": "<B>",
      "outcome": "run_a_better | run_b_better | substantially_equivalent | mixed_strengths | insufficient_evidence",
      "summary": "<实质科学依据，不强行排名>",
      "report_ref": "comparison.md#conclusion"
    }
  ],
  "r11_discoveries": [
    {
      "kind": "new_fact | shared_blind_spot | missed_evidence | disputed_evidence",
      "summary": "<汇聚多方法线索查明的科学事实、共同盲区或遗漏证据>",
      "report_ref": "comparison.md#CQ01"
    }
  ],
  "shared_blind_spots": ["<多方法共同未覆盖的物理机制或公开资料边界>"],
  "conclusion": "method_a_clear_advantage | method_a_limited_advantage | method_b_clear_advantage | method_b_limited_advantage | comparable | mixed_no_unified_ranking | insufficient_evidence | not_comparable",
  "conclusion_summary": "<逐字综合结论摘要>",
  "report_ref": "comparison.md#conclusion",
  "calibrations": []
}
```

> 当某维度 `scope_status` 为 `"specified"` 时，对应列表必须非空且保留各版 `view/commission.json` 全部冻结要求（有别名时显式写 `product_mapping` / `claim_mapping` / `indicator_mapping`）；为 `"open"` 或 `"unknown"` 时留空，严禁由交付清单代填。任一方任一维开放或未知时都须有可回查的 `compared_questions`。声明或另列的 `evaluated_denominator_*` 只含冻结明示项及其对应别名。若双方范围不同，省略混合维度的统一状态，按版说明适用方，避免把单方责任压给另一方。

### 2. R11 校准留痕（`evidence/calibration.json` 与 `calibrations[]`）

- 字段：`schema: "lca-bench-calibration/1"`、`original_edition_id`、`original_info_cutoff`、`witness_source`（新版匿名视图内 `evidence/` 相对路径）、`witness_published_at`（须 `≤ original_info_cutoff` 且 `≤ 原封存时刻`）、`available_in_original_boundary`（`true | false`）、`availability_verification_basis`（必填具体核实依据，严禁仅凭布尔值宣称可达）、`affected_aspects`（`/2` 下记 `["overall"]`，另在 `rationale` 中明确区隔 `information_discovery_use` 与 `epistemic_boundaries_claims` 并列受影响发现与主张）、`rationale`；仅当 `available_in_original_boundary: true` 且触发修订时挂接 `revised_edition_id` 与 `revised_edition_path`（父锁关联 + `record_kind: "r11_calibrated"`）。**绝不覆盖原评。**

### 3. 跨案例方法级综合（`synthesis.md` + `synthesis.json`）

- 至少覆盖两个不同的已核验案例，绑定全部 `edition_refs`。只接受现行协议下的封存版次，不计算企业均分。

```json
{
  "schema": "lca-bench-synthesis/1",
  "protocol": "lca-bench-method/3",
  "rubric_version": "lca-method-rubric/3.0",
  "cross_case_method_key": "<准备者导出的受控匿名方法分组代号>",
  "cases": [
    {
      "case_id": "<案例 1>",
      "complexity_profile": "<工厂/产品族/内部供应/共用设施/指标/轨迹可见度客观事实>",
      "edition_id": "<版次 1>"
    },
    {
      "case_id": "<案例 2>",
      "complexity_profile": "<客观复杂度事实>",
      "edition_id": "<版次 2>"
    }
  ],
  "edition_refs": [
    {"case_id": "<案例 1>", "run_id": "<R1>", "edition_id": "<版次 1>", "edition_path": "<目录 1>", "manifest_sha256": "<摘要 1>"},
    {"case_id": "<案例 2>", "run_id": "<R2>", "edition_id": "<版次 2>", "edition_path": "<目录 2>", "manifest_sha256": "<摘要 2>"}
  ],
  "report_ref": "synthesis.md#summary"
}
```

用准备者提供的 `cross_case_method_key` 标识同一方法及配置。综合稿只连回版次，分数和状态由 `bench tabulate` 读取。存量记录若另抄分值或状态，必须对回该案例的已核验 `edition_id`，多评审还要注明 `judge_id`。多份意见分别展示。引用本稿章节时使用 `synthesis.md#<锚点>`。

### 4. 动态 BAE 候选（`bae_candidate.json`）

- 字段：`schema: "lca-bench-bae-candidate/1"`、`candidate_id`、`status`（`candidate | confirmed | challenged | superseded`）、`knowledge_origin`（`method_discovery | judge_new_discovery | comparative_pooling`）、`pre_fed_to_blind_judge: false`、`problem`、`allowed_information_boundary`、`key_constraints`、`equivalent_solutions`、`counter_examples`、`open_unknowns`、`evidence_refs`（仅允许可移植相对路径，严禁主机绝对路径与 `..`）、`parent_candidate_id`（按需）与 `challenges`；晋升 `confirmed` 必须附含 `confirmed_by`、`confirmed_at`（UTC）与 `basis` 的 `human_confirmation`。历史判例严禁预送盲评者。
