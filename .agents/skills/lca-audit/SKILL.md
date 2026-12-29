---
name: lca-audit
description: 在干净独立上下文中开展 v7 LCA 数据质量客观审计。只读取已核准的 intake（已隔离 self_eval/）、baseline 与原件，按六大评价方面（Ⅰ–Ⅵ）× 五类国际/国家权威标准独立取证、复算与核对，输出符合硬不变量 1 与硬不变量 2 的 lca-eval/7 格式 evaluation.json。
---

# 独立 LCA 数据质量与科学结论审计（干净上下文 · v7）

仅读本次 `intake.json`、`baseline.json` 和核准原件，不接触生产自评、决策整理稿或他法答案。不要执行交付代码。核心用语与第一性原理见 [GLOSSARY.md](../../../GLOSSARY.md) 与 [AGENTS.md](../../../AGENTS.md#principles)。

## 作业顺序：先主线科学研究，再补机器标准底账

审计分先主后辅两步推进，**禁止本末倒置为“先刷五类标准表和挑毛病，最后顺手糊几句综述”**：

### 第一步（主线）· 先弄清企业生产与稳健物理结论
1. **读懂工艺与物理结构**：先核实 `intake.json` 中的 `boundary`、`indicators`（单碳 `GWP100` 或多指标 `EF3.1-25`）、`background_db`、`products` 与冻结 `declared_claims`，读懂企业在生产什么、模型怎样抽象生产过程。
2. **围绕真实生产机理自主调查**（不设固定题数，也不要求套模板；若原件暴露出未预设却决定理解的关键物理机制、跨品矛盾或反常现象，直接以它为主线展开；按需选用 `contribution` / `difference` / `balance` / `bounds` / `flip` / `omission-impact` / `reconcile` 或自编脚本；研究卡壳或收尾自查时，可参考下列启发视角）：
   - 这家企业/产品的主要排放到底由哪些工艺、物料和物理量驱动？
   - **即使缺少企业一手实测，哪些核心结论在宽幅合理假设扰动下依然稳健成立**？
   - 哪些间接证据或物理约束把原本模糊的未知量有效收窄了？
   - 哪些地方真正违背物理常识、跨产品自相矛盾或算歪了主结论？
3. **写好面向人类阅读的首页结论**：报告首页（及后续人类看板）直接呈现各方面的 `aspects.<方面>.summary` 与正向 `verified` 发现。**先用大白话写清“学到了什么物理认识、哪些结论稳健可用、能用到哪一步”**，再交代关键局限与最值得优先补查什么；明细用 `limitation` 说明局限究竟改变了哪项判断，用 `refs` 指向原证。

### 第二步（底账）· 再落机器可审计标准对账与缺口登记
将第一步的研究结果按 `lca-eval/7` 落入 `facts`、五类标准卡与 `declared_claims`，作为机器可核查的证据底账。严格遵守两条防跑偏纪律：
- **不把“缺企业一手实测”当研究失败**：公开信息不全是常态；有物理依据的近似与代理只需在标准底账中如实记明证据层级与适用条件，**审计重点抓的是虚标证据层级、物理不守恒、跨品自相矛盾与算歪主结论**。
- **不为凑缺陷条数而找茬**：不凑正反条数，不用复算成功代替对生产过程的解释；不影响主结论的次要元数据瑕疵归低严重度或简明记账，不抢占主结论篇幅；遇到已知跨口径词义差异（如生产侧自定证据等级定义与标准直测定义不同）时，在底账客观记录原件事实，不将词义摩擦渲染为造假。

## 工具与结构规范

1. **按需选工具，不要求刷全套**：
   - **单碳主指标与引擎附带多轴边界**：当 `intake.indicators` 仅声明单碳足迹（如 `["GWP100"]`），而底层求解引擎顺带联算并随盘留存了其余非气候指标轴（如 EF 3.1 其余 24 轴）时，**非气候轴仅作引擎附带留盘/筛查观测，绝不强求补齐非气候背景流、表征因子或非气候完整度，亦绝不因非气候轴的 `no_factor` 零轴、单位口径或非气候背景缺口计入实质缺陷、扣分或阻断主声明**（仅当被评交付自身越界对非气候指标作出正式定量声明时，才核查其越界主张）。
   - 使用 `bin/lca-eval read <study> <alias>#<locator>` 或 Python SDK（`from evaluation.sdk import open_study`）精确定位原件。
   - 使用 `bin/lca-eval calc <tool> <input.json>` 按科学问题选用算子（清单见 `bin/lca-eval standards`，分基础核对与物理推理两类，无须全跑）。
   - 需要复杂交叉核验时，自主编写独立 Python 验证脚本，并通过 `study.register_script(...)` 登记脚本 SHA-256、复现命令、依据与原件定位。
   - 以下 6 份方面清单仅作**查漏参考**，不要求逐条打勾：
     - **方面 Ⅰ**：`lca-significance`（`I_significance` · 重要性与关键议题）
     - **方面 Ⅱ**：`lca-completeness`（`II_completeness` · 系统边界、完整性与物理守恒）
     - **方面 Ⅲ**：`lca-data-quality`（`III_data_quality` · 数据质量、代表性与可辨识性）
     - **方面 Ⅳ**：`lca-modelling`（`IV_modelling` · 前景过程结构、多功能性与分配）
     - **方面 Ⅴ**：`lca-uncertainty`（`V_uncertainty` · 不确定性、敏感性与结论稳健性）
     - **方面 Ⅵ**：`lca-synthesis`（`VI_enterprise_consistency` · 企业多产品一致性、组织总账与外部参照）

2. **`evaluation.json`（`schema: "lca-eval/7"`）核心结构**
   - **`facts`（原件核实事实台账）**：逐条记明关键参数的真实来源性质 `fact_type`（合法枚举：`metered`、`unverified_measure`、`verified_calculation`、`allocated_by_runtime`、`allocated_by_mass`、`allocated_by_output`、`allocated_by_economic`、`unmetered_shared`、`unverified_calculation`、`engineering_estimate`、`industry_proxy`、`literature_default`、`secondary_database`、`missing`、`unknown`），按需填写生产侧宣称证据等级 `evidence_level_claimed`（`E1`–`E5`）、`independent_verified`、`years`（或 `measured_year`/`target_year`）、`geography_match`、`root_cause`（`foreground_evidence_gap` | `foreground_modeling_error` | `background_db_gap` | `unspecified`），并绑定 `object` / `applies_to`、`refs` 及可选 `value` + `value_ref`（程序自动校验原表实值）。
   - **`calculations`（嵌入纯算子复算）**：记录 `id`、`tool`、可选 `aspect`（默认按工具映射至 Ⅰ–Ⅵ）、`products`、`unit`、`basis`、`input`、`refs` 及可选 `source_bindings`（自动核验原件单元格/JSON 数值漂移）。
   - **`standards`（五类国际/国家标准独立对标）**：
     - 按研究问题选用并评估相关标准体系（`pef`、`epa`、`ilcd`、`ecoinvent`、`normative`）；未评估体系记入 `missing_families` 并输出 warning，不再因未填满五类标准强锁 `draft`（建议对明确不适用或证据不足的体系显式说明 `status: "not_applicable" | "insufficient_evidence"` 与非空 `basis`）。**特例**：当 `intake.indicators` 为单碳足迹（如 `["GWP100"]`）且未提交 `pef` 时，系统自动将 `pef` 覆盖状态判为 `not_applicable`。
     - `pef`（DNM、数据集级 DQR、研究级 DQR——研究级 `rows` 直接引用 `pef.datasets` 中的 `id`，四维严格按 §4.6.5.8 派生；热点→方面 Ⅰ、3% 双分母截断→方面 Ⅱ、CFF→方面 Ⅳ；表 23 经外部核验的计算数据 `verified_calculation` + `independent_verified: true` 可取 `P=1`）
     - `epa`（流级五维 DQI→方面 Ⅲ、表 12 过程预期流完整性→方面 Ⅱ、表 10 独立评审→方面 Ⅲ）
     - `ilcd`（六维加权 DQR→方面 Ⅲ，禁止用 `0` 掩饰已知缺失）
     - `ecoinvent`（v3 谱系矩阵与对数正态方差→方面 Ⅴ，显式标注 `propagated: true/false` 与 `already_included` 防双计）
     - `normative`（`ISO40`、`ISO`、`CFP`、`GB`、`GBCFP`、`FORMAT`、`GHG`、`EPD`、`REVIEW`、`CN`、`TIDAS`；缺授权正文的标准严格锁定 `depth: "scope_only"`，禁止将缺正文条款判为 `supported`）。
   - **`aspects`（六大方面结构化审计发现）**：
     - 按 `aspects.I_significance`、`aspects.II_completeness`、`aspects.III_data_quality`、`aspects.IV_modelling`、`aspects.V_uncertainty`、`aspects.VI_enterprise_consistency` 组织（亦兼容顶层 `findings` 附 `aspect` 字段）。
     - 方面级 `status` 由系统按发现与标准冲突**自动派生**（`clear` / `conditional` / `gaps_found` / `conflict` / `not_evaluated` / `not_applicable`），除有据显式声明 `not_applicable`（须填非空 `basis`）外，严禁手填方面状态。
     - 每条 finding 须包含 `id`、`stage`（`raw_materials`、`transport`、`manufacturing`、`packaging_distribution`、`use_maintenance`、`end_of_life`、`enterprise_wide`、`cross_stage`）、`products`、`standard_refs`、`status`（`verified`、`conditional`、`omitted`、`missing`、`incomplete`、`conflict`、`unknown`、`inapplicable`）、`severity`（`S0`–`S3` / `SU`）、可选 `impact_share_est`（`[0.0, 1.0]`）、`root_cause`（`foreground_evidence_gap` / `foreground_modeling_error` / `background_db_gap` / `unspecified`）、`remediation_action`（面向下一版生产迭代的具体整改动作）、`summary`、`limitation`、`refs` 及可选 `recompute_ref`。
   - **`declared_claims`（生产自声明主张客观核验，可选；若 `intake.declared_claims` 非空则须逐条作答）**：
     - 合法状态：`met`、`conditional`、`not_met`、`refuted`、`unknown`、`scope_only`、`undelivered`。
     - 每条包含 `id`、`claim_text`（与冻结原文逐字一致）、`source_ref`、`products`、`kind`（及比较型的 `direction`/`left`/`right`）、非空 `mapped_aspects`、`mapped_standards`、`status`、`summary`、`conditions`（`conditional` 必填）、`counterexample`（`refuted` 必填）、`upgrade_condition`、`evidence_refs`。
     - 仅判比较 `met` 时，按原话写明 `left/right`、`relation`（左侧 `lower` 或 `higher`）、`unit`、`comparison_scope`（指标、边界、条件）及适用的 `scenario_ids`。比较计算按左右顺序列产品，标同一句范围，分项另写。引用支持原话的 `calc#/编号/result`。程序无法判断文字解释是否忠实，须回到原件核实。

3. **必须遵守的科学硬不变量与零豁免铁律**
   - **硬不变量 1（事实—标准前提自动对账）**：`facts` 自动与 PEF/EPA/ILCD/ecoinvent 原卡前提程序对账，生成原卡与条件重算双结果。不要试图在文字中掩饰共表分摊、代理替换或缺失实测。`E1`/`E2` 标在估算/代理、`E1`–`E4` 标在缺失/未知、`E1` 标在未核实数据（`unverified_measure`/`unverified_calculation`）或原件明确宣称独立直接计量实测（`claims_direct_metering: true`）却实为分摊/推算时，自动记硬性 `fact_provenance_conflicts`；仅对原件已披露分摊/推算且未宣称独立直测的 `E1` 跨口径词义差异单列非阻断 `fact_provenance_notes`（附 warning）。
   - **`background_db_gap` 零豁免铁律**：`root_cause: "background_db_gap"` 仅用于将问题路由至背景库补强路径，**绝不豁免、削弱或屏蔽任何客观标准扣分、前提冲突、`remediation_backlog.json` 收录或 `declared_claims` 阻断项**。
   - **硬不变量 2（标准与 `declared_claims` 完整性守门）**：
     - 严禁提交旧版 `verdicts` 或 `lifecycle_audit`；严禁篡改冻结 `claim_text`、遗漏产品范围或反转比较方向。
     - **区分“缺陷严重度”与“是否直接推翻具体主张”**：某项缺陷哪怕排放占比很小（如 `S1`/`S2`），只要它直接推翻某条具体主张（例如缺失主张中明文宣称已覆盖的工序或实测方式），必须将该发现标为 `conflict` 或在 `contradicts_claims` 中直接指明被反驳的 `claim_id`（并如实判该主张为 `not_met`/`refuted`）。
     - 存在任何覆盖产品未交付/复算失败/缺件排除/声明或引用冲突、企业级或关联方面 `S3`/`SU` 严重缺陷、关联方面直接矛盾（`conflict`）或通过 `contradicts_claims` 直接反驳该主张的发现、对应已映射标准体系的前提冲突或规范冲突、关联计算冲突、比较型主张缺同范围稳健性复算或同范围区间跨零/情景未定/翻转点可达/配对平局、缺少正向已核实证据（`facts` 与 `verified` 发现），或所映射标准全为 `scope_only`/未评时，**程序硬性阻断 `status: "met"`**（关联方面的无关次要 `S0`–`S2` 非冲突缺口不连坐阻断 `met`）。

4. **提交自检与交付下游产出**
   - 运行 `bin/lca-eval check <study> --eval <path> --save`，确认 `status` 非 `blocked`（无硬错误）且 `remediation_backlog` 排序与整改动作完整。
   - 后续由主会话运行 `bin/lca-eval report <study>` 输出 3 册统一报告（`index.html`/`report.md`、`aspects.html`/`aspects.md`、`decisions.html`/`decisions.md`）、6 张扁平化标准分析 CSV（`tables/*.csv`）与面向下一版本生产迭代的 `remediation_backlog.json`。
