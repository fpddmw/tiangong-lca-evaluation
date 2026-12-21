# LCA 数据质量评测与决策链工作台指南 (v6)

本工作台是一个**主体中立**的从摇篮到坟墓生命周期（LCA）数据质量客观评测与建模决策链整理工具。无论待评数据集由人类咨询团队、企业 ESG 团队还是 AI 代理产出，均执行完全一致的国际/国家标准门槛、独立矩阵复算与反向回读核验。

---

## 一、核心架构与两文件轻契约

工作台围绕每个冻结研究在 `.local/studies/<study_id>/` 下管理不可变证据副本与版本化底稿，核心评审契约仅需两份结构化 JSON：

1. **`evaluation.json`（客观数据质量评测底稿）**
   - `facts`：原始凭证核实事实台账（真实计量/分摊/代理/缺失状态）
   - `lifecycle_audit`：从摇篮到坟墓 6 阶段工艺、边界与物理审计发现（`S0`–`S3` / `SU`）
   - `calculations`：嵌入执行的纯 LCA 数学/物理算子（LP 联合可行域、守恒平衡、多情景、蒙特卡洛、电力/权益/温室气体对账等）
   - `standards`：五类国际与国家标准独立核算输入（`pef`、`epa`、`ilcd`、`ecoinvent`、`normative`）
   - `verdicts`：产品 × 用途适用性裁决矩阵（原命题冻结保留，`L1` / `L2` / `L3` / `L4` / `U` / `undelivered`）

2. **`decisions.json`（建模决策链脉络，可选）**
   - `scope`：整理范围与可见性限制
   - `chains`：按关键建模问题组织的决策链（背景、备选与弃用方案、最终决定、实际落地状态 `model_updated` / `document_only` / `discussed_only` / `unconfirmed` 及原始定位引用）

评审者亦可随时编写独立 Python 验证脚本，通过 `study.register_script(...)` 登记脚本 SHA-256、复现命令、结果摘要与原件定位。

---

## 二、十条核心 CLI 命令 (`bin/lca-eval`)

| 命令 | 用途 | 典型调用 |
|---|---|---|
| `intake` | 接收冻结发布或本地数据集目录（原子暂存、隔离自评、校验摘要） | `bin/lca-eval intake --dir <目录> --study <代号>`<br>`bin/lca-eval intake --company <企业> [--version v1]` |
| `baseline` | 独立重解原生矩阵（`Mx=f, g=Bx, h=Cg`）、对账声明值与 TIDAS 过程 | `bin/lca-eval baseline <study>` |
| `calc` | 运行任意内置纯 LCA 数学或权威标准算子 | `bin/lca-eval calc pef-dqr input.json` |
| `read` | 精确定位读取核准原件、复算节点或搜索/展开/对比授权历史 | `bin/lca-eval read <study> spec#L1-L10`<br>`bin/lca-eval read <study> --search 分摊` |
| `check` | 按两项科学硬不变量校验 `evaluation.json` / `decisions.json` 并可入库 | `bin/lca-eval check <study> --eval eval.json --decisions dec.json --save` |
| `report` | 生成 4 册离线行业报告（HTML + SVG + Markdown + CSV）并自动核验 | `bin/lca-eval report <study> [--out <目录>]` |
| `verify` | 独立反向回读核验报告全文件指纹、科学不变量、CSV/HTML/MD 数值与正反向锚点 | `bin/lca-eval verify <report_dir>` |
| `diff` | 对比同一对象的两个冻结版本（原件增改、模型差额、标准分与裁决演变） | `bin/lca-eval diff <before> <after>` |
| `archive` | 只读查看任意 v6 研究或旧版 v5 历史归档 | `bin/lca-eval archive <study>` |
| `standards` | 列出内置权威标准版本注册表与全部纯计算算子 | `bin/lca-eval standards` |

> 所有命令支持全局选项 `--base <studies_dir>`、环境变量 `TIANGONG_LCA_STUDIES_DIR`（或 `.env`）指定独立研究根目录（默认 `.local/studies`，便于测试或隔离项目）。

---

## 三、双模式数据接收（人类与 AI 通用）

- **模式 A：生产仓冻结发布（`--company`）**：完整兼容 `lca-handoff/1` 与 `lca-release/1` 格式，强制校验发布清单与快照 SHA-256，自动分离模型三件套（`prepared.json`/`result.json`/`calc_lcia.json`）、数值声明与原件证据，拒绝重复入库并隔离自评意见。生产仓 `projects/` 路径按 `--projects` > 环境变量 `TIANGONG_LCA_PROJECTS_DIR`（或 `LCA_PROJECTS_DIR`）> 本仓 `.env`（参见 `.env.example`）> 相邻含 `projects/.release-index` 仓库自动发现的优先级解析，无需硬编码目录名。
- **模式 B：通用本地目录（`--dir`）**：面向人类团队或第三方提交的任意冻结文件夹，通过 `manifest.json` 声明企业名、产品清单、评价用途及模型目录（无 `manifest.json` 时亦可自动发现原生矩阵与凭证文档），并支持将 `history/` 下的会议纪要/修订日志纳入 SHA-256 锁定的本地历史句柄。

---

## 四、三项不可破坏的科学硬不变量

1. **事实—标准前提绑定**：`facts` 中核实的原件事实（如 `allocated_by_runtime`、`unmetered_shared`、`unverified_*`、`industry_proxy`、`missing`、`unknown`）由程序自动与 PEF/EPA/ILCD/ecoinvent 原卡前提对账，自动标记冲突并给出条件重算结果；删除所有文字说明仍无法隐藏冲突。
2. **用途—证据显式对齐与 `L1` 硬守门**：冻结原命题一字不得篡改或隐匿；存在产品/全研究级 `S3` 缺陷、缺工序/漏流/冲突、标准前提或规范冲突、失败/排除/未交付模型、声明或引用冲突，或比较型联合区间跨零/情景未定/翻转点可达时，硬性阻断 `L1`；较弱假设结论仅可单列在 `scoped_alternative`（且禁用 `L1`）。
3. **离线报告独立反向回读核验（`verify`）**：独立使用标准库 `HTMLParser`、GFM 管道表解析器与全列 CSV 解析器回读全部 6 份 HTML、4 份 Markdown、全部 CSV 表及 `evidence/record.json` 内部科学不变量，逐条核对正反向锚点与原件副本指纹，同时拦截封存前渲染器失真与封存后手工篡改。

---

## 五、四册离线交付物形态

每次 `report` 在独立目录生成一套可直接离线阅读与归档的行业级评测套装：

- **第 1 册 · 执行摘要与用途结论**：`index.html` / `report.md`（一页总览、产品×用途裁决矩阵、五类标准对标总览、PEF DQR 对比图）
- **第 2 册 · 国际与国家标准对标专章**：`standards.html` / `standards.md`（ISO/GB/T/GHG/国内指南、PEF DNM/DQR/热点/截断/CFF、EPA 流级/过程完整性/表 10 评审、ILCD、ecoinvent 谱系及程序自动对账前提冲突清单）
- **第 3 册 · 从摇篮到坟墓全生命周期技术审计**：`technical.html` / `technical.md`（矩阵复算、贡献对照图、声明对账、图拓扑诊断、TIDAS 引用核验、6 阶段发现、核实事实、联合约束区间图与验证脚本留档）
- **第 4 册 · 建模决策链与证据溯源**：`decisions.html` / `decisions.md`（问题导向决策链卡片与落地状态表）
- **可追溯离线附件**：`evidence/locations.html`（原件摘录与双向回链）、`evidence/replay.html`（授权历史回放）、`evidence/record.json`（完整结构化底稿）、`tables/*.csv`（全量明细底表）、`manifest.json`（SHA-256 封存清单）
