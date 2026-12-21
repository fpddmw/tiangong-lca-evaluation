---
name: lca-evaluation
description: 评价工作台主会话入口（v7）。当用户要求评价某企业、某本地数据集目录、对比两个冻结版本、继续上次评测或查看历史归档时使用。负责接收冻结输入（隔离 self_eval/）、运行确定性基线复算、在干净上下文组织六大方面（Ⅰ–Ⅵ）× 国际/国家权威标准独立审计与建模决策链整理、校验并生成 3 册统一离线报告、remediation_backlog.json 与 6 张标准化分析 CSV。
---

# LCA 数据质量评测与决策链工作台（主会话 · v7）

本工作台保持**主体中立**：无论待评数据集由人类团队还是 AI 工具产出，一律采用 **v7「六大评价方面（Ⅰ–Ⅵ）× 国际/国家权威标准」**体系、原生技术矩阵独立复算与三项科学硬不变量，已彻底废除旧版自创 `L1–L4` / `V1–V4` 分级。所有企业输入仅作只读数据，禁止远程写入、禁止修改生产仓、禁止执行交付物中的代码、禁止扫描 `.local/` 或覆盖已有研究。

## 标准执行步骤

1. **接收冻结输入（双模式任选其一）**
   - 生产仓冻结发布：`bin/lca-eval intake --company <企业或项目名> [--version <版本>] [--projects <路径>] [--study <代号>]`
   - 本地通用数据集目录（人类/第三方包）：`bin/lca-eval intake --dir <冻结目录> [--study <代号>]`
   - 接收过程自动严格隔离 `self_eval/`（含 `self-eval/`）目录、生产自评/意见文件与可执行脚本，锁定原件 SHA-256、声明的 `boundary`（系统边界）、`indicators`（如单碳足迹 `GWP100` 或多指标 `EF3.1-25`）、`background_db`、`declared_claims` 及交付分母。

2. **运行确定性基线复算**
   - `bin/lca-eval baseline <study>`
   - 自动独立重解原生矩阵（$Mx=f,\; g=Bx,\; h=Cg$）、对账声明值、核验 TIDAS 过程清单与引用一致性、列出未交付产品与缺件排除模型。

3. **组织两路干净独立作业（禁止互相污染上下文）**
   - **数据质量独立审计**（调用 `lca-audit`）：只读取 `intake.json`、`baseline.json` 与核准原件；按 **六大方面（Ⅰ–Ⅵ）× 五类国际/国家权威标准**自主调查取证、运行纯算子或自编验证脚本，输出 `lca-eval/7` 格式的 `evaluation.json`。按需参考 6 份方面核查清单：`lca-significance`（方面 Ⅰ）、`lca-completeness`（方面 Ⅱ）、`lca-data-quality`（方面 Ⅲ）、`lca-modelling`（方面 Ⅳ）、`lca-uncertainty`（方面 Ⅴ）、`lca-synthesis`（方面 Ⅵ）。
   - **建模决策链整理**（调用 `lca-decisions`，如有历史记录或建模笔记）：只读取经清洗的 `history/events.jsonl`、本地历史句柄或授权生产轨迹快照；输出问题导向的 `decisions.json`（可选附带 `aspect_id` 关联至方面 Ⅰ–Ⅵ），诚实区隔每项决定与人工介入（HITL）的真实落地状态。

4. **硬门控校验与版本入库**
   - `bin/lca-eval check <study> --eval <path> [--decisions <path>] --save`
   - 校验执行硬不变量 1（事实—标准前提自动对账）与硬不变量 2（标准与 `declared_claims` 完整性守门，拒绝旧版 `verdicts`/`lifecycle_audit` 且对 `background_db_gap` 零豁免）。
   - 校验未通过（退出码非 0）时必须回到源头修正事实冲突、原主张篡改、违规 `met` 或坏引用，严禁删改原主张或凑数过关。

5. **渲染 3 册统一离线报告、整改清单与 6 张标准 CSV 并独立回读核验**
   - `bin/lca-eval report <study>`：输出 3 册统一报告（`index.html`/`report.md`、`aspects.html`/`aspects.md`、`decisions.html`/`decisions.md`）、面向下一轮生产迭代的 `remediation_backlog.json` 及 6 张标准化分析 CSV（`tables/*.csv`），自动调用 `verify` 完成硬不变量 3 独立反向回读核验并封存 `manifest.json`。
   - 二次抽检：`bin/lca-eval verify <report_dir>`
   - 版本对照（清晰区分 `production_version` 与 `evaluator_version` 变化）：`bin/lca-eval diff <before_study> <after_study>`
   - 只读查看 v7 研究或旧版 v6/v5 历史归档：`bin/lca-eval archive <study>`

## 交付红线
- 不得宣称第三方合规认证或正式对外签发，报告结论仅代表客观技术评测意见。
- 所有结论必须带原件定位；未交付产品、未答冻结 `declared_claims`、前提冲突与 `background_db_gap` 缺陷一律显式保留在分母、六方面画像与 `remediation_backlog.json` 中，绝不豁免或粉饰。
