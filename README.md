# 天工 LCA 数据质量评测与 B³AE 科学基准工作台（Layer 2 v7.1 + Layer 3 v8）

一个**精简、主体中立、高置信度**的三层生命周期（LCA）评测与跨方法科学基准工作台（Layer 2 数据质量评测器 `EVALUATOR_VERSION = 7.1.0`；Layer 3 B³AE 跨方法基准 `BENCHMARK_VERSION = 8.0.0`，已承接原归档研究仓 `tiangong-lca-research` 的跨企业基准与动态 BAE 能力）。

- **Layer 1（确定性数学与物理隔离底座）**：原生技术矩阵独立重解（$Mx=f,\; g=Bx,\; h=Cg$）、39 个纯 LCA 算子、主张条件驱动反算（`extract_drivers`）、建模/抽样自反探针、全模型跨版伴随偏移（`collateral_diff`）与三视图防穿越 SHA-256 锁。
- **Layer 2（单交付主体中立数据质量盲评 · v7.1）**：无论待评数据集由人类 LCA 顾问、企业碳管理团队还是 AI 工具构建，一律执行**六大评价方面（Ⅰ–Ⅵ）× 五类国际与国家权威标准**、事实前提自动对账（`background_db_gap` 零豁免）与报告反向回读核验，产出 **3 册统一离线报告、`remediation_backlog.json` 与 6 张标准化分析 CSV**。
- **Layer 3（B³AE 跨方法自主科学基准 · v8）**：在物理隔离三视图（`01_discovery_view` → `02_ex_ante_view` + SHA-256 锁 → `03_ex_post_view`）上评价方法本身的认识论决策能力（3 条跨边不变量、按 `artifact_only` / `artifact_and_trace` 分层）、纵向迭代三联量与主张五态对位（含防自签规则 `R11` 与反身修正 `eval_challenges`），并生成透明 0–1 论文主表与诊断表。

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

# 6. Layer-3 B³AE 跨方法科学基准薄 CLI (`bin/lca-eval bench`)
bin/lca-eval bench drivers model_a/prepared.json --prepared-b model_b/prepared.json --claim-kind abs_delta --reflexivity
bin/lca-eval bench collateral-diff before_scores.json after_scores.json --claimed-model M1 --claimed-axis <uuid>
bin/lca-eval bench lock-ex-ante out/SQ-1/ex_ante.json --view-manifest views/02_ex_ante_view/SQ-1/view_manifest.json
bin/lca-eval bench verify-ex-post out/SQ-1/ex_post.json --ex-ante out/SQ-1/ex_ante.json --lock out/SQ-1/ex_ante.lock.json --view-manifest views/03_ex_post_view/SQ-1/view_manifest.json
bin/lca-eval bench tabulate records_manifest.json --out bench_tables/
```

## 离线交付物速览

- **3 册统一报告**：`index.html` / `report.md`（执行摘要与总览）、`aspects.html` / `aspects.md`（六大方面 × 权威标准与原生复算专章）、`decisions.html` / `decisions.md`（建模决策链与 HITL 追溯）
- **下一版本迭代队列**：`remediation_backlog.json`（按严重度与影响占比估算排序的优先级整改清单）
- **6 张标准化分析 CSV**：`tables/aspects-standards.csv`、`tables/recomputation.csv`、`tables/gaps-backlog.csv`、`tables/facts-premises.csv`、`tables/declared-claims.csv`、`tables/decisions-effort.csv`

## 常用开发与验证命令

```bash
make check   # 编译检查 + 标准注册表与纯算子自检
make test    # 运行完整自动化测试套件（含权威数值对标与三项硬不变量反例测试）
make demo    # 运行合成多产品端到端演示（覆盖目录模式与发布模式）
```

## 已公开独立核验评测报告（历史归档集）

- [reports/README.md](reports/README.md) — 4 套已封存的历史归档公开评测报告与决策链总览（保留原版只读归档格式）：
  - **正泰电气（`chint-electric` 生产版 `v1 → v6`）**：[执行摘要](reports/chint-electric-v6/report.md) · [五类标准](reports/chint-electric-v6/standards.md) · [技术审计](reports/chint-electric-v6/technical.md) · [决策链 & HITL](reports/chint-electric-v6/decisions.md)
  - **天合光能（`trina-solar` 生产版 `v1 → v5`）**：[执行摘要](reports/trina-solar-v5/report.md) · [五类标准](reports/trina-solar-v5/standards.md) · [技术审计](reports/trina-solar-v5/technical.md) · [决策链 & HITL](reports/trina-solar-v5/decisions.md)
  - **启源精密新材料（纯合成全盲测）**：[执行摘要](reports/synthetic-qiyuan-v1/report.md) · [五类标准](reports/synthetic-qiyuan-v1/standards.md) · [决策链](reports/synthetic-qiyuan-v1/decisions.md)
  - **星曜精密陶瓷（纯合成多版 HITL 专项）**：[决策链 & HITL](reports/synthetic-xingyao-v3-hitl/decisions.md) · [HITL CSV](reports/synthetic-xingyao-v3-hitl/tables/human-interventions.csv)

## 文档导航

- [docs/workbench.md](docs/workbench.md) — v7 工作台使用手册、`lca-eval/7` 轻契约、CLI 命令、3 册报告、`remediation_backlog.json` 与 6 张分析 CSV
- [docs/standards-guide.md](docs/standards-guide.md) — 六大评价方面 × 五类权威标准独立口径、事实前提对账法则与 `declared_claims` 客观状态定义
- [docs/standards-verification.md](docs/standards-verification.md) — 五类权威标准一手原文与公开算例独立核验记录（v7 对齐）
- [docs/reference/](docs/reference/) — 历史 v1 方法规范与细项对照参考资料（只读归档）
- [AGENTS.md](AGENTS.md) — Agent 协作规约与安全隔离边界
