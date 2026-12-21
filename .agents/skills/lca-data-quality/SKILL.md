---
name: lca-data-quality
description: 按五类国际与国家权威标准独立核验流级、数据集级与研究级数据质量（PEF DNM/DQR、US EPA DQI、JRC ILCD DQR、ecoinvent v3 谱系及 ISO/GB/T/国内碳足迹指引），并执行事实前提自动对账。
---

# 五类权威标准数据质量核查清单

## 核查原则（严格独立，禁止跨体系换分）
1. **先建原件核实事实台账 (`facts`)**：先核查真实来源性质——是否独立分表实测（`metered`）、共表机时/产量/质量/经济分摊（`allocated_by_runtime` / `allocated_by_output` / `allocated_by_mass` / `allocated_by_economic` / `unmetered_shared`）、未验证实测或推算（`unverified_measure` / `unverified_calculation`）、工程估算或行业/文献代理（`engineering_estimate` / `industry_proxy` / `literature_default` / `secondary_database`）或缺失/未知（`missing` / `unknown`）。
2. **EU PEF / PEFCR / EF（表 20–25）**：先走 DNM 判别路径（1 / 2.1 / 2.2 / 3），再核数据集 DQR 与研究级 DQR；若存在任意 `omitted`/`missing`/`incomplete` 生命周期范围缺口或前提冲突，研究级 DQR 必须保留 `modeled_scope` 限制，不得无条件宣称全周期达标。
3. **US EPA DQI（EPA/600/R-16/096）**：流级独立核查 5 维（R、TiR、GeR、TeR、采集），过程级核查表 12 完整性与表 10 独立评审类型数；注意 15 年与 0.8 市场份额的边界复核规则。
4. **JRC ILCD DQR（附录 A 式 3）**：核查 6 维及最弱项加权公式；禁止用 `0`（不适用）掩盖已知缺失事实。
5. **ecoinvent v3 Pedigree（表 10.3–10.5）**：区分基础方差与谱系附加方差，明示该方差是否已接入全模型不确定性传播（`propagated`），避免重复加谱系。
6. **ISO / GB/T / GHG / 生态环境部 2025 指南 / TIDAS**：无授权正文的标准严格标 `depth: "scope_only"`，禁止将缺正文条款判为 `supported`。

## 对应纯算子 (`bin/lca-eval calc`)
- `pef-dnm` / `pef-dqr` / `dqr`
- `epa-dqi` / `epa-completeness` / `epa-review`
- `ilcd-dqr`
- `pedigree` / `pedigree-uncertainty`
- `evidence` / `quality` / `bounds`
