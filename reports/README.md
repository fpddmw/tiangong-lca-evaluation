# 已公开独立核验评测报告集（Verified Reports）

本目录收录通过 `bin/lca-eval verify`（Hard Invariant 3 独立反向回读核验）封存的离线 4 册评测报告与全套结构化 CSV 底表。每份报告目录均为自包含离线归档，克隆后可直接浏览器打开 `index.html` / `decisions.html`（含双向原件定位与历史事件回放），也可直接在 GitHub 在线阅读 4 册 Markdown 与 CSV 底表。

> **技术声明**：所有报告基于 ISO 14040/14044、EU PEF (2021/2279)、US EPA (EPA/600/R-16/096)、JRC ILCD、ecoinvent v3 谱系与原生技术矩阵独立复算形成客观技术评测意见，不构成第三方合规认证签发。

## 报告总览

| 评测对象 | 版本与演进跨度 | 报告状态 / 版次 | 独立复算与标准对标 | 决策链与 Human-in-the-Loop | 在线阅读入口 |
| --- | --- | --- | --- | --- | --- |
| **正泰电气（`chint-electric`）** | `v1 → v6`（12 个连续快照，4,226 事件） | `ready` (`ready-40858e8a115a`) · 162 文件 / 14 表 | 8 产品 / 101 模型；裁决 `L2×1 / L3×2 / L4×1`；前提冲突 3 / 规范冲突 6 | **11 条决策链**（45 演进节点）；**15/15** 原始人工介入全覆盖（拆解 33 项：已入矩阵 25 / 未落地或部分落地 8） | [执行摘要](chint-electric-v6/report.md) · [五类标准](chint-electric-v6/standards.md) · [技术审计](chint-electric-v6/technical.md) · [决策链 & HITL](chint-electric-v6/decisions.md) · [HITL CSV](chint-electric-v6/tables/human-interventions.csv) |
| **天合光能（`trina-solar`）** | `v1 → v5`（13 个连续快照，4,239 事件） | `ready` (`ready-569d543b159d`) · 258 文件 / 14 表 | 8 对象 / 191 模型；裁决 `L2×2 / L3×2`；前提冲突 53 / 规范冲突 7 | **10 条决策链**（45 演进节点）；**14/14** 原始人工介入全覆盖（已入矩阵 10 / 部分或仅文稿讨论 4） | [执行摘要](trina-solar-v5/report.md) · [五类标准](trina-solar-v5/standards.md) · [技术审计](trina-solar-v5/technical.md) · [决策链 & HITL](trina-solar-v5/decisions.md) · [HITL CSV](trina-solar-v5/tables/human-interventions.csv) |
| **启源精密新材料（纯合成全盲测）** | `v1`（单版盲测基准） | `ready` (`ready-4e00315c5ae7`) · 36 文件 / 13 表 | 3 产品 / 3 轴；裁决 `L4×2 / L3×1 / L2×1`；前提冲突 7 / 规范冲突 12 | **9 条决策链**（单版短历史盲测还原） | [执行摘要](synthetic-qiyuan-v1/report.md) · [五类标准](synthetic-qiyuan-v1/standards.md) · [技术审计](synthetic-qiyuan-v1/technical.md) · [决策链](synthetic-qiyuan-v1/decisions.md) |
| **星曜精密陶瓷（纯合成多版 HITL 专项）** | `v1 → v3`（3 版 18 事件 + 3 份笔记） | `draft` (`draft-f8ad6cdebfa1`) · 23 文件 / 6 表 | 2 产品 / 2 模型原生复算（第 4 册专项验证） | **6 条决策链**（22 演进节点）；**5 项人工介入**精准区分 `model_updated` / `reverted` / `document_only` / `partially_landed` / `discussed_only` 与默认值遗留 | [决策链 & HITL](synthetic-xingyao-v3-hitl/decisions.md) · [HITL CSV](synthetic-xingyao-v3-hitl/tables/human-interventions.csv) · [执行摘要](synthetic-xingyao-v3-hitl/report.md) |

## 本地复验命令

任意一份公开报告均可用本工作台独立反向核验其 SHA-256 封存清单、CSV 全列、HTML/Markdown 表格、公式分档与双向锚点：

```bash
bin/lca-eval verify reports/chint-electric-v6
bin/lca-eval verify reports/trina-solar-v5
bin/lca-eval verify reports/synthetic-qiyuan-v1
bin/lca-eval verify reports/synthetic-xingyao-v3-hitl
```
