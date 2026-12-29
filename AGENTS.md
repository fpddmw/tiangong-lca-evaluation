# LCA 数据质量评测与方法科学基准工作台（评测与研究侧 · Layer 2 v7.2 + Layer 3 v9）

<a id="principles"></a>

## 第一性原理

**在现有信息条件下，尽可能获得可靠、有用的认识，并准确说明这些认识能够成立到什么程度。**

研究人或 AI 面对真实、资料不全的企业，怎样理解生产过程、建立模型、检验并修正结论。我们要知道交付让人多懂了什么，原方法怎样做到的，换一种方法或条件后是否依然有效。以下原则优先于默认的审计习惯、评分偏好和模板。

- **先理解生产。** 从真实委托和原件出发。未指定的产品、假设、问题、工具、调查路径和停止条件由研究者自主选择。不得事后补造试题。六方面和标准用于查漏与核实，不预定答案。
- **缺数据时继续问。** 可以估算、类比、求界或另找解释。说明依据和假设改变后的后果。用证据证明无法区分两种情况也有价值。未查、无权查看和确实无法分辨要分清。
- **按实际影响判断。** 主动找反证，也找仍成立的结论。说明哪些能用、哪些须附条件、哪些要撤回，什么新材料能改判。不凑优点或缺点，不用条数和篇幅评优。客观缺陷及标准不符合仍完整记录。
- **把成果归给实际完成者。** 分清原资料、人工帮助、原方法、工具提示和评审新增。依据当时可用的信息判断，缺记录就保留未知。复算一致不等于实测准确。
- **先判断，后评分。** 去掉分数，读者仍应看懂具体贡献、局限和分歧。不得按分差自动判胜，允许各有优势或证据不足。
- **直接说发生了什么。** 修了脚本就说修了什么、影响哪个结果。新增规则或字段前说明已有机制解决不了的实际问题，优先简化。研究目的、[核心概念](GLOSSARY.md)和评分依据的变更由科研负责人决定，AI 可提出建议。

## 接手先读

所有接手本项目的人员与代理，在设计、开发、主持、审阅或交接前，先通读[方法学总纲与设计决策记录](docs/methodology.md)，再读当版工作流和对应 Skill。常规 L3 从 L2 的成果审计和独立决策记录合并回溯。只冻结真实委托，保留研究者自主选择，不得由评测方事后补造试题。改动研究口径时同步维护[决策记录](docs/methodology.md#adr)和[实现对照](docs/methodology.md#gaps)，注明继承、取代和待验证内容。

独立盲评仍按角色隔离。主持者负责先读全文，只向盲评者提供获准的通用原则及本角色材料，不把历史复盘、第二编、旧分或验收答案带入盲评上下文。[科学试评手册](docs/layer3-scientific-pilot.md)含对照条件与复算答案，仅供主持与事后复核。检验自主发现时先保留未见量表或模板的初稿，另记提示、补件与评审新增。

操作见[工作台指南](docs/workbench.md)和[标准指南](docs/standards-guide.md)。本仓只评价成果与方法，不替生产者改模型。真实企业的独立对照与量表校准仍待实证。 当前代码只维护[现行版本](evaluation/versions.py)。需要复核旧结果时，在独立目录中取出[对应 Git 版本](docs/archive/README.md)，只读使用获准的原始材料。

## 严格边界与安全红线

- **只读不写生产仓**：绝不修改相邻生产仓、不向远端推送、不执行交付包内的任何脚本或代码。企业输入一律视作只读数据。
- **`self_eval/` 严格隔离**：`intake` 阶段自动隔离一切 `self_eval/`（含 `self-eval/`）目录、生产自评意见与可执行脚本，仅记入 `deferred`；审计会话绝不读取未授权自评草稿。
- **不碰敏感本地研究**：所有企业资料、绝对路径、生成结果与评测报告均存放在被忽略的 `.local/` 中，严禁提交到版本库，严禁扫描 `.local/` 或猜测/覆盖既有研究与历史归档。开发与测试仅使用临时目录与 `examples/` 中的合成试件。
- **不越权签发合规**：本工作台产出客观技术评测意见与可复现证据链，不得对外宣称第三方合规认证或正式签发声明。

## 标准工作流（原生入口）

当用户要求“评价某企业”“评价本地目录数据集”“对比两个版本”“继续上次评测”或“查看历史归档”时，主会话读取 [.agents/skills/lca-evaluation/SKILL.md](.agents/skills/lca-evaluation/SKILL.md) 并按以下流程推进：

1. **双模式接收 (`intake`)**：
   - 生产仓冻结发布：`bin/lca-eval intake --company <企业> [--version <版本>]`
   - 人类/第三方本地目录：`bin/lca-eval intake --dir <目录>`
   - 自动隔离 `self_eval/`，并锁定 `boundary`、`indicators`（适配单碳 `GWP100` 与多指标 `EF3.1-25`）、`background_db` 与 `declared_claims`。
2. **基线独立复算 (`baseline`)**：运行 `bin/lca-eval baseline <study>` 完成原生矩阵独立重解、声明对账、TIDAS 过程核验与交付分母统计。
3. **干净上下文独立分流**：
   - **数据质量独立审计**（[.agents/skills/lca-audit/SKILL.md](.agents/skills/lca-audit/SKILL.md)）：只看 `intake.json`、`baseline.json` 与核准原件，按 **六大评价方面（Ⅰ–Ⅵ）× 五类权威标准**自由使用 35 个内置纯算子或自编验证脚本，交付 `lca-eval/7` 格式的 `evaluation.json`。按方面参考 6 份轻量专业核查清单：`lca-significance`（方面 Ⅰ）、`lca-completeness`（方面 Ⅱ）、`lca-data-quality`（方面 Ⅲ）、`lca-modelling`（方面 Ⅳ）、`lca-uncertainty`（方面 Ⅴ）、`lca-synthesis`（方面 Ⅵ）。
   - **建模决策链整理**（[.agents/skills/lca-decisions/SKILL.md](.agents/skills/lca-decisions/SKILL.md)）：只看经清洗的 `history/events.jsonl`、本地历史笔记或授权生产轨迹快照，交付问题导向、可关联 `aspect_id`（Ⅰ–Ⅵ）并诚实区隔真实落地状态的 `decisions.json`。
4. **硬门控校验与 3 册统一离线报告**：
   - `bin/lca-eval check <study> --eval <path> [--decisions <path>] --save`
   - `bin/lca-eval report <study>`（输出 3 册统一报告 `index.html`/`report.md`、`aspects.html`/`aspects.md`、`decisions.html`/`decisions.md` + `remediation_backlog.json` + 6 张标准化分析 CSV `tables/*.csv` + 双向证据定位，并自动通过 `verify` 独立反向回读核验）
   - `bin/lca-eval diff <before> <after>` 在同一评测口径下对比两次交付。`bin/lca-eval archive <study>` 只读查看现行研究的快照和报告列表。
5. **Layer 3 方法研究**
   - [准备与研究](.agents/skills/lca-benchmark/SKILL.md)按 D33 使用 `lca-bench-method/2`。照录委托，核验、匿名组包。允许回查未引用的获准原件。研究者先自主调查，再整理无分依据。区分已核实事实、条件推断和待验证假说。
   - [独立评委](.agents/skills/lca-benchmark-judge/SKILL.md)先读同版匿名视图、完整研究稿和已锁依据，写下无分判断后才接收冻结量表和模板。假说不得扣分。同会话模拟标 `same_context`、`simulation: true`，交接记录最多支持 `declared_independent`。补件另存视图，锁后改依据保留父版并独立重评。
   - [比较与综合](.agents/skills/lca-benchmark-comparison/SKILL.md)在全部单评封存核验后先遮分比较，再看原评。先导与正式样本分开，不算企业均分。历史成绩不得混表或换算。

## 必须守住的三项科学硬不变量

1. **事实—标准前提自动对账**：核实原件事实（共表分摊、缺表计、代理均值、缺失及 `evidence_level_claimed` `E1–E5` 核验）与五类标准原卡输入自动程序对账，冲突显式暴露并附带条件重算结果；**`root_cause: "background_db_gap"` 仅作整改路由，对一切客观标准扣分与冲突零豁免**。
2. **标准与 `declared_claims` 完整性守门**：严禁提交旧版 `verdicts`/`lifecycle_audit`；保留全部冻结自声明主张与交付分母，存在 `S3` 缺口、未解发现、前提/规范/计算冲突、模型失败/未交付、同范围比较区间跨零/翻转点可达、缺正向核实证据或全 `scope_only` 标准时硬性阻断 `status: "met"`。
3. **报告独立反向回读核验 (`verify`)**：独立解析 3 册 HTML、3 册 Markdown、6 张标准化 CSV、`remediation_backlog.json`、`evidence/record.json` 内建科学不变量及正反向锚点，拦截一切封存前后失真。
