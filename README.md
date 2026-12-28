# 天工 LCA 数据质量评测与方法科学基准工作台（Layer 2 v7.1 + Layer 3 v9）

**接手必读**　请先通读[方法学总纲与设计决策记录](docs/methodology.md)。其中记录了开放研究的目标、L2 如何进入 L3、老师的 Eval-DSL 与历版方案、[现状偏差](docs/methodology.md#gaps)和[已经否定的做法](docs/methodology.md#adr)。本页介绍当前实现。盲评材料按角色隔离。

一个**精简、主体中立、高置信度**的三层生命周期（LCA）评测与方法科学基准工作台（Layer 2 数据质量评测器 `EVALUATOR_VERSION = 7.1.0`；Layer 3 方法评价基准 `BENCHMARK_VERSION = 9.0.0`，现支持新协议 `lca-bench-method/2` / 量表 `lca-method-rubric/2.0` / 核验策略 `lca-bench-check/3`，同时完整保留旧版 `lca-bench-method/1` 与 `legacy_v8` `8.0.0` 分域只读兼容及动态 BAE 能力）。

- **Layer 1（确定性数学与物理隔离底座）**：原生技术矩阵独立重解（$Mx=f,\; g=Bx,\; h=Cg$）、39 个纯 LCA 算子、主张条件驱动反算（`extract_drivers`）、建模/抽样自反探针与全模型跨版伴随偏移（`collateral_diff`）。
- **Layer 2（单交付主体中立数据质量盲评 · v7.1）**：无论待评数据集由人类 LCA 顾问、企业碳管理团队还是 AI 工具构建，一律执行**六大评价方面（Ⅰ–Ⅵ）× 五类国际与国家权威标准**、事实前提自动对账（`background_db_gap` 零豁免）与报告反向回读核验，产出 **3 册统一离线报告、`remediation_backlog.json` 与 6 张标准化分析 CSV**。
- **Layer 3（LLM 主导的自主方法评价基准 · v9 / `lca-bench-method/2`）**：由 LLM 掌握科学调查权、裁决权、评分权与报告撰写权。当前协议 **`lca-bench-method/2`**（量表 `lca-method-rubric/2.0` · 核验策略 `lca-bench-check/3`）支持开放委托 `scope_status`（`products`/`claims`/`indicators` 分标 `specified | open | unknown`）、全量无损 L2 导航、`assessment_basis.md` 内 `#overall` 四小节防过度压缩无分依据与单源 `#coverage`、单 Run 唯一 **`overall`** 13 档细分小数评分（含精确紧邻档 `adjacent_lower`/`adjacent_higher` 防呆核对与 `U`/`N/A` 零折算，取消孤立 `M1–M6` 数字分）、5 项非数值 `capability_diagnostics`、根因正交 `observations[]`、纯底线 `execution_hygiene` 剥离、开放比较强制非空 `compared_questions` 防空壳与跨案例无均值分布汇总。Python 严格退回至 L2 原版核验只读接入、已知标识与主机路径确定性脱敏防漏检、时间边界隔离、依据锁（含 `rubric_sha256`）与交接包完整性核验（`lock-basis`/`check`/`seal`/`verify`）及强制核验后无畸变出表（`tabulate`，单 Run 绝不算 κ），同会话记 `same_context`，交接包和时间记录最高支持 `declared_independent`，严禁程序推分、均值代评或按分差自动判胜。旧版 **`lca-bench-method/1`**（`lca-method-rubric/1.0` · `lca-bench-check/2`）与 **`legacy_v8`**（显式 `bench legacy-tabulate`）均完整保留只读兼容与分域校验，严禁跨协议混表或跨口径换算。**按 D33 评测口径、工作流与冻结 `2.0` 量表已正式定版可投入规模化运行，不同评委家族间的评分分歧仍作为客观研究局限如实披露。**

**开展 L3 试评**　主持人按[科学试评手册](docs/layer3-scientific-pilot.md)分发匿名材料。先验证研究者能自行连接 L2 事实与决策，再分别检查无分依据保真和同锁独立判分。[论文取材示例](docs/layer3-scientific-pilot.md#paper)展示如何从评审记录回到原件、反例与可声明的范围。手册含对照条件，禁止发给盲评者。

## 核心能力

- **主体中立的双模式接入与 `self_eval/` 严格隔离**：既支持无缝对接冻结生产发布包（`lca-handoff/1` + `lca-release/1`，`--company`），也支持直接接收生产仓导出的最小稳定交付包（`lca-delivery-pkg/1`）或任意人类/第三方本地冻结数据集目录（`--dir`）；在 `intake` 阶段自动严格隔离 `self_eval/`（含 `self-eval/`）、自评意见与可执行脚本，并显式锁定 `boundary`、`indicators`（自动适配单碳足迹 `GWP100` 与多指标 `EF3.1-25`）、`background_db` 与 `declared_claims`。
- **原生矩阵独立复算与物理体检**：直接重解技术矩阵（$Mx=f,\; g=Bx,\; h=Cg$）、核验声明值与截断端口、诊断图拓扑与循环回路、核查 TIDAS 过程清单与引用一致性，显式保留未交付产品与缺件排除模型分母。
- **六大评价方面（Ⅰ–Ⅵ）× 五类国际/国家权威标准严格独立对标**：
  - **方面 Ⅰ（`I_significance` · 重要性与关键议题）**：EU PEF §6.3 四层热点、ISO 14040/14044、GB/T 24040/24044、GHG Ch.6–7
  - **方面 Ⅱ（`II_completeness` · 系统边界、完整性与物理守恒）**：EU PEF §4.6.3–4.6.4（3% 双分母截断）、US EPA 表 12、ISO 14044/14067、GB/T 24044/24067-2024、ILCD、GHG、生态环境部 2025 指引
  - **方面 Ⅲ（`III_data_quality` · 数据质量、代表性与可辨识性）**：EU PEF DNM/DQR（单碳 `GWP100` 自动判 `not_applicable`）、US EPA DQI/表 10、JRC ILCD 六维 DQR、生态环境部 2025 指引附件 8、GB/T 43620 / ISO 14048
  - **方面 Ⅳ（`IV_modelling` · 前景过程结构、多功能性与分配）**：ISO 14044 / GB/T 24044 分配层级、EU PEF §4.4–4.5 / CFF、ILCD、GHG Ch.9、生态环境部 2025 指引附件 9、TIDAS
  - **方面 Ⅴ（`V_uncertainty` · 不确定性、敏感性与结论稳健性）**：ecoinvent v3 Pedigree（§10.1–2 表 10.3–10.5，显式 `propagated` 标志）、ISO 14044 / ISO/TS 14074 比较稳健性、GHG Ch.10
  - **方面 Ⅵ（`VI_enterprise_consistency` · 企业多产品一致性、组织总账与外部参照）**：ISO 14072 组织总账、ISO 14071 评审独立性、ISO 14025/14027 EPD/PCR 可比性、GHG Ch.11–13、生态环境部 2025 指引附件 1–7
- **三项不可绕过的科学硬不变量 & 非豁免根因路由**：
  1. **事实—标准前提自动对账**：实测/分摊/代理/缺失事实（含 `evidence_level_claimed` `E1–E5` 核验）与五类标准原卡输入自动程序对账，输出原卡 + 条件重算双结果；`root_cause`（`foreground_evidence_gap` / `foreground_modeling_error` / `background_db_gap`）仅用于整改路由，**`background_db_gap` 永不豁免任何客观扣分或冲突**。
  2. **标准与 `declared_claims` 完整性守门**：拒绝旧版 `verdicts`/`lifecycle_audit`；冻结自声明主张原文不可篡改；存在 `S3` 缺口、未解发现、前提/规范/计算冲突、模型失败/未交付、比较区间跨零/翻转点可达、缺正向核实证据或仅 `scope_only` 标准时，程序硬性阻断 `status: "met"`。
  3. **独立反向回读核验 (`verify`)**：独立解析 3 册 HTML、3 册 Markdown、6 张标准化 CSV、`remediation_backlog.json`、`evidence/record.json` 内部科学不变量与正反向锚点，拦截封存前后任何失真。
- **全周期建模决策链、人工介入（HITL）与版本对照 (`diff`)**：自动从最早版本（`v1 → … → vN`）顺时序串联经清洗的 `history/events.jsonl` 或生产轨迹快照，一键提取全部人工介入（`read --human`），支持可选 `aspect_id` 关联至六大方面并输出 `tables/decisions-effort.csv`；`diff`（`lca-diff/7`）严格区分 `(production_version, evaluator_version)` 变化。

## 快速上手

```bash
# 查看全部权威标准注册表、六大评价方面与 39 个纯 LCA 算子
bin/lca-eval standards

# 1. 接收本地冻结数据集目录（或用 --company 接收生产冻结发布）
bin/lca-eval intake --dir /path/to/frozen-dataset --study demo-v1

# 2. 运行确定性基线复算（矩阵重解、声明对账、TIDAS 与交付分母）
bin/lca-eval baseline demo-v1

# 3. 按 lca-eval/7 校验评测底稿与建模决策链并保存版本快照
bin/lca-eval check demo-v1 --eval evaluation.json --decisions decisions.json --save

# 4. 生成 3 册统一离线报告 + remediation_backlog.json + 6 张标准 CSV 并自动完成反向核验
bin/lca-eval report demo-v1

# 5. 独立二次核验报告包 / 对照两个版本（区分生产版与评测器版）/ 只读查看旧版归档
bin/lca-eval verify .local/studies/demo-v1/report/<edition>
bin/lca-eval diff demo-v1 demo-v2
bin/lca-eval archive <v7-or-legacy-v6-v5-study>

# 6. Layer-3 方法评价工程底座 (`bin/lca-eval bench` · 现支持 lca-bench-method/2，保留 /1 与 legacy_v8 分域兼容)
bin/lca-eval bench assemble-view <l2_report_dir> --protocol lca-bench-method/2 --commission commission.json --out anon_view/ --mapping-out priv/mapping.json --redact <method_id>
# 如需二次脱敏或重编代号（自动重算全量摘要并校验科学保真）：
bin/lca-eval bench redact-view anon_view/ --mapping priv/mapping.json --out anon_view_v2/ --mapping-out priv/mapping_v2.json --redact <extra_token>
# 研究者先通读匿名委托与无损 L2 导航，交付 work_dir/research.md 与无分数的 assessment_basis.md（#overall 四小节 + 单源 #coverage）
bin/lca-eval bench lock-basis work_dir/ --view-manifest anon_view/view_manifest.json --mode clean_context --judge-package-out judge_pkg/
# 新会话的 Judge 只读交接包、量表（2.0）和匿名视图，写 method_review.md 与 scores.json（单条 overall 13 档 + 5 项非数值诊断 + observations + execution_hygiene）
bin/lca-eval bench check work_dir/ --view-dir anon_view/ --formal
bin/lca-eval bench seal work_dir/ --view-dir anon_view/ --out sealed_edition/
bin/lca-eval bench verify sealed_edition/
bin/lca-eval bench tabulate editions_manifest.json --out bench_tables/
# 自选 Layer 1 独立复算工具 & 显式旧版 v8 只读复现（严禁与 /2 或 /1 混表）
bin/lca-eval bench drivers model_a/prepared.json --prepared-b model_b/prepared.json --claim-kind abs_delta --reflexivity
bin/lca-eval bench collateral-diff before_scores.json after_scores.json --claimed-model M1 --claimed-axis <uuid>
bin/lca-eval bench legacy-tabulate v8_records.json --out legacy_v8_tables/
```

## 离线交付物速览

- **3 册统一报告**：`index.html` / `report.md`（执行摘要与总览）、`aspects.html` / `aspects.md`（六大方面 × 权威标准与原生复算专章）、`decisions.html` / `decisions.md`（建模决策链与 HITL 追溯）
- **下一版本迭代队列**：`remediation_backlog.json`（按严重度与影响占比估算排序的优先级整改清单）
- **6 张标准化分析 CSV**：`tables/aspects-standards.csv`、`tables/recomputation.csv`、`tables/gaps-backlog.csv`、`tables/facts-premises.csv`、`tables/declared-claims.csv`、`tables/decisions-effort.csv`

## 常用开发与验证命令

```bash
make check    # 编译检查 + 标准注册表与纯算子自检
make test     # 运行完整自动化测试套件（含 L1/L2 硬不变量与 L3 A1–C6 工程验收测试）
make demo     # 运行 Layer 2 合成多产品端到端演示（覆盖目录模式与发布模式）
make demo-l3     # 当前 /2 合成工程演示，固定模拟分只测读写
make demo-l3-v1  # 旧 /1 合成复现。两种演示均排除在独立双评之外
```

## 已公开独立核验评测报告（历史归档集）

- [reports/README.md](reports/README.md) — 4 套已封存的历史归档公开评测报告与决策链总览（保留原版只读归档格式）：
  - **正泰电气（`chint-electric` 生产版 `v1 → v6`）**：[执行摘要](reports/chint-electric-v6/report.md) · [五类标准](reports/chint-electric-v6/standards.md) · [技术审计](reports/chint-electric-v6/technical.md) · [决策链 & HITL](reports/chint-electric-v6/decisions.md)
  - **天合光能（`trina-solar` 生产版 `v1 → v5`）**：[执行摘要](reports/trina-solar-v5/report.md) · [五类标准](reports/trina-solar-v5/standards.md) · [技术审计](reports/trina-solar-v5/technical.md) · [决策链 & HITL](reports/trina-solar-v5/decisions.md)
  - **启源精密新材料（纯合成全盲测）**：[执行摘要](reports/synthetic-qiyuan-v1/report.md) · [五类标准](reports/synthetic-qiyuan-v1/standards.md) · [决策链](reports/synthetic-qiyuan-v1/decisions.md)
  - **星曜精密陶瓷（纯合成多版 HITL 专项）**：[决策链 & HITL](reports/synthetic-xingyao-v3-hitl/decisions.md) · [HITL CSV](reports/synthetic-xingyao-v3-hitl/tables/human-interventions.csv)

## 文档导航

- [Layer 3 研究与交接](docs/workbench.md) · [开发者验收记录](docs/layer3-v9-acceptance.md)（评审完成后再读）
- [docs/workbench.md](docs/workbench.md) — v7 工作台使用手册、`lca-eval/7` 轻契约、CLI 命令、3 册报告、`remediation_backlog.json` 与 6 张分析 CSV
- [docs/standards-guide.md](docs/standards-guide.md) — 六大评价方面 × 五类权威标准独立口径、事实前提对账法则与 `declared_claims` 客观状态定义
- [docs/standards-verification.md](docs/standards-verification.md) — 五类权威标准一手原文与公开算例独立核验记录（v7 对齐）
- [docs/reference/](docs/reference/) — 历史 v1 方法规范与细项对照参考资料（只读归档）
- [AGENTS.md](AGENTS.md) — Agent 协作规约与安全隔离边界
