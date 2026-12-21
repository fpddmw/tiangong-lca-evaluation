# 从摇篮到坟墓全生命周期技术审计 · chint-electric

## 一、从摇篮到坟墓 6 阶段边界与技术审计发现
### 六阶段核查覆盖总览
| 生命周期阶段 | 审计发现数 | 最高严重度 | 核查状态 |
| --- | --- | --- | --- |
| 1. 原料获取 | 3 | S3 | 已核查 |
| 2. 上游与厂际运输 | 1 | S1 | 已核查 |
| 3. 生产制造与公用工程 | 2 | S3 | 已核查 |
| 4. 包装与分销 | 1 | S2 | 已核查 |
| 5. 使用与维护 | 1 | S2 | 已核查 |
| 6. 生命末期 (EOL) | 1 | S2 | 已核查 |

### 审计发现明细
| 编号 | 生命周期阶段 | 涉及产品 | 状态 | 严重度 | 核查发现 | 边界与影响 | 证据定位 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| la_raw_ef31_copper_adpe_collapse | 1. 原料获取 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | incomplete | S3 | 非气候 EF 3.1 环境影响基本流出现数量级塌缩：全 8 款产品清单中地下铜矿（Copper, in ground）恢复率仅 0.012%-0.022%（产品 A BOM 含铜 8,463.7 kg 仅检出 1.32 kg），导致 ADPE 至少低估 479x-1,272x（对照产品 A 原 EPD 63.6/197.0 kg Sb-eq 低估 3,176x-7,012x），EP-fw 低估 1.9e5x-2.4e6x，GWP-luluc（0.001 vs 30,400 kg）与 LU（80.6 pt）近乎为零，B6 ODP 为零，严重扭曲 EF 3.1 16 类单分与多类别热点排序（ADPE 在产品 A A1-A3 单分中被压低至 0.12% 第 10 位，而仅铜矿下限即应 >=40.4% 居第 1 位）。 | 所有涉及 ADPE、EP-fw、LU、GWP-luluc、ODP 或 EF 3.1 16 类加权单分的结论均不可直接使用。 | EPD-CN-00016_cn_mineru#L200, script:chint_matrix_ef31_forensics#/product_a_epd_vs_r8_non_climate_ratios, script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics, calc#/calc_balance_cu_product_a/result, calc#/calc_omission_adpe_product_a/result, script:chint_matrix_ef31_forensics#/products/product-a/ef31_single_score_a1a3 |
| la_raw_upstream_proxies_and_cutoffs | 1. 原料获取 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | conditional | S2 | A1-A3 核心高贡献材料（7e5282a4 合金钢板 38.7%-51.2%、电硅钢压延、自合成中国铜链、变压器矿物油）均为国家/同行环评二次代理而非正泰钢厂/铜厂实测；每个 A1-A3/C2G 模型仍留存 18-30 处上游子过程截断端口（0 根截断）与 136-146 项无特征化因子基本流（axes_without_cf）；另产品 F/G 将原 EPD 未拆分的钢材总量（128,924/30,920 kg）按假定比例拆分硅钢与合金钢，并将 others（896/2,672 kg）整体代理为瓷绝缘子。 | 仅反映中国行业平均/代理上游技术水平，且单换铜水足迹数据集（cu-3ce0205e）即令 A/H 的 A1-A3 WDP 飙升 23.1x-28.4x。 | CCDP-CN2269GD001_mineru#L35-L41, CCDP-CN2297OR001_mineru#L21-L27, script:chint_matrix_ef31_forensics#/matrix_summary/a1a3_c2g_cutoff_port_range, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-a:a1-a3/wdp_ratio_max_over_min |
| la_raw_fgh_a1a3_vs_epd_gap | 1. 原料获取 | product-f, product-g, product-h | conflict | S2 | R8 复算 A1-A3 碳足迹与已发表原版 EPD/PCF 存在显著系统偏离：产品 F 为 547.6 t vs 原 EPD 1,135.9 t（-51.8%），产品 G 为 152.8 t vs 原 EPD 323.7 t（-52.8%），产品 H 为 738.4 t vs 原 TILVA PCF 562.6 t（+31.2%），主因钢/铜背景库因子差异、加工切割废料损耗取舍不一致以及原版报告自身缺陷（产品 G 原 EPD 报废阶段 6,250 t 异常与产品 H 原报告误用椰子油替代矿物油）。 | 不可将 R8 A1-A3 数值与原发表 EPD/PCF 数值混用或直接声称复现原声明。 | CCDP-CN2269GD001_mineru#L77, CCDP-CN2297OR001_mineru#L63, 1690789498927463_wayback_extracted#L334-L336, script:chint_matrix_ef31_forensics#/products/product-f/published_comparison, script:chint_matrix_ef31_forensics#/products/product-g/published_comparison, script:chint_matrix_ef31_forensics#/products/product-h/published_comparison |
| la_transport_proxy_distances | 2. 上游与厂际运输 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | conditional | S1 | 上游 A2 原料公路运距普遍采用统一假定值（产品 A/C/D/E 为 1,000 km，产品 F/G 为 100 km）而非供应商实际货运台账；下游 A4 海陆交付运距依据 EPD 港口路线测算，对 C2G 总碳足迹占比 <=0.8% 但对非 B6 阶段有可观影响。 | 缺乏实际货运单据抽样验证，不适用于供应链低碳物流绩效考核。 | EPD-CN-00016_cn_mineru#L241, EPD0468_C_mineru#L92-L94, CCDP-CN2269GD001_mineru#L53 |
| la_mfg_water_wastewater_omitted | 3. 生产制造与公用工程 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | omitted | S3 | 全部 8 款产品制造阶段（A3）前景过程完全遗漏工厂直接取水（0 m3）与工业废水、COD、BOD、氨氮排放（0 kg），与上海市松江区生态环境局沪松环〔2026〕4号将正泰电气列为水环境重点排污单位及 2025 ESG 披露上海园区 2024/2025 年总耗水 10,970/13,420 m3、工业废水 9,076/3,924 t、COD 0.371/3.259 t 的实证事实直接矛盾。 | A3 单元过程水耗与水体富营养化/污染清单不完整，阻断无条件标准达标。 | 2026-4-.pdf#L29-L37, esg_2025_zh_env#L550-L556, esg_2025_zh_env#L671-L673, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_omitted_water_wastewater |
| la_mfg_shared_alloc_and_wuhan_pdf_missing | 3. 生产制造与公用工程 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | incomplete | S2 | 全部 A3 厂内能源与危废均来自共用车间/全厂表计按 MVA 容量或台数分摊，非单产品独立计量：其中产品 F/G 将 2024 松江强度跨年套用于 2021 EPD；产品 E（武汉工厂）按设计产能 40,000 MVA（1/320）分摊而非实际产量，且原件 CHINT-Wuhan-ESG-2025-zh.pdf 未随交付包入库（仅能经母公司 ESG 间接地佐证合并外购蒸汽 1,492.42 tce）；另 2024 原版 EPD-CN-00016 表 10-1 存在 R22 算术高估 +28.1%（R8 已在基线 m1 修正为精确值 0.0996 kg）。 | 产品 E 武汉厂内电/气/危废原件不可在冻结包内直接回读复核；设计产能分母在低开工率下系统性低估单台 A3 负荷。 | EPD-CN-00016_cn_mineru#L242-L254, EPDITALY1454_mineru#L43, CHINT-Wuhan-ESG-2025-zh.pdf.acquire#L1-L19, esg_2025_zh_env#L978, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/wuhan_2025_evidence_and_capacity |
| la_pkg_mass_imbalance_and_biogenic_zero | 4. 包装与分销 | product-c, product-e, product-f, product-g, product-h | conflict | S2 | 5/8 产品包装与安装阶段（A5）存在显著物理质量不守恒：产品 E 在 A5 处置 30,000 kg 钢制运输框架/包装但 A1-A3 未投入（净差 -30,000 kg，占产品总重 13.9%）；产品 C 在 A5 处置 4,390 kg 包装但 A1-A3 为 0（净差 -4,390 kg）；产品 H 在 A5 处置 2,400 kg 碎木但 A1-A3 未投入；产品 F（-2,000 kg）与 G（-1,500 kg）将木包装同时在 A5 与 C1-C4 重复处置；此外 R8 对木材/纸板采用 0/0 生物碳口径（生物源 CO2 无 CF），致使 A5 碳足迹较 EN 15804 -1/+1 原版 EPD 低 75%-89%。 | 跨阶段物料账仅在产品 A/B/D 闭合，C/E/F/G/H 存在包装漏建或双计。 | script:chint_enterprise_mass_sensitivity#/mass_balance, calc#/calc_balance_mass_product_e/result, calc#/calc_balance_mass_product_h/result, EPDITALY1454_mineru#L247-L249, EPDITALY1454_mineru#L261 |
| la_use_b6_dominance_and_fgh_bounds | 5. 使用与维护 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | conditional | S2 | 运行电损（B6）主导全部 8 款产品 93.24%-98.45% 的全周期碳足迹，但无一产品拥有实际投运变电站电损监测数据：产品 F/G/H 采用 GB 20052 能效等级×负载率工程情景导致 C2G 碳足迹宽幅波动 1.91x-1.97x；产品 H 交付地为内蒙古包头却套用全国网或上海网而非高煤电占比的蒙西/华北电网；产品 D 电网从西班牙切至意大利令 C2G 暴涨 +57.18%；除 A/B 含 80 kg 橡胶垫片更换外，C-H 完全未建 B2-B5 运维与滤油/换油耗材。 | 产品 F/G/H 的 C2G 单点值不具备精度代表性，必须以情景区间报告并明确电网与负载假设。 | script:chint_matrix_ef31_forensics#/products/product-h/b6_gwp_share, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-f:c2g, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-g:c2g, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-h:c2g, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-d:c2g, 1690789498927463_wayback_extracted#L305-L312 |
| la_eol_h_oil_cutoff_and_no_cff | 6. 生命末期 (EOL) | product-c, product-f, product-g, product-h | incomplete | S2 | 生命末期（C1-C4）处置边界与质量守恒跨产品不统一：产品 H 基线将 49,500 kg 矿物绝缘油（占整机 21.4%，远超 PEF 3% 截断上限）按再生截断计为零负担（切为焚烧 m94 时 C1-C4 激增 6.08 倍至 195.3 tCO2e）；产品 F/G 仅按危废处置 30% 矿物油（11,250/4,530 kg），余下 70%（26,250/10,570 kg）归入一般固废填埋；产品 C 退役油量（13,800 kg）较投入（13,100 kg）多 700 kg；全部 8 产品均采用严格 PPP 截断而未实施 Module D 或 PEF CFF 循环足迹公式（全 25 类别负抵消为 0%）。 | 不满足 EU PEF 循环足迹公式（CFF）要求；产品 H 基线显著低估报废矿物油环境风险。 | script:chint_enterprise_mass_sensitivity#/mass_balance/product-h, script:chint_enterprise_mass_sensitivity#/mass_balance/product-f, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-h:c1-c4, r6_waste_eol_reconciliation_basis#L1-L5 |
| la_enterprise_2022_ledger_conflict | 企业总账与多产品 | product-c, product-h | conflict | S3 | 企业多产品厂期总账未闭合且存在直接自相矛盾：同属松江工厂 2022 年度的产品 H 与产品 C 中，H 将全厂 8 栋厂房危废（1,007.338 t）与天然气（125.8 万 m3）按 1/170 台全额分摊至单台（危废 5,925.52 kg = 24.69 kg/MVA、生活垃圾 0 kg），C 则按 40/240 缩放 H 的电/气/柴（隐含假设全厂 170 台均为 240 MVA = 40,800 MVA）却从 2024 年借用 170.12 kg 危废（4.25 kg/MVA，单位 MVA 危废强度差 5.81 倍）；另正泰电气 2025 ESG 披露的绿电/绿证市场法减排权益（Scope 2 市场法与位置法差额 5,120.67 tCO2e）未建立跨产品线防重复宣称总账。 | 无法在企业级汇总 8 款产品形成闭合的厂期能源、危废与绿电权益总账。 | 1691479332905905_ghg2022#L154-L156, 1691479332905905_ghg2022#L406-L435, esg_2025_zh_env#L955-L957, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_2022_c_vs_h_contradiction, calc#/calc_reconcile_sj22_hw/result |
| la_cross_matrix_verified | 跨阶段/全链 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | verified | S0 | 全部 8 款产品、101 项原生 LifeCycleModel 均实现确定性矩阵独立复算通过：0 失败模型、0 缺件排除、0 声明值冲突、0 根部截断、0 不可达过程、0 回路，最大相对残差 1.45e-15，且 8 款产品 A1-A3+A4+A5+B6+C1-C4 与 C2G 净值加和误差均为 0.00 kg CO2e。 | — | baseline#/summary, script:chint_matrix_ef31_forensics#/matrix_summary, script:chint_matrix_ef31_forensics#/matrix_summary |
| la_cross_tidas_version_conflicts_and_no_unc | 跨阶段/全链 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | conflict | S3 | 数据治理与可复用性存在硬性合规阻断：基线检出 139 项 TIDAS 同 UUID@版本内容冲突，其中 5 项共享过程（1085ca73 塑料绝缘配件、250ef2b3 制浆、60af6c08 PVC、95f9a28a 锯材、cc8d5de2 玻璃绝缘子，活体模型覆盖 7-50 个）在 r8 修改了交换清单却未变更版本号 @01.01.001；全部 8 款 25-240 MVA 变压器共用 400 kVA 10/0.4 kV 通用流 UUID 作为参考产品流；508 份 TIDAS 过程中 507 份无交换不确定性参数（104 项前景为 0），谱系方差未在原生矩阵中传播。 | 违反 TIDAS 与 GB/T 43620/ISO/TS 14048 版本不可变性与基准流语义一致性，未整改前禁止直接入库复用。 | baseline#/summary/reference_conflicts, script:chint_matrix_ef31_forensics#/tidas_reference_conflicts, script:chint_matrix_ef31_forensics#/tidas_uncertainty_propagation, calc#/calc_shared_tidas_conflicts/result |

## 二、原始凭证核实事实台账
| 事实编号 | 对象 | 来源性质 | 核实事实 | 原件定位 |
| --- | --- | --- | --- | --- |
| fact_sj24_a3_power_alloc | a3_songjiang_2024_elec | allocated_by_output | 松江变压器车间 2024 年外购电网电 12,800,886.81 kWh 与光伏 460,240 kWh 为车间共用计量，按全车间产能产量积 46,588,188 kVA 分摊至单台产品（产品 A 40 MVA 分得 10,990.67 kWh = 39,566.42 MJ），非单台独立分表实测。 | EPD-CN-00016_cn_mineru#L242-L251, process-a-a1a3#/processDataSet/exchanges/exchange/21/meanAmount |
| fact_sj24_r22_epd_err | a3_songjiang_2024_r22 | allocated_by_output | 松江车间 2024 年 R22 制冷剂总量 116 kg 按 40,000/46,588,188 kVA 精确分摊应为 0.099596 kg（R8 基线采用精确值），原发 EPD-CN-00016 表 10-1 误算为 0.12758711 kg（高估 +28.1%）。 | EPD-CN-00016_cn_mineru#L247-L254, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_2024_epd_r22_audit/epd_overstatement_pct |
| fact_fg_2024_copy_onto_2021 | a3_fg_2021_copied_2024 | allocated_by_output | 产品 F（CCDP-CN2269GD001）与产品 G（CCDP-CN2297OR001）原版 TÜV EPD 基准年为 2021 年且未披露 A3 厂内能耗/废弃物清单，R8 模型跨年套用松江 2024 年单位 MVA 强度（时间差 3 年，未经 2021 年原厂能耗核验）。 | CCDP-CN2269GD001_mineru#L47, CCDP-CN2297OR001_mineru#L33, script:chint_enterprise_mass_sensitivity#/a3_utility_intensity/product-f/grid_kwh_per_mva, script:chint_enterprise_mass_sensitivity#/a3_utility_intensity/product-g/grid_kwh_per_mva |
| fact_sj22_h_hw_unit_alloc | a3_songjiang_2022_hw | allocated_by_output | 松江 2022 核查报告覆盖 8 栋厂房全年危废 1,007.338 t 与变压器产量 170 台；process-h-a1a3 将全厂危废与天然气 125.8 万 m3 按 1/170 均摊至单台（危废 5,925.52 kg = 24.69 kg/MVA，天然气 7,400 m3），而同厂同年产品 C 却采用 2024 年危废强度 4.25 kg/MVA（相差 5.81 倍），且 H 遗漏生活垃圾处置。 | 1691479332905905_ghg2022#L155-L163, 1691479332905905_ghg2022#L406-L435, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_2022_c_vs_h_contradiction/h_over_c_hw_per_mva_ratio |
| fact_sj_water_omitted | a3_factory_water_wastewater | missing | 正泰电气松江厂区被沪松环〔2026〕4号列为水环境重点排污单位，2025 ESG 披露上海园区 2024/2025 年总耗水 10,970/13,420 m3、工业废水 9,076/3,924 t、COD 0.371/3.259 t 及氨氮 0.024/1.21 t；但全部 8 款产品前景 A3 过程均记录 0 m3 工业用水与 0 kg 废水污染物排放。 | 2026-4-.pdf#L29-L37, esg_2025_zh_env#L550-L556, esg_2025_zh_env#L671-L673, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_omitted_water_wastewater/foreground_water_all_8_products |
| fact_wuhan_e_missing_pdf_and_design_cap | a3_wuhan_2025_steam_power | unverified_calculation | 产品 E（武汉工厂）2025 年 A3 蒸汽（49,522.59 kg）、电网电与光伏均以 EPDITALY1454 披露的设计年产能 40,000 MVA 为分母（125/40,000 = 1/320）而非实际年产量，且原件 CHINT-Wuhan-ESG-2025-zh.pdf 未随冻结包入库（包内仅有 777 B 抓取清单 .acquire.json、二次摘要与母公司合并蒸汽 1,492.42 tce）。 | EPDITALY1454_mineru#L43, CHINT-Wuhan-ESG-2025-zh.pdf.acquire#L1-L19, esg_2025_zh_env#L978, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/wuhan_2025_evidence_and_capacity/wuhan_esg_pdf_or_txt_present_in_release |
| fact_upstream_steel_proxy | upstream_7e5282a4_alloy_steel | secondary_database | 全 8 款产品 A1-A3 第一大碳足迹贡献过程 7e5282a4@01.01.001（合金钢板，占 A1-A3 GWP 38.7%-51.2%）与 98000001-0014（电硅钢压延产品）均采用天工/同行环评构建的中国二次代理数据集，而非正泰实际钢厂供应商一手数据。 | cat2_alloy_steel_plate__7e5282a4-cf59-47cc-8d4a-383e1ea8d3f2__01.01.00#/processDataSet/processInformation/dataSetInformation/common:generalComment, native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/rows/0 |
| fact_upstream_copper_ore_missing | upstream_copper_in_ground | missing | 自定义中国铜产业链（98000001-0005 等）缺失 99.98% 地下铜矿资源基本流：产品 A BOM 含等效铜 8,463.73 kg，而全摇篮到大门清单仅计入 Copper, in ground 1.3184 kg（恢复率 0.0156%；全 8 产品 0.0121%-0.0219%），导致 ADPE 至少低估 479x-1,272x（对照产品 A 原 EPD 达 3,176x-7,012x）。 | script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/bom_copper_equiv_kg, script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/adpe_min_understatement_factor, EPD-CN-00016_cn_mineru#L200 |
| fact_b6_a_to_e_epd_calc | b6_a_to_e_epd_loss | verified_calculation | 产品 A-E 的 35 年使用阶段电损（占 C2G GWP 93.2%-96.3%）按第三方核验 EPD/PCR EPDItaly018 标准负载曲线计算并配对 2023 年出口国高压电网混合因子（IT/ES/CO），并非变电站实际 35 年运行表计实测。 | EPD-CN-00016_cn_mineru#L200-L202, EPDITALY1454_mineru#L200-L201, process-g-it-hv#/processDataSet/processInformation/dataSetInformation/common:generalComment |
| fact_b6_fgh_engineered_proxy | b6_fgh_gb20052_scenario | engineering_estimate | 产品 F/G 原版 TÜV EPD 未披露铭牌空负载损耗，产品 H 亦未披露实测负载率，R8 采用 GB 20052-2024 能效等级（G1-G3）× 假定负载率（k=0.5-0.8）构造工程情景，致 F/G/H 的 C2G 碳足迹跨度达 1.91x-1.97x；且产品 H 发往内蒙古包头却采用中国全国网或上海网而非蒙西/华北区域电网。 | r6_gb20052_b6_scenarios_basis#L1-L3, 1690789498927463_wayback_extracted#L305-L312, script:chint_enterprise_mass_sensitivity#/sensitivity_spreads/product-h:c2g/gwp_ratio_max_over_min |
| fact_eol_h_oil_cutoff | eol_h_49500kg_oil_cutoff | missing | 产品 H 基线退役过程 process-h-c1c4 仅处置 181,524 kg 物料，将 49,500 kg 变压器矿物绝缘油（占整机 21.4% 质量）按废油再生截断计为零负担；若按危废焚烧（m94），C1-C4 排放将由 32.10 t 跃升 6.08 倍至 195.33 t CO2e。 | process-h-a1a3#/processDataSet/exchanges/exchange/2/meanAmount, native#/m93/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m94/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| fact_tidas_5_live_version_conflicts | tidas_shared_version_conflicts | unverified_calculation | 基线检出 139 项 TIDAS 同 UUID@版本内容冲突（same_id_different_content），其中 134 项为 r2 refs/readbacks 元数据重复，另有 5 项活体模型引用过程（1085ca73/250ef2b3/60af6c08/95f9a28a/cc8d5de2，覆盖 7-50 个模型）在 r8 就地修改交换方向/条目却未递增版本号 @01.01.001。 | script:chint_matrix_ef31_forensics#/tidas_reference_conflicts/exchange_differing_conflicts, process-1085ca73-plastics-fittings#/processDataSet/exchanges/exchange/7, 1085ca73-4d8b-4400-83c9-c4779a1ec1f7_01.01.001#/processDataSet/exchanges/exchange/7 |
| fact_tidas_no_matrix_uncertainty | tidas_matrix_uncertainty | missing | 全部 508 份 TIDAS 过程文件中仅 1 份（2 条交换）记录了交换不确定性分布，104 项前景过程均为 0 条，101 项原生矩阵求解未在模型结构内传播 ecoinvent 谱系方差（propagated=false）。 | script:chint_matrix_ef31_forensics#/tidas_uncertainty_propagation/total_processes_checked |
| fact_c_scrap_and_transport_est | a1a3_c_scrap_transport | engineering_estimate | 产品 C 原版 EPD0468 表 2 明确将硅钢 3%、钢材 25%、纸板 20%、木材 5%、油漆 60 kg 损耗及 1,000 km 原料/废料/哥伦比亚内陆运距归为技术部门经验估算，非实测台账。 | EPD0468_C_mineru#L92-L94 |

## 三、物理守恒、联合约束与多产品稳健性复算
| 编号 | 算子 | 分析名称 | 涉及产品 | 状态 | 关键数值结果 | 物理/边界依据 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| calc_allocation_sj24_mva_vs_mass | allocation | 松江 2024 变压器车间电网电按 MVA 产能 vs 整机净重分摊敏感性检验 | product-a, product-b, product-d | computed | 共享池=52205.69 kWh，方案数=2 | 对松江 2024 同一车间三款代表产品（A 40 MVA/79.3 t、B 25 MVA/59.1 t、D 125 MVA/175.15 t）共享电网电池比较 MVA 与质量两种分摊驱动因子的单台分配差异。 | EPD-CN-00016_cn_mineru#L247-L254, script:chint_enterprise_mass_sensitivity#/a3_utility_intensity/product-a/grid_kwh |
| calc_balance_cu_product_a | balance | 产品 A 铜元素摇篮到大门质量守恒硬检（BOM 8,463.7 kg vs 清单地下铜矿 1.32 kg） | product-a | computed | 残差区间 [-8462.4116, -8462.4116] kg，零可达=否 | 对比产品 A 前景 BOM 等效金属铜投入（电磁线 7,973.93 + 铜线材 462.50 + 65%×42 kg 黄铜 = 8,463.73 kg Cu）与 m1 原生矩阵基本流总清单中地下铜矿（Copper, in ground = 1.3184 kg）的物理守恒性。 | script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/bom_copper_equiv_kg, script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/inventory_copper_in_ground_kg |
| calc_balance_mass_product_e | balance | 产品 E（武汉 125 MVA）全生命周期质量守恒检验（缺 30,000 kg A5 钢包装投入） | product-e | computed | 残差区间 [-30000, -30000] kg，零可达=否 | 核对产品 E A1-A3 原料总投入（215,804 kg）+ A5 润滑油（3.552 kg）与 A5 包装处置（44,003.552 kg 含 30 t 回收金属）+ C1-C4 退役总废物（201,804 kg）质量守恒。 | script:chint_enterprise_mass_sensitivity#/mass_balance/product-e/a1a3_materials_kg, script:chint_enterprise_mass_sensitivity#/mass_balance/product-e/a5_waste_out_kg, script:chint_enterprise_mass_sensitivity#/mass_balance/product-e/c1c4_waste_out_kg |
| calc_balance_mass_product_h | balance | 产品 H（松江 240 MVA）全生命周期质量守恒检验（49,500 kg 矿物油截断与 2,400 kg A5 包装） | product-h | computed | 残差区间 [47100, 47100] kg，零可达=否 | 核对产品 H A1-A3 原料投入（231,024 kg）+ A5 润滑油（2.0 kg）与 A5 处置（2,402 kg）+ C1-C4 退役处置（181,524 kg，截断 49,500 kg 绝缘油）质量守恒。 | script:chint_enterprise_mass_sensitivity#/mass_balance/product-h/a1a3_materials_kg, script:chint_enterprise_mass_sensitivity#/mass_balance/product-h/a5_waste_out_kg, script:chint_enterprise_mass_sensitivity#/mass_balance/product-h/c1c4_waste_out_kg |
| calc_gases_product_a_a3_direct | gases | 产品 A 制造阶段（A3）直接温室气体排放分项与化学计量对账 | product-a | computed | 总当量=2532.9102 kg CO2e，冲突=否 | 按 IPCC AR6 GWP100 核对 process-a-a1a3 直接化石源 CO2、CH4、N2O 及制冷剂 R22（HCFC-22）排放当量，并检验生物源/土地利用分项缺失情况。 | process-a-a1a3#/processDataSet/exchanges/exchange/25/meanAmount, process-a-a1a3#/processDataSet/exchanges/exchange/30/meanAmount |
| calc_omission_adpe_product_a | omission-impact | 产品 A 缺失金属矿石基本流对 ADPE 的遗漏占比上下界 | product-a | computed | 已算 (4 项字段) | 以 m1 已建 ADPE 0.020023 kg Sb-eq 为已纳入项，以仅铜矿物理下限 11.5953 kg Sb-eq（8,463.73 kg Cu × 0.00137）至原发表 EPD-CN-00016 A1-A3 值 63.6 kg Sb-eq 差额 63.58 kg Sb-eq 为遗漏区间。 | script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/modeled_adpe_a1a3_kg_sb, script:chint_matrix_ef31_forensics#/products/product-a/ef31_completeness_forensics/copper_only_adpe_floor_kg_sb, EPD-CN-00016_cn_mineru#L200 |
| calc_reconcile_sj22_hw | reconcile | 松江 2022 厂期危废总账对账（产品 C 强度推算全厂仅 28.9 t vs 核证 1,007.3 t） | product-c, product-h | computed | 总账余量=978417.515 kg | 按松江 2022 核查报告总危废 1,007,338 kg 与变压器年产量 170 台，核对产品 C 采用的 2024 年危废强度（170.1205 kg/40 MVA）与产品 H 采用的全厂均摊强度（5,925.52 kg/台）之间的总账失衡。 | 1691479332905905_ghg2022#L156, 1691479332905905_ghg2022#L419, script:chint_enterprise_mass_sensitivity#/enterprise_reconciliation/songjiang_2022_c_vs_h_contradiction/sj22_total_hw_kg |
| calc_scenarios_d_vs_e | scenarios | 同容量 125 MVA 产品 D（上海）vs 产品 E（武汉）多边界与电网情景方向翻转检验 | product-d, product-e | computed | 区间 [-70701.8, 7.815e+06] kg CO2e，状态=unresolved | 检验两款同额定容量（125 MVA/230 kV 出口西班牙）变压器在 A1-A3（m28-m36）、C2G 西班牙电网（m34-m44）及 D 意大利电网反事实（m35-m44）情景下差值 D-E 的符号稳健性。 | script:chint_matrix_ef31_forensics#/product_d_vs_e_comparison/a1_a3_diff_d_minus_e_kg, script:chint_matrix_ef31_forensics#/product_d_vs_e_comparison/c2g_diff_d_minus_e_kg, native#/m35/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| calc_shared_tidas_conflicts | shared-process | 5 项活体模型共享 TIDAS 过程同 UUID@版本交换内容篡改核查 | product-a, product-b, product-c, product-d, product-e, product-f, product-g, product-h | computed | 已算 (1 项字段) | 核查交付包内 r2-bg-and-grid-bundle 与 r8-upstream-and-grids 中 5 项同 UUID@01.01.001 共享过程（塑料绝缘配件、制浆、PVC、锯材、玻璃绝缘子）的交换内容与边界漂移。 | script:chint_matrix_ef31_forensics#/tidas_reference_conflicts/exchange_differing_conflicts, process-1085ca73-plastics-fittings#/processDataSet/exchanges/exchange/7, 1085ca73-4d8b-4400-83c9-c4779a1ec1f7_01.01.001#/processDataSet/exchanges/exchange/7 |

## 四、评审侧独立验证脚本留档
| 脚本编号 | 名称 | 脚本文件 | SHA-256 | 复现命令 | 依据 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- |
| chint_enterprise_mass_sensitivity | CHINT A-H 全周期质量守恒、企业多产品公用工程总账对账与 101 模型敏感性区间核验 | audit_enterprise_mass_and_sensitivity.py | 79fa1ff5b614 | PYTHONPATH=. .venv/bin/python .local/v6-blind-eval/chint-v6-blind/scripts/audit_enterprise_mass_and_sensitivity.py | 独立核查 A-H 8 款变压器 A1-A3 投入与 A5/C1-C4 废物流质量守恒、松江 2024 vs 2022 厂期能耗/危废/水务分摊一致性、武汉 2025 产能分母与缺原件核证状态、以及全部 101 项模型敏感性波动区间。 | EPD-CN-00016_cn_mineru#L243-L254, 1691479332905905_ghg2022#L154-L156, 1691479332905905_ghg2022#L406-L435, 2026-4-.pdf#L29-L37, esg_2025_zh_env#L550-L556, esg_2025_zh_env#L963-L982, EPDITALY1454_mineru#L43, CHINT-Wuhan-ESG-2025-zh.pdf.acquire#L1-L19 |
| chint_matrix_ef31_forensics | CHINT A-H 101 模型原生复算、EF 3.1 16类完整性与 139 项 TIDAS 引用冲突独立核验 | audit_matrix_and_ef31_forensics.py | b89a05006bb0 | PYTHONPATH=. .venv/bin/python .local/v6-blind-eval/chint-v6-blind/scripts/audit_matrix_and_ef31_forensics.py | 独立复核全部 101 项原生闭合矩阵残差、零抵消特征、分阶段加和、8 份原版 EPD/PCF 差异、EF 3.1 16 类单分与铜元素守恒/ADPE/EP-fw 缺失塌缩、以及 139 项 TIDAS 同 UUID@版本内容冲突与交换级不确定性传播状态。 | EPD-CN-00016_cn_mineru#L200-L202, EPD0468_C_mineru#L102, EPDITALY1454_mineru#L247-L248, CCDP-CN2269GD001_mineru#L77, CCDP-CN2297OR001_mineru#L63, 1690789498927463_wayback_extracted#L397-L404, process-1085ca73-plastics-fittings#/processDataSet/exchanges/exchange/7, 1085ca73-4d8b-4400-83c9-c4779a1ec1f7_01.01.001#/processDataSet/exchanges/exchange/7 |

## 五、原生矩阵独立复算与基线总账（Mx=f, g=Bx, h=Cg）
> **摘要视图**：共独立复算 101 个原生模型、合计 2525 行指标面板。下表展示各产品代表性基线算例的核心指标（56 行）；全部 2525 行完整明细请见 [`tables/recomputation.csv`](tables/recomputation.csv)（已逐行通过 `verify` 核验）。

| 算例 | 产品 | 边界阶段 | 影响类别 | 方法版本 | 净值 | 单位 | 正贡献 | 负信用 | 抵消度 | 最大残差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m11 | product-a | c2g | Climate change (total) | 01.00.000 | 8.8883e+06 | kg CO2 Equivalents | 8.888e+06 | 0 | 0 | 8.73e-16 |
| m11 | product-a | c2g | Climate change - fossil | 01.00.000 | 8.81884e+06 | kg CO2 Equivalents | 8.819e+06 | 0 | 0 | 8.73e-16 |
| m11 | product-a | c2g | Resource use, fossils | 01.00.010 | 1.40656e+08 | MJ | 1.407e+08 | 0 | 0 | 8.73e-16 |
| m11 | product-a | c2g | Resource use, minerals and metals | 01.00.010 | 0.028093 | kg Sb equivalents | 0.0281 | 0 | 0 | 8.73e-16 |
| m11 | product-a | c2g | Water use (AWARE) | 03.00.014 | 1.92015e+06 | m3-world equivalents | 1.92e+06 | 2.871e-14 | 0 | 8.73e-16 |
| m11 | product-a | c2g | Acidification | 01.04.000 | 13279.155026 | mol H+ equivalents | 13279.155 | 0 | 0 | 8.73e-16 |
| m11 | product-a | c2g | Particulate matter | 02.00.011 | 0.154957 | disease incidence | 0.155 | 0 | 0 | 8.73e-16 |
| m19 | product-b | c2g | Climate change (total) | 01.00.000 | 5.94706e+06 | kg CO2 Equivalents | 5.947e+06 | 0 | 0 | 4.82e-16 |
| m19 | product-b | c2g | Climate change - fossil | 01.00.000 | 5.90079e+06 | kg CO2 Equivalents | 5.901e+06 | 0 | 0 | 4.82e-16 |
| m19 | product-b | c2g | Resource use, fossils | 01.00.010 | 9.39746e+07 | MJ | 9.397e+07 | 0 | 0 | 4.82e-16 |
| m19 | product-b | c2g | Resource use, minerals and metals | 01.00.010 | 0.022328 | kg Sb equivalents | 0.0223 | 0 | 0 | 4.82e-16 |
| m19 | product-b | c2g | Water use (AWARE) | 03.00.014 | 1.30598e+06 | m3-world equivalents | 1.306e+06 | 2.465e-14 | 0 | 4.82e-16 |
| m19 | product-b | c2g | Acidification | 01.04.000 | 9036.682403 | mol H+ equivalents | 9036.6824 | 0 | 0 | 4.82e-16 |
| m19 | product-b | c2g | Particulate matter | 02.00.011 | 0.104388 | disease incidence | 0.1044 | 0 | 0 | 4.82e-16 |
| m27 | product-c | c2g | Climate change (total) | 01.00.000 | 6.39745e+06 | kg CO2 Equivalents | 6.397e+06 | 0 | 0 | 3.96e-16 |
| m27 | product-c | c2g | Climate change - fossil | 01.00.000 | 6.07209e+06 | kg CO2 Equivalents | 6.072e+06 | 0 | 0 | 3.96e-16 |
| m27 | product-c | c2g | Resource use, fossils | 01.00.010 | 7.048e+07 | MJ | 7.048e+07 | 0 | 0 | 3.96e-16 |
| m27 | product-c | c2g | Resource use, minerals and metals | 01.00.010 | 0.024971 | kg Sb equivalents | 0.025 | 0 | 0 | 3.96e-16 |
| m27 | product-c | c2g | Water use (AWARE) | 03.00.014 | 1.09088e+06 | m3-world equivalents | 1.091e+06 | 3.74e-14 | 0 | 3.96e-16 |
| m27 | product-c | c2g | Acidification | 01.04.000 | 16292.166341 | mol H+ equivalents | 16292.1663 | 0 | 0 | 3.96e-16 |
| m27 | product-c | c2g | Particulate matter | 02.00.011 | 0.157657 | disease incidence | 0.1577 | 0 | 0 | 3.96e-16 |
| m34 | product-d | c2g | Climate change (total) | 01.00.000 | 1.33098e+07 | kg CO2 Equivalents | 1.331e+07 | 0 | 0 | 5.64e-16 |
| m34 | product-d | c2g | Climate change - fossil | 01.00.000 | 1.32066e+07 | kg CO2 Equivalents | 1.321e+07 | 0 | 0 | 5.64e-16 |
| m34 | product-d | c2g | Resource use, fossils | 01.00.010 | 3.26279e+08 | MJ | 3.263e+08 | 0 | 0 | 5.64e-16 |
| m34 | product-d | c2g | Resource use, minerals and metals | 01.00.010 | 0.057691 | kg Sb equivalents | 0.0577 | 0 | 0 | 5.64e-16 |
| m34 | product-d | c2g | Water use (AWARE) | 03.00.014 | 4.41045e+06 | m3-world equivalents | 4.41e+06 | 7.73e-14 | 0 | 5.64e-16 |
| m34 | product-d | c2g | Acidification | 01.04.000 | 22969.80327 | mol H+ equivalents | 22969.8033 | 0 | 0 | 5.64e-16 |
| m34 | product-d | c2g | Particulate matter | 02.00.011 | 0.233863 | disease incidence | 0.2339 | 0 | 0 | 5.64e-16 |
| m44 | product-e | c2g | Climate change (total) | 01.00.000 | 1.31058e+07 | kg CO2 Equivalents | 1.311e+07 | 0 | 0 | 4.29e-16 |
| m44 | product-e | c2g | Climate change - fossil | 01.00.000 | 1.30054e+07 | kg CO2 Equivalents | 1.301e+07 | 0 | 0 | 4.29e-16 |
| m44 | product-e | c2g | Resource use, fossils | 01.00.010 | 3.19096e+08 | MJ | 3.191e+08 | 0 | 0 | 4.29e-16 |
| m44 | product-e | c2g | Resource use, minerals and metals | 01.00.010 | 0.08576 | kg Sb equivalents | 0.0858 | 0 | 0 | 4.29e-16 |
| m44 | product-e | c2g | Water use (AWARE) | 03.00.014 | 4.4468e+06 | m3-world equivalents | 4.447e+06 | 8.172e-14 | 0 | 4.29e-16 |
| m44 | product-e | c2g | Acidification | 01.04.000 | 23230.26199 | mol H+ equivalents | 23230.262 | 0 | 0 | 4.29e-16 |
| m44 | product-e | c2g | Particulate matter | 02.00.011 | 0.232879 | disease incidence | 0.2329 | 0 | 0 | 4.29e-16 |
| m53 | product-f | baseline-excl-b6 | Climate change (total) | 01.00.000 | 646156.116659 | kg CO2 Equivalents | 646156.1167 | 0 | 0 | 4.40e-16 |
| m53 | product-f | baseline-excl-b6 | Climate change - fossil | 01.00.000 | 646010.837238 | kg CO2 Equivalents | 646010.8372 | 0 | 0 | 4.40e-16 |
| m53 | product-f | baseline-excl-b6 | Resource use, fossils | 01.00.010 | 6.18986e+06 | MJ | 6.19e+06 | 0 | 0 | 4.40e-16 |
| m53 | product-f | baseline-excl-b6 | Resource use, minerals and metals | 01.00.010 | 0.030998 | kg Sb equivalents | 0.031 | 0 | 0 | 4.40e-16 |
| m53 | product-f | baseline-excl-b6 | Water use (AWARE) | 03.00.014 | 1.20879e+06 | m3-world equivalents | 1.209e+06 | 1.028e-13 | 0 | 4.40e-16 |
| m53 | product-f | baseline-excl-b6 | Acidification | 01.04.000 | 4721.171849 | mol H+ equivalents | 4721.1718 | 0 | 0 | 4.40e-16 |
| m53 | product-f | baseline-excl-b6 | Particulate matter | 02.00.011 | 0.021372 | disease incidence | 0.0214 | 0 | 0 | 4.40e-16 |
| m68 | product-g | baseline-excl-b6 | Climate change (total) | 01.00.000 | 186929.675584 | kg CO2 Equivalents | 186929.6756 | 0 | 0 | 4.71e-16 |
| m68 | product-g | baseline-excl-b6 | Climate change - fossil | 01.00.000 | 186892.597692 | kg CO2 Equivalents | 186892.5977 | 0 | 0 | 4.71e-16 |
| m68 | product-g | baseline-excl-b6 | Resource use, fossils | 01.00.010 | 2.15172e+06 | MJ | 2.152e+06 | 0 | 0 | 4.71e-16 |
| m68 | product-g | baseline-excl-b6 | Resource use, minerals and metals | 01.00.010 | 0.007538 | kg Sb equivalents | 0.0075 | 0 | 0 | 4.71e-16 |
| m68 | product-g | baseline-excl-b6 | Water use (AWARE) | 03.00.014 | 291458.922418 | m3-world equivalents | 291458.9224 | 3.887e-14 | 0 | 4.71e-16 |
| m68 | product-g | baseline-excl-b6 | Acidification | 01.04.000 | 1324.261571 | mol H+ equivalents | 1324.2616 | 0 | 0 | 4.71e-16 |
| m68 | product-g | baseline-excl-b6 | Particulate matter | 02.00.011 | 0.006765 | disease incidence | 0.0068 | 0 | 0 | 4.71e-16 |
| m92 | product-h | baseline-excl-b6 | Climate change (total) | 01.00.000 | 818609.722636 | kg CO2 Equivalents | 818609.7226 | 0 | 0 | 5.08e-16 |
| m92 | product-h | baseline-excl-b6 | Climate change - fossil | 01.00.000 | 818477.356223 | kg CO2 Equivalents | 818477.3562 | 0 | 0 | 5.08e-16 |
| m92 | product-h | baseline-excl-b6 | Resource use, fossils | 01.00.010 | 8.8723e+06 | MJ | 8.872e+06 | 0 | 0 | 5.08e-16 |
| m92 | product-h | baseline-excl-b6 | Resource use, minerals and metals | 01.00.010 | 0.032827 | kg Sb equivalents | 0.0328 | 0 | 0 | 5.08e-16 |
| m92 | product-h | baseline-excl-b6 | Water use (AWARE) | 03.00.014 | 1.3884e+06 | m3-world equivalents | 1.388e+06 | 1.466e-13 | 0 | 5.08e-16 |
| m92 | product-h | baseline-excl-b6 | Acidification | 01.04.000 | 5196.944285 | mol H+ equivalents | 5196.9443 | 0 | 0 | 5.08e-16 |
| m92 | product-h | baseline-excl-b6 | Particulate matter | 02.00.011 | 0.021563 | disease incidence | 0.0216 | 0 | 0 | 5.08e-16 |

### 声明值与复算对账
| 算例 | 产品 | 类别 | 声明值 | 复算+调整 | 残差 | 状态 | 未知截断端口 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| m1 | product-a | Human toxicity, cancer - inorganics | 3.46873e-06 | 3.46873e-06 | -4.23516e-22 | 匹配 | — |
| m1 | product-a | Ecotoxicity, freshwater | 12613.86098 | 12613.86098 | 3.63798e-12 | 匹配 | — |
| m1 | product-a | Climate change - land use and land use change | 0.000392 | 0.000392 | 5.42101e-20 | 匹配 | — |
| m1 | product-a | Human toxicity, cancer | 5.32766e-06 | 5.32766e-06 | 8.47033e-22 | 匹配 | — |
| m1 | product-a | Human toxicity, cancer - organics | 1.85893e-06 | 1.85893e-06 | 2.11758e-22 | 匹配 | — |
| m1 | product-a | Climate change (total) | 225026.363752 | 225026.363752 | -8.73115e-11 | 匹配 | — |
| m1 | product-a | Climate change - biogenic | 45.214091 | 45.214091 | -7.10543e-15 | 匹配 | — |
| m1 | product-a | Human toxicity, non-cancer | 0.000382 | 0.000382 | -1.6263e-19 | 匹配 | — |
| m1 | product-a | Climate change - fossil | 224981.149269 | 224981.149269 | -5.82077e-11 | 匹配 | — |
| m1 | product-a | Human toxicity, non-cancer - organics | 9.55073e-06 | 9.55073e-06 | 0 | 匹配 | — |
| m1 | product-a | Human toxicity, non-cancer - inorganics | 0.000373 | 0.000373 | -5.42101e-20 | 匹配 | — |
| m1 | product-a | Resource use, fossils | 2.50359e+06 | 2.50359e+06 | 0 | 匹配 | — |
| m1 | product-a | Resource use, minerals and metals | 0.020023 | 0.020023 | 0 | 匹配 | — |
| m1 | product-a | Water use (AWARE) | 467334.904491 | 467334.904491 | -5.82077e-11 | 匹配 | — |
| m1 | product-a | Land use | 48.346463 | 48.346463 | 2.13163e-14 | 匹配 | — |
| m1 | product-a | Eutrophication, freshwater | 0.002317 | 0.002317 | 4.33681e-19 | 匹配 | — |
| m1 | product-a | Particulate matter | 0.005812 | 0.005812 | 0 | 匹配 | — |
| m1 | product-a | Photochemical ozone formation, human health | 1801.149923 | 1801.149923 | 4.54747e-13 | 匹配 | — |
| m1 | product-a | Acidification | 1588.785041 | 1588.785041 | 0 | 匹配 | — |
| m1 | product-a | Eutrophication, terrestrial | 6975.390442 | 6975.390442 | 0 | 匹配 | — |
| m1 | product-a | Eutrophication, marine | 637.141251 | 637.141251 | -1.13687e-13 | 匹配 | — |
| m1 | product-a | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m1 | product-a | Ionising radiation, human health | 544.40499 | 544.40499 | 0 | 匹配 | — |
| m1 | product-a | Ecotoxicity, freshwater - inorganics | 12284.791915 | 12284.791915 | 0 | 匹配 | — |
| m1 | product-a | Ecotoxicity, freshwater - organics | 329.069065 | 329.069065 | -1.13687e-13 | 匹配 | — |
| m10 | product-a | Human toxicity, cancer - inorganics | 1.69323e-07 | 1.69323e-07 | 0 | 匹配 | — |
| m10 | product-a | Ecotoxicity, freshwater | 36.541947 | 36.541947 | 0 | 匹配 | — |
| m10 | product-a | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Human toxicity, cancer | 1.69323e-07 | 1.69323e-07 | 0 | 匹配 | — |
| m10 | product-a | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Climate change (total) | 80915.318852 | 80915.318852 | -1.45519e-11 | 匹配 | — |
| m10 | product-a | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Human toxicity, non-cancer | 2.07498e-05 | 2.07498e-05 | 0 | 匹配 | — |
| m10 | product-a | Climate change - fossil | 80915.318852 | 80915.318852 | -1.45519e-11 | 匹配 | — |
| m10 | product-a | Human toxicity, non-cancer - organics | 6.64828e-07 | 6.64828e-07 | 0 | 匹配 | — |
| m10 | product-a | Human toxicity, non-cancer - inorganics | 2.0085e-05 | 2.0085e-05 | 3.38813e-21 | 匹配 | — |
| m10 | product-a | Resource use, fossils | 214498.640083 | 214498.640083 | 2.91038e-11 | 匹配 | — |
| m10 | product-a | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Water use (AWARE) | 1057.609189 | 1057.609189 | -2.27374e-13 | 匹配 | — |
| m10 | product-a | Land use | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Particulate matter | 0.000794 | 0.000794 | 0 | 匹配 | — |
| m10 | product-a | Photochemical ozone formation, human health | 51.930882 | 51.930882 | 0 | 匹配 | — |
| m10 | product-a | Acidification | 47.97525 | 47.97525 | -7.10543e-15 | 匹配 | — |
| m10 | product-a | Eutrophication, terrestrial | 201.26128 | 201.26128 | 0 | 匹配 | — |
| m10 | product-a | Eutrophication, marine | 18.378084 | 18.378084 | 0 | 匹配 | — |
| m10 | product-a | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m10 | product-a | Ionising radiation, human health | 35.210967 | 35.210967 | 0 | 匹配 | — |
| m10 | product-a | Ecotoxicity, freshwater - inorganics | 2.712327 | 2.712327 | 4.44089e-16 | 匹配 | — |
| m10 | product-a | Ecotoxicity, freshwater - organics | 33.82962 | 33.82962 | 0 | 匹配 | — |
| m100 | product-h | Human toxicity, cancer - inorganics | 0.002584 | 0.002584 | -8.67362e-19 | 匹配 | — |
| m100 | product-h | Ecotoxicity, freshwater | 55529.215922 | 55529.215922 | 7.27596e-12 | 匹配 | — |
| m100 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m100 | product-h | Human toxicity, cancer | 0.002589 | 0.002589 | -8.67362e-19 | 匹配 | — |
| m100 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m100 | product-h | Climate change (total) | 5.48604e+07 | 5.48604e+07 | 0 | 匹配 | — |
| m100 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m100 | product-h | Human toxicity, non-cancer | 0.308506 | 0.308506 | -5.55112e-17 | 匹配 | — |
| m100 | product-h | Climate change - fossil | 5.48603e+07 | 5.48603e+07 | 0 | 匹配 | — |
| m100 | product-h | Human toxicity, non-cancer - organics | 0.002033 | 0.002033 | -4.33681e-19 | 匹配 | — |
| m100 | product-h | Human toxicity, non-cancer - inorganics | 0.306473 | 0.306473 | -5.55112e-17 | 匹配 | — |
| m100 | product-h | Resource use, fossils | 5.78989e+08 | 5.78989e+08 | 0 | 匹配 | — |
| m100 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m100 | product-h | Water use (AWARE) | 9.40255e+06 | 9.40255e+06 | -3.72529e-09 | 匹配 | — |
| m100 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m100 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m100 | product-h | Particulate matter | 0.794176 | 0.794176 | 0 | 匹配 | — |
| m100 | product-h | Photochemical ozone formation, human health | 29621.485615 | 29621.485615 | 0 | 匹配 | — |
| m100 | product-h | Acidification | 47594.423609 | 47594.423609 | -7.27596e-12 | 匹配 | — |
| m100 | product-h | Eutrophication, terrestrial | 115282.559361 | 115282.559361 | 0 | 匹配 | — |
| m100 | product-h | Eutrophication, marine | 10527.522819 | 10527.522819 | -1.81899e-12 | 匹配 | — |
| m100 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m100 | product-h | Ionising radiation, human health | 536897.350958 | 536897.350958 | 0 | 匹配 | — |
| m100 | product-h | Ecotoxicity, freshwater - inorganics | 41282.551158 | 41282.551158 | 0 | 匹配 | — |
| m100 | product-h | Ecotoxicity, freshwater - organics | 14246.664764 | 14246.664764 | -5.45697e-12 | 匹配 | — |
| m101 | product-h | Human toxicity, cancer - inorganics | 0.002849 | 0.002849 | -8.67362e-19 | 匹配 | — |
| m101 | product-h | Ecotoxicity, freshwater | 60978.983682 | 60978.983682 | 7.27596e-12 | 匹配 | — |
| m101 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m101 | product-h | Human toxicity, cancer | 0.002854 | 0.002854 | -4.33681e-19 | 匹配 | — |
| m101 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m101 | product-h | Climate change (total) | 6.04339e+07 | 6.04339e+07 | 0 | 匹配 | — |
| m101 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m101 | product-h | Human toxicity, non-cancer | 0.340171 | 0.340171 | 5.55112e-17 | 匹配 | — |
| m101 | product-h | Climate change - fossil | 6.04338e+07 | 6.04338e+07 | 0 | 匹配 | — |
| m101 | product-h | Human toxicity, non-cancer - organics | 0.00224 | 0.00224 | -4.33681e-19 | 匹配 | — |
| m101 | product-h | Human toxicity, non-cancer - inorganics | 0.337932 | 0.337932 | 0 | 匹配 | — |
| m101 | product-h | Resource use, fossils | 6.37787e+08 | 6.37787e+08 | 0 | 匹配 | — |
| m101 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m101 | product-h | Water use (AWARE) | 1.02291e+07 | 1.02291e+07 | 1.86265e-09 | 匹配 | — |
| m101 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m101 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m101 | product-h | Particulate matter | 0.873858 | 0.873858 | 0 | 匹配 | — |
| m101 | product-h | Photochemical ozone formation, human health | 32084.56906 | 32084.56906 | 0 | 匹配 | — |
| m101 | product-h | Acidification | 51966.988822 | 51966.988822 | -1.45519e-11 | 匹配 | — |
| m101 | product-h | Eutrophication, terrestrial | 124880.049 | 124880.049 | -1.45519e-11 | 匹配 | — |
| m101 | product-h | Eutrophication, marine | 11403.913305 | 11403.913305 | 0 | 匹配 | — |
| m101 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m101 | product-h | Ionising radiation, human health | 592047.755075 | 592047.755075 | 0 | 匹配 | — |
| m101 | product-h | Ecotoxicity, freshwater - inorganics | 45381.658118 | 45381.658118 | 0 | 匹配 | — |
| m101 | product-h | Ecotoxicity, freshwater - organics | 15597.325564 | 15597.325564 | -3.63798e-12 | 匹配 | — |
| m11 | product-a | Human toxicity, cancer - inorganics | 4.23757e-06 | 4.23757e-06 | 0 | 匹配 | — |
| m11 | product-a | Ecotoxicity, freshwater | 22248.217653 | 22248.217653 | -1.45519e-11 | 匹配 | — |
| m11 | product-a | Climate change - land use and land use change | 0.000674 | 0.000674 | -1.0842e-19 | 匹配 | — |
| m11 | product-a | Human toxicity, cancer | 7.40118e-06 | 7.40118e-06 | 0 | 匹配 | — |
| m11 | product-a | Human toxicity, cancer - organics | 3.1636e-06 | 3.1636e-06 | 0 | 匹配 | — |
| m11 | product-a | Climate change (total) | 8.8883e+06 | 8.8883e+06 | -1.86265e-09 | 匹配 | — |
| m11 | product-a | Climate change - biogenic | 69464.229821 | 69464.229821 | 1.45519e-11 | 匹配 | — |
| m11 | product-a | Human toxicity, non-cancer | 0.001241 | 0.001241 | 8.67362e-19 | 匹配 | — |
| m11 | product-a | Climate change - fossil | 8.81884e+06 | 8.81884e+06 | -1.86265e-09 | 匹配 | — |
| m11 | product-a | Human toxicity, non-cancer - organics | 0.000774 | 0.000774 | 3.25261e-19 | 匹配 | — |
| m11 | product-a | Human toxicity, non-cancer - inorganics | 0.000468 | 0.000468 | -1.0842e-19 | 匹配 | — |
| m11 | product-a | Resource use, fossils | 1.40656e+08 | 1.40656e+08 | 2.98023e-08 | 匹配 | — |
| m11 | product-a | Resource use, minerals and metals | 0.028093 | 0.028093 | -6.93889e-18 | 匹配 | — |
| m11 | product-a | Water use (AWARE) | 1.92015e+06 | 1.92015e+06 | -4.65661e-10 | 匹配 | — |
| m11 | product-a | Land use | 80.594632 | 80.594632 | 0 | 匹配 | — |
| m11 | product-a | Eutrophication, freshwater | 0.003972 | 0.003972 | 0 | 匹配 | — |
| m11 | product-a | Particulate matter | 0.154957 | 0.154957 | 0 | 匹配 | — |
| m11 | product-a | Photochemical ozone formation, human health | 10636.725592 | 10636.725592 | -1.81899e-12 | 匹配 | — |
| m11 | product-a | Acidification | 13279.155026 | 13279.155026 | 0 | 匹配 | — |
| m11 | product-a | Eutrophication, terrestrial | 40751.510704 | 40751.510704 | 0 | 匹配 | — |
| m11 | product-a | Eutrophication, marine | 3721.506614 | 3721.506614 | -4.54747e-13 | 匹配 | — |
| m11 | product-a | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m11 | product-a | Ionising radiation, human health | 824616.879903 | 824616.879903 | 1.16415e-10 | 匹配 | — |
| m11 | product-a | Ecotoxicity, freshwater - inorganics | 13825.702768 | 13825.702768 | 0 | 匹配 | — |
| m11 | product-a | Ecotoxicity, freshwater - organics | 8422.514885 | 8422.514885 | 3.63798e-12 | 匹配 | — |
| m12 | product-b | Human toxicity, cancer - inorganics | 2.76467e-06 | 2.76467e-06 | 0 | 匹配 | — |
| m12 | product-b | Ecotoxicity, freshwater | 2503.435437 | 2503.435437 | -4.09273e-12 | 匹配 | — |
| m12 | product-b | Climate change - land use and land use change | 0.000286 | 0.000286 | 0 | 匹配 | — |
| m12 | product-b | Human toxicity, cancer | 4.11808e-06 | 4.11808e-06 | -1.69407e-21 | 匹配 | — |
| m12 | product-b | Human toxicity, cancer - organics | 1.3534e-06 | 1.3534e-06 | -6.35275e-22 | 匹配 | — |
| m12 | product-b | Climate change (total) | 166940.917073 | 166940.917073 | -5.82077e-11 | 匹配 | — |
| m12 | product-b | Climate change - biogenic | 32.931732 | 32.931732 | -7.10543e-15 | 匹配 | — |
| m12 | product-b | Human toxicity, non-cancer | 0.000296 | 0.000296 | 0 | 匹配 | — |
| m12 | product-b | Climate change - fossil | 166907.985055 | 166907.985055 | -5.82077e-11 | 匹配 | — |
| m12 | product-b | Human toxicity, non-cancer - organics | 7.01e-06 | 7.01e-06 | 8.47033e-22 | 匹配 | — |
| m12 | product-b | Human toxicity, non-cancer - inorganics | 0.000289 | 0.000289 | -5.42101e-20 | 匹配 | — |
| m12 | product-b | Resource use, fossils | 1.89649e+06 | 1.89649e+06 | 0 | 匹配 | — |
| m12 | product-b | Resource use, minerals and metals | 0.016948 | 0.016948 | -3.46945e-18 | 匹配 | — |
| m12 | product-b | Water use (AWARE) | 338116.951681 | 338116.951681 | -5.82077e-11 | 匹配 | — |
| m12 | product-b | Land use | 34.974499 | 34.974499 | 0 | 匹配 | — |
| m12 | product-b | Eutrophication, freshwater | 0.001688 | 0.001688 | -2.1684e-19 | 匹配 | — |
| m12 | product-b | Particulate matter | 0.004511 | 0.004511 | 8.67362e-19 | 匹配 | — |
| m12 | product-b | Photochemical ozone formation, human health | 1319.146886 | 1319.146886 | 6.82121e-13 | 匹配 | — |
| m12 | product-b | Acidification | 1193.433733 | 1193.433733 | 0 | 匹配 | — |
| m12 | product-b | Eutrophication, terrestrial | 5108.048616 | 5108.048616 | 0 | 匹配 | — |
| m12 | product-b | Eutrophication, marine | 466.574672 | 466.574672 | 1.13687e-13 | 匹配 | — |
| m12 | product-b | Ozone depletion | 0.002116 | 0.002116 | 0 | 匹配 | — |
| m12 | product-b | Ionising radiation, human health | 401.526498 | 401.526498 | 0 | 匹配 | — |
| m12 | product-b | Ecotoxicity, freshwater - inorganics | 2261.974018 | 2261.974018 | -1.36424e-12 | 匹配 | — |
| m12 | product-b | Ecotoxicity, freshwater - organics | 241.461419 | 241.461419 | 0 | 匹配 | — |
| m13 | product-b | Human toxicity, cancer - inorganics | 2.81911e-06 | 2.81911e-06 | 0 | 匹配 | — |
| m13 | product-b | Ecotoxicity, freshwater | 2507.184495 | 2507.184495 | 4.54747e-13 | 匹配 | — |
| m13 | product-b | Climate change - land use and land use change | 0.000286 | 0.000286 | 5.42101e-20 | 匹配 | — |
| m13 | product-b | Human toxicity, cancer | 4.17296e-06 | 4.17296e-06 | -8.47033e-22 | 匹配 | — |
| m13 | product-b | Human toxicity, cancer - organics | 1.35385e-06 | 1.35385e-06 | -4.23516e-22 | 匹配 | — |
| m13 | product-b | Climate change (total) | 168865.861792 | 168865.861792 | -5.82077e-11 | 匹配 | — |
| m13 | product-b | Climate change - biogenic | 32.934695 | 32.934695 | -7.10543e-15 | 匹配 | — |
| m13 | product-b | Human toxicity, non-cancer | 0.000303 | 0.000303 | 5.42101e-20 | 匹配 | — |
| m13 | product-b | Climate change - fossil | 168832.926812 | 168832.926812 | -5.82077e-11 | 匹配 | — |
| m13 | product-b | Human toxicity, non-cancer - organics | 7.0559e-06 | 7.0559e-06 | -8.47033e-22 | 匹配 | — |
| m13 | product-b | Human toxicity, non-cancer - inorganics | 0.000296 | 0.000296 | 5.42101e-20 | 匹配 | — |
| m13 | product-b | Resource use, fossils | 1.92331e+06 | 1.92331e+06 | 2.32831e-10 | 匹配 | — |
| m13 | product-b | Resource use, minerals and metals | 0.017069 | 0.017069 | 0 | 匹配 | — |
| m13 | product-b | Water use (AWARE) | 338371.15624 | 338371.15624 | -5.82077e-11 | 匹配 | — |
| m13 | product-b | Land use | 35.671907 | 35.671907 | 7.10543e-15 | 匹配 | — |
| m13 | product-b | Eutrophication, freshwater | 0.001688 | 0.001688 | 0 | 匹配 | — |
| m13 | product-b | Particulate matter | 0.00453 | 0.00453 | 1.73472e-18 | 匹配 | — |
| m13 | product-b | Photochemical ozone formation, human health | 1320.291435 | 1320.291435 | 4.54747e-13 | 匹配 | — |
| m13 | product-b | Acidification | 1194.915541 | 1194.915541 | 4.54747e-13 | 匹配 | — |
| m13 | product-b | Eutrophication, terrestrial | 5112.691931 | 5112.691931 | -9.09495e-13 | 匹配 | — |
| m13 | product-b | Eutrophication, marine | 466.998705 | 466.998705 | 5.68434e-14 | 匹配 | — |
| m13 | product-b | Ozone depletion | 0.002855 | 0.002855 | 0 | 匹配 | — |
| m13 | product-b | Ionising radiation, human health | 425.103317 | 425.103317 | 0 | 匹配 | — |
| m13 | product-b | Ecotoxicity, freshwater - inorganics | 2264.820446 | 2264.820446 | 4.54747e-13 | 匹配 | — |
| m13 | product-b | Ecotoxicity, freshwater - organics | 242.364049 | 242.364049 | 5.68434e-14 | 匹配 | — |
| m14 | product-b | Human toxicity, cancer - inorganics | 2.76311e-06 | 2.76311e-06 | 0 | 匹配 | — |
| m14 | product-b | Ecotoxicity, freshwater | 2490.11533 | 2490.11533 | -4.54747e-13 | 匹配 | — |
| m14 | product-b | Climate change - land use and land use change | 0.000278 | 0.000278 | 0 | 匹配 | — |
| m14 | product-b | Human toxicity, cancer | 4.07879e-06 | 4.07879e-06 | 0 | 匹配 | — |
| m14 | product-b | Human toxicity, cancer - organics | 1.31568e-06 | 1.31568e-06 | -4.23516e-22 | 匹配 | — |
| m14 | product-b | Climate change (total) | 164341.233266 | 164341.233266 | -2.91038e-11 | 匹配 | — |
| m14 | product-b | Climate change - biogenic | 32.019115 | 32.019115 | -1.42109e-14 | 匹配 | — |
| m14 | product-b | Human toxicity, non-cancer | 0.000296 | 0.000296 | 0 | 匹配 | — |
| m14 | product-b | Climate change - fossil | 164309.213873 | 164309.213873 | -2.91038e-11 | 匹配 | — |
| m14 | product-b | Human toxicity, non-cancer - organics | 6.89916e-06 | 6.89916e-06 | 2.5411e-21 | 匹配 | — |
| m14 | product-b | Human toxicity, non-cancer - inorganics | 0.000289 | 0.000289 | 0 | 匹配 | — |
| m14 | product-b | Resource use, fossils | 1.89608e+06 | 1.89608e+06 | 0 | 匹配 | — |
| m14 | product-b | Resource use, minerals and metals | 0.016722 | 0.016722 | 0 | 匹配 | — |
| m14 | product-b | Water use (AWARE) | 327373.458316 | 327373.458316 | 0 | 匹配 | — |
| m14 | product-b | Land use | 34.068874 | 34.068874 | 0 | 匹配 | — |
| m14 | product-b | Eutrophication, freshwater | 0.001641 | 0.001641 | -4.33681e-19 | 匹配 | — |
| m14 | product-b | Particulate matter | 0.00445 | 0.00445 | 0 | 匹配 | — |
| m14 | product-b | Photochemical ozone formation, human health | 1281.737035 | 1281.737035 | -2.27374e-13 | 匹配 | — |
| m14 | product-b | Acidification | 1165.766794 | 1165.766794 | 2.27374e-13 | 匹配 | — |
| m14 | product-b | Eutrophication, terrestrial | 4961.904675 | 4961.904675 | 9.09495e-13 | 匹配 | — |
| m14 | product-b | Eutrophication, marine | 453.225682 | 453.225682 | 1.13687e-13 | 匹配 | — |
| m14 | product-b | Ozone depletion | 0.002116 | 0.002116 | 0 | 匹配 | — |
| m14 | product-b | Ionising radiation, human health | 401.526498 | 401.526498 | 0 | 匹配 | — |
| m14 | product-b | Ecotoxicity, freshwater - inorganics | 2251.725944 | 2251.725944 | 0 | 匹配 | — |
| m14 | product-b | Ecotoxicity, freshwater - organics | 238.389387 | 238.389387 | -2.84217e-14 | 匹配 | — |
| m15 | product-b | Human toxicity, cancer - inorganics | 3.33106e-08 | 3.33106e-08 | 0 | 匹配 | — |
| m15 | product-b | Ecotoxicity, freshwater | 176.824867 | 176.824867 | -2.84217e-14 | 匹配 | — |
| m15 | product-b | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Human toxicity, cancer | 3.33106e-08 | 3.33106e-08 | 0 | 匹配 | — |
| m15 | product-b | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Climate change (total) | 20062.185493 | 20062.185493 | 0 | 匹配 | — |
| m15 | product-b | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Human toxicity, non-cancer | 5.69902e-06 | 5.69902e-06 | -8.47033e-22 | 匹配 | — |
| m15 | product-b | Climate change - fossil | 20062.185493 | 20062.185493 | 0 | 匹配 | — |
| m15 | product-b | Human toxicity, non-cancer - organics | 1.74773e-06 | 1.74773e-06 | -2.11758e-22 | 匹配 | — |
| m15 | product-b | Human toxicity, non-cancer - inorganics | 3.95128e-06 | 3.95128e-06 | 8.47033e-22 | 匹配 | — |
| m15 | product-b | Resource use, fossils | 263270.209036 | 263270.209036 | -5.82077e-11 | 匹配 | — |
| m15 | product-b | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Water use (AWARE) | 250.565255 | 250.565255 | -1.13687e-13 | 匹配 | — |
| m15 | product-b | Land use | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Particulate matter | 0.002956 | 0.002956 | -4.33681e-19 | 匹配 | — |
| m15 | product-b | Photochemical ozone formation, human health | 407.858964 | 407.858964 | 0 | 匹配 | — |
| m15 | product-b | Acidification | 352.86864 | 352.86864 | 5.68434e-14 | 匹配 | — |
| m15 | product-b | Eutrophication, terrestrial | 1630.283948 | 1630.283948 | 0 | 匹配 | — |
| m15 | product-b | Eutrophication, marine | 148.868652 | 148.868652 | 0 | 匹配 | — |
| m15 | product-b | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m15 | product-b | Ionising radiation, human health | 6.926993 | 6.926993 | 1.77636e-15 | 匹配 | — |
| m15 | product-b | Ecotoxicity, freshwater - inorganics | 0.854508 | 0.854508 | -1.11022e-16 | 匹配 | — |
| m15 | product-b | Ecotoxicity, freshwater - organics | 175.970359 | 175.970359 | 0 | 匹配 | — |
| m16 | product-b | Human toxicity, cancer - inorganics | 2.20171e-09 | 2.20171e-09 | -8.27181e-25 | 匹配 | — |
| m16 | product-b | Ecotoxicity, freshwater | 3.444283 | 3.444283 | -1.77636e-15 | 匹配 | — |
| m16 | product-b | Climate change - land use and land use change | 6.12135e-09 | 6.12135e-09 | 0 | 匹配 | — |
| m16 | product-b | Human toxicity, cancer | 2.23003e-09 | 2.23003e-09 | -8.27181e-25 | 匹配 | — |
| m16 | product-b | Human toxicity, cancer - organics | 2.83263e-11 | 2.83263e-11 | 0 | 匹配 | — |
| m16 | product-b | Climate change (total) | 715.984757 | 715.984757 | 0 | 匹配 | — |
| m16 | product-b | Climate change - biogenic | 0.927817 | 0.927817 | 2.22045e-16 | 匹配 | — |
| m16 | product-b | Human toxicity, non-cancer | 3.04797e-07 | 3.04797e-07 | -1.05879e-22 | 匹配 | — |
| m16 | product-b | Climate change - fossil | 715.05694 | 715.05694 | 0 | 匹配 | — |
| m16 | product-b | Human toxicity, non-cancer - organics | 4.36828e-08 | 4.36828e-08 | -6.61744e-24 | 匹配 | — |
| m16 | product-b | Human toxicity, non-cancer - inorganics | 2.61114e-07 | 2.61114e-07 | -5.29396e-23 | 匹配 | — |
| m16 | product-b | Resource use, fossils | 7999.500315 | 7999.500315 | 9.09495e-13 | 匹配 | — |
| m16 | product-b | Resource use, minerals and metals | 1.75126e-07 | 1.75126e-07 | 0 | 匹配 | — |
| m16 | product-b | Water use (AWARE) | 33.538698 | 33.538698 | 7.10543e-15 | 匹配 | — |
| m16 | product-b | Land use | 0.0007 | 0.0007 | -2.1684e-19 | 匹配 | — |
| m16 | product-b | Eutrophication, freshwater | 3.5913e-08 | 3.5913e-08 | 0 | 匹配 | — |
| m16 | product-b | Particulate matter | 0.00023 | 0.00023 | 2.71051e-20 | 匹配 | — |
| m16 | product-b | Photochemical ozone formation, human health | 7.280084 | 7.280084 | 8.88178e-16 | 匹配 | — |
| m16 | product-b | Acidification | 6.070842 | 6.070842 | -1.77636e-15 | 匹配 | — |
| m16 | product-b | Eutrophication, terrestrial | 29.044048 | 29.044048 | 3.55271e-15 | 匹配 | — |
| m16 | product-b | Eutrophication, marine | 2.652147 | 2.652147 | -4.44089e-16 | 匹配 | — |
| m16 | product-b | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m16 | product-b | Ionising radiation, human health | 31.697888 | 31.697888 | 0 | 匹配 | — |
| m16 | product-b | Ecotoxicity, freshwater - inorganics | 0.201869 | 0.201869 | 0 | 匹配 | — |
| m16 | product-b | Ecotoxicity, freshwater - organics | 3.242414 | 3.242414 | -4.44089e-16 | 匹配 | — |
| m17 | product-b | Human toxicity, cancer - inorganics | 3.68903e-07 | 3.68903e-07 | -5.29396e-23 | 匹配 | — |
| m17 | product-b | Ecotoxicity, freshwater | 6238.955548 | 6238.955548 | -1.81899e-12 | 匹配 | — |
| m17 | product-b | Climate change - land use and land use change | 0.000188 | 0.000188 | 0 | 匹配 | — |
| m17 | product-b | Human toxicity, cancer | 1.23858e-06 | 1.23858e-06 | 0 | 匹配 | — |
| m17 | product-b | Human toxicity, cancer - organics | 8.69678e-07 | 8.69678e-07 | 0 | 匹配 | — |
| m17 | product-b | Climate change (total) | 5.69894e+06 | 5.69894e+06 | -2.79397e-09 | 匹配 | — |
| m17 | product-b | Climate change - biogenic | 46239.425967 | 46239.425967 | 0 | 匹配 | — |
| m17 | product-b | Human toxicity, non-cancer | 0.000553 | 0.000553 | 2.1684e-19 | 匹配 | — |
| m17 | product-b | Climate change - fossil | 5.6527e+06 | 5.6527e+06 | -1.86265e-09 | 匹配 | — |
| m17 | product-b | Human toxicity, non-cancer - organics | 0.000507 | 0.000507 | 1.0842e-19 | 匹配 | — |
| m17 | product-b | Human toxicity, non-cancer - inorganics | 4.62532e-05 | 4.62532e-05 | -6.77626e-21 | 匹配 | — |
| m17 | product-b | Resource use, fossils | 9.16485e+07 | 9.16485e+07 | -1.49012e-08 | 匹配 | — |
| m17 | product-b | Resource use, minerals and metals | 0.005379 | 0.005379 | -8.67362e-19 | 匹配 | — |
| m17 | product-b | Water use (AWARE) | 966788.541273 | 966788.541273 | 2.32831e-10 | 匹配 | — |
| m17 | product-b | Land use | 21.496396 | 21.496396 | 3.55271e-15 | 匹配 | — |
| m17 | product-b | Eutrophication, freshwater | 0.001103 | 0.001103 | 2.1684e-19 | 匹配 | — |
| m17 | product-b | Particulate matter | 0.09609 | 0.09609 | -1.38778e-17 | 匹配 | — |
| m17 | product-b | Photochemical ozone formation, human health | 5495.869233 | 5495.869233 | 0 | 匹配 | — |
| m17 | product-b | Acidification | 7448.168239 | 7448.168239 | 0 | 匹配 | — |
| m17 | product-b | Eutrophication, terrestrial | 20945.661604 | 20945.661604 | 0 | 匹配 | — |
| m17 | product-b | Eutrophication, marine | 1912.71974 | 1912.71974 | -2.27374e-13 | 匹配 | — |
| m17 | product-b | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m17 | product-b | Ionising radiation, human health | 548859.723647 | 548859.723647 | -1.16415e-10 | 匹配 | — |
| m17 | product-b | Ecotoxicity, freshwater - inorganics | 1023.757798 | 1023.757798 | 1.13687e-13 | 匹配 | — |
| m17 | product-b | Ecotoxicity, freshwater - organics | 5215.19775 | 5215.19775 | -1.81899e-12 | 匹配 | — |
| m18 | product-b | Human toxicity, cancer - inorganics | 1.24704e-07 | 1.24704e-07 | -2.64698e-23 | 匹配 | — |
| m18 | product-b | Ecotoxicity, freshwater | 27.327429 | 27.327429 | 7.10543e-15 | 匹配 | — |
| m18 | product-b | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Human toxicity, cancer | 1.24704e-07 | 1.24704e-07 | -2.64698e-23 | 匹配 | — |
| m18 | product-b | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Climate change (total) | 60404.565772 | 60404.565772 | 0 | 匹配 | — |
| m18 | product-b | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Human toxicity, non-cancer | 1.52869e-05 | 1.52869e-05 | 0 | 匹配 | — |
| m18 | product-b | Climate change - fossil | 60404.565772 | 60404.565772 | 0 | 匹配 | — |
| m18 | product-b | Human toxicity, non-cancer - organics | 4.94612e-07 | 4.94612e-07 | 0 | 匹配 | — |
| m18 | product-b | Human toxicity, non-cancer - inorganics | 1.47923e-05 | 1.47923e-05 | 0 | 匹配 | — |
| m18 | product-b | Resource use, fossils | 158355.442095 | 158355.442095 | 0 | 匹配 | — |
| m18 | product-b | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Water use (AWARE) | 785.726925 | 785.726925 | -1.13687e-13 | 匹配 | — |
| m18 | product-b | Land use | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Particulate matter | 0.000601 | 0.000601 | 1.0842e-19 | 匹配 | — |
| m18 | product-b | Photochemical ozone formation, human health | 39.234131 | 39.234131 | 0 | 匹配 | — |
| m18 | product-b | Acidification | 36.14095 | 36.14095 | 0 | 匹配 | — |
| m18 | product-b | Eutrophication, terrestrial | 152.178836 | 152.178836 | 2.84217e-14 | 匹配 | — |
| m18 | product-b | Eutrophication, marine | 13.896143 | 13.896143 | -1.77636e-15 | 匹配 | — |
| m18 | product-b | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m18 | product-b | Ionising radiation, human health | 25.932346 | 25.932346 | 3.55271e-15 | 匹配 | — |
| m18 | product-b | Ecotoxicity, freshwater - inorganics | 2.000369 | 2.000369 | 4.44089e-16 | 匹配 | — |
| m18 | product-b | Ecotoxicity, freshwater - organics | 25.32706 | 25.32706 | 0 | 匹配 | — |
| m19 | product-b | Human toxicity, cancer - inorganics | 3.29379e-06 | 3.29379e-06 | 0 | 匹配 | — |
| m19 | product-b | Ecotoxicity, freshwater | 8949.987564 | 8949.987564 | 0 | 匹配 | — |
| m19 | product-b | Climate change - land use and land use change | 0.000474 | 0.000474 | 0 | 匹配 | — |
| m19 | product-b | Human toxicity, cancer | 5.51691e-06 | 5.51691e-06 | 0 | 匹配 | — |
| m19 | product-b | Human toxicity, cancer - organics | 2.22311e-06 | 2.22311e-06 | 4.23516e-22 | 匹配 | — |
| m19 | product-b | Climate change (total) | 5.94706e+06 | 5.94706e+06 | 9.31323e-10 | 匹配 | — |
| m19 | product-b | Climate change - biogenic | 46273.285517 | 46273.285517 | 7.27596e-12 | 匹配 | — |
| m19 | product-b | Human toxicity, non-cancer | 0.000871 | 0.000871 | 0 | 匹配 | — |
| m19 | product-b | Climate change - fossil | 5.90079e+06 | 5.90079e+06 | 0 | 匹配 | — |
| m19 | product-b | Human toxicity, non-cancer - organics | 0.000516 | 0.000516 | 0 | 匹配 | — |
| m19 | product-b | Human toxicity, non-cancer - inorganics | 0.000354 | 0.000354 | 0 | 匹配 | — |
| m19 | product-b | Resource use, fossils | 9.39746e+07 | 9.39746e+07 | -1.49012e-08 | 匹配 | — |
| m19 | product-b | Resource use, minerals and metals | 0.022328 | 0.022328 | 3.46945e-18 | 匹配 | — |
| m19 | product-b | Water use (AWARE) | 1.30598e+06 | 1.30598e+06 | 0 | 匹配 | — |
| m19 | product-b | Land use | 56.471595 | 56.471595 | 7.10543e-15 | 匹配 | — |
| m19 | product-b | Eutrophication, freshwater | 0.002791 | 0.002791 | 8.67362e-19 | 匹配 | — |
| m19 | product-b | Particulate matter | 0.104388 | 0.104388 | -2.77556e-17 | 匹配 | — |
| m19 | product-b | Photochemical ozone formation, human health | 7269.389299 | 7269.389299 | 1.81899e-12 | 匹配 | — |
| m19 | product-b | Acidification | 9036.682403 | 9036.682403 | -1.81899e-12 | 匹配 | — |
| m19 | product-b | Eutrophication, terrestrial | 27865.217052 | 27865.217052 | -3.63798e-12 | 匹配 | — |
| m19 | product-b | Eutrophication, marine | 2544.711353 | 2544.711353 | 0 | 匹配 | — |
| m19 | product-b | Ozone depletion | 0.002116 | 0.002116 | 0 | 匹配 | — |
| m19 | product-b | Ionising radiation, human health | 549325.807372 | 549325.807372 | 0 | 匹配 | — |
| m19 | product-b | Ecotoxicity, freshwater - inorganics | 3288.788562 | 3288.788562 | 0 | 匹配 | — |
| m19 | product-b | Ecotoxicity, freshwater - organics | 5661.199002 | 5661.199002 | -3.63798e-12 | 匹配 | — |
| m2 | product-a | Human toxicity, cancer - inorganics | 3.50167e-06 | 3.50167e-06 | -4.23516e-22 | 匹配 | — |
| m2 | product-a | Ecotoxicity, freshwater | 12616.12975 | 12616.12975 | 0 | 匹配 | — |
| m2 | product-a | Climate change - land use and land use change | 0.000392 | 0.000392 | 5.42101e-20 | 匹配 | — |
| m2 | product-a | Human toxicity, cancer | 5.36087e-06 | 5.36087e-06 | -8.47033e-22 | 匹配 | — |
| m2 | product-a | Human toxicity, cancer - organics | 1.8592e-06 | 1.8592e-06 | 2.11758e-22 | 匹配 | — |
| m2 | product-a | Climate change (total) | 226191.255675 | 226191.255675 | 2.91038e-11 | 匹配 | — |
| m2 | product-a | Climate change - biogenic | 45.215883 | 45.215883 | -7.10543e-15 | 匹配 | — |
| m2 | product-a | Human toxicity, non-cancer | 0.000386 | 0.000386 | -1.6263e-19 | 匹配 | — |
| m2 | product-a | Climate change - fossil | 226146.0394 | 226146.0394 | 5.82077e-11 | 匹配 | — |
| m2 | product-a | Human toxicity, non-cancer - organics | 9.57851e-06 | 9.57851e-06 | 1.69407e-21 | 匹配 | — |
| m2 | product-a | Human toxicity, non-cancer - inorganics | 0.000377 | 0.000377 | -5.42101e-20 | 匹配 | — |
| m2 | product-a | Resource use, fossils | 2.51982e+06 | 2.51982e+06 | 0 | 匹配 | — |
| m2 | product-a | Resource use, minerals and metals | 0.020097 | 0.020097 | 0 | 匹配 | — |
| m2 | product-a | Water use (AWARE) | 467488.738264 | 467488.738264 | 0 | 匹配 | — |
| m2 | product-a | Land use | 48.768505 | 48.768505 | 2.13163e-14 | 匹配 | — |
| m2 | product-a | Eutrophication, freshwater | 0.002318 | 0.002318 | 4.33681e-19 | 匹配 | — |
| m2 | product-a | Particulate matter | 0.005823 | 0.005823 | -8.67362e-19 | 匹配 | — |
| m2 | product-a | Photochemical ozone formation, human health | 1801.843355 | 1801.843355 | 2.27374e-13 | 匹配 | — |
| m2 | product-a | Acidification | 1589.682491 | 1589.682491 | 0 | 匹配 | — |
| m2 | product-a | Eutrophication, terrestrial | 6978.203745 | 6978.203745 | 0 | 匹配 | — |
| m2 | product-a | Eutrophication, marine | 637.398165 | 637.398165 | -1.13687e-13 | 匹配 | — |
| m2 | product-a | Ozone depletion | 0.003833 | 0.003833 | 0 | 匹配 | — |
| m2 | product-a | Ionising radiation, human health | 558.67268 | 558.67268 | 1.13687e-13 | 匹配 | — |
| m2 | product-a | Ecotoxicity, freshwater - inorganics | 12286.514452 | 12286.514452 | -5.45697e-12 | 匹配 | — |
| m2 | product-a | Ecotoxicity, freshwater - organics | 329.615298 | 329.615298 | -5.68434e-14 | 匹配 | — |
| m20 | product-c | Human toxicity, cancer - inorganics | 2.61661e-06 | 2.61661e-06 | -8.47033e-22 | 匹配 | — |
| m20 | product-c | Ecotoxicity, freshwater | 633.516881 | 633.516881 | 1.13687e-13 | 匹配 | — |
| m20 | product-c | Climate change - land use and land use change | 0.000293 | 0.000293 | 5.42101e-20 | 匹配 | — |
| m20 | product-c | Human toxicity, cancer | 4.0009e-06 | 4.0009e-06 | -8.47033e-22 | 匹配 | — |
| m20 | product-c | Human toxicity, cancer - organics | 1.3843e-06 | 1.3843e-06 | 0 | 匹配 | — |
| m20 | product-c | Climate change (total) | 163533.905283 | 163533.905283 | -5.82077e-11 | 匹配 | — |
| m20 | product-c | Climate change - biogenic | 33.733833 | 33.733833 | 7.10543e-15 | 匹配 | — |
| m20 | product-c | Human toxicity, non-cancer | 0.000278 | 0.000278 | 0 | 匹配 | — |
| m20 | product-c | Climate change - fossil | 163500.171157 | 163500.171157 | -2.91038e-11 | 匹配 | — |
| m20 | product-c | Human toxicity, non-cancer - organics | 6.75958e-06 | 6.75958e-06 | 2.5411e-21 | 匹配 | — |
| m20 | product-c | Human toxicity, non-cancer - inorganics | 0.000271 | 0.000271 | -5.42101e-20 | 匹配 | — |
| m20 | product-c | Resource use, fossils | 1.76012e+06 | 1.76012e+06 | 0 | 匹配 | — |
| m20 | product-c | Resource use, minerals and metals | 0.016625 | 0.016625 | 0 | 匹配 | — |
| m20 | product-c | Water use (AWARE) | 336849.660051 | 336849.660051 | 0 | 匹配 | — |
| m20 | product-c | Land use | 33.77336 | 33.77336 | 7.10543e-15 | 匹配 | — |
| m20 | product-c | Eutrophication, freshwater | 0.001728 | 0.001728 | -2.1684e-19 | 匹配 | — |
| m20 | product-c | Particulate matter | 0.004105 | 0.004105 | -8.67362e-19 | 匹配 | — |
| m20 | product-c | Photochemical ozone formation, human health | 1288.699603 | 1288.699603 | -2.27374e-13 | 匹配 | — |
| m20 | product-c | Acidification | 1144.168918 | 1144.168918 | 0 | 匹配 | — |
| m20 | product-c | Eutrophication, terrestrial | 4994.402244 | 4994.402244 | -9.09495e-13 | 匹配 | — |
| m20 | product-c | Eutrophication, marine | 456.19964 | 456.19964 | 5.68434e-14 | 匹配 | — |
| m20 | product-c | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m20 | product-c | Ionising radiation, human health | 387.400772 | 387.400772 | 0 | 匹配 | — |
| m20 | product-c | Ecotoxicity, freshwater - inorganics | 404.471049 | 404.471049 | 1.7053e-13 | 匹配 | — |
| m20 | product-c | Ecotoxicity, freshwater - organics | 229.045833 | 229.045833 | -2.84217e-14 | 匹配 | — |
| m21 | product-c | Human toxicity, cancer - inorganics | 2.71235e-06 | 2.71235e-06 | -4.23516e-22 | 匹配 | — |
| m21 | product-c | Ecotoxicity, freshwater | 647.389953 | 647.389953 | 1.13687e-13 | 匹配 | — |
| m21 | product-c | Climate change - land use and land use change | 0.000293 | 0.000293 | 0 | 匹配 | — |
| m21 | product-c | Human toxicity, cancer | 4.09867e-06 | 4.09867e-06 | 0 | 匹配 | — |
| m21 | product-c | Human toxicity, cancer - organics | 1.38633e-06 | 1.38633e-06 | 2.11758e-22 | 匹配 | — |
| m21 | product-c | Climate change (total) | 165393.016508 | 165393.016508 | 0 | 匹配 | — |
| m21 | product-c | Climate change - biogenic | 33.747415 | 33.747415 | 7.10543e-15 | 匹配 | — |
| m21 | product-c | Human toxicity, non-cancer | 0.000289 | 0.000289 | -5.42101e-20 | 匹配 | — |
| m21 | product-c | Climate change - fossil | 165359.268801 | 165359.268801 | 2.91038e-11 | 匹配 | — |
| m21 | product-c | Human toxicity, non-cancer - organics | 6.83921e-06 | 6.83921e-06 | 0 | 匹配 | — |
| m21 | product-c | Human toxicity, non-cancer - inorganics | 0.000282 | 0.000282 | 0 | 匹配 | — |
| m21 | product-c | Resource use, fossils | 1.78437e+06 | 1.78437e+06 | 0 | 匹配 | — |
| m21 | product-c | Resource use, minerals and metals | 0.017179 | 0.017179 | 0 | 匹配 | — |
| m21 | product-c | Water use (AWARE) | 337354.040057 | 337354.040057 | -5.82077e-11 | 匹配 | — |
| m21 | product-c | Land use | 36.970646 | 36.970646 | 0 | 匹配 | — |
| m21 | product-c | Eutrophication, freshwater | 0.001729 | 0.001729 | 0 | 匹配 | — |
| m21 | product-c | Particulate matter | 0.004133 | 0.004133 | 0 | 匹配 | — |
| m21 | product-c | Photochemical ozone formation, human health | 1288.030485 | 1288.030485 | 2.27374e-13 | 匹配 | — |
| m21 | product-c | Acidification | 1144.648578 | 1144.648578 | 0 | 匹配 | — |
| m21 | product-c | Eutrophication, terrestrial | 4991.18439 | 4991.18439 | 0 | 匹配 | — |
| m21 | product-c | Eutrophication, marine | 455.905946 | 455.905946 | -1.13687e-13 | 匹配 | — |
| m21 | product-c | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m21 | product-c | Ionising radiation, human health | 428.957565 | 428.957565 | 0 | 匹配 | — |
| m21 | product-c | Ecotoxicity, freshwater - inorganics | 415.141824 | 415.141824 | 2.84217e-13 | 匹配 | — |
| m21 | product-c | Ecotoxicity, freshwater - organics | 232.248129 | 232.248129 | -5.68434e-14 | 匹配 | — |
| m22 | product-c | Human toxicity, cancer - inorganics | 2.46279e-06 | 2.46279e-06 | -4.23516e-22 | 匹配 | — |
| m22 | product-c | Ecotoxicity, freshwater | 630.202052 | 630.202052 | 0 | 匹配 | — |
| m22 | product-c | Climate change - land use and land use change | 0.000293 | 0.000293 | 5.42101e-20 | 匹配 | — |
| m22 | product-c | Human toxicity, cancer | 3.84708e-06 | 3.84708e-06 | -8.47033e-22 | 匹配 | — |
| m22 | product-c | Human toxicity, cancer - organics | 1.3843e-06 | 1.3843e-06 | 0 | 匹配 | — |
| m22 | product-c | Climate change (total) | 156565.482492 | 156565.482492 | -5.82077e-11 | 匹配 | — |
| m22 | product-c | Climate change - biogenic | 33.733833 | 33.733833 | 7.10543e-15 | 匹配 | — |
| m22 | product-c | Human toxicity, non-cancer | 0.000259 | 0.000259 | 0 | 匹配 | — |
| m22 | product-c | Climate change - fossil | 156531.748366 | 156531.748366 | -2.91038e-11 | 匹配 | — |
| m22 | product-c | Human toxicity, non-cancer - organics | 6.62857e-06 | 6.62857e-06 | 2.5411e-21 | 匹配 | — |
| m22 | product-c | Human toxicity, non-cancer - inorganics | 0.000253 | 0.000253 | -1.0842e-19 | 匹配 | — |
| m22 | product-c | Resource use, fossils | 1.66142e+06 | 1.66142e+06 | 0 | 匹配 | — |
| m22 | product-c | Resource use, minerals and metals | 0.016625 | 0.016625 | 0 | 匹配 | — |
| m22 | product-c | Water use (AWARE) | 336188.632684 | 336188.632684 | 0 | 匹配 | — |
| m22 | product-c | Land use | 33.77336 | 33.77336 | 7.10543e-15 | 匹配 | — |
| m22 | product-c | Eutrophication, freshwater | 0.001728 | 0.001728 | -2.1684e-19 | 匹配 | — |
| m22 | product-c | Particulate matter | 0.00405 | 0.00405 | -8.67362e-19 | 匹配 | — |
| m22 | product-c | Photochemical ozone formation, human health | 1284.131099 | 1284.131099 | -2.27374e-13 | 匹配 | — |
| m22 | product-c | Acidification | 1138.83757 | 1138.83757 | -2.27374e-13 | 匹配 | — |
| m22 | product-c | Eutrophication, terrestrial | 4975.642935 | 4975.642935 | -9.09495e-13 | 匹配 | — |
| m22 | product-c | Eutrophication, marine | 454.486642 | 454.486642 | 0 | 匹配 | — |
| m22 | product-c | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m22 | product-c | Ionising radiation, human health | 320.869004 | 320.869004 | 0 | 匹配 | — |
| m22 | product-c | Ecotoxicity, freshwater - inorganics | 402.092299 | 402.092299 | 1.7053e-13 | 匹配 | — |
| m22 | product-c | Ecotoxicity, freshwater - organics | 228.109753 | 228.109753 | -5.68434e-14 | 匹配 | — |
| m23 | product-c | Human toxicity, cancer - inorganics | 3.97318e-08 | 3.97318e-08 | -6.61744e-24 | 匹配 | — |
| m23 | product-c | Ecotoxicity, freshwater | 178.803136 | 178.803136 | 2.84217e-14 | 匹配 | — |
| m23 | product-c | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Human toxicity, cancer | 3.97318e-08 | 3.97318e-08 | -6.61744e-24 | 匹配 | — |
| m23 | product-c | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Climate change (total) | 23919.134822 | 23919.134822 | 3.63798e-12 | 匹配 | — |
| m23 | product-c | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Human toxicity, non-cancer | 6.55991e-06 | 6.55991e-06 | 0 | 匹配 | — |
| m23 | product-c | Climate change - fossil | 23919.134822 | 23919.134822 | 3.63798e-12 | 匹配 | — |
| m23 | product-c | Human toxicity, non-cancer - organics | 1.84694e-06 | 1.84694e-06 | 0 | 匹配 | — |
| m23 | product-c | Human toxicity, non-cancer - inorganics | 4.71297e-06 | 4.71297e-06 | 0 | 匹配 | — |
| m23 | product-c | Resource use, fossils | 314020.483585 | 314020.483585 | 5.82077e-11 | 匹配 | — |
| m23 | product-c | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Water use (AWARE) | 298.866412 | 298.866412 | -5.68434e-14 | 匹配 | — |
| m23 | product-c | Land use | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Particulate matter | 0.002845 | 0.002845 | -4.33681e-19 | 匹配 | — |
| m23 | product-c | Photochemical ozone formation, human health | 390.99749 | 390.99749 | 0 | 匹配 | — |
| m23 | product-c | Acidification | 338.028669 | 338.028669 | 0 | 匹配 | — |
| m23 | product-c | Eutrophication, terrestrial | 1558.209091 | 1558.209091 | 0 | 匹配 | — |
| m23 | product-c | Eutrophication, marine | 142.287168 | 142.287168 | 0 | 匹配 | — |
| m23 | product-c | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m23 | product-c | Ionising radiation, human health | 8.262301 | 8.262301 | 0 | 匹配 | — |
| m23 | product-c | Ecotoxicity, freshwater - inorganics | 0.970302 | 0.970302 | -1.11022e-16 | 匹配 | — |
| m23 | product-c | Ecotoxicity, freshwater - organics | 177.832834 | 177.832834 | -2.84217e-14 | 匹配 | — |
| m24 | product-c | Human toxicity, cancer - inorganics | 5.0444e-09 | 5.0444e-09 | -8.27181e-25 | 匹配 | — |
| m24 | product-c | Ecotoxicity, freshwater | 5.454618 | 5.454618 | 1.77636e-15 | 匹配 | — |
| m24 | product-c | Climate change - land use and land use change | 4.90959e-09 | 4.90959e-09 | 0 | 匹配 | — |
| m24 | product-c | Human toxicity, cancer | 5.06711e-09 | 5.06711e-09 | -8.27181e-25 | 匹配 | — |
| m24 | product-c | Human toxicity, cancer - organics | 2.27081e-11 | 2.27081e-11 | 0 | 匹配 | — |
| m24 | product-c | Climate change (total) | 1380.516198 | 1380.516198 | -2.27374e-13 | 匹配 | — |
| m24 | product-c | Climate change - biogenic | 5.475372 | 5.475372 | 0 | 匹配 | — |
| m24 | product-c | Human toxicity, non-cancer | 6.79934e-07 | 6.79934e-07 | -1.05879e-22 | 匹配 | — |
| m24 | product-c | Climate change - fossil | 1375.040827 | 1375.040827 | -2.27374e-13 | 匹配 | — |
| m24 | product-c | Human toxicity, non-cancer - organics | 8.15046e-08 | 8.15046e-08 | -2.64698e-23 | 匹配 | — |
| m24 | product-c | Human toxicity, non-cancer - inorganics | 5.9843e-07 | 5.9843e-07 | 1.05879e-22 | 匹配 | — |
| m24 | product-c | Resource use, fossils | 15051.014904 | 15051.014904 | 1.81899e-12 | 匹配 | — |
| m24 | product-c | Resource use, minerals and metals | 1.40458e-07 | 1.40458e-07 | -2.64698e-23 | 匹配 | — |
| m24 | product-c | Water use (AWARE) | 36.116745 | 36.116745 | 2.13163e-14 | 匹配 | — |
| m24 | product-c | Land use | 0.000561 | 0.000561 | 0 | 匹配 | — |
| m24 | product-c | Eutrophication, freshwater | 2.87998e-08 | 2.87998e-08 | 0 | 匹配 | — |
| m24 | product-c | Particulate matter | 0.000305 | 0.000305 | 1.0842e-19 | 匹配 | — |
| m24 | product-c | Photochemical ozone formation, human health | 9.981268 | 9.981268 | 1.77636e-15 | 匹配 | — |
| m24 | product-c | Acidification | 8.332233 | 8.332233 | 0 | 匹配 | — |
| m24 | product-c | Eutrophication, terrestrial | 39.342643 | 39.342643 | -7.10543e-15 | 匹配 | — |
| m24 | product-c | Eutrophication, marine | 3.592558 | 3.592558 | -4.44089e-16 | 匹配 | — |
| m24 | product-c | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m24 | product-c | Ionising radiation, human health | 1.047034 | 1.047034 | 0 | 匹配 | — |
| m24 | product-c | Ecotoxicity, freshwater - inorganics | 0.133216 | 0.133216 | -5.55112e-17 | 匹配 | — |
| m24 | product-c | Ecotoxicity, freshwater - organics | 5.321402 | 5.321402 | 0 | 匹配 | — |
| m25 | product-c | Human toxicity, cancer - inorganics | 5.73546e-07 | 5.73546e-07 | -1.05879e-22 | 匹配 | — |
| m25 | product-c | Ecotoxicity, freshwater | 9454.595113 | 9454.595113 | 0 | 匹配 | — |
| m25 | product-c | Climate change - land use and land use change | 0.000292 | 0.000292 | 0 | 匹配 | — |
| m25 | product-c | Human toxicity, cancer | 1.92274e-06 | 1.92274e-06 | 0 | 匹配 | — |
| m25 | product-c | Human toxicity, cancer - organics | 1.34919e-06 | 1.34919e-06 | 2.11758e-22 | 匹配 | — |
| m25 | product-c | Climate change (total) | 6.15446e+06 | 6.15446e+06 | 9.31323e-10 | 匹配 | — |
| m25 | product-c | Climate change - biogenic | 325315.967927 | 325315.967927 | -5.82077e-11 | 匹配 | — |
| m25 | product-c | Human toxicity, non-cancer | 0.00103 | 0.00103 | 4.33681e-19 | 匹配 | — |
| m25 | product-c | Climate change - fossil | 5.82915e+06 | 5.82915e+06 | 9.31323e-10 | 匹配 | — |
| m25 | product-c | Human toxicity, non-cancer - organics | 0.000958 | 0.000958 | -2.1684e-19 | 匹配 | — |
| m25 | product-c | Human toxicity, non-cancer - inorganics | 7.19107e-05 | 7.19107e-05 | -2.71051e-20 | 匹配 | — |
| m25 | product-c | Resource use, fossils | 6.82734e+07 | 6.82734e+07 | 1.49012e-08 | 匹配 | — |
| m25 | product-c | Resource use, minerals and metals | 0.008345 | 0.008345 | -1.73472e-18 | 匹配 | — |
| m25 | product-c | Water use (AWARE) | 752994.28973 | 752994.28973 | -1.16415e-10 | 匹配 | — |
| m25 | product-c | Land use | 33.348303 | 33.348303 | 7.10543e-15 | 匹配 | — |
| m25 | product-c | Eutrophication, freshwater | 0.001711 | 0.001711 | 0 | 匹配 | — |
| m25 | product-c | Particulate matter | 0.149849 | 0.149849 | 8.32667e-17 | 匹配 | — |
| m25 | product-c | Photochemical ozone formation, human health | 7473.89164 | 7473.89164 | 0 | 匹配 | — |
| m25 | product-c | Acidification | 14769.368786 | 14769.368786 | 3.63798e-12 | 匹配 | — |
| m25 | product-c | Eutrophication, terrestrial | 27608.339516 | 27608.339516 | 0 | 匹配 | — |
| m25 | product-c | Eutrophication, marine | 2521.161113 | 2521.161113 | 4.54747e-13 | 匹配 | — |
| m25 | product-c | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m25 | product-c | Ionising radiation, human health | 2.916692 | 2.916692 | 0 | 匹配 | — |
| m25 | product-c | Ecotoxicity, freshwater - inorganics | 1541.464782 | 1541.464782 | 0 | 匹配 | — |
| m25 | product-c | Ecotoxicity, freshwater - organics | 7913.130331 | 7913.130331 | 9.09495e-13 | 匹配 | — |
| m26 | product-c | Human toxicity, cancer - inorganics | 1.11459e-07 | 1.11459e-07 | -2.64698e-23 | 匹配 | — |
| m26 | product-c | Ecotoxicity, freshwater | 20.102262 | 20.102262 | 1.06581e-14 | 匹配 | — |
| m26 | product-c | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Human toxicity, cancer | 1.11459e-07 | 1.11459e-07 | -2.64698e-23 | 匹配 | — |
| m26 | product-c | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Climate change (total) | 54149.141639 | 54149.141639 | 0 | 匹配 | — |
| m26 | product-c | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Human toxicity, non-cancer | 1.35936e-05 | 1.35936e-05 | -1.69407e-21 | 匹配 | — |
| m26 | product-c | Climate change - fossil | 54149.141639 | 54149.141639 | 0 | 匹配 | — |
| m26 | product-c | Human toxicity, non-cancer - organics | 3.72359e-07 | 3.72359e-07 | 0 | 匹配 | — |
| m26 | product-c | Human toxicity, non-cancer - inorganics | 1.32212e-05 | 1.32212e-05 | 0 | 匹配 | — |
| m26 | product-c | Resource use, fossils | 117409.744004 | 117409.744004 | 1.45519e-11 | 匹配 | — |
| m26 | product-c | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Water use (AWARE) | 696.881929 | 696.881929 | 0 | 匹配 | — |
| m26 | product-c | Land use | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Particulate matter | 0.000553 | 0.000553 | 0 | 匹配 | — |
| m26 | product-c | Photochemical ozone formation, human health | 34.731594 | 34.731594 | 7.10543e-15 | 匹配 | — |
| m26 | product-c | Acidification | 32.267736 | 32.267736 | 0 | 匹配 | — |
| m26 | product-c | Eutrophication, terrestrial | 136.781218 | 136.781218 | 2.84217e-14 | 匹配 | — |
| m26 | product-c | Eutrophication, marine | 12.490116 | 12.490116 | 1.77636e-15 | 匹配 | — |
| m26 | product-c | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m26 | product-c | Ionising radiation, human health | 23.178149 | 23.178149 | 3.55271e-15 | 匹配 | — |
| m26 | product-c | Ecotoxicity, freshwater - inorganics | 1.774995 | 1.774995 | -2.22045e-16 | 匹配 | — |
| m26 | product-c | Ecotoxicity, freshwater - organics | 18.327268 | 18.327268 | 3.55271e-15 | 匹配 | — |
| m27 | product-c | Human toxicity, cancer - inorganics | 3.34639e-06 | 3.34639e-06 | 0 | 匹配 | — |
| m27 | product-c | Ecotoxicity, freshwater | 10292.47201 | 10292.47201 | 3.63798e-12 | 匹配 | — |
| m27 | product-c | Climate change - land use and land use change | 0.000584 | 0.000584 | 1.0842e-19 | 匹配 | — |
| m27 | product-c | Human toxicity, cancer | 6.0799e-06 | 6.0799e-06 | -8.47033e-22 | 匹配 | — |
| m27 | product-c | Human toxicity, cancer - organics | 2.73351e-06 | 2.73351e-06 | 0 | 匹配 | — |
| m27 | product-c | Climate change (total) | 6.39745e+06 | 6.39745e+06 | 0 | 匹配 | — |
| m27 | product-c | Climate change - biogenic | 325355.177133 | 325355.177133 | -5.82077e-11 | 匹配 | — |
| m27 | product-c | Human toxicity, non-cancer | 0.001329 | 0.001329 | -2.1684e-19 | 匹配 | — |
| m27 | product-c | Climate change - fossil | 6.07209e+06 | 6.07209e+06 | 0 | 匹配 | — |
| m27 | product-c | Human toxicity, non-cancer - organics | 0.000967 | 0.000967 | 0 | 匹配 | — |
| m27 | product-c | Human toxicity, non-cancer - inorganics | 0.000362 | 0.000362 | 5.42101e-20 | 匹配 | — |
| m27 | product-c | Resource use, fossils | 7.048e+07 | 7.048e+07 | -1.49012e-08 | 匹配 | — |
| m27 | product-c | Resource use, minerals and metals | 0.024971 | 0.024971 | 6.93889e-18 | 匹配 | — |
| m27 | product-c | Water use (AWARE) | 1.09088e+06 | 1.09088e+06 | 2.32831e-10 | 匹配 | — |
| m27 | product-c | Land use | 67.122224 | 67.122224 | 1.42109e-14 | 匹配 | — |
| m27 | product-c | Eutrophication, freshwater | 0.003439 | 0.003439 | -4.33681e-19 | 匹配 | — |
| m27 | product-c | Particulate matter | 0.157657 | 0.157657 | 2.77556e-17 | 匹配 | — |
| m27 | product-c | Photochemical ozone formation, human health | 9198.301595 | 9198.301595 | -3.63798e-12 | 匹配 | — |
| m27 | product-c | Acidification | 16292.166341 | 16292.166341 | 0 | 匹配 | — |
| m27 | product-c | Eutrophication, terrestrial | 34337.074712 | 34337.074712 | -7.27596e-12 | 匹配 | — |
| m27 | product-c | Eutrophication, marine | 3135.730595 | 3135.730595 | 0 | 匹配 | — |
| m27 | product-c | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m27 | product-c | Ionising radiation, human health | 422.804948 | 422.804948 | 5.68434e-14 | 匹配 | — |
| m27 | product-c | Ecotoxicity, freshwater - inorganics | 1948.814343 | 1948.814343 | 4.54747e-13 | 匹配 | — |
| m27 | product-c | Ecotoxicity, freshwater - organics | 8343.657667 | 8343.657667 | 3.63798e-12 | 匹配 | — |
| m28 | product-d | Human toxicity, cancer - inorganics | 8.16974e-06 | 8.16974e-06 | -1.69407e-21 | 匹配 | — |
| m28 | product-d | Ecotoxicity, freshwater | 2018.273613 | 2018.273613 | -2.27374e-13 | 匹配 | — |
| m28 | product-d | Climate change - land use and land use change | 0.00088 | 0.00088 | 0 | 匹配 | — |
| m28 | product-d | Human toxicity, cancer | 1.23404e-05 | 1.23404e-05 | -3.38813e-21 | 匹配 | — |
| m28 | product-d | Human toxicity, cancer - organics | 4.17064e-06 | 4.17064e-06 | -8.47033e-22 | 匹配 | — |
| m28 | product-d | Climate change (total) | 520042.185776 | 520042.185776 | -5.82077e-11 | 匹配 | — |
| m28 | product-d | Climate change - biogenic | 101.451822 | 101.451822 | 1.42109e-14 | 匹配 | — |
| m28 | product-d | Human toxicity, non-cancer | 0.000933 | 0.000933 | -1.0842e-19 | 匹配 | — |
| m28 | product-d | Climate change - fossil | 519940.733074 | 519940.733074 | -5.82077e-11 | 匹配 | — |
| m28 | product-d | Human toxicity, non-cancer - organics | 2.13065e-05 | 2.13065e-05 | 3.38813e-21 | 匹配 | — |
| m28 | product-d | Human toxicity, non-cancer - inorganics | 0.000912 | 0.000912 | 0 | 匹配 | — |
| m28 | product-d | Resource use, fossils | 5.71132e+06 | 5.71132e+06 | 0 | 匹配 | — |
| m28 | product-d | Resource use, minerals and metals | 0.03869 | 0.03869 | 0 | 匹配 | — |
| m28 | product-d | Water use (AWARE) | 1.04041e+06 | 1.04041e+06 | 0 | 匹配 | — |
| m28 | product-d | Land use | 111.031411 | 111.031411 | -1.42109e-14 | 匹配 | — |
| m28 | product-d | Eutrophication, freshwater | 0.0052 | 0.0052 | 0 | 匹配 | — |
| m28 | product-d | Particulate matter | 0.012929 | 0.012929 | 0 | 匹配 | — |
| m28 | product-d | Photochemical ozone formation, human health | 4016.433066 | 4016.433066 | 1.36424e-12 | 匹配 | — |
| m28 | product-d | Acidification | 3561.217523 | 3561.217523 | 9.09495e-13 | 匹配 | — |
| m28 | product-d | Eutrophication, terrestrial | 15566.746057 | 15566.746057 | -1.81899e-12 | 匹配 | — |
| m28 | product-d | Eutrophication, marine | 1421.888523 | 1421.888523 | -2.27374e-13 | 匹配 | — |
| m28 | product-d | Ozone depletion | 0.010582 | 0.010582 | 0 | 匹配 | — |
| m28 | product-d | Ionising radiation, human health | 1389.727655 | 1389.727655 | 2.27374e-13 | 匹配 | — |
| m28 | product-d | Ecotoxicity, freshwater - inorganics | 1296.051699 | 1296.051699 | 6.82121e-13 | 匹配 | — |
| m28 | product-d | Ecotoxicity, freshwater - organics | 722.221914 | 722.221914 | -4.54747e-13 | 匹配 | — |
| m29 | product-d | Human toxicity, cancer - inorganics | 1.16704e-07 | 1.16704e-07 | 0 | 匹配 | — |
| m29 | product-d | Ecotoxicity, freshwater | 572.465067 | 572.465067 | 0 | 匹配 | — |
| m29 | product-d | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Human toxicity, cancer | 1.16704e-07 | 1.16704e-07 | 0 | 匹配 | — |
| m29 | product-d | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Climate change (total) | 70272.825017 | 70272.825017 | 0 | 匹配 | — |
| m29 | product-d | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Human toxicity, non-cancer | 1.96184e-05 | 1.96184e-05 | 0 | 匹配 | — |
| m29 | product-d | Climate change - fossil | 70272.825017 | 70272.825017 | 0 | 匹配 | — |
| m29 | product-d | Human toxicity, non-cancer - organics | 5.77497e-06 | 5.77497e-06 | 0 | 匹配 | — |
| m29 | product-d | Human toxicity, non-cancer - inorganics | 1.38434e-05 | 1.38434e-05 | 1.69407e-21 | 匹配 | — |
| m29 | product-d | Resource use, fossils | 922373.34109 | 922373.34109 | 1.16415e-10 | 匹配 | — |
| m29 | product-d | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Water use (AWARE) | 877.861239 | 877.861239 | -3.41061e-13 | 匹配 | — |
| m29 | product-d | Land use | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Particulate matter | 0.00936 | 0.00936 | 1.73472e-18 | 匹配 | — |
| m29 | product-d | Photochemical ozone formation, human health | 1289.106158 | 1289.106158 | -2.27374e-13 | 匹配 | — |
| m29 | product-d | Acidification | 1114.956447 | 1114.956447 | 2.27374e-13 | 匹配 | — |
| m29 | product-d | Eutrophication, terrestrial | 5145.944359 | 5145.944359 | -1.81899e-12 | 匹配 | — |
| m29 | product-d | Eutrophication, marine | 469.899614 | 469.899614 | -5.68434e-14 | 匹配 | — |
| m29 | product-d | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m29 | product-d | Ionising radiation, human health | 24.268882 | 24.268882 | 0 | 匹配 | — |
| m29 | product-d | Ecotoxicity, freshwater - inorganics | 2.921571 | 2.921571 | 0 | 匹配 | — |
| m29 | product-d | Ecotoxicity, freshwater - organics | 569.543496 | 569.543496 | 0 | 匹配 | — |
| m3 | product-a | Human toxicity, cancer - inorganics | 2.35927e-05 | 2.35927e-05 | 3.38813e-21 | 匹配 | — |
| m3 | product-a | Ecotoxicity, freshwater | 22840.297034 | 22840.297034 | -1.09139e-11 | 匹配 | — |
| m3 | product-a | Climate change - land use and land use change | 0.000394 | 0.000394 | 5.42101e-20 | 匹配 | — |
| m3 | product-a | Human toxicity, cancer | 2.54788e-05 | 2.54788e-05 | 3.38813e-21 | 匹配 | — |
| m3 | product-a | Human toxicity, cancer - organics | 1.88608e-06 | 1.88608e-06 | 2.11758e-22 | 匹配 | — |
| m3 | product-a | Climate change (total) | 225153.141863 | 225153.141863 | -5.82077e-11 | 匹配 | — |
| m3 | product-a | Climate change - biogenic | 45.489805 | 45.489805 | -7.10543e-15 | 匹配 | — |
| m3 | product-a | Human toxicity, non-cancer | 0.002661 | 0.002661 | 0 | 匹配 | — |
| m3 | product-a | Climate change - fossil | 225107.651663 | 225107.651663 | -2.91038e-11 | 匹配 | — |
| m3 | product-a | Human toxicity, non-cancer - organics | 1.28685e-05 | 1.28685e-05 | -1.69407e-21 | 匹配 | — |
| m3 | product-a | Human toxicity, non-cancer - inorganics | 0.002648 | 0.002648 | 4.33681e-19 | 匹配 | — |
| m3 | product-a | Resource use, fossils | 2.07612e+06 | 2.07612e+06 | -2.32831e-10 | 匹配 | — |
| m3 | product-a | Resource use, minerals and metals | 0.020091 | 0.020091 | -3.46945e-18 | 匹配 | — |
| m3 | product-a | Water use (AWARE) | 1.07769e+07 | 1.07769e+07 | 0 | 匹配 | — |
| m3 | product-a | Land use | 48.625349 | 48.625349 | 2.13163e-14 | 匹配 | — |
| m3 | product-a | Eutrophication, freshwater | 0.002337 | 0.002337 | 0 | 匹配 | — |
| m3 | product-a | Particulate matter | 0.004605 | 0.004605 | -8.67362e-19 | 匹配 | — |
| m3 | product-a | Photochemical ozone formation, human health | 1655.747633 | 1655.747633 | 0 | 匹配 | — |
| m3 | product-a | Acidification | 1387.791082 | 1387.791082 | 0 | 匹配 | — |
| m3 | product-a | Eutrophication, terrestrial | 6379.173642 | 6379.173642 | -9.09495e-13 | 匹配 | — |
| m3 | product-a | Eutrophication, marine | 582.704116 | 582.704116 | 2.27374e-13 | 匹配 | — |
| m3 | product-a | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m3 | product-a | Ionising radiation, human health | 476.951315 | 476.951315 | 0 | 匹配 | — |
| m3 | product-a | Ecotoxicity, freshwater - inorganics | 22255.000155 | 22255.000155 | -1.09139e-11 | 匹配 | — |
| m3 | product-a | Ecotoxicity, freshwater - organics | 585.296879 | 585.296879 | 1.13687e-13 | 匹配 | — |
| m30 | product-d | Human toxicity, cancer - inorganics | 7.20651e-09 | 7.20651e-09 | 8.27181e-25 | 匹配 | — |
| m30 | product-d | Ecotoxicity, freshwater | 5.361903 | 5.361903 | 8.88178e-16 | 匹配 | — |
| m30 | product-d | Climate change - land use and land use change | 8.21396e-09 | 8.21396e-09 | 0 | 匹配 | — |
| m30 | product-d | Human toxicity, cancer | 7.24452e-09 | 7.24452e-09 | 0 | 匹配 | — |
| m30 | product-d | Human toxicity, cancer - organics | 3.80098e-11 | 3.80098e-11 | 6.46235e-27 | 匹配 | — |
| m30 | product-d | Climate change (total) | 1682.093096 | 1682.093096 | 2.27374e-13 | 匹配 | — |
| m30 | product-d | Climate change - biogenic | 1.244994 | 1.244994 | -2.22045e-16 | 匹配 | — |
| m30 | product-d | Human toxicity, non-cancer | 9.24182e-07 | 9.24182e-07 | 0 | 匹配 | — |
| m30 | product-d | Climate change - fossil | 1680.848102 | 1680.848102 | 2.27374e-13 | 匹配 | — |
| m30 | product-d | Human toxicity, non-cancer - organics | 6.94182e-08 | 6.94182e-08 | 1.32349e-23 | 匹配 | — |
| m30 | product-d | Human toxicity, non-cancer - inorganics | 8.54764e-07 | 8.54764e-07 | 1.05879e-22 | 匹配 | — |
| m30 | product-d | Resource use, fossils | 15347.263985 | 15347.263985 | -1.81899e-12 | 匹配 | — |
| m30 | product-d | Resource use, minerals and metals | 2.34993e-07 | 2.34993e-07 | -5.29396e-23 | 匹配 | — |
| m30 | product-d | Water use (AWARE) | 60.360835 | 60.360835 | 0 | 匹配 | — |
| m30 | product-d | Land use | 0.000939 | 0.000939 | 0 | 匹配 | — |
| m30 | product-d | Eutrophication, freshwater | 4.81899e-08 | 4.81899e-08 | 0 | 匹配 | — |
| m30 | product-d | Particulate matter | 0.000742 | 0.000742 | -1.0842e-19 | 匹配 | — |
| m30 | product-d | Photochemical ozone formation, human health | 23.216779 | 23.216779 | -7.10543e-15 | 匹配 | — |
| m30 | product-d | Acidification | 20.168372 | 20.168372 | 7.10543e-15 | 匹配 | — |
| m30 | product-d | Eutrophication, terrestrial | 95.344939 | 95.344939 | 1.42109e-14 | 匹配 | — |
| m30 | product-d | Eutrophication, marine | 8.706384 | 8.706384 | 0 | 匹配 | — |
| m30 | product-d | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m30 | product-d | Ionising radiation, human health | 43.418149 | 43.418149 | 7.10543e-15 | 匹配 | — |
| m30 | product-d | Ecotoxicity, freshwater - inorganics | 0.338311 | 0.338311 | 1.11022e-16 | 匹配 | — |
| m30 | product-d | Ecotoxicity, freshwater - organics | 5.023592 | 5.023592 | -8.88178e-16 | 匹配 | — |
| m31 | product-d | Human toxicity, cancer - inorganics | 1.30581e-06 | 1.30581e-06 | 2.11758e-22 | 匹配 | — |
| m31 | product-d | Ecotoxicity, freshwater | 14696.059855 | 14696.059855 | -7.27596e-12 | 匹配 | — |
| m31 | product-d | Climate change - land use and land use change | 0.000664 | 0.000664 | 0 | 匹配 | — |
| m31 | product-d | Human toxicity, cancer | 4.37756e-06 | 4.37756e-06 | 8.47033e-22 | 匹配 | — |
| m31 | product-d | Human toxicity, cancer - organics | 3.07175e-06 | 3.07175e-06 | 4.23516e-22 | 匹配 | — |
| m31 | product-d | Climate change (total) | 1.25641e+07 | 1.25641e+07 | -1.86265e-09 | 匹配 | — |
| m31 | product-d | Climate change - biogenic | 103118.447557 | 103118.447557 | 1.45519e-11 | 匹配 | — |
| m31 | product-d | Human toxicity, non-cancer | 0.001192 | 0.001192 | 4.33681e-19 | 匹配 | — |
| m31 | product-d | Climate change - fossil | 1.24609e+07 | 1.24609e+07 | -1.86265e-09 | 匹配 | — |
| m31 | product-d | Human toxicity, non-cancer - organics | 0.001029 | 0.001029 | 6.50521e-19 | 匹配 | — |
| m31 | product-d | Human toxicity, non-cancer - inorganics | 0.000164 | 0.000164 | 0 | 匹配 | — |
| m31 | product-d | Resource use, fossils | 3.19449e+08 | 3.19449e+08 | 1.19209e-07 | 匹配 | — |
| m31 | product-d | Resource use, minerals and metals | 0.019 | 0.019 | -3.46945e-18 | 匹配 | — |
| m31 | product-d | Water use (AWARE) | 3.36711e+06 | 3.36711e+06 | 4.65661e-10 | 匹配 | — |
| m31 | product-d | Land use | 75.925317 | 75.925317 | 0 | 匹配 | — |
| m31 | product-d | Eutrophication, freshwater | 0.003896 | 0.003896 | -4.33681e-19 | 匹配 | — |
| m31 | product-d | Particulate matter | 0.209262 | 0.209262 | 5.55112e-17 | 匹配 | — |
| m31 | product-d | Photochemical ozone formation, human health | 12086.051486 | 12086.051486 | -1.81899e-12 | 匹配 | — |
| m31 | product-d | Acidification | 18185.492573 | 18185.492573 | 3.63798e-12 | 匹配 | — |
| m31 | product-d | Eutrophication, terrestrial | 45723.779888 | 45723.779888 | 7.27596e-12 | 匹配 | — |
| m31 | product-d | Eutrophication, marine | 4175.515003 | 4175.515003 | 9.09495e-13 | 匹配 | — |
| m31 | product-d | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m31 | product-d | Ionising radiation, human health | 1.67801e+06 | 1.67801e+06 | -4.65661e-10 | 匹配 | — |
| m31 | product-d | Ecotoxicity, freshwater - inorganics | 3537.608745 | 3537.608745 | 4.54747e-13 | 匹配 | — |
| m31 | product-d | Ecotoxicity, freshwater - organics | 11158.45111 | 11158.45111 | 0 | 匹配 | — |
| m32 | product-d | Human toxicity, cancer - inorganics | 1.30581e-06 | 1.30581e-06 | 2.11758e-22 | 匹配 | — |
| m32 | product-d | Ecotoxicity, freshwater | 22085.41715 | 22085.41715 | 3.63798e-12 | 匹配 | — |
| m32 | product-d | Climate change - land use and land use change | 0.000664 | 0.000664 | 0 | 匹配 | — |
| m32 | product-d | Human toxicity, cancer | 4.37756e-06 | 4.37756e-06 | 8.47033e-22 | 匹配 | — |
| m32 | product-d | Human toxicity, cancer - organics | 3.07175e-06 | 3.07175e-06 | 4.23516e-22 | 匹配 | — |
| m32 | product-d | Climate change (total) | 2.01746e+07 | 2.01746e+07 | -3.72529e-09 | 匹配 | — |
| m32 | product-d | Climate change - biogenic | 163691.774103 | 163691.774103 | 2.91038e-11 | 匹配 | — |
| m32 | product-d | Human toxicity, non-cancer | 0.001958 | 0.001958 | -4.33681e-19 | 匹配 | — |
| m32 | product-d | Climate change - fossil | 2.00109e+07 | 2.00109e+07 | -3.72529e-09 | 匹配 | — |
| m32 | product-d | Human toxicity, non-cancer - organics | 0.001795 | 0.001795 | 6.50521e-19 | 匹配 | — |
| m32 | product-d | Human toxicity, non-cancer - inorganics | 0.000164 | 0.000164 | 0 | 匹配 | — |
| m32 | product-d | Resource use, fossils | 3.24444e+08 | 3.24444e+08 | 5.96046e-08 | 匹配 | — |
| m32 | product-d | Resource use, minerals and metals | 0.019 | 0.019 | -3.46945e-18 | 匹配 | — |
| m32 | product-d | Water use (AWARE) | 3.42237e+06 | 3.42237e+06 | 0 | 匹配 | — |
| m32 | product-d | Land use | 75.925317 | 75.925317 | 0 | 匹配 | — |
| m32 | product-d | Eutrophication, freshwater | 0.003896 | 0.003896 | -4.33681e-19 | 匹配 | — |
| m32 | product-d | Particulate matter | 0.340167 | 0.340167 | 0 | 匹配 | — |
| m32 | product-d | Photochemical ozone formation, human health | 19455.753578 | 19455.753578 | 0 | 匹配 | — |
| m32 | product-d | Acidification | 26367.101347 | 26367.101347 | 3.63798e-12 | 匹配 | — |
| m32 | product-d | Eutrophication, terrestrial | 74149.049982 | 74149.049982 | 1.45519e-11 | 匹配 | — |
| m32 | product-d | Eutrophication, marine | 6771.155864 | 6771.155864 | 9.09495e-13 | 匹配 | — |
| m32 | product-d | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m32 | product-d | Ionising radiation, human health | 1.94302e+06 | 1.94302e+06 | -2.32831e-10 | 匹配 | — |
| m32 | product-d | Ecotoxicity, freshwater - inorganics | 3623.456599 | 3623.456599 | 4.54747e-13 | 匹配 | — |
| m32 | product-d | Ecotoxicity, freshwater - organics | 18461.960551 | 18461.960551 | 3.63798e-12 | 匹配 | — |
| m33 | product-d | Human toxicity, cancer - inorganics | 3.33988e-07 | 3.33988e-07 | -5.29396e-23 | 匹配 | — |
| m33 | product-d | Ecotoxicity, freshwater | 26.025377 | 26.025377 | 0 | 匹配 | — |
| m33 | product-d | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Human toxicity, cancer | 3.33988e-07 | 3.33988e-07 | -5.29396e-23 | 匹配 | — |
| m33 | product-d | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Climate change (total) | 153742.132198 | 153742.132198 | 0 | 匹配 | — |
| m33 | product-d | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Human toxicity, non-cancer | 4.01836e-05 | 4.01836e-05 | 0 | 匹配 | — |
| m33 | product-d | Climate change - fossil | 153742.132198 | 153742.132198 | 0 | 匹配 | — |
| m33 | product-d | Human toxicity, non-cancer - organics | 5.66147e-07 | 5.66147e-07 | -1.05879e-22 | 匹配 | — |
| m33 | product-d | Human toxicity, non-cancer - inorganics | 3.96175e-05 | 3.96175e-05 | 0 | 匹配 | — |
| m33 | product-d | Resource use, fossils | 181055.668604 | 181055.668604 | 0 | 匹配 | — |
| m33 | product-d | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Water use (AWARE) | 1989.163063 | 1989.163063 | 0 | 匹配 | — |
| m33 | product-d | Land use | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Particulate matter | 0.00157 | 0.00157 | -2.1684e-19 | 匹配 | — |
| m33 | product-d | Photochemical ozone formation, human health | 90.393172 | 90.393172 | -1.42109e-14 | 匹配 | — |
| m33 | product-d | Acidification | 87.968356 | 87.968356 | 0 | 匹配 | — |
| m33 | product-d | Eutrophication, terrestrial | 369.165103 | 369.165103 | 0 | 匹配 | — |
| m33 | product-d | Eutrophication, marine | 33.710147 | 33.710147 | 0 | 匹配 | — |
| m33 | product-d | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m33 | product-d | Ionising radiation, human health | 69.453372 | 69.453372 | -1.42109e-14 | 匹配 | — |
| m33 | product-d | Ecotoxicity, freshwater - inorganics | 5.202213 | 5.202213 | 0 | 匹配 | — |
| m33 | product-d | Ecotoxicity, freshwater - organics | 20.823164 | 20.823164 | 0 | 匹配 | — |
| m34 | product-d | Human toxicity, cancer - inorganics | 9.93345e-06 | 9.93345e-06 | 0 | 匹配 | — |
| m34 | product-d | Ecotoxicity, freshwater | 17318.185815 | 17318.185815 | 0 | 匹配 | — |
| m34 | product-d | Climate change - land use and land use change | 0.001544 | 0.001544 | 0 | 匹配 | — |
| m34 | product-d | Human toxicity, cancer | 1.71759e-05 | 1.71759e-05 | 0 | 匹配 | — |
| m34 | product-d | Human toxicity, cancer - organics | 7.24243e-06 | 7.24243e-06 | -8.47033e-22 | 匹配 | — |
| m34 | product-d | Climate change (total) | 1.33098e+07 | 1.33098e+07 | 9.31323e-09 | 匹配 | — |
| m34 | product-d | Climate change - biogenic | 103221.144373 | 103221.144373 | 0 | 匹配 | — |
| m34 | product-d | Human toxicity, non-cancer | 0.002186 | 0.002186 | -4.33681e-19 | 匹配 | — |
| m34 | product-d | Climate change - fossil | 1.32066e+07 | 1.32066e+07 | 9.31323e-09 | 匹配 | — |
| m34 | product-d | Human toxicity, non-cancer - organics | 0.001056 | 0.001056 | -4.33681e-19 | 匹配 | — |
| m34 | product-d | Human toxicity, non-cancer - inorganics | 0.00113 | 0.00113 | -2.1684e-19 | 匹配 | — |
| m34 | product-d | Resource use, fossils | 3.26279e+08 | 3.26279e+08 | 5.96046e-08 | 匹配 | — |
| m34 | product-d | Resource use, minerals and metals | 0.057691 | 0.057691 | 6.93889e-18 | 匹配 | — |
| m34 | product-d | Water use (AWARE) | 4.41045e+06 | 4.41045e+06 | 9.31323e-10 | 匹配 | — |
| m34 | product-d | Land use | 186.957667 | 186.957667 | 2.84217e-14 | 匹配 | — |
| m34 | product-d | Eutrophication, freshwater | 0.009095 | 0.009095 | -1.73472e-18 | 匹配 | — |
| m34 | product-d | Particulate matter | 0.233863 | 0.233863 | -5.55112e-17 | 匹配 | — |
| m34 | product-d | Photochemical ozone formation, human health | 17505.200661 | 17505.200661 | 0 | 匹配 | — |
| m34 | product-d | Acidification | 22969.80327 | 22969.80327 | 0 | 匹配 | — |
| m34 | product-d | Eutrophication, terrestrial | 66900.980346 | 66900.980346 | 0 | 匹配 | — |
| m34 | product-d | Eutrophication, marine | 6109.719671 | 6109.719671 | 9.09495e-13 | 匹配 | — |
| m34 | product-d | Ozone depletion | 0.010582 | 0.010582 | 0 | 匹配 | — |
| m34 | product-d | Ionising radiation, human health | 1.67954e+06 | 1.67954e+06 | -2.32831e-10 | 匹配 | — |
| m34 | product-d | Ecotoxicity, freshwater - inorganics | 4842.122539 | 4842.122539 | 1.81899e-12 | 匹配 | — |
| m34 | product-d | Ecotoxicity, freshwater - organics | 12476.063277 | 12476.063277 | -1.81899e-12 | 匹配 | — |
| m35 | product-d | Human toxicity, cancer - inorganics | 9.93345e-06 | 9.93345e-06 | 0 | 匹配 | — |
| m35 | product-d | Ecotoxicity, freshwater | 24707.54311 | 24707.54311 | -1.09139e-11 | 匹配 | — |
| m35 | product-d | Climate change - land use and land use change | 0.001544 | 0.001544 | 0 | 匹配 | — |
| m35 | product-d | Human toxicity, cancer | 1.71759e-05 | 1.71759e-05 | 0 | 匹配 | — |
| m35 | product-d | Human toxicity, cancer - organics | 7.24243e-06 | 7.24243e-06 | -8.47033e-22 | 匹配 | — |
| m35 | product-d | Climate change (total) | 2.09204e+07 | 2.09204e+07 | -3.72529e-09 | 匹配 | — |
| m35 | product-d | Climate change - biogenic | 163794.470919 | 163794.470919 | 0 | 匹配 | — |
| m35 | product-d | Human toxicity, non-cancer | 0.002952 | 0.002952 | -8.67362e-19 | 匹配 | — |
| m35 | product-d | Climate change - fossil | 2.07566e+07 | 2.07566e+07 | -7.45058e-09 | 匹配 | — |
| m35 | product-d | Human toxicity, non-cancer - organics | 0.001822 | 0.001822 | -4.33681e-19 | 匹配 | — |
| m35 | product-d | Human toxicity, non-cancer - inorganics | 0.00113 | 0.00113 | -2.1684e-19 | 匹配 | — |
| m35 | product-d | Resource use, fossils | 3.31274e+08 | 3.31274e+08 | 5.96046e-08 | 匹配 | — |
| m35 | product-d | Resource use, minerals and metals | 0.057691 | 0.057691 | 6.93889e-18 | 匹配 | — |
| m35 | product-d | Water use (AWARE) | 4.46571e+06 | 4.46571e+06 | 0 | 匹配 | — |
| m35 | product-d | Land use | 186.957667 | 186.957667 | 2.84217e-14 | 匹配 | — |
| m35 | product-d | Eutrophication, freshwater | 0.009095 | 0.009095 | -1.73472e-18 | 匹配 | — |
| m35 | product-d | Particulate matter | 0.364769 | 0.364769 | -5.55112e-17 | 匹配 | — |
| m35 | product-d | Photochemical ozone formation, human health | 24874.902753 | 24874.902753 | 7.27596e-12 | 匹配 | — |
| m35 | product-d | Acidification | 31151.412044 | 31151.412044 | 0 | 匹配 | — |
| m35 | product-d | Eutrophication, terrestrial | 95326.25044 | 95326.25044 | 0 | 匹配 | — |
| m35 | product-d | Eutrophication, marine | 8705.360532 | 8705.360532 | 0 | 匹配 | — |
| m35 | product-d | Ozone depletion | 0.010582 | 0.010582 | 0 | 匹配 | — |
| m35 | product-d | Ionising radiation, human health | 1.94454e+06 | 1.94454e+06 | 2.32831e-10 | 匹配 | — |
| m35 | product-d | Ecotoxicity, freshwater - inorganics | 4927.970392 | 4927.970392 | 1.81899e-12 | 匹配 | — |
| m35 | product-d | Ecotoxicity, freshwater - organics | 19779.572717 | 19779.572717 | 3.63798e-12 | 匹配 | — |
| m36 | product-e | Human toxicity, cancer - inorganics | 9.82069e-06 | 9.82069e-06 | -3.38813e-21 | 匹配 | — |
| m36 | product-e | Ecotoxicity, freshwater | 2596.965843 | 2596.965843 | 0 | 匹配 | — |
| m36 | product-e | Climate change - land use and land use change | 0.000976 | 0.000976 | 1.0842e-19 | 匹配 | — |
| m36 | product-e | Human toxicity, cancer | 1.44881e-05 | 1.44881e-05 | -1.69407e-21 | 匹配 | — |
| m36 | product-e | Human toxicity, cancer - organics | 4.66737e-06 | 4.66737e-06 | -8.47033e-22 | 匹配 | — |
| m36 | product-e | Climate change (total) | 590743.988509 | 590743.988509 | 0 | 匹配 | — |
| m36 | product-e | Climate change - biogenic | 112.699374 | 112.699374 | 0 | 匹配 | — |
| m36 | product-e | Human toxicity, non-cancer | 0.001073 | 0.001073 | -2.1684e-19 | 匹配 | — |
| m36 | product-e | Climate change - fossil | 590631.288159 | 590631.288159 | -1.16415e-10 | 匹配 | — |
| m36 | product-e | Human toxicity, non-cancer - organics | 2.4374e-05 | 2.4374e-05 | 3.38813e-21 | 匹配 | — |
| m36 | product-e | Human toxicity, non-cancer - inorganics | 0.001048 | 0.001048 | -4.33681e-19 | 匹配 | — |
| m36 | product-e | Resource use, fossils | 6.84241e+06 | 6.84241e+06 | -9.31323e-10 | 匹配 | — |
| m36 | product-e | Resource use, minerals and metals | 0.06728 | 0.06728 | 0 | 匹配 | — |
| m36 | product-e | Water use (AWARE) | 1.16793e+06 | 1.16793e+06 | 0 | 匹配 | — |
| m36 | product-e | Land use | 195.817032 | 195.817032 | 0 | 匹配 | — |
| m36 | product-e | Eutrophication, freshwater | 0.005802 | 0.005802 | -8.67362e-19 | 匹配 | — |
| m36 | product-e | Particulate matter | 0.015004 | 0.015004 | -6.93889e-18 | 匹配 | — |
| m36 | product-e | Photochemical ozone formation, human health | 4520.000329 | 4520.000329 | 2.72848e-12 | 匹配 | — |
| m36 | product-e | Acidification | 4063.408747 | 4063.408747 | 0 | 匹配 | — |
| m36 | product-e | Eutrophication, terrestrial | 17504.244989 | 17504.244989 | -3.63798e-12 | 匹配 | — |
| m36 | product-e | Eutrophication, marine | 1598.858767 | 1598.858767 | -2.27374e-13 | 匹配 | — |
| m36 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m36 | product-e | Ionising radiation, human health | 1345.286727 | 1345.286727 | 4.54747e-13 | 匹配 | — |
| m36 | product-e | Ecotoxicity, freshwater - inorganics | 1693.154799 | 1693.154799 | 0 | 匹配 | — |
| m36 | product-e | Ecotoxicity, freshwater - organics | 903.811044 | 903.811044 | -3.41061e-13 | 匹配 | — |
| m37 | product-e | Human toxicity, cancer - inorganics | 1.00213e-05 | 1.00213e-05 | -3.38813e-21 | 匹配 | — |
| m37 | product-e | Ecotoxicity, freshwater | 2329.231873 | 2329.231873 | 9.09495e-13 | 匹配 | — |
| m37 | product-e | Climate change - land use and land use change | 0.000974 | 0.000974 | 0 | 匹配 | — |
| m37 | product-e | Human toxicity, cancer | 1.46421e-05 | 1.46421e-05 | -3.38813e-21 | 匹配 | — |
| m37 | product-e | Human toxicity, cancer - organics | 4.62073e-06 | 4.62073e-06 | -8.47033e-22 | 匹配 | — |
| m37 | product-e | Climate change (total) | 594984.271924 | 594984.271924 | -2.32831e-10 | 匹配 | — |
| m37 | product-e | Climate change - biogenic | 112.387381 | 112.387381 | 0 | 匹配 | — |
| m37 | product-e | Human toxicity, non-cancer | 0.001097 | 0.001097 | 0 | 匹配 | — |
| m37 | product-e | Climate change - fossil | 594871.883569 | 594871.883569 | -1.16415e-10 | 匹配 | — |
| m37 | product-e | Human toxicity, non-cancer - organics | 2.45275e-05 | 2.45275e-05 | -1.01644e-20 | 匹配 | — |
| m37 | product-e | Human toxicity, non-cancer - inorganics | 0.001072 | 0.001072 | -2.1684e-19 | 匹配 | — |
| m37 | product-e | Resource use, fossils | 6.84449e+06 | 6.84449e+06 | -9.31323e-10 | 匹配 | — |
| m37 | product-e | Resource use, minerals and metals | 0.054551 | 0.054551 | 6.93889e-18 | 匹配 | — |
| m37 | product-e | Water use (AWARE) | 1.16473e+06 | 1.16473e+06 | 0 | 匹配 | — |
| m37 | product-e | Land use | 122.368042 | 122.368042 | 0 | 匹配 | — |
| m37 | product-e | Eutrophication, freshwater | 0.00576 | 0.00576 | -8.67362e-19 | 匹配 | — |
| m37 | product-e | Particulate matter | 0.01507 | 0.01507 | -1.73472e-18 | 匹配 | — |
| m37 | product-e | Photochemical ozone formation, human health | 4518.326921 | 4518.326921 | -9.09495e-13 | 匹配 | — |
| m37 | product-e | Acidification | 4063.471556 | 4063.471556 | 0 | 匹配 | — |
| m37 | product-e | Eutrophication, terrestrial | 17496.697983 | 17496.697983 | 0 | 匹配 | — |
| m37 | product-e | Eutrophication, marine | 1598.166324 | 1598.166324 | 2.27374e-13 | 匹配 | — |
| m37 | product-e | Ozone depletion | 0.010582 | 0.010582 | 0 | 匹配 | — |
| m37 | product-e | Ionising radiation, human health | 1375.829232 | 1375.829232 | -2.27374e-13 | 匹配 | — |
| m37 | product-e | Ecotoxicity, freshwater - inorganics | 1485.116259 | 1485.116259 | 0 | 匹配 | — |
| m37 | product-e | Ecotoxicity, freshwater - organics | 844.115614 | 844.115614 | 0 | 匹配 | — |
| m38 | product-e | Human toxicity, cancer - inorganics | 1.00353e-05 | 1.00353e-05 | 3.38813e-21 | 匹配 | — |
| m38 | product-e | Ecotoxicity, freshwater | 2733.921334 | 2733.921334 | -1.36424e-12 | 匹配 | — |
| m38 | product-e | Climate change - land use and land use change | 0.000977 | 0.000977 | 0 | 匹配 | — |
| m38 | product-e | Human toxicity, cancer | 1.47254e-05 | 1.47254e-05 | 1.69407e-21 | 匹配 | — |
| m38 | product-e | Human toxicity, cancer - organics | 4.69007e-06 | 4.69007e-06 | 0 | 匹配 | — |
| m38 | product-e | Climate change (total) | 599242.840204 | 599242.840204 | 0 | 匹配 | — |
| m38 | product-e | Climate change - biogenic | 112.851274 | 112.851274 | 0 | 匹配 | — |
| m38 | product-e | Human toxicity, non-cancer | 0.001099 | 0.001099 | 0 | 匹配 | — |
| m38 | product-e | Climate change - fossil | 599129.987952 | 599129.987952 | 0 | 匹配 | — |
| m38 | product-e | Human toxicity, non-cancer - organics | 2.45469e-05 | 2.45469e-05 | 3.38813e-21 | 匹配 | — |
| m38 | product-e | Human toxicity, non-cancer - inorganics | 0.001074 | 0.001074 | 2.1684e-19 | 匹配 | — |
| m38 | product-e | Resource use, fossils | 6.9776e+06 | 6.9776e+06 | 0 | 匹配 | — |
| m38 | product-e | Resource use, minerals and metals | 0.073477 | 0.073477 | 0 | 匹配 | — |
| m38 | product-e | Water use (AWARE) | 1.17102e+06 | 1.17102e+06 | 0 | 匹配 | — |
| m38 | product-e | Land use | 231.57725 | 231.57725 | -2.84217e-14 | 匹配 | — |
| m38 | product-e | Eutrophication, freshwater | 0.005823 | 0.005823 | 0 | 匹配 | — |
| m38 | product-e | Particulate matter | 0.015079 | 0.015079 | -1.73472e-18 | 匹配 | — |
| m38 | product-e | Photochemical ozone formation, human health | 4527.280815 | 4527.280815 | 0 | 匹配 | — |
| m38 | product-e | Acidification | 4071.775663 | 4071.775663 | 4.54747e-13 | 匹配 | — |
| m38 | product-e | Eutrophication, terrestrial | 17534.151175 | 17534.151175 | -3.63798e-12 | 匹配 | — |
| m38 | product-e | Eutrophication, marine | 1601.591239 | 1601.591239 | 4.54747e-13 | 匹配 | — |
| m38 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m38 | product-e | Ionising radiation, human health | 1379.347276 | 1379.347276 | 0 | 匹配 | — |
| m38 | product-e | Ecotoxicity, freshwater - inorganics | 1799.266425 | 1799.266425 | 2.27374e-13 | 匹配 | — |
| m38 | product-e | Ecotoxicity, freshwater - organics | 934.65491 | 934.65491 | 2.27374e-13 | 匹配 | — |
| m39 | product-e | Human toxicity, cancer - inorganics | 1.6308e-07 | 1.6308e-07 | 0 | 匹配 | — |
| m39 | product-e | Ecotoxicity, freshwater | 724.279844 | 724.279844 | 1.13687e-13 | 匹配 | — |
| m39 | product-e | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Human toxicity, cancer | 1.6308e-07 | 1.6308e-07 | 0 | 匹配 | — |
| m39 | product-e | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Climate change (total) | 98238.383271 | 98238.383271 | 1.45519e-11 | 匹配 | — |
| m39 | product-e | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Human toxicity, non-cancer | 2.68482e-05 | 2.68482e-05 | -3.38813e-21 | 匹配 | — |
| m39 | product-e | Climate change - fossil | 98238.383271 | 98238.383271 | 1.45519e-11 | 匹配 | — |
| m39 | product-e | Human toxicity, non-cancer - organics | 7.50371e-06 | 7.50371e-06 | 8.47033e-22 | 匹配 | — |
| m39 | product-e | Human toxicity, non-cancer - inorganics | 1.93445e-05 | 1.93445e-05 | 0 | 匹配 | — |
| m39 | product-e | Resource use, fossils | 1.2889e+06 | 1.2889e+06 | 0 | 匹配 | — |
| m39 | product-e | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Water use (AWARE) | 1226.703069 | 1226.703069 | -2.27374e-13 | 匹配 | — |
| m39 | product-e | Land use | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Particulate matter | 0.011329 | 0.011329 | -1.73472e-18 | 匹配 | — |
| m39 | product-e | Photochemical ozone formation, human health | 1559.17341 | 1559.17341 | -2.27374e-13 | 匹配 | — |
| m39 | product-e | Acidification | 1341.33687 | 1341.33687 | 2.27374e-13 | 匹配 | — |
| m39 | product-e | Eutrophication, terrestrial | 6208.441901 | 6208.441901 | -9.09495e-13 | 匹配 | — |
| m39 | product-e | Eutrophication, marine | 566.921103 | 566.921103 | 1.13687e-13 | 匹配 | — |
| m39 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m39 | product-e | Ionising radiation, human health | 33.912777 | 33.912777 | 0 | 匹配 | — |
| m39 | product-e | Ecotoxicity, freshwater - inorganics | 4.103044 | 4.103044 | 8.88178e-16 | 匹配 | — |
| m39 | product-e | Ecotoxicity, freshwater - organics | 720.1768 | 720.1768 | 1.13687e-13 | 匹配 | — |
| m4 | product-a | Human toxicity, cancer - inorganics | 3.46873e-06 | 3.46873e-06 | -4.23516e-22 | 匹配 | — |
| m4 | product-a | Ecotoxicity, freshwater | 12613.868381 | 12613.868381 | 3.63798e-12 | 匹配 | — |
| m4 | product-a | Climate change - land use and land use change | 0.000392 | 0.000392 | 5.42101e-20 | 匹配 | — |
| m4 | product-a | Human toxicity, cancer | 5.32766e-06 | 5.32766e-06 | 8.47033e-22 | 匹配 | — |
| m4 | product-a | Human toxicity, cancer - organics | 1.85893e-06 | 1.85893e-06 | 2.11758e-22 | 匹配 | — |
| m4 | product-a | Climate change (total) | 225081.231872 | 225081.231872 | -8.73115e-11 | 匹配 | — |
| m4 | product-a | Climate change - biogenic | 45.214091 | 45.214091 | -7.10543e-15 | 匹配 | — |
| m4 | product-a | Human toxicity, non-cancer | 0.000382 | 0.000382 | -1.6263e-19 | 匹配 | — |
| m4 | product-a | Climate change - fossil | 225036.01739 | 225036.01739 | -5.82077e-11 | 匹配 | — |
| m4 | product-a | Human toxicity, non-cancer - organics | 9.55102e-06 | 9.55102e-06 | 1.69407e-21 | 匹配 | — |
| m4 | product-a | Human toxicity, non-cancer - inorganics | 0.000373 | 0.000373 | -5.42101e-20 | 匹配 | — |
| m4 | product-a | Resource use, fossils | 2.50359e+06 | 2.50359e+06 | 0 | 匹配 | — |
| m4 | product-a | Resource use, minerals and metals | 0.020023 | 0.020023 | 0 | 匹配 | — |
| m4 | product-a | Water use (AWARE) | 467334.904491 | 467334.904491 | -5.82077e-11 | 匹配 | — |
| m4 | product-a | Land use | 48.346463 | 48.346463 | 2.13163e-14 | 匹配 | — |
| m4 | product-a | Eutrophication, freshwater | 0.002317 | 0.002317 | 4.33681e-19 | 匹配 | — |
| m4 | product-a | Particulate matter | 0.005812 | 0.005812 | 0 | 匹配 | — |
| m4 | product-a | Photochemical ozone formation, human health | 1801.149923 | 1801.149923 | 4.54747e-13 | 匹配 | — |
| m4 | product-a | Acidification | 1588.785041 | 1588.785041 | 0 | 匹配 | — |
| m4 | product-a | Eutrophication, terrestrial | 6975.390442 | 6975.390442 | 0 | 匹配 | — |
| m4 | product-a | Eutrophication, marine | 637.141251 | 637.141251 | -1.13687e-13 | 匹配 | — |
| m4 | product-a | Ozone depletion | 0.004338 | 0.004338 | 0 | 匹配 | — |
| m4 | product-a | Ionising radiation, human health | 544.40499 | 544.40499 | 0 | 匹配 | — |
| m4 | product-a | Ecotoxicity, freshwater - inorganics | 12284.791915 | 12284.791915 | 0 | 匹配 | — |
| m4 | product-a | Ecotoxicity, freshwater - organics | 329.076467 | 329.076467 | -1.13687e-13 | 匹配 | — |
| m40 | product-e | Human toxicity, cancer - inorganics | 4.96619e-08 | 4.96619e-08 | -6.61744e-24 | 匹配 | — |
| m40 | product-e | Ecotoxicity, freshwater | 8.868225 | 8.868225 | -1.77636e-15 | 匹配 | — |
| m40 | product-e | Climate change - land use and land use change | 8.21396e-09 | 8.21396e-09 | 0 | 匹配 | — |
| m40 | product-e | Human toxicity, cancer | 4.96999e-08 | 4.96999e-08 | 6.61744e-24 | 匹配 | — |
| m40 | product-e | Human toxicity, cancer - organics | 3.80098e-11 | 3.80098e-11 | 6.46235e-27 | 匹配 | — |
| m40 | product-e | Climate change (total) | 3984.217701 | 3984.217701 | -1.36424e-12 | 匹配 | — |
| m40 | product-e | Climate change - biogenic | 1.244994 | 1.244994 | -2.22045e-16 | 匹配 | — |
| m40 | product-e | Human toxicity, non-cancer | 6.03686e-06 | 6.03686e-06 | 8.47033e-22 | 匹配 | — |
| m40 | product-e | Climate change - fossil | 3982.972707 | 3982.972707 | -1.36424e-12 | 匹配 | — |
| m40 | product-e | Human toxicity, non-cancer - organics | 1.46063e-07 | 1.46063e-07 | -5.29396e-23 | 匹配 | — |
| m40 | product-e | Human toxicity, non-cancer - inorganics | 5.8908e-06 | 5.8908e-06 | 8.47033e-22 | 匹配 | — |
| m40 | product-e | Resource use, fossils | 40415.784621 | 40415.784621 | 0 | 匹配 | — |
| m40 | product-e | Resource use, minerals and metals | 2.34993e-07 | 2.34993e-07 | -5.29396e-23 | 匹配 | — |
| m40 | product-e | Water use (AWARE) | 201.65208 | 201.65208 | -1.42109e-13 | 匹配 | — |
| m40 | product-e | Land use | 0.000939 | 0.000939 | 0 | 匹配 | — |
| m40 | product-e | Eutrophication, freshwater | 4.81899e-08 | 4.81899e-08 | 0 | 匹配 | — |
| m40 | product-e | Particulate matter | 0.00113 | 0.00113 | 2.1684e-19 | 匹配 | — |
| m40 | product-e | Photochemical ozone formation, human health | 33.515 | 33.515 | -7.10543e-15 | 匹配 | — |
| m40 | product-e | Acidification | 29.532165 | 29.532165 | 7.10543e-15 | 匹配 | — |
| m40 | product-e | Eutrophication, terrestrial | 137.358935 | 137.358935 | -2.84217e-14 | 匹配 | — |
| m40 | product-e | Eutrophication, marine | 12.542873 | 12.542873 | 0 | 匹配 | — |
| m40 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m40 | product-e | Ionising radiation, human health | 52.24682 | 52.24682 | 0 | 匹配 | — |
| m40 | product-e | Ecotoxicity, freshwater - inorganics | 0.999381 | 0.999381 | -3.33067e-16 | 匹配 | — |
| m40 | product-e | Ecotoxicity, freshwater - organics | 7.868844 | 7.868844 | -8.88178e-16 | 匹配 | — |
| m41 | product-e | Human toxicity, cancer - inorganics | 1.27009e-06 | 1.27009e-06 | 0 | 匹配 | — |
| m41 | product-e | Ecotoxicity, freshwater | 14294.074192 | 14294.074192 | -1.81899e-12 | 匹配 | — |
| m41 | product-e | Climate change - land use and land use change | 0.000646 | 0.000646 | 0 | 匹配 | — |
| m41 | product-e | Human toxicity, cancer | 4.25782e-06 | 4.25782e-06 | 0 | 匹配 | — |
| m41 | product-e | Human toxicity, cancer - organics | 2.98773e-06 | 2.98773e-06 | 0 | 匹配 | — |
| m41 | product-e | Climate change (total) | 1.22204e+07 | 1.22204e+07 | 3.72529e-09 | 匹配 | — |
| m41 | product-e | Climate change - biogenic | 100297.818225 | 100297.818225 | -1.45519e-11 | 匹配 | — |
| m41 | product-e | Human toxicity, non-cancer | 0.00116 | 0.00116 | 2.1684e-19 | 匹配 | — |
| m41 | product-e | Climate change - fossil | 1.21201e+07 | 1.21201e+07 | 3.72529e-09 | 匹配 | — |
| m41 | product-e | Human toxicity, non-cancer - organics | 0.001 | 0.001 | 2.1684e-19 | 匹配 | — |
| m41 | product-e | Human toxicity, non-cancer - inorganics | 0.000159 | 0.000159 | 0 | 匹配 | — |
| m41 | product-e | Resource use, fossils | 3.10711e+08 | 3.10711e+08 | 1.19209e-07 | 匹配 | — |
| m41 | product-e | Resource use, minerals and metals | 0.01848 | 0.01848 | -3.46945e-18 | 匹配 | — |
| m41 | product-e | Water use (AWARE) | 3.27501e+06 | 3.27501e+06 | -4.65661e-10 | 匹配 | — |
| m41 | product-e | Land use | 73.84851 | 73.84851 | 0 | 匹配 | — |
| m41 | product-e | Eutrophication, freshwater | 0.003789 | 0.003789 | 0 | 匹配 | — |
| m41 | product-e | Particulate matter | 0.203538 | 0.203538 | 2.77556e-17 | 匹配 | — |
| m41 | product-e | Photochemical ozone formation, human health | 11755.458152 | 11755.458152 | -5.45697e-12 | 匹配 | — |
| m41 | product-e | Acidification | 17688.059427 | 17688.059427 | 3.63798e-12 | 匹配 | — |
| m41 | product-e | Eutrophication, terrestrial | 44473.083841 | 44473.083841 | 0 | 匹配 | — |
| m41 | product-e | Eutrophication, marine | 4061.300909 | 4061.300909 | 0 | 匹配 | — |
| m41 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m41 | product-e | Ionising radiation, human health | 1.63211e+06 | 1.63211e+06 | -2.32831e-10 | 匹配 | — |
| m41 | product-e | Ecotoxicity, freshwater - inorganics | 3440.843489 | 3440.843489 | 0 | 匹配 | — |
| m41 | product-e | Ecotoxicity, freshwater - organics | 10853.230703 | 10853.230703 | 1.81899e-12 | 匹配 | — |
| m42 | product-e | Human toxicity, cancer - inorganics | 3.97607e-07 | 3.97607e-07 | -5.29396e-23 | 匹配 | — |
| m42 | product-e | Ecotoxicity, freshwater | 30.364342 | 30.364342 | 3.55271e-15 | 匹配 | — |
| m42 | product-e | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Human toxicity, cancer | 3.97607e-07 | 3.97607e-07 | -5.29396e-23 | 匹配 | — |
| m42 | product-e | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Climate change (total) | 192412.787665 | 192412.787665 | 2.91038e-11 | 匹配 | — |
| m42 | product-e | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Human toxicity, non-cancer | 4.78295e-05 | 4.78295e-05 | -6.77626e-21 | 匹配 | — |
| m42 | product-e | Climate change - fossil | 192412.787665 | 192412.787665 | 2.91038e-11 | 匹配 | — |
| m42 | product-e | Human toxicity, non-cancer - organics | 6.65577e-07 | 6.65577e-07 | 1.05879e-22 | 匹配 | — |
| m42 | product-e | Human toxicity, non-cancer - inorganics | 4.7164e-05 | 4.7164e-05 | 0 | 匹配 | — |
| m42 | product-e | Resource use, fossils | 213450.368853 | 213450.368853 | 0 | 匹配 | — |
| m42 | product-e | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Water use (AWARE) | 2427.704856 | 2427.704856 | -4.54747e-13 | 匹配 | — |
| m42 | product-e | Land use | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Particulate matter | 0.001878 | 0.001878 | 2.1684e-19 | 匹配 | — |
| m42 | product-e | Photochemical ozone formation, human health | 110.668485 | 110.668485 | 0 | 匹配 | — |
| m42 | product-e | Acidification | 107.924781 | 107.924781 | -1.42109e-14 | 匹配 | — |
| m42 | product-e | Eutrophication, terrestrial | 452.583716 | 452.583716 | -5.68434e-14 | 匹配 | — |
| m42 | product-e | Eutrophication, marine | 41.32748 | 41.32748 | -7.10543e-15 | 匹配 | — |
| m42 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m42 | product-e | Ionising radiation, human health | 82.683114 | 82.683114 | 0 | 匹配 | — |
| m42 | product-e | Ecotoxicity, freshwater - inorganics | 6.190196 | 6.190196 | 0 | 匹配 | — |
| m42 | product-e | Ecotoxicity, freshwater - organics | 24.174146 | 24.174146 | 0 | 匹配 | — |
| m43 | product-e | Human toxicity, cancer - inorganics | 3.96352e-07 | 3.96352e-07 | -5.29396e-23 | 匹配 | — |
| m43 | product-e | Ecotoxicity, freshwater | 30.308648 | 30.308648 | -3.55271e-15 | 匹配 | — |
| m43 | product-e | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Human toxicity, cancer | 3.96352e-07 | 3.96352e-07 | -5.29396e-23 | 匹配 | — |
| m43 | product-e | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Climate change (total) | 192281.378009 | 192281.378009 | 0 | 匹配 | — |
| m43 | product-e | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Human toxicity, non-cancer | 4.76792e-05 | 4.76792e-05 | 0 | 匹配 | — |
| m43 | product-e | Climate change - fossil | 192281.378009 | 192281.378009 | 0 | 匹配 | — |
| m43 | product-e | Human toxicity, non-cancer - organics | 6.64125e-07 | 6.64125e-07 | -2.11758e-22 | 匹配 | — |
| m43 | product-e | Human toxicity, non-cancer - inorganics | 4.70151e-05 | 4.70151e-05 | 0 | 匹配 | — |
| m43 | product-e | Resource use, fossils | 212999.311835 | 212999.311835 | -2.91038e-11 | 匹配 | — |
| m43 | product-e | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Water use (AWARE) | 2423.693872 | 2423.693872 | -1.36424e-12 | 匹配 | — |
| m43 | product-e | Land use | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Particulate matter | 0.001867 | 0.001867 | 2.1684e-19 | 匹配 | — |
| m43 | product-e | Photochemical ozone formation, human health | 110.474068 | 110.474068 | 0 | 匹配 | — |
| m43 | product-e | Acidification | 107.767552 | 107.767552 | 0 | 匹配 | — |
| m43 | product-e | Eutrophication, terrestrial | 451.775337 | 451.775337 | 0 | 匹配 | — |
| m43 | product-e | Eutrophication, marine | 41.253663 | 41.253663 | 0 | 匹配 | — |
| m43 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m43 | product-e | Ionising radiation, human health | 82.422088 | 82.422088 | 1.42109e-14 | 匹配 | — |
| m43 | product-e | Ecotoxicity, freshwater - inorganics | 6.170747 | 6.170747 | 0 | 匹配 | — |
| m43 | product-e | Ecotoxicity, freshwater - organics | 24.137901 | 24.137901 | -3.55271e-15 | 匹配 | — |
| m44 | product-e | Human toxicity, cancer - inorganics | 1.17011e-05 | 1.17011e-05 | -1.69407e-21 | 匹配 | — |
| m44 | product-e | Ecotoxicity, freshwater | 17654.552446 | 17654.552446 | -3.63798e-12 | 匹配 | — |
| m44 | product-e | Climate change - land use and land use change | 0.001622 | 0.001622 | 0 | 匹配 | — |
| m44 | product-e | Human toxicity, cancer | 1.93563e-05 | 1.93563e-05 | 3.38813e-21 | 匹配 | — |
| m44 | product-e | Human toxicity, cancer - organics | 7.65513e-06 | 7.65513e-06 | -1.69407e-21 | 匹配 | — |
| m44 | product-e | Climate change (total) | 1.31058e+07 | 1.31058e+07 | 3.72529e-09 | 匹配 | — |
| m44 | product-e | Climate change - biogenic | 100411.762592 | 100411.762592 | 0 | 匹配 | — |
| m44 | product-e | Human toxicity, non-cancer | 0.002313 | 0.002313 | -4.33681e-19 | 匹配 | — |
| m44 | product-e | Climate change - fossil | 1.30054e+07 | 1.30054e+07 | 3.72529e-09 | 匹配 | — |
| m44 | product-e | Human toxicity, non-cancer - organics | 0.001033 | 0.001033 | -2.1684e-19 | 匹配 | — |
| m44 | product-e | Human toxicity, non-cancer - inorganics | 0.00128 | 0.00128 | -2.1684e-19 | 匹配 | — |
| m44 | product-e | Resource use, fossils | 3.19096e+08 | 3.19096e+08 | 5.96046e-08 | 匹配 | — |
| m44 | product-e | Resource use, minerals and metals | 0.08576 | 0.08576 | 0 | 匹配 | — |
| m44 | product-e | Water use (AWARE) | 4.4468e+06 | 4.4468e+06 | 0 | 匹配 | — |
| m44 | product-e | Land use | 269.666481 | 269.666481 | 0 | 匹配 | — |
| m44 | product-e | Eutrophication, freshwater | 0.009592 | 0.009592 | 0 | 匹配 | — |
| m44 | product-e | Particulate matter | 0.232879 | 0.232879 | 0 | 匹配 | — |
| m44 | product-e | Photochemical ozone formation, human health | 17978.815377 | 17978.815377 | -1.09139e-11 | 匹配 | — |
| m44 | product-e | Acidification | 23230.26199 | 23230.26199 | -3.63798e-12 | 匹配 | — |
| m44 | product-e | Eutrophication, terrestrial | 68775.713381 | 68775.713381 | 0 | 匹配 | — |
| m44 | product-e | Eutrophication, marine | 6280.951132 | 6280.951132 | 0 | 匹配 | — |
| m44 | product-e | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m44 | product-e | Ionising radiation, human health | 1.63363e+06 | 1.63363e+06 | -2.32831e-10 | 匹配 | — |
| m44 | product-e | Ecotoxicity, freshwater - inorganics | 5145.290909 | 5145.290909 | 1.81899e-12 | 匹配 | — |
| m44 | product-e | Ecotoxicity, freshwater - organics | 12509.261538 | 12509.261538 | 3.63798e-12 | 匹配 | — |
| m45 | product-f | Human toxicity, cancer - inorganics | 7.91512e-06 | 7.91512e-06 | 0 | 匹配 | — |
| m45 | product-f | Ecotoxicity, freshwater | 22848.883573 | 22848.883573 | -1.45519e-11 | 匹配 | — |
| m45 | product-f | Climate change - land use and land use change | 0.001011 | 0.001011 | 0 | 匹配 | — |
| m45 | product-f | Human toxicity, cancer | 1.27128e-05 | 1.27128e-05 | 1.69407e-21 | 匹配 | — |
| m45 | product-f | Human toxicity, cancer - organics | 4.79768e-06 | 4.79768e-06 | 1.69407e-21 | 匹配 | — |
| m45 | product-f | Climate change (total) | 547552.97986 | 547552.97986 | -2.32831e-10 | 匹配 | — |
| m45 | product-f | Climate change - biogenic | 116.649068 | 116.649068 | 2.84217e-14 | 匹配 | — |
| m45 | product-f | Human toxicity, non-cancer | 0.000953 | 0.000953 | 0 | 匹配 | — |
| m45 | product-f | Climate change - fossil | 547436.329781 | 547436.329781 | -1.16415e-10 | 匹配 | — |
| m45 | product-f | Human toxicity, non-cancer - organics | 2.23843e-05 | 2.23843e-05 | 3.38813e-21 | 匹配 | — |
| m45 | product-f | Human toxicity, non-cancer - inorganics | 0.000931 | 0.000931 | -1.0842e-19 | 匹配 | — |
| m45 | product-f | Resource use, fossils | 5.37512e+06 | 5.37512e+06 | 9.31323e-10 | 匹配 | — |
| m45 | product-f | Resource use, minerals and metals | 0.030996 | 0.030996 | 0 | 匹配 | — |
| m45 | product-f | Water use (AWARE) | 1.20687e+06 | 1.20687e+06 | -2.32831e-10 | 匹配 | — |
| m45 | product-f | Land use | 127.6567 | 127.6567 | 0 | 匹配 | — |
| m45 | product-f | Eutrophication, freshwater | 0.005979 | 0.005979 | -1.73472e-18 | 匹配 | — |
| m45 | product-f | Particulate matter | 0.012864 | 0.012864 | -3.46945e-18 | 匹配 | — |
| m45 | product-f | Photochemical ozone formation, human health | 4500.744934 | 4500.744934 | 9.09495e-13 | 匹配 | — |
| m45 | product-f | Acidification | 3847.556562 | 3847.556562 | 9.09495e-13 | 匹配 | — |
| m45 | product-f | Eutrophication, terrestrial | 17477.615924 | 17477.615924 | 0 | 匹配 | — |
| m45 | product-f | Eutrophication, marine | 1596.443491 | 1596.443491 | -2.27374e-13 | 匹配 | — |
| m45 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m45 | product-f | Ionising radiation, human health | 1509.794251 | 1509.794251 | 0 | 匹配 | — |
| m45 | product-f | Ecotoxicity, freshwater - inorganics | 22156.692711 | 22156.692711 | -1.09139e-11 | 匹配 | — |
| m45 | product-f | Ecotoxicity, freshwater - organics | 692.190862 | 692.190862 | 0 | 匹配 | — |
| m46 | product-f | Human toxicity, cancer - inorganics | 7.89318e-08 | 7.89318e-08 | 1.32349e-23 | 匹配 | — |
| m46 | product-f | Ecotoxicity, freshwater | 411.691198 | 411.691198 | 0 | 匹配 | — |
| m46 | product-f | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Human toxicity, cancer | 7.89318e-08 | 7.89318e-08 | 1.32349e-23 | 匹配 | — |
| m46 | product-f | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Climate change (total) | 47538.356622 | 47538.356622 | 7.27596e-12 | 匹配 | — |
| m46 | product-f | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Human toxicity, non-cancer | 1.345e-05 | 1.345e-05 | 3.38813e-21 | 匹配 | — |
| m46 | product-f | Climate change - fossil | 47538.356622 | 47538.356622 | 7.27596e-12 | 匹配 | — |
| m46 | product-f | Human toxicity, non-cancer - organics | 4.0871e-06 | 4.0871e-06 | -8.47033e-22 | 匹配 | — |
| m46 | product-f | Human toxicity, non-cancer - inorganics | 9.36285e-06 | 9.36285e-06 | 1.69407e-21 | 匹配 | — |
| m46 | product-f | Resource use, fossils | 623837.557923 | 623837.557923 | 1.16415e-10 | 匹配 | — |
| m46 | product-f | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Water use (AWARE) | 593.732263 | 593.732263 | -6.82121e-13 | 匹配 | — |
| m46 | product-f | Land use | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Particulate matter | 0.006845 | 0.006845 | -8.67362e-19 | 匹配 | — |
| m46 | product-f | Photochemical ozone formation, human health | 944.206826 | 944.206826 | -1.13687e-13 | 匹配 | — |
| m46 | product-f | Acidification | 816.650085 | 816.650085 | -1.13687e-13 | 匹配 | — |
| m46 | product-f | Eutrophication, terrestrial | 3772.998757 | 3772.998757 | 0 | 匹配 | — |
| m46 | product-f | Eutrophication, marine | 344.529699 | 344.529699 | -5.68434e-14 | 匹配 | — |
| m46 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m46 | product-f | Ionising radiation, human health | 16.414005 | 16.414005 | 7.10543e-15 | 匹配 | — |
| m46 | product-f | Ecotoxicity, freshwater - inorganics | 2.017729 | 2.017729 | 4.44089e-16 | 匹配 | — |
| m46 | product-f | Ecotoxicity, freshwater - organics | 409.673469 | 409.673469 | 5.68434e-14 | 匹配 | — |
| m47 | product-f | Human toxicity, cancer - inorganics | 2.09985e-09 | 2.09985e-09 | 0 | 匹配 | — |
| m47 | product-f | Ecotoxicity, freshwater | 5.433281 | 5.433281 | 1.77636e-15 | 匹配 | — |
| m47 | product-f | Climate change - land use and land use change | 4.90959e-09 | 4.90959e-09 | 0 | 匹配 | — |
| m47 | product-f | Human toxicity, cancer | 2.12256e-09 | 2.12256e-09 | 0 | 匹配 | — |
| m47 | product-f | Human toxicity, cancer - organics | 2.27081e-11 | 2.27081e-11 | 0 | 匹配 | — |
| m47 | product-f | Climate change (total) | 878.370986 | 878.370986 | -3.41061e-13 | 匹配 | — |
| m47 | product-f | Climate change - biogenic | 2.215095 | 2.215095 | 4.44089e-16 | 匹配 | — |
| m47 | product-f | Human toxicity, non-cancer | 3.17071e-07 | 3.17071e-07 | -5.29396e-23 | 匹配 | — |
| m47 | product-f | Climate change - fossil | 876.155891 | 876.155891 | -3.41061e-13 | 匹配 | — |
| m47 | product-f | Human toxicity, non-cancer - organics | 6.79223e-08 | 6.79223e-08 | -2.64698e-23 | 匹配 | — |
| m47 | product-f | Human toxicity, non-cancer - inorganics | 2.49149e-07 | 2.49149e-07 | -5.29396e-23 | 匹配 | — |
| m47 | product-f | Resource use, fossils | 9260.200738 | 9260.200738 | 0 | 匹配 | — |
| m47 | product-f | Resource use, minerals and metals | 1.40458e-07 | 1.40458e-07 | -2.64698e-23 | 匹配 | — |
| m47 | product-f | Water use (AWARE) | 32.242477 | 32.242477 | 0 | 匹配 | — |
| m47 | product-f | Land use | 0.000561 | 0.000561 | 0 | 匹配 | — |
| m47 | product-f | Eutrophication, freshwater | 2.87998e-08 | 2.87998e-08 | 0 | 匹配 | — |
| m47 | product-f | Particulate matter | 0.000227 | 0.000227 | 5.42101e-20 | 匹配 | — |
| m47 | product-f | Photochemical ozone formation, human health | 7.745023 | 7.745023 | 8.88178e-16 | 匹配 | — |
| m47 | product-f | Acidification | 6.262744 | 6.262744 | 0 | 匹配 | — |
| m47 | product-f | Eutrophication, terrestrial | 29.794642 | 29.794642 | 0 | 匹配 | — |
| m47 | product-f | Eutrophication, marine | 2.720686 | 2.720686 | -4.44089e-16 | 匹配 | — |
| m47 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m47 | product-f | Ionising radiation, human health | 0.43471 | 0.43471 | 0 | 匹配 | — |
| m47 | product-f | Ecotoxicity, freshwater - inorganics | 0.098956 | 0.098956 | 0 | 匹配 | — |
| m47 | product-f | Ecotoxicity, freshwater - organics | 5.334324 | 5.334324 | 0 | 匹配 | — |
| m48 | product-f | Human toxicity, cancer - inorganics | 9.00596e-07 | 9.00596e-07 | 0 | 匹配 | — |
| m48 | product-f | Ecotoxicity, freshwater | 16178.911687 | 16178.911687 | 0 | 匹配 | — |
| m48 | product-f | Climate change - land use and land use change | 0.000458 | 0.000458 | 0 | 匹配 | — |
| m48 | product-f | Human toxicity, cancer | 3.01913e-06 | 3.01913e-06 | 8.47033e-22 | 匹配 | — |
| m48 | product-f | Human toxicity, cancer - organics | 2.11853e-06 | 2.11853e-06 | 4.23516e-22 | 匹配 | — |
| m48 | product-f | Climate change (total) | 1.57766e+07 | 1.57766e+07 | 0 | 匹配 | — |
| m48 | product-f | Climate change - biogenic | 206655.057128 | 206655.057128 | -2.91038e-11 | 匹配 | — |
| m48 | product-f | Human toxicity, non-cancer | 0.00154 | 0.00154 | 2.1684e-19 | 匹配 | — |
| m48 | product-f | Climate change - fossil | 1.55699e+07 | 1.55699e+07 | -1.86265e-09 | 匹配 | — |
| m48 | product-f | Human toxicity, non-cancer - organics | 0.001427 | 0.001427 | 2.1684e-19 | 匹配 | — |
| m48 | product-f | Human toxicity, non-cancer - inorganics | 0.000113 | 0.000113 | 0 | 匹配 | — |
| m48 | product-f | Resource use, fossils | 1.74019e+08 | 1.74019e+08 | -2.98023e-08 | 匹配 | — |
| m48 | product-f | Resource use, minerals and metals | 0.013104 | 0.013104 | -1.73472e-18 | 匹配 | — |
| m48 | product-f | Water use (AWARE) | 1.99028e+06 | 1.99028e+06 | 0 | 匹配 | — |
| m48 | product-f | Land use | 52.364345 | 52.364345 | 1.42109e-14 | 匹配 | — |
| m48 | product-f | Eutrophication, freshwater | 0.002687 | 0.002687 | 0 | 匹配 | — |
| m48 | product-f | Particulate matter | 0.447294 | 0.447294 | 0 | 匹配 | — |
| m48 | product-f | Photochemical ozone formation, human health | 21244.54412 | 21244.54412 | -3.63798e-12 | 匹配 | — |
| m48 | product-f | Acidification | 39372.837019 | 39372.837019 | 0 | 匹配 | — |
| m48 | product-f | Eutrophication, terrestrial | 80302.35683 | 80302.35683 | -1.45519e-11 | 匹配 | — |
| m48 | product-f | Eutrophication, marine | 7332.959034 | 7332.959034 | 9.09495e-13 | 匹配 | — |
| m48 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m48 | product-f | Ionising radiation, human health | 4.579864 | 4.579864 | -8.88178e-16 | 匹配 | — |
| m48 | product-f | Ecotoxicity, freshwater - inorganics | 2496.996838 | 2496.996838 | 4.54747e-13 | 匹配 | — |
| m48 | product-f | Ecotoxicity, freshwater - organics | 13681.914849 | 13681.914849 | -1.81899e-12 | 匹配 | — |
| m49 | product-f | Human toxicity, cancer - inorganics | 1.14059e-06 | 1.14059e-06 | 0 | 匹配 | — |
| m49 | product-f | Ecotoxicity, freshwater | 20490.249843 | 20490.249843 | 0 | 匹配 | — |
| m49 | product-f | Climate change - land use and land use change | 0.00058 | 0.00058 | 0 | 匹配 | — |
| m49 | product-f | Human toxicity, cancer | 3.82366e-06 | 3.82366e-06 | 8.47033e-22 | 匹配 | — |
| m49 | product-f | Human toxicity, cancer - organics | 2.68308e-06 | 2.68308e-06 | 4.23516e-22 | 匹配 | — |
| m49 | product-f | Climate change (total) | 1.99807e+07 | 1.99807e+07 | 0 | 匹配 | — |
| m49 | product-f | Climate change - biogenic | 261724.263901 | 261724.263901 | 2.91038e-11 | 匹配 | — |
| m49 | product-f | Human toxicity, non-cancer | 0.00195 | 0.00195 | -2.1684e-19 | 匹配 | — |
| m49 | product-f | Climate change - fossil | 1.9719e+07 | 1.9719e+07 | -3.72529e-09 | 匹配 | — |
| m49 | product-f | Human toxicity, non-cancer - organics | 0.001807 | 0.001807 | -2.1684e-19 | 匹配 | — |
| m49 | product-f | Human toxicity, non-cancer - inorganics | 0.000143 | 0.000143 | -5.42101e-20 | 匹配 | — |
| m49 | product-f | Resource use, fossils | 2.20391e+08 | 2.20391e+08 | 2.98023e-08 | 匹配 | — |
| m49 | product-f | Resource use, minerals and metals | 0.016596 | 0.016596 | -3.46945e-18 | 匹配 | — |
| m49 | product-f | Water use (AWARE) | 2.52065e+06 | 2.52065e+06 | 0 | 匹配 | — |
| m49 | product-f | Land use | 66.318337 | 66.318337 | 1.42109e-14 | 匹配 | — |
| m49 | product-f | Eutrophication, freshwater | 0.003403 | 0.003403 | -4.33681e-19 | 匹配 | — |
| m49 | product-f | Particulate matter | 0.566489 | 0.566489 | 1.11022e-16 | 匹配 | — |
| m49 | product-f | Photochemical ozone formation, human health | 26905.7663 | 26905.7663 | 7.27596e-12 | 匹配 | — |
| m49 | product-f | Acidification | 49864.866264 | 49864.866264 | -7.27596e-12 | 匹配 | — |
| m49 | product-f | Eutrophication, terrestrial | 101701.238397 | 101701.238397 | 1.45519e-11 | 匹配 | — |
| m49 | product-f | Eutrophication, marine | 9287.037695 | 9287.037695 | 0 | 匹配 | — |
| m49 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m49 | product-f | Ionising radiation, human health | 5.800301 | 5.800301 | 0 | 匹配 | — |
| m49 | product-f | Ecotoxicity, freshwater - inorganics | 3162.393741 | 3162.393741 | 0 | 匹配 | — |
| m49 | product-f | Ecotoxicity, freshwater - organics | 17327.856102 | 17327.856102 | 0 | 匹配 | — |
| m5 | product-a | Human toxicity, cancer - inorganics | 3.46866e-06 | 3.46866e-06 | -8.47033e-22 | 匹配 | — |
| m5 | product-a | Ecotoxicity, freshwater | 12613.264971 | 12613.264971 | 9.09495e-12 | 匹配 | — |
| m5 | product-a | Climate change - land use and land use change | 0.000392 | 0.000392 | 1.0842e-19 | 匹配 | — |
| m5 | product-a | Human toxicity, cancer | 5.3259e-06 | 5.3259e-06 | -8.47033e-22 | 匹配 | — |
| m5 | product-a | Human toxicity, cancer - organics | 1.85725e-06 | 1.85725e-06 | 0 | 匹配 | — |
| m5 | product-a | Climate change (total) | 224910.040632 | 224910.040632 | -8.73115e-11 | 匹配 | — |
| m5 | product-a | Climate change - biogenic | 45.173255 | 45.173255 | -7.10543e-15 | 匹配 | — |
| m5 | product-a | Human toxicity, non-cancer | 0.000382 | 0.000382 | -2.1684e-19 | 匹配 | — |
| m5 | product-a | Climate change - fossil | 224864.866984 | 224864.866984 | -8.73115e-11 | 匹配 | — |
| m5 | product-a | Human toxicity, non-cancer - organics | 9.54577e-06 | 9.54577e-06 | 0 | 匹配 | — |
| m5 | product-a | Human toxicity, non-cancer - inorganics | 0.000373 | 0.000373 | -5.42101e-20 | 匹配 | — |
| m5 | product-a | Resource use, fossils | 2.50357e+06 | 2.50357e+06 | 0 | 匹配 | — |
| m5 | product-a | Resource use, minerals and metals | 0.020013 | 0.020013 | 3.46945e-18 | 匹配 | — |
| m5 | product-a | Water use (AWARE) | 466854.185771 | 466854.185771 | -5.82077e-11 | 匹配 | — |
| m5 | product-a | Land use | 48.305941 | 48.305941 | 1.42109e-14 | 匹配 | — |
| m5 | product-a | Eutrophication, freshwater | 0.002315 | 0.002315 | 4.33681e-19 | 匹配 | — |
| m5 | product-a | Particulate matter | 0.005809 | 0.005809 | 8.67362e-19 | 匹配 | — |
| m5 | product-a | Photochemical ozone formation, human health | 1799.476016 | 1799.476016 | 2.27374e-13 | 匹配 | — |
| m5 | product-a | Acidification | 1587.547081 | 1587.547081 | 0 | 匹配 | — |
| m5 | product-a | Eutrophication, terrestrial | 6968.851216 | 6968.851216 | 9.09495e-13 | 匹配 | — |
| m5 | product-a | Eutrophication, marine | 636.543949 | 636.543949 | 2.27374e-13 | 匹配 | — |
| m5 | product-a | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m5 | product-a | Ionising radiation, human health | 544.40499 | 544.40499 | 0 | 匹配 | — |
| m5 | product-a | Ecotoxicity, freshwater - inorganics | 12284.333364 | 12284.333364 | 7.27596e-12 | 匹配 | — |
| m5 | product-a | Ecotoxicity, freshwater - organics | 328.931607 | 328.931607 | 0 | 匹配 | — |
| m50 | product-f | Human toxicity, cancer - inorganics | 1.36783e-06 | 1.36783e-06 | -2.11758e-22 | 匹配 | — |
| m50 | product-f | Ecotoxicity, freshwater | 24572.703239 | 24572.703239 | -1.45519e-11 | 匹配 | — |
| m50 | product-f | Climate change - land use and land use change | 0.000696 | 0.000696 | 0 | 匹配 | — |
| m50 | product-f | Human toxicity, cancer | 4.58548e-06 | 4.58548e-06 | 8.47033e-22 | 匹配 | — |
| m50 | product-f | Human toxicity, cancer - organics | 3.21765e-06 | 3.21765e-06 | 0 | 匹配 | — |
| m50 | product-f | Climate change (total) | 2.39616e+07 | 2.39616e+07 | 0 | 匹配 | — |
| m50 | product-f | Climate change - biogenic | 313869.899912 | 313869.899912 | -5.82077e-11 | 匹配 | — |
| m50 | product-f | Human toxicity, non-cancer | 0.002338 | 0.002338 | 8.67362e-19 | 匹配 | — |
| m50 | product-f | Climate change - fossil | 2.36478e+07 | 2.36478e+07 | 0 | 匹配 | — |
| m50 | product-f | Human toxicity, non-cancer - organics | 0.002167 | 0.002167 | 8.67362e-19 | 匹配 | — |
| m50 | product-f | Human toxicity, non-cancer - inorganics | 0.000171 | 0.000171 | -5.42101e-20 | 匹配 | — |
| m50 | product-f | Resource use, fossils | 2.64301e+08 | 2.64301e+08 | 0 | 匹配 | — |
| m50 | product-f | Resource use, minerals and metals | 0.019902 | 0.019902 | 3.46945e-18 | 匹配 | — |
| m50 | product-f | Water use (AWARE) | 3.02286e+06 | 3.02286e+06 | 4.65661e-10 | 匹配 | — |
| m50 | product-f | Land use | 79.531525 | 79.531525 | 0 | 匹配 | — |
| m50 | product-f | Eutrophication, freshwater | 0.004081 | 0.004081 | -8.67362e-19 | 匹配 | — |
| m50 | product-f | Particulate matter | 0.679355 | 0.679355 | 0 | 匹配 | — |
| m50 | product-f | Photochemical ozone formation, human health | 32266.439686 | 32266.439686 | 1.09139e-11 | 匹配 | — |
| m50 | product-f | Acidification | 59799.883855 | 59799.883855 | -1.45519e-11 | 匹配 | — |
| m50 | product-f | Eutrophication, terrestrial | 121964.074101 | 121964.074101 | -1.45519e-11 | 匹配 | — |
| m50 | product-f | Eutrophication, marine | 11137.376215 | 11137.376215 | 0 | 匹配 | — |
| m50 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m50 | product-f | Ionising radiation, human health | 6.955946 | 6.955946 | -2.66454e-15 | 匹配 | — |
| m50 | product-f | Ecotoxicity, freshwater - inorganics | 3792.465369 | 3792.465369 | 4.54747e-13 | 匹配 | — |
| m50 | product-f | Ecotoxicity, freshwater - organics | 20780.23787 | 20780.23787 | -7.27596e-12 | 匹配 | — |
| m51 | product-f | Human toxicity, cancer - inorganics | 1.75147e-06 | 1.75147e-06 | 0 | 匹配 | — |
| m51 | product-f | Ecotoxicity, freshwater | 31464.56515 | 31464.56515 | 0 | 匹配 | — |
| m51 | product-f | Climate change - land use and land use change | 0.000891 | 0.000891 | 0 | 匹配 | — |
| m51 | product-f | Human toxicity, cancer | 5.87157e-06 | 5.87157e-06 | -8.47033e-22 | 匹配 | — |
| m51 | product-f | Human toxicity, cancer - organics | 4.1201e-06 | 4.1201e-06 | 0 | 匹配 | — |
| m51 | product-f | Climate change (total) | 3.06821e+07 | 3.06821e+07 | -7.45058e-09 | 匹配 | — |
| m51 | product-f | Climate change - biogenic | 401900.426595 | 401900.426595 | 0 | 匹配 | — |
| m51 | product-f | Human toxicity, non-cancer | 0.002994 | 0.002994 | 8.67362e-19 | 匹配 | — |
| m51 | product-f | Climate change - fossil | 3.02802e+07 | 3.02802e+07 | -7.45058e-09 | 匹配 | — |
| m51 | product-f | Human toxicity, non-cancer - organics | 0.002775 | 0.002775 | 0 | 匹配 | — |
| m51 | product-f | Human toxicity, non-cancer - inorganics | 0.00022 | 0.00022 | 0 | 匹配 | — |
| m51 | product-f | Resource use, fossils | 3.38429e+08 | 3.38429e+08 | -1.19209e-07 | 匹配 | — |
| m51 | product-f | Resource use, minerals and metals | 0.025484 | 0.025484 | -3.46945e-18 | 匹配 | — |
| m51 | product-f | Water use (AWARE) | 3.87068e+06 | 3.87068e+06 | 9.31323e-10 | 匹配 | — |
| m51 | product-f | Land use | 101.837588 | 101.837588 | 1.42109e-14 | 匹配 | — |
| m51 | product-f | Eutrophication, freshwater | 0.005225 | 0.005225 | -8.67362e-19 | 匹配 | — |
| m51 | product-f | Particulate matter | 0.869893 | 0.869893 | 3.33067e-16 | 匹配 | — |
| m51 | product-f | Photochemical ozone formation, human health | 41316.15003 | 41316.15003 | 0 | 匹配 | — |
| m51 | product-f | Acidification | 76571.849797 | 76571.849797 | 0 | 匹配 | — |
| m51 | product-f | Eutrophication, terrestrial | 156171.118748 | 156171.118748 | 0 | 匹配 | — |
| m51 | product-f | Eutrophication, marine | 14261.056104 | 14261.056104 | 1.81899e-12 | 匹配 | — |
| m51 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m51 | product-f | Ionising radiation, human health | 8.906867 | 8.906867 | 0 | 匹配 | — |
| m51 | product-f | Ecotoxicity, freshwater - inorganics | 4856.131314 | 4856.131314 | 0 | 匹配 | — |
| m51 | product-f | Ecotoxicity, freshwater - organics | 26608.433836 | 26608.433836 | 0 | 匹配 | — |
| m52 | product-f | Human toxicity, cancer - inorganics | 1.56955e-06 | 1.56955e-06 | 0 | 匹配 | — |
| m52 | product-f | Ecotoxicity, freshwater | 28196.374351 | 28196.374351 | 2.18279e-11 | 匹配 | — |
| m52 | product-f | Climate change - land use and land use change | 0.000798 | 0.000798 | 0 | 匹配 | — |
| m52 | product-f | Human toxicity, cancer | 5.26169e-06 | 5.26169e-06 | 0 | 匹配 | — |
| m52 | product-f | Human toxicity, cancer - organics | 3.69215e-06 | 3.69215e-06 | -4.23516e-22 | 匹配 | — |
| m52 | product-f | Climate change (total) | 2.74952e+07 | 2.74952e+07 | -7.45058e-09 | 匹配 | — |
| m52 | product-f | Climate change - biogenic | 360155.458247 | 360155.458247 | -1.16415e-10 | 匹配 | — |
| m52 | product-f | Human toxicity, non-cancer | 0.002683 | 0.002683 | 4.33681e-19 | 匹配 | — |
| m52 | product-f | Climate change - fossil | 2.7135e+07 | 2.7135e+07 | -7.45058e-09 | 匹配 | — |
| m52 | product-f | Human toxicity, non-cancer - organics | 0.002486 | 0.002486 | -4.33681e-19 | 匹配 | — |
| m52 | product-f | Human toxicity, non-cancer - inorganics | 0.000197 | 0.000197 | -5.42101e-20 | 匹配 | — |
| m52 | product-f | Resource use, fossils | 3.03277e+08 | 3.03277e+08 | 0 | 匹配 | — |
| m52 | product-f | Resource use, minerals and metals | 0.022837 | 0.022837 | 0 | 匹配 | — |
| m52 | product-f | Water use (AWARE) | 3.46864e+06 | 3.46864e+06 | 0 | 匹配 | — |
| m52 | product-f | Land use | 91.259827 | 91.259827 | 1.42109e-14 | 匹配 | — |
| m52 | product-f | Eutrophication, freshwater | 0.004683 | 0.004683 | -8.67362e-19 | 匹配 | — |
| m52 | product-f | Particulate matter | 0.779538 | 0.779538 | -1.11022e-16 | 匹配 | — |
| m52 | product-f | Photochemical ozone formation, human health | 37024.685624 | 37024.685624 | 1.45519e-11 | 匹配 | — |
| m52 | product-f | Acidification | 68618.413486 | 68618.413486 | 0 | 匹配 | — |
| m52 | product-f | Eutrophication, terrestrial | 139949.79133 | 139949.79133 | 0 | 匹配 | — |
| m52 | product-f | Eutrophication, marine | 12779.775428 | 12779.775428 | -1.81899e-12 | 匹配 | — |
| m52 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m52 | product-f | Ionising radiation, human health | 7.98172 | 7.98172 | 1.77636e-15 | 匹配 | — |
| m52 | product-f | Ecotoxicity, freshwater - inorganics | 4351.730138 | 4351.730138 | -9.09495e-13 | 匹配 | — |
| m52 | product-f | Ecotoxicity, freshwater - organics | 23844.644213 | 23844.644213 | 3.63798e-12 | 匹配 | — |
| m53 | product-f | Human toxicity, cancer - inorganics | 8.23204e-06 | 8.23204e-06 | 0 | 匹配 | — |
| m53 | product-f | Ecotoxicity, freshwater | 23308.415091 | 23308.415091 | -3.63798e-12 | 匹配 | — |
| m53 | product-f | Climate change - land use and land use change | 0.001011 | 0.001011 | -4.33681e-19 | 匹配 | — |
| m53 | product-f | Human toxicity, cancer | 1.303e-05 | 1.303e-05 | -1.69407e-21 | 匹配 | — |
| m53 | product-f | Human toxicity, cancer - organics | 4.79797e-06 | 4.79797e-06 | -1.69407e-21 | 匹配 | — |
| m53 | product-f | Climate change (total) | 646156.116659 | 646156.116659 | -3.49246e-10 | 匹配 | — |
| m53 | product-f | Climate change - biogenic | 145.27841 | 145.27841 | 0 | 匹配 | — |
| m53 | product-f | Human toxicity, non-cancer | 0.000996 | 0.000996 | 0 | 匹配 | — |
| m53 | product-f | Climate change - fossil | 646010.837238 | 646010.837238 | -2.32831e-10 | 匹配 | — |
| m53 | product-f | Human toxicity, non-cancer - organics | 2.73766e-05 | 2.73766e-05 | -3.38813e-21 | 匹配 | — |
| m53 | product-f | Human toxicity, non-cancer - inorganics | 0.000968 | 0.000968 | 0 | 匹配 | — |
| m53 | product-f | Resource use, fossils | 6.18986e+06 | 6.18986e+06 | 0 | 匹配 | — |
| m53 | product-f | Resource use, minerals and metals | 0.030998 | 0.030998 | -6.93889e-18 | 匹配 | — |
| m53 | product-f | Water use (AWARE) | 1.20879e+06 | 1.20879e+06 | -4.65661e-10 | 匹配 | — |
| m53 | product-f | Land use | 127.663955 | 127.663955 | -2.84217e-14 | 匹配 | — |
| m53 | product-f | Eutrophication, freshwater | 0.005979 | 0.005979 | -1.73472e-18 | 匹配 | — |
| m53 | product-f | Particulate matter | 0.021372 | 0.021372 | 0 | 匹配 | — |
| m53 | product-f | Photochemical ozone formation, human health | 5510.001215 | 5510.001215 | 0 | 匹配 | — |
| m53 | product-f | Acidification | 4721.171849 | 4721.171849 | 0 | 匹配 | — |
| m53 | product-f | Eutrophication, terrestrial | 21502.277186 | 21502.277186 | 0 | 匹配 | — |
| m53 | product-f | Eutrophication, marine | 1963.953665 | 1963.953665 | 0 | 匹配 | — |
| m53 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m53 | product-f | Ionising radiation, human health | 1575.673018 | 1575.673018 | 2.27374e-13 | 匹配 | — |
| m53 | product-f | Ecotoxicity, freshwater - inorganics | 22162.943337 | 22162.943337 | -7.27596e-12 | 匹配 | — |
| m53 | product-f | Ecotoxicity, freshwater - organics | 1145.471754 | 1145.471754 | -4.54747e-13 | 匹配 | — |
| m54 | product-f | Human toxicity, cancer - inorganics | 2.35889e-07 | 2.35889e-07 | 2.64698e-23 | 匹配 | — |
| m54 | product-f | Ecotoxicity, freshwater | 42.407039 | 42.407039 | 1.42109e-14 | 匹配 | — |
| m54 | product-f | Climate change - land use and land use change | 5.85451e-08 | 5.85451e-08 | 0 | 匹配 | — |
| m54 | product-f | Human toxicity, cancer | 2.36159e-07 | 2.36159e-07 | 0 | 匹配 | — |
| m54 | product-f | Human toxicity, cancer - organics | 2.70787e-10 | 2.70787e-10 | 0 | 匹配 | — |
| m54 | product-f | Climate change (total) | 50186.40919 | 50186.40919 | -1.45519e-11 | 匹配 | — |
| m54 | product-f | Climate change - biogenic | 26.414246 | 26.414246 | 0 | 匹配 | — |
| m54 | product-f | Human toxicity, non-cancer | 2.8819e-05 | 2.8819e-05 | 0 | 匹配 | — |
| m54 | product-f | Climate change - fossil | 50159.994944 | 50159.994944 | -1.45519e-11 | 匹配 | — |
| m54 | product-f | Human toxicity, non-cancer - organics | 8.3723e-07 | 8.3723e-07 | -2.11758e-22 | 匹配 | — |
| m54 | product-f | Human toxicity, non-cancer - inorganics | 2.79817e-05 | 2.79817e-05 | 3.38813e-21 | 匹配 | — |
| m54 | product-f | Resource use, fossils | 181642.918333 | 181642.918333 | 0 | 匹配 | — |
| m54 | product-f | Resource use, minerals and metals | 1.67491e-06 | 1.67491e-06 | -2.11758e-22 | 匹配 | — |
| m54 | product-f | Water use (AWARE) | 1292.21541 | 1292.21541 | 4.54747e-13 | 匹配 | — |
| m54 | product-f | Land use | 0.006693 | 0.006693 | 1.73472e-18 | 匹配 | — |
| m54 | product-f | Eutrophication, freshwater | 3.43428e-07 | 3.43428e-07 | 5.29396e-23 | 匹配 | — |
| m54 | product-f | Particulate matter | 0.001435 | 0.001435 | -2.1684e-19 | 匹配 | — |
| m54 | product-f | Photochemical ozone formation, human health | 57.304432 | 57.304432 | -1.42109e-14 | 匹配 | — |
| m54 | product-f | Acidification | 50.702458 | 50.702458 | 7.10543e-15 | 匹配 | — |
| m54 | product-f | Eutrophication, terrestrial | 221.867863 | 221.867863 | -2.84217e-14 | 匹配 | — |
| m54 | product-f | Eutrophication, marine | 20.259789 | 20.259789 | -3.55271e-15 | 匹配 | — |
| m54 | product-f | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m54 | product-f | Ionising radiation, human health | 49.030053 | 49.030053 | 7.10543e-15 | 匹配 | — |
| m54 | product-f | Ecotoxicity, freshwater - inorganics | 4.133941 | 4.133941 | 8.88178e-16 | 匹配 | — |
| m54 | product-f | Ecotoxicity, freshwater - organics | 38.273097 | 38.273097 | 7.10543e-15 | 匹配 | — |
| m55 | product-f | Human toxicity, cancer - inorganics | 9.13264e-06 | 9.13264e-06 | 0 | 匹配 | — |
| m55 | product-f | Ecotoxicity, freshwater | 39487.326778 | 39487.326778 | -2.18279e-11 | 匹配 | — |
| m55 | product-f | Climate change - land use and land use change | 0.00147 | 0.00147 | 0 | 匹配 | — |
| m55 | product-f | Human toxicity, cancer | 1.60491e-05 | 1.60491e-05 | 3.38813e-21 | 匹配 | — |
| m55 | product-f | Human toxicity, cancer - organics | 6.9165e-06 | 6.9165e-06 | 0 | 匹配 | — |
| m55 | product-f | Climate change (total) | 1.64227e+07 | 1.64227e+07 | 0 | 匹配 | — |
| m55 | product-f | Climate change - biogenic | 206800.335538 | 206800.335538 | -2.91038e-11 | 匹配 | — |
| m55 | product-f | Human toxicity, non-cancer | 0.002535 | 0.002535 | -1.30104e-18 | 匹配 | — |
| m55 | product-f | Climate change - fossil | 1.62159e+07 | 1.62159e+07 | -1.86265e-09 | 匹配 | — |
| m55 | product-f | Human toxicity, non-cancer - organics | 0.001454 | 0.001454 | 2.1684e-19 | 匹配 | — |
| m55 | product-f | Human toxicity, non-cancer - inorganics | 0.001081 | 0.001081 | 0 | 匹配 | — |
| m55 | product-f | Resource use, fossils | 1.80208e+08 | 1.80208e+08 | -2.98023e-08 | 匹配 | — |
| m55 | product-f | Resource use, minerals and metals | 0.044102 | 0.044102 | 0 | 匹配 | — |
| m55 | product-f | Water use (AWARE) | 3.19907e+06 | 3.19907e+06 | -9.31323e-10 | 匹配 | — |
| m55 | product-f | Land use | 180.0283 | 180.0283 | 0 | 匹配 | — |
| m55 | product-f | Eutrophication, freshwater | 0.008666 | 0.008666 | 1.73472e-18 | 匹配 | — |
| m55 | product-f | Particulate matter | 0.468666 | 0.468666 | 0 | 匹配 | — |
| m55 | product-f | Photochemical ozone formation, human health | 26754.545335 | 26754.545335 | 0 | 匹配 | — |
| m55 | product-f | Acidification | 44094.008868 | 44094.008868 | -7.27596e-12 | 匹配 | — |
| m55 | product-f | Eutrophication, terrestrial | 101804.634016 | 101804.634016 | -2.91038e-11 | 匹配 | — |
| m55 | product-f | Eutrophication, marine | 9296.912699 | 9296.912699 | -1.81899e-12 | 匹配 | — |
| m55 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m55 | product-f | Ionising radiation, human health | 1580.252881 | 1580.252881 | 2.27374e-13 | 匹配 | — |
| m55 | product-f | Ecotoxicity, freshwater - inorganics | 24659.940175 | 24659.940175 | -7.27596e-12 | 匹配 | — |
| m55 | product-f | Ecotoxicity, freshwater - organics | 14827.386603 | 14827.386603 | 0 | 匹配 | — |
| m56 | product-f | Human toxicity, cancer - inorganics | 9.37263e-06 | 9.37263e-06 | -1.69407e-21 | 匹配 | — |
| m56 | product-f | Ecotoxicity, freshwater | 43798.664934 | 43798.664934 | -7.27596e-12 | 匹配 | — |
| m56 | product-f | Climate change - land use and land use change | 0.001592 | 0.001592 | -2.1684e-19 | 匹配 | — |
| m56 | product-f | Human toxicity, cancer | 1.68537e-05 | 1.68537e-05 | 0 | 匹配 | — |
| m56 | product-f | Human toxicity, cancer - organics | 7.48105e-06 | 7.48105e-06 | -8.47033e-22 | 匹配 | — |
| m56 | product-f | Climate change (total) | 2.06268e+07 | 2.06268e+07 | -3.72529e-09 | 匹配 | — |
| m56 | product-f | Climate change - biogenic | 261869.54231 | 261869.54231 | 2.91038e-11 | 匹配 | — |
| m56 | product-f | Human toxicity, non-cancer | 0.002946 | 0.002946 | 4.33681e-19 | 匹配 | — |
| m56 | product-f | Climate change - fossil | 2.0365e+07 | 2.0365e+07 | -3.72529e-09 | 匹配 | — |
| m56 | product-f | Human toxicity, non-cancer - organics | 0.001834 | 0.001834 | 2.1684e-19 | 匹配 | — |
| m56 | product-f | Human toxicity, non-cancer - inorganics | 0.001111 | 0.001111 | -2.1684e-19 | 匹配 | — |
| m56 | product-f | Resource use, fossils | 2.26581e+08 | 2.26581e+08 | 0 | 匹配 | — |
| m56 | product-f | Resource use, minerals and metals | 0.047594 | 0.047594 | -6.93889e-18 | 匹配 | — |
| m56 | product-f | Water use (AWARE) | 3.72944e+06 | 3.72944e+06 | -9.31323e-10 | 匹配 | — |
| m56 | product-f | Land use | 193.982291 | 193.982291 | 0 | 匹配 | — |
| m56 | product-f | Eutrophication, freshwater | 0.009382 | 0.009382 | 0 | 匹配 | — |
| m56 | product-f | Particulate matter | 0.58786 | 0.58786 | -1.11022e-16 | 匹配 | — |
| m56 | product-f | Photochemical ozone formation, human health | 32415.767515 | 32415.767515 | 3.63798e-12 | 匹配 | — |
| m56 | product-f | Acidification | 54586.038113 | 54586.038113 | 7.27596e-12 | 匹配 | — |
| m56 | product-f | Eutrophication, terrestrial | 123203.515582 | 123203.515582 | 1.45519e-11 | 匹配 | — |
| m56 | product-f | Eutrophication, marine | 11250.99136 | 11250.99136 | 0 | 匹配 | — |
| m56 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m56 | product-f | Ionising radiation, human health | 1581.473318 | 1581.473318 | 0 | 匹配 | — |
| m56 | product-f | Ecotoxicity, freshwater - inorganics | 25325.337079 | 25325.337079 | -1.09139e-11 | 匹配 | — |
| m56 | product-f | Ecotoxicity, freshwater - organics | 18473.327855 | 18473.327855 | 3.63798e-12 | 匹配 | — |
| m57 | product-f | Human toxicity, cancer - inorganics | 9.59988e-06 | 9.59988e-06 | -1.69407e-21 | 匹配 | — |
| m57 | product-f | Ecotoxicity, freshwater | 47881.11833 | 47881.11833 | 7.27596e-12 | 匹配 | — |
| m57 | product-f | Climate change - land use and land use change | 0.001707 | 0.001707 | 0 | 匹配 | — |
| m57 | product-f | Human toxicity, cancer | 1.76155e-05 | 1.76155e-05 | -3.38813e-21 | 匹配 | — |
| m57 | product-f | Human toxicity, cancer - organics | 8.01562e-06 | 8.01562e-06 | 0 | 匹配 | — |
| m57 | product-f | Climate change (total) | 2.46078e+07 | 2.46078e+07 | 3.72529e-09 | 匹配 | — |
| m57 | product-f | Climate change - biogenic | 314015.178322 | 314015.178322 | 0 | 匹配 | — |
| m57 | product-f | Human toxicity, non-cancer | 0.003334 | 0.003334 | 0 | 匹配 | — |
| m57 | product-f | Climate change - fossil | 2.42938e+07 | 2.42938e+07 | 0 | 匹配 | — |
| m57 | product-f | Human toxicity, non-cancer - organics | 0.002194 | 0.002194 | 0 | 匹配 | — |
| m57 | product-f | Human toxicity, non-cancer - inorganics | 0.00114 | 0.00114 | -2.1684e-19 | 匹配 | — |
| m57 | product-f | Resource use, fossils | 2.70491e+08 | 2.70491e+08 | 0 | 匹配 | — |
| m57 | product-f | Resource use, minerals and metals | 0.0509 | 0.0509 | 6.93889e-18 | 匹配 | — |
| m57 | product-f | Water use (AWARE) | 4.23165e+06 | 4.23165e+06 | 0 | 匹配 | — |
| m57 | product-f | Land use | 207.195479 | 207.195479 | 2.84217e-14 | 匹配 | — |
| m57 | product-f | Eutrophication, freshwater | 0.01006 | 0.01006 | -1.73472e-18 | 匹配 | — |
| m57 | product-f | Particulate matter | 0.700727 | 0.700727 | 0 | 匹配 | — |
| m57 | product-f | Photochemical ozone formation, human health | 37776.440901 | 37776.440901 | 0 | 匹配 | — |
| m57 | product-f | Acidification | 64521.055705 | 64521.055705 | 7.27596e-12 | 匹配 | — |
| m57 | product-f | Eutrophication, terrestrial | 143466.351287 | 143466.351287 | 0 | 匹配 | — |
| m57 | product-f | Eutrophication, marine | 13101.32988 | 13101.32988 | 1.81899e-12 | 匹配 | — |
| m57 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m57 | product-f | Ionising radiation, human health | 1582.628963 | 1582.628963 | 0 | 匹配 | — |
| m57 | product-f | Ecotoxicity, freshwater - inorganics | 25955.408706 | 25955.408706 | 1.81899e-11 | 匹配 | — |
| m57 | product-f | Ecotoxicity, freshwater - organics | 21925.709624 | 21925.709624 | 0 | 匹配 | — |
| m58 | product-f | Human toxicity, cancer - inorganics | 9.98351e-06 | 9.98351e-06 | -1.69407e-21 | 匹配 | — |
| m58 | product-f | Ecotoxicity, freshwater | 54772.980241 | 54772.980241 | 1.45519e-11 | 匹配 | — |
| m58 | product-f | Climate change - land use and land use change | 0.001902 | 0.001902 | 0 | 匹配 | — |
| m58 | product-f | Human toxicity, cancer | 1.89016e-05 | 1.89016e-05 | 3.38813e-21 | 匹配 | — |
| m58 | product-f | Human toxicity, cancer - organics | 8.91807e-06 | 8.91807e-06 | 5.0822e-21 | 匹配 | — |
| m58 | product-f | Climate change (total) | 3.13283e+07 | 3.13283e+07 | -3.72529e-09 | 匹配 | — |
| m58 | product-f | Climate change - biogenic | 402045.705004 | 402045.705004 | -5.82077e-11 | 匹配 | — |
| m58 | product-f | Human toxicity, non-cancer | 0.00399 | 0.00399 | -1.73472e-18 | 匹配 | — |
| m58 | product-f | Climate change - fossil | 3.09262e+07 | 3.09262e+07 | -7.45058e-09 | 匹配 | — |
| m58 | product-f | Human toxicity, non-cancer - organics | 0.002802 | 0.002802 | -8.67362e-19 | 匹配 | — |
| m58 | product-f | Human toxicity, non-cancer - inorganics | 0.001188 | 0.001188 | 0 | 匹配 | — |
| m58 | product-f | Resource use, fossils | 3.44619e+08 | 3.44619e+08 | 0 | 匹配 | — |
| m58 | product-f | Resource use, minerals and metals | 0.056482 | 0.056482 | -1.38778e-17 | 匹配 | — |
| m58 | product-f | Water use (AWARE) | 5.07947e+06 | 5.07947e+06 | -9.31323e-10 | 匹配 | — |
| m58 | product-f | Land use | 229.501543 | 229.501543 | 2.84217e-14 | 匹配 | — |
| m58 | product-f | Eutrophication, freshwater | 0.011205 | 0.011205 | -1.73472e-18 | 匹配 | — |
| m58 | product-f | Particulate matter | 0.891264 | 0.891264 | -2.22045e-16 | 匹配 | — |
| m58 | product-f | Photochemical ozone formation, human health | 46826.151245 | 46826.151245 | -1.45519e-11 | 匹配 | — |
| m58 | product-f | Acidification | 81293.021646 | 81293.021646 | 0 | 匹配 | — |
| m58 | product-f | Eutrophication, terrestrial | 177673.395933 | 177673.395933 | 0 | 匹配 | — |
| m58 | product-f | Eutrophication, marine | 16225.009769 | 16225.009769 | 0 | 匹配 | — |
| m58 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m58 | product-f | Ionising radiation, human health | 1584.579885 | 1584.579885 | 2.27374e-13 | 匹配 | — |
| m58 | product-f | Ecotoxicity, freshwater - inorganics | 27019.074652 | 27019.074652 | 7.27596e-12 | 匹配 | — |
| m58 | product-f | Ecotoxicity, freshwater - organics | 27753.90559 | 27753.90559 | 0 | 匹配 | — |
| m59 | product-f | Human toxicity, cancer - inorganics | 9.80159e-06 | 9.80159e-06 | 0 | 匹配 | — |
| m59 | product-f | Ecotoxicity, freshwater | 51504.789442 | 51504.789442 | 7.27596e-12 | 匹配 | — |
| m59 | product-f | Climate change - land use and land use change | 0.00181 | 0.00181 | 0 | 匹配 | — |
| m59 | product-f | Human toxicity, cancer | 1.82917e-05 | 1.82917e-05 | 6.77626e-21 | 匹配 | — |
| m59 | product-f | Human toxicity, cancer - organics | 8.49012e-06 | 8.49012e-06 | 3.38813e-21 | 匹配 | — |
| m59 | product-f | Climate change (total) | 2.81413e+07 | 2.81413e+07 | -3.72529e-09 | 匹配 | — |
| m59 | product-f | Climate change - biogenic | 360300.736657 | 360300.736657 | 0 | 匹配 | — |
| m59 | product-f | Human toxicity, non-cancer | 0.003679 | 0.003679 | 4.33681e-19 | 匹配 | — |
| m59 | product-f | Climate change - fossil | 2.7781e+07 | 2.7781e+07 | -1.11759e-08 | 匹配 | — |
| m59 | product-f | Human toxicity, non-cancer - organics | 0.002514 | 0.002514 | 4.33681e-19 | 匹配 | — |
| m59 | product-f | Human toxicity, non-cancer - inorganics | 0.001165 | 0.001165 | -2.1684e-19 | 匹配 | — |
| m59 | product-f | Resource use, fossils | 3.09467e+08 | 3.09467e+08 | 0 | 匹配 | — |
| m59 | product-f | Resource use, minerals and metals | 0.053835 | 0.053835 | -6.93889e-18 | 匹配 | — |
| m59 | product-f | Water use (AWARE) | 4.67743e+06 | 4.67743e+06 | 0 | 匹配 | — |
| m59 | product-f | Land use | 218.923781 | 218.923781 | 5.68434e-14 | 匹配 | — |
| m59 | product-f | Eutrophication, freshwater | 0.010662 | 0.010662 | 0 | 匹配 | — |
| m59 | product-f | Particulate matter | 0.800909 | 0.800909 | 0 | 匹配 | — |
| m59 | product-f | Photochemical ozone formation, human health | 42534.686839 | 42534.686839 | 0 | 匹配 | — |
| m59 | product-f | Acidification | 73339.585336 | 73339.585336 | -1.45519e-11 | 匹配 | — |
| m59 | product-f | Eutrophication, terrestrial | 161452.068516 | 161452.068516 | 0 | 匹配 | — |
| m59 | product-f | Eutrophication, marine | 14743.729093 | 14743.729093 | 1.81899e-12 | 匹配 | — |
| m59 | product-f | Ozone depletion | 0.012698 | 0.012698 | 0 | 匹配 | — |
| m59 | product-f | Ionising radiation, human health | 1583.654738 | 1583.654738 | 2.27374e-13 | 匹配 | — |
| m59 | product-f | Ecotoxicity, freshwater - inorganics | 26514.673475 | 26514.673475 | 0 | 匹配 | — |
| m59 | product-f | Ecotoxicity, freshwater - organics | 24990.115967 | 24990.115967 | 3.63798e-12 | 匹配 | — |
| m6 | product-a | Human toxicity, cancer - inorganics | 3.4699e-06 | 3.4699e-06 | -4.23516e-22 | 匹配 | — |
| m6 | product-a | Ecotoxicity, freshwater | 12625.119281 | 12625.119281 | 3.63798e-12 | 匹配 | — |
| m6 | product-a | Climate change - land use and land use change | 0.00039 | 0.00039 | 0 | 匹配 | — |
| m6 | product-a | Human toxicity, cancer | 5.31952e-06 | 5.31952e-06 | -8.47033e-22 | 匹配 | — |
| m6 | product-a | Human toxicity, cancer - organics | 1.84962e-06 | 1.84962e-06 | 0 | 匹配 | — |
| m6 | product-a | Climate change (total) | 228910.297338 | 228910.297338 | -2.91038e-11 | 匹配 | — |
| m6 | product-a | Climate change - biogenic | 44.923817 | 44.923817 | -7.10543e-15 | 匹配 | — |
| m6 | product-a | Human toxicity, non-cancer | 0.000383 | 0.000383 | -2.1684e-19 | 匹配 | — |
| m6 | product-a | Climate change - fossil | 228865.373131 | 228865.373131 | -2.91038e-11 | 匹配 | — |
| m6 | product-a | Human toxicity, non-cancer - organics | 9.62503e-06 | 9.62503e-06 | 1.69407e-21 | 匹配 | — |
| m6 | product-a | Human toxicity, non-cancer - inorganics | 0.000373 | 0.000373 | -1.0842e-19 | 匹配 | — |
| m6 | product-a | Resource use, fossils | 2.50352e+06 | 2.50352e+06 | 4.65661e-10 | 匹配 | — |
| m6 | product-a | Resource use, minerals and metals | 0.019951 | 0.019951 | -3.46945e-18 | 匹配 | — |
| m6 | product-a | Water use (AWARE) | 484176.686431 | 484176.686431 | -1.74623e-10 | 匹配 | — |
| m6 | product-a | Land use | 48.059162 | 48.059162 | -7.10543e-15 | 匹配 | — |
| m6 | product-a | Eutrophication, freshwater | 0.002303 | 0.002303 | 0 | 匹配 | — |
| m6 | product-a | Particulate matter | 0.00591 | 0.00591 | -1.73472e-18 | 匹配 | — |
| m6 | product-a | Photochemical ozone formation, human health | 1863.315496 | 1863.315496 | -4.54747e-13 | 匹配 | — |
| m6 | product-a | Acidification | 1632.860714 | 1632.860714 | 0 | 匹配 | — |
| m6 | product-a | Eutrophication, terrestrial | 7218.751518 | 7218.751518 | -9.09495e-13 | 匹配 | — |
| m6 | product-a | Eutrophication, marine | 659.364157 | 659.364157 | -2.27374e-13 | 匹配 | — |
| m6 | product-a | Ozone depletion | 0.003386 | 0.003386 | 0 | 匹配 | — |
| m6 | product-a | Ionising radiation, human health | 544.40499 | 544.40499 | 0 | 匹配 | — |
| m6 | product-a | Ecotoxicity, freshwater - inorganics | 12294.347324 | 12294.347324 | -1.81899e-12 | 匹配 | — |
| m6 | product-a | Ecotoxicity, freshwater - organics | 330.771957 | 330.771957 | -1.7053e-13 | 匹配 | — |
| m60 | product-g | Human toxicity, cancer - inorganics | 2.42782e-06 | 2.42782e-06 | 0 | 匹配 | — |
| m60 | product-g | Ecotoxicity, freshwater | 6017.833556 | 6017.833556 | -4.54747e-12 | 匹配 | — |
| m60 | product-g | Climate change - land use and land use change | 0.000242 | 0.000242 | 0 | 匹配 | — |
| m60 | product-g | Human toxicity, cancer | 3.57585e-06 | 3.57585e-06 | 4.23516e-22 | 匹配 | — |
| m60 | product-g | Human toxicity, cancer - organics | 1.14803e-06 | 1.14803e-06 | 2.11758e-22 | 匹配 | — |
| m60 | product-g | Climate change (total) | 152756.628499 | 152756.628499 | 2.91038e-11 | 匹配 | — |
| m60 | product-g | Climate change - biogenic | 27.90758 | 27.90758 | 0 | 匹配 | — |
| m60 | product-g | Human toxicity, non-cancer | 0.00029 | 0.00029 | -1.0842e-19 | 匹配 | — |
| m60 | product-g | Climate change - fossil | 152728.720677 | 152728.720677 | 2.91038e-11 | 匹配 | — |
| m60 | product-g | Human toxicity, non-cancer - organics | 6.27256e-06 | 6.27256e-06 | 8.47033e-22 | 匹配 | — |
| m60 | product-g | Human toxicity, non-cancer - inorganics | 0.000284 | 0.000284 | -5.42101e-20 | 匹配 | — |
| m60 | product-g | Resource use, fossils | 1.89654e+06 | 1.89654e+06 | 0 | 匹配 | — |
| m60 | product-g | Resource use, minerals and metals | 0.007537 | 0.007537 | 8.67362e-19 | 匹配 | — |
| m60 | product-g | Water use (AWARE) | 290821.205203 | 290821.205203 | 0 | 匹配 | — |
| m60 | product-g | Land use | 31.243477 | 31.243477 | 7.10543e-15 | 匹配 | — |
| m60 | product-g | Eutrophication, freshwater | 0.001431 | 0.001431 | -6.50521e-19 | 匹配 | — |
| m60 | product-g | Particulate matter | 0.004024 | 0.004024 | -8.67362e-19 | 匹配 | — |
| m60 | product-g | Photochemical ozone formation, human health | 1147.656633 | 1147.656633 | 0 | 匹配 | — |
| m60 | product-g | Acidification | 1051.008704 | 1051.008704 | 0 | 匹配 | — |
| m60 | product-g | Eutrophication, terrestrial | 4442.220842 | 4442.220842 | 0 | 匹配 | — |
| m60 | product-g | Eutrophication, marine | 405.754843 | 405.754843 | 1.13687e-13 | 匹配 | — |
| m60 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m60 | product-g | Ionising radiation, human health | 434.07623 | 434.07623 | 5.68434e-14 | 匹配 | — |
| m60 | product-g | Ecotoxicity, freshwater - inorganics | 5793.857281 | 5793.857281 | -1.81899e-12 | 匹配 | — |
| m60 | product-g | Ecotoxicity, freshwater - organics | 223.976275 | 223.976275 | -8.52651e-14 | 匹配 | — |
| m61 | product-g | Human toxicity, cancer - inorganics | 2.43171e-08 | 2.43171e-08 | 0 | 匹配 | — |
| m61 | product-g | Ecotoxicity, freshwater | 126.832621 | 126.832621 | -1.42109e-14 | 匹配 | — |
| m61 | product-g | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Human toxicity, cancer | 2.43171e-08 | 2.43171e-08 | 0 | 匹配 | — |
| m61 | product-g | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Climate change (total) | 14645.477927 | 14645.477927 | 0 | 匹配 | — |
| m61 | product-g | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Human toxicity, non-cancer | 4.14362e-06 | 4.14362e-06 | 0 | 匹配 | — |
| m61 | product-g | Climate change - fossil | 14645.477927 | 14645.477927 | 0 | 匹配 | — |
| m61 | product-g | Human toxicity, non-cancer - organics | 1.25914e-06 | 1.25914e-06 | -2.11758e-22 | 匹配 | — |
| m61 | product-g | Human toxicity, non-cancer - inorganics | 2.88448e-06 | 2.88448e-06 | 4.23516e-22 | 匹配 | — |
| m61 | product-g | Resource use, fossils | 192190.051023 | 192190.051023 | 2.91038e-11 | 匹配 | — |
| m61 | product-g | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Water use (AWARE) | 182.9153 | 182.9153 | 1.13687e-13 | 匹配 | — |
| m61 | product-g | Land use | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Particulate matter | 0.002109 | 0.002109 | -4.33681e-19 | 匹配 | — |
| m61 | product-g | Photochemical ozone formation, human health | 290.888478 | 290.888478 | -5.68434e-14 | 匹配 | — |
| m61 | product-g | Acidification | 251.591171 | 251.591171 | -2.84217e-14 | 匹配 | — |
| m61 | product-g | Eutrophication, terrestrial | 1162.374426 | 1162.374426 | 0 | 匹配 | — |
| m61 | product-g | Eutrophication, marine | 106.141702 | 106.141702 | -1.42109e-14 | 匹配 | — |
| m61 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m61 | product-g | Ionising radiation, human health | 5.056779 | 5.056779 | 1.77636e-15 | 匹配 | — |
| m61 | product-g | Ecotoxicity, freshwater - inorganics | 0.621616 | 0.621616 | 1.11022e-16 | 匹配 | — |
| m61 | product-g | Ecotoxicity, freshwater - organics | 126.211005 | 126.211005 | 0 | 匹配 | — |
| m62 | product-g | Human toxicity, cancer - inorganics | 1.17425e-09 | 1.17425e-09 | 0 | 匹配 | — |
| m62 | product-g | Ecotoxicity, freshwater | 1.732057 | 1.732057 | -6.66134e-16 | 匹配 | — |
| m62 | product-g | Climate change - land use and land use change | 1.97693e-09 | 1.97693e-09 | 4.1359e-25 | 匹配 | — |
| m62 | product-g | Human toxicity, cancer | 1.1834e-09 | 1.1834e-09 | 0 | 匹配 | — |
| m62 | product-g | Human toxicity, cancer - organics | 9.14381e-12 | 9.14381e-12 | 0 | 匹配 | — |
| m62 | product-g | Climate change (total) | 362.605792 | 362.605792 | 5.68434e-14 | 匹配 | — |
| m62 | product-g | Climate change - biogenic | 0.891945 | 0.891945 | 1.11022e-16 | 匹配 | — |
| m62 | product-g | Human toxicity, non-cancer | 1.62595e-07 | 1.62595e-07 | -2.64698e-23 | 匹配 | — |
| m62 | product-g | Climate change - fossil | 361.713847 | 361.713847 | 1.13687e-13 | 匹配 | — |
| m62 | product-g | Human toxicity, non-cancer - organics | 2.32792e-08 | 2.32792e-08 | -3.30872e-24 | 匹配 | — |
| m62 | product-g | Human toxicity, non-cancer - inorganics | 1.39316e-07 | 1.39316e-07 | 0 | 匹配 | — |
| m62 | product-g | Resource use, fossils | 3327.947373 | 3327.947373 | 0 | 匹配 | — |
| m62 | product-g | Resource use, minerals and metals | 5.65576e-08 | 5.65576e-08 | -6.61744e-24 | 匹配 | — |
| m62 | product-g | Water use (AWARE) | 13.710997 | 13.710997 | -3.55271e-15 | 匹配 | — |
| m62 | product-g | Land use | 0.000226 | 0.000226 | 2.71051e-20 | 匹配 | — |
| m62 | product-g | Eutrophication, freshwater | 1.15967e-08 | 1.15967e-08 | 0 | 匹配 | — |
| m62 | product-g | Particulate matter | 0.000128 | 0.000128 | 2.71051e-20 | 匹配 | — |
| m62 | product-g | Photochemical ozone formation, human health | 4.035425 | 4.035425 | 0 | 匹配 | — |
| m62 | product-g | Acidification | 3.445835 | 3.445835 | 0 | 匹配 | — |
| m62 | product-g | Eutrophication, terrestrial | 16.103694 | 16.103694 | 0 | 匹配 | — |
| m62 | product-g | Eutrophication, marine | 1.470502 | 1.470502 | 2.22045e-16 | 匹配 | — |
| m62 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m62 | product-g | Ionising radiation, human health | 0.2434 | 0.2434 | -2.77556e-17 | 匹配 | — |
| m62 | product-g | Ecotoxicity, freshwater - inorganics | 0.041202 | 0.041202 | 2.08167e-17 | 匹配 | — |
| m62 | product-g | Ecotoxicity, freshwater - organics | 1.690855 | 1.690855 | 0 | 匹配 | — |
| m63 | product-g | Human toxicity, cancer - inorganics | 3.86512e-07 | 3.86512e-07 | 0 | 匹配 | — |
| m63 | product-g | Ecotoxicity, freshwater | 6943.563535 | 6943.563535 | 9.09495e-13 | 匹配 | — |
| m63 | product-g | Climate change - land use and land use change | 0.000197 | 0.000197 | 0 | 匹配 | — |
| m63 | product-g | Human toxicity, cancer | 1.29573e-06 | 1.29573e-06 | 2.11758e-22 | 匹配 | — |
| m63 | product-g | Human toxicity, cancer - organics | 9.09218e-07 | 9.09218e-07 | 1.05879e-22 | 匹配 | — |
| m63 | product-g | Climate change (total) | 6.77089e+06 | 6.77089e+06 | 0 | 匹配 | — |
| m63 | product-g | Climate change - biogenic | 88690.917335 | 88690.917335 | 0 | 匹配 | — |
| m63 | product-g | Human toxicity, non-cancer | 0.000661 | 0.000661 | 1.0842e-19 | 匹配 | — |
| m63 | product-g | Climate change - fossil | 6.6822e+06 | 6.6822e+06 | 0 | 匹配 | — |
| m63 | product-g | Human toxicity, non-cancer - organics | 0.000612 | 0.000612 | 1.0842e-19 | 匹配 | — |
| m63 | product-g | Human toxicity, non-cancer - inorganics | 4.84606e-05 | 4.84606e-05 | -6.77626e-21 | 匹配 | — |
| m63 | product-g | Resource use, fossils | 7.46842e+07 | 7.46842e+07 | -1.49012e-08 | 匹配 | — |
| m63 | product-g | Resource use, minerals and metals | 0.005624 | 0.005624 | 0 | 匹配 | — |
| m63 | product-g | Water use (AWARE) | 854177.105199 | 854177.105199 | 1.16415e-10 | 匹配 | — |
| m63 | product-g | Land use | 22.4734 | 22.4734 | -3.55271e-15 | 匹配 | — |
| m63 | product-g | Eutrophication, freshwater | 0.001153 | 0.001153 | -2.1684e-19 | 匹配 | — |
| m63 | product-g | Particulate matter | 0.191967 | 0.191967 | 2.77556e-17 | 匹配 | — |
| m63 | product-g | Photochemical ozone formation, human health | 9117.599794 | 9117.599794 | -1.81899e-12 | 匹配 | — |
| m63 | product-g | Acidification | 16897.786494 | 16897.786494 | 3.63798e-12 | 匹配 | — |
| m63 | product-g | Eutrophication, terrestrial | 34463.660316 | 34463.660316 | 0 | 匹配 | — |
| m63 | product-g | Eutrophication, marine | 3147.113226 | 3147.113226 | 0 | 匹配 | — |
| m63 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m63 | product-g | Ionising radiation, human health | 1.965557 | 1.965557 | 2.22045e-16 | 匹配 | — |
| m63 | product-g | Ecotoxicity, freshwater - inorganics | 1071.645394 | 1071.645394 | 0 | 匹配 | — |
| m63 | product-g | Ecotoxicity, freshwater - organics | 5871.918141 | 5871.918141 | 0 | 匹配 | — |
| m64 | product-g | Human toxicity, cancer - inorganics | 4.95388e-07 | 4.95388e-07 | 0 | 匹配 | — |
| m64 | product-g | Ecotoxicity, freshwater | 8899.485086 | 8899.485086 | -5.45697e-12 | 匹配 | — |
| m64 | product-g | Climate change - land use and land use change | 0.000252 | 0.000252 | 5.42101e-20 | 匹配 | — |
| m64 | product-g | Human toxicity, cancer | 1.66072e-06 | 1.66072e-06 | -2.11758e-22 | 匹配 | — |
| m64 | product-g | Human toxicity, cancer - organics | 1.16533e-06 | 1.16533e-06 | 0 | 匹配 | — |
| m64 | product-g | Climate change (total) | 8.67817e+06 | 8.67817e+06 | 1.86265e-09 | 匹配 | — |
| m64 | product-g | Climate change - biogenic | 113674.123105 | 113674.123105 | 0 | 匹配 | — |
| m64 | product-g | Human toxicity, non-cancer | 0.000847 | 0.000847 | -2.1684e-19 | 匹配 | — |
| m64 | product-g | Climate change - fossil | 8.5645e+06 | 8.5645e+06 | 1.86265e-09 | 匹配 | — |
| m64 | product-g | Human toxicity, non-cancer - organics | 0.000785 | 0.000785 | -2.1684e-19 | 匹配 | — |
| m64 | product-g | Human toxicity, non-cancer - inorganics | 6.21114e-05 | 6.21114e-05 | -1.35525e-20 | 匹配 | — |
| m64 | product-g | Resource use, fossils | 9.57219e+07 | 9.57219e+07 | -1.49012e-08 | 匹配 | — |
| m64 | product-g | Resource use, minerals and metals | 0.007208 | 0.007208 | 0 | 匹配 | — |
| m64 | product-g | Water use (AWARE) | 1.09479e+06 | 1.09479e+06 | 0 | 匹配 | — |
| m64 | product-g | Land use | 28.803897 | 28.803897 | 0 | 匹配 | — |
| m64 | product-g | Eutrophication, freshwater | 0.001478 | 0.001478 | -2.1684e-19 | 匹配 | — |
| m64 | product-g | Particulate matter | 0.246042 | 0.246042 | 0 | 匹配 | — |
| m64 | product-g | Photochemical ozone formation, human health | 11685.922218 | 11685.922218 | -1.81899e-12 | 匹配 | — |
| m64 | product-g | Acidification | 21657.697539 | 21657.697539 | 3.63798e-12 | 匹配 | — |
| m64 | product-g | Eutrophication, terrestrial | 44171.674881 | 44171.674881 | -7.27596e-12 | 匹配 | — |
| m64 | product-g | Eutrophication, marine | 4033.618628 | 4033.618628 | -4.54747e-13 | 匹配 | — |
| m64 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m64 | product-g | Ionising radiation, human health | 2.519232 | 2.519232 | 4.44089e-16 | 匹配 | — |
| m64 | product-g | Ecotoxicity, freshwater - inorganics | 1373.515509 | 1373.515509 | -2.27374e-13 | 匹配 | — |
| m64 | product-g | Ecotoxicity, freshwater - organics | 7525.969577 | 7525.969577 | 1.81899e-12 | 匹配 | — |
| m65 | product-g | Human toxicity, cancer - inorganics | 6.02739e-07 | 6.02739e-07 | 0 | 匹配 | — |
| m65 | product-g | Ecotoxicity, freshwater | 10828.001231 | 10828.001231 | -1.81899e-12 | 匹配 | — |
| m65 | product-g | Climate change - land use and land use change | 0.000307 | 0.000307 | 0 | 匹配 | — |
| m65 | product-g | Human toxicity, cancer | 2.0206e-06 | 2.0206e-06 | 0 | 匹配 | — |
| m65 | product-g | Human toxicity, cancer - organics | 1.41786e-06 | 1.41786e-06 | 0 | 匹配 | — |
| m65 | product-g | Climate change (total) | 1.05587e+07 | 1.05587e+07 | -1.86265e-09 | 匹配 | — |
| m65 | product-g | Climate change - biogenic | 138307.276553 | 138307.276553 | -2.91038e-11 | 匹配 | — |
| m65 | product-g | Human toxicity, non-cancer | 0.00103 | 0.00103 | 0 | 匹配 | — |
| m65 | product-g | Climate change - fossil | 1.04204e+07 | 1.04204e+07 | 0 | 匹配 | — |
| m65 | product-g | Human toxicity, non-cancer - organics | 0.000955 | 0.000955 | 4.33681e-19 | 匹配 | — |
| m65 | product-g | Human toxicity, non-cancer - inorganics | 7.55709e-05 | 7.55709e-05 | 0 | 匹配 | — |
| m65 | product-g | Resource use, fossils | 1.16465e+08 | 1.16465e+08 | -1.49012e-08 | 匹配 | — |
| m65 | product-g | Resource use, minerals and metals | 0.00877 | 0.00877 | -1.73472e-18 | 匹配 | — |
| m65 | product-g | Water use (AWARE) | 1.33203e+06 | 1.33203e+06 | 2.32831e-10 | 匹配 | — |
| m65 | product-g | Land use | 35.045694 | 35.045694 | 7.10543e-15 | 匹配 | — |
| m65 | product-g | Eutrophication, freshwater | 0.001798 | 0.001798 | 0 | 匹配 | — |
| m65 | product-g | Particulate matter | 0.299359 | 0.299359 | 5.55112e-17 | 匹配 | — |
| m65 | product-g | Photochemical ozone formation, human health | 14218.258579 | 14218.258579 | 1.81899e-12 | 匹配 | — |
| m65 | product-g | Acidification | 26350.915066 | 26350.915066 | 0 | 匹配 | — |
| m65 | product-g | Eutrophication, terrestrial | 53743.665547 | 53743.665547 | 7.27596e-12 | 匹配 | — |
| m65 | product-g | Eutrophication, marine | 4907.702754 | 4907.702754 | 9.09495e-13 | 匹配 | — |
| m65 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m65 | product-g | Ionising radiation, human health | 3.065149 | 3.065149 | 0 | 匹配 | — |
| m65 | product-g | Ecotoxicity, freshwater - inorganics | 1671.155969 | 1671.155969 | 0 | 匹配 | — |
| m65 | product-g | Ecotoxicity, freshwater - organics | 9156.845262 | 9156.845262 | 3.63798e-12 | 匹配 | — |
| m66 | product-g | Human toxicity, cancer - inorganics | 7.72527e-07 | 7.72527e-07 | -1.05879e-22 | 匹配 | — |
| m66 | product-g | Ecotoxicity, freshwater | 13878.194487 | 13878.194487 | 1.81899e-12 | 匹配 | — |
| m66 | product-g | Climate change - land use and land use change | 0.000393 | 0.000393 | 0 | 匹配 | — |
| m66 | product-g | Human toxicity, cancer | 2.58979e-06 | 2.58979e-06 | 0 | 匹配 | — |
| m66 | product-g | Human toxicity, cancer - organics | 1.81727e-06 | 1.81727e-06 | 2.11758e-22 | 匹配 | — |
| m66 | product-g | Climate change (total) | 1.35331e+07 | 1.35331e+07 | -1.86265e-09 | 匹配 | — |
| m66 | product-g | Climate change - biogenic | 177267.737793 | 177267.737793 | 0 | 匹配 | — |
| m66 | product-g | Human toxicity, non-cancer | 0.001321 | 0.001321 | 2.1684e-19 | 匹配 | — |
| m66 | product-g | Climate change - fossil | 1.33558e+07 | 1.33558e+07 | -1.86265e-09 | 匹配 | — |
| m66 | product-g | Human toxicity, non-cancer - organics | 0.001224 | 0.001224 | 0 | 匹配 | — |
| m66 | product-g | Human toxicity, non-cancer - inorganics | 9.68588e-05 | 9.68588e-05 | -1.35525e-20 | 匹配 | — |
| m66 | product-g | Resource use, fossils | 1.49272e+08 | 1.49272e+08 | -2.98023e-08 | 匹配 | — |
| m66 | product-g | Resource use, minerals and metals | 0.01124 | 0.01124 | 0 | 匹配 | — |
| m66 | product-g | Water use (AWARE) | 1.70726e+06 | 1.70726e+06 | -2.32831e-10 | 匹配 | — |
| m66 | product-g | Land use | 44.917889 | 44.917889 | -7.10543e-15 | 匹配 | — |
| m66 | product-g | Eutrophication, freshwater | 0.002305 | 0.002305 | 4.33681e-19 | 匹配 | — |
| m66 | product-g | Particulate matter | 0.383687 | 0.383687 | -5.55112e-17 | 匹配 | — |
| m66 | product-g | Photochemical ozone formation, human health | 18223.470207 | 18223.470207 | 3.63798e-12 | 匹配 | — |
| m66 | product-g | Acidification | 33773.834746 | 33773.834746 | 0 | 匹配 | — |
| m66 | product-g | Eutrophication, terrestrial | 68882.984682 | 68882.984682 | 1.45519e-11 | 匹配 | — |
| m66 | product-g | Eutrophication, marine | 6290.177832 | 6290.177832 | 9.09495e-13 | 匹配 | — |
| m66 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m66 | product-g | Ionising radiation, human health | 3.928586 | 3.928586 | 0 | 匹配 | — |
| m66 | product-g | Ecotoxicity, freshwater - inorganics | 2141.912164 | 2141.912164 | 0 | 匹配 | — |
| m66 | product-g | Ecotoxicity, freshwater - organics | 11736.282323 | 11736.282323 | 1.81899e-12 | 匹配 | — |
| m67 | product-g | Human toxicity, cancer - inorganics | 6.82449e-07 | 6.82449e-07 | 0 | 匹配 | — |
| m67 | product-g | Ecotoxicity, freshwater | 12259.979234 | 12259.979234 | 1.81899e-12 | 匹配 | — |
| m67 | product-g | Climate change - land use and land use change | 0.000347 | 0.000347 | 0 | 匹配 | — |
| m67 | product-g | Human toxicity, cancer | 2.28782e-06 | 2.28782e-06 | 0 | 匹配 | — |
| m67 | product-g | Human toxicity, cancer - organics | 1.60537e-06 | 1.60537e-06 | 2.11758e-22 | 匹配 | — |
| m67 | product-g | Climate change (total) | 1.19551e+07 | 1.19551e+07 | -1.86265e-09 | 匹配 | — |
| m67 | product-g | Climate change - biogenic | 156598.092511 | 156598.092511 | -2.91038e-11 | 匹配 | — |
| m67 | product-g | Human toxicity, non-cancer | 0.001167 | 0.001167 | -2.1684e-19 | 匹配 | — |
| m67 | product-g | Climate change - fossil | 1.17985e+07 | 1.17985e+07 | -1.86265e-09 | 匹配 | — |
| m67 | product-g | Human toxicity, non-cancer - organics | 0.001081 | 0.001081 | 0 | 匹配 | — |
| m67 | product-g | Human toxicity, non-cancer - inorganics | 8.5565e-05 | 8.5565e-05 | -2.71051e-20 | 匹配 | — |
| m67 | product-g | Resource use, fossils | 1.31867e+08 | 1.31867e+08 | 0 | 匹配 | — |
| m67 | product-g | Resource use, minerals and metals | 0.00993 | 0.00993 | 0 | 匹配 | — |
| m67 | product-g | Water use (AWARE) | 1.50819e+06 | 1.50819e+06 | 2.32831e-10 | 匹配 | — |
| m67 | product-g | Land use | 39.680406 | 39.680406 | -7.10543e-15 | 匹配 | — |
| m67 | product-g | Eutrophication, freshwater | 0.002036 | 0.002036 | 0 | 匹配 | — |
| m67 | product-g | Particulate matter | 0.338948 | 0.338948 | -5.55112e-17 | 匹配 | — |
| m67 | product-g | Photochemical ozone formation, human health | 16098.590239 | 16098.590239 | -1.81899e-12 | 匹配 | — |
| m67 | product-g | Acidification | 29835.762355 | 29835.762355 | -3.63798e-12 | 匹配 | — |
| m67 | product-g | Eutrophication, terrestrial | 60851.140439 | 60851.140439 | 0 | 匹配 | — |
| m67 | product-g | Eutrophication, marine | 5556.73504 | 5556.73504 | -9.09495e-13 | 匹配 | — |
| m67 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m67 | product-g | Ionising radiation, human health | 3.470507 | 3.470507 | 4.44089e-16 | 匹配 | — |
| m67 | product-g | Ecotoxicity, freshwater - inorganics | 1892.162462 | 1892.162462 | 0 | 匹配 | — |
| m67 | product-g | Ecotoxicity, freshwater - organics | 10367.816772 | 10367.816772 | -1.81899e-12 | 匹配 | — |
| m68 | product-g | Human toxicity, cancer - inorganics | 2.53158e-06 | 2.53158e-06 | -4.23516e-22 | 匹配 | — |
| m68 | product-g | Ecotoxicity, freshwater | 6160.960802 | 6160.960802 | -9.09495e-13 | 匹配 | — |
| m68 | product-g | Climate change - land use and land use change | 0.000242 | 0.000242 | 0 | 匹配 | — |
| m68 | product-g | Human toxicity, cancer | 3.6797e-06 | 3.6797e-06 | 0 | 匹配 | — |
| m68 | product-g | Human toxicity, cancer - organics | 1.14812e-06 | 1.14812e-06 | 0 | 匹配 | — |
| m68 | product-g | Climate change (total) | 186929.675584 | 186929.675584 | -2.91038e-11 | 匹配 | — |
| m68 | product-g | Climate change - biogenic | 37.077651 | 37.077651 | 7.10543e-15 | 匹配 | — |
| m68 | product-g | Human toxicity, non-cancer | 0.000304 | 0.000304 | -5.42101e-20 | 匹配 | — |
| m68 | product-g | Climate change - fossil | 186892.597692 | 186892.597692 | -2.91038e-11 | 匹配 | — |
| m68 | product-g | Human toxicity, non-cancer - organics | 7.83062e-06 | 7.83062e-06 | 0 | 匹配 | — |
| m68 | product-g | Human toxicity, non-cancer - inorganics | 0.000296 | 0.000296 | -5.42101e-20 | 匹配 | — |
| m68 | product-g | Resource use, fossils | 2.15172e+06 | 2.15172e+06 | 0 | 匹配 | — |
| m68 | product-g | Resource use, minerals and metals | 0.007538 | 0.007538 | 0 | 匹配 | — |
| m68 | product-g | Water use (AWARE) | 291458.922418 | 291458.922418 | -5.82077e-11 | 匹配 | — |
| m68 | product-g | Land use | 31.245801 | 31.245801 | 1.06581e-14 | 匹配 | — |
| m68 | product-g | Eutrophication, freshwater | 0.001431 | 0.001431 | -4.33681e-19 | 匹配 | — |
| m68 | product-g | Particulate matter | 0.006765 | 0.006765 | 8.67362e-19 | 匹配 | — |
| m68 | product-g | Photochemical ozone formation, human health | 1463.210394 | 1463.210394 | 2.27374e-13 | 匹配 | — |
| m68 | product-g | Acidification | 1324.261571 | 1324.261571 | 2.27374e-13 | 匹配 | — |
| m68 | product-g | Eutrophication, terrestrial | 5700.831801 | 5700.831801 | 0 | 匹配 | — |
| m68 | product-g | Eutrophication, marine | 520.68435 | 520.68435 | 0 | 匹配 | — |
| m68 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m68 | product-g | Ionising radiation, human health | 455.644953 | 455.644953 | 0 | 匹配 | — |
| m68 | product-g | Ecotoxicity, freshwater - inorganics | 5795.890617 | 5795.890617 | 2.72848e-12 | 匹配 | — |
| m68 | product-g | Ecotoxicity, freshwater - organics | 365.070185 | 365.070185 | -5.68434e-14 | 匹配 | — |
| m69 | product-g | Human toxicity, cancer - inorganics | 7.82675e-08 | 7.82675e-08 | 0 | 匹配 | — |
| m69 | product-g | Ecotoxicity, freshwater | 14.562568 | 14.562568 | 8.88178e-15 | 匹配 | — |
| m69 | product-g | Climate change - land use and land use change | 1.83478e-08 | 1.83478e-08 | 0 | 匹配 | — |
| m69 | product-g | Human toxicity, cancer | 7.83524e-08 | 7.83524e-08 | 1.32349e-23 | 匹配 | — |
| m69 | product-g | Human toxicity, cancer - organics | 8.48635e-11 | 8.48635e-11 | 1.29247e-26 | 匹配 | — |
| m69 | product-g | Climate change (total) | 19164.963366 | 19164.963366 | -7.27596e-12 | 匹配 | — |
| m69 | product-g | Climate change - biogenic | 8.278126 | 8.278126 | 0 | 匹配 | — |
| m69 | product-g | Human toxicity, non-cancer | 9.55993e-06 | 9.55993e-06 | -3.38813e-21 | 匹配 | — |
| m69 | product-g | Climate change - fossil | 19156.68524 | 19156.68524 | -7.27596e-12 | 匹配 | — |
| m69 | product-g | Human toxicity, non-cancer - organics | 2.75641e-07 | 2.75641e-07 | -1.05879e-22 | 匹配 | — |
| m69 | product-g | Human toxicity, non-cancer - inorganics | 9.28429e-06 | 9.28429e-06 | 0 | 匹配 | — |
| m69 | product-g | Resource use, fossils | 59666.540446 | 59666.540446 | -7.27596e-12 | 匹配 | — |
| m69 | product-g | Resource use, minerals and metals | 5.2491e-07 | 5.2491e-07 | 1.05879e-22 | 匹配 | — |
| m69 | product-g | Water use (AWARE) | 441.090918 | 441.090918 | -1.7053e-13 | 匹配 | — |
| m69 | product-g | Land use | 0.002098 | 0.002098 | 0 | 匹配 | — |
| m69 | product-g | Eutrophication, freshwater | 1.07629e-07 | 1.07629e-07 | 1.32349e-23 | 匹配 | — |
| m69 | product-g | Particulate matter | 0.000505 | 0.000505 | -1.0842e-19 | 匹配 | — |
| m69 | product-g | Photochemical ozone formation, human health | 20.629857 | 20.629857 | 0 | 匹配 | — |
| m69 | product-g | Acidification | 18.215861 | 18.215861 | 3.55271e-15 | 匹配 | — |
| m69 | product-g | Eutrophication, terrestrial | 80.132839 | 80.132839 | -1.42109e-14 | 匹配 | — |
| m69 | product-g | Eutrophication, marine | 7.317302 | 7.317302 | 0 | 匹配 | — |
| m69 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m69 | product-g | Ionising radiation, human health | 16.268545 | 16.268545 | 3.55271e-15 | 匹配 | — |
| m69 | product-g | Ecotoxicity, freshwater - inorganics | 1.370518 | 1.370518 | 2.22045e-16 | 匹配 | — |
| m69 | product-g | Ecotoxicity, freshwater - organics | 13.19205 | 13.19205 | 3.55271e-15 | 匹配 | — |
| m7 | product-a | Human toxicity, cancer - inorganics | 4.28315e-08 | 4.28315e-08 | 0 | 匹配 | — |
| m7 | product-a | Ecotoxicity, freshwater | 227.004526 | 227.004526 | 0 | 匹配 | — |
| m7 | product-a | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Human toxicity, cancer | 4.28315e-08 | 4.28315e-08 | 0 | 匹配 | — |
| m7 | product-a | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Climate change (total) | 25796.423607 | 25796.423607 | 0 | 匹配 | — |
| m7 | product-a | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Human toxicity, non-cancer | 7.32524e-06 | 7.32524e-06 | 0 | 匹配 | — |
| m7 | product-a | Climate change - fossil | 25796.423607 | 25796.423607 | 0 | 匹配 | — |
| m7 | product-a | Human toxicity, non-cancer - organics | 2.24459e-06 | 2.24459e-06 | -4.23516e-22 | 匹配 | — |
| m7 | product-a | Human toxicity, non-cancer - inorganics | 5.08065e-06 | 5.08065e-06 | 0 | 匹配 | — |
| m7 | product-a | Resource use, fossils | 338518.625238 | 338518.625238 | 0 | 匹配 | — |
| m7 | product-a | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Water use (AWARE) | 322.182316 | 322.182316 | 1.7053e-13 | 匹配 | — |
| m7 | product-a | Land use | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Particulate matter | 0.003793 | 0.003793 | -4.33681e-19 | 匹配 | — |
| m7 | product-a | Photochemical ozone formation, human health | 523.324004 | 523.324004 | 0 | 匹配 | — |
| m7 | product-a | Acidification | 452.748909 | 452.748909 | 0 | 匹配 | — |
| m7 | product-a | Eutrophication, terrestrial | 2091.758382 | 2091.758382 | 0 | 匹配 | — |
| m7 | product-a | Eutrophication, marine | 191.007984 | 191.007984 | 2.84217e-14 | 匹配 | — |
| m7 | product-a | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m7 | product-a | Ionising radiation, human health | 8.90688 | 8.90688 | 1.77636e-15 | 匹配 | — |
| m7 | product-a | Ecotoxicity, freshwater - inorganics | 1.098489 | 1.098489 | 0 | 匹配 | — |
| m7 | product-a | Ecotoxicity, freshwater - organics | 225.906036 | 225.906036 | 0 | 匹配 | — |
| m70 | product-g | Human toxicity, cancer - inorganics | 7.71158e-08 | 7.71158e-08 | -1.32349e-23 | 匹配 | — |
| m70 | product-g | Ecotoxicity, freshwater | 14.408167 | 14.408167 | 1.77636e-15 | 匹配 | — |
| m70 | product-g | Climate change - land use and land use change | 1.80667e-08 | 1.80667e-08 | 0 | 匹配 | — |
| m70 | product-g | Human toxicity, cancer | 7.71994e-08 | 7.71994e-08 | -1.32349e-23 | 匹配 | — |
| m70 | product-g | Human toxicity, cancer - organics | 8.35633e-11 | 8.35633e-11 | 0 | 匹配 | — |
| m70 | product-g | Climate change (total) | 18887.724845 | 18887.724845 | -1.45519e-11 | 匹配 | — |
| m70 | product-g | Climate change - biogenic | 8.151297 | 8.151297 | 0 | 匹配 | — |
| m70 | product-g | Human toxicity, non-cancer | 9.42101e-06 | 9.42101e-06 | -1.69407e-21 | 匹配 | — |
| m70 | product-g | Climate change - fossil | 18879.573548 | 18879.573548 | -1.45519e-11 | 匹配 | — |
| m70 | product-g | Human toxicity, non-cancer - organics | 2.73336e-07 | 2.73336e-07 | 0 | 匹配 | — |
| m70 | product-g | Human toxicity, non-cancer - inorganics | 9.14767e-06 | 9.14767e-06 | 0 | 匹配 | — |
| m70 | product-g | Resource use, fossils | 59126.939956 | 59126.939956 | -7.27596e-12 | 匹配 | — |
| m70 | product-g | Resource use, minerals and metals | 5.16868e-07 | 5.16868e-07 | -1.05879e-22 | 匹配 | — |
| m70 | product-g | Water use (AWARE) | 434.689448 | 434.689448 | 5.68434e-14 | 匹配 | — |
| m70 | product-g | Land use | 0.002065 | 0.002065 | 0 | 匹配 | — |
| m70 | product-g | Eutrophication, freshwater | 1.0598e-07 | 1.0598e-07 | 0 | 匹配 | — |
| m70 | product-g | Particulate matter | 0.000497 | 0.000497 | 1.0842e-19 | 匹配 | — |
| m70 | product-g | Photochemical ozone formation, human health | 20.413652 | 20.413652 | -7.10543e-15 | 匹配 | — |
| m70 | product-g | Acidification | 18.013839 | 18.013839 | -3.55271e-15 | 匹配 | — |
| m70 | product-g | Eutrophication, terrestrial | 79.297214 | 79.297214 | 0 | 匹配 | — |
| m70 | product-g | Eutrophication, marine | 7.240997 | 7.240997 | 0 | 匹配 | — |
| m70 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m70 | product-g | Ionising radiation, human health | 16.02915 | 16.02915 | 0 | 匹配 | — |
| m70 | product-g | Ecotoxicity, freshwater - inorganics | 1.350361 | 1.350361 | 0 | 匹配 | — |
| m70 | product-g | Ecotoxicity, freshwater - organics | 13.057806 | 13.057806 | 1.77636e-15 | 匹配 | — |
| m71 | product-g | Human toxicity, cancer - inorganics | 7.83157e-08 | 7.83157e-08 | 0 | 匹配 | — |
| m71 | product-g | Ecotoxicity, freshwater | 14.632349 | 14.632349 | 7.10543e-15 | 匹配 | — |
| m71 | product-g | Climate change - land use and land use change | 1.83478e-08 | 1.83478e-08 | 0 | 匹配 | — |
| m71 | product-g | Human toxicity, cancer | 7.84005e-08 | 7.84005e-08 | 1.32349e-23 | 匹配 | — |
| m71 | product-g | Human toxicity, cancer - organics | 8.48635e-11 | 8.48635e-11 | 1.29247e-26 | 匹配 | — |
| m71 | product-g | Climate change (total) | 19181.605832 | 19181.605832 | -7.27596e-12 | 匹配 | — |
| m71 | product-g | Climate change - biogenic | 8.278126 | 8.278126 | 0 | 匹配 | — |
| m71 | product-g | Human toxicity, non-cancer | 9.56759e-06 | 9.56759e-06 | 0 | 匹配 | — |
| m71 | product-g | Climate change - fossil | 19173.327706 | 19173.327706 | -7.27596e-12 | 匹配 | — |
| m71 | product-g | Human toxicity, non-cancer - organics | 2.77589e-07 | 2.77589e-07 | -1.05879e-22 | 匹配 | — |
| m71 | product-g | Human toxicity, non-cancer - inorganics | 9.29e-06 | 9.29e-06 | 1.69407e-21 | 匹配 | — |
| m71 | product-g | Resource use, fossils | 60046.917542 | 60046.917542 | -1.45519e-11 | 匹配 | — |
| m71 | product-g | Resource use, minerals and metals | 5.2491e-07 | 5.2491e-07 | 1.05879e-22 | 匹配 | — |
| m71 | product-g | Water use (AWARE) | 441.452939 | 441.452939 | 5.68434e-14 | 匹配 | — |
| m71 | product-g | Land use | 0.002098 | 0.002098 | 0 | 匹配 | — |
| m71 | product-g | Eutrophication, freshwater | 1.07629e-07 | 1.07629e-07 | 1.32349e-23 | 匹配 | — |
| m71 | product-g | Particulate matter | 0.000505 | 0.000505 | 0 | 匹配 | — |
| m71 | product-g | Photochemical ozone formation, human health | 20.731276 | 20.731276 | 3.55271e-15 | 匹配 | — |
| m71 | product-g | Acidification | 18.294123 | 18.294123 | 3.55271e-15 | 匹配 | — |
| m71 | product-g | Eutrophication, terrestrial | 80.531028 | 80.531028 | 0 | 匹配 | — |
| m71 | product-g | Eutrophication, marine | 7.353662 | 7.353662 | 8.88178e-16 | 匹配 | — |
| m71 | product-g | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m71 | product-g | Ionising radiation, human health | 16.278553 | 16.278553 | 3.55271e-15 | 匹配 | — |
| m71 | product-g | Ecotoxicity, freshwater - inorganics | 1.371371 | 1.371371 | 6.66134e-16 | 匹配 | — |
| m71 | product-g | Ecotoxicity, freshwater - organics | 13.260978 | 13.260978 | 1.77636e-15 | 匹配 | — |
| m72 | product-g | Human toxicity, cancer - inorganics | 2.91809e-06 | 2.91809e-06 | -8.47033e-22 | 匹配 | — |
| m72 | product-g | Ecotoxicity, freshwater | 13104.524337 | 13104.524337 | -1.81899e-12 | 匹配 | — |
| m72 | product-g | Climate change - land use and land use change | 0.000439 | 0.000439 | -5.42101e-20 | 匹配 | — |
| m72 | product-g | Human toxicity, cancer | 4.97543e-06 | 4.97543e-06 | 0 | 匹配 | — |
| m72 | product-g | Human toxicity, cancer - organics | 2.05734e-06 | 2.05734e-06 | 0 | 匹配 | — |
| m72 | product-g | Climate change (total) | 6.95782e+06 | 6.95782e+06 | -9.31323e-10 | 匹配 | — |
| m72 | product-g | Climate change - biogenic | 88727.994986 | 88727.994986 | 1.45519e-11 | 匹配 | — |
| m72 | product-g | Human toxicity, non-cancer | 0.000965 | 0.000965 | 4.33681e-19 | 匹配 | — |
| m72 | product-g | Climate change - fossil | 6.86909e+06 | 6.86909e+06 | -9.31323e-10 | 匹配 | — |
| m72 | product-g | Human toxicity, non-cancer - organics | 0.00062 | 0.00062 | 2.1684e-19 | 匹配 | — |
| m72 | product-g | Human toxicity, non-cancer - inorganics | 0.000345 | 0.000345 | 0 | 匹配 | — |
| m72 | product-g | Resource use, fossils | 7.68359e+07 | 7.68359e+07 | 0 | 匹配 | — |
| m72 | product-g | Resource use, minerals and metals | 0.013162 | 0.013162 | 0 | 匹配 | — |
| m72 | product-g | Water use (AWARE) | 1.14564e+06 | 1.14564e+06 | 0 | 匹配 | — |
| m72 | product-g | Land use | 53.719201 | 53.719201 | 0 | 匹配 | — |
| m72 | product-g | Eutrophication, freshwater | 0.002584 | 0.002584 | -8.67362e-19 | 匹配 | — |
| m72 | product-g | Particulate matter | 0.198732 | 0.198732 | -5.55112e-17 | 匹配 | — |
| m72 | product-g | Photochemical ozone formation, human health | 10580.810188 | 10580.810188 | 1.81899e-12 | 匹配 | — |
| m72 | product-g | Acidification | 18222.048065 | 18222.048065 | -3.63798e-12 | 匹配 | — |
| m72 | product-g | Eutrophication, terrestrial | 40164.492117 | 40164.492117 | 7.27596e-12 | 匹配 | — |
| m72 | product-g | Eutrophication, marine | 3667.797576 | 3667.797576 | 4.54747e-13 | 匹配 | — |
| m72 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m72 | product-g | Ionising radiation, human health | 457.610511 | 457.610511 | -1.13687e-13 | 匹配 | — |
| m72 | product-g | Ecotoxicity, freshwater - inorganics | 6867.536011 | 6867.536011 | 3.63798e-12 | 匹配 | — |
| m72 | product-g | Ecotoxicity, freshwater - organics | 6236.988326 | 6236.988326 | -1.81899e-12 | 匹配 | — |
| m73 | product-g | Human toxicity, cancer - inorganics | 3.02697e-06 | 3.02697e-06 | -4.23516e-22 | 匹配 | — |
| m73 | product-g | Ecotoxicity, freshwater | 15060.445887 | 15060.445887 | 7.27596e-12 | 匹配 | — |
| m73 | product-g | Climate change - land use and land use change | 0.000494 | 0.000494 | 1.0842e-19 | 匹配 | — |
| m73 | product-g | Human toxicity, cancer | 5.34042e-06 | 5.34042e-06 | 8.47033e-22 | 匹配 | — |
| m73 | product-g | Human toxicity, cancer - organics | 2.31345e-06 | 2.31345e-06 | 0 | 匹配 | — |
| m73 | product-g | Climate change (total) | 8.8651e+06 | 8.8651e+06 | 1.86265e-09 | 匹配 | — |
| m73 | product-g | Climate change - biogenic | 113711.200756 | 113711.200756 | -1.45519e-11 | 匹配 | — |
| m73 | product-g | Human toxicity, non-cancer | 0.001151 | 0.001151 | -4.33681e-19 | 匹配 | — |
| m73 | product-g | Climate change - fossil | 8.75139e+06 | 8.75139e+06 | 0 | 匹配 | — |
| m73 | product-g | Human toxicity, non-cancer - organics | 0.000793 | 0.000793 | -2.1684e-19 | 匹配 | — |
| m73 | product-g | Human toxicity, non-cancer - inorganics | 0.000359 | 0.000359 | -5.42101e-20 | 匹配 | — |
| m73 | product-g | Resource use, fossils | 9.78736e+07 | 9.78736e+07 | -1.49012e-08 | 匹配 | — |
| m73 | product-g | Resource use, minerals and metals | 0.014746 | 0.014746 | 1.73472e-18 | 匹配 | — |
| m73 | product-g | Water use (AWARE) | 1.38625e+06 | 1.38625e+06 | 2.32831e-10 | 匹配 | — |
| m73 | product-g | Land use | 60.049698 | 60.049698 | -7.10543e-15 | 匹配 | — |
| m73 | product-g | Eutrophication, freshwater | 0.002909 | 0.002909 | 0 | 匹配 | — |
| m73 | product-g | Particulate matter | 0.252807 | 0.252807 | -1.11022e-16 | 匹配 | — |
| m73 | product-g | Photochemical ozone formation, human health | 13149.132612 | 13149.132612 | 1.81899e-12 | 匹配 | — |
| m73 | product-g | Acidification | 22981.95911 | 22981.95911 | 0 | 匹配 | — |
| m73 | product-g | Eutrophication, terrestrial | 49872.506682 | 49872.506682 | -7.27596e-12 | 匹配 | — |
| m73 | product-g | Eutrophication, marine | 4554.302978 | 4554.302978 | 9.09495e-13 | 匹配 | — |
| m73 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m73 | product-g | Ionising radiation, human health | 458.164185 | 458.164185 | 5.68434e-14 | 匹配 | — |
| m73 | product-g | Ecotoxicity, freshwater - inorganics | 7169.406125 | 7169.406125 | 0 | 匹配 | — |
| m73 | product-g | Ecotoxicity, freshwater - organics | 7891.039762 | 7891.039762 | 0 | 匹配 | — |
| m74 | product-g | Human toxicity, cancer - inorganics | 3.13432e-06 | 3.13432e-06 | -4.23516e-22 | 匹配 | — |
| m74 | product-g | Ecotoxicity, freshwater | 16988.962033 | 16988.962033 | 3.63798e-12 | 匹配 | — |
| m74 | product-g | Climate change - land use and land use change | 0.000549 | 0.000549 | 1.0842e-19 | 匹配 | — |
| m74 | product-g | Human toxicity, cancer | 5.7003e-06 | 5.7003e-06 | 0 | 匹配 | — |
| m74 | product-g | Human toxicity, cancer - organics | 2.56598e-06 | 2.56598e-06 | 4.23516e-22 | 匹配 | — |
| m74 | product-g | Climate change (total) | 1.07457e+07 | 1.07457e+07 | -3.72529e-09 | 匹配 | — |
| m74 | product-g | Climate change - biogenic | 138344.354204 | 138344.354204 | 0 | 匹配 | — |
| m74 | product-g | Human toxicity, non-cancer | 0.001335 | 0.001335 | 2.1684e-19 | 匹配 | — |
| m74 | product-g | Climate change - fossil | 1.06073e+07 | 1.06073e+07 | -3.72529e-09 | 匹配 | — |
| m74 | product-g | Human toxicity, non-cancer - organics | 0.000963 | 0.000963 | 1.0842e-19 | 匹配 | — |
| m74 | product-g | Human toxicity, non-cancer - inorganics | 0.000372 | 0.000372 | -5.42101e-20 | 匹配 | — |
| m74 | product-g | Resource use, fossils | 1.18616e+08 | 1.18616e+08 | 1.49012e-08 | 匹配 | — |
| m74 | product-g | Resource use, minerals and metals | 0.016308 | 0.016308 | 3.46945e-18 | 匹配 | — |
| m74 | product-g | Water use (AWARE) | 1.62349e+06 | 1.62349e+06 | 0 | 匹配 | — |
| m74 | product-g | Land use | 66.291495 | 66.291495 | -1.42109e-14 | 匹配 | — |
| m74 | product-g | Eutrophication, freshwater | 0.003229 | 0.003229 | 0 | 匹配 | — |
| m74 | product-g | Particulate matter | 0.306124 | 0.306124 | -1.11022e-16 | 匹配 | — |
| m74 | product-g | Photochemical ozone formation, human health | 15681.468972 | 15681.468972 | -3.63798e-12 | 匹配 | — |
| m74 | product-g | Acidification | 27675.176636 | 27675.176636 | 0 | 匹配 | — |
| m74 | product-g | Eutrophication, terrestrial | 59444.497349 | 59444.497349 | 0 | 匹配 | — |
| m74 | product-g | Eutrophication, marine | 5428.387104 | 5428.387104 | 9.09495e-13 | 匹配 | — |
| m74 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m74 | product-g | Ionising radiation, human health | 458.710102 | 458.710102 | -5.68434e-14 | 匹配 | — |
| m74 | product-g | Ecotoxicity, freshwater - inorganics | 7467.046585 | 7467.046585 | -1.81899e-12 | 匹配 | — |
| m74 | product-g | Ecotoxicity, freshwater - organics | 9521.915447 | 9521.915447 | 0 | 匹配 | — |
| m75 | product-g | Human toxicity, cancer - inorganics | 3.30411e-06 | 3.30411e-06 | 0 | 匹配 | — |
| m75 | product-g | Ecotoxicity, freshwater | 20039.155289 | 20039.155289 | 3.63798e-12 | 匹配 | — |
| m75 | product-g | Climate change - land use and land use change | 0.000635 | 0.000635 | 1.0842e-19 | 匹配 | — |
| m75 | product-g | Human toxicity, cancer | 6.26949e-06 | 6.26949e-06 | 0 | 匹配 | — |
| m75 | product-g | Human toxicity, cancer - organics | 2.96539e-06 | 2.96539e-06 | 0 | 匹配 | — |
| m75 | product-g | Climate change (total) | 1.372e+07 | 1.372e+07 | 1.86265e-09 | 匹配 | — |
| m75 | product-g | Climate change - biogenic | 177304.815444 | 177304.815444 | -2.91038e-11 | 匹配 | — |
| m75 | product-g | Human toxicity, non-cancer | 0.001625 | 0.001625 | 2.1684e-19 | 匹配 | — |
| m75 | product-g | Climate change - fossil | 1.35427e+07 | 1.35427e+07 | 0 | 匹配 | — |
| m75 | product-g | Human toxicity, non-cancer - organics | 0.001232 | 0.001232 | -2.1684e-19 | 匹配 | — |
| m75 | product-g | Human toxicity, non-cancer - inorganics | 0.000393 | 0.000393 | 5.42101e-20 | 匹配 | — |
| m75 | product-g | Resource use, fossils | 1.51424e+08 | 1.51424e+08 | 0 | 匹配 | — |
| m75 | product-g | Resource use, minerals and metals | 0.018778 | 0.018778 | 3.46945e-18 | 匹配 | — |
| m75 | product-g | Water use (AWARE) | 1.99871e+06 | 1.99871e+06 | 4.65661e-10 | 匹配 | — |
| m75 | product-g | Land use | 76.16369 | 76.16369 | 0 | 匹配 | — |
| m75 | product-g | Eutrophication, freshwater | 0.003736 | 0.003736 | 0 | 匹配 | — |
| m75 | product-g | Particulate matter | 0.390452 | 0.390452 | -1.11022e-16 | 匹配 | — |
| m75 | product-g | Photochemical ozone formation, human health | 19686.6806 | 19686.6806 | 0 | 匹配 | — |
| m75 | product-g | Acidification | 35098.096317 | 35098.096317 | -7.27596e-12 | 匹配 | — |
| m75 | product-g | Eutrophication, terrestrial | 74583.816484 | 74583.816484 | 1.45519e-11 | 匹配 | — |
| m75 | product-g | Eutrophication, marine | 6810.862182 | 6810.862182 | 9.09495e-13 | 匹配 | — |
| m75 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m75 | product-g | Ionising radiation, human health | 459.573539 | 459.573539 | 5.68434e-14 | 匹配 | — |
| m75 | product-g | Ecotoxicity, freshwater - inorganics | 7937.802781 | 7937.802781 | 0 | 匹配 | — |
| m75 | product-g | Ecotoxicity, freshwater - organics | 12101.352508 | 12101.352508 | -3.63798e-12 | 匹配 | — |
| m76 | product-g | Human toxicity, cancer - inorganics | 3.21403e-06 | 3.21403e-06 | -4.23516e-22 | 匹配 | — |
| m76 | product-g | Ecotoxicity, freshwater | 18420.940036 | 18420.940036 | 0 | 匹配 | — |
| m76 | product-g | Climate change - land use and land use change | 0.000589 | 0.000589 | 1.0842e-19 | 匹配 | — |
| m76 | product-g | Human toxicity, cancer | 5.96752e-06 | 5.96752e-06 | -8.47033e-22 | 匹配 | — |
| m76 | product-g | Human toxicity, cancer - organics | 2.75349e-06 | 2.75349e-06 | -4.23516e-22 | 匹配 | — |
| m76 | product-g | Climate change (total) | 1.2142e+07 | 1.2142e+07 | 0 | 匹配 | — |
| m76 | product-g | Climate change - biogenic | 156635.170162 | 156635.170162 | 0 | 匹配 | — |
| m76 | product-g | Human toxicity, non-cancer | 0.001471 | 0.001471 | 0 | 匹配 | — |
| m76 | product-g | Climate change - fossil | 1.19854e+07 | 1.19854e+07 | -3.72529e-09 | 匹配 | — |
| m76 | product-g | Human toxicity, non-cancer - organics | 0.001089 | 0.001089 | -2.1684e-19 | 匹配 | — |
| m76 | product-g | Human toxicity, non-cancer - inorganics | 0.000382 | 0.000382 | 0 | 匹配 | — |
| m76 | product-g | Resource use, fossils | 1.34019e+08 | 1.34019e+08 | -1.49012e-08 | 匹配 | — |
| m76 | product-g | Resource use, minerals and metals | 0.017468 | 0.017468 | -3.46945e-18 | 匹配 | — |
| m76 | product-g | Water use (AWARE) | 1.79965e+06 | 1.79965e+06 | 0 | 匹配 | — |
| m76 | product-g | Land use | 70.926207 | 70.926207 | -1.42109e-14 | 匹配 | — |
| m76 | product-g | Eutrophication, freshwater | 0.003467 | 0.003467 | -8.67362e-19 | 匹配 | — |
| m76 | product-g | Particulate matter | 0.345713 | 0.345713 | 0 | 匹配 | — |
| m76 | product-g | Photochemical ozone formation, human health | 17561.800632 | 17561.800632 | 3.63798e-12 | 匹配 | — |
| m76 | product-g | Acidification | 31160.023926 | 31160.023926 | 0 | 匹配 | — |
| m76 | product-g | Eutrophication, terrestrial | 66551.97224 | 66551.97224 | -1.45519e-11 | 匹配 | — |
| m76 | product-g | Eutrophication, marine | 6077.41939 | 6077.41939 | 9.09495e-13 | 匹配 | — |
| m76 | product-g | Ozone depletion | 0.003784 | 0.003784 | 0 | 匹配 | — |
| m76 | product-g | Ionising radiation, human health | 459.115461 | 459.115461 | 5.68434e-14 | 匹配 | — |
| m76 | product-g | Ecotoxicity, freshwater - inorganics | 7688.053079 | 7688.053079 | -3.63798e-12 | 匹配 | — |
| m76 | product-g | Ecotoxicity, freshwater - organics | 10732.886957 | 10732.886957 | 3.63798e-12 | 匹配 | — |
| m77 | product-h | Human toxicity, cancer - inorganics | 1.1746e-05 | 1.1746e-05 | 0 | 匹配 | — |
| m77 | product-h | Ecotoxicity, freshwater | 2432.975064 | 2432.975064 | 9.09495e-13 | 匹配 | — |
| m77 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m77 | product-h | Human toxicity, cancer | 1.71834e-05 | 1.71834e-05 | 0 | 匹配 | — |
| m77 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m77 | product-h | Climate change (total) | 738391.393079 | 738391.393079 | -1.16415e-10 | 匹配 | — |
| m77 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m77 | product-h | Human toxicity, non-cancer | 0.001404 | 0.001404 | -2.1684e-19 | 匹配 | — |
| m77 | product-h | Climate change - fossil | 738259.026665 | 738259.026665 | 1.16415e-10 | 匹配 | — |
| m77 | product-h | Human toxicity, non-cancer - organics | 2.87023e-05 | 2.87023e-05 | 6.77626e-21 | 匹配 | — |
| m77 | product-h | Human toxicity, non-cancer - inorganics | 0.001375 | 0.001375 | 0 | 匹配 | — |
| m77 | product-h | Resource use, fossils | 7.84734e+06 | 7.84734e+06 | 9.31323e-10 | 匹配 | — |
| m77 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m77 | product-h | Water use (AWARE) | 1.38617e+06 | 1.38617e+06 | 0 | 匹配 | — |
| m77 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m77 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m77 | product-h | Particulate matter | 0.018633 | 0.018633 | 0 | 匹配 | — |
| m77 | product-h | Photochemical ozone formation, human health | 5475.826881 | 5475.826881 | 9.09495e-13 | 匹配 | — |
| m77 | product-h | Acidification | 4996.412418 | 4996.412418 | 9.09495e-13 | 匹配 | — |
| m77 | product-h | Eutrophication, terrestrial | 21236.634457 | 21236.634457 | 7.27596e-12 | 匹配 | — |
| m77 | product-h | Eutrophication, marine | 1939.761132 | 1939.761132 | 4.54747e-13 | 匹配 | — |
| m77 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m77 | product-h | Ionising radiation, human health | 2031.180837 | 2031.180837 | 0 | 匹配 | — |
| m77 | product-h | Ecotoxicity, freshwater - inorganics | 1526.927262 | 1526.927262 | 6.82121e-13 | 匹配 | — |
| m77 | product-h | Ecotoxicity, freshwater - organics | 906.047803 | 906.047803 | 0 | 匹配 | — |
| m78 | product-h | Human toxicity, cancer - inorganics | 1.23204e-05 | 1.23204e-05 | -1.69407e-21 | 匹配 | — |
| m78 | product-h | Ecotoxicity, freshwater | 2516.211899 | 2516.211899 | -4.54747e-13 | 匹配 | — |
| m78 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m78 | product-h | Human toxicity, cancer | 1.777e-05 | 1.777e-05 | 0 | 匹配 | — |
| m78 | product-h | Human toxicity, cancer - organics | 5.44956e-06 | 5.44956e-06 | 0 | 匹配 | — |
| m78 | product-h | Climate change (total) | 749530.49684 | 749530.49684 | 0 | 匹配 | — |
| m78 | product-h | Climate change - biogenic | 132.446753 | 132.446753 | 0 | 匹配 | — |
| m78 | product-h | Human toxicity, non-cancer | 0.001473 | 0.001473 | -4.33681e-19 | 匹配 | — |
| m78 | product-h | Climate change - fossil | 749398.048939 | 749398.048939 | 0 | 匹配 | — |
| m78 | product-h | Human toxicity, non-cancer - organics | 2.9179e-05 | 2.9179e-05 | 1.69407e-20 | 匹配 | — |
| m78 | product-h | Human toxicity, non-cancer - inorganics | 0.001444 | 0.001444 | -2.1684e-19 | 匹配 | — |
| m78 | product-h | Resource use, fossils | 7.99286e+06 | 7.99286e+06 | 0 | 匹配 | — |
| m78 | product-h | Resource use, minerals and metals | 0.036152 | 0.036152 | 6.93889e-18 | 匹配 | — |
| m78 | product-h | Water use (AWARE) | 1.3892e+06 | 1.3892e+06 | 0 | 匹配 | — |
| m78 | product-h | Land use | 150.485509 | 150.485509 | 0 | 匹配 | — |
| m78 | product-h | Eutrophication, freshwater | 0.00679 | 0.00679 | -1.73472e-18 | 匹配 | — |
| m78 | product-h | Particulate matter | 0.018805 | 0.018805 | -6.93889e-18 | 匹配 | — |
| m78 | product-h | Photochemical ozone formation, human health | 5479.935487 | 5479.935487 | 2.72848e-12 | 匹配 | — |
| m78 | product-h | Acidification | 5005.217523 | 5005.217523 | -9.09495e-13 | 匹配 | — |
| m78 | product-h | Eutrophication, terrestrial | 21251.956069 | 21251.956069 | 3.63798e-12 | 匹配 | — |
| m78 | product-h | Eutrophication, marine | 1941.161078 | 1941.161078 | -2.27374e-13 | 匹配 | — |
| m78 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m78 | product-h | Ionising radiation, human health | 2280.521615 | 2280.521615 | -4.54747e-13 | 匹配 | — |
| m78 | product-h | Ecotoxicity, freshwater - inorganics | 1590.951785 | 1590.951785 | 4.54747e-13 | 匹配 | — |
| m78 | product-h | Ecotoxicity, freshwater - organics | 925.260115 | 925.260115 | 2.27374e-13 | 匹配 | — |
| m79 | product-h | Human toxicity, cancer - inorganics | 1.15036e-05 | 1.15036e-05 | -1.69407e-21 | 匹配 | — |
| m79 | product-h | Ecotoxicity, freshwater | 2459.936121 | 2459.936121 | -4.54747e-13 | 匹配 | — |
| m79 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m79 | product-h | Human toxicity, cancer | 1.69465e-05 | 1.69465e-05 | 0 | 匹配 | — |
| m79 | product-h | Human toxicity, cancer - organics | 5.44289e-06 | 5.44289e-06 | 8.47033e-22 | 匹配 | — |
| m79 | product-h | Climate change (total) | 722503.451979 | 722503.451979 | -1.16415e-10 | 匹配 | — |
| m79 | product-h | Climate change - biogenic | 132.402105 | 132.402105 | 0 | 匹配 | — |
| m79 | product-h | Human toxicity, non-cancer | 0.001375 | 0.001375 | 0 | 匹配 | — |
| m79 | product-h | Climate change - fossil | 722371.048725 | 722371.048725 | 1.16415e-10 | 匹配 | — |
| m79 | product-h | Human toxicity, non-cancer - organics | 2.84934e-05 | 2.84934e-05 | 0 | 匹配 | — |
| m79 | product-h | Human toxicity, non-cancer - inorganics | 0.001347 | 0.001347 | 0 | 匹配 | — |
| m79 | product-h | Resource use, fossils | 7.59014e+06 | 7.59014e+06 | 0 | 匹配 | — |
| m79 | product-h | Resource use, minerals and metals | 0.03433 | 0.03433 | 6.93889e-18 | 匹配 | — |
| m79 | product-h | Water use (AWARE) | 1.38539e+06 | 1.38539e+06 | -4.65661e-10 | 匹配 | — |
| m79 | product-h | Land use | 139.974548 | 139.974548 | -2.84217e-14 | 匹配 | — |
| m79 | product-h | Eutrophication, freshwater | 0.006784 | 0.006784 | -1.73472e-18 | 匹配 | — |
| m79 | product-h | Particulate matter | 0.018552 | 0.018552 | 0 | 匹配 | — |
| m79 | product-h | Photochemical ozone formation, human health | 5463.892772 | 5463.892772 | 9.09495e-13 | 匹配 | — |
| m79 | product-h | Acidification | 4984.299009 | 4984.299009 | 0 | 匹配 | — |
| m79 | product-h | Eutrophication, terrestrial | 21186.88391 | 21186.88391 | 0 | 匹配 | — |
| m79 | product-h | Eutrophication, marine | 1935.218571 | 1935.218571 | 2.27374e-13 | 匹配 | — |
| m79 | product-h | Ozone depletion | 0.014942 | 0.014942 | 0 | 匹配 | — |
| m79 | product-h | Ionising radiation, human health | 1925.924909 | 1925.924909 | 0 | 匹配 | — |
| m79 | product-h | Ecotoxicity, freshwater - inorganics | 1548.110916 | 1548.110916 | 6.82121e-13 | 匹配 | — |
| m79 | product-h | Ecotoxicity, freshwater - organics | 911.825205 | 911.825205 | -1.13687e-13 | 匹配 | — |
| m8 | product-a | Human toxicity, cancer - inorganics | 2.88945e-09 | 2.88945e-09 | -8.27181e-25 | 匹配 | — |
| m8 | product-a | Ecotoxicity, freshwater | 4.614962 | 4.614962 | 0 | 匹配 | — |
| m8 | product-a | Climate change - land use and land use change | 8.21396e-09 | 8.21396e-09 | 0 | 匹配 | — |
| m8 | product-a | Human toxicity, cancer | 2.92746e-09 | 2.92746e-09 | -4.1359e-25 | 匹配 | — |
| m8 | product-a | Human toxicity, cancer - organics | 3.80098e-11 | 3.80098e-11 | 6.46235e-27 | 匹配 | — |
| m8 | product-a | Climate change (total) | 951.399521 | 951.399521 | 0 | 匹配 | — |
| m8 | product-a | Climate change - biogenic | 1.244994 | 1.244994 | -2.22045e-16 | 匹配 | — |
| m8 | product-a | Human toxicity, non-cancer | 4.01173e-07 | 4.01173e-07 | -1.05879e-22 | 匹配 | — |
| m8 | product-a | Climate change - fossil | 950.154527 | 950.154527 | 0 | 匹配 | — |
| m8 | product-a | Human toxicity, non-cancer - organics | 5.84959e-08 | 5.84959e-08 | -1.98523e-23 | 匹配 | — |
| m8 | product-a | Human toxicity, non-cancer - inorganics | 3.42677e-07 | 3.42677e-07 | -5.29396e-23 | 匹配 | — |
| m8 | product-a | Resource use, fossils | 10699.550548 | 10699.550548 | 0 | 匹配 | — |
| m8 | product-a | Resource use, minerals and metals | 2.34993e-07 | 2.34993e-07 | -5.29396e-23 | 匹配 | — |
| m8 | product-a | Water use (AWARE) | 44.790109 | 44.790109 | 7.10543e-15 | 匹配 | — |
| m8 | product-a | Land use | 0.000939 | 0.000939 | 0 | 匹配 | — |
| m8 | product-a | Eutrophication, freshwater | 4.81899e-08 | 4.81899e-08 | 0 | 匹配 | — |
| m8 | product-a | Particulate matter | 0.000301 | 0.000301 | -1.0842e-19 | 匹配 | — |
| m8 | product-a | Photochemical ozone formation, human health | 9.565626 | 9.565626 | 0 | 匹配 | — |
| m8 | product-a | Acidification | 7.96215 | 7.96215 | -8.88178e-16 | 匹配 | — |
| m8 | product-a | Eutrophication, terrestrial | 38.11944 | 38.11944 | 0 | 匹配 | — |
| m8 | product-a | Eutrophication, marine | 3.480863 | 3.480863 | 4.44089e-16 | 匹配 | — |
| m8 | product-a | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m8 | product-a | Ionising radiation, human health | 42.520409 | 42.520409 | 2.13163e-14 | 匹配 | — |
| m8 | product-a | Ecotoxicity, freshwater - inorganics | 0.26987 | 0.26987 | 0 | 匹配 | — |
| m8 | product-a | Ecotoxicity, freshwater - organics | 4.345091 | 4.345091 | -8.88178e-16 | 匹配 | — |
| m80 | product-h | Human toxicity, cancer - inorganics | 1.27415e-05 | 1.27415e-05 | 1.69407e-21 | 匹配 | — |
| m80 | product-h | Ecotoxicity, freshwater | 2453.712456 | 2453.712456 | 1.36424e-12 | 匹配 | — |
| m80 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m80 | product-h | Human toxicity, cancer | 1.81789e-05 | 1.81789e-05 | 3.38813e-21 | 匹配 | — |
| m80 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m80 | product-h | Climate change (total) | 761218.797539 | 761218.797539 | 0 | 匹配 | — |
| m80 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m80 | product-h | Human toxicity, non-cancer | 0.001523 | 0.001523 | 0 | 匹配 | — |
| m80 | product-h | Climate change - fossil | 761086.431125 | 761086.431125 | 1.16415e-10 | 匹配 | — |
| m80 | product-h | Human toxicity, non-cancer - organics | 2.95199e-05 | 2.95199e-05 | 1.35525e-20 | 匹配 | — |
| m80 | product-h | Human toxicity, non-cancer - inorganics | 0.001493 | 0.001493 | 2.1684e-19 | 匹配 | — |
| m80 | product-h | Resource use, fossils | 8.12434e+06 | 8.12434e+06 | 9.31323e-10 | 匹配 | — |
| m80 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m80 | product-h | Water use (AWARE) | 1.39043e+06 | 1.39043e+06 | -2.32831e-10 | 匹配 | — |
| m80 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m80 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m80 | product-h | Particulate matter | 0.018929 | 0.018929 | 3.46945e-18 | 匹配 | — |
| m80 | product-h | Photochemical ozone formation, human health | 5485.447616 | 5485.447616 | 9.09495e-13 | 匹配 | — |
| m80 | product-h | Acidification | 5013.3164 | 5013.3164 | 9.09495e-13 | 匹配 | — |
| m80 | product-h | Eutrophication, terrestrial | 21274.15971 | 21274.15971 | 7.27596e-12 | 匹配 | — |
| m80 | product-h | Eutrophication, marine | 1943.187734 | 1943.187734 | 4.54747e-13 | 匹配 | — |
| m80 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m80 | product-h | Ionising radiation, human health | 2463.381605 | 2463.381605 | -4.54747e-13 | 匹配 | — |
| m80 | product-h | Ecotoxicity, freshwater - inorganics | 1542.313288 | 1542.313288 | 6.82121e-13 | 匹配 | — |
| m80 | product-h | Ecotoxicity, freshwater - organics | 911.399168 | 911.399168 | 0 | 匹配 | — |
| m81 | product-h | Human toxicity, cancer - inorganics | 8.59564e-05 | 8.59564e-05 | -2.71051e-20 | 匹配 | — |
| m81 | product-h | Ecotoxicity, freshwater | 40144.521726 | 40144.521726 | -2.18279e-11 | 匹配 | — |
| m81 | product-h | Climate change - land use and land use change | 0.001156 | 0.001156 | 0 | 匹配 | — |
| m81 | product-h | Human toxicity, cancer | 9.14939e-05 | 9.14939e-05 | -4.06576e-20 | 匹配 | — |
| m81 | product-h | Human toxicity, cancer - organics | 5.53748e-06 | 5.53748e-06 | 0 | 匹配 | — |
| m81 | product-h | Climate change (total) | 738858.906747 | 738858.906747 | 2.32831e-10 | 匹配 | — |
| m81 | product-h | Climate change - biogenic | 133.382006 | 133.382006 | 0 | 匹配 | — |
| m81 | product-h | Human toxicity, non-cancer | 0.009807 | 0.009807 | -3.46945e-18 | 匹配 | — |
| m81 | product-h | Climate change - fossil | 738725.523585 | 738725.523585 | 2.32831e-10 | 匹配 | — |
| m81 | product-h | Human toxicity, non-cancer - organics | 4.09371e-05 | 4.09371e-05 | 1.35525e-20 | 匹配 | — |
| m81 | product-h | Human toxicity, non-cancer - inorganics | 0.009766 | 0.009766 | -5.20417e-18 | 匹配 | — |
| m81 | product-h | Resource use, fossils | 6.27099e+06 | 6.27099e+06 | 9.31323e-10 | 匹配 | — |
| m81 | product-h | Resource use, minerals and metals | 0.033075 | 0.033075 | 6.93889e-18 | 匹配 | — |
| m81 | product-h | Water use (AWARE) | 3.94044e+07 | 3.94044e+07 | -1.49012e-08 | 匹配 | — |
| m81 | product-h | Land use | 132.330273 | 132.330273 | 0 | 匹配 | — |
| m81 | product-h | Eutrophication, freshwater | 0.006852 | 0.006852 | -1.73472e-18 | 匹配 | — |
| m81 | product-h | Particulate matter | 0.014184 | 0.014184 | -1.73472e-18 | 匹配 | — |
| m81 | product-h | Photochemical ozone formation, human health | 4939.633701 | 4939.633701 | 0 | 匹配 | — |
| m81 | product-h | Acidification | 4255.216461 | 4255.216461 | -9.09495e-13 | 匹配 | — |
| m81 | product-h | Eutrophication, terrestrial | 19037.993839 | 19037.993839 | -3.63798e-12 | 匹配 | — |
| m81 | product-h | Eutrophication, marine | 1739.015874 | 1739.015874 | 2.27374e-13 | 匹配 | — |
| m81 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m81 | product-h | Ionising radiation, human health | 1782.435093 | 1782.435093 | 2.27374e-13 | 匹配 | — |
| m81 | product-h | Ecotoxicity, freshwater - inorganics | 38293.594682 | 38293.594682 | 0 | 匹配 | — |
| m81 | product-h | Ecotoxicity, freshwater - organics | 1850.927044 | 1850.927044 | -2.27374e-13 | 匹配 | — |
| m82 | product-h | Human toxicity, cancer - inorganics | 1.17439e-05 | 1.17439e-05 | 1.69407e-21 | 匹配 | — |
| m82 | product-h | Ecotoxicity, freshwater | 2414.584754 | 2414.584754 | -1.36424e-12 | 匹配 | — |
| m82 | product-h | Climate change - land use and land use change | 0.001137 | 0.001137 | 0 | 匹配 | — |
| m82 | product-h | Human toxicity, cancer | 1.71292e-05 | 1.71292e-05 | 0 | 匹配 | — |
| m82 | product-h | Human toxicity, cancer - organics | 5.3853e-06 | 5.3853e-06 | 8.47033e-22 | 匹配 | — |
| m82 | product-h | Climate change (total) | 734802.158142 | 734802.158142 | -2.32831e-10 | 匹配 | — |
| m82 | product-h | Climate change - biogenic | 131.105268 | 131.105268 | 0 | 匹配 | — |
| m82 | product-h | Human toxicity, non-cancer | 0.001404 | 0.001404 | 0 | 匹配 | — |
| m82 | product-h | Climate change - fossil | 734671.051738 | 734671.051738 | -1.16415e-10 | 匹配 | — |
| m82 | product-h | Human toxicity, non-cancer - organics | 2.85493e-05 | 2.85493e-05 | 6.77626e-21 | 匹配 | — |
| m82 | product-h | Human toxicity, non-cancer - inorganics | 0.001375 | 0.001375 | 2.1684e-19 | 匹配 | — |
| m82 | product-h | Resource use, fossils | 7.84677e+06 | 7.84677e+06 | 0 | 匹配 | — |
| m82 | product-h | Resource use, minerals and metals | 0.032515 | 0.032515 | 0 | 匹配 | — |
| m82 | product-h | Water use (AWARE) | 1.37134e+06 | 1.37134e+06 | -2.32831e-10 | 匹配 | — |
| m82 | product-h | Land use | 130.051492 | 130.051492 | -2.84217e-14 | 匹配 | — |
| m82 | product-h | Eutrophication, freshwater | 0.006715 | 0.006715 | -2.60209e-18 | 匹配 | — |
| m82 | product-h | Particulate matter | 0.018548 | 0.018548 | 0 | 匹配 | — |
| m82 | product-h | Photochemical ozone formation, human health | 5424.177236 | 5424.177236 | 0 | 匹配 | — |
| m82 | product-h | Acidification | 4958.214257 | 4958.214257 | 9.09495e-13 | 匹配 | — |
| m82 | product-h | Eutrophication, terrestrial | 21034.861865 | 21034.861865 | 0 | 匹配 | — |
| m82 | product-h | Eutrophication, marine | 1921.330944 | 1921.330944 | 0 | 匹配 | — |
| m82 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m82 | product-h | Ionising radiation, human health | 2031.180837 | 2031.180837 | 0 | 匹配 | — |
| m82 | product-h | Ecotoxicity, freshwater - inorganics | 1512.778331 | 1512.778331 | -2.27374e-13 | 匹配 | — |
| m82 | product-h | Ecotoxicity, freshwater - organics | 901.806423 | 901.806423 | 0 | 匹配 | — |
| m83 | product-h | Human toxicity, cancer - inorganics | 7.33406e-08 | 7.33406e-08 | 0 | 匹配 | — |
| m83 | product-h | Ecotoxicity, freshwater | 154.452176 | 154.452176 | -2.84217e-14 | 匹配 | — |
| m83 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Human toxicity, cancer | 7.33406e-08 | 7.33406e-08 | 0 | 匹配 | — |
| m83 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Climate change (total) | 44272.116546 | 44272.116546 | 7.27596e-12 | 匹配 | — |
| m83 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Human toxicity, non-cancer | 1.07929e-05 | 1.07929e-05 | 0 | 匹配 | — |
| m83 | product-h | Climate change - fossil | 44272.116546 | 44272.116546 | 7.27596e-12 | 匹配 | — |
| m83 | product-h | Human toxicity, non-cancer - organics | 2.09326e-06 | 2.09326e-06 | 0 | 匹配 | — |
| m83 | product-h | Human toxicity, non-cancer - inorganics | 8.69961e-06 | 8.69961e-06 | 0 | 匹配 | — |
| m83 | product-h | Resource use, fossils | 579646.903449 | 579646.903449 | 0 | 匹配 | — |
| m83 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Water use (AWARE) | 551.674171 | 551.674171 | -5.68434e-13 | 匹配 | — |
| m83 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Particulate matter | 0.001134 | 0.001134 | 2.1684e-19 | 匹配 | — |
| m83 | product-h | Photochemical ozone formation, human health | 153.008301 | 153.008301 | 2.84217e-14 | 匹配 | — |
| m83 | product-h | Acidification | 112.796458 | 112.796458 | 1.42109e-14 | 匹配 | — |
| m83 | product-h | Eutrophication, terrestrial | 568.529885 | 568.529885 | 0 | 匹配 | — |
| m83 | product-h | Eutrophication, marine | 51.915053 | 51.915053 | 0 | 匹配 | — |
| m83 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m83 | product-h | Ionising radiation, human health | 15.251289 | 15.251289 | 0 | 匹配 | — |
| m83 | product-h | Ecotoxicity, freshwater - inorganics | 1.891643 | 1.891643 | -2.22045e-16 | 匹配 | — |
| m83 | product-h | Ecotoxicity, freshwater - organics | 152.560533 | 152.560533 | 0 | 匹配 | — |
| m84 | product-h | Human toxicity, cancer - inorganics | 1.62879e-07 | 1.62879e-07 | -2.64698e-23 | 匹配 | — |
| m84 | product-h | Ecotoxicity, freshwater | 5.564765 | 5.564765 | 8.88178e-16 | 匹配 | — |
| m84 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Human toxicity, cancer | 1.62879e-07 | 1.62879e-07 | -2.64698e-23 | 匹配 | — |
| m84 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Climate change (total) | 3849.758558 | 3849.758558 | 0 | 匹配 | — |
| m84 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Human toxicity, non-cancer | 1.94702e-05 | 1.94702e-05 | -3.38813e-21 | 匹配 | — |
| m84 | product-h | Climate change - fossil | 3849.758558 | 3849.758558 | 0 | 匹配 | — |
| m84 | product-h | Human toxicity, non-cancer - organics | 1.49556e-07 | 1.49556e-07 | -2.64698e-23 | 匹配 | — |
| m84 | product-h | Human toxicity, non-cancer - inorganics | 1.93206e-05 | 1.93206e-05 | 0 | 匹配 | — |
| m84 | product-h | Resource use, fossils | 39694.984066 | 39694.984066 | 0 | 匹配 | — |
| m84 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Water use (AWARE) | 509.757355 | 509.757355 | -4.54747e-13 | 匹配 | — |
| m84 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Particulate matter | 0.000253 | 0.000253 | 0 | 匹配 | — |
| m84 | product-h | Photochemical ozone formation, human health | 7.766024 | 7.766024 | 0 | 匹配 | — |
| m84 | product-h | Acidification | 7.906975 | 7.906975 | 0 | 匹配 | — |
| m84 | product-h | Eutrophication, terrestrial | 31.113634 | 31.113634 | 3.55271e-15 | 匹配 | — |
| m84 | product-h | Eutrophication, marine | 2.841128 | 2.841128 | 4.44089e-16 | 匹配 | — |
| m84 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m84 | product-h | Ionising radiation, human health | 33.870957 | 33.870957 | 7.10543e-15 | 匹配 | — |
| m84 | product-h | Ecotoxicity, freshwater - inorganics | 2.531786 | 2.531786 | 4.44089e-16 | 匹配 | — |
| m84 | product-h | Ecotoxicity, freshwater - organics | 3.03298 | 3.03298 | -4.44089e-16 | 匹配 | — |
| m85 | product-h | Human toxicity, cancer - inorganics | 0.00155 | 0.00155 | 0 | 匹配 | — |
| m85 | product-h | Ecotoxicity, freshwater | 31848.796752 | 31848.796752 | 3.63798e-12 | 匹配 | — |
| m85 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Human toxicity, cancer | 0.00155 | 0.00155 | 0 | 匹配 | — |
| m85 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Climate change (total) | 3.25718e+07 | 3.25718e+07 | -3.72529e-09 | 匹配 | — |
| m85 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Human toxicity, non-cancer | 0.185053 | 0.185053 | -2.77556e-17 | 匹配 | — |
| m85 | product-h | Climate change - fossil | 3.25718e+07 | 3.25718e+07 | -3.72529e-09 | 匹配 | — |
| m85 | product-h | Human toxicity, non-cancer - organics | 0.001206 | 0.001206 | 0 | 匹配 | — |
| m85 | product-h | Human toxicity, non-cancer - inorganics | 0.183847 | 0.183847 | 0 | 匹配 | — |
| m85 | product-h | Resource use, fossils | 3.43617e+08 | 3.43617e+08 | 0 | 匹配 | — |
| m85 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Water use (AWARE) | 4.83024e+06 | 4.83024e+06 | -9.31323e-10 | 匹配 | — |
| m85 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Particulate matter | 0.465665 | 0.465665 | 0 | 匹配 | — |
| m85 | product-h | Photochemical ozone formation, human health | 14394.419627 | 14394.419627 | 0 | 匹配 | — |
| m85 | product-h | Acidification | 25553.5551 | 25553.5551 | 0 | 匹配 | — |
| m85 | product-h | Eutrophication, terrestrial | 56088.3528 | 56088.3528 | 0 | 匹配 | — |
| m85 | product-h | Eutrophication, marine | 5121.68292 | 5121.68292 | 0 | 匹配 | — |
| m85 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m85 | product-h | Ionising radiation, human health | 322302.54366 | 322302.54366 | 5.82077e-11 | 匹配 | — |
| m85 | product-h | Ecotoxicity, freshwater - inorganics | 23955.447314 | 23955.447314 | 0 | 匹配 | — |
| m85 | product-h | Ecotoxicity, freshwater - organics | 7893.349439 | 7893.349439 | 0 | 匹配 | — |
| m86 | product-h | Human toxicity, cancer - inorganics | 0.00197 | 0.00197 | 0 | 匹配 | — |
| m86 | product-h | Ecotoxicity, freshwater | 40491.835488 | 40491.835488 | 0 | 匹配 | — |
| m86 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Human toxicity, cancer | 0.00197 | 0.00197 | 0 | 匹配 | — |
| m86 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Climate change (total) | 4.1411e+07 | 4.1411e+07 | -7.45058e-09 | 匹配 | — |
| m86 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Human toxicity, non-cancer | 0.235272 | 0.235272 | 0 | 匹配 | — |
| m86 | product-h | Climate change - fossil | 4.1411e+07 | 4.1411e+07 | -7.45058e-09 | 匹配 | — |
| m86 | product-h | Human toxicity, non-cancer - organics | 0.001533 | 0.001533 | 0 | 匹配 | — |
| m86 | product-h | Human toxicity, non-cancer - inorganics | 0.233739 | 0.233739 | 0 | 匹配 | — |
| m86 | product-h | Resource use, fossils | 4.36867e+08 | 4.36867e+08 | 0 | 匹配 | — |
| m86 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Water use (AWARE) | 6.14106e+06 | 6.14106e+06 | -9.31323e-10 | 匹配 | — |
| m86 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Particulate matter | 0.592036 | 0.592036 | -1.11022e-16 | 匹配 | — |
| m86 | product-h | Photochemical ozone formation, human health | 18300.737575 | 18300.737575 | 0 | 匹配 | — |
| m86 | product-h | Acidification | 32488.208496 | 32488.208496 | 0 | 匹配 | — |
| m86 | product-h | Eutrophication, terrestrial | 71309.455488 | 71309.455488 | 0 | 匹配 | — |
| m86 | product-h | Eutrophication, marine | 6511.591123 | 6511.591123 | 0 | 匹配 | — |
| m86 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m86 | product-h | Ionising radiation, human health | 409768.120179 | 409768.120179 | 0 | 匹配 | — |
| m86 | product-h | Ecotoxicity, freshwater - inorganics | 30456.410621 | 30456.410621 | 3.63798e-12 | 匹配 | — |
| m86 | product-h | Ecotoxicity, freshwater - organics | 10035.424867 | 10035.424867 | 0 | 匹配 | — |
| m87 | product-h | Human toxicity, cancer - inorganics | 0.002468 | 0.002468 | -4.33681e-19 | 匹配 | — |
| m87 | product-h | Ecotoxicity, freshwater | 50706.335811 | 50706.335811 | 0 | 匹配 | — |
| m87 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Human toxicity, cancer | 0.002468 | 0.002468 | -4.33681e-19 | 匹配 | — |
| m87 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Climate change (total) | 5.18574e+07 | 5.18574e+07 | 0 | 匹配 | — |
| m87 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Human toxicity, non-cancer | 0.294622 | 0.294622 | -5.55112e-17 | 匹配 | — |
| m87 | product-h | Climate change - fossil | 5.18574e+07 | 5.18574e+07 | 0 | 匹配 | — |
| m87 | product-h | Human toxicity, non-cancer - organics | 0.00192 | 0.00192 | 0 | 匹配 | — |
| m87 | product-h | Human toxicity, non-cancer - inorganics | 0.292702 | 0.292702 | -5.55112e-17 | 匹配 | — |
| m87 | product-h | Resource use, fossils | 5.47072e+08 | 5.47072e+08 | 0 | 匹配 | — |
| m87 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Water use (AWARE) | 7.69021e+06 | 7.69021e+06 | 3.72529e-09 | 匹配 | — |
| m87 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Particulate matter | 0.741383 | 0.741383 | 0 | 匹配 | — |
| m87 | product-h | Photochemical ozone formation, human health | 22917.295151 | 22917.295151 | 0 | 匹配 | — |
| m87 | product-h | Acidification | 40683.707964 | 40683.707964 | 0 | 匹配 | — |
| m87 | product-h | Eutrophication, terrestrial | 89298.031392 | 89298.031392 | 0 | 匹配 | — |
| m87 | product-h | Eutrophication, marine | 8154.209909 | 8154.209909 | 0 | 匹配 | — |
| m87 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m87 | product-h | Ionising radiation, human health | 513136.528792 | 513136.528792 | 0 | 匹配 | — |
| m87 | product-h | Ecotoxicity, freshwater - inorganics | 38139.367256 | 38139.367256 | 0 | 匹配 | — |
| m87 | product-h | Ecotoxicity, freshwater - organics | 12566.968555 | 12566.968555 | 0 | 匹配 | — |
| m88 | product-h | Human toxicity, cancer - inorganics | 0.001974 | 0.001974 | 0 | 匹配 | — |
| m88 | product-h | Ecotoxicity, freshwater | 41123.600585 | 41123.600585 | 0 | 匹配 | — |
| m88 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Human toxicity, cancer | 0.001974 | 0.001974 | 0 | 匹配 | — |
| m88 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Climate change (total) | 4.52682e+07 | 4.52682e+07 | -7.45058e-09 | 匹配 | — |
| m88 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Human toxicity, non-cancer | 0.235783 | 0.235783 | 0 | 匹配 | — |
| m88 | product-h | Climate change - fossil | 4.52682e+07 | 4.52682e+07 | -7.45058e-09 | 匹配 | — |
| m88 | product-h | Human toxicity, non-cancer - organics | 0.001621 | 0.001621 | 0 | 匹配 | — |
| m88 | product-h | Human toxicity, non-cancer - inorganics | 0.234162 | 0.234162 | 0 | 匹配 | — |
| m88 | product-h | Resource use, fossils | 5.49308e+08 | 5.49308e+08 | 0 | 匹配 | — |
| m88 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Water use (AWARE) | 8.44047e+06 | 8.44047e+06 | -3.72529e-09 | 匹配 | — |
| m88 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Particulate matter | 0.587716 | 0.587716 | 0 | 匹配 | — |
| m88 | product-h | Photochemical ozone formation, human health | 19078.545369 | 19078.545369 | 0 | 匹配 | — |
| m88 | product-h | Acidification | 33521.698404 | 33521.698404 | 0 | 匹配 | — |
| m88 | product-h | Eutrophication, terrestrial | 74415.02616 | 74415.02616 | 1.45519e-11 | 匹配 | — |
| m88 | product-h | Eutrophication, marine | 6795.174924 | 6795.174924 | 0 | 匹配 | — |
| m88 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m88 | product-h | Ionising radiation, human health | 857082.325824 | 857082.325824 | 0 | 匹配 | — |
| m88 | product-h | Ecotoxicity, freshwater - inorganics | 30511.493805 | 30511.493805 | 0 | 匹配 | — |
| m88 | product-h | Ecotoxicity, freshwater - organics | 10612.10678 | 10612.10678 | 0 | 匹配 | — |
| m89 | product-h | Human toxicity, cancer - inorganics | 0.003041 | 0.003041 | 0 | 匹配 | — |
| m89 | product-h | Ecotoxicity, freshwater | 62492.297723 | 62492.297723 | 1.45519e-11 | 匹配 | — |
| m89 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Human toxicity, cancer | 0.003041 | 0.003041 | 0 | 匹配 | — |
| m89 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Climate change (total) | 6.39109e+07 | 6.39109e+07 | 0 | 匹配 | — |
| m89 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Human toxicity, non-cancer | 0.363103 | 0.363103 | 0 | 匹配 | — |
| m89 | product-h | Climate change - fossil | 6.39109e+07 | 6.39109e+07 | 0 | 匹配 | — |
| m89 | product-h | Human toxicity, non-cancer - organics | 0.002366 | 0.002366 | -4.33681e-19 | 匹配 | — |
| m89 | product-h | Human toxicity, non-cancer - inorganics | 0.360737 | 0.360737 | 5.55112e-17 | 匹配 | — |
| m89 | product-h | Resource use, fossils | 6.74231e+08 | 6.74231e+08 | 0 | 匹配 | — |
| m89 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Water use (AWARE) | 9.47769e+06 | 9.47769e+06 | -3.72529e-09 | 匹配 | — |
| m89 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Particulate matter | 0.913707 | 0.913707 | -1.11022e-16 | 匹配 | — |
| m89 | product-h | Photochemical ozone formation, human health | 28244.092355 | 28244.092355 | 0 | 匹配 | — |
| m89 | product-h | Acidification | 50140.053504 | 50140.053504 | -7.27596e-12 | 匹配 | — |
| m89 | product-h | Eutrophication, terrestrial | 110054.080512 | 110054.080512 | -1.45519e-11 | 匹配 | — |
| m89 | product-h | Eutrophication, marine | 10049.539277 | 10049.539277 | 0 | 匹配 | — |
| m89 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m89 | product-h | Ionising radiation, human health | 632407.7695 | 632407.7695 | 1.16415e-10 | 匹配 | — |
| m89 | product-h | Ecotoxicity, freshwater - inorganics | 47004.31722 | 47004.31722 | 0 | 匹配 | — |
| m89 | product-h | Ecotoxicity, freshwater - organics | 15487.980503 | 15487.980503 | 0 | 匹配 | — |
| m9 | product-a | Human toxicity, cancer - inorganics | 5.53803e-07 | 5.53803e-07 | 0 | 匹配 | — |
| m9 | product-a | Ecotoxicity, freshwater | 9366.195239 | 9366.195239 | 3.63798e-12 | 匹配 | — |
| m9 | product-a | Climate change - land use and land use change | 0.000282 | 0.000282 | 0 | 匹配 | — |
| m9 | product-a | Human toxicity, cancer | 1.85843e-06 | 1.85843e-06 | -2.11758e-22 | 匹配 | — |
| m9 | product-a | Human toxicity, cancer - organics | 1.30463e-06 | 1.30463e-06 | -4.23516e-22 | 匹配 | — |
| m9 | product-a | Climate change (total) | 8.55561e+06 | 8.55561e+06 | 3.72529e-09 | 匹配 | — |
| m9 | product-a | Climate change - biogenic | 69417.770736 | 69417.770736 | 0 | 匹配 | — |
| m9 | product-a | Human toxicity, non-cancer | 0.000831 | 0.000831 | 0 | 匹配 | — |
| m9 | product-a | Climate change - fossil | 8.4862e+06 | 8.4862e+06 | 3.72529e-09 | 匹配 | — |
| m9 | product-a | Human toxicity, non-cancer - organics | 0.000761 | 0.000761 | 0 | 匹配 | — |
| m9 | product-a | Human toxicity, non-cancer - inorganics | 6.94358e-05 | 6.94358e-05 | 0 | 匹配 | — |
| m9 | product-a | Resource use, fossils | 1.37589e+08 | 1.37589e+08 | 2.98023e-08 | 匹配 | — |
| m9 | product-a | Resource use, minerals and metals | 0.00807 | 0.00807 | -1.73472e-18 | 匹配 | — |
| m9 | product-a | Water use (AWARE) | 1.45139e+06 | 1.45139e+06 | 0 | 匹配 | — |
| m9 | product-a | Land use | 32.24723 | 32.24723 | 0 | 匹配 | — |
| m9 | product-a | Eutrophication, freshwater | 0.001655 | 0.001655 | 0 | 匹配 | — |
| m9 | product-a | Particulate matter | 0.144257 | 0.144257 | 0 | 匹配 | — |
| m9 | product-a | Photochemical ozone formation, human health | 8250.755156 | 8250.755156 | -1.81899e-12 | 匹配 | — |
| m9 | product-a | Acidification | 11181.683676 | 11181.683676 | -1.81899e-12 | 匹配 | — |
| m9 | product-a | Eutrophication, terrestrial | 31444.981159 | 31444.981159 | -3.63798e-12 | 匹配 | — |
| m9 | product-a | Eutrophication, marine | 2871.498433 | 2871.498433 | 0 | 匹配 | — |
| m9 | product-a | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m9 | product-a | Ionising radiation, human health | 823985.836656 | 823985.836656 | 0 | 匹配 | — |
| m9 | product-a | Ecotoxicity, freshwater - inorganics | 1536.830167 | 1536.830167 | -2.27374e-13 | 匹配 | — |
| m9 | product-a | Ecotoxicity, freshwater - organics | 7829.365072 | 7829.365072 | 2.72848e-12 | 匹配 | — |
| m90 | product-h | Human toxicity, cancer - inorganics | 0.002572 | 0.002572 | 0 | 匹配 | — |
| m90 | product-h | Ecotoxicity, freshwater | 52842.303019 | 52842.303019 | 0 | 匹配 | — |
| m90 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Human toxicity, cancer | 0.002572 | 0.002572 | 0 | 匹配 | — |
| m90 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Climate change (total) | 5.40418e+07 | 5.40418e+07 | 0 | 匹配 | — |
| m90 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Human toxicity, non-cancer | 0.307033 | 0.307033 | 0 | 匹配 | — |
| m90 | product-h | Climate change - fossil | 5.40418e+07 | 5.40418e+07 | 0 | 匹配 | — |
| m90 | product-h | Human toxicity, non-cancer - organics | 0.002001 | 0.002001 | 0 | 匹配 | — |
| m90 | product-h | Human toxicity, non-cancer - inorganics | 0.305032 | 0.305032 | 0 | 匹配 | — |
| m90 | product-h | Resource use, fossils | 5.70117e+08 | 5.70117e+08 | -1.19209e-07 | 匹配 | — |
| m90 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Water use (AWARE) | 8.01415e+06 | 8.01415e+06 | 0 | 匹配 | — |
| m90 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Particulate matter | 0.772613 | 0.772613 | 0 | 匹配 | — |
| m90 | product-h | Photochemical ozone formation, human health | 23882.669402 | 23882.669402 | 0 | 匹配 | — |
| m90 | product-h | Acidification | 42397.479324 | 42397.479324 | -7.27596e-12 | 匹配 | — |
| m90 | product-h | Eutrophication, terrestrial | 93059.645472 | 93059.645472 | -1.45519e-11 | 匹配 | — |
| m90 | product-h | Eutrophication, marine | 8497.700021 | 8497.700021 | 0 | 匹配 | — |
| m90 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m90 | product-h | Ionising radiation, human health | 534752.028726 | 534752.028726 | 1.16415e-10 | 匹配 | — |
| m90 | product-h | Ecotoxicity, freshwater - inorganics | 39745.96013 | 39745.96013 | 0 | 匹配 | — |
| m90 | product-h | Ecotoxicity, freshwater - organics | 13096.342889 | 13096.342889 | 0 | 匹配 | — |
| m91 | product-h | Human toxicity, cancer - inorganics | 0.002837 | 0.002837 | -8.67362e-19 | 匹配 | — |
| m91 | product-h | Ecotoxicity, freshwater | 58292.070779 | 58292.070779 | -7.27596e-12 | 匹配 | — |
| m91 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Human toxicity, cancer | 0.002837 | 0.002837 | -8.67362e-19 | 匹配 | — |
| m91 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Climate change (total) | 5.96153e+07 | 5.96153e+07 | -7.45058e-09 | 匹配 | — |
| m91 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Human toxicity, non-cancer | 0.338698 | 0.338698 | 0 | 匹配 | — |
| m91 | product-h | Climate change - fossil | 5.96153e+07 | 5.96153e+07 | -7.45058e-09 | 匹配 | — |
| m91 | product-h | Human toxicity, non-cancer - organics | 0.002207 | 0.002207 | -4.33681e-19 | 匹配 | — |
| m91 | product-h | Human toxicity, non-cancer - inorganics | 0.336491 | 0.336491 | 0 | 匹配 | — |
| m91 | product-h | Resource use, fossils | 6.28915e+08 | 6.28915e+08 | 0 | 匹配 | — |
| m91 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Water use (AWARE) | 8.84067e+06 | 8.84067e+06 | -1.86265e-09 | 匹配 | — |
| m91 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Particulate matter | 0.852295 | 0.852295 | 0 | 匹配 | — |
| m91 | product-h | Photochemical ozone formation, human health | 26345.752846 | 26345.752846 | 0 | 匹配 | — |
| m91 | product-h | Acidification | 46770.044537 | 46770.044537 | 0 | 匹配 | — |
| m91 | product-h | Eutrophication, terrestrial | 102657.13511 | 102657.13511 | 0 | 匹配 | — |
| m91 | product-h | Eutrophication, marine | 9374.090507 | 9374.090507 | 0 | 匹配 | — |
| m91 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m91 | product-h | Ionising radiation, human health | 589902.432843 | 589902.432843 | 1.16415e-10 | 匹配 | — |
| m91 | product-h | Ecotoxicity, freshwater - inorganics | 43845.067091 | 43845.067091 | -7.27596e-12 | 匹配 | — |
| m91 | product-h | Ecotoxicity, freshwater - organics | 14447.003688 | 14447.003688 | -1.81899e-12 | 匹配 | — |
| m92 | product-h | Human toxicity, cancer - inorganics | 1.22949e-05 | 1.22949e-05 | -1.69407e-21 | 匹配 | — |
| m92 | product-h | Ecotoxicity, freshwater | 2686.912903 | 2686.912903 | 9.09495e-13 | 匹配 | — |
| m92 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m92 | product-h | Human toxicity, cancer | 1.77323e-05 | 1.77323e-05 | 0 | 匹配 | — |
| m92 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m92 | product-h | Climate change (total) | 818609.722636 | 818609.722636 | -1.16415e-10 | 匹配 | — |
| m92 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m92 | product-h | Human toxicity, non-cancer | 0.001473 | 0.001473 | 0 | 匹配 | — |
| m92 | product-h | Climate change - fossil | 818477.356223 | 818477.356223 | 0 | 匹配 | — |
| m92 | product-h | Human toxicity, non-cancer - organics | 3.2371e-05 | 3.2371e-05 | 0 | 匹配 | — |
| m92 | product-h | Human toxicity, non-cancer - inorganics | 0.00144 | 0.00144 | 0 | 匹配 | — |
| m92 | product-h | Resource use, fossils | 8.8723e+06 | 8.8723e+06 | 0 | 匹配 | — |
| m92 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m92 | product-h | Water use (AWARE) | 1.3884e+06 | 1.3884e+06 | -2.32831e-10 | 匹配 | — |
| m92 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m92 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m92 | product-h | Particulate matter | 0.021563 | 0.021563 | 0 | 匹配 | — |
| m92 | product-h | Photochemical ozone formation, human health | 5738.816213 | 5738.816213 | 9.09495e-13 | 匹配 | — |
| m92 | product-h | Acidification | 5196.944285 | 5196.944285 | 0 | 匹配 | — |
| m92 | product-h | Eutrophication, terrestrial | 22222.913889 | 22222.913889 | 0 | 匹配 | — |
| m92 | product-h | Eutrophication, marine | 2029.822798 | 2029.822798 | 2.27374e-13 | 匹配 | — |
| m92 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m92 | product-h | Ionising radiation, human health | 2145.322232 | 2145.322232 | 0 | 匹配 | — |
| m92 | product-h | Ecotoxicity, freshwater - inorganics | 1536.591028 | 1536.591028 | 6.82121e-13 | 匹配 | — |
| m92 | product-h | Ecotoxicity, freshwater - organics | 1150.321875 | 1150.321875 | 2.27374e-13 | 匹配 | — |
| m93 | product-h | Human toxicity, cancer - inorganics | 3.12665e-07 | 3.12665e-07 | -5.29396e-23 | 匹配 | — |
| m93 | product-h | Ecotoxicity, freshwater | 93.920898 | 93.920898 | 0 | 匹配 | — |
| m93 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Human toxicity, cancer | 3.12665e-07 | 3.12665e-07 | -5.29396e-23 | 匹配 | — |
| m93 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Climate change (total) | 32096.454453 | 32096.454453 | 0 | 匹配 | — |
| m93 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Human toxicity, non-cancer | 3.8514e-05 | 3.8514e-05 | 0 | 匹配 | — |
| m93 | product-h | Climate change - fossil | 32096.454453 | 32096.454453 | 0 | 匹配 | — |
| m93 | product-h | Human toxicity, non-cancer - organics | 1.42586e-06 | 1.42586e-06 | 2.11758e-22 | 匹配 | — |
| m93 | product-h | Human toxicity, non-cancer - inorganics | 3.70881e-05 | 3.70881e-05 | 0 | 匹配 | — |
| m93 | product-h | Resource use, fossils | 405620.785646 | 405620.785646 | 0 | 匹配 | — |
| m93 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Water use (AWARE) | 1167.292955 | 1167.292955 | 6.82121e-13 | 匹配 | — |
| m93 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Particulate matter | 0.001543 | 0.001543 | 0 | 匹配 | — |
| m93 | product-h | Photochemical ozone formation, human health | 102.215008 | 102.215008 | 0 | 匹配 | — |
| m93 | product-h | Acidification | 79.828434 | 79.828434 | 1.42109e-14 | 匹配 | — |
| m93 | product-h | Eutrophication, terrestrial | 386.635914 | 386.635914 | 0 | 匹配 | — |
| m93 | product-h | Eutrophication, marine | 35.305486 | 35.305486 | -7.10543e-15 | 匹配 | — |
| m93 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m93 | product-h | Ionising radiation, human health | 65.019149 | 65.019149 | 1.42109e-14 | 匹配 | — |
| m93 | product-h | Ecotoxicity, freshwater - inorganics | 5.240337 | 5.240337 | -8.88178e-16 | 匹配 | — |
| m93 | product-h | Ecotoxicity, freshwater - organics | 88.68056 | 88.68056 | 0 | 匹配 | — |
| m94 | product-h | Human toxicity, cancer - inorganics | 5.12031e-07 | 5.12031e-07 | 0 | 匹配 | — |
| m94 | product-h | Ecotoxicity, freshwater | 104.222129 | 104.222129 | 0 | 匹配 | — |
| m94 | product-h | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Human toxicity, cancer | 5.12031e-07 | 5.12031e-07 | 0 | 匹配 | — |
| m94 | product-h | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Climate change (total) | 195330.084834 | 195330.084834 | 0 | 匹配 | — |
| m94 | product-h | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Human toxicity, non-cancer | 6.24207e-05 | 6.24207e-05 | 0 | 匹配 | — |
| m94 | product-h | Climate change - fossil | 195330.084834 | 195330.084834 | 0 | 匹配 | — |
| m94 | product-h | Human toxicity, non-cancer - organics | 1.68391e-06 | 1.68391e-06 | 2.11758e-22 | 匹配 | — |
| m94 | product-h | Human toxicity, non-cancer - inorganics | 6.07368e-05 | 6.07368e-05 | 0 | 匹配 | — |
| m94 | product-h | Resource use, fossils | 489253.837047 | 489253.837047 | 1.16415e-10 | 匹配 | — |
| m94 | product-h | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Water use (AWARE) | 2874.245001 | 2874.245001 | -1.81899e-12 | 匹配 | — |
| m94 | product-h | Land use | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Particulate matter | 0.002436 | 0.002436 | 4.33681e-19 | 匹配 | — |
| m94 | product-h | Photochemical ozone formation, human health | 176.494191 | 176.494191 | 0 | 匹配 | — |
| m94 | product-h | Acidification | 152.535162 | 152.535162 | 0 | 匹配 | — |
| m94 | product-h | Eutrophication, terrestrial | 694.915917 | 694.915917 | 1.13687e-13 | 匹配 | — |
| m94 | product-h | Eutrophication, marine | 63.455937 | 63.455937 | 7.10543e-15 | 匹配 | — |
| m94 | product-h | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m94 | product-h | Ionising radiation, human health | 106.477622 | 106.477622 | 0 | 匹配 | — |
| m94 | product-h | Ecotoxicity, freshwater - inorganics | 8.326021 | 8.326021 | 0 | 匹配 | — |
| m94 | product-h | Ecotoxicity, freshwater - organics | 95.896108 | 95.896108 | 0 | 匹配 | — |
| m95 | product-h | Human toxicity, cancer - inorganics | 0.001562 | 0.001562 | 0 | 匹配 | — |
| m95 | product-h | Ecotoxicity, freshwater | 34535.709655 | 34535.709655 | -7.27596e-12 | 匹配 | — |
| m95 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m95 | product-h | Human toxicity, cancer | 0.001568 | 0.001568 | 2.1684e-19 | 匹配 | — |
| m95 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m95 | product-h | Climate change (total) | 3.33904e+07 | 3.33904e+07 | 3.72529e-09 | 匹配 | — |
| m95 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m95 | product-h | Human toxicity, non-cancer | 0.186526 | 0.186526 | 2.77556e-17 | 匹配 | — |
| m95 | product-h | Climate change - fossil | 3.33902e+07 | 3.33902e+07 | 3.72529e-09 | 匹配 | — |
| m95 | product-h | Human toxicity, non-cancer - organics | 0.001238 | 0.001238 | -2.1684e-19 | 匹配 | — |
| m95 | product-h | Human toxicity, non-cancer - inorganics | 0.185288 | 0.185288 | 2.77556e-17 | 匹配 | — |
| m95 | product-h | Resource use, fossils | 3.5249e+08 | 3.5249e+08 | 5.96046e-08 | 匹配 | — |
| m95 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m95 | product-h | Water use (AWARE) | 6.21864e+06 | 6.21864e+06 | -6.51926e-09 | 匹配 | — |
| m95 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m95 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m95 | product-h | Particulate matter | 0.487228 | 0.487228 | -1.66533e-16 | 匹配 | — |
| m95 | product-h | Photochemical ozone formation, human health | 20133.23584 | 20133.23584 | 0 | 匹配 | — |
| m95 | product-h | Acidification | 30750.499385 | 30750.499385 | -3.63798e-12 | 匹配 | — |
| m95 | product-h | Eutrophication, terrestrial | 78311.266689 | 78311.266689 | 0 | 匹配 | — |
| m95 | product-h | Eutrophication, marine | 7151.505718 | 7151.505718 | 0 | 匹配 | — |
| m95 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m95 | product-h | Ionising radiation, human health | 324447.865892 | 324447.865892 | 0 | 匹配 | — |
| m95 | product-h | Ecotoxicity, freshwater - inorganics | 25492.038341 | 25492.038341 | -3.63798e-12 | 匹配 | — |
| m95 | product-h | Ecotoxicity, freshwater - organics | 9043.671314 | 9043.671314 | -3.63798e-12 | 匹配 | — |
| m96 | product-h | Human toxicity, cancer - inorganics | 0.001983 | 0.001983 | -8.67362e-19 | 匹配 | — |
| m96 | product-h | Ecotoxicity, freshwater | 43178.748391 | 43178.748391 | 0 | 匹配 | — |
| m96 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m96 | product-h | Human toxicity, cancer | 0.001988 | 0.001988 | -8.67362e-19 | 匹配 | — |
| m96 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m96 | product-h | Climate change (total) | 4.22296e+07 | 4.22296e+07 | 7.45058e-09 | 匹配 | — |
| m96 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m96 | product-h | Human toxicity, non-cancer | 0.236745 | 0.236745 | 0 | 匹配 | — |
| m96 | product-h | Climate change - fossil | 4.22295e+07 | 4.22295e+07 | 7.45058e-09 | 匹配 | — |
| m96 | product-h | Human toxicity, non-cancer - organics | 0.001566 | 0.001566 | 0 | 匹配 | — |
| m96 | product-h | Human toxicity, non-cancer - inorganics | 0.23518 | 0.23518 | 0 | 匹配 | — |
| m96 | product-h | Resource use, fossils | 4.4574e+08 | 4.4574e+08 | 5.96046e-08 | 匹配 | — |
| m96 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m96 | product-h | Water use (AWARE) | 7.52946e+06 | 7.52946e+06 | -9.31323e-10 | 匹配 | — |
| m96 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m96 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m96 | product-h | Particulate matter | 0.613598 | 0.613598 | -2.22045e-16 | 匹配 | — |
| m96 | product-h | Photochemical ozone formation, human health | 24039.553789 | 24039.553789 | 3.63798e-12 | 匹配 | — |
| m96 | product-h | Acidification | 37685.152781 | 37685.152781 | -7.27596e-12 | 匹配 | — |
| m96 | product-h | Eutrophication, terrestrial | 93532.369377 | 93532.369377 | -1.45519e-11 | 匹配 | — |
| m96 | product-h | Eutrophication, marine | 8541.413921 | 8541.413921 | 0 | 匹配 | — |
| m96 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m96 | product-h | Ionising radiation, human health | 411913.442411 | 411913.442411 | 0 | 匹配 | — |
| m96 | product-h | Ecotoxicity, freshwater - inorganics | 31993.001648 | 31993.001648 | -3.63798e-12 | 匹配 | — |
| m96 | product-h | Ecotoxicity, freshwater - organics | 11185.746742 | 11185.746742 | -5.45697e-12 | 匹配 | — |
| m97 | product-h | Human toxicity, cancer - inorganics | 0.00248 | 0.00248 | -8.67362e-19 | 匹配 | — |
| m97 | product-h | Ecotoxicity, freshwater | 53393.248714 | 53393.248714 | 0 | 匹配 | — |
| m97 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m97 | product-h | Human toxicity, cancer | 0.002485 | 0.002485 | -8.67362e-19 | 匹配 | — |
| m97 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m97 | product-h | Climate change (total) | 5.2676e+07 | 5.2676e+07 | 7.45058e-09 | 匹配 | — |
| m97 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m97 | product-h | Human toxicity, non-cancer | 0.296095 | 0.296095 | 0 | 匹配 | — |
| m97 | product-h | Climate change - fossil | 5.26758e+07 | 5.26758e+07 | 7.45058e-09 | 匹配 | — |
| m97 | product-h | Human toxicity, non-cancer - organics | 0.001952 | 0.001952 | 0 | 匹配 | — |
| m97 | product-h | Human toxicity, non-cancer - inorganics | 0.294143 | 0.294143 | -5.55112e-17 | 匹配 | — |
| m97 | product-h | Resource use, fossils | 5.55944e+08 | 5.55944e+08 | 1.19209e-07 | 匹配 | — |
| m97 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m97 | product-h | Water use (AWARE) | 9.07861e+06 | 9.07861e+06 | -3.72529e-09 | 匹配 | — |
| m97 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m97 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m97 | product-h | Particulate matter | 0.762946 | 0.762946 | 0 | 匹配 | — |
| m97 | product-h | Photochemical ozone formation, human health | 28656.111365 | 28656.111365 | 3.63798e-12 | 匹配 | — |
| m97 | product-h | Acidification | 45880.652249 | 45880.652249 | -7.27596e-12 | 匹配 | — |
| m97 | product-h | Eutrophication, terrestrial | 111520.945281 | 111520.945281 | 0 | 匹配 | — |
| m97 | product-h | Eutrophication, marine | 10184.032707 | 10184.032707 | 0 | 匹配 | — |
| m97 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m97 | product-h | Ionising radiation, human health | 515281.851024 | 515281.851024 | 0 | 匹配 | — |
| m97 | product-h | Ecotoxicity, freshwater - inorganics | 39675.958284 | 39675.958284 | 0 | 匹配 | — |
| m97 | product-h | Ecotoxicity, freshwater - organics | 13717.29043 | 13717.29043 | -3.63798e-12 | 匹配 | — |
| m98 | product-h | Human toxicity, cancer - inorganics | 0.001986 | 0.001986 | -4.33681e-19 | 匹配 | — |
| m98 | product-h | Ecotoxicity, freshwater | 43810.513488 | 43810.513488 | 0 | 匹配 | — |
| m98 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m98 | product-h | Human toxicity, cancer | 0.001992 | 0.001992 | -4.33681e-19 | 匹配 | — |
| m98 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m98 | product-h | Climate change (total) | 4.60868e+07 | 4.60868e+07 | 7.45058e-09 | 匹配 | — |
| m98 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m98 | product-h | Human toxicity, non-cancer | 0.237256 | 0.237256 | 0 | 匹配 | — |
| m98 | product-h | Climate change - fossil | 4.60867e+07 | 4.60867e+07 | 7.45058e-09 | 匹配 | — |
| m98 | product-h | Human toxicity, non-cancer - organics | 0.001654 | 0.001654 | -2.1684e-19 | 匹配 | — |
| m98 | product-h | Human toxicity, non-cancer - inorganics | 0.235602 | 0.235602 | 2.77556e-17 | 匹配 | — |
| m98 | product-h | Resource use, fossils | 5.5818e+08 | 5.5818e+08 | 0 | 匹配 | — |
| m98 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m98 | product-h | Water use (AWARE) | 9.82887e+06 | 9.82887e+06 | -1.49012e-08 | 匹配 | — |
| m98 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m98 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m98 | product-h | Particulate matter | 0.609279 | 0.609279 | -1.11022e-16 | 匹配 | — |
| m98 | product-h | Photochemical ozone formation, human health | 24817.361582 | 24817.361582 | 3.63798e-12 | 匹配 | — |
| m98 | product-h | Acidification | 38718.642689 | 38718.642689 | 0 | 匹配 | — |
| m98 | product-h | Eutrophication, terrestrial | 96637.940049 | 96637.940049 | 0 | 匹配 | — |
| m98 | product-h | Eutrophication, marine | 8824.997722 | 8824.997722 | 0 | 匹配 | — |
| m98 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m98 | product-h | Ionising radiation, human health | 859227.648056 | 859227.648056 | 0 | 匹配 | — |
| m98 | product-h | Ecotoxicity, freshwater - inorganics | 32048.084833 | 32048.084833 | 0 | 匹配 | — |
| m98 | product-h | Ecotoxicity, freshwater - organics | 11762.428655 | 11762.428655 | -5.45697e-12 | 匹配 | — |
| m99 | product-h | Human toxicity, cancer - inorganics | 0.003053 | 0.003053 | -8.67362e-19 | 匹配 | — |
| m99 | product-h | Ecotoxicity, freshwater | 65179.210626 | 65179.210626 | 7.27596e-12 | 匹配 | — |
| m99 | product-h | Climate change - land use and land use change | 0.001148 | 0.001148 | 0 | 匹配 | — |
| m99 | product-h | Human toxicity, cancer | 0.003059 | 0.003059 | -8.67362e-19 | 匹配 | — |
| m99 | product-h | Human toxicity, cancer - organics | 5.43738e-06 | 5.43738e-06 | 0 | 匹配 | — |
| m99 | product-h | Climate change (total) | 6.47295e+07 | 6.47295e+07 | 0 | 匹配 | — |
| m99 | product-h | Climate change - biogenic | 132.365266 | 132.365266 | 0 | 匹配 | — |
| m99 | product-h | Human toxicity, non-cancer | 0.364576 | 0.364576 | 0 | 匹配 | — |
| m99 | product-h | Climate change - fossil | 6.47293e+07 | 6.47293e+07 | 0 | 匹配 | — |
| m99 | product-h | Human toxicity, non-cancer - organics | 0.002399 | 0.002399 | -4.33681e-19 | 匹配 | — |
| m99 | product-h | Human toxicity, non-cancer - inorganics | 0.362177 | 0.362177 | 0 | 匹配 | — |
| m99 | product-h | Resource use, fossils | 6.83103e+08 | 6.83103e+08 | 0 | 匹配 | — |
| m99 | product-h | Resource use, minerals and metals | 0.032827 | 0.032827 | 6.93889e-18 | 匹配 | — |
| m99 | product-h | Water use (AWARE) | 1.08661e+07 | 1.08661e+07 | -1.86265e-09 | 匹配 | — |
| m99 | product-h | Land use | 131.301838 | 131.301838 | 2.84217e-14 | 匹配 | — |
| m99 | product-h | Eutrophication, freshwater | 0.006779 | 0.006779 | -8.67362e-19 | 匹配 | — |
| m99 | product-h | Particulate matter | 0.93527 | 0.93527 | 0 | 匹配 | — |
| m99 | product-h | Photochemical ozone formation, human health | 33982.908568 | 33982.908568 | -7.27596e-12 | 匹配 | — |
| m99 | product-h | Acidification | 55336.997789 | 55336.997789 | -1.45519e-11 | 匹配 | — |
| m99 | product-h | Eutrophication, terrestrial | 132276.994401 | 132276.994401 | -5.82077e-11 | 匹配 | — |
| m99 | product-h | Eutrophication, marine | 12079.362075 | 12079.362075 | 0 | 匹配 | — |
| m99 | product-h | Ozone depletion | 0.020318 | 0.020318 | 0 | 匹配 | — |
| m99 | product-h | Ionising radiation, human health | 634553.091731 | 634553.091731 | 0 | 匹配 | — |
| m99 | product-h | Ecotoxicity, freshwater - inorganics | 48540.908248 | 48540.908248 | 0 | 匹配 | — |
| m99 | product-h | Ecotoxicity, freshwater - organics | 16638.302378 | 16638.302378 | 0 | 匹配 | — |

### 模型图拓扑诊断
> 全量 101 个原生模型拓扑汇总：单模型最大过程数 55；含根截断模型 0 个；不可达节点 0 个；连接冲突 0 个；回路 0 个（完整逐模型图摘要见 `evidence/record.json`）。

### TIDAS 过程清单与引用一致性
> 共解析 TIDAS 过程 508 份（失败 0 份）；语义引用冲突 5 项（其中交换表变动 5 项、元数据变动 0 项）；仅格式/换行冗余副本 134 项（规范 JSON 一致，不阻断 L1）。

| 对象类 | 标识 | 算例 | 引用冲突类型 |
| --- | --- | --- | --- |
| process | 1085ca73-4d8b-4400-83c9-c4779a1ec1f7@01.01.001 | 1085ca73-4d8b-4400-83c9-c4779a1ec1f7_01.01.001, 1085ca73-4d8b-4400-83c9-c4779a1ec1f7_01.01.001-2, process-1085ca73-plastics-fittings | exchanges_changed |
| process | 250ef2b3-d329-48fa-bce6-8c9ec1b3c7d9@01.01.001 | 250ef2b3-d329-48fa-bce6-8c9ec1b3c7d9_01.01.001-2, process-250ef2b3-paper-pulp | exchanges_changed |
| process | 60af6c08-9033-4e4f-b0f4-efb04468addc@01.01.001 | 60af6c08-9033-4e4f-b0f4-efb04468addc_01.01.001, 60af6c08-9033-4e4f-b0f4-efb04468addc_01.01.001-2, process-60af6c08-pvc-resin | exchanges_changed |
| process | 95f9a28a-0ba6-4a2b-903a-0104eb50d424@01.01.001 | 95f9a28a-0ba6-4a2b-903a-0104eb50d424_01.01.001, 95f9a28a-0ba6-4a2b-903a-0104eb50d424_01.01.001-2, process-u-sawnwood | exchanges_changed |
| process | cc8d5de2-30ec-4dea-a469-759402b3bb08@01.01.001 | cc8d5de2-30ec-4dea-a469-759402b3bb08_01.01.001, cc8d5de2-30ec-4dea-a469-759402b3bb08_01.01.001-2, process-u-glass-insulator | exchanges_changed |

