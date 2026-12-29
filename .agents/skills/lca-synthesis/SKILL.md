---
name: lca-synthesis
description: 方面 Ⅵ（VI_enterprise_consistency · 企业多产品一致性、组织总账与外部参照）专业核查清单与收口汇编。依据 ISO 14072、ISO 14071、ISO 14025/14027、GHG 第 11–13 章与生态环境部 2025 指引附件 1–7 核查企业总账封闭、共享过程、绿电权益与外部可比性，并汇编核验 declared_claims 与 remediation_backlog.json 完整性。
---

# 方面 Ⅵ：企业多产品一致性、组织总账与综合收口清单 (`aspects.VI_enterprise_consistency`)

本清单直接对应 `evaluation.json`（`lca-eval/7`）中的 `aspects.VI_enterprise_consistency`、标准组 `REVIEW`（ISO 14071:2024 评审独立性 · ISO 14072:2024 组织边界与总账）/ `EPD`（ISO 14025:2026 · ISO/TS 14027:2017 EPD/PCR 可比性）/ `GHG`（Ch.11–13 核算、保证与披露）/ `CN`（2025 指引附件 1–7），同时承担 `declared_claims` 客观收口与 `remediation_backlog.json` 完整性核验职责（全面采用 v7 六方面 × 权威标准体系，不含任何旧版自创分级）。

## 核查重点

> 本清单仅作查漏参考，先回答下方核心科学问题，不要求逐条打勾。

各产品能否共同解释企业的真实生产格局？说明哪些跨品差异有实际工艺依据，哪些存在内部自相矛盾，哪些属于公开信息边界外限制。

1. **企业多产品组织总账封闭（ISO 14072、GHG Ch.11–13）**：
   - 将各产品单位清单按报告期总产量放大后，与全厂电表、燃料台账、大宗物料采购及固废外运总账逐项对账（`reconcile`），暴露重复分配、漏算余量、超额分摊或组织边界错位。
2. **共享过程、专业领域对账与外部可比性（ISO 14025/14027、ISO 14071、CN 附件 1–7）**：
   - `shared-process`：检查同企业多产品引用的相同上游或公用过程是否存在 UUID/版本、边界或因子漂移。
   - `power`：核对厂月外购电、自发电、线损与加权排放因子。
   - `rights`：核查跨厂/跨产品绿电与绿证权益凭证，防止同一市场化权益被多产品重复宣称（检出 `conflict: true` 必须阻断相关主张 `met`）。
   - `gases`：按国内碳足迹指南 / ISO 14067 / GB/T 24067-2024 核对化石源、生物源与土地利用变化温室气体分项。
   - `benchmark`：与外部文献或同行 EPD/PCR 对标前，先执行功能、边界、方法、时期、地域、单位、分配规则七项可比性门控；审查是否具备 ISO 14071 独立批判性审查记录及资格披露。
3. **生产自声明主张（`declared_claims`）总账汇编与硬门控核验**：
   - 核对 `intake.json` 中全部冻结 `declared_claims` 均已在 `evaluation.declared_claims` 中逐条作答（`claim_text` 一字不改、覆盖产品无遗漏、比较方向未反转）。
   - 每条主张均须绑定非空 `mapped_aspects`（Ⅰ–Ⅵ）与 `mapped_standards`，并按硬不变量 2 给出客观状态（`met` / `conditional` / `not_met` / `refuted` / `unknown` / `scope_only` / `undelivered`）；所有映射标准仅为 `scope_only` 时严禁判 `met`。
   - 未交付产品、复算失败模型、缺件排除模型与未答冻结主张须在分母与汇总中显式保留，不得隐匿。
4. **`remediation_backlog.json` 完整性与迭代可用性核验**：
   - 确认六大方面中所有开放缺口、高严重度缺陷（`S3`/`SU`/`S2`）、前提冲突、规范冲突、未传播的 ecoinvent 交换、失败/排除/未交付模型及 `not_met`/`refuted` 主张均具备清晰的 `root_cause`（`foreground_evidence_gap` / `foreground_modeling_error` / `background_db_gap`）、可执行的 `remediation_action` 与（可估算时的）`impact_share_est`，确保 `report` 导出的 `remediation_backlog.json` 与 `tables/gaps-backlog.csv` 可直接驱动下一版本生产迭代。

## 对应纯算子 (`bin/lca-eval calc`)
- `reconcile`：企业厂期总账与多产品并账
- `shared-process`：多产品共享过程版本与边界一致性
- `power`：厂月电力平衡、损耗与加权因子
- `rights`：跨厂绿电/权益凭证防重复分配
- `gases`：化石/生物源/土地利用变化温室气体分项对账
- `benchmark`：七项可比性门控的外部 EPD/文献对标
