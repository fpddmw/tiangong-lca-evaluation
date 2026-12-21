# 国际与国家标准对标专章 · trina-solar

> **口径原则**：五条路径严格按原标准版本、公式、分母和门槛独立核算，绝不跨方法换分或合成所谓“综合总分”。所有评分均与核实原件事实自动对账，前提冲突保留原卡与条件重算双结果。

## 一、基础标准、国标与碳足迹/声明规范（ISO / GB/T / GHG / 生态环境部指引 / TIDAS）
| 标准 | 版本 | 适用性 | 核查深度 | 条款 | 主题 | 状态 | 核查依据 | 范围限制 | 定位 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ISO40 | ISO 14040:2006 · Amd 1:2020 | 适用 | scope_only | 5.2 | 功能单位与参考流一致性 | conditional | A/B/C 基线为 25 年 RSL 而 D/E 为 30 年，跨组件比较须切至 S_30yr_RSL；S4 储能混合为可调度边界扩展 | — | epd-comparability-matrix-v5#/functional_unit_and_rsl_policy |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | 4.2.3.3 | 系统边界与物理清单准确性 | conflict | P1_Plant_Construction 将 280 t 混凝土基础误映射为纯 42.5 水泥（虚增 S0 碳足迹 +3.6%–3.8%），且 70/92 背景桥缺致癌毒性流 | — | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | 4.3.4 | 共用设施分摊与企业总账边界 | conditional | 电池/组件用电采用集团级均值分摊而非分厂分表，且储能用电池存在 2.74 倍内部口径矛盾 | — | script:audit-enterprise-ledger#/segment_reconciliation/bess_storage/internal_inconsistency_factor |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | 6 | 关键性评审要求 | conflict | 全部 140/140 单元过程标为 Not reviewed，未开展任何独立第三方评审，不可用于对外比较断言 | — | dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status |
| CFP | ISO 14067:2018 | 适用 | scope_only | 6.4.9 | 化石源、生物源与 LULUC 温室气体分项披露 | conflict | 全部 191 模型 GWP-biogenic 与 GWP-luluc 均为 0.0（包装木托盘/纸箱按 0/0 省略、电站用地转变工业转工业 100% 抵消） | — | script:audit-matrix-dqr#/summary/zero_axes_all_191_models_count, P4_A_NEG9R28_A1A3#/processDataSet/exchanges/exchange/10/meanAmount |
| GB | GB/T 24040-2008 · GB/T 24044-2008 | 适用 | scope_only | 4.2-4.4 | 清单完整性与结果解释限制 | conditional | 原生矩阵求解闭合，但受自建合成背景桥缺流、混凝土误映射与无第三方评审限制 | — | baseline#/summary/verified_models, script:audit-matrix-dqr#/concrete_error/cement_gwp_g_per_kwh |
| GBCFP | GB/T 24067-2024 | 适用 | scope_only | 6.4 | 生物源与土地利用变化碳分项及电力权益防重算 | conflict | 191 模型缺生物源/LULUC 碳分项，且 S1_25pctGreen 缺乏产线级绿电权益隔离（电池+组件同享超全集团屋顶光伏 3.48 倍） | — | calc#/calc-green-rights/result, script:audit-matrix-dqr#/summary/zero_axes_all_191_models_count |
| GHG | GHG Protocol Product Life Cycle Accounting and Reporting Standard (2011) | 适用 | public_guide | Ch.8-9 | 数据质量与共用设施分配透明度 | conditional | completeness-cutoff-ledger-v5 集团电结构 3 项数值转录偏离 2025 可持续发展报告原表，且缺乏产线独立计量 | — | script:audit-enterprise-ledger#/transcription_audit/onsite_rooftop_pv_mwh/diff |
| GHG | GHG Protocol Product Life Cycle Accounting and Reporting Standard (2011) | 适用 | public_guide | Ch.11-12 | 绿色电力权益防重复宣称与第三方鉴证 | conflict | 缺乏独立鉴证且 S1_25pctGreen 在多产线并存时未设权益隔离边界 | — | calc#/calc-green-rights/result, dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status |
| CN | 生态环境部 产品碳足迹因子数据库建设工作指引 (2025) | 适用 | public_guide | 附件8 | 数据代表性、科学性与第三方评审记录 | conflict | 140/140 过程均为自评且无独立第三方专家评审，前景用电/化学品依赖集团均值与环评设计值，扁平化导致 PEF DQR 虚高 ~1.0 分 | — | dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/dqr_inflation_from_flattening |
| CN | 生态环境部 产品碳足迹因子数据库建设工作指引 (2025) | 适用 | public_guide | 附件9 | 数据集唯一标识互引一致性 | conditional | 基线检出 1 项 UUID 重复文件差异（75a6910b...@01.01.000，末尾 1 字节换行符不一致，规范 JSON 相同），入库前需去重清理 | — | baseline#/formatting_duplicates/0/id, script:audit-matrix-dqr#/ref_conflict_forensics/byte_diff |
| REVIEW | ISO 14071:2024 · ISO 14072:2024 | 适用 | scope_only | 4-6 | 独立评审实施状态 | conflict | 全研究 140/140 过程均未实施任何独立第三方评审（Not reviewed） | — | dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status |
| EPD | ISO 14025:2026 · ISO/TS 14027:2017 · ISO/TS 14074:2022 | 适用 | scope_only | EN15804-6.4 | 与天合自有第三方核证 EPD 指标一致性 | conditional | FixOrigin A1-A3 (+0.12%) 吻合，但光伏组件与储能 A1-A3/C2G 碳足迹较自有 EPD 偏低 22.5%–42.6%（D/E 偏低 41%–43% 未在原对标表列示）、WDP 偏低 87%–90%，且无生物源/LULUC 分项 | — | calc#/calc-epd-benchmark/result/state, script:audit-matrix-dqr#/epd_and_comparisons/prod_d_vs_mr_epditaly0076_g_kwh/delta_pct |
| TIDAS | 天工数据结构说明 | 适用 | scope_only | processDataSet | 274 份过程文件解析与 191 项矩阵求解 | scope_checked | 274/274 TIDAS 过程解析 0 失败，191/191 原生模型求解残差 <1e-12、0 声明冲突 | — | baseline#/summary/tidas_processes, baseline#/summary/verified_models |
| TIDAS | 天工数据结构说明 | 适用 | scope_only | unique-reference | 唯一 UUID@版本文件去重一致性 | conditional | 检出 1 项同 UUID@版本探针副本 1 字节尾换行差异（75a6910b...@01.01.000），内容语义一致但需清理冗余文件 | — | baseline#/formatting_duplicates/0/id, script:audit-matrix-dqr#/ref_conflict_forensics/canonical_json_equal |

## 二、EU PEF / PEFCR / EF 数据质量评级（Annex I 表 22–25）
### PEF 数据需求矩阵 (DNM)
| 过程 | DNM 情形 | 要求路径 | DQR 上限 |
| --- | --- | --- | --- |
| BG_Ag_Paste_PV_CN | 3 | aggregated_secondary | 3 |
| P1_BESS_Core_Assembly_CN_AH | 1 | company | 1.5 |
| P1_FixOrigin_A1A3 | 2.2 | replace_transport_and_power | 3 |
| P3_Cell_TOPCon_Trina | 1 | company | 1.5 |
| P4_A_NEG9R28_A1A3 | 1 | company | 1.5 |

### PEF 研究级 DQR
| 研究/产品 | 产品 | 研究 DQR | 档号 | 档义 | 无条件适用 | 范围缺口数 | 前提冲突数 | 条件重算 DQR | 范围限制与说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| study-prod-a | prod-a-neg9r28 | — | — | — | 否 | 3 | 2 | — | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6%；木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体）；同产品或全企业已检出非 EF 代理超限数据集 ds-bg-ag-paste（limit_exceeded，超出 10% 上限）且未纳入研究级汇总行，按 PEF §4.6.5.5/§4.6.5.8 不得输出局部/仅前景研究级 DQR |
| study-prod-d | prod-d-neg21c20 | 1.25 | 1 | Excellent (≤1.5) | 否 | 3 | 13 | 1.74998 | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6%；木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体）；31 项模型保留 EN 15804 零负担废钢截断端口（6cb5e364...@01.01.001：FixOrigin 0.9 kg/kg、Elementa 8,919 kg、System S 803 t）且未采用 EU PEF 循环足迹公式 CFF；在无回收信用下，组件填埋情景碳足迹反低于回收基线（prod-d: 6.953 vs 7.172 g/kWh, -3.05%；prod-e: 7.630 vs 7.872 g/kWh, -3.07%） |
| study-prod-e | prod-e-deg21c20 | 1.82997 | 2 | Very good (1.5–2.0] | 否 | 3 | 0 | — | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6%；木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体）；31 项模型保留 EN 15804 零负担废钢截断端口（6cb5e364...@01.01.001：FixOrigin 0.9 kg/kg、Elementa 8,919 kg、System S 803 t）且未采用 EU PEF 循环足迹公式 CFF；在无回收信用下，组件填埋情景碳足迹反低于回收基线（prod-d: 6.953 vs 7.172 g/kWh, -3.05%；prod-e: 7.630 vs 7.872 g/kWh, -3.07%） |
| study-prod-f | prod-f-fixorigin | 1.25 | 1 | Excellent (≤1.5) | 否 | 3 | 7 | 1.75 | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6%；木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体）；31 项模型保留 EN 15804 零负担废钢截断端口（6cb5e364...@01.01.001：FixOrigin 0.9 kg/kg、Elementa 8,919 kg、System S 803 t）且未采用 EU PEF 循环足迹公式 CFF；在无回收信用下，组件填埋情景碳足迹反低于回收基线（prod-d: 6.953 vs 7.172 g/kWh, -3.05%；prod-e: 7.630 vs 7.872 g/kWh, -3.07%） |
| study-prod-g | prod-g-elementa | 1.46432 | 1 | Excellent (≤1.5) | 否 | 3 | 7 | 1.82144 | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6%；木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体）；31 项模型保留 EN 15804 零负担废钢截断端口（6cb5e364...@01.01.001：FixOrigin 0.9 kg/kg、Elementa 8,919 kg、System S 803 t）且未采用 EU PEF 循环足迹公式 CFF；在无回收信用下，组件填埋情景碳足迹反低于回收基线（prod-d: 6.953 vs 7.172 g/kWh, -3.05%；prod-e: 7.630 vs 7.872 g/kWh, -3.07%） |
| study-sys-s | sys-s-pv-plant-1kwh | 1.44372 | 1 | Excellent (≤1.5) | 否 | 3 | 5 | 1.79626 | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6%；木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体）；31 项模型保留 EN 15804 零负担废钢截断端口（6cb5e364...@01.01.001：FixOrigin 0.9 kg/kg、Elementa 8,919 kg、System S 803 t）且未采用 EU PEF 循环足迹公式 CFF；在无回收信用下，组件填埋情景碳足迹反低于回收基线（prod-d: 6.953 vs 7.172 g/kWh, -3.05%；prod-e: 7.630 vs 7.872 g/kWh, -3.07%） |
| — | prod-b-neg18r28 | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |
| — | prod-c-neg19rc20 | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |

### PEF 数据集级 DQR
| 数据集 | 产品 | 路径/DNM | DQR | 档义 | 限值状态 | 四维 | 前提状态 | 条件重算 DQR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ds-p3-cell-topcon | prod-d-neg21c20 | company / DNM 1 | 1.25 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1 P=2 | 前提冲突 | 1.75 |
| ds-p3-cell-perc | prod-e-deg21c20 | company / DNM 1 | 1.82997 | Very good (1.5–2.0] | limit_exceeded | TeR=1.99 TiR=1 GeR=1.33 P=2.99 | 未发现冲突 | — |
| ds-p4-mod-a | prod-a-neg9r28 | company / DNM 1 | 1.25 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1 P=2 | 前提冲突 | 1.74988 |
| ds-p4-mod-d | prod-d-neg21c20 | company / DNM 1 | 1.25 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1 P=2 | 前提冲突 | 1.74988 |
| ds-p1-fixorigin | prod-f-fixorigin | company / DNM 1 | 1.25 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1 P=2 | 前提冲突 | 1.75 |
| ds-p1-bess-core | prod-g-elementa | company / DNM 1 | 1.46432 | Excellent (≤1.5) | limits_met | TeR=1.29 TiR=1 GeR=1.29 P=2.29 | 前提冲突 | 1.82144 |
| ds-p1-plant | sys-s-pv-plant-1kwh | company / DNM 1 | 1.44372 | Excellent (≤1.5) | limits_met | TeR=1.26 TiR=1 GeR=1.26 P=2.26 | 前提冲突 | 1.79626 |
| ds-bg-ag-paste | prod-a-neg9r28 | secondary / DNM 3 | — | — | limit_exceeded | — | 未发现冲突 | — |

### PEF §6.3 热点识别
| 编号 | 产品 | EF 版本 | 状态 | 入选重要类别 |
| --- | --- | --- | --- | --- |
| hs-prod-d | prod-d-neg21c20 | EF 3.1 (JRC EUR 31414 EN 2023) | computed | Resource use, minerals and metals, Climate change (total), Resource use, fossils |
| hs-prod-g | prod-g-elementa | EF 3.1 (JRC EUR 31414 EN 2023) | computed | Climate change (total), Resource use, fossils, Particulate matter |

### PEF §4.6.4 双分母 3% 截断核查
| 编号 | 产品 | 口径 | 分项 | 状态 | 排除占比区间 |
| --- | --- | --- | --- | --- | --- |
| co-prod-d | prod-d-neg21c20 | process_and_flows | mass | within | [0, 0.0025] |
| co-prod-d | prod-d-neg21c20 | process_and_flows | energy | within | [0, 0.0029] |
| co-prod-d | prod-d-neg21c20 | process_and_flows | single_score | within | [0, 0.0016] |
| co-prod-d | prod-d-neg21c20 | process | mass | within | [0, 0.0025] |
| co-prod-d | prod-d-neg21c20 | process | energy | unknown | — |
| co-prod-d | prod-d-neg21c20 | process | Climate change (total) | unknown | — |
| co-prod-d | prod-d-neg21c20 | process | Resource use, fossils | unknown | — |
| co-prod-f-scrap | prod-f-fixorigin | process_and_flows | mass | within | [0, 0.003] |
| co-prod-f-scrap | prod-f-fixorigin | process_and_flows | energy | unknown | — |
| co-prod-f-scrap | prod-f-fixorigin | process_and_flows | single_score | unknown | — |
| co-prod-f-scrap | prod-f-fixorigin | process | mass | within | [0, 0.003] |
| co-prod-f-scrap | prod-f-fixorigin | process | energy | unknown | — |
| co-prod-f-scrap | prod-f-fixorigin | process | Climate change (total) | unknown | — |

### PEF 循环足迹公式 (CFF)
| 编号 | 产品 | 材料项 | 能量回收项 | 处置项 | 合计 | 单位 |
| --- | --- | --- | --- | --- | --- | --- |
| cff-fixorigin-steel | prod-f-fixorigin | 0.6435 | 0 | 0.001 | 0.6445 | kg CO2e/kg |

## 三、US EPA 数据质量指标（EPA/600/R-16/096）
| 流编号 | 产品 | 目标端口 | 原卡来源 | R | TiR | GeR | TeR | 采集 | 前提状态 | 前提冲突数 | 条件重算变化 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| epa-cell-elec | prod-d-neg21c20 | p3-cell-topcon@elec | verified_measure | 1 | 1 | 1 | 1 | 1 | 前提冲突 | 1 | R:1→3 |
| epa-cell-chem | prod-d-neg21c20 | p3-cell-topcon@chem | verified_measure | 1 | 1 | 1 | 1 | 3 | 前提冲突 | 1 | R:1→4 |
| epa-mod-elec | prod-a-neg9r28 | p4-mod-a@elec | verified_measure | 1 | 1 | 1 | 1 | 1 | 前提冲突 | 1 | R:1→3 |
| epa-ag-paste | prod-a-neg9r28 | bg-ag-paste | documented_estimate | 4 | 1 | 2 | 3 | 3 | 未发现冲突 | 0 | — |
| epa-fixorigin-steel | prod-f-fixorigin | p1-fixorigin@steel | verified_calculation | 2 | 1 | 1 | 1 | 2 | 前提冲突 | 2 | TeR:1→4, R:2→4 |
| epa-bess-use | prod-g-elementa | p4-bess-use@elec | verified_measure | 1 | 1 | 1 | 1 | 3 | 前提冲突 | 1 | R:1→4 |
| epa-plant-cement | sys-s-pv-plant-1kwh | p1-plant@cement | verified_calculation | 2 | 1 | 1 | 1 | 3 | 前提冲突 | 1 | R:2→3 |

### EPA 过程流类型完整性（表 12）
| 过程 | 产品 | 加权得分 (%) | 完整性 DQI | 状态 | 前提状态 | 前提冲突数 |
| --- | --- | --- | --- | --- | --- | --- |
| epa-proc-p3-cell | prod-d-neg21c20 | 90 | 1 | computed | 尚未核实 | 0 |
| epa-proc-bg-lci | prod-a-neg9r28 | 49.7826 | 3 | computed | 未发现冲突 | 0 |

### EPA 过程评审质量（表 10）
| 过程 | 产品 | 评审 DQI | 已审类型 | 独立第三方类型 | 前提状态 | 前提冲突数 |
| --- | --- | --- | --- | --- | --- | --- |
| epa-rev-trina-v5 | — | 4 | internal_script_check | 无 | 未发现冲突 | 0 |

## 四、JRC ILCD 数据集质量评级（附录 A 式 3）
| 数据集 | 产品 | ILCD DQR | 最弱项 | 适用维数 | 档位 | 档义 | 前提状态 | 条件重算 DQR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ilcd-p3-cell | prod-d-neg21c20 | 1.6 | 2 | 6 | high | High quality (≤1.6) | 前提冲突 | 2.6 |
| ilcd-p4-mod-a | prod-a-neg9r28 | 1.6 | 2 | 6 | high | High quality (≤1.6) | 未发现冲突 | — |
| ilcd-p1-fixorigin | prod-f-fixorigin | 1.6 | 2 | 6 | high | High quality (≤1.6) | 前提冲突 | 2.8 |
| ilcd-p4-bess-use | prod-g-elementa | 1.6 | 2 | 6 | high | High quality (≤1.6) | 前提冲突 | 2.6 |
| ilcd-p1-plant | sys-s-pv-plant-1kwh | 1.6 | 2 | 6 | high | High quality (≤1.6) | 未发现冲突 | — |
| ilcd-bg-ag-paste | prod-a-neg9r28 | 2.7 | 3 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |

## 五、ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）
| 交换 | 产品 | 库版本 | 交换类型 | 附加方差 | 总对数方差 | 传播状态 | 前提状态 | 条件重算附加方差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| eco-cell-elec | prod-d-neg21c20 | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |
| eco-cell-chem | prod-d-neg21c20 | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |
| eco-mod-elec | prod-a-neg9r28 | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |
| eco-bg-ag-paste | prod-a-neg9r28 | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.010825 | 0.011425 | 未传播 | 前提冲突 | 0.016825 |
| eco-fixorigin-steel | prod-f-fixorigin | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0161 |
| eco-bess-use | prod-g-elementa | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |
| eco-plant-cement | sys-s-pv-plant-1kwh | ecoinvent v3 (2013 Table 10.3-10.5) | intermediate | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |

## 六、事实前提冲突清单（程序自动对账）
| 标准 | 对象 | 字段 | 原卡声明 | 核实事实 | 冲突说明 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- |
| PEF | ds-p3-cell-topcon | company_specific | company_specific | engineering_estimate | 原件核实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账），不应按企业专属数据路径评定 | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:bg-ag-paste.precision | internal_reviewed | unchecked | 项 bg-ag-paste 声明内部核验精度（P=2），但核实事实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账） | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:bg-ag-paste.technology | exact | proxy | 项 bg-ag-paste 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:bg-ag-paste.precision | internal_reviewed | unchecked | 项 bg-ag-paste 声明内部核验精度（P=2），但核实事实为 literature_default（光伏银浆 BG_Ag_Paste_PV_CN (126.43 kg CO2e/kg) 为自建文献合成背景桥（仅 25 条基本流），非官方 EF 3.1 或 ecoinvent 二手数据集，却占组件 PEF 单一总分 64.1–64.8%） | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p3-cell-topcon | row:bg-ag-paste.technology | exact | proxy | 项 bg-ag-paste 声明技术完全匹配（TeR=1），但核实事实为 literature_default | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p3-cell-topcon | row:p3-cell-topcon@elec.precision | internal_reviewed | unchecked | 项 p3-cell-topcon@elec 声明内部核验精度（P=2），但核实事实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账） | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:p3-cell-topcon@elec.technology | exact | proxy | 项 p3-cell-topcon@elec 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:p3-cell-topcon@chem.precision | internal_reviewed | unchecked | 项 p3-cell-topcon@chem 声明内部核验精度（P=2），但核实事实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账） | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:p3-cell-topcon@chem.technology | exact | proxy | 项 p3-cell-topcon@chem 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:bg-ag-paste:direct.precision | internal_reviewed | unchecked | 项 bg-ag-paste:direct 声明内部核验精度（P=2），但核实事实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账） | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p3-cell-topcon | row:bg-ag-paste:direct.technology | exact | proxy | 项 bg-ag-paste:direct 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| PEF | ds-p4-mod-a | row:p4-mod-a@cell.precision | internal_reviewed | unchecked | 项 p4-mod-a@cell 声明内部核验精度（P=2），但核实事实为 literature_default（光伏银浆 BG_Ag_Paste_PV_CN (126.43 kg CO2e/kg) 为自建文献合成背景桥（仅 25 条基本流），非官方 EF 3.1 或 ecoinvent 二手数据集，却占组件 PEF 单一总分 64.1–64.8%） | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p4-mod-a | row:p4-mod-a@cell.technology | exact | proxy | 项 p4-mod-a@cell 声明技术完全匹配（TeR=1），但核实事实为 literature_default | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p4-mod-d | row:p4-mod-d@cell.precision | internal_reviewed | unchecked | 项 p4-mod-d@cell 声明内部核验精度（P=2），但核实事实为 literature_default（光伏银浆 BG_Ag_Paste_PV_CN (126.43 kg CO2e/kg) 为自建文献合成背景桥（仅 25 条基本流），非官方 EF 3.1 或 ecoinvent 二手数据集，却占组件 PEF 单一总分 64.1–64.8%） | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p4-mod-d | row:p4-mod-d@cell.technology | exact | proxy | 项 p4-mod-d@cell 声明技术完全匹配（TeR=1），但核实事实为 literature_default | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p1-fixorigin | company_specific | company_specific | industry_proxy | 原件核实为 industry_proxy（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），不应按企业专属数据路径评定 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-fixorigin | row:p1-fixorigin@steel.precision | internal_reviewed | unchecked | 项 p1-fixorigin@steel 声明内部核验精度（P=2），但核实事实为 industry_proxy（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)） | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-fixorigin | row:p1-fixorigin@steel.technology | exact | proxy | 项 p1-fixorigin@steel 声明技术完全匹配（TeR=1），但核实事实为 industry_proxy | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-fixorigin | row:p1-fixorigin@elec.precision | internal_reviewed | unchecked | 项 p1-fixorigin@elec 声明内部核验精度（P=2），但核实事实为 industry_proxy（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)） | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-fixorigin | row:p1-fixorigin@elec.technology | exact | proxy | 项 p1-fixorigin@elec 声明技术完全匹配（TeR=1），但核实事实为 industry_proxy | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-fixorigin | row:p1-fixorigin@steel:direct.precision | internal_reviewed | unchecked | 项 p1-fixorigin@steel:direct 声明内部核验精度（P=2），但核实事实为 industry_proxy（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)） | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-fixorigin | row:p1-fixorigin@steel:direct.technology | exact | proxy | 项 p1-fixorigin@steel:direct 声明技术完全匹配（TeR=1），但核实事实为 industry_proxy | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| PEF | ds-p1-bess-core | company_specific | company_specific | engineering_estimate | 原件核实为 engineering_estimate（Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍），不应按企业专属数据路径评定 | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-bess-core | row:p1-bess@lfp.precision | internal_reviewed | unchecked | 项 p1-bess@lfp 声明内部核验精度（P=2），但核实事实为 engineering_estimate（Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍） | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-bess-core | row:p1-bess@lfp.technology | exact | proxy | 项 p1-bess@lfp 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-bess-core | row:p1-bess@elec.precision | internal_reviewed | unchecked | 项 p1-bess@elec 声明内部核验精度（P=2），但核实事实为 engineering_estimate（Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍） | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-bess-core | row:p1-bess@elec.technology | exact | proxy | 项 p1-bess@elec 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-bess-core | row:p1-bess@lfp:direct.precision | internal_reviewed | unchecked | 项 p1-bess@lfp:direct 声明内部核验精度（P=2），但核实事实为 engineering_estimate（Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍） | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-bess-core | row:p1-bess@lfp:direct.technology | exact | proxy | 项 p1-bess@lfp:direct 声明技术完全匹配（TeR=1），但核实事实为 engineering_estimate | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| PEF | ds-p1-plant | row:p1-plant@mod.precision | internal_reviewed | unchecked | 项 p1-plant@mod 声明内部核验精度（P=2），但核实事实为 unverified_calculation（10 MWp 电站建设过程 P1_Plant_Construction 将 280,000 kg（280 吨）钢筋混凝土基础垫层直接映射为纯 42.5 硅酸盐水泥 BG_Cement_OPC_CN (0.8761 kg CO2e/kg)，使水泥单独占电站总碳足迹 4.70%（虚增 +0.45–0.48 g CO2e/kWh）） | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, native#/m8/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |
| PEF | ds-p1-plant | row:p1-plant@mod.precision | internal_reviewed | unchecked | 项 p1-plant@mod 声明内部核验精度（P=2），但核实事实为 literature_default（光伏银浆 BG_Ag_Paste_PV_CN (126.43 kg CO2e/kg) 为自建文献合成背景桥（仅 25 条基本流），非官方 EF 3.1 或 ecoinvent 二手数据集，却占组件 PEF 单一总分 64.1–64.8%） | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p1-plant | row:p1-plant@mod.technology | exact | proxy | 项 p1-plant@mod 声明技术完全匹配（TeR=1），但核实事实为 literature_default | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| PEF | ds-p1-plant | row:p1-plant@cement.precision | internal_reviewed | unchecked | 项 p1-plant@cement 声明内部核验精度（P=2），但核实事实为 unverified_calculation（10 MWp 电站建设过程 P1_Plant_Construction 将 280,000 kg（280 吨）钢筋混凝土基础垫层直接映射为纯 42.5 硅酸盐水泥 BG_Cement_OPC_CN (0.8761 kg CO2e/kg)，使水泥单独占电站总碳足迹 4.70%（虚增 +0.45–0.48 g CO2e/kWh）） | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, native#/m8/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |
| PEF | ds-p1-plant | row:p1-plant@mod:direct.precision | internal_reviewed | unchecked | 项 p1-plant@mod:direct 声明内部核验精度（P=2），但核实事实为 unverified_calculation（10 MWp 电站建设过程 P1_Plant_Construction 将 280,000 kg（280 吨）钢筋混凝土基础垫层直接映射为纯 42.5 硅酸盐水泥 BG_Cement_OPC_CN (0.8761 kg CO2e/kg)，使水泥单独占电站总碳足迹 4.70%（虚增 +0.45–0.48 g CO2e/kWh）） | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, native#/m8/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |
| EPA | p3-cell-topcon@elec | source | verified_measure | unverified_calculation | 原件核实为 allocated_by_output（对应 unverified_calculation，电池制造用电 52.65 MWh/MW 系 2025 集团电池产线汇总产量均值，非单厂分表实测；东台 10 GW 环评设计值达 70 MWh/MW（高出 +32.95%）），与原卡声称的 verified_measure 冲突 | bases-and-metrics#L159!value, 12285084#page=105, e7c79582ab324a108ae1c3c141a353a6#page=35, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/caveat |
| EPA | p3-cell-topcon@chem | source | verified_measure | documented_estimate | 原件核实为 engineering_estimate（对应 documented_estimate，电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账），与原卡声称的 verified_measure 冲突 | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| EPA | p4-mod-a@elec | source | verified_measure | unverified_calculation | 原件核实为 allocated_by_output（对应 unverified_calculation，组件封装用电 12.33 MWh/MW 系 2025 集团级平均强度（按产量分摊），缺乏各基地及产品型号独立电表账单），与原卡声称的 verified_measure 冲突 | bases-and-metrics#L160!value, 12285084#page=105, P4_A_NEG9R28_A1A3#/processDataSet/exchanges/exchange/13/meanAmount, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/caveat |
| EPA | p1-fixorigin@steel | source | verified_calculation | documented_estimate | 原件核实为 industry_proxy（对应 documented_estimate，FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），与原卡声称的 verified_calculation 冲突 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| EPA | p1-fixorigin@steel | technology | [True, True, True, True] | proxy_mismatch | 原件核实为行业代理（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），与技术四项全匹配冲突 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| EPA | p4-bess-use@elec | source | verified_measure | documented_estimate | 原件核实为 engineering_estimate（对应 documented_estimate，Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍），与原卡声称的 verified_measure 冲突 | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| EPA | p1-plant@cement | source | verified_calculation | unverified_calculation | 原件核实为 unverified_calculation（对应 unverified_calculation，10 MWp 电站建设过程 P1_Plant_Construction 将 280,000 kg（280 吨）钢筋混凝土基础垫层直接映射为纯 42.5 硅酸盐水泥 BG_Cement_OPC_CN (0.8761 kg CO2e/kg)，使水泥单独占电站总碳足迹 4.70%（虚增 +0.45–0.48 g CO2e/kWh）），与原卡声称的 verified_calculation 冲突 | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, native#/m8/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |
| ILCD | p3-cell-topcon@elec | P | 2 | >=4 | 原件核实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账），与 ILCD 精度 P=2 冲突 | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| ILCD | p1-fixorigin@steel | P | 2 | >=4 | 原件核实为 industry_proxy（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），与 ILCD 精度 P=2 冲突 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| ILCD | p1-fixorigin@steel | TeR | 1 | >=3 | 采用代理/二手库数据（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），与 ILCD 技术代表性 TeR=1 冲突 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| ILCD | p4-bess-use@elec | P | 2 | >=4 | 原件核实为 engineering_estimate（Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍），与 ILCD 精度 P=2 冲突 | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| ecoinvent | p3-cell-topcon@elec | reliability | 1 | 3 | 原件核实为 allocated_by_output（电池制造用电 52.65 MWh/MW 系 2025 集团电池产线汇总产量均值，非单厂分表实测；东台 10 GW 环评设计值达 70 MWh/MW（高出 +32.95%）），ecoinvent 谱系可靠性至少应为 3 而非 1 | bases-and-metrics#L159!value, 12285084#page=105, e7c79582ab324a108ae1c3c141a353a6#page=35, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/caveat |
| ecoinvent | p3-cell-topcon@chem | reliability | 1 | 3 | 原件核实为 engineering_estimate（电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账），ecoinvent 谱系可靠性至少应为 3 而非 1 | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| ecoinvent | p4-mod-a@elec | reliability | 1 | 3 | 原件核实为 allocated_by_output（组件封装用电 12.33 MWh/MW 系 2025 集团级平均强度（按产量分摊），缺乏各基地及产品型号独立电表账单），ecoinvent 谱系可靠性至少应为 3 而非 1 | bases-and-metrics#L160!value, 12285084#page=105, P4_A_NEG9R28_A1A3#/processDataSet/exchanges/exchange/13/meanAmount, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/caveat |
| ecoinvent | bg-ag-paste | reliability | 3 | 4 | 原件核实为 literature_default（光伏银浆 BG_Ag_Paste_PV_CN (126.43 kg CO2e/kg) 为自建文献合成背景桥（仅 25 条基本流），非官方 EF 3.1 或 ecoinvent 二手数据集，却占组件 PEF 单一总分 64.1–64.8%），ecoinvent 谱系可靠性至少应为 4 而非 3 | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| ecoinvent | p1-fixorigin@steel | reliability | 1 | 4 | 原件核实为 industry_proxy（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），ecoinvent 谱系可靠性至少应为 4 而非 1 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| ecoinvent | p1-fixorigin@steel | technology | 1 | 3 | 采用行业代理（FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND)），技术谱系不能为 1 | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| ecoinvent | p4-bess-use@elec | reliability | 1 | 3 | 原件核实为 engineering_estimate（Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍），ecoinvent 谱系可靠性至少应为 3 而非 1 | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| ecoinvent | p1-plant@cement | reliability | 1 | 3 | 原件核实为 unverified_calculation（10 MWp 电站建设过程 P1_Plant_Construction 将 280,000 kg（280 吨）钢筋混凝土基础垫层直接映射为纯 42.5 硅酸盐水泥 BG_Cement_OPC_CN (0.8761 kg CO2e/kg)，使水泥单独占电站总碳足迹 4.70%（虚增 +0.45–0.48 g CO2e/kWh）），ecoinvent 谱系可靠性至少应为 3 而非 1 | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, native#/m8/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |

