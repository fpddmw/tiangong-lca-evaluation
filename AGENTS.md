# LCA 数据质量评测与决策链工作台（研究与评审侧 · v7）

本仓提供**主体中立**的生命周期（LCA）数据质量客观评测与建模决策链整理工作台（`EVALUATOR_VERSION = 7.0.0`）。待评数据集无论来自人类团队还是 AI 工具，均执行相同的**六大评价方面（Ⅰ–Ⅵ）× 国际/国家权威标准**体系、原生矩阵独立复算与反向回读核验（v7 已彻底废除旧版自创 `L1–L4` / `V1–V4` 分级）。详细指南见 [README.md](README.md)、[docs/workbench.md](docs/workbench.md) 与 [docs/standards-guide.md](docs/standards-guide.md)。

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

## 必须守住的三项科学硬不变量

1. **事实—标准前提自动对账**：核实原件事实（共表分摊、缺表计、代理均值、缺失及 `evidence_level_claimed` `E1–E5` 核验）与五类标准原卡输入自动程序对账，冲突显式暴露并附带条件重算结果；**`root_cause: "background_db_gap"` 仅作整改路由，对一切客观标准扣分与冲突零豁免**。
2. **标准与 `declared_claims` 完整性守门**：严禁提交旧版 `verdicts`/`lifecycle_audit`；保留全部冻结自声明主张与交付分母，存在 `S3` 缺口、未解发现、前提/规范/计算冲突、模型失败/未交付、比较区间跨零/翻转点可达、缺正向核实证据或全 `scope_only` 标准时硬性阻断 `status: "met"`。
3. **报告独立反向回读核验 (`verify`)**：独立解析 3 册 HTML、3 册 Markdown、6 张标准化 CSV、`remediation_backlog.json`、`evidence/record.json` 内建科学不变量及正反向锚点，拦截一切封存前后失真。
