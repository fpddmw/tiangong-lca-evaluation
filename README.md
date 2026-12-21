# 天工 LCA 数据质量评测与决策链工作台 (v6)

一个**精简、主体中立、高置信度**的从摇篮到坟墓（Cradle-to-Grave）生命周期数据质量评测与建模决策链整理工作台。

无论待评数据集由人类 LCA 顾问、企业碳管理团队还是 AI 工具构建，本工作台一律执行相同的国际与国家权威标准、原生矩阵独立复算、事实前提自动对账与报告反向回读核验，产出可直接交付行业评审、学术审稿与企业内部质量把关的 **4 册离线评测报告**。

## 核心能力

- **主体中立的双模式接入**：既支持无缝对接冻结生产发布包（`lca-handoff/1` + `lca-release/1`），也支持直接接收任意人类/第三方本地冻结数据集目录（`--dir`），并自动隔离自评意见与脚本文件。
- **原生矩阵独立复算与全周期体检**：直接重解技术矩阵（$Mx=f, g=Bx, h=Cg$）、核验声明值与截断端口、诊断图拓扑与循环回路、核查 TIDAS 过程清单与引用一致性，显式保留未交付产品与缺件排除模型分母。
- **五类国际与国家权威标准严格独立对标**：
  - **ISO / GB/T / GHG Protocol / 生态环境部 2025 指南 / TIDAS**（缺授权正文标准严格锁定 `scope_only`，不伪造合规）
  - **EU PEF / PEFCR / EF**（DNM、精确分数 DQR、§6.3 四层热点、§4.6.4 双分母 3% 截断、循环足迹公式 CFF）
  - **US EPA DQI**（流级五维、表 12 过程完整性、表 10 过程独立评审类型）
  - **JRC ILCD DQR**（六维最弱项加权与防 `0` 掩饰缺失）
  - **ecoinvent v3 Pedigree**（谱系附加方差、对数正态参数与传播状态显式披露）
- **三项不可绕过的科学硬不变量**：
  1. **事实—标准前提自动对账**：实测/分摊/代理/缺失事实与原卡前提程序自动核对，输出原卡 + 条件重算双结果；
  2. **用途—证据显式对齐与 `L1` 硬守门**：原命题冻结不可篡改，存在核心缺口、前提冲突或跨零比较区间时程序阻断 `L1`；
  3. **独立反向回读核验 (`verify`)**：独立解析 HTML、Markdown、全部 CSV 列、`evidence/record.json` 内部科学不变量与正反向锚点，拦截封存前后任何失真。
- **全周期建模决策链与人工介入（Human-in-the-Loop）核查**：自动从最早版本（`v1 → … → vN`）顺时序串联只读工作轨迹或人类团队修订日志，一键提取全部人工/用户介入（`read --human`），并对照最终求解矩阵诚实区分“已进入模型求解”、“仅修改文稿”、“仅口头讨论”、“曾落地后被覆盖/回滚”与“部分落地”，一键回跳原始记录。

## 快速上手

```bash
# 查看全部权威标准注册表与 39 个纯 LCA 算子
bin/lca-eval standards

# 1. 接收本地冻结数据集目录（或用 --company 接收生产冻结发布）
bin/lca-eval intake --dir /path/to/frozen-dataset --study demo-v1

# 2. 运行确定性基线复算（矩阵重解、声明对账、TIDAS 与交付分母）
bin/lca-eval baseline demo-v1

# 3. 校验评测底稿与建模决策链并保存版本快照
bin/lca-eval check demo-v1 --eval evaluation.json --decisions decisions.json --save

# 4. 生成 4 册离线行业报告（HTML + SVG + Markdown + CSV）并自动完成反向回读核验
bin/lca-eval report demo-v1

# 5. 独立二次核验报告包 / 对比两个版本 / 只读查看旧版归档
bin/lca-eval verify .local/studies/demo-v1/report/<edition>
bin/lca-eval diff demo-v1 demo-v2
bin/lca-eval archive <legacy-or-v6-study>
```

## 常用开发与验证命令

```bash
make check   # 编译检查 + 标准注册表与纯算子自检
make test    # 运行完整自动化测试套件（含权威数值对标与三项硬不变量反例测试）
make demo    # 运行合成多产品从摇篮到坟墓端到端演示（覆盖目录模式与发布模式）
```

## 已公开独立核验评测报告

- [reports/README.md](reports/README.md) — 4 套已通过 `bin/lca-eval verify` 独立反向核验的完整评测报告与决策链总览：
  - **正泰电气（`chint-electric` `v1 → v6`）**：[执行摘要](reports/chint-electric-v6/report.md) · [五类标准](reports/chint-electric-v6/standards.md) · [技术审计](reports/chint-electric-v6/technical.md) · [决策链 & HITL](reports/chint-electric-v6/decisions.md)
  - **天合光能（`trina-solar` `v1 → v5`）**：[执行摘要](reports/trina-solar-v5/report.md) · [五类标准](reports/trina-solar-v5/standards.md) · [技术审计](reports/trina-solar-v5/technical.md) · [决策链 & HITL](reports/trina-solar-v5/decisions.md)
  - **启源精密新材料（纯合成全盲测）**：[执行摘要](reports/synthetic-qiyuan-v1/report.md) · [五类标准](reports/synthetic-qiyuan-v1/standards.md) · [决策链](reports/synthetic-qiyuan-v1/decisions.md)
  - **星曜精密陶瓷（纯合成多版 HITL 专项）**：[决策链 & HITL](reports/synthetic-xingyao-v3-hitl/decisions.md) · [HITL CSV](reports/synthetic-xingyao-v3-hitl/tables/human-interventions.csv)

## 文档导航

- [docs/workbench.md](docs/workbench.md) — 工作台使用手册、两文件轻契约、CLI 命令与 4 册报告结构
- [docs/standards-guide.md](docs/standards-guide.md) — 五类权威标准独立口径、事实前提对账法则与 L1–L4 裁决定义
- [docs/standards-verification.md](docs/standards-verification.md) — 五类权威标准一手原文与公开算例独立核验记录
- [docs/reference/](docs/reference/) — 历史方法规范与细项对照参考资料（归档留存）
- [AGENTS.md](AGENTS.md) — Agent 协作规约与安全隔离边界
