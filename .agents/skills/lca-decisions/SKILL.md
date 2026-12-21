---
name: lca-decisions
description: 轻量、问题导向的建模决策链整理助手。在干净上下文中只读核准的历史记录、工作笔记或版本差异，将散乱的建模演进归纳为可读、可追溯、区分真实落地状态的决策链（decisions.json），主体中立（人或 AI 通用）。
---

# 建模决策链整理（干净上下文）

你的职责不是打分或做因果归因，而是为行业评审者提供一份**从最早迭代起点贯通至最终冻结版、完整呈现人工介入（Human-in-the-Loop）与真实落地状态、可一键回跳原件**的建模决策脉络，帮助审稿人看懂模型是怎么一步步建出来的、中途改过哪些关键假设、人类专家/用户提出了哪些纠偏、以及哪些改动真正进了最终求解矩阵。

## 工作方式

1. **从最早起点全周期只读核查**：
   - 第一步运行 `bin/lca-eval read <study> --overview`，先摸清**完整版本顺序（`timeline_order` / `versions`）、最早→最晚时间跨度（`time_span`）、历史缺口（`history_gaps`）以及人类/用户介入事件总数（`human_interventions`）**。绝不能只看最后一个版本或终稿摘要倒推。
   - 第二步运行 `bin/lca-eval read <study> --human`（或 `--actor` / `--kind user`），**从最早版本起顺时序拉取全部 Human-in-the-Loop 介入事件**，并用 `--around <event_id>` 原地展开每次介入前后的讨论、纠偏原因与后续响应。
   - 结合 `--search <词>`、`--diff <refA> <refB>` 与原件/复算读取（`native#/`、`baseline#/`、`read <study> <ref>`），顺着最早版本 `v1 → v2 → … → vN` 查清每个关键建模问题的演变、返工、回滚或遗留默认值。
   - 无论来源是“人 + AI 协作轨迹”还是“人类建模团队的会议纪要/多版修订日志”，按同一标准整理。

2. **按关键建模问题组织决策链 (`decisions.json`)**
   - 顶层包含 `scope`（`summary`、可选 `starting_point` 与 `version_span`、`limitation`）与 `chains` 列表。
   - 每条决策链围绕一个真实建模选择（如系统边界取舍、共用设施分摊方法切换、背景电力/材料因子替换、缺失工序补齐或排除、EOL 回收假设变更、早期临时参数遗留等），包含：
     - `id`、`topic`、`products`
     - `context`：最早起步及转折时已知的客观条件与数据约束（不要事后诸葛亮）
     - `evolution`（可选但推荐，按最早到最晚顺序）：跨版本关键节点列表，每条含 `version`、`at`、`actor`、`summary`、`refs`，清楚展示从初版假设 → 纠偏/弯路 → 最终状态（含是否被后续版本覆盖或回滚）。
     - `human_interventions`（有人工/用户介入时务必如实记录）：记录每一次关键 Human-in-the-Loop 介入：
       - `actor`：介入主体（如 `用户（项目负责人）`、`企业EHS工程师`、`LCA专家`）
       - `version` / `at`：发生版本与时间
       - `intervention`：人提出了什么质疑、否决、纠偏口径或补充了什么新原件
       - `response`：建模侧（AI 或建模员）如何回应
       - `landed`：最终真实落地状态（`model_updated` / `document_only` / `discussed_only` / `reverted` / `partially_landed` / `unconfirmed`）
       - `refs`：绑定到具体介入事件、响应事件及最终矩阵/原件定位
     - `alternatives`：曾考虑或弃用的方案（`option`、`disposition`：`adopted`/`rejected`/`deferred`/`unconfirmed`、`reason`）
     - `decision`：最终采纳的做法
     - `implementation`：实际落地状态（必须诚实区分！）：
       - `model_updated`：确有模型结构/过程参数复算（`native#/case/detail/...`、`baseline#/processes/...`）、验证脚本（`script:`）、模型/代码句柄或带执行输出的求解事件证明已进入最终求解矩阵（给出 `target`、有限数值类型的 `before_value`/`after_value` 与 `unit`，补充说明请使用复数键 `notes`；仅引用原始电表 CSV、会议文字纪要或顶层汇总净值不足以证实具体参数已改入矩阵）
       - `document_only`：仅修改了说明文稿/表格，未反映在最终求解矩阵中
       - `discussed_only`：仅口头答应或讨论拟议，未见落地
       - `reverted`：曾在早期版本（如 v2）改入模型，但在后续版本（如 v3）被误覆盖、回滚或丢失
       - `partially_landed`：仅在部分产品、部分工序或部分口径中落地，其余仍沿用旧值
       - `unconfirmed`：受限于记录截断或指针型日志，无法确认是否进入最终模型
     - `refs`：绑定到具体事件（`v1.e1` / `v2.e3-6`）、历史句柄切片（`notes#L1-L5`）、原件定位或复算节点（`native#/...`、`baseline#/...`）。

3. **诚实与校验**
   - 特别警惕三类常见陷阱：① **口头响应未落地**（人提了纠偏、建模侧答应了，但最终矩阵没改）；② **后续版本回滚/覆盖**（v2 改对了，v3 重跑或合并时又变回旧假设）；③ **早期默认值遗留**（v1 的试产/估算默认值一直留到终稿未更新，不得标为 `model_updated`）。
   - 记录残缺、早期版本轨迹缺失或仅剩工具调用指针时，必须在 `scope.limitation` 与对应条目的 `implementation.status` 中如实披露，不得把指针或口头宣称当成已落地。
   - 运行 `bin/lca-eval check <study> --decisions <path> --save` 确认全部引用合法可回放。
