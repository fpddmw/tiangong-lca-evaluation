# 天工 LCA 数据质量评测与方法科学基准工作台（Layer 2 v7.3 + Layer 3 v10）

企业只提供一块总电表，能判断哪种产品排放更低吗？即使无法排名，能否确定最值得调查的工序？这个工作台帮助研究者核实这类科学认识，再追查人或 AI 方法怎样得出这些认识、可靠到哪一步。

| 层 | 解决的问题 | 从哪里开始 |
|---|---|---|
| **L1 计算与证据** | 原表、物理约束和模型计算能支持什么？ | 只读接收，独立复算，按需选用 35 个纯算子或自编验证脚本 |
| **L2 成果质量** | 这份交付揭示了什么科学认识，在什么条件下可用？ | 独立审计单份交付，先写科学结论再补六方面 × 五类标准底账；另一路独立整理建模决策与运行内迭代 |
| **L3 方法研究** | 原方法自己解决了什么？不同方法在同一企业上有何差异与共同盲区？ | 合并 L2 两路材料与原件双向追查，独立评定五档科学完成程度（0–4）与五项能力定性诊断；各版封存后横向比较与 R11 信息池化 |

日常接手只需读三份文件：[第一性原理](AGENTS.md#principles) + [项目用语](GLOSSARY.md) + 对应角色的 1 份 Skill。操作细节见[工作台指南](docs/workbench.md)与[标准指南](docs/standards-guide.md)；仅在追溯历史决策时查阅[方法学总纲](docs/methodology.md)。盲评者只接收其角色获准的材料。

## 核心设计（已定版冻结）

- **主体中立、零侵入**：同一套评测适用于人或 AI 的交付；只读接收生产冻结发布或本地目录，自动隔离 `self_eval/` 和可执行代码，完整保留未交付产品与原始主张。
- **L2 客观底账**：自动核对原件事实与五类国际/国家标准前提，原生矩阵独立重解，严格守卫 `declared_claims`，离线报告自动反向回读（`verify`）；**正文呈现科学认识与成立边界，标准画像、计数与整改清单置入附录**。
- **L3 五档单评 + 非强制横向比较 + R11 科学发现**：
  - 单评取消小数档位（`.3/.7`）与精确紧邻档，保留**五档整数科学完成程度（`0 / 1 / 2 / 3 / 4` + `U` / `N/A`）**与**五项非数值能力定性诊断**，直接从单次运行内的决策与验证记录评价自检与迭代（不虚设跨版本“第 2 列纵向演进”）。
  - 横向比较允许**胜、负、实质相当、各有优势、证据不足**，不强行制造排名；**R11 信息池化以查明更多科学事实、发现共同盲区和遗漏证据为主要目的，不以挑错数量评价方法**；Bradley-Terry 仅为可选探索统计（`--exploratory-bt`），不作为小样本核心结论。
  - L3 报告（`method_review.md`、`comparison.md`、`benchmark_summary.md`、`benchmark_report.html`）一律**以科学认识为正文，评分与工程记录放入附录**。
- **版本冻结与历史保留**：当前维护 L2 `7.3.0` 与 L3 `10.0.0`（协议 `lca-bench-method/3` · 量表 `lca-method-rubric/3.0` · 核验策略 `lca-bench-check/4`）。历史 `/1` 与 `/2`（13 档）研究材料完整只读保留，复核时取出[对应 Git 提交](docs/archive/README.md)；**采用新五档量表须重新绑定无分数依据并独立评分，严禁直接换算旧分。**

## 快速上手（完整命令）

```bash
# 0. 查看内置权威标准注册表、六大评价方面与 35 个纯算子
bin/lca-eval standards

# 1. Layer 2：接收交付包 → 原生矩阵基线复算 → 校验底稿 → 生成离线报告并自动验真
bin/lca-eval intake --dir /path/to/frozen-dataset --study demo-v1
bin/lca-eval baseline demo-v1
bin/lca-eval check demo-v1 --eval evaluation.json --decisions decisions.json --save
bin/lca-eval report demo-v1
bin/lca-eval verify .local/studies/demo-v1/report/<edition>

# 2. Layer 3 单方法研究：核验 L2 并组装匿名视图 → 自主研究并锁定无分数依据
bin/lca-eval bench assemble-view <l2_report_dir> \
  --commission commission.json --out anon_view/ --mapping-out priv/mapping.json --redact <method_id>
# 研究者交付 work_dir/research.md 与无分数的 work_dir/assessment_basis.md（#overall + #coverage）
bin/lca-eval bench lock-basis work_dir/ \
  --view-manifest anon_view/view_manifest.json --mode clean_context --judge-package-out judge_pkg/

# 3. Layer 3 独立评分与原子封存：独立 Judge 先写无分判断，再按五档量表写 method_review.md 与 scores.json
bin/lca-eval bench check work_dir/ --view-dir anon_view/ --formal
bin/lca-eval bench seal work_dir/ --view-dir anon_view/ --out sealed_edition/
bin/lca-eval bench verify sealed_edition/

# 4. 跨方法比较、R11 信息池化与汇总出表（自动产出 benchmark_report.html、benchmark_summary.md 与标准 CSV）
bin/lca-eval bench verify <comparison_dir> --kind comparison --base-dir <manifest_dir>
bin/lca-eval bench tabulate editions_manifest.json --out bench_tables/
# 如确需在大样本上计算可选探索统计 Bradley-Terry（默认关闭，不作核心结论）：
bin/lca-eval bench tabulate editions_manifest.json --out bench_tables/ --exploratory-bt
```

## 离线交付物速览

- **Layer 2 报告与底账**：`index.html` / `report.md`（正文为研究认识、代表基线复算与主张成立边界；附录为审计态势、权威标准画像与补强清单）、`aspects.html` / `aspects.md`、`decisions.html` / `decisions.md`、`remediation_backlog.json` 及 6 张标准化 CSV（`tables/*.csv`）。
- **Layer 3 报告与统计表**：单评 `method_review.md` + `scores.json`（正文科学认识、附录五档评分与五项定性诊断）；汇总 `benchmark_report.html` + `benchmark_summary.md` + `original_method_scores.csv`、`capability_diagnostics.csv`、`pairwise_outcomes.csv`、`comparisons.csv`、`observation_evidence.csv`、`inter_rater_summary.csv`。

## 开发与验收命令

```bash
make check    # 编译检查 + 标准注册表与纯算子自检
make test     # 运行 L1、L2、L3 全量自动化测试
make demo     # 运行 Layer 2 合成多产品端到端演示
make demo-l3  # 运行 Layer 3 五档单评、非强制比较、R11 与出表合成演示
```

## 文档导航

- [工作台指南](docs/workbench.md)：材料准备、全部命令、报告结构与交接流程。
- [标准指南](docs/standards-guide.md) 与 [核验记录](docs/standards-verification.md)：国际/国家标准公式口径与算例。
- [方法学总纲与设计决策](docs/methodology.md#adr)：现行取舍与 D38 冻结记录。
- [历史版本索引](docs/archive/README.md)：复核早期 L2、`/1` 及 `/2`（13 档）封存成果的 Git 固定版本。
