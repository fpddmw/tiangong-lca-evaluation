# LCA 数据质量评测与决策链工作台（研究与评审侧）

本仓提供**主体中立**的从摇篮到坟墓生命周期（LCA）数据质量客观评测与建模决策链整理工作台。待评数据集无论来自人类团队还是 AI 工具，均执行相同的国际/国家标准、独立矩阵复算与反向回读核验。详细指南见 [README.md](README.md)、[docs/workbench.md](docs/workbench.md) 与 [docs/standards-guide.md](docs/standards-guide.md)。

## 严格边界与安全红线

- **只读不写生产仓**：绝不修改相邻生产仓、不向远端推送、不执行交付包内的任何脚本或代码。企业输入一律视作只读数据。
- **不碰敏感本地研究**：所有企业资料、绝对路径、生成结果与评测报告均存放在被忽略的 `.local/` 中，严禁提交到版本库，严禁扫描 `.local/` 或猜测/覆盖既有研究与历史归档。开发与测试仅使用临时目录与 `examples/` 中的合成试件。
- **不越权签发合规**：本工作台产出客观技术评测意见与可复现证据链，不得对外宣称第三方合规认证或正式签发声明。

## 标准工作流（原生入口）

当用户要求“评价某企业”“评价本地目录数据集”“对比两个版本”“继续上次评测”或“查看历史归档”时，主会话读取 [.agents/skills/lca-evaluation/SKILL.md](.agents/skills/lca-evaluation/SKILL.md) 并按以下流程推进：

1. **双模式接收 (`intake`)**：
   - 生产仓冻结发布：`bin/lca-eval intake --company <企业> [--version <版本>]`
   - 人类/第三方本地目录：`bin/lca-eval intake --dir <目录>`
2. **基线独立复算 (`baseline`)**：运行 `bin/lca-eval baseline <study>` 完成原生矩阵独立重解、声明对账、TIDAS 过程核验与交付分母统计。
3. **干净上下文独立分流**：
   - **数据质量独立审计**（[.agents/skills/lca-audit/SKILL.md](.agents/skills/lca-audit/SKILL.md)）：只看 `intake.json`、`baseline.json` 与核准原件，按 6 阶段边界与 5 类权威标准自由使用纯算子或自编验证脚本，交付 `evaluation.json`。按需参考 6 份轻量专业核查清单（`lca-significance`、`lca-completeness`、`lca-data-quality`、`lca-modelling`、`lca-uncertainty`、`lca-synthesis`）。
   - **建模决策链整理**（[.agents/skills/lca-decisions/SKILL.md](.agents/skills/lca-decisions/SKILL.md)）：只看授权历史与笔记差异，交付问题导向、区隔落地状态的 `decisions.json`。
4. **硬门控校验与 4 册离线报告**：
   - `bin/lca-eval check <study> --eval <path> [--decisions <path>] --save`
   - `bin/lca-eval report <study>`（生成 HTML + SVG + Markdown + CSV + 双向证据定位，并自动通过 `verify` 独立反向回读核验）

## 必须守住的三项科学硬不变量

1. **事实—标准前提绑定**：核实原件事实（共表分摊、缺表计、代理均值、缺失等）与五类标准原卡输入自动程序对账，冲突显式暴露并附带条件重算结果。
2. **用途—证据显式对齐与 `L1` 守门**：保留全部冻结原命题与交付分母，存在 `S3` 缺口、前提/规范冲突、模型失败/未交付、声明/引用冲突或跨零比较区间时硬性阻断 `L1`；较弱限定结论单列且禁用 `L1`。
3. **报告独立反向回读核验 (`verify`)**：独立解析 HTML、Markdown、CSV 全部列与 `evidence/record.json` 内建科学不变量及正反向锚点，拦截一切封存前后失真。
