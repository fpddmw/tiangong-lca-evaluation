# trina-solar · 从摇篮到坟墓生命周期数据质量评测 (v5)

> **版本状态**：`ready` · **系统边界**：cradle-to-grave · **数据来源模式**：release · **交付指纹**：`115092925a8d9b1b…`
>
> **声明**：本报告基于国际/国家 LCA 公开方法与独立复算形成客观技术评测意见，**不构成第三方合规认证或正式对外声明签发**。所有结论均绑定原始凭证位置，最终采纳与对外使用由评审负责人审定。

## 导航
- [执行摘要与用途结论](report.md)
- [国际与国家标准对标专章](standards.md)
- [从摇篮到坟墓全生命周期技术审计](technical.md)
- [建模决策链与证据溯源](decisions.md)

## 一、一页总览
- **评价对象**：trina-solar（预期产品 8 项；已复算模型 191 个；复算失败 0 个；未交付产品 0 项）
- **问题作答分母**：4 / 4 项原命题已作答
- **标准前提冲突**：53 项（PEF 34 / EPA 7 / ILCD 4 / ecoinvent 8）；规范条款冲突：7 项
- **建模决策链**：10 条（附模型/执行引用 9 / 仅改文稿 0 / 人工介入 14（已入矩阵 10））

## 二、产品 × 用途适用性矩阵
| 编号 | 产品 | 用途 | 冻结原命题 | 适用等级 | 核心判断 | 条件/限制 | 反证/反例 | 较弱限定结论 | 改判所需补证 | 证据定位 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v-inventory | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | inventory | 从摇篮到坟墓各产品清单与足迹结果在何种边界、单位和精度条件下可用于内部核算？ | L2 有条件可用 | 8 类产品 191 项原生矩阵均可精确复算且阶段加和闭合（0 失败、0 声明冲突），在限定为'EN 15804 截断口径下的企业内部化石碳足迹（GWP-fossil）与一次能源粗估'时有条件可用；但不适用于完整 EF 3.1 16 类多指标核算、水/毒性评估或对外合规披露。 | 仅限：(1) 企业内部化石碳足迹（GWP-fossil）与能源强度估算，按各产品声明功能单位（A/B/C 须用 S_30yr_RSL 方可与 D/E 同尺度）；(2) System S 必须先修正 P1_Plant_Construction 将 280 t 混凝土误按纯 42.5 水泥计入的误差（-0.45 至 -0.48 g CO2e/kWh）；(3) 明确披露前景电耗为集团 ESG 均值与环评设计值混用、无独立第三方评审、非 EF 合成背景桥致 WDP 偏低 87%–90% 及 76.1% 背景桥 HTc=0，以及 A1-C4 31 项废钢零负担截断边界。 | — | — | 1. 修正 P1_Plant_Construction 280 t 混凝土配比及土地转变映射；2. 将 92 项自建合成背景桥替换为完整官方 EF 3.1 / ecoinvent 二手数据集并补齐生物源/LULUC/毒性基本流；3. 采集分基地/产线独立计量电表与实测化工台账替代集团均值及环评设计值；4. 清理 75a6910b...@01.01.000 冗余文件并实施 ISO 14044/14071 独立第三方评审。 | baseline#/summary/verified_models, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct, script:audit-matrix-dqr#/summary/bg_models_htc_zero_pct, script:audit-matrix-dqr#/epd_and_comparisons/prod_d_vs_mr_epditaly0076_g_kwh/delta_pct, calc#/calc-epd-benchmark/result/state |
| v-hotspots | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | hotspots | 主要环境影响过程与阶段热点是否清晰稳健，足以支撑内部筛查与改进排序？ | L2 有条件可用 | 在化石气候变化（GWP-fossil）、一次能源与贵金属耗竭（银浆）维度，阶段与大宗材料热点方向清晰（组件制造 A1-A3 占 ~89–91%、支架钢构占 ~91%、储能使用期电耗占 ~81%、电站组件+支架占 ~75%），可支撑企业内部降碳与降银优先级筛查；但跨 16 类 PEF 单一总分排序、生命末期回收排序及电站 BOS 细项排序存在明显扭曲，须限定条件使用。 | 仅用于：(1) 按化石碳足迹与矿产资源（银浆）维度做内部宏观降碳/降银排序，且必须使用多层级反摊平视图（穿透扁平化 P3_Cell/P4_Module 封装以直视 BG_Ag_Paste、P0_SoGSi、电网）；(2) 排除 System S 水泥误排（4.70% 虚高热点）与土地转变 100% 正负抵消项；(3) 不依据 EN 15804 截断口径的 A1-C4 结果对回收 vs 填埋排序（因缺 CFF/Module D 信用导致填埋反而低于回收 ~3.1%）；(4) 排除水耗与致癌毒性跨类权重排序。 | — | — | 接入官方 EF 3.1/ecoinvent 背景库以恢复水耗与毒性真实权重、修正 System S 混凝土映射、在 EoL 引入 PEF CFF 核算并输出完整多层级未摊平热点表。 | script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct, script:audit-matrix-dqr#/epd_and_comparisons/eol_cutoff_inversion_g_kwh/d_landfill_minus_baseline, script:audit-matrix-dqr#/cancellation_audit/bg_upw_water/cancellation, calc#/calc-cff-fixorigin/result/material |
| v-reuse | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | reuse | 哪些单元过程数据集可按国际/国家标准复用，存在哪些代表性或方法限制？ | L3 待补强 | 当前全部 140 项自定义前景与背景单元过程均尚未达到国际/国家权威数据库（EU PEF/EF、JRC ILCD、US EPA、生态环境部 2025 因子库）直接入库与标准复用门槛，需先补齐第三方评审、真实一手计量、完整背景基本流并修正 DQR 扁平化虚高与混凝土映射缺陷。 | 1. 全部 140/140 过程无独立第三方评审（EPA 表 10 第 4 档、独立第三方评审数 = 0，违背 ISO 14044 §6 与生态环境部 2025 附件 8）；2. 扁平化 stage_lci 将 92.6%–99.5% 背景单分洗入前景 TeR=1 导致 A/B/C/D/S 研究 DQR 虚高 ~1.0 分（真实反摊平 2.41–2.50 vs 宣称 1.45–1.49），且 99.3% 非 EF 背景代理违反 EU PEF §4.6.5.5 的 10% 上限；3. 92 项 BG_* 合成桥基本流严重不全（76.1% HTc=0，100% 生物源/LULUC=0）；4. 前景自评 TeR=1/GeR=1/TiR=1/rsd95=7.32% 与集团均值/环评设计/PCR 场景事实冲突；5. 谱系方差未接入原生矩阵传播（propagated=false）；6. P1_Plant_Construction 混凝土误映射及 1 项 1 字节 UUID 重复副本。 | — | L2 有条件可用（仅限企业内部工程与科研情景建模模板复用（明确排除对外 EF/ILCD/MEE 数据库直接入库与合规签发））：P0_SoGSi 至 P4_Module、P1_FixOrigin 与 P1_BESS_Core 的质量平衡 BOM 框架和 TIDAS 拓扑结构完整且可精确重解，在替换官方背景库并修正 P1_Plant_Construction 混凝土项后，可作为内部参数化情景建模模板有条件复用。 [baseline#/summary/verified_models, script:audit-matrix-dqr#/stage_additivity/prod-d-neg21c20/rel_diff] | 1. 剥离 92 项自建 BG_* 文献桥，将前景单元过程对接至官方 EF 3.1 / ecoinvent / 国家因子库背景；2. 修正 P1_Plant_Construction 混凝土配比与土地转变、补充包装生物源碳与 PEF CFF、清理 75a6910b...@01.01.000 重复文件；3. 用分厂分表实测账单替换集团均值与环评设计值，按真实来源重评 DQI/Pedigree 并接入矩阵不确定度传播；4. 完成独立第三方专家评审并留存评审记录。 | dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/dqr_inflation_from_flattening, script:audit-matrix-dqr#/summary/bg_models_htc_zero_pct, script:audit-enterprise-ledger#/uncertainty_audit/native_matrix_propagated, baseline#/formatting_duplicates/0/id |
| v-enterprise | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | enterprise | 多产品共用设施分摊与企业厂期总账是否闭合，跨产品结论是否稳健？ | L3 待补强 | 企业级 2025 水总账在 0.01 万吨精度内闭合，但核心的 6,426,396.83 MWh 集团用电总账分配表未能实现可审计物理封闭，且多产品绿电权益与跨基地/跨技术比较结论存在显著边界与情景敏感性，尚待补强后方可支撑稳健的企业级汇总与跨产品断言。 | 1. completeness-cutoff-ledger-v5 集团电结构 3 项数值转录均偏离 2025 可持续发展报告原表（市电 +143.76、屋顶光伏 -296.45、场外绿电 +152.69 MWh）；2. 储能板块分配 2.4% (154,234 MWh) 与同表声称的 >8 GWh×52.87 MWh/MWh (=422,960 MWh, 6.58%) 存在 2.74 倍内部口径矛盾，组件 12.9% 低估 2025 年报 69,503 MW 产量对应 856,972 MWh (13.34%)，4.5% 为未验证残差池，且泰国/越南海外基地与开拓者跟踪支架未入模；3. 全集团屋顶光伏仅占 4.32% (277,916.79 MWh)，电池+组件同享 S1_25pctGreen 将超额 3.48 倍（超全部可再生电 151,121 MWh），缺乏产线级绿电权益隔离；4. 跨产品比较中，若对 prod-d 叠加东台环评 70 MWh/MW 与江苏拉晶，其较 prod-e 的 30 年差值从 -0.700 跨零翻转为 +0.0147 g CO2e/kWh（多情景状态为 unresolved），且储能/支架结果跨情景跨度达 2.5–4.3 倍。 | — | L2 有条件可用（仅限同基地、同上游拉晶电网（青海拉晶 + 集团 ESG 均值电耗）与统一 30 年 RSL 假设下的单对同代产品内部对比（如 D vs E、A vs B））：在锁定相同青海拉晶与相同电池/组件均值电耗边界下，高功率密度与低衰减使 720W N-TOPCon (D: 7.172 g/kWh) 低于 655W P-PERC (E: 7.872 g/kWh, -8.89%)，480W NEG9R.28 (A: 6.946 g/kWh) 低于同线 490W NEG18R.28 (B: 7.454 g/kWh)，该窄条件结论可用于内部技术路线参考。 [calc#/calc-d-vs-e-scenarios/result/branches/0/lo, native#/m117/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m125/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net] | 1. 修正集团用电分配表转录误差并厘清储能电芯外采 vs 自产 Scope 2 边界以消除 2.74 倍矛盾，按年报实际产量（69,503 MW 等）重配各产线用电并补齐分基地电表账单；2. 建立跨基地、跨产品屋顶光伏与场外绿电权益唯一编号隔离台账，杜绝 S1_25pctGreen 重复宣称；3. 纳入海外基地与开拓者跟踪支架或明确剔除其对应的集团能耗分母；4. 在统一 30 年 RSL 与相同拉晶/电池实测电耗条件下重做跨产品配对不确定性检验。 | script:audit-enterprise-ledger#/transcription_audit/onsite_rooftop_pv_mwh/diff, script:audit-enterprise-ledger#/segment_reconciliation/bess_storage/internal_inconsistency_factor, calc#/calc-corp-elec-reconcile/result/residual, calc#/calc-green-rights/result, calc#/calc-d-vs-e-scenarios/result/state, calc#/calc-corp-water-bal/result/zero_possible |

## 三、五类国际/国家标准对标摘要
| 标准体系 | 研究/过程/标准数 | 数据集/流/条款数 | 冲突数 | 关键说明 |
| --- | --- | --- | --- | --- |
| EU PEF / PEFCR / EF | 6 | 8 | 34 | 已实评；无条件适用研究 0/6 |
| US EPA DQI | 2 | 7 | 7 | 已实评；表10评审 1 项 |
| JRC ILCD DQR | 6 | — | 4 | 已实评；数据集六维加权 |
| ecoinvent v3 Pedigree | — | 7 | 8 | 已实评；未传播方差 7 项 |
| ISO / GB/T / GHG / 国内指引 | 10 | 15 | 7 | 已实评；仅范围核查 8 项 |

