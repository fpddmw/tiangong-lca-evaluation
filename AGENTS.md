# LCA 数据质量评测与方法科学基准工作台（评测与研究侧 · Layer 2 v7.1 + Layer 3 v9）

## 接手先读

所有接手本项目的人员与代理，在设计、开发、主持、审阅或交接前，先通读[方法学总纲与设计决策记录](docs/methodology.md)，再读当版工作流和对应 Skill。常规 L3 从 L2 的成果审计和独立决策记录合并回溯。只冻结真实委托，保留研究者自主选择，不得由评测方事后补造试题。改动研究口径时同步维护[决策记录](docs/methodology.md#adr)和[实现对照](docs/methodology.md#gaps)，注明继承、取代和待验证内容。

独立盲评仍按角色隔离。主持者负责先读全文，只向盲评者提供获准的通用原则及本角色材料，不把历史复盘、第二编、旧分或验收答案带入盲评上下文。[科学试评手册](docs/layer3-scientific-pilot.md)含对照条件与复算答案，仅供主持与事后复核。检验自主发现时先保留未见量表或模板的初稿，另记提示、补件与评审新增。

本仓提供**主体中立**的生命周期（LCA）三层评测与基准工作台：Layer 1 为确定性矩阵/算子与防穿越隔离底座，Layer 2（`EVALUATOR_VERSION = 7.1.0`）对任意单交付数据集执行**六大评价方面（Ⅰ–Ⅵ）× 国际/国家权威标准**客观盲评，Layer 3（`BENCHMARK_VERSION = 9.0.0`，现支持协议 `lca-bench-method/2` · 量表 `lca-method-rubric/2.0` · 核验策略 `lca-bench-check/3`，同时完整保留旧版 `lca-bench-method/1` / `lca-method-rubric/1.0` / `lca-bench-check/2` 与 `legacy_v8` `8.0.0` 分域只读兼容）在匿名核验视图上开展 LLM 主导的方法自主科学评价、干净上下文单一 13 档 `overall` 独立评分与 5 项非数值能力诊断、开放比较与动态 BAE 候选沉淀。当前仅完成工程协议与合成演示闭环，真实多产品企业独立盲评与量表校准仍待实证完成。详细指南见 [README.md](README.md)、[docs/workbench.md](docs/workbench.md) 与 [docs/standards-guide.md](docs/standards-guide.md)。

## 严格边界与安全红线

- **只读不写生产仓**：绝不修改相邻生产仓、不向远端推送、不执行交付包内的任何脚本或代码。企业输入一律视作只读数据。
- **`self_eval/` 严格隔离**：`intake` 阶段自动隔离一切 `self_eval/`（含 `self-eval/`）目录、生产自评意见与可执行脚本，仅记入 `deferred`；审计会话绝不读取未授权自评草稿。
- **不碰敏感本地研究**：所有企业资料、绝对路径、生成结果与评测报告均存放在被忽略的 `.local/` 中，严禁提交到版本库，严禁扫描 `.local/` 或猜测/覆盖既有研究与历史归档（旧版 v6/v5 归档仅通过 `archive` 只读查阅）。开发与测试仅使用临时目录与 `examples/` 中的合成试件。
- **不越权签发合规**：本工作台产出客观技术评测意见与可复现证据链，不得对外宣称第三方合规认证或正式签发声明。

## 标准工作流（原生入口）

当用户要求“评价某企业”“评价本地目录数据集”“对比两个版本”“继续上次评测”或“查看历史归档”时，主会话读取 [.agents/skills/lca-evaluation/SKILL.md](.agents/skills/lca-evaluation/SKILL.md) 并按以下流程推进：

1. **双模式接收 (`intake`)**：
   - 生产仓冻结发布：`bin/lca-eval intake --company <企业> [--version <版本>]`
   - 人类/第三方本地目录：`bin/lca-eval intake --dir <目录>`
   - 自动隔离 `self_eval/`，并锁定 `boundary`、`indicators`（适配单碳 `GWP100` 与多指标 `EF3.1-25`）、`background_db` 与 `declared_claims`。
2. **基线独立复算 (`baseline`)**：运行 `bin/lca-eval baseline <study>` 完成原生矩阵独立重解、声明对账、TIDAS 过程核验与交付分母统计。
3. **干净上下文独立分流**：
   - **数据质量独立审计**（[.agents/skills/lca-audit/SKILL.md](.agents/skills/lca-audit/SKILL.md)）：只看 `intake.json`、`baseline.json` 与核准原件，按 **六大评价方面（Ⅰ–Ⅵ）× 五类权威标准**自由使用 39 个内置纯算子或自编验证脚本，交付 `lca-eval/7` 格式的 `evaluation.json`。按方面参考 6 份轻量专业核查清单：`lca-significance`（方面 Ⅰ）、`lca-completeness`（方面 Ⅱ）、`lca-data-quality`（方面 Ⅲ）、`lca-modelling`（方面 Ⅳ）、`lca-uncertainty`（方面 Ⅴ）、`lca-synthesis`（方面 Ⅵ）。
   - **建模决策链整理**（[.agents/skills/lca-decisions/SKILL.md](.agents/skills/lca-decisions/SKILL.md)）：只看经清洗的 `history/events.jsonl`、本地历史笔记或授权生产轨迹快照，交付问题导向、可关联 `aspect_id`（Ⅰ–Ⅵ）并诚实区隔真实落地状态的 `decisions.json`。
4. **硬门控校验与 3 册统一离线报告**：
   - `bin/lca-eval check <study> --eval <path> [--decisions <path>] --save`
   - `bin/lca-eval report <study>`（输出 3 册统一报告 `index.html`/`report.md`、`aspects.html`/`aspects.md`、`decisions.html`/`decisions.md` + `remediation_backlog.json` + 6 张标准化分析 CSV `tables/*.csv` + 双向证据定位，并自动通过 `verify` 独立反向回读核验）
   - 版本对照：`bin/lca-eval diff <before> <after>`（清晰区分 `production_version` 与 `evaluator_version` 变化）；只读查看历史归档：`bin/lca-eval archive <study>`。
5. **Layer 3 LLM 主导方法科学评价基准（`lca-benchmark` / `lca-benchmark-judge` / `lca-benchmark-comparison` + `bin/lca-eval bench`）**：
   - 单方法研究与封存读取 [.agents/skills/lca-benchmark/SKILL.md](.agents/skills/lca-benchmark/SKILL.md)（单一权威冻结量表 `lca-method-rubric/2.0` 见 [.agents/skills/lca-benchmark/references/rubric.md](.agents/skills/lca-benchmark/references/rubric.md)），现行定版协议为 **`lca-bench-method/2`**（核验策略 `lca-bench-check/3`，D33 冻结）：依次经 `bench assemble-view --protocol lca-bench-method/2`（核验 L2 原版、照录开放委托 `scope_status`、生成全量无损 L2 导航、确定性脱敏并记录 `residual_anonymity_risk`；如需二次脱敏或重编代号一律走 `bench redact-view` 重算全量摘要）→ 开放首读并合并 L2 成果审计与独立决策记录双向追查、严格区隔 `已核实事实 / 条件推断 / 待验证假说` 及外部约束与方法自主贡献、按需独立复算 → 无分数依据固化 `bench lock-basis --judge-package-out`（`#overall` 四小节完成导向防过度压缩 + 单源 `#coverage` 无冲突，绑定冻结 `rubric_sha256`）→ 干净上下文调用 [.agents/skills/lca-benchmark-judge/SKILL.md](.agents/skills/lca-benchmark-judge/SKILL.md) 直读视图原件与完整 `research.md`、先形成无分五问科学完成程度判断（剥离评审补做、严禁以待验证假说扣分），再映射到冻结 2.0 量表签发单 Run 唯一 13 档细分小数 `overall`（含精确紧邻档防呆核对与 `U`/`N/A` 零折算）、5 项非数值 `capability_diagnostics`、根因正交 `observations[]`（须独立标题锚点）、纯底线 `execution_hygiene` 与可独立阅读的完整 `method_review.md` → `bench check --view-dir --formal` / `bench seal --view-dir` / `bench verify`。
   - 研究者与 Judge 只看各自授权的材料。评审前不打开开发者交接稿、验收记录、演示及旧分。交接摘要可证明材料一致，不能证明实际隔离。当前独立性最高记 `declared_independent`，工程模拟必须标记 `same_context` 和 `simulation: true`。补查请另存视图及私有映射，锁后修改依据必须保留父版并独立重评（`/2` 修订 `--affected-aspect overall`）。
   - 单方法全部原评封存核验后（`verify_comparison_bundle` 校验比较及封存时序不早于参与版次 `sealed_at`），方可开展两阶段物理遮分的开放匿名横向比较（`compared_questions` 防空壳与 `specified` 保底）、R11 信息池化校准、无企业均分的跨案例分布综合（先导开发案例须与正式批次严格分开）或动态 BAE 候选提炼，读取 [.agents/skills/lca-benchmark-comparison/SKILL.md](.agents/skills/lca-benchmark-comparison/SKILL.md)，并通过强制核验的 `bench tabulate` 出表（单 Run 绝不算 κ）。旧版 **`lca-bench-method/1`**（`lca-method-rubric/1.0` · `lca-bench-check/2`）与 **`legacy_v8`**（显式 `bench legacy-tabulate`）均完整保留分域只读兼容，严禁跨协议混表、跨口径换算或程序自动判胜；按 D33 评测口径已正式冻结进入规模化运行，跨评委评分分歧仍作为客观研究局限如实披露。

## 必须守住的三项科学硬不变量

1. **事实—标准前提自动对账**：核实原件事实（共表分摊、缺表计、代理均值、缺失及 `evidence_level_claimed` `E1–E5` 核验）与五类标准原卡输入自动程序对账，冲突显式暴露并附带条件重算结果；**`root_cause: "background_db_gap"` 仅作整改路由，对一切客观标准扣分与冲突零豁免**。
2. **标准与 `declared_claims` 完整性守门**：严禁提交旧版 `verdicts`/`lifecycle_audit`；保留全部冻结自声明主张与交付分母，存在 `S3` 缺口、未解发现、前提/规范/计算冲突、模型失败/未交付、比较区间跨零/翻转点可达、缺正向核实证据或全 `scope_only` 标准时硬性阻断 `status: "met"`。
3. **报告独立反向回读核验 (`verify`)**：独立解析 3 册 HTML、3 册 Markdown、6 张标准化 CSV、`remediation_backlog.json`、`evidence/record.json` 内建科学不变量及正反向锚点，拦截一切封存前后失真。
