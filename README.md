# 天工 LCA 数据质量评测与方法科学基准工作台（Layer 2 v7.2 + Layer 3 v9）

企业只提供一块总电表，能判断哪种产品排放更低吗？即使无法排名，能否确定最值得调查的工序？这个工作台帮助研究者核实这类判断，再追查人或 AI 怎样得到它们。

| 层 | 解决的问题 | 从哪里开始 |
|---|---|---|
| L1 计算与证据 | 原表、物理约束和模型计算能支持什么？ | 只读接收，独立复算，按需选用 39 个算子或自编验证脚本 |
| L2 成果质量 | 哪些认识成立，在什么条件下可用？ | 独立审计单份交付，查六方面和五类标准。另一路独立整理当时的决策 |
| L3 方法研究 | 原方法自己解决了什么？换一种方法有何差异？ | 合并两路记录、回查原件，独立评审。各版封存后先遮分比较 |

维护者和主持人先读[方法学总纲](docs/methodology.md)。另见[第一性原理](AGENTS.md#principles)、[用语](GLOSSARY.md)、[工作台指南](docs/workbench.md)与[标准指南](docs/standards-guide.md)。盲评者只接收其角色获准的材料。

## 核心能力

- 同一套评测适用于人或 AI 的交付。接收生产冻结发布或本地目录，自动隔离自评和可执行代码。保留未交付产品与原始主张。
- L2 独立核对事实与标准前提，复算原模型并验证声明，报告可反向回读。客观缺口仍保留，方法责任另查。
- L3 v9 使用 `lca-bench-method/2`，由研究者和独立评委判断贡献，程序不推分。旧版仅分域只读。真实任务中的稳定性仍需验证。
- 主持人按[科学试评手册](docs/layer3-scientific-pilot.md)分发材料。手册含对照条件，禁止发给盲评者。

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
# 独立 Judge 先读交接包和匿名视图，写下无分判断后才接收量表、模板，完成 method_review.md 与 scores.json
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

- **3 册统一报告**：`index.html` / `report.md`（研究认识、适用条件和审计总览）、`aspects.html` / `aspects.md`（六大方面 × 权威标准与原生复算专章）、`decisions.html` / `decisions.md`（建模决策链与 HITL 追溯）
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

- [工作台指南](docs/workbench.md)涵盖所需材料、命令、报告与交接流程。
- [标准指南](docs/standards-guide.md)和[核验记录](docs/standards-verification.md)说明标准口径及算例。
- [设计决策](docs/methodology.md#adr)记录现行取舍。历史资料包括[早期方法规范](docs/reference/)和[施工、交接与验收记录](docs/archive/)，只供维护和事后复核。
