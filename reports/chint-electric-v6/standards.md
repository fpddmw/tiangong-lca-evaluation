# 国际与国家标准对标专章 · chint-electric

> **口径原则**：五条路径严格按原标准版本、公式、分母和门槛独立核算，绝不跨方法换分或合成所谓“综合总分”。所有评分均与核实原件事实自动对账，前提冲突保留原卡与条件重算双结果。

## 一、基础标准、国标与碳足迹/声明规范（ISO / GB/T / GHG / 生态环境部指引 / TIDAS）
| 标准 | 版本 | 适用性 | 核查深度 | 条款 | 主题 | 状态 | 核查依据 | 范围限制 | 定位 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ISO40 | ISO 14040:2006 · Amd 1:2020 | 适用 | scope_only | Goal, Scope & Functional Unit | 功能单位与全生命周期目标界定 | scope_checked | 8 款产品均声明 1 台电力变压器及 30-35 年参考使用寿命，但容量跨越 25-240 MVA、寿命含 30/35 年两套口径且 F/G/H 含 excl-B6 对比基线。 | — | EPD-CN-00016_cn_mineru#L181, 1690789498927463_wayback_extracted#L148 |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | LCI Mass/Elemental Balance & Completeness | 清单质量/元素守恒与过程完整性 | conflict | 检出 5/8 产品全周期质量不守恒（C -4,390 kg、E -30,000 kg、F -2,000 kg、G -1,500 kg、H +47,100 kg）、全 8 产品铜元素地下矿恢复率仅 0.012%-0.022% 以及全部 A3 过程遗漏工厂水与工业废水。 | — | script:chint_enterprise_mass_sensitivity#/mass_balance, calc#/calc_balance_cu_product_a/result, 2026-4-.pdf#L37 |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | Allocation Consistency Across Multi-Product Sites | 企业多产品分摊规则一致性 | conflict | 松江 2022 同厂同年产品 H 与产品 C 的危废单位 MVA 分摊强度冲突 5.81 倍，武汉产品 E 以设计产能 40,000 MVA 分摊且原件缺件。 | — | script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_2022_c_vs_h_contradiction |
| CFP | ISO 14067:2018 | 适用 | scope_only | GHG Disaggregation & Biogenic/LULUC Accounting | 化石/生物源/土地利用温室气体分项披露 | conditional | 模型输出 GWP-fossil/biogenic/luluc 三分项，但木质包装与绝缘纸按 0/0 生物碳处理（与 EN 15804 EPD 偏差 75%-89% on A5），且 GWP-luluc 仅 0.000-0.002 kg CO2e（较原 EPD 30.4-437.3 t 差 7 个数量级）。 | — | script:chint_matrix_ef31_forensics#/products/product-a/ghg_subcategories_c2g, EPD-CN-00016_cn_mineru#L200 |
| GBCFP | GB/T 24067-2024 | 适用 | scope_only | Domestic Product CFP Boundary & Grid Geography | 国内使用产品边界完整性与区域电网匹配 | conditional | 国内交付产品 H（发往包头）在 C1-C4 基线截断 49,500 kg 废油且采用全国网/上海网代理蒙西高煤电区域电网，另 B6 依赖 GB 20052 工程假设。 | — | 1690789498927463_wayback_extracted#L305-L312, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-h:c1-c4 |
| GHG | GHG Protocol Product Life Cycle Accounting and Reporting Standard (2011) | 适用 | public_guide | Ch. 7-9 Boundary, Allocation & Renewable Rights | 清单边界、共表分摊与绿电/绿证防重复宣称 | conflict | 企业 2025 ESG 报告存在 5,120.67 tCO2e 的 Scope 2 市场法与位置法绿电/绿证差额，但多产品模型未建立跨车间绿电权益台账；且松江 2022 产品 H 与 C 危废分摊冲突 5.81x，产品 E 缺失武汉原件 PDF。 | — | esg_2025_zh_env#L955-L957, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/parent_esg_2025_renewable_rights |
| CN | 生态环境部 产品碳足迹因子数据库建设工作指引 (2025) | 适用 | public_guide | 附件 8-9 唯一标识互引、质量追溯与评审记录 | 数据集唯一标识版本管理、原始凭证追溯与第三方评审 | conflict | 基线检出 139 项同 UUID@版本内容冲突（含 5 项活体交换被就地修改）、武汉 ESG 原件 PDF 未随包入库、507/508 过程缺少交换不确定性字段，且本次 R8 101 模型包无第三方评审记录。 | — | script:chint_matrix_ef31_forensics#/tidas_reference_conflicts, script:chint_matrix_ef31_forensics#/tidas_uncertainty_propagation, CHINT-Wuhan-ESG-2025-zh.pdf.acquire#L1-L19 |
| FORMAT | GB/T 43620-2023 · ISO/TS 14048:2002 | 适用 | scope_only | Dataset Versioning & Reference Flow Identity | 数据集版本唯一性与参考产品流语义一致 | conflict | 5 项活体过程修改交换列表却沿用旧版本号 @01.01.001；全部 25-240 MVA 电力变压器前景过程复用 400 kVA 10/0.4 kV 流 UUID，废油焚烧复用废油回收再生流名称。 | — | calc#/calc_shared_tidas_conflicts/result, process-a-a1a3#/processDataSet/exchanges/exchange/0, r6_waste_eol_reconciliation_basis#L1-L5 |
| EPD | ISO 14025:2026 · ISO/TS 14027:2017 · ISO/TS 14074:2022 | 适用 | scope_only | PCR Alignment & Published EPD Reconciliation | 重构模型与已发表 EPD 指标与边界一致性 | conditional | 重构模型保留 PPP 截断口径但未建 Module D，且 F/G A1-A3 GWP 较原 TÜV EPD 低 51.8%-52.8%，A-E A5 较原 EPD 低 75%-89%，非气候指标（ADPE/EP-fw）差 3-6 个数量级。 | — | script:chint_matrix_ef31_forensics#/products/product-f/published_comparison, script:chint_matrix_ef31_forensics#/product_a_epd_vs_r8_non_climate_ratios |
| REVIEW | ISO 14071:2024 · ISO 14072:2024 | 适用 | scope_only | Critical Review Independence & Organizational Boundary | 独立第三方临界评审与多厂组织边界 | conditional | 本次 R8 101 模型与自合成上游库未经外部第三方临界评审；松江 2022 核查报告边界含 8 栋混合厂房（含非变压器产线）却直接全额均摊至 170 台变压器。 | — | 1691479332905905_ghg2022#L162-L167, baseline#/summary |
| TIDAS | 天工数据结构说明 | 适用 | scope_only | TIDAS Matrix Solve & Closure | 原生矩阵求解与根截断闭环 | scope_checked | 101 项模型均无失败、0 根部截断、0 不可达节点、0 回路且最大缩放残差 1.45e-15。 | — | script:chint_matrix_ef31_forensics#/matrix_summary |
| TIDAS | 天工数据结构说明 | 适用 | scope_only | TIDAS UUID@Version Immutability & Flow Semantics | TIDAS UUID@版本不可变性与参考流语义 | conflict | 检出 139 项 same_id_different_content 冲突（含 5 项活体过程在同 @01.01.001 下篡改交换表），且 25-240 MVA 变压器共用 400 kVA 流标识、507/508 过程缺不确定性参数。 | — | baseline#/summary/reference_conflicts, script:chint_matrix_ef31_forensics#/tidas_reference_conflicts |

## 二、EU PEF / PEFCR / EF 数据质量评级（Annex I 表 22–25）
### PEF 数据需求矩阵 (DNM)
| 过程 | DNM 情形 | 要求路径 | DQR 上限 |
| --- | --- | --- | --- |
| ds_a_songjiang_a3 | 1 | company | 1.5 |
| ds_e_wuhan_a3 | 1 | company | 1.5 |
| ds_h_songjiang_a3 | 1 | company | 1.5 |
| ds_non_ef_proxy_cap | 3 | aggregated_secondary | 3 |

### PEF 研究级 DQR
| 研究/产品 | 产品 | 研究 DQR | 档号 | 档义 | 无条件适用 | 范围缺口数 | 前提冲突数 | 条件重算 DQR | 范围限制与说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pef_study_product_a | product-a | — | — | — | 否 | 4 | 1 | — | 非气候 EF 3.1 环境影响基本流出现数量级塌缩：全 8 款产品清单中地下铜矿（Copper, in ground）恢复率仅 0.012%-0.022%（产品 A BOM 含铜 8,463.7 kg 仅检出 1.32 kg），导致 ADPE 至少低估 479x-1,272x（对照产品 A 原 EPD 63.6/197.0 kg Sb-eq 低估 3,176x-7,012x），EP-fw 低估 1.9e5x-2.4e6x，GWP-luluc（0.001 vs 30,400 kg）与 LU（80.6 pt）近乎为零，B6 ODP 为零，严重扭曲 EF 3.1 16 类单分与多类别热点排序（ADPE 在产品 A A1-A3 单分中被压低至 0.12% 第 10 位，而仅铜矿下限即应 >=40.4% 居第 1 位）。；全部 8 款产品制造阶段（A3）前景过程完全遗漏工厂直接取水（0 m3）与工业废水、COD、BOD、氨氮排放（0 kg），与上海市松江区生态环境局沪松环〔2026〕4号将正泰电气列为水环境重点排污单位及 2025 ESG 披露上海园区 2024/2025 年总耗水 10,970/13,420 m3、工业废水 9,076/3,924 t、COD 0.371/3.259 t 的实证事实直接矛盾。；全部 A3 厂内能源与危废均来自共用车间/全厂表计按 MVA 容量或台数分摊，非单产品独立计量：其中产品 F/G 将 2024 松江强度跨年套用于 2021 EPD；产品 E（武汉工厂）按设计产能 40,000 MVA（1/320）分摊而非实际产量，且原件 CHINT-Wuhan-ESG-2025-zh.pdf 未随交付包入库（仅能经母公司 ESG 间接地佐证合并外购蒸汽 1,492.42 tce）；另 2024 原版 EPD-CN-00016 表 10-1 存在 R22 算术高估 +28.1%（R8 已在基线 m1 修正为精确值 0.0996 kg）。；研究级相关过程 ds_non_ef_proxy_cap 对应 PEF 数据集级评分未完成计算（状态：limit_exceeded），无法按 §4.6.5.8 派生 |
| pef_study_a3_scope_a_e_h | product-h | 1.95 | 2 | Very good (1.5–2.0] | 否 | 4 | 1 | — | 非气候 EF 3.1 环境影响基本流出现数量级塌缩：全 8 款产品清单中地下铜矿（Copper, in ground）恢复率仅 0.012%-0.022%（产品 A BOM 含铜 8,463.7 kg 仅检出 1.32 kg），导致 ADPE 至少低估 479x-1,272x（对照产品 A 原 EPD 63.6/197.0 kg Sb-eq 低估 3,176x-7,012x），EP-fw 低估 1.9e5x-2.4e6x，GWP-luluc（0.001 vs 30,400 kg）与 LU（80.6 pt）近乎为零，B6 ODP 为零，严重扭曲 EF 3.1 16 类单分与多类别热点排序（ADPE 在产品 A A1-A3 单分中被压低至 0.12% 第 10 位，而仅铜矿下限即应 >=40.4% 居第 1 位）。；全部 8 款产品制造阶段（A3）前景过程完全遗漏工厂直接取水（0 m3）与工业废水、COD、BOD、氨氮排放（0 kg），与上海市松江区生态环境局沪松环〔2026〕4号将正泰电气列为水环境重点排污单位及 2025 ESG 披露上海园区 2024/2025 年总耗水 10,970/13,420 m3、工业废水 9,076/3,924 t、COD 0.371/3.259 t 的实证事实直接矛盾。；全部 A3 厂内能源与危废均来自共用车间/全厂表计按 MVA 容量或台数分摊，非单产品独立计量：其中产品 F/G 将 2024 松江强度跨年套用于 2021 EPD；产品 E（武汉工厂）按设计产能 40,000 MVA（1/320）分摊而非实际产量，且原件 CHINT-Wuhan-ESG-2025-zh.pdf 未随交付包入库（仅能经母公司 ESG 间接地佐证合并外购蒸汽 1,492.42 tce）；另 2024 原版 EPD-CN-00016 表 10-1 存在 R22 算术高估 +28.1%（R8 已在基线 m1 修正为精确值 0.0996 kg）。；生命末期（C1-C4）处置边界与质量守恒跨产品不统一：产品 H 基线将 49,500 kg 矿物绝缘油（占整机 21.4%，远超 PEF 3% 截断上限）按再生截断计为零负担（切为焚烧 m94 时 C1-C4 激增 6.08 倍至 195.3 tCO2e）；产品 F/G 仅按危废处置 30% 矿物油（11,250/4,530 kg），余下 70%（26,250/10,570 kg）归入一般固废填埋；产品 C 退役油量（13,800 kg）较投入（13,100 kg）多 700 kg；全部 8 产品均采用严格 PPP 截断而未实施 Module D 或 PEF CFF 循环足迹公式（全 25 类别负抵消为 0%）。 |
| — | product-b | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |
| — | product-c | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |
| — | product-d | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |
| — | product-e | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |
| — | product-f | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |
| — | product-g | — | — | 未评价 | 否 | — | — | — | 本版未提交该产品的 PEF 研究级 DQR 评价 |

### PEF 数据集级 DQR
| 数据集 | 产品 | 路径/DNM | DQR | 档义 | 限值状态 | 四维 | 前提状态 | 条件重算 DQR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ds_a_songjiang_a3 | product-a | company / DNM 1 | 1.25 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1 P=2 | 前提冲突 | — |
| ds_e_wuhan_a3 | product-e | company / DNM 1 | 1.7375 | Very good (1.5–2.0] | limit_exceeded | TeR=1.95 TiR=1 GeR=1 P=3 | 未发现冲突 | — |
| ds_h_songjiang_a3 | product-h | company / DNM 1 | 1.95 | Very good (1.5–2.0] | limit_exceeded | TeR=1.8 TiR=2 GeR=1 P=3 | 前提冲突 | — |
| ds_non_ef_proxy_cap | product-a | secondary / DNM 3 | — | — | limit_exceeded | — | 尚未核实 | — |

### PEF §6.3 热点识别
| 编号 | 产品 | EF 版本 | 状态 | 入选重要类别 |
| --- | --- | --- | --- | --- |
| pef_hs_product_a_c2g | product-a | EF-3.1 | partial | CC, ADPF, PM |

### PEF §4.6.4 双分母 3% 截断核查
| 编号 | 产品 | 口径 | 分项 | 状态 | 排除占比区间 |
| --- | --- | --- | --- | --- | --- |
| pef_cutoff_product_h_oil | product-h | process_and_flows | mass | exceeds | [0.2143, 0.2143] |
| pef_cutoff_product_h_oil | product-h | process_and_flows | energy | unknown | — |
| pef_cutoff_product_h_oil | product-h | process_and_flows | single_score | unknown | — |
| pef_cutoff_product_h_oil | product-h | process | mass | exceeds | [0.2143, 0.2143] |
| pef_cutoff_product_h_oil | product-h | process | energy | unknown | — |
| pef_cutoff_product_h_oil | product-h | process | GWP100 | exceeds | [0.1663, 0.1663] |

## 三、US EPA 数据质量指标（EPA/600/R-16/096）
| 流编号 | 产品 | 目标端口 | 原卡来源 | R | TiR | GeR | TeR | 采集 | 前提状态 | 前提冲突数 | 条件重算变化 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| epa_sj24_elec_a | product-a | a3_songjiang_2024_elec | verified_calculation | 2 | 1 | 1 | 1 | 1 | 未发现冲突 | 0 | — |
| epa_fg_a3_elec_copy | product-f | a3_fg_2021_copied_2024 | unverified_calculation | 3 | 2 | 1 | 2 | 1 | 未发现冲突 | 0 | — |
| epa_wuhan_e_steam | product-e | a3_wuhan_2025_steam_power | unverified_calculation | 3 | 1 | 1 | 3 | 2 | 未发现冲突 | 0 | — |
| epa_sj22_h_hw | product-h | a3_songjiang_2022_hw | unverified_calculation | 3 | 1 | 1 | 4 | 1 | 未发现冲突 | 0 | — |
| epa_upstream_steel_7e52 | product-a | upstream_7e5282a4_alloy_steel | documented_estimate | 4 | 1 | 1 | 3 | 3 | 未发现冲突 | 0 | — |
| epa_upstream_copper_ore | product-a | upstream_copper_in_ground | undocumented_estimate | 5 | 1 | 2 | 5 | 5 | 前提冲突 | 1 | R:5→— |
| epa_b6_a_it_loss | product-a | b6_a_to_e_epd_loss | verified_calculation | 2 | 1 | 1 | 2 | 1 | 未发现冲突 | 0 | — |
| epa_b6_h_gb20052_loss | product-h | b6_fgh_gb20052_scenario | documented_estimate | 4 | 1 | 2 | 3 | 3 | 未发现冲突 | 0 | — |

### EPA 过程流类型完整性（表 12）
| 过程 | 产品 | 加权得分 (%) | 完整性 DQI | 状态 | 前提状态 | 前提冲突数 |
| --- | --- | --- | --- | --- | --- | --- |
| epa_proc_a_a1a3 | product-a | 68.4848 | 2 | computed | 未发现冲突 | 0 |
| epa_proc_h_c1c4 | product-h | 60 | 2 | computed | 未发现冲突 | 0 |

### EPA 过程评审质量（表 10）
| 过程 | 产品 | 评审 DQI | 已审类型 | 独立第三方类型 | 前提状态 | 前提冲突数 |
| --- | --- | --- | --- | --- | --- | --- |
| epa_rev_r8_tidas_package | — | 5 |  | 无 | 尚未核实 | 0 |
| epa_rev_underlying_epds | — | 1 | third_party_epd_verification, third_party_ghg_inventory_verification | third_party_epd_verification, third_party_ghg_inventory_verification | 尚未核实 | 0 |

## 四、JRC ILCD 数据集质量评级（附录 A 式 3）
| 数据集 | 产品 | ILCD DQR | 最弱项 | 适用维数 | 档位 | 档义 | 前提状态 | 条件重算 DQR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ilcd_a_a1a3 | product-a | 2.8 | 4 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |
| ilcd_e_a1a3 | product-e | 3 | 4 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |
| ilcd_h_c2g | product-h | 3.4 | 4 | 6 | estimate | Data estimate (3.0–4.0] | 未发现冲突 | — |
| ilcd_7e52_steel | product-a | 2.5 | 3 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |
| ilcd_cu_chain | product-a | 3.8 | 5 | 6 | estimate | Data estimate (3.0–4.0] | 未发现冲突 | — |

## 五、ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）
| 交换 | 产品 | 库版本 | 交换类型 | 附加方差 | 总对数方差 | 传播状态 | 前提状态 | 条件重算附加方差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| eco_a_grid_elec | product-a | ecoinvent-v3-2013-methodology-applied-to-tidas | technosphere_input | 0.0007 | 0.0013 | 未传播 | 未发现冲突 | — |
| eco_e_wuhan_steam | product-e | ecoinvent-v3-2013-methodology-applied-to-tidas | technosphere_input | 0.0032 | 0.0038 | 未传播 | 未发现冲突 | — |
| eco_a_alloy_steel | product-a | ecoinvent-v3-2013-methodology-applied-to-tidas | technosphere_input | 0.010625 | 0.011225 | 未传播 | 未发现冲突 | — |
| eco_a_b6_it_elec | product-a | ecoinvent-v3-2013-methodology-applied-to-tidas | technosphere_input | 0.0013 | 0.0019 | 未传播 | 未发现冲突 | — |
| eco_h_b6_cn_elec | product-h | ecoinvent-v3-2013-methodology-applied-to-tidas | technosphere_input | 0.012025 | 0.012625 | 未传播 | 未发现冲突 | — |

## 六、事实前提冲突清单（程序自动对账）
| 标准 | 对象 | 字段 | 原卡声明 | 核实事实 | 冲突说明 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- |
| PEF | ds_a_songjiang_a3 | completeness | present | missing | 关键输入缺失（正泰电气松江厂区被沪松环〔2026〕4号列为水环境重点排污单位，2025 ESG 披露上海园区 2024/2025 年总耗水 10,970/13,420 m3、工业废水 9,076/3,924 t、COD 0.371/3.259 t 及氨氮 0.024/1.21 t；但全部 8 款产品前景 A3 过程均记录 0 m3 工业用水与 0 kg 废水污染物排放。），不能给出无条件 PEF 评分 | 2026-4-.pdf#L29-L37, esg_2025_zh_env#L550-L556, esg_2025_zh_env#L671-L673, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_omitted_water_wastewater/foreground_water_all_8_products |
| PEF | ds_h_songjiang_a3 | completeness | present | missing | 关键输入缺失（正泰电气松江厂区被沪松环〔2026〕4号列为水环境重点排污单位，2025 ESG 披露上海园区 2024/2025 年总耗水 10,970/13,420 m3、工业废水 9,076/3,924 t、COD 0.371/3.259 t 及氨氮 0.024/1.21 t；但全部 8 款产品前景 A3 过程均记录 0 m3 工业用水与 0 kg 废水污染物排放。），不能给出无条件 PEF 评分 | 2026-4-.pdf#L29-L37, esg_2025_zh_env#L550-L556, esg_2025_zh_env#L671-L673, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_omitted_water_wastewater/foreground_water_all_8_products |
| EPA | upstream_copper_in_ground | source | undocumented_estimate | missing | 原件核实该流缺少观测依据（自定义中国铜产业链（98000001-0005 等）缺失 99.98% 地下铜矿资源基本流：产品 A BOM 含等效铜 8,463.73 kg，而全摇篮到大门清单仅计入 Copper, in ground 1.3184 kg（恢复率 0.0156%；全 8 产品 0.0121%-0.0219%），导致 ADPE 至少低估 479x-1,272x（对照产品 A 原 EPD 达 3,176x-7,012x）。），不能按 undocumented_estimate 评分 | script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/bom_copper_equiv_kg, script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/adpe_min_understatement_factor, EPD-CN-00016_cn_mineru#L200 |

