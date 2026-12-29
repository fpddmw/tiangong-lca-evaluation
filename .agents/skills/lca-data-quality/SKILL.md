---
name: lca-data-quality
description: 方面 Ⅲ（III_data_quality · 数据质量、代表性与可辨识性）专业核查清单。依据 EU PEF DNM/DQR（单碳 GWP100 自动 not_applicable）、US EPA DQI/表 10、JRC ILCD DQR、生态环境部 2025 指引附件 8 与 GB/T 43620/ISO 14048 独立评级，并执行硬不变量 1 事实前提对账（含 evidence_level_claimed E1–E5 核验与 background_db_gap 零豁免）。
---

# 方面 Ⅲ：数据质量、代表性与可辨识性核查清单 (`aspects.III_data_quality`)

本清单直接对应 `evaluation.json`（`lca-eval/7`）中的 `aspects.III_data_quality`、标准组 `PEF`（DNM / 表 20–25 DQR）/ `EPA`（流级五维 DQI / 表 10 评审）/ `ILCD`（六维 DQR）/ `CN`（2025 指引附件 8）/ `FORMAT`（GB/T 43620-2023 · ISO/TS 14048:2002）。各权威体系严格独立核算，**绝不跨体系换分、绝不合成无公信力的单一综合分**。

## 核查原则与硬不变量 1

> 本清单仅作查漏参考，先回答下方核心科学问题，不要求逐条打勾；缺一手实测不等于研究失败，重点核实证据层级有无虚标及间接资料能约束到哪一步。

原件能支持多细的判断？看几份资料能否合起来约束一个未知量，区分实测、有据推导、公开代理与无据虚标。

1. **先建原件核实事实台账 (`facts`) 并核验 `evidence_level_claimed`（`E1`–`E5`）**：
   - 先核查关键参数的真实来源性质 `fact_type`：独立分表实测（`metered`）、共表机时/产量/质量/经济分摊（`allocated_by_runtime` / `allocated_by_output` / `allocated_by_mass` / `allocated_by_economic` / `unmetered_shared`）、已核实推算（`verified_calculation`）、未验证实测或推算（`unverified_measure` / `unverified_calculation`）、工程估算或行业/文献/二手库代理（`engineering_estimate` / `industry_proxy` / `literature_default` / `secondary_database`）或缺失/未知（`missing` / `unknown`）。
   - 若生产侧对参数宣称了证据等级（`E1`–`E5`），在 `facts` 中记录 `evidence_level_claimed`（`E1`–`E5`），并核对生产方法自身对该等级的定义与原件声明：当宣称高证据等级（`E1`/`E2`）而原件实为工程估算、行业/文献/二手库代理，或对缺失/未知（`missing`/`unknown`）宣称 `E1`–`E4`，或对未核实数据（`unverified_measure`/`unverified_calculation`）宣称 `E1`，或原件明确宣称独立直接计量实测（记录 `claims_direct_metering: true`）却实为共表分摊/推算时，程序记为硬性 `fact_provenance_conflicts` 并须写入 `aspects.III_data_quality.findings`（`conflict`）；仅当生产侧原件已如实说明共表分摊或算式推算且未宣称独立直测、只是方法自定 `E1` 定义与国际直测口径不同时，程序单列非阻断 `fact_provenance_notes`（附 warning），不与虚标混为一谈。
   - **结构化配置分节统计纪律**：统计生产侧 YAML/JSON 配置文件中的证据等级或参数占比时，必须按完整结构分节解析（明确区分数值参数条目、过程图节点与代理绑定等不同段落并单独披露分母），严禁用扁平文本正则跨节混数。
   - **`background_db_gap` 零豁免铁律**：因背景数据库缺失导致的低代表性、代理替换或时空失配，在 `facts` / `findings` / `standards` 中标注 `root_cause: "background_db_gap"` 以便路由整改，但**绝不豁免、屏蔽或上调任何客观标准评分与前提冲突判定**。
2. **EU PEF / PEFCR / EF（表 20–25，尊重单碳范围自动豁免）**：
   - 当 `intake.indicators` 仅含单碳足迹指标（如 `["GWP100"]`）且未提交 `standards.pef` 时，系统自动将 `pef` 覆盖状态设为 `not_applicable`（避免把多类别 EF 16 项体系强加于纯碳足迹研究）。
   - 在多指标 EF 范围（或显式评估 PEF 时）：先走 DNM 判别路径（`1` / `2.1` / `2.2` / `3`），再核数据集级 DQR 与研究级 DQR（研究级 `rows` 必须关联 `pef.datasets` 由 §4.6.5.8 自动派生）；存在未解生命周期缺口、非 EF 代理超 10%、原生轴不足 EF 16 类或前提冲突时，`unconditional_eligible` 自动为 `false`，强制保留 `modeled_scope` 限制。
3. **US EPA DQI（EPA/600/R-16/096）**：
   - 流级五维（`standards.epa.flows`）：核查可靠性、时间、地域、技术与采集方法，严格遵守“计算与分摊不得评 1 分”及 15 年 / 0.8 市场份额的 `boundary_review` 规则。
   - 过程评审质量（`standards.epa.reviews`，表 10）：按独立第三方评审**专家类型数**评定，与 `independent_verified` 事实自动对账。
4. **JRC ILCD DQR（附录 A 式 3）**：
   - 核查六维（`TeR`、`GR`、`TiR`、`C`、`P`、`M`）及最弱项 `4·Xw` 加权公式；严禁用 `0`（不适用）掩盖已知缺失或代理事实（程序自动拦冲突并重算）。
5. **生态环境部 2025 指引附件 8 与数据格式规范（GB/T 43620-2023 / ISO/TS 14048:2002）**：
   - 在 `standards.normative` 中登记 `CN`（`public_guide`）与 `FORMAT`（缺授权正文锁定 `scope_only`），核验定量代表性、科学性、可追溯性、数据记录元数据及评审记录完整性。核查 TIDAS/ILCD JSON 时，交换单位定义在流属性/单位组链及 `prepared.json` 中，不得以原始交换节点缺少行内 `unit` 字段误判为缺单位；`dataQualityIndicators` 须按 ILCD 结构在 `dataSourcesTreatmentAndRepresentativeness` 或 `validation.review` 下核查，并区分前景过程与桥接/缓存过程。
6. **事实—标准前提自动对账（硬不变量 1）与可辨识性**：
   - 依赖共表分摊或多个不相交凭证时，使用 `evidence` 与 `bounds` 检验同源证据冲突与参数可辨识区间；`standards_eval.py` 自动输出原卡与条件重算双结果及三态前提状态（`conflict` / `no_conflict_found` / `unverified`）。

## 对应纯算子 (`bin/lca-eval calc`)
- `pef-dnm` / `pef-dqr`
- `epa-dqi` / `epa-review`
- `ilcd-dqr`
- `evidence` / `quality` / `bounds`
