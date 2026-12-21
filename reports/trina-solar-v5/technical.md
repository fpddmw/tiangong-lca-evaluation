# 从摇篮到坟墓全生命周期技术审计 · trina-solar

## 一、从摇篮到坟墓 6 阶段边界与技术审计发现
### 六阶段核查覆盖总览
| 生命周期阶段 | 审计发现数 | 最高严重度 | 核查状态 |
| --- | --- | --- | --- |
| 1. 原料获取 | 2 | S2 | 已核查 |
| 2. 上游与厂际运输 | 1 | S1 | 已核查 |
| 3. 生产制造与公用工程 | 3 | S3 | 已核查 |
| 4. 包装与分销 | 1 | S2 | 已核查 |
| 5. 使用与维护 | 1 | S2 | 已核查 |
| 6. 生命末期 (EOL) | 1 | S2 | 已核查 |

### 审计发现明细
| 编号 | 生命周期阶段 | 涉及产品 | 状态 | 严重度 | 核查发现 | 边界与影响 | 证据定位 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| la-raw-bg-incomplete | 1. 原料获取 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | incomplete | S2 | 92 项自建文献合成背景桥基本流严重精简（全周期仅 29–38 条基本流），70/92 (76.1%) 桥致癌毒性 HTc=0，WDP 较天合自有已核证 EPD 偏低 87%–90%，A1-A3/C2G 碳足迹偏低 22.5%–42.6% | 无法直接代表完整 EF 3.1 16 类（尤其毒性、水耗与生物源/LULUC）多指标影响；非 EF 代理占比 92.6%–99.98% 超过 EU PEF 10% 上限 | script:audit-matrix-dqr#/summary/bg_models_htc_zero_pct, script:audit-matrix-dqr#/epd_and_comparisons/prod_a_a1a3_wdp_vs_nepd7031_m3_wp/delta_pct, script:audit-matrix-dqr#/epd_and_comparisons/prod_d_vs_mr_epditaly0076_g_kwh/delta_pct, MR-EPDITALY0076-2#page=16, NEPD-7031-6426_Photovoltaic-modules_-NEG9R.25--NEG9R.28--NEG9RC.27#page=10 |
| la-raw-upw-cancel | 1. 原料获取 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, sys-s-pv-plant-1kwh | conditional | S1 | 上游超纯水 BG_UPW_CN (m68) 水耗存在 98.50% 正负抵消（取水 +0.01461 vs 回排 -0.01417，净值 0.000432 m3 world eq），净值对蒸发率假设高度敏感 | 水足迹分析须披露正负抵消度及蒸发率前提，不可仅看净值 | script:audit-matrix-dqr#/cancellation_audit/bg_upw_water/cancellation, native#/m68/panels/b2ad66ce-c78d-11e6-9d9d-cec0c932ce01/cancellation |
| la-trans-generic | 2. 上游与厂际运输 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | conditional | S1 | A4 分销运输采用 PCR 通用运距假设（如陆运 500–600 km、集装箱海运）且无实测承运单据，却自评 TeR=1/GeR=1/TiR=1，且运输过程 HTc=0 | 跨区域物流对比仅具情景筛查意义 | dqi-pedigree-dnm-ledger-v5#/process_inventory_dqi_table, MR-EPDITALY0103#page=8, native#/m109/panels/9d1d43a2-e1aa-4c16-acd4-3dd8a6a2fb85/net |
| la-mfg-matrix-verified | 3. 生产制造与公用工程 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | verified | S0 | 全部 8 类产品、191 项原生计算模型均独立重解通过（0 失败、0 排除、0 声明冲突，a/b/c 矩阵残差均 <1e-12），且 7 类产品 A1-C4 分阶段加和与整机 C2G 精确闭合（相对差 ≤1.7e-10） | — | baseline#/summary/verified_models, script:audit-matrix-dqr#/summary/max_residuals/b_abs, script:audit-matrix-dqr#/stage_additivity/prod-a-neg9r28/rel_diff |
| la-mfg-esg-eia-mix | 3. 生产制造与公用工程 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20 | conditional | S2 | 电池与组件前景用电来自集团 ESG 汇总均值（52.65 / 12.33 MWh/MW，无分厂分表），并与东台 10 GW / 亭湖 10 GW 建设前环评设计化学物料及排放混用；东台环评电池单耗 70 MWh/MW 较 ESG 均值高 +32.95% | 若叠加江苏拉晶（+9.9%）与东台环评 70 MWh/MW（+10.1%），prod-d 较 prod-e 的 30 年发电碳足迹差值将从 -0.700 翻转为 +0.0147 g CO2e/kWh（跨零反转） | bases-and-metrics#L159!value, e7c79582ab324a108ae1c3c141a353a6#page=35, script:audit-enterprise-ledger#/segment_reconciliation/cell_manufacturing/eia_vs_esg_delta_pct, calc#/calc-d-vs-e-scenarios/result/lo |
| la-mfg-plant-cement-error | 3. 生产制造与公用工程 | sys-s-pv-plant-1kwh | conflict | S3 | System S 电站建设过程 P1_Plant_Construction 将 280 t 变压器/逆变器钢筋混凝土基础垫层误映射为 280 t 纯 42.5 硅酸盐水泥（BG_Cement_OPC_CN），导致水泥单独占 S0 总碳足迹 4.70%（0.583 g/kWh），虚增电站碳足迹 +0.45–0.48 g/kWh (+3.6%–3.8%)；同时将 14 ha 用地转变设为工业用地转工业用地（±0.1908 uPt 100% 抵消） | 电站 BOS 碳足迹及水泥热点排序失真（水泥误排在逆变器 4.03%、电缆 2.83%、变压器 1.31% 之上），修正前不得直接用于电站基准对外披露 | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct, script:audit-matrix-dqr#/concrete_error/overstatement_pct_of_s0_range/1, script:audit-matrix-dqr#/cancellation_audit/sys_s_land_transformation/gross_cancellation_pct |
| la-pkg-biogenic-omitted | 4. 包装与分销 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | omitted | S2 | 木托盘与瓦楞纸箱包装生物源碳吸收与释放均按 0/0 省略，且全 191 模型未建 LULUC 排放流，导致 GWP-biogenic 与 GWP-luluc 恒为 0.0（而天合自有已核证 EPD 均单独披露非零生物源与 LULUC 温室气体） | 不满足 ISO 14067 / GB/T 24067-2024 / EN 15804+A2 / PEF 关于化石、生物源、LULUC 温室气体分项核算披露要求 | P4_A_NEG9R28_A1A3#/processDataSet/exchanges/exchange/10/meanAmount, script:audit-matrix-dqr#/summary/zero_axes_all_191_models_count, NEPD-7031-6426_Photovoltaic-modules_-NEG9R.25--NEG9R.28--NEG9RC.27#page=11, MR-EPDITALY0076-2#page=16 |
| la-use-scenario-sensitivity | 5. 使用与维护 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-g-elementa, sys-s-pv-plant-1kwh | conditional | S2 | 使用阶段依赖前瞻性 PCR 场景（A/B/C 基线为 25 年 RSL 而 D/E 为 30 年；Elementa 储能 20 年充放损耗电占 C2G 碳足迹 80.7%，跨电网波动 4.3 倍：142.5–612.1 kg CO2e/kWh），却在 DQI 表中自评 TeR=1/TiR=1/GeR=1 且 rsd95=7.32% | 跨产品比较必须统一 RSL（采用 S_30yr_RSL）与运行电网情景，储能足迹高度依赖使用地电网因子 | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m173/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, epd-comparability-matrix-v5#/functional_unit_and_rsl_policy |
| la-eol-cutoff-inversion | 6. 生命末期 (EOL) | prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | incomplete | S2 | 31 项模型保留 EN 15804 零负担废钢截断端口（6cb5e364...@01.01.001：FixOrigin 0.9 kg/kg、Elementa 8,919 kg、System S 803 t）且未采用 EU PEF 循环足迹公式 CFF；在无回收信用下，组件填埋情景碳足迹反低于回收基线（prod-d: 6.953 vs 7.172 g/kWh, -3.05%；prod-e: 7.630 vs 7.872 g/kWh, -3.07%） | 仅按 A1-C4 截断结果无法支撑循环经济/回收优劣决策，需结合 Module D 或 PEF CFF | script:audit-matrix-dqr#/summary/root_cutoff_models_count, script:audit-matrix-dqr#/epd_and_comparisons/eol_cutoff_inversion_g_kwh/d_landfill_minus_baseline, completeness-cutoff-ledger-v5#/en15804_zero_burden_eow_scrap_cutoffs/root_models_with_zero_burden_scrap_count |
| la-ent-water-verified | 企业总账与多产品 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | verified | S0 | 天合光能 2025 全集团水总账（总取水 4,041.86 万吨 = 常规 3,564.45 + 非常规 477.41；耗水 992.11 + 废水 2,587.71 + 自产中水回用 462.05 = 4,041.87 万吨）在 0.01 万吨精度内闭合 | — | bases-and-metrics#L163!value, calc#/calc-corp-water-bal/result/zero_possible, script:audit-enterprise-ledger#/water_closure/unexplained_water_residual_10k_t |
| la-ent-elec-ledger-conflict | 企业总账与多产品 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | conflict | S2 | 企业 6,426,396.83 MWh 电力总账分配表存在 4 项实质缺陷：(1) 市电/屋顶光伏/场外绿电 3 项数值转录均偏离 2025 可持续发展报告原表（+143.76/-296.45/+152.69 MWh）；(2) 储能板块 2.4% (154,234 MWh) 与声称 >8 GWh×52.87 MWh/MWh (=422,960 MWh, 6.58%) 存在 2.74 倍内部矛盾；(3) 组件 12.9% 低估 2025 年报 69,503 MW 产量对应 856,972 MWh (13.34%) 且 4.5% 为未验证残差池，泰国/越南基地与开拓者跟踪支架未入模；(4) 集团屋顶光伏仅占 4.32%，若电池+组件同享 S1_25pctGreen 25% 绿电将超额 3.48 倍（且超全部可再生电 151,121 MWh） | 无法认定多产品共用设施电力与绿电权益已实现可审计物理封闭 | script:audit-enterprise-ledger#/transcription_audit/onsite_rooftop_pv_mwh/diff, script:audit-enterprise-ledger#/segment_reconciliation/bess_storage/internal_inconsistency_factor, script:audit-enterprise-ledger#/green_rights_audit/cell_plus_module_over_rooftop_pv_ratio, calc#/calc-green-rights/result, 12285103#page=45 |
| la-cross-dqr-flattening-review | 跨阶段/全链 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | conflict | S3 | 研究级 PEF DQR 存在严重扁平化虚高（stage_lci 封装将 92.6%–99.5% 占单分的次级 BG_* 背景桥洗入前景 TeR=1/P=2，且把背景 P=Fair 折算为 2.5 而非 3.0，导致 A/B/C/D/S 宣称 DQR 1.45–1.49 '极佳'，而多层级反摊平真实值为 2.41–2.50 '良好'，虚高约 1.0 分）；全部 140 过程无独立第三方关键性评审，且谱系方差未接入交付原生矩阵传播（propagated=false） | 不得对外宣称 PEF 研究级 DQR 达 '极佳 (≤1.5)' 或通过独立评审 | script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/dqr_inflation_from_flattening, script:audit-matrix-dqr#/study_dqr_audit/S_Plant_1kWh/dqr_inflation_from_flattening, dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status, script:audit-enterprise-ledger#/uncertainty_audit/native_matrix_propagated |
| la-cross-ref-conflict-newline | 跨阶段/全链 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | conditional | S1 | 基线检出 1 项 TIDAS 过程引用冲突（75a6910b-cfd9-50d3-9dba-64d20b48eafb@01.01.000，304 不锈钢冷轧钢板：steel_stainless_75_get vs proc_steel_stainless_75），经独立核验实为末尾换行符 1 字节差异（61,133 B vs 61,132 B，规范 JSON 内容 100% 一致），属发布包冗余探针副本残留问题 | 不改变任何数值结果，但触发基线硬性引用冲突标记，需清理重复副本 | baseline#/formatting_duplicates/0/id, script:audit-matrix-dqr#/ref_conflict_forensics/canonical_json_equal, script:audit-matrix-dqr#/ref_conflict_forensics/byte_diff |

## 二、原始凭证核实事实台账
| 事实编号 | 对象 | 来源性质 | 核实事实 | 原件定位 |
| --- | --- | --- | --- | --- |
| f-corp-elec-total | corporate-electricity-2025 | metered | 天合光能 2025 可持续发展报告披露全集团总用电量为 6,426,396.83 MWh（企业总账级计量，非各产线独立分表） | bases-and-metrics#L152!value, 12285084#page=68, 12285084#page=105 |
| f-corp-elec-muni | corporate-electricity-municipal-2025 | metered | 2025 可持续发展报告披露市政电网采购 5,611,385.95 MWh；completeness-cutoff-ledger-v5 误转录为 5,611,529.71 MWh（偏差 +143.76 MWh） | bases-and-metrics#L153!value, 12285084#page=105, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/mix_breakdown_mwh/municipal_grid, script:audit-enterprise-ledger#/transcription_audit/municipal_grid_mwh/diff |
| f-corp-elec-pv | corporate-electricity-rooftop-pv-2025 | metered | 2025 场内屋顶光伏发电 277,916.79 MWh（仅占总用电 4.32%）；completeness-cutoff-ledger-v5 误转录为 277,620.34 MWh（偏差 -296.45 MWh） | bases-and-metrics#L154!value, 12285084#page=105, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/mix_breakdown_mwh/rooftop_pv, script:audit-enterprise-ledger#/transcription_audit/onsite_rooftop_pv_mwh/diff |
| f-corp-elec-re | corporate-electricity-offsite-re-2025 | metered | 2025 场外可再生电力采购 537,094.09 MWh（占总用电 8.36%）；ledger 误转录为 537,246.78 MWh（+152.69 MWh）且误标为 green_power_cert | bases-and-metrics#L155!value, 12285084#page=105, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/mix_breakdown_mwh/green_power_cert, script:audit-enterprise-ledger#/transcription_audit/offsite_re_mwh/diff |
| f-cell-elec-esg | p3-cell-topcon@elec | allocated_by_output | 电池制造用电 52.65 MWh/MW 系 2025 集团电池产线汇总产量均值，非单厂分表实测；东台 10 GW 环评设计值达 70 MWh/MW（高出 +32.95%） | bases-and-metrics#L159!value, 12285084#page=105, e7c79582ab324a108ae1c3c141a353a6#page=35, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/caveat |
| f-mod-elec-esg | p4-mod-a@elec | allocated_by_output | 组件封装用电 12.33 MWh/MW 系 2025 集团级平均强度（按产量分摊），缺乏各基地及产品型号独立电表账单 | bases-and-metrics#L160!value, 12285084#page=105, P4_A_NEG9R28_A1A3#/processDataSet/exchanges/exchange/13/meanAmount, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/caveat |
| f-cell-eia-chem | p3-cell-topcon@chem | engineering_estimate | 电池工序 NaOH (0.8025 kg/m2)、HF、H2O2、HCl、NH3 及废气排放均按东台 10 GW 建设项目环评设计值折算，非实际运行监测台账 | P3_Cell_TOPCon_Trina#/processDataSet/exchanges/exchange/3/meanAmount, e7c79582ab324a108ae1c3c141a353a6#page=22, e7c79582ab324a108ae1c3c141a353a6#page=23, e7c79582ab324a108ae1c3c141a353a6#page=42 |
| f-bg-ag-paste-proxy | bg-ag-paste | literature_default | 光伏银浆 BG_Ag_Paste_PV_CN (126.43 kg CO2e/kg) 为自建文献合成背景桥（仅 25 条基本流），非官方 EF 3.1 或 ecoinvent 二手数据集，却占组件 PEF 单一总分 64.1–64.8% | native#/m1/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Ag_Paste_PV_CN#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/study_dqr_audit/A_NEG9R28/top_unflattened_processes/0/share_pct |
| f-bg-grid-js-proxy | bg-grid-cn-js | literature_default | 江苏电网 BG_Grid_CN_JS (0.2122 kg CO2e/MJ = 0.7638 kg/kWh) 为基于 Ember/MEE 份额自建合成背景桥（仅 21 条基本流，致癌毒性 HTc=0.0） | native#/m18/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, BG_Grid_CN_JS#/processDataSet/exchanges/exchange/1/meanAmount, script:audit-matrix-dqr#/summary/bg_models_htc_zero_count |
| f-fixorigin-steel | p1-fixorigin@steel | industry_proxy | FixOrigin 支架主材 0.93 kg/kg 热镀锌钢采用自建 worldsteel 文献合成桥 BG_HDG_Section_Steel_CN (HTc=0)；原 EPD-IES-0024995 披露 A1-A3 一手数据占比仅 29.19% 且 A5/B/C/D 均未声明 (ND) | P1_FixOrigin_A1A3#/processDataSet/exchanges/exchange/1/meanAmount, EPD_document_EPD-IES-0024995_001_en#page=8, EPD_document_EPD-IES-0024995_001_en#page=11 |
| f-bess-use-scenario | p4-bess-use@elec | engineering_estimate | Elementa 储能 20 年使用期辅机及充放损耗电 8,977,737.6 MJ (2,493,816 kWh，占 C2G 碳足迹 80.7%) 来自 PCR EPDItaly 021 假设场景，非实测运行计量，跨电网结果跨度达 4.3 倍 | P4_BESS_Use_PM_B2B6#/processDataSet/exchanges/exchange/2/meanAmount, MR-EPDITALY0103#page=8, MR-EPDITALY0103#page=14, native#/m171/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| f-plant-cement-error | p1-plant@cement | unverified_calculation | 10 MWp 电站建设过程 P1_Plant_Construction 将 280,000 kg（280 吨）钢筋混凝土基础垫层直接映射为纯 42.5 硅酸盐水泥 BG_Cement_OPC_CN (0.8761 kg CO2e/kg)，使水泥单独占电站总碳足迹 4.70%（虚增 +0.45–0.48 g CO2e/kWh） | P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, native#/m8/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, script:audit-matrix-dqr#/concrete_error/cement_share_of_s0_pct |
| f-no-third-party-review | study-review | unverified_calculation | 全部 140/140 个前景与背景单元过程均标为 Not reviewed（仅内部脚本自检，无独立第三方关键性评审） | dqi-pedigree-dnm-ledger-v5#/coverage_summary/third_party_review_status, P0_SoGSi_CN_2025#/processDataSet/modellingAndValidation/validation/review/@type |
| f-missing-bg-elem-flows | bg-elem-completeness | missing | 70/92 (76.1%) 自建 BG_* 背景桥缺少致癌毒性基本流（HTc=0，含全部 13 个区域电网、钢铁、水泥、玻璃、多晶硅），全 191 模型缺失生物源与 LULUC 碳流及 3 项毒性子轴（5/25 轴恒为 0） | script:audit-matrix-dqr#/summary/bg_models_htc_zero_count, script:audit-matrix-dqr#/summary/zero_axes_all_191_models_count, script:audit-matrix-dqr#/epd_and_comparisons/prod_a_a1a3_wdp_vs_nepd7031_m3_wp/delta_pct |

## 三、物理守恒、联合约束与多产品稳健性复算
| 编号 | 算子 | 分析名称 | 涉及产品 | 状态 | 关键数值结果 | 物理/边界依据 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| calc-cff-fixorigin | cff | PEF 循环足迹公式 (CFF) | prod-f-fixorigin | computed | 已算 (5 项字段) | 基于本模型原生 BF-BOF 钢 (2.2708 kg/kg) 与 EAF 再生钢 (0.6393 kg/kg) 及 C1-C4 0.90 kg/kg 回收废钢端口，按 EU PEF Annex C 钢材默认 A=0.2 核算循环足迹公式 CFF，量化与 EN 15804 零负担截断法之差异 | native#/m65/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m66/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m159/detail/root_cutoffs/0/amount |
| calc-corp-elec-reconcile | reconcile | 企业厂期总账与多产品对账 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | computed | 总账余量=-296693.2776 MWh | 按 2025 可持续发展报告总用电 6,426,396.83 MWh、电池/组件官方电耗强度（52.65 / 12.33 MWh/MW）、2025 年报 69,503 MW 组件产量及 ledger 声称的 >8 GWh×52.87 MWh/MWh 储能强度执行企业总账封闭检验 | bases-and-metrics#L152!value, bases-and-metrics#L159!value, bases-and-metrics#L160!value, 12285103#page=45, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/exhaustive_partition/3/intensity |
| calc-corp-power | power | 厂月电力平衡、损耗与加权因子 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | computed | 加权因子=0.434 kg CO2e/kWh，残差=0 kWh，冲突=否 | 按 2025 可持续发展报告原表（市电 5,611,385.95 + 屋顶光伏 277,916.79 + 场外绿电 537,094.09 = 6,426,396.83 MWh）核验集团电力平衡与加权范围二市场法因子 | bases-and-metrics#L152!value, bases-and-metrics#L153!value, bases-and-metrics#L154!value, bases-and-metrics#L155!value, 12285084#page=105, 12285084#page=106 |
| calc-corp-water-bal | balance | 质量/元素/能量/水量物理守恒平衡 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa, sys-s-pv-plant-1kwh | computed | 残差区间 [-0.03, 0.01] 万吨，零可达=是 | 核验 2025 可持续发展报告全集团取水、耗水、废水排放与自产中水回用质量守恒（计入报告保留 2 位小数舍入 ±0.02 万吨） | bases-and-metrics#L163!value, bases-and-metrics#L166!value, bases-and-metrics#L169!value, bases-and-metrics#L175!value |
| calc-d-vs-e-scenarios | scenarios | 多情景方向与 δ 稳健性 | prod-d-neg21c20, prod-e-deg21c20 | computed | 区间 [-0.7003, 0.0147] g CO2e/kWh，状态=unresolved | 检验 30 年同尺度下 prod-d-neg21c20 (720W N-TOPCon) 减 prod-e-deg21c20 (655W P-PERC) 差值在基线、25%绿电、东台环评 70 MWh/MW、迪拜电网、填埋情景及叠加江苏拉晶 (P3_Cell_TOPCon_JSIngot) 下的方向稳健性（容差 delta=0.10 g/kWh） | native#/m139/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m151/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m142/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m99/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net, native#/m101/panels/6209b35f-9447-40b5-b68c-a1099e3674a0/net |
| calc-epd-benchmark | benchmark | 七项可比性门控的外部参照核对 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20, prod-f-fixorigin, prod-g-elementa | computed | 已算 (4 项字段) | 七项可比性门控对标 v5 模型结果与天合光能自有第三方核证 EPD（验证 -22.5% 至 -42.6% 碳足迹偏差与背景库/边界差异） | epd-comparability-matrix-v5#/epd_comparisons/0/epd_a1_a3_per_wp_kg, MR-EPDITALY0076-2#page=15, MR-EPDITALY0076-2#page=16, EPD_document_EPD-IES-0024995_001_en#page=11, MR-EPDITALY0103#page=14 |
| calc-green-rights | rights | 跨厂绿电/权益凭证防重复分配 | prod-a-neg9r28, prod-b-neg18r28, prod-c-neg19rc20, prod-d-neg21c20, prod-e-deg21c20 | computed | 凭证组=1，冲突=1 | 检验若对组件（69,503 MW×12.33 MWh/MW×25%）与电池（3,007,554 MWh×25%）同时宣称 S1_25pctGreen（25% 屋顶光伏），是否超出全集团 277,916.79 MWh 场内屋顶光伏权益池 | bases-and-metrics#L154!value, script:audit-enterprise-ledger#/green_rights_audit/module_only_25pct_demand_mwh, script:audit-enterprise-ledger#/green_rights_audit/cell_plus_module_25pct_demand_mwh |

## 四、评审侧独立验证脚本留档
| 脚本编号 | 名称 | 脚本文件 | SHA-256 | 复现命令 | 依据 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- |
| audit-enterprise-ledger | 天合光能 2025 企业级电力池、绿电权益、范围二因子与水总账独立对账 | verify_enterprise_reconciliation.py | 70d947979562 | PYTHONPATH=. .venv/bin/python .local/v6-blind-eval/trina-v5-blind/scripts/verify_enterprise_reconciliation.py | 基于 2025 可持续发展报告（12285084.pdf p.68/105-107）、2025 年报产销量表（12285103.pdf p.45-46）、bases-and-metrics.csv 与 completeness-cutoff-ledger-v5，独立对账 6,426,396.83 MWh 集团用电拆分、转录偏差、储能池内洽性、25% 绿电权益防重复分配与全厂水平衡。 | bases-and-metrics#L152!value, bases-and-metrics#L153!value, bases-and-metrics#L154!value, bases-and-metrics#L155!value, 12285084#page=105, 12285084#page=106, 12285103#page=45, 12285103#page=46, completeness-cutoff-ledger-v5#/exhaustive_corporate_electricity_pool_allocation/total_mwh |
| audit-matrix-dqr | 191 模型矩阵复算、多层级 PEF DQR 反摊平、背景毒性缺口与混凝土误映射独立核验 | verify_matrix_hotspots_dqr.py | a3c0fbc9b2ab | PYTHONPATH=. .venv/bin/python .local/v6-blind-eval/trina-v5-blind/scripts/verify_matrix_hotspots_dqr.py | 基于 baseline.json 全部 191 项重解模型与授权原件，独立核验矩阵残差、31 项废钢根截断、1 字节引用冲突、25 轴零值分布、BG_* 合成桥致癌毒性覆盖、多层级反摊平 PEF 研究 DQR、电站混凝土按纯水泥计入误差及 EPD 对标偏差。 | dqi-pedigree-dnm-ledger-v5#/pef_single_score_weighted_study_dqr/A_NEG9R28/DQR, pef-ef31-hotspots-4level-v5#/matrix_identity_max_rel_err, P1_Plant_Construction#/processDataSet/exchanges/exchange/8/meanAmount, MR-EPDITALY0076-2#page=16, NEPD-7031-6426_Photovoltaic-modules_-NEG9R.25--NEG9R.28--NEG9RC.27#page=10, steel_stainless_75_get#/processDataSet/processInformation/dataSetInformation/common:UUID, proc_steel_stainless_75#/processDataSet/processInformation/dataSetInformation/common:UUID |

## 五、原生矩阵独立复算与基线总账（Mx=f, g=Bx, h=Cg）
> **摘要视图**：共独立复算 191 个原生模型、合计 4775 行指标面板。下表展示各产品代表性基线算例的核心指标（56 行）；全部 4775 行完整明细请见 [`tables/recomputation.csv`](tables/recomputation.csv)（已逐行通过 `verify` 核验）。

| 算例 | 产品 | 边界阶段 | 影响类别 | 方法版本 | 净值 | 单位 | 正贡献 | 负信用 | 抵消度 | 最大残差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m99 | prod-a-neg9r28 | A1-A3 | Climate change (total) | 01.00.000 | 35.155514 | kg CO2 Equivalents | 35.1555 | 0 | 0 | 3.70e-16 |
| m99 | prod-a-neg9r28 | A1-A3 | Climate change - fossil | 01.00.000 | 35.155514 | kg CO2 Equivalents | 35.1555 | 0 | 0 | 3.70e-16 |
| m99 | prod-a-neg9r28 | A1-A3 | Resource use, fossils | 01.00.010 | 356.149632 | MJ | 356.1496 | 0 | 0 | 3.70e-16 |
| m99 | prod-a-neg9r28 | A1-A3 | Resource use, minerals and metals | 01.00.010 | 0.007465 | kg Sb equivalents | 0.0075 | 0 | 0 | 3.70e-16 |
| m99 | prod-a-neg9r28 | A1-A3 | Water use (AWARE) | 03.00.014 | 3.953229 | m3-world equivalents | 3.9532 | 0 | 0 | 3.70e-16 |
| m99 | prod-a-neg9r28 | A1-A3 | Acidification | 01.04.000 | 0.061058 | mol H+ equivalents | 0.0611 | 0 | 0 | 3.70e-16 |
| m99 | prod-a-neg9r28 | A1-A3 | Particulate matter | 02.00.011 | 1.07917e-06 | disease incidence | 1.079e-06 | 0 | 0 | 3.70e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Climate change (total) | 01.00.000 | 0.008856 | kg CO2 Equivalents | 0.0089 | 0 | 0 | 2.12e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Climate change - fossil | 01.00.000 | 0.008856 | kg CO2 Equivalents | 0.0089 | 0 | 0 | 2.12e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Resource use, fossils | 01.00.010 | 0.093597 | MJ | 0.0936 | 0 | 0 | 2.12e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Resource use, minerals and metals | 01.00.010 | 9.22977e-07 | kg Sb equivalents | 9.23e-07 | 0 | 0 | 2.12e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Water use (AWARE) | 03.00.014 | 0.001106 | m3-world equivalents | 0.0011 | 0 | 0 | 2.12e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Acidification | 01.04.000 | 2.29993e-05 | mol H+ equivalents | 2.3e-05 | 0 | 0 | 2.12e-16 |
| m123 | prod-b-neg18r28 | A1-C4 | Particulate matter | 02.00.011 | 3.7693e-10 | disease incidence | 3.769e-10 | 0 | 0 | 2.12e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Climate change (total) | 01.00.000 | 0.00837 | kg CO2 Equivalents | 0.0084 | 0 | 0 | 2.64e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Climate change - fossil | 01.00.000 | 0.00837 | kg CO2 Equivalents | 0.0084 | 0 | 0 | 2.64e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Resource use, fossils | 01.00.010 | 0.088885 | MJ | 0.0889 | 0 | 0 | 2.64e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Resource use, minerals and metals | 01.00.010 | 8.56911e-07 | kg Sb equivalents | 8.569e-07 | 0 | 0 | 2.64e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Water use (AWARE) | 03.00.014 | 0.001025 | m3-world equivalents | 0.001 | 0 | 0 | 2.64e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Acidification | 01.04.000 | 2.19659e-05 | mol H+ equivalents | 2.197e-05 | 0 | 0 | 2.64e-16 |
| m131 | prod-c-neg19rc20 | A1-C4 | Particulate matter | 02.00.011 | 3.69025e-10 | disease incidence | 3.69e-10 | 0 | 0 | 2.64e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Climate change (total) | 01.00.000 | 0.007172 | kg CO2 Equivalents | 0.0072 | 0 | 0 | 3.39e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Climate change - fossil | 01.00.000 | 0.007172 | kg CO2 Equivalents | 0.0072 | 0 | 0 | 3.39e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Resource use, fossils | 01.00.010 | 0.076343 | MJ | 0.0763 | 0 | 0 | 3.39e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Resource use, minerals and metals | 01.00.010 | 7.40869e-07 | kg Sb equivalents | 7.409e-07 | 0 | 0 | 3.39e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Water use (AWARE) | 03.00.014 | 0.00094 | m3-world equivalents | 0.0009 | 0 | 0 | 3.39e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Acidification | 01.04.000 | 1.88893e-05 | mol H+ equivalents | 1.889e-05 | 0 | 0 | 3.39e-16 |
| m139 | prod-d-neg21c20 | A1-C4 | Particulate matter | 02.00.011 | 3.1225e-10 | disease incidence | 3.123e-10 | 0 | 0 | 3.39e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Climate change (total) | 01.00.000 | 0.007872 | kg CO2 Equivalents | 0.0079 | 0 | 0 | 2.54e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Climate change - fossil | 01.00.000 | 0.007872 | kg CO2 Equivalents | 0.0079 | 0 | 0 | 2.54e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Resource use, fossils | 01.00.010 | 0.083337 | MJ | 0.0833 | 0 | 0 | 2.54e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Resource use, minerals and metals | 01.00.010 | 2.47662e-07 | kg Sb equivalents | 2.477e-07 | 0 | 0 | 2.54e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Water use (AWARE) | 03.00.014 | 0.001038 | m3-world equivalents | 0.001 | 0 | 0 | 2.54e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Acidification | 01.04.000 | 2.08198e-05 | mol H+ equivalents | 2.082e-05 | 0 | 0 | 2.54e-16 |
| m151 | prod-e-deg21c20 | A1-C4 | Particulate matter | 02.00.011 | 3.40341e-10 | disease incidence | 3.403e-10 | 0 | 0 | 2.54e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Climate change (total) | 01.00.000 | 3.067871 | kg CO2 Equivalents | 3.0679 | 0 | 0 | 3.60e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Climate change - fossil | 01.00.000 | 3.067871 | kg CO2 Equivalents | 3.0679 | 0 | 0 | 3.60e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Resource use, fossils | 01.00.010 | 30.286995 | MJ | 30.287 | 0 | 0 | 3.60e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Resource use, minerals and metals | 01.00.010 | 2.84577e-05 | kg Sb equivalents | 2.846e-05 | 0 | 0 | 3.60e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Water use (AWARE) | 03.00.014 | 0.15359 | m3-world equivalents | 0.1536 | 0 | 0 | 3.60e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Acidification | 01.04.000 | 0.010019 | mol H+ equivalents | 0.01 | 0 | 0 | 3.60e-16 |
| m160 | prod-f-fixorigin | A1-C4 | Particulate matter | 02.00.011 | 2.10446e-07 | disease incidence | 2.104e-07 | 0 | 0 | 3.60e-16 |
| m171 | prod-g-elementa | A1-C4 | Climate change (total) | 01.00.000 | 612.074018 | kg CO2 Equivalents | 612.074 | 0 | 0 | 4.32e-16 |
| m171 | prod-g-elementa | A1-C4 | Climate change - fossil | 01.00.000 | 612.074018 | kg CO2 Equivalents | 612.074 | 0 | 0 | 4.32e-16 |
| m171 | prod-g-elementa | A1-C4 | Resource use, fossils | 01.00.010 | 5910.456715 | MJ | 5910.4567 | 0 | 0 | 4.32e-16 |
| m171 | prod-g-elementa | A1-C4 | Resource use, minerals and metals | 01.00.010 | 0.00152 | kg Sb equivalents | 0.0015 | 0 | 0 | 4.32e-16 |
| m171 | prod-g-elementa | A1-C4 | Water use (AWARE) | 03.00.014 | 58.251712 | m3-world equivalents | 58.2517 | 0 | 0 | 4.32e-16 |
| m171 | prod-g-elementa | A1-C4 | Acidification | 01.04.000 | 1.017535 | mol H+ equivalents | 1.0175 | 0 | 0 | 4.32e-16 |
| m171 | prod-g-elementa | A1-C4 | Particulate matter | 02.00.011 | 1.65977e-05 | disease incidence | 1.66e-05 | 0 | 0 | 4.32e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Climate change (total) | 01.00.000 | 0.012408 | kg CO2 Equivalents | 0.0124 | 0 | 0 | 2.80e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Climate change - fossil | 01.00.000 | 0.012408 | kg CO2 Equivalents | 0.0124 | 0 | 0 | 2.80e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Resource use, fossils | 01.00.010 | 0.125033 | MJ | 0.125 | 0 | 0 | 2.80e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Resource use, minerals and metals | 01.00.010 | 9.35207e-07 | kg Sb equivalents | 9.352e-07 | 0 | 0 | 2.80e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Water use (AWARE) | 03.00.014 | 0.001285 | m3-world equivalents | 0.0013 | 0 | 0 | 2.80e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Acidification | 01.04.000 | 2.59901e-05 | mol H+ equivalents | 2.599e-05 | 0 | 0 | 2.80e-16 |
| m180 | sys-s-pv-plant-1kwh | A1-C4 | Particulate matter | 02.00.011 | 4.80725e-10 | disease incidence | 4.807e-10 | 0 | 0 | 2.80e-16 |

### 声明值与复算对账
| 算例 | 产品 | 类别 | 声明值 | 复算+调整 | 残差 | 状态 | 未知截断端口 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| m1 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.461376 | 0.461376 | 5.55112e-17 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Climate change (total) | 126.433832 | 126.433832 | -1.42109e-14 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.56551e-08 | 1.56551e-08 | 3.30872e-24 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Climate change - fossil | 126.433832 | 126.433832 | -1.42109e-14 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.56541e-08 | 1.56541e-08 | -3.30872e-24 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.02412e-12 | 1.02412e-12 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Resource use, fossils | 1502.698643 | 1502.698643 | -6.82121e-13 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.789934 | 0.789934 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Water use (AWARE) | 30.113162 | 30.113162 | -7.10543e-15 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Land use | 478.48326 | 478.48326 | -5.68434e-14 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.01574 | 0.01574 | 3.46945e-18 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Particulate matter | 6.22853e-06 | 6.22853e-06 | 8.47033e-22 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.428658 | 0.428658 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Acidification | 0.419653 | 0.419653 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 1.597244 | 1.597244 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.145764 | 0.145764 | -2.77556e-17 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Ozone depletion | 5.88359e-06 | 5.88359e-06 | 8.47033e-22 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 2.926774 | 2.926774 | 0 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.01038 | 0.01038 | 1.73472e-18 | 匹配 | — |
| m1 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.450996 | 0.450996 | 5.55112e-17 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.01371 | 0.01371 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Climate change (total) | 0.554658 | 0.554658 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.14649e-10 | 2.14649e-10 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.554658 | 0.554658 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.14649e-10 | 2.14649e-10 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Resource use, fossils | 48 | 48 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.572e-11 | 1.572e-11 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.073015 | 0.073015 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Land use | 2.0865 | 2.0865 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.96e-05 | 3.96e-05 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Particulate matter | 1.136e-08 | 1.136e-08 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002723 | 0.002723 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Acidification | 0.002386 | 0.002386 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.004686 | 0.004686 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000428 | 0.000428 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Ozone depletion | 3.344e-07 | 3.344e-07 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.002052 | 0.002052 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m10 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.01371 | 0.01371 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.113603 | 0.113603 | 1.38778e-17 | 匹配 | — |
| m100 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Climate change (total) | 38.715621 | 38.715621 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Human toxicity, non-cancer | 5.73079e-09 | 5.73079e-09 | 1.65436e-24 | 匹配 | — |
| m100 | prod-a-neg9r28 | Climate change - fossil | 38.715621 | 38.715621 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 5.39228e-09 | 5.39228e-09 | 1.65436e-24 | 匹配 | — |
| m100 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 3.38509e-10 | 3.38509e-10 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Resource use, fossils | 395.94372 | 395.94372 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Resource use, minerals and metals | 0.007465 | 0.007465 | 1.73472e-18 | 匹配 | — |
| m100 | prod-a-neg9r28 | Water use (AWARE) | 4.282469 | 4.282469 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Land use | 134.426795 | 134.426795 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Eutrophication, freshwater | 0.003425 | 0.003425 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Particulate matter | 1.16158e-06 | 1.16158e-06 | -4.23516e-22 | 匹配 | — |
| m100 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.038277 | 0.038277 | 6.93889e-18 | 匹配 | — |
| m100 | prod-a-neg9r28 | Acidification | 0.066298 | 0.066298 | 1.38778e-17 | 匹配 | — |
| m100 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.149434 | 0.149434 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Eutrophication, marine | 0.01384 | 0.01384 | 3.46945e-18 | 匹配 | — |
| m100 | prod-a-neg9r28 | Ozone depletion | 3.84492e-07 | 3.84492e-07 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Ionising radiation, human health | 1.427698 | 1.427698 | -2.22045e-16 | 匹配 | — |
| m100 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.069151 | 0.069151 | 0 | 匹配 | — |
| m100 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.044451 | 0.044451 | 6.93889e-18 | 匹配 | — |
| m101 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.113638 | 0.113638 | 4.16334e-17 | 匹配 | — |
| m101 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Climate change (total) | 38.633828 | 38.633828 | 2.13163e-14 | 匹配 | — |
| m101 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Human toxicity, non-cancer | 5.73811e-09 | 5.73811e-09 | 1.65436e-24 | 匹配 | — |
| m101 | prod-a-neg9r28 | Climate change - fossil | 38.633828 | 38.633828 | 2.13163e-14 | 匹配 | — |
| m101 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 5.3996e-09 | 5.3996e-09 | 1.65436e-24 | 匹配 | — |
| m101 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 3.38509e-10 | 3.38509e-10 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Resource use, fossils | 394.199218 | 394.199218 | 5.68434e-14 | 匹配 | — |
| m101 | prod-a-neg9r28 | Resource use, minerals and metals | 0.007465 | 0.007465 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Water use (AWARE) | 4.156576 | 4.156576 | 5.32907e-15 | 匹配 | — |
| m101 | prod-a-neg9r28 | Land use | 123.519127 | 123.519127 | 1.42109e-14 | 匹配 | — |
| m101 | prod-a-neg9r28 | Eutrophication, freshwater | 0.00342 | 0.00342 | 4.33681e-19 | 匹配 | — |
| m101 | prod-a-neg9r28 | Particulate matter | 1.16755e-06 | 1.16755e-06 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.038258 | 0.038258 | -6.93889e-18 | 匹配 | — |
| m101 | prod-a-neg9r28 | Acidification | 0.066517 | 0.066517 | 1.38778e-17 | 匹配 | — |
| m101 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.149289 | 0.149289 | -2.77556e-17 | 匹配 | — |
| m101 | prod-a-neg9r28 | Eutrophication, marine | 0.013827 | 0.013827 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Ozone depletion | 3.571e-07 | 3.571e-07 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Ionising radiation, human health | 1.487203 | 1.487203 | 4.44089e-16 | 匹配 | — |
| m101 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.069151 | 0.069151 | 0 | 匹配 | — |
| m101 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.044486 | 0.044486 | 1.38778e-17 | 匹配 | — |
| m102 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Ecotoxicity, freshwater | 0.044561 | 0.044561 | -6.93889e-18 | 匹配 | — |
| m102 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Climate change (total) | 46.437768 | 46.437768 | 7.10543e-15 | 匹配 | — |
| m102 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Human toxicity, non-cancer | 6.46157e-09 | 6.46157e-09 | -1.65436e-24 | 匹配 | — |
| m102 | prod-d-neg21c20 | Climate change - fossil | 46.437768 | 46.437768 | 7.10543e-15 | 匹配 | — |
| m102 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 6.45678e-09 | 6.45678e-09 | -8.27181e-25 | 匹配 | — |
| m102 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 4.78953e-12 | 4.78953e-12 | -8.07794e-28 | 匹配 | — |
| m102 | prod-d-neg21c20 | Resource use, fossils | 448.470387 | 448.470387 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Resource use, minerals and metals | 3.33315e-07 | 3.33315e-07 | -5.29396e-23 | 匹配 | — |
| m102 | prod-d-neg21c20 | Water use (AWARE) | 5.696868 | 5.696868 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Land use | 242.585277 | 242.585277 | -2.84217e-14 | 匹配 | — |
| m102 | prod-d-neg21c20 | Eutrophication, freshwater | 0.00401 | 0.00401 | -8.67362e-19 | 匹配 | — |
| m102 | prod-d-neg21c20 | Particulate matter | 1.44911e-06 | 1.44911e-06 | -2.11758e-22 | 匹配 | — |
| m102 | prod-d-neg21c20 | Photochemical ozone formation, human health | 0.042953 | 0.042953 | 6.93889e-18 | 匹配 | — |
| m102 | prod-d-neg21c20 | Acidification | 0.080694 | 0.080694 | 1.38778e-17 | 匹配 | — |
| m102 | prod-d-neg21c20 | Eutrophication, terrestrial | 0.162957 | 0.162957 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Eutrophication, marine | 0.014878 | 0.014878 | 1.73472e-18 | 匹配 | — |
| m102 | prod-d-neg21c20 | Ozone depletion | 2.93091e-07 | 2.93091e-07 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Ionising radiation, human health | 0.789701 | 0.789701 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 0.001047 | 0.001047 | 0 | 匹配 | — |
| m102 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 0.043514 | 0.043514 | -6.93889e-18 | 匹配 | — |
| m103 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Ecotoxicity, freshwater | 0.067915 | 0.067915 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Climate change (total) | 70.678714 | 70.678714 | 1.42109e-14 | 匹配 | — |
| m103 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.8548e-09 | 9.8548e-09 | 1.65436e-24 | 匹配 | — |
| m103 | prod-d-neg21c20 | Climate change - fossil | 70.678714 | 70.678714 | 1.42109e-14 | 匹配 | — |
| m103 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 9.84813e-09 | 9.84813e-09 | 1.65436e-24 | 匹配 | — |
| m103 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 6.67287e-12 | 6.67287e-12 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Resource use, fossils | 689.490859 | 689.490859 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Resource use, minerals and metals | 4.99839e-07 | 4.99839e-07 | -1.05879e-22 | 匹配 | — |
| m103 | prod-d-neg21c20 | Water use (AWARE) | 8.524812 | 8.524812 | 1.06581e-14 | 匹配 | — |
| m103 | prod-d-neg21c20 | Land use | 346.917609 | 346.917609 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Eutrophication, freshwater | 0.00615 | 0.00615 | 1.73472e-18 | 匹配 | — |
| m103 | prod-d-neg21c20 | Particulate matter | 2.16778e-06 | 2.16778e-06 | -4.23516e-22 | 匹配 | — |
| m103 | prod-d-neg21c20 | Photochemical ozone formation, human health | 0.065027 | 0.065027 | 1.38778e-17 | 匹配 | — |
| m103 | prod-d-neg21c20 | Acidification | 0.121591 | 0.121591 | -1.38778e-17 | 匹配 | — |
| m103 | prod-d-neg21c20 | Eutrophication, terrestrial | 0.246747 | 0.246747 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Eutrophication, marine | 0.022529 | 0.022529 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Ozone depletion | 4.55983e-07 | 4.55983e-07 | 0 | 匹配 | — |
| m103 | prod-d-neg21c20 | Ionising radiation, human health | 1.483476 | 1.483476 | 2.22045e-16 | 匹配 | — |
| m103 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 0.001479 | 0.001479 | 2.1684e-19 | 匹配 | — |
| m103 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 0.066436 | 0.066436 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Ecotoxicity, freshwater | 0.061172 | 0.061172 | -1.38778e-17 | 匹配 | — |
| m104 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Climate change (total) | 63.85441 | 63.85441 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Human toxicity, non-cancer | 8.88129e-09 | 8.88129e-09 | -3.30872e-24 | 匹配 | — |
| m104 | prod-e-deg21c20 | Climate change - fossil | 63.85441 | 63.85441 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 8.87522e-09 | 8.87522e-09 | -1.65436e-24 | 匹配 | — |
| m104 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 6.07345e-12 | 6.07345e-12 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Resource use, fossils | 623.345265 | 623.345265 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Resource use, minerals and metals | 6.634e-07 | 6.634e-07 | 1.05879e-22 | 匹配 | — |
| m104 | prod-e-deg21c20 | Water use (AWARE) | 7.515056 | 7.515056 | -8.88178e-16 | 匹配 | — |
| m104 | prod-e-deg21c20 | Land use | 319.254794 | 319.254794 | -1.7053e-13 | 匹配 | — |
| m104 | prod-e-deg21c20 | Eutrophication, freshwater | 0.005585 | 0.005585 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Particulate matter | 1.9567e-06 | 1.9567e-06 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Photochemical ozone formation, human health | 0.058647 | 0.058647 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Acidification | 0.109681 | 0.109681 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Eutrophication, terrestrial | 0.222567 | 0.222567 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Eutrophication, marine | 0.020321 | 0.020321 | -3.46945e-18 | 匹配 | — |
| m104 | prod-e-deg21c20 | Ozone depletion | 4.15958e-07 | 4.15958e-07 | 0 | 匹配 | — |
| m104 | prod-e-deg21c20 | Ionising radiation, human health | 1.335011 | 1.335011 | -4.44089e-16 | 匹配 | — |
| m104 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 0.001345 | 0.001345 | 2.1684e-19 | 匹配 | — |
| m104 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 0.059827 | 0.059827 | -6.93889e-18 | 匹配 | — |
| m105 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Ecotoxicity, freshwater | 0.068979 | 0.068979 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Climate change (total) | 33.759733 | 33.759733 | -7.10543e-15 | 匹配 | — |
| m105 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Human toxicity, non-cancer | 4.72056e-09 | 4.72056e-09 | 8.27181e-25 | 匹配 | — |
| m105 | prod-e-deg21c20 | Climate change - fossil | 33.759733 | 33.759733 | -7.10543e-15 | 匹配 | — |
| m105 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 4.70362e-09 | 4.70362e-09 | 8.27181e-25 | 匹配 | — |
| m105 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 1.69408e-11 | 1.69408e-11 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Resource use, fossils | 338.058557 | 338.058557 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Resource use, minerals and metals | 0.002046 | 0.002046 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Water use (AWARE) | 3.8322 | 3.8322 | 1.77636e-15 | 匹配 | — |
| m105 | prod-e-deg21c20 | Land use | 137.283015 | 137.283015 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Eutrophication, freshwater | 0.00302 | 0.00302 | -8.67362e-19 | 匹配 | — |
| m105 | prod-e-deg21c20 | Particulate matter | 1.00077e-06 | 1.00077e-06 | -2.11758e-22 | 匹配 | — |
| m105 | prod-e-deg21c20 | Photochemical ozone formation, human health | 0.0315 | 0.0315 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Acidification | 0.057914 | 0.057914 | -6.93889e-18 | 匹配 | — |
| m105 | prod-e-deg21c20 | Eutrophication, terrestrial | 0.122843 | 0.122843 | 1.38778e-17 | 匹配 | — |
| m105 | prod-e-deg21c20 | Eutrophication, marine | 0.01137 | 0.01137 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Ozone depletion | 2.50329e-07 | 2.50329e-07 | 5.29396e-23 | 匹配 | — |
| m105 | prod-e-deg21c20 | Ionising radiation, human health | 1.064029 | 1.064029 | 2.22045e-16 | 匹配 | — |
| m105 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 0.03581 | 0.03581 | 0 | 匹配 | — |
| m105 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 0.033169 | 0.033169 | 6.93889e-18 | 匹配 | — |
| m106 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Ecotoxicity, freshwater | 0.068361 | 0.068361 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Climate change (total) | 33.517358 | 33.517358 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Human toxicity, non-cancer | 4.68008e-09 | 4.68008e-09 | 1.65436e-24 | 匹配 | — |
| m106 | prod-e-deg21c20 | Climate change - fossil | 33.517358 | 33.517358 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 4.67046e-09 | 4.67046e-09 | 8.27181e-25 | 匹配 | — |
| m106 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 9.62327e-12 | 9.62327e-12 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Resource use, fossils | 335.707602 | 335.707602 | -5.68434e-14 | 匹配 | — |
| m106 | prod-e-deg21c20 | Resource use, minerals and metals | 0.002046 | 0.002046 | 4.33681e-19 | 匹配 | — |
| m106 | prod-e-deg21c20 | Water use (AWARE) | 3.810795 | 3.810795 | -6.66134e-15 | 匹配 | — |
| m106 | prod-e-deg21c20 | Land use | 136.646506 | 136.646506 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Eutrophication, freshwater | 0.002985 | 0.002985 | -4.33681e-19 | 匹配 | — |
| m106 | prod-e-deg21c20 | Particulate matter | 9.93118e-07 | 9.93118e-07 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Photochemical ozone formation, human health | 0.031185 | 0.031185 | 3.46945e-18 | 匹配 | — |
| m106 | prod-e-deg21c20 | Acidification | 0.05729 | 0.05729 | -6.93889e-18 | 匹配 | — |
| m106 | prod-e-deg21c20 | Eutrophication, terrestrial | 0.121852 | 0.121852 | 1.38778e-17 | 匹配 | — |
| m106 | prod-e-deg21c20 | Eutrophication, marine | 0.011279 | 0.011279 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Ozone depletion | 2.47715e-07 | 2.47715e-07 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Ionising radiation, human health | 1.054977 | 1.054977 | 2.22045e-16 | 匹配 | — |
| m106 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 0.035808 | 0.035808 | 0 | 匹配 | — |
| m106 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 0.032553 | 0.032553 | 6.93889e-18 | 匹配 | — |
| m107 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Ecotoxicity, freshwater | 0.110361 | 0.110361 | 1.38778e-17 | 匹配 | — |
| m107 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Climate change (total) | 35.225908 | 35.225908 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Human toxicity, non-cancer | 5.24493e-09 | 5.24493e-09 | 1.65436e-24 | 匹配 | — |
| m107 | prod-d-neg21c20 | Climate change - fossil | 35.225908 | 35.225908 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 4.90642e-09 | 4.90642e-09 | 1.65436e-24 | 匹配 | — |
| m107 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 3.38509e-10 | 3.38509e-10 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Resource use, fossils | 356.604028 | 356.604028 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Resource use, minerals and metals | 0.007465 | 0.007465 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Water use (AWARE) | 4.025068 | 4.025068 | 5.32907e-15 | 匹配 | — |
| m107 | prod-d-neg21c20 | Land use | 128.244557 | 128.244557 | 2.84217e-14 | 匹配 | — |
| m107 | prod-d-neg21c20 | Eutrophication, freshwater | 0.003108 | 0.003108 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Particulate matter | 1.0824e-06 | 1.0824e-06 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Photochemical ozone formation, human health | 0.035285 | 0.035285 | 6.93889e-18 | 匹配 | — |
| m107 | prod-d-neg21c20 | Acidification | 0.061251 | 0.061251 | 1.38778e-17 | 匹配 | — |
| m107 | prod-d-neg21c20 | Eutrophication, terrestrial | 0.137948 | 0.137948 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Eutrophication, marine | 0.012792 | 0.012792 | 1.73472e-18 | 匹配 | — |
| m107 | prod-d-neg21c20 | Ozone depletion | 3.30851e-07 | 3.30851e-07 | -5.29396e-23 | 匹配 | — |
| m107 | prod-d-neg21c20 | Ionising radiation, human health | 1.211765 | 1.211765 | 4.44089e-16 | 匹配 | — |
| m107 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 0.069151 | 0.069151 | 0 | 匹配 | — |
| m107 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 0.041209 | 0.041209 | 6.93889e-18 | 匹配 | — |
| m108 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Ecotoxicity, freshwater | 1.81777e-05 | 1.81777e-05 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Climate change (total) | 0.007377 | 0.007377 | -1.73472e-18 | 匹配 | — |
| m108 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.076e-12 | 1.076e-12 | -4.03897e-28 | 匹配 | — |
| m108 | prod-a-neg9r28 | Climate change - fossil | 0.007377 | 0.007377 | -1.73472e-18 | 匹配 | — |
| m108 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 9.86215e-13 | 9.86215e-13 | -2.01948e-28 | 匹配 | — |
| m108 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 8.97848e-14 | 8.97848e-14 | -1.26218e-29 | 匹配 | — |
| m108 | prod-a-neg9r28 | Resource use, fossils | 0.079568 | 0.079568 | -1.38778e-17 | 匹配 | — |
| m108 | prod-a-neg9r28 | Resource use, minerals and metals | 8.48736e-07 | 8.48736e-07 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Water use (AWARE) | 0.000715 | 0.000715 | -2.1684e-19 | 匹配 | — |
| m108 | prod-a-neg9r28 | Land use | 0.025772 | 0.025772 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Eutrophication, freshwater | 7.2221e-07 | 7.2221e-07 | 1.05879e-22 | 匹配 | — |
| m108 | prod-a-neg9r28 | Particulate matter | 2.46254e-10 | 2.46254e-10 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Photochemical ozone formation, human health | 8.64456e-06 | 8.64456e-06 | 1.69407e-21 | 匹配 | — |
| m108 | prod-a-neg9r28 | Acidification | 1.50678e-05 | 1.50678e-05 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Eutrophication, terrestrial | 3.21081e-05 | 3.21081e-05 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Eutrophication, marine | 2.9529e-06 | 2.9529e-06 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Ozone depletion | 1.60967e-10 | 1.60967e-10 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Ionising radiation, human health | 0.000258 | 0.000258 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 7.69125e-06 | 7.69125e-06 | 0 | 匹配 | — |
| m108 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 1.04865e-05 | 1.04865e-05 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Ecotoxicity, freshwater | 3.29816e-06 | 3.29816e-06 | 4.23516e-22 | 匹配 | — |
| m109 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Climate change (total) | 0.000505 | 0.000505 | -1.0842e-19 | 匹配 | — |
| m109 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Human toxicity, non-cancer | 3.81437e-14 | 3.81437e-14 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Climate change - fossil | 0.000505 | 0.000505 | -1.0842e-19 | 匹配 | — |
| m109 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 3.81437e-14 | 3.81437e-14 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Resource use, fossils | 0.006414 | 0.006414 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Resource use, minerals and metals | 7.05662e-14 | 7.05662e-14 | 1.26218e-29 | 匹配 | — |
| m109 | prod-a-neg9r28 | Water use (AWARE) | 8.51138e-06 | 8.51138e-06 | 1.69407e-21 | 匹配 | — |
| m109 | prod-a-neg9r28 | Land use | 0.000413 | 0.000413 | 5.42101e-20 | 匹配 | — |
| m109 | prod-a-neg9r28 | Eutrophication, freshwater | 5.00546e-09 | 5.00546e-09 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Particulate matter | 8.89191e-11 | 8.89191e-11 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Photochemical ozone formation, human health | 6.5329e-06 | 6.5329e-06 | -8.47033e-22 | 匹配 | — |
| m109 | prod-a-neg9r28 | Acidification | 5.71225e-06 | 5.71225e-06 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Eutrophication, terrestrial | 2.59141e-05 | 2.59141e-05 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Eutrophication, marine | 2.36633e-06 | 2.36633e-06 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Ozone depletion | 4.305e-11 | 4.305e-11 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Ionising radiation, human health | 2.59374e-07 | 2.59374e-07 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m109 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 3.29816e-06 | 3.29816e-06 | 4.23516e-22 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.015399 | 0.015399 | -1.73472e-18 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Climate change (total) | 3.167573 | 3.167573 | -4.44089e-16 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.55474e-10 | 4.55474e-10 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Climate change - fossil | 3.167573 | 3.167573 | -4.44089e-16 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.55474e-10 | 4.55474e-10 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Resource use, fossils | 73.73584 | 73.73584 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.68307e-09 | 6.68307e-09 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.203459 | 0.203459 | -5.55112e-17 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Land use | 4.201008 | 4.201008 | 8.88178e-16 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000154 | 0.000154 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Particulate matter | 4.1363e-08 | 4.1363e-08 | -6.61744e-24 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.004226 | 0.004226 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Acidification | 0.00441 | 0.00441 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.010561 | 0.010561 | 1.73472e-18 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000964 | 0.000964 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Ozone depletion | 4.05983e-07 | 4.05983e-07 | 1.05879e-22 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.079127 | 0.079127 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m11 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.015399 | 0.015399 | -1.73472e-18 | 匹配 | — |
| m110 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Ecotoxicity, freshwater | 4.34929e-07 | 4.34929e-07 | 5.29396e-23 | 匹配 | — |
| m110 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Climate change (total) | 4.12144e-05 | 4.12144e-05 | 6.77626e-21 | 匹配 | — |
| m110 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Human toxicity, non-cancer | 4.99542e-15 | 4.99542e-15 | -7.88861e-31 | 匹配 | — |
| m110 | prod-a-neg9r28 | Climate change - fossil | 4.12144e-05 | 4.12144e-05 | 6.77626e-21 | 匹配 | — |
| m110 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 4.25752e-15 | 4.25752e-15 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 7.379e-16 | 7.379e-16 | -1.97215e-31 | 匹配 | — |
| m110 | prod-a-neg9r28 | Resource use, fossils | 0.000447 | 0.000447 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Resource use, minerals and metals | 1.0623e-14 | 1.0623e-14 | -1.57772e-30 | 匹配 | — |
| m110 | prod-a-neg9r28 | Water use (AWARE) | 7.63838e-07 | 7.63838e-07 | -2.11758e-22 | 匹配 | — |
| m110 | prod-a-neg9r28 | Land use | 2.21483e-05 | 2.21483e-05 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Eutrophication, freshwater | 4.0154e-10 | 4.0154e-10 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Particulate matter | 7.06274e-12 | 7.06274e-12 | -8.07794e-28 | 匹配 | — |
| m110 | prod-a-neg9r28 | Photochemical ozone formation, human health | 3.62007e-07 | 3.62007e-07 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Acidification | 2.56132e-07 | 2.56132e-07 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Eutrophication, terrestrial | 1.32281e-06 | 1.32281e-06 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Eutrophication, marine | 1.20792e-07 | 1.20792e-07 | 0 | 匹配 | — |
| m110 | prod-a-neg9r28 | Ozone depletion | 3.05905e-12 | 3.05905e-12 | -4.03897e-28 | 匹配 | — |
| m110 | prod-a-neg9r28 | Ionising radiation, human health | 2.61562e-07 | 2.61562e-07 | 5.29396e-23 | 匹配 | — |
| m110 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 2.02306e-10 | 2.02306e-10 | -2.58494e-26 | 匹配 | — |
| m110 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 4.34726e-07 | 4.34726e-07 | 5.29396e-23 | 匹配 | — |
| m111 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Ecotoxicity, freshwater | 8.39413e-09 | 8.39413e-09 | -1.65436e-24 | 匹配 | — |
| m111 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Climate change (total) | 8.72887e-06 | 8.72887e-06 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.24889e-15 | 1.24889e-15 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Climate change - fossil | 8.72887e-06 | 8.72887e-06 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 1.24889e-15 | 1.24889e-15 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Resource use, fossils | 8.97528e-05 | 8.97528e-05 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Resource use, minerals and metals | 5.52162e-14 | 5.52162e-14 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Water use (AWARE) | 0.00029 | 0.00029 | 5.42101e-20 | 匹配 | — |
| m111 | prod-a-neg9r28 | Land use | 1.76092e-05 | 1.76092e-05 | -3.38813e-21 | 匹配 | — |
| m111 | prod-a-neg9r28 | Eutrophication, freshwater | 8.50676e-10 | 8.50676e-10 | 1.03398e-25 | 匹配 | — |
| m111 | prod-a-neg9r28 | Particulate matter | 2.21461e-13 | 2.21461e-13 | -2.52435e-29 | 匹配 | — |
| m111 | prod-a-neg9r28 | Photochemical ozone formation, human health | 7.5179e-09 | 7.5179e-09 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Acidification | 1.35583e-08 | 1.35583e-08 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Eutrophication, terrestrial | 2.85657e-08 | 2.85657e-08 | -3.30872e-24 | 匹配 | — |
| m111 | prod-a-neg9r28 | Eutrophication, marine | 2.60847e-09 | 2.60847e-09 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Ozone depletion | 3.04969e-14 | 3.04969e-14 | -6.31089e-30 | 匹配 | — |
| m111 | prod-a-neg9r28 | Ionising radiation, human health | 4.61447e-07 | 4.61447e-07 | 5.29396e-23 | 匹配 | — |
| m111 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m111 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 8.39413e-09 | 8.39413e-09 | -1.65436e-24 | 匹配 | — |
| m112 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Ecotoxicity, freshwater | 5.60988e-07 | 5.60988e-07 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Climate change (total) | 0.00032 | 0.00032 | 1.6263e-19 | 匹配 | — |
| m112 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Human toxicity, non-cancer | 3.51262e-14 | 3.51262e-14 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Climate change - fossil | 0.00032 | 0.00032 | 1.6263e-19 | 匹配 | — |
| m112 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 8.11113e-15 | 8.11113e-15 | -3.15544e-30 | 匹配 | — |
| m112 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 2.7015e-14 | 2.7015e-14 | 3.15544e-30 | 匹配 | — |
| m112 | prod-a-neg9r28 | Resource use, fossils | 0.000982 | 0.000982 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Resource use, minerals and metals | 3.84092e-13 | 3.84092e-13 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Water use (AWARE) | 4.70421e-06 | 4.70421e-06 | 8.47033e-22 | 匹配 | — |
| m112 | prod-a-neg9r28 | Land use | 0.000307 | 0.000307 | -5.42101e-20 | 匹配 | — |
| m112 | prod-a-neg9r28 | Eutrophication, freshwater | 2.37923e-09 | 2.37923e-09 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Particulate matter | 8.74855e-12 | 8.74855e-12 | 1.61559e-27 | 匹配 | — |
| m112 | prod-a-neg9r28 | Photochemical ozone formation, human health | 5.77454e-07 | 5.77454e-07 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Acidification | 4.27548e-07 | 4.27548e-07 | -5.29396e-23 | 匹配 | — |
| m112 | prod-a-neg9r28 | Eutrophication, terrestrial | 2.18348e-06 | 2.18348e-06 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Eutrophication, marine | 1.99383e-07 | 1.99383e-07 | 0 | 匹配 | — |
| m112 | prod-a-neg9r28 | Ozone depletion | 4.74223e-12 | 4.74223e-12 | -8.07794e-28 | 匹配 | — |
| m112 | prod-a-neg9r28 | Ionising radiation, human health | 8.67175e-06 | 8.67175e-06 | -3.38813e-21 | 匹配 | — |
| m112 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 7.40655e-09 | 7.40655e-09 | 1.65436e-24 | 匹配 | — |
| m112 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 5.53581e-07 | 5.53581e-07 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Ecotoxicity, freshwater | 2.24802e-05 | 2.24802e-05 | -3.38813e-21 | 匹配 | — |
| m113 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Climate change (total) | 0.008252 | 0.008252 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.15551e-12 | 1.15551e-12 | -2.01948e-28 | 匹配 | — |
| m113 | prod-a-neg9r28 | Climate change - fossil | 0.008252 | 0.008252 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 1.03798e-12 | 1.03798e-12 | 2.01948e-28 | 匹配 | — |
| m113 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 1.17538e-13 | 1.17538e-13 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Resource use, fossils | 0.087501 | 0.087501 | -1.38778e-17 | 匹配 | — |
| m113 | prod-a-neg9r28 | Resource use, minerals and metals | 8.48737e-07 | 8.48737e-07 | -1.05879e-22 | 匹配 | — |
| m113 | prod-a-neg9r28 | Water use (AWARE) | 0.001019 | 0.001019 | -6.50521e-19 | 匹配 | — |
| m113 | prod-a-neg9r28 | Land use | 0.026532 | 0.026532 | -3.46945e-18 | 匹配 | — |
| m113 | prod-a-neg9r28 | Eutrophication, freshwater | 7.30847e-07 | 7.30847e-07 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Particulate matter | 3.51206e-10 | 3.51206e-10 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Photochemical ozone formation, human health | 1.61244e-05 | 1.61244e-05 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Acidification | 2.14773e-05 | 2.14773e-05 | -3.38813e-21 | 匹配 | — |
| m113 | prod-a-neg9r28 | Eutrophication, terrestrial | 6.15571e-05 | 6.15571e-05 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Eutrophication, marine | 5.64202e-06 | 5.64202e-06 | -8.47033e-22 | 匹配 | — |
| m113 | prod-a-neg9r28 | Ozone depletion | 2.11849e-10 | 2.11849e-10 | 2.58494e-26 | 匹配 | — |
| m113 | prod-a-neg9r28 | Ionising radiation, human health | 0.000268 | 0.000268 | 0 | 匹配 | — |
| m113 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 7.69886e-06 | 7.69886e-06 | 1.69407e-21 | 匹配 | — |
| m113 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 1.47813e-05 | 1.47813e-05 | 1.69407e-21 | 匹配 | — |
| m114 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Ecotoxicity, freshwater | 2.24163e-05 | 2.24163e-05 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Climate change (total) | 0.008189 | 0.008189 | -1.73472e-18 | 匹配 | — |
| m114 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.14599e-12 | 1.14599e-12 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Climate change - fossil | 0.008189 | 0.008189 | -1.73472e-18 | 匹配 | — |
| m114 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 1.02845e-12 | 1.02845e-12 | 2.01948e-28 | 匹配 | — |
| m114 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 1.17538e-13 | 1.17538e-13 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Resource use, fossils | 0.086826 | 0.086826 | -1.38778e-17 | 匹配 | — |
| m114 | prod-a-neg9r28 | Resource use, minerals and metals | 8.48741e-07 | 8.48741e-07 | -1.05879e-22 | 匹配 | — |
| m114 | prod-a-neg9r28 | Water use (AWARE) | 0.001014 | 0.001014 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Land use | 0.026734 | 0.026734 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Eutrophication, freshwater | 7.25649e-07 | 7.25649e-07 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Particulate matter | 3.49554e-10 | 3.49554e-10 | -5.16988e-26 | 匹配 | — |
| m114 | prod-a-neg9r28 | Photochemical ozone formation, human health | 1.6067e-05 | 1.6067e-05 | -3.38813e-21 | 匹配 | — |
| m114 | prod-a-neg9r28 | Acidification | 2.13752e-05 | 2.13752e-05 | -3.38813e-21 | 匹配 | — |
| m114 | prod-a-neg9r28 | Eutrophication, terrestrial | 6.13382e-05 | 6.13382e-05 | -1.35525e-20 | 匹配 | — |
| m114 | prod-a-neg9r28 | Eutrophication, marine | 5.62203e-06 | 5.62203e-06 | -8.47033e-22 | 匹配 | — |
| m114 | prod-a-neg9r28 | Ozone depletion | 2.11386e-10 | 2.11386e-10 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Ionising radiation, human health | 0.000264 | 0.000264 | 0 | 匹配 | — |
| m114 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 7.69886e-06 | 7.69886e-06 | 1.69407e-21 | 匹配 | — |
| m114 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 1.47174e-05 | 1.47174e-05 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Ecotoxicity, freshwater | 2.2898e-05 | 2.2898e-05 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Climate change (total) | 0.008693 | 0.008693 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.21786e-12 | 1.21786e-12 | -2.01948e-28 | 匹配 | — |
| m115 | prod-a-neg9r28 | Climate change - fossil | 0.008693 | 0.008693 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 1.10032e-12 | 1.10032e-12 | 2.01948e-28 | 匹配 | — |
| m115 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 1.17538e-13 | 1.17538e-13 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Resource use, fossils | 0.092408 | 0.092408 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Resource use, minerals and metals | 8.48739e-07 | 8.48739e-07 | 1.05879e-22 | 匹配 | — |
| m115 | prod-a-neg9r28 | Water use (AWARE) | 0.001072 | 0.001072 | 2.1684e-19 | 匹配 | — |
| m115 | prod-a-neg9r28 | Land use | 0.027141 | 0.027141 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Eutrophication, freshwater | 7.69989e-07 | 7.69989e-07 | 1.05879e-22 | 匹配 | — |
| m115 | prod-a-neg9r28 | Particulate matter | 3.61494e-10 | 3.61494e-10 | -5.16988e-26 | 匹配 | — |
| m115 | prod-a-neg9r28 | Photochemical ozone formation, human health | 1.65072e-05 | 1.65072e-05 | -3.38813e-21 | 匹配 | — |
| m115 | prod-a-neg9r28 | Acidification | 2.21292e-05 | 2.21292e-05 | -6.77626e-21 | 匹配 | — |
| m115 | prod-a-neg9r28 | Eutrophication, terrestrial | 6.30239e-05 | 6.30239e-05 | -1.35525e-20 | 匹配 | — |
| m115 | prod-a-neg9r28 | Eutrophication, marine | 5.77596e-06 | 5.77596e-06 | -8.47033e-22 | 匹配 | — |
| m115 | prod-a-neg9r28 | Ozone depletion | 2.17981e-10 | 2.17981e-10 | 2.58494e-26 | 匹配 | — |
| m115 | prod-a-neg9r28 | Ionising radiation, human health | 0.000295 | 0.000295 | 0 | 匹配 | — |
| m115 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 7.69886e-06 | 7.69886e-06 | 1.69407e-21 | 匹配 | — |
| m115 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 1.51992e-05 | 1.51992e-05 | 1.69407e-21 | 匹配 | — |
| m116 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Ecotoxicity, freshwater | 2.28414e-05 | 2.28414e-05 | -3.38813e-21 | 匹配 | — |
| m116 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Climate change (total) | 0.008273 | 0.008273 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.15982e-12 | 1.15982e-12 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Climate change - fossil | 0.008273 | 0.008273 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 1.04227e-12 | 1.04227e-12 | 2.01948e-28 | 匹配 | — |
| m116 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 1.17554e-13 | 1.17554e-13 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Resource use, fossils | 0.087837 | 0.087837 | -1.38778e-17 | 匹配 | — |
| m116 | prod-a-neg9r28 | Resource use, minerals and metals | 8.48737e-07 | 8.48737e-07 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Water use (AWARE) | 0.00102 | 0.00102 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Land use | 0.028115 | 0.028115 | -3.46945e-18 | 匹配 | — |
| m116 | prod-a-neg9r28 | Eutrophication, freshwater | 7.3205e-07 | 7.3205e-07 | 1.05879e-22 | 匹配 | — |
| m116 | prod-a-neg9r28 | Particulate matter | 3.51518e-10 | 3.51518e-10 | -1.55096e-25 | 匹配 | — |
| m116 | prod-a-neg9r28 | Photochemical ozone formation, human health | 1.61636e-05 | 1.61636e-05 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Acidification | 2.15096e-05 | 2.15096e-05 | -3.38813e-21 | 匹配 | — |
| m116 | prod-a-neg9r28 | Eutrophication, terrestrial | 6.16447e-05 | 6.16447e-05 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Eutrophication, marine | 5.64865e-06 | 5.64865e-06 | -8.47033e-22 | 匹配 | — |
| m116 | prod-a-neg9r28 | Ozone depletion | 2.13194e-10 | 2.13194e-10 | 2.58494e-26 | 匹配 | — |
| m116 | prod-a-neg9r28 | Ionising radiation, human health | 0.000269 | 0.000269 | 0 | 匹配 | — |
| m116 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 7.86117e-06 | 7.86117e-06 | 1.69407e-21 | 匹配 | — |
| m116 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 1.49802e-05 | 1.49802e-05 | 1.69407e-21 | 匹配 | — |
| m117 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Ecotoxicity, freshwater | 1.89201e-05 | 1.89201e-05 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Climate change (total) | 0.006946 | 0.006946 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Human toxicity, non-cancer | 9.72657e-13 | 9.72657e-13 | 2.01948e-28 | 匹配 | — |
| m117 | prod-a-neg9r28 | Climate change - fossil | 0.006946 | 0.006946 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 8.7374e-13 | 8.7374e-13 | 2.01948e-28 | 匹配 | — |
| m117 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 9.89163e-14 | 9.89163e-14 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Resource use, fossils | 0.073653 | 0.073653 | -1.38778e-17 | 匹配 | — |
| m117 | prod-a-neg9r28 | Resource use, minerals and metals | 7.14272e-07 | 7.14272e-07 | -1.05879e-22 | 匹配 | — |
| m117 | prod-a-neg9r28 | Water use (AWARE) | 0.000906 | 0.000906 | 1.51788e-18 | 匹配 | — |
| m117 | prod-a-neg9r28 | Land use | 0.022331 | 0.022331 | 3.46945e-18 | 匹配 | — |
| m117 | prod-a-neg9r28 | Eutrophication, freshwater | 6.15202e-07 | 6.15202e-07 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Particulate matter | 2.95602e-10 | 2.95602e-10 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Photochemical ozone formation, human health | 1.35711e-05 | 1.35711e-05 | 3.38813e-21 | 匹配 | — |
| m117 | prod-a-neg9r28 | Acidification | 1.80769e-05 | 1.80769e-05 | 0 | 匹配 | — |
| m117 | prod-a-neg9r28 | Eutrophication, terrestrial | 5.18094e-05 | 5.18094e-05 | 1.35525e-20 | 匹配 | — |
| m117 | prod-a-neg9r28 | Eutrophication, marine | 4.7486e-06 | 4.7486e-06 | 8.47033e-22 | 匹配 | — |
| m117 | prod-a-neg9r28 | Ozone depletion | 1.78291e-10 | 1.78291e-10 | -2.58494e-26 | 匹配 | — |
| m117 | prod-a-neg9r28 | Ionising radiation, human health | 0.000226 | 0.000226 | 2.71051e-20 | 匹配 | — |
| m117 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 6.47914e-06 | 6.47914e-06 | 1.69407e-21 | 匹配 | — |
| m117 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 1.2441e-05 | 1.2441e-05 | -1.69407e-21 | 匹配 | — |
| m118 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Ecotoxicity, freshwater | 1.95894e-05 | 1.95894e-05 | -3.38813e-21 | 匹配 | — |
| m118 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Climate change (total) | 0.008016 | 0.008016 | -1.73472e-18 | 匹配 | — |
| m118 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Human toxicity, non-cancer | 1.16878e-12 | 1.16878e-12 | -4.03897e-28 | 匹配 | — |
| m118 | prod-b-neg18r28 | Climate change - fossil | 0.008016 | 0.008016 | -1.73472e-18 | 匹配 | — |
| m118 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 1.07028e-12 | 1.07028e-12 | -2.01948e-28 | 匹配 | — |
| m118 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 9.85e-14 | 9.85e-14 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Resource use, fossils | 0.086352 | 0.086352 | -2.77556e-17 | 匹配 | — |
| m118 | prod-b-neg18r28 | Resource use, minerals and metals | 9.22976e-07 | 9.22976e-07 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Water use (AWARE) | 0.000777 | 0.000777 | 2.1684e-19 | 匹配 | — |
| m118 | prod-b-neg18r28 | Land use | 0.027971 | 0.027971 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Eutrophication, freshwater | 7.91139e-07 | 7.91139e-07 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Particulate matter | 2.68175e-10 | 2.68175e-10 | 5.16988e-26 | 匹配 | — |
| m118 | prod-b-neg18r28 | Photochemical ozone formation, human health | 9.39807e-06 | 9.39807e-06 | -1.69407e-21 | 匹配 | — |
| m118 | prod-b-neg18r28 | Acidification | 1.64391e-05 | 1.64391e-05 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Eutrophication, terrestrial | 3.49554e-05 | 3.49554e-05 | -6.77626e-21 | 匹配 | — |
| m118 | prod-b-neg18r28 | Eutrophication, marine | 3.21469e-06 | 3.21469e-06 | -8.47033e-22 | 匹配 | — |
| m118 | prod-b-neg18r28 | Ozone depletion | 1.73238e-10 | 1.73238e-10 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Ionising radiation, human health | 0.00028 | 0.00028 | -5.42101e-20 | 匹配 | — |
| m118 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 8.32477e-06 | 8.32477e-06 | 0 | 匹配 | — |
| m118 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 1.12646e-05 | 1.12646e-05 | -3.38813e-21 | 匹配 | — |
| m119 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Ecotoxicity, freshwater | 2.74377e-06 | 2.74377e-06 | -4.23516e-22 | 匹配 | — |
| m119 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Climate change (total) | 0.000449 | 0.000449 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Human toxicity, non-cancer | 3.22413e-14 | 3.22413e-14 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Climate change - fossil | 0.000449 | 0.000449 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 3.22413e-14 | 3.22413e-14 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Resource use, fossils | 0.005668 | 0.005668 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Resource use, minerals and metals | 6.86966e-14 | 6.86966e-14 | 1.26218e-29 | 匹配 | — |
| m119 | prod-b-neg18r28 | Water use (AWARE) | 7.2664e-06 | 7.2664e-06 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Land use | 0.000324 | 0.000324 | 5.42101e-20 | 匹配 | — |
| m119 | prod-b-neg18r28 | Eutrophication, freshwater | 4.36467e-09 | 4.36467e-09 | -8.27181e-25 | 匹配 | — |
| m119 | prod-b-neg18r28 | Particulate matter | 9.25486e-11 | 9.25486e-11 | 1.29247e-26 | 匹配 | — |
| m119 | prod-b-neg18r28 | Photochemical ozone formation, human health | 6.57101e-06 | 6.57101e-06 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Acidification | 5.84774e-06 | 5.84774e-06 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Eutrophication, terrestrial | 2.63294e-05 | 2.63294e-05 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Eutrophication, marine | 2.40426e-06 | 2.40426e-06 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Ozone depletion | 3.7708e-11 | 3.7708e-11 | -6.46235e-27 | 匹配 | — |
| m119 | prod-b-neg18r28 | Ionising radiation, human health | 2.26169e-07 | 2.26169e-07 | -2.64698e-23 | 匹配 | — |
| m119 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m119 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 2.74377e-06 | 2.74377e-06 | -4.23516e-22 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.004179 | 0.004179 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Climate change (total) | 1.779859 | 1.779859 | 2.22045e-16 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.00018e-10 | 2.00018e-10 | 2.58494e-26 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.779859 | 1.779859 | 2.22045e-16 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.00018e-10 | 2.00018e-10 | 2.58494e-26 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Resource use, fossils | 40.62151 | 40.62151 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.99091e-09 | 2.99091e-09 | -4.1359e-25 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.102552 | 0.102552 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Land use | 2.308268 | 2.308268 | -4.44089e-16 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 6.86118e-05 | 6.86118e-05 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Particulate matter | 1.84657e-08 | 1.84657e-08 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001739 | 0.001739 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Acidification | 0.002229 | 0.002229 | -4.33681e-19 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.005425 | 0.005425 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000495 | 0.000495 | -1.0842e-19 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Ozone depletion | 2.36182e-07 | 2.36182e-07 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.026542 | 0.026542 | 3.46945e-18 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m12 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.004179 | 0.004179 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Ecotoxicity, freshwater | 4.35178e-07 | 4.35178e-07 | -5.29396e-23 | 匹配 | — |
| m120 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Climate change (total) | 4.15484e-05 | 4.15484e-05 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Human toxicity, non-cancer | 5.03066e-15 | 5.03066e-15 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Climate change - fossil | 4.15484e-05 | 4.15484e-05 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 4.26081e-15 | 4.26081e-15 | -7.88861e-31 | 匹配 | — |
| m120 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 7.69855e-16 | 7.69855e-16 | -9.86076e-32 | 匹配 | — |
| m120 | prod-b-neg18r28 | Resource use, fossils | 0.000447 | 0.000447 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Resource use, minerals and metals | 1.06514e-14 | 1.06514e-14 | 1.57772e-30 | 匹配 | — |
| m120 | prod-b-neg18r28 | Water use (AWARE) | 7.64842e-07 | 7.64842e-07 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Land use | 2.22197e-05 | 2.22197e-05 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Eutrophication, freshwater | 4.02265e-10 | 4.02265e-10 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Particulate matter | 7.0644e-12 | 7.0644e-12 | -8.07794e-28 | 匹配 | — |
| m120 | prod-b-neg18r28 | Photochemical ozone formation, human health | 3.62313e-07 | 3.62313e-07 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Acidification | 2.56356e-07 | 2.56356e-07 | -5.29396e-23 | 匹配 | — |
| m120 | prod-b-neg18r28 | Eutrophication, terrestrial | 1.324e-06 | 1.324e-06 | 2.11758e-22 | 匹配 | — |
| m120 | prod-b-neg18r28 | Eutrophication, marine | 1.209e-07 | 1.209e-07 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Ozone depletion | 3.06163e-12 | 3.06163e-12 | -4.03897e-28 | 匹配 | — |
| m120 | prod-b-neg18r28 | Ionising radiation, human health | 2.61797e-07 | 2.61797e-07 | 5.29396e-23 | 匹配 | — |
| m120 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 2.11066e-10 | 2.11066e-10 | 0 | 匹配 | — |
| m120 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 4.34967e-07 | 4.34967e-07 | -5.29396e-23 | 匹配 | — |
| m121 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Ecotoxicity, freshwater | 9.1515e-09 | 9.1515e-09 | -1.65436e-24 | 匹配 | — |
| m121 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Climate change (total) | 9.51645e-06 | 9.51645e-06 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Human toxicity, non-cancer | 1.36158e-15 | 1.36158e-15 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Climate change - fossil | 9.51645e-06 | 9.51645e-06 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 1.36158e-15 | 1.36158e-15 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Resource use, fossils | 9.78509e-05 | 9.78509e-05 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Resource use, minerals and metals | 6.01982e-14 | 6.01982e-14 | 1.26218e-29 | 匹配 | — |
| m121 | prod-b-neg18r28 | Water use (AWARE) | 0.000316 | 0.000316 | 1.6263e-19 | 匹配 | — |
| m121 | prod-b-neg18r28 | Land use | 1.9198e-05 | 1.9198e-05 | -3.38813e-21 | 匹配 | — |
| m121 | prod-b-neg18r28 | Eutrophication, freshwater | 9.27429e-10 | 9.27429e-10 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Particulate matter | 2.41443e-13 | 2.41443e-13 | -5.04871e-29 | 匹配 | — |
| m121 | prod-b-neg18r28 | Photochemical ozone formation, human health | 8.19621e-09 | 8.19621e-09 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Acidification | 1.47816e-08 | 1.47816e-08 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Eutrophication, terrestrial | 3.11431e-08 | 3.11431e-08 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Eutrophication, marine | 2.84382e-09 | 2.84382e-09 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Ozone depletion | 3.32485e-14 | 3.32485e-14 | -6.31089e-30 | 匹配 | — |
| m121 | prod-b-neg18r28 | Ionising radiation, human health | 5.03082e-07 | 5.03082e-07 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m121 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 9.1515e-09 | 9.1515e-09 | -1.65436e-24 | 匹配 | — |
| m122 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Ecotoxicity, freshwater | 5.7304e-07 | 5.7304e-07 | 1.05879e-22 | 匹配 | — |
| m122 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Climate change (total) | 0.00034 | 0.00034 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Human toxicity, non-cancer | 3.72868e-14 | 3.72868e-14 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Climate change - fossil | 0.00034 | 0.00034 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 8.46555e-15 | 8.46555e-15 | 1.57772e-30 | 匹配 | — |
| m122 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 2.88213e-14 | 2.88213e-14 | -6.31089e-30 | 匹配 | — |
| m122 | prod-b-neg18r28 | Resource use, fossils | 0.001032 | 0.001032 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Resource use, minerals and metals | 4.17884e-13 | 4.17884e-13 | -5.04871e-29 | 匹配 | — |
| m122 | prod-b-neg18r28 | Water use (AWARE) | 5.06203e-06 | 5.06203e-06 | -2.5411e-21 | 匹配 | — |
| m122 | prod-b-neg18r28 | Land use | 0.000336 | 0.000336 | 5.42101e-20 | 匹配 | — |
| m122 | prod-b-neg18r28 | Eutrophication, freshwater | 2.56146e-09 | 2.56146e-09 | -4.1359e-25 | 匹配 | — |
| m122 | prod-b-neg18r28 | Particulate matter | 8.89964e-12 | 8.89964e-12 | 1.61559e-27 | 匹配 | — |
| m122 | prod-b-neg18r28 | Photochemical ozone formation, human health | 5.94792e-07 | 5.94792e-07 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Acidification | 4.41392e-07 | 4.41392e-07 | 5.29396e-23 | 匹配 | — |
| m122 | prod-b-neg18r28 | Eutrophication, terrestrial | 2.25177e-06 | 2.25177e-06 | 4.23516e-22 | 匹配 | — |
| m122 | prod-b-neg18r28 | Eutrophication, marine | 2.05619e-07 | 2.05619e-07 | 2.64698e-23 | 匹配 | — |
| m122 | prod-b-neg18r28 | Ozone depletion | 4.90328e-12 | 4.90328e-12 | -8.07794e-28 | 匹配 | — |
| m122 | prod-b-neg18r28 | Ionising radiation, human health | 9.43376e-06 | 9.43376e-06 | 1.69407e-21 | 匹配 | — |
| m122 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 7.90176e-09 | 7.90176e-09 | 0 | 匹配 | — |
| m122 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 5.65138e-07 | 5.65138e-07 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Ecotoxicity, freshwater | 2.33505e-05 | 2.33505e-05 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Climate change (total) | 0.008856 | 0.008856 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Human toxicity, non-cancer | 1.2447e-12 | 1.2447e-12 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Climate change - fossil | 0.008856 | 0.008856 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 1.11661e-12 | 1.11661e-12 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 1.28091e-13 | 1.28091e-13 | 2.52435e-29 | 匹配 | — |
| m123 | prod-b-neg18r28 | Resource use, fossils | 0.093597 | 0.093597 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Resource use, minerals and metals | 9.22977e-07 | 9.22977e-07 | 3.17637e-22 | 匹配 | — |
| m123 | prod-b-neg18r28 | Water use (AWARE) | 0.001106 | 0.001106 | -4.33681e-19 | 匹配 | — |
| m123 | prod-b-neg18r28 | Land use | 0.028672 | 0.028672 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Eutrophication, freshwater | 7.99395e-07 | 7.99395e-07 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Particulate matter | 3.7693e-10 | 3.7693e-10 | -5.16988e-26 | 匹配 | — |
| m123 | prod-b-neg18r28 | Photochemical ozone formation, human health | 1.69344e-05 | 1.69344e-05 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Acidification | 2.29993e-05 | 2.29993e-05 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Eutrophication, terrestrial | 6.48917e-05 | 6.48917e-05 | -1.35525e-20 | 匹配 | — |
| m123 | prod-b-neg18r28 | Eutrophication, marine | 5.94831e-06 | 5.94831e-06 | -8.47033e-22 | 匹配 | — |
| m123 | prod-b-neg18r28 | Ozone depletion | 2.18944e-10 | 2.18944e-10 | -2.58494e-26 | 匹配 | — |
| m123 | prod-b-neg18r28 | Ionising radiation, human health | 0.000291 | 0.000291 | 0 | 匹配 | — |
| m123 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 8.33288e-06 | 8.33288e-06 | 1.69407e-21 | 匹配 | — |
| m123 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 1.50176e-05 | 1.50176e-05 | -1.69407e-21 | 匹配 | — |
| m124 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Ecotoxicity, freshwater | 2.32866e-05 | 2.32866e-05 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Climate change (total) | 0.008793 | 0.008793 | 1.73472e-18 | 匹配 | — |
| m124 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Human toxicity, non-cancer | 1.23517e-12 | 1.23517e-12 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Climate change - fossil | 0.008793 | 0.008793 | 1.73472e-18 | 匹配 | — |
| m124 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 1.10708e-12 | 1.10708e-12 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 1.28091e-13 | 1.28091e-13 | 2.52435e-29 | 匹配 | — |
| m124 | prod-b-neg18r28 | Resource use, fossils | 0.092923 | 0.092923 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Resource use, minerals and metals | 9.2298e-07 | 9.2298e-07 | 3.17637e-22 | 匹配 | — |
| m124 | prod-b-neg18r28 | Water use (AWARE) | 0.001101 | 0.001101 | -2.1684e-19 | 匹配 | — |
| m124 | prod-b-neg18r28 | Land use | 0.028874 | 0.028874 | -3.46945e-18 | 匹配 | — |
| m124 | prod-b-neg18r28 | Eutrophication, freshwater | 7.94197e-07 | 7.94197e-07 | 1.05879e-22 | 匹配 | — |
| m124 | prod-b-neg18r28 | Particulate matter | 3.75278e-10 | 3.75278e-10 | -5.16988e-26 | 匹配 | — |
| m124 | prod-b-neg18r28 | Photochemical ozone formation, human health | 1.68769e-05 | 1.68769e-05 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Acidification | 2.28973e-05 | 2.28973e-05 | -3.38813e-21 | 匹配 | — |
| m124 | prod-b-neg18r28 | Eutrophication, terrestrial | 6.46728e-05 | 6.46728e-05 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Eutrophication, marine | 5.92833e-06 | 5.92833e-06 | 8.47033e-22 | 匹配 | — |
| m124 | prod-b-neg18r28 | Ozone depletion | 2.18481e-10 | 2.18481e-10 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Ionising radiation, human health | 0.000286 | 0.000286 | 0 | 匹配 | — |
| m124 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 8.33288e-06 | 8.33288e-06 | 1.69407e-21 | 匹配 | — |
| m124 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 1.49537e-05 | 1.49537e-05 | 1.69407e-21 | 匹配 | — |
| m125 | prod-b-neg18r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Ecotoxicity, freshwater | 1.96526e-05 | 1.96526e-05 | 3.38813e-21 | 匹配 | — |
| m125 | prod-b-neg18r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Climate change (total) | 0.007454 | 0.007454 | 8.67362e-19 | 匹配 | — |
| m125 | prod-b-neg18r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Human toxicity, non-cancer | 1.04773e-12 | 1.04773e-12 | 4.03897e-28 | 匹配 | — |
| m125 | prod-b-neg18r28 | Climate change - fossil | 0.007454 | 0.007454 | 8.67362e-19 | 匹配 | — |
| m125 | prod-b-neg18r28 | Human toxicity, non-cancer - organics | 9.39931e-13 | 9.39931e-13 | 4.03897e-28 | 匹配 | — |
| m125 | prod-b-neg18r28 | Human toxicity, non-cancer - inorganics | 1.07798e-13 | 1.07798e-13 | -1.26218e-29 | 匹配 | — |
| m125 | prod-b-neg18r28 | Resource use, fossils | 0.078785 | 0.078785 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Resource use, minerals and metals | 7.7675e-07 | 7.7675e-07 | 2.11758e-22 | 匹配 | — |
| m125 | prod-b-neg18r28 | Water use (AWARE) | 0.000984 | 0.000984 | -4.33681e-19 | 匹配 | — |
| m125 | prod-b-neg18r28 | Land use | 0.024133 | 0.024133 | 0 | 匹配 | — |
| m125 | prod-b-neg18r28 | Eutrophication, freshwater | 6.72903e-07 | 6.72903e-07 | 2.11758e-22 | 匹配 | — |
| m125 | prod-b-neg18r28 | Particulate matter | 3.17253e-10 | 3.17253e-10 | 1.03398e-25 | 匹配 | — |
| m125 | prod-b-neg18r28 | Photochemical ozone formation, human health | 1.42529e-05 | 1.42529e-05 | -1.69407e-21 | 匹配 | — |
| m125 | prod-b-neg18r28 | Acidification | 1.93581e-05 | 1.93581e-05 | 3.38813e-21 | 匹配 | — |
| m125 | prod-b-neg18r28 | Eutrophication, terrestrial | 5.46162e-05 | 5.46162e-05 | -1.35525e-20 | 匹配 | — |
| m125 | prod-b-neg18r28 | Eutrophication, marine | 5.0064e-06 | 5.0064e-06 | -8.47033e-22 | 匹配 | — |
| m125 | prod-b-neg18r28 | Ozone depletion | 1.84263e-10 | 1.84263e-10 | 1.03398e-25 | 匹配 | — |
| m125 | prod-b-neg18r28 | Ionising radiation, human health | 0.000245 | 0.000245 | 5.42101e-20 | 匹配 | — |
| m125 | prod-b-neg18r28 | Ecotoxicity, freshwater - inorganics | 7.0127e-06 | 7.0127e-06 | 8.47033e-22 | 匹配 | — |
| m125 | prod-b-neg18r28 | Ecotoxicity, freshwater - organics | 1.26399e-05 | 1.26399e-05 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 1.84634e-05 | 1.84634e-05 | -3.38813e-21 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Climate change (total) | 0.007595 | 0.007595 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Human toxicity, non-cancer | 1.0921e-12 | 1.0921e-12 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Climate change - fossil | 0.007595 | 0.007595 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 1.00995e-12 | 1.00995e-12 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 8.21474e-14 | 8.21474e-14 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Resource use, fossils | 0.082141 | 0.082141 | -2.77556e-17 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Resource use, minerals and metals | 8.5691e-07 | 8.5691e-07 | -2.11758e-22 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Water use (AWARE) | 0.000723 | 0.000723 | 6.50521e-19 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Land use | 0.026805 | 0.026805 | 3.46945e-18 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Eutrophication, freshwater | 7.16729e-07 | 7.16729e-07 | 1.05879e-22 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Particulate matter | 2.62021e-10 | 2.62021e-10 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 9.11077e-06 | 9.11077e-06 | 1.69407e-21 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Acidification | 1.5569e-05 | 1.5569e-05 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Eutrophication, terrestrial | 3.39937e-05 | 3.39937e-05 | 6.77626e-21 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Eutrophication, marine | 3.12489e-06 | 3.12489e-06 | 4.23516e-22 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Ozone depletion | 1.80591e-10 | 1.80591e-10 | -2.58494e-26 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Ionising radiation, human health | 0.000263 | 0.000263 | -5.42101e-20 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 7.74601e-06 | 7.74601e-06 | 0 | 匹配 | — |
| m126 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 1.07174e-05 | 1.07174e-05 | 1.69407e-21 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 2.37948e-06 | 2.37948e-06 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Climate change (total) | 0.000405 | 0.000405 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Human toxicity, non-cancer | 2.82457e-14 | 2.82457e-14 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Climate change - fossil | 0.000405 | 0.000405 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 2.82457e-14 | 2.82457e-14 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Resource use, fossils | 0.005102 | 0.005102 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Resource use, minerals and metals | 6.5167e-14 | 6.5167e-14 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Water use (AWARE) | 6.40557e-06 | 6.40557e-06 | -8.47033e-22 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Land use | 0.00027 | 0.00027 | 5.42101e-20 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Eutrophication, freshwater | 3.89743e-09 | 3.89743e-09 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Particulate matter | 9.06557e-11 | 9.06557e-11 | 1.29247e-26 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 6.33439e-06 | 6.33439e-06 | -8.47033e-22 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Acidification | 5.68446e-06 | 5.68446e-06 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Eutrophication, terrestrial | 2.55035e-05 | 2.55035e-05 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Eutrophication, marine | 2.32885e-06 | 2.32885e-06 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Ozone depletion | 3.37616e-11 | 3.37616e-11 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Ionising radiation, human health | 2.01958e-07 | 2.01958e-07 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m127 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 2.37948e-06 | 2.37948e-06 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 4.32302e-07 | 4.32302e-07 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Climate change (total) | 4.1071e-05 | 4.1071e-05 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Human toxicity, non-cancer | 4.98493e-15 | 4.98493e-15 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Climate change - fossil | 4.1071e-05 | 4.1071e-05 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 4.22903e-15 | 4.22903e-15 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 7.55898e-16 | 7.55898e-16 | -9.86076e-32 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Resource use, fossils | 0.000443 | 0.000443 | 5.42101e-20 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Resource use, minerals and metals | 1.06125e-14 | 1.06125e-14 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Water use (AWARE) | 7.57869e-07 | 7.57869e-07 | 1.05879e-22 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Land use | 2.17795e-05 | 2.17795e-05 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Eutrophication, freshwater | 3.98404e-10 | 3.98404e-10 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Particulate matter | 7.04982e-12 | 7.04982e-12 | -8.07794e-28 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 3.60414e-07 | 3.60414e-07 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Acidification | 2.55049e-07 | 2.55049e-07 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Eutrophication, terrestrial | 1.31734e-06 | 1.31734e-06 | 2.11758e-22 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Eutrophication, marine | 1.20293e-07 | 1.20293e-07 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Ozone depletion | 3.03058e-12 | 3.03058e-12 | 0 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Ionising radiation, human health | 2.61511e-07 | 2.61511e-07 | -5.29396e-23 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 2.0724e-10 | 2.0724e-10 | -2.58494e-26 | 匹配 | — |
| m128 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 4.32094e-07 | 4.32094e-07 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 8.37991e-09 | 8.37991e-09 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Climate change (total) | 8.71408e-06 | 8.71408e-06 | -1.69407e-21 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Human toxicity, non-cancer | 1.24678e-15 | 1.24678e-15 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Climate change - fossil | 8.71408e-06 | 8.71408e-06 | -1.69407e-21 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 1.24678e-15 | 1.24678e-15 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Resource use, fossils | 8.96008e-05 | 8.96008e-05 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Resource use, minerals and metals | 5.51227e-14 | 5.51227e-14 | 6.31089e-30 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Water use (AWARE) | 0.000289 | 0.000289 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Land use | 1.75793e-05 | 1.75793e-05 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Eutrophication, freshwater | 8.49235e-10 | 8.49235e-10 | 1.03398e-25 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Particulate matter | 2.21086e-13 | 2.21086e-13 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 7.50516e-09 | 7.50516e-09 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Acidification | 1.35353e-08 | 1.35353e-08 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Eutrophication, terrestrial | 2.85173e-08 | 2.85173e-08 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Eutrophication, marine | 2.60405e-09 | 2.60405e-09 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Ozone depletion | 3.04452e-14 | 3.04452e-14 | -6.31089e-30 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Ionising radiation, human health | 4.60666e-07 | 4.60666e-07 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m129 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 8.37991e-09 | 8.37991e-09 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.006393 | 0.006393 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Climate change (total) | 1.614002 | 1.614002 | 2.22045e-16 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.23296e-10 | 2.23296e-10 | 2.58494e-26 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.614002 | 1.614002 | 2.22045e-16 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.23296e-10 | 2.23296e-10 | 2.58494e-26 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Resource use, fossils | 58.588867 | 58.588867 | 7.10543e-15 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.44011e-09 | 1.44011e-09 | -4.1359e-25 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.10492 | 0.10492 | 1.38778e-17 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Land use | 2.679305 | 2.679305 | 4.44089e-16 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 5.94437e-05 | 5.94437e-05 | 6.77626e-21 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Particulate matter | 1.64528e-08 | 1.64528e-08 | -3.30872e-24 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002189 | 0.002189 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Acidification | 0.00271 | 0.00271 | 4.33681e-19 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.006168 | 0.006168 | 8.67362e-19 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000563 | 0.000563 | 1.0842e-19 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Ozone depletion | 3.67419e-07 | 3.67419e-07 | 5.29396e-23 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.014356 | 0.014356 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m13 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.006393 | 0.006393 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 5.91743e-07 | 5.91743e-07 | 1.05879e-22 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Climate change (total) | 0.00032 | 0.00032 | 5.42101e-20 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Human toxicity, non-cancer | 3.52129e-14 | 3.52129e-14 | -6.31089e-30 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Climate change - fossil | 0.00032 | 0.00032 | 5.42101e-20 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 8.95806e-15 | 8.95806e-15 | 1.57772e-30 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 2.62549e-14 | 2.62549e-14 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Resource use, fossils | 0.00111 | 0.00111 | 2.1684e-19 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Resource use, minerals and metals | 4.73083e-13 | 4.73083e-13 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Water use (AWARE) | 5.61272e-06 | 5.61272e-06 | -1.69407e-21 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Land use | 0.000378 | 0.000378 | -5.42101e-20 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Eutrophication, freshwater | 2.80063e-09 | 2.80063e-09 | -8.27181e-25 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Particulate matter | 9.07751e-12 | 9.07751e-12 | -3.23117e-27 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 5.97155e-07 | 5.97155e-07 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Acidification | 4.43862e-07 | 4.43862e-07 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Eutrophication, terrestrial | 2.25249e-06 | 2.25249e-06 | 0 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Eutrophication, marine | 2.05685e-07 | 2.05685e-07 | -2.64698e-23 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Ozone depletion | 5.18225e-12 | 5.18225e-12 | -8.07794e-28 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Ionising radiation, human health | 1.07511e-05 | 1.07511e-05 | -1.69407e-21 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 7.19814e-09 | 7.19814e-09 | 8.27181e-25 | 匹配 | — |
| m130 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 5.84545e-07 | 5.84545e-07 | 1.05879e-22 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 2.18753e-05 | 2.18753e-05 | -3.38813e-21 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Climate change (total) | 0.00837 | 0.00837 | -1.73472e-18 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Human toxicity, non-cancer | 1.16179e-12 | 1.16179e-12 | -4.03897e-28 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Climate change - fossil | 0.00837 | 0.00837 | -1.73472e-18 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 1.05263e-12 | 1.05263e-12 | -2.01948e-28 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 1.09158e-13 | 1.09158e-13 | -1.26218e-29 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Resource use, fossils | 0.088885 | 0.088885 | -1.38778e-17 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Resource use, minerals and metals | 8.56911e-07 | 8.56911e-07 | -2.11758e-22 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Water use (AWARE) | 0.001025 | 0.001025 | 6.50521e-19 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Land use | 0.027492 | 0.027492 | -3.46945e-18 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Eutrophication, freshwater | 7.24675e-07 | 7.24675e-07 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Particulate matter | 3.69025e-10 | 3.69025e-10 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 1.64102e-05 | 1.64102e-05 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Acidification | 2.19659e-05 | 2.19659e-05 | -3.38813e-21 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Eutrophication, terrestrial | 6.30956e-05 | 6.30956e-05 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Eutrophication, marine | 5.78232e-06 | 5.78232e-06 | -8.47033e-22 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Ozone depletion | 2.22596e-10 | 2.22596e-10 | 0 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Ionising radiation, human health | 0.000274 | 0.000274 | -5.42101e-20 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 7.75342e-06 | 7.75342e-06 | -1.69407e-21 | 匹配 | — |
| m131 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 1.41219e-05 | 1.41219e-05 | -1.69407e-21 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 2.18114e-05 | 2.18114e-05 | -3.38813e-21 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Climate change (total) | 0.008307 | 0.008307 | -1.73472e-18 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Human toxicity, non-cancer | 1.15226e-12 | 1.15226e-12 | -4.03897e-28 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Climate change - fossil | 0.008307 | 0.008307 | -1.73472e-18 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 1.0431e-12 | 1.0431e-12 | -4.03897e-28 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 1.09158e-13 | 1.09158e-13 | -1.26218e-29 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Resource use, fossils | 0.08821 | 0.08821 | -1.38778e-17 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Resource use, minerals and metals | 8.56915e-07 | 8.56915e-07 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Water use (AWARE) | 0.001021 | 0.001021 | 1.0842e-18 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Land use | 0.027694 | 0.027694 | -6.93889e-18 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Eutrophication, freshwater | 7.19478e-07 | 7.19478e-07 | -1.05879e-22 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Particulate matter | 3.67373e-10 | 3.67373e-10 | -5.16988e-26 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 1.63528e-05 | 1.63528e-05 | -3.38813e-21 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Acidification | 2.18638e-05 | 2.18638e-05 | -6.77626e-21 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Eutrophication, terrestrial | 6.28767e-05 | 6.28767e-05 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Eutrophication, marine | 5.76233e-06 | 5.76233e-06 | -8.47033e-22 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Ozone depletion | 2.22133e-10 | 2.22133e-10 | -2.58494e-26 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Ionising radiation, human health | 0.00027 | 0.00027 | 0 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 7.75342e-06 | 7.75342e-06 | -1.69407e-21 | 匹配 | — |
| m132 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 1.4058e-05 | 1.4058e-05 | -1.69407e-21 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Ecotoxicity, freshwater | 1.8411e-05 | 1.8411e-05 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Climate change (total) | 0.007046 | 0.007046 | -1.73472e-18 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Human toxicity, non-cancer | 9.77936e-13 | 9.77936e-13 | -2.01948e-28 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Climate change - fossil | 0.007046 | 0.007046 | -1.73472e-18 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Human toxicity, non-cancer - organics | 8.86071e-13 | 8.86071e-13 | 1.00974e-28 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Human toxicity, non-cancer - inorganics | 9.18643e-14 | 9.18643e-14 | -1.26218e-29 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Resource use, fossils | 0.074818 | 0.074818 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Resource use, minerals and metals | 7.21151e-07 | 7.21151e-07 | -1.05879e-22 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Water use (AWARE) | 0.000912 | 0.000912 | -9.75782e-19 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Land use | 0.02314 | 0.02314 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Eutrophication, freshwater | 6.10008e-07 | 6.10008e-07 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Particulate matter | 3.10598e-10 | 3.10598e-10 | -5.16988e-26 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Photochemical ozone formation, human health | 1.38116e-05 | 1.38116e-05 | -3.38813e-21 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Acidification | 1.84881e-05 | 1.84881e-05 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Eutrophication, terrestrial | 5.31042e-05 | 5.31042e-05 | -6.77626e-21 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Eutrophication, marine | 4.86667e-06 | 4.86667e-06 | -8.47033e-22 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Ozone depletion | 1.87336e-10 | 1.87336e-10 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Ionising radiation, human health | 0.000231 | 0.000231 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Ecotoxicity, freshwater - inorganics | 6.52505e-06 | 6.52505e-06 | 0 | 匹配 | — |
| m133 | prod-c-neg19rc20 | Ecotoxicity, freshwater - organics | 1.1886e-05 | 1.1886e-05 | -1.69407e-21 | 匹配 | — |
| m134 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.58389e-05 | 1.58389e-05 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Climate change (total) | 0.006531 | 0.006531 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.43236e-13 | 9.43236e-13 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Climate change - fossil | 0.006531 | 0.006531 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 8.68505e-13 | 8.68505e-13 | -3.02923e-28 | 匹配 | — |
| m134 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 7.47303e-14 | 7.47303e-14 | -1.26218e-29 | 匹配 | — |
| m134 | prod-d-neg21c20 | Resource use, fossils | 0.070774 | 0.070774 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40869e-07 | 7.40869e-07 | -2.11758e-22 | 匹配 | — |
| m134 | prod-d-neg21c20 | Water use (AWARE) | 0.000626 | 0.000626 | 1.0842e-19 | 匹配 | — |
| m134 | prod-d-neg21c20 | Land use | 0.022339 | 0.022339 | -6.93889e-18 | 匹配 | — |
| m134 | prod-d-neg21c20 | Eutrophication, freshwater | 6.25332e-07 | 6.25332e-07 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Particulate matter | 2.23205e-10 | 2.23205e-10 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Photochemical ozone formation, human health | 7.79742e-06 | 7.79742e-06 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Acidification | 1.34208e-05 | 1.34208e-05 | -3.38813e-21 | 匹配 | — |
| m134 | prod-d-neg21c20 | Eutrophication, terrestrial | 2.90908e-05 | 2.90908e-05 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Eutrophication, marine | 2.6747e-06 | 2.6747e-06 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Ozone depletion | 1.49406e-10 | 1.49406e-10 | 0 | 匹配 | — |
| m134 | prod-d-neg21c20 | Ionising radiation, human health | 0.000226 | 0.000226 | 2.71051e-20 | 匹配 | — |
| m134 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.68079e-06 | 6.68079e-06 | 8.47033e-22 | 匹配 | — |
| m134 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 9.15813e-06 | 9.15813e-06 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Ecotoxicity, freshwater | 2.07096e-06 | 2.07096e-06 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Climate change (total) | 0.000356 | 0.000356 | -5.42101e-20 | 匹配 | — |
| m135 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Human toxicity, non-cancer | 2.46416e-14 | 2.46416e-14 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Climate change - fossil | 0.000356 | 0.000356 | -5.42101e-20 | 匹配 | — |
| m135 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 2.46416e-14 | 2.46416e-14 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Resource use, fossils | 0.004478 | 0.004478 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Resource use, minerals and metals | 5.78598e-14 | 5.78598e-14 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Water use (AWARE) | 5.59626e-06 | 5.59626e-06 | -8.47033e-22 | 匹配 | — |
| m135 | prod-d-neg21c20 | Land use | 0.000233 | 0.000233 | -2.71051e-20 | 匹配 | — |
| m135 | prod-d-neg21c20 | Eutrophication, freshwater | 3.41502e-09 | 3.41502e-09 | -4.1359e-25 | 匹配 | — |
| m135 | prod-d-neg21c20 | Particulate matter | 8.10249e-11 | 8.10249e-11 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Photochemical ozone formation, human health | 5.64297e-06 | 5.64297e-06 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Acidification | 5.07267e-06 | 5.07267e-06 | 8.47033e-22 | 匹配 | — |
| m135 | prod-d-neg21c20 | Eutrophication, terrestrial | 2.27422e-05 | 2.27422e-05 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Eutrophication, marine | 2.07669e-06 | 2.07669e-06 | 4.23516e-22 | 匹配 | — |
| m135 | prod-d-neg21c20 | Ozone depletion | 2.96006e-11 | 2.96006e-11 | 6.46235e-27 | 匹配 | — |
| m135 | prod-d-neg21c20 | Ionising radiation, human health | 1.7696e-07 | 1.7696e-07 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m135 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 2.07096e-06 | 2.07096e-06 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Ecotoxicity, freshwater | 2.34118e-07 | 2.34118e-07 | 2.64698e-23 | 匹配 | — |
| m136 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Climate change (total) | 2.86572e-05 | 2.86572e-05 | -3.38813e-21 | 匹配 | — |
| m136 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Human toxicity, non-cancer | 2.64016e-15 | 2.64016e-15 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Climate change - fossil | 2.86572e-05 | 2.86572e-05 | -3.38813e-21 | 匹配 | — |
| m136 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 2.60907e-15 | 2.60907e-15 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 3.10918e-17 | 3.10918e-17 | 6.16298e-33 | 匹配 | — |
| m136 | prod-d-neg21c20 | Resource use, fossils | 0.000371 | 0.000371 | 5.42101e-20 | 匹配 | — |
| m136 | prod-d-neg21c20 | Resource use, minerals and metals | 8.43142e-15 | 8.43142e-15 | 1.57772e-30 | 匹配 | — |
| m136 | prod-d-neg21c20 | Water use (AWARE) | 6.2849e-07 | 6.2849e-07 | -1.05879e-22 | 匹配 | — |
| m136 | prod-d-neg21c20 | Land use | 1.75825e-05 | 1.75825e-05 | -3.38813e-21 | 匹配 | — |
| m136 | prod-d-neg21c20 | Eutrophication, freshwater | 3.26807e-10 | 3.26807e-10 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Particulate matter | 5.92197e-12 | 5.92197e-12 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Photochemical ozone formation, human health | 2.85132e-07 | 2.85132e-07 | -5.29396e-23 | 匹配 | — |
| m136 | prod-d-neg21c20 | Acidification | 2.12189e-07 | 2.12189e-07 | -2.64698e-23 | 匹配 | — |
| m136 | prod-d-neg21c20 | Eutrophication, terrestrial | 1.09529e-06 | 1.09529e-06 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Eutrophication, marine | 1.00016e-07 | 1.00016e-07 | -1.32349e-23 | 匹配 | — |
| m136 | prod-d-neg21c20 | Ozone depletion | 2.54605e-12 | 2.54605e-12 | 0 | 匹配 | — |
| m136 | prod-d-neg21c20 | Ionising radiation, human health | 2.15901e-07 | 2.15901e-07 | -2.64698e-23 | 匹配 | — |
| m136 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 8.52423e-12 | 8.52423e-12 | 1.61559e-27 | 匹配 | — |
| m136 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 2.34109e-07 | 2.34109e-07 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Ecotoxicity, freshwater | 8.78591e-09 | 8.78591e-09 | 1.65436e-24 | 匹配 | — |
| m137 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Climate change (total) | 9.13628e-06 | 9.13628e-06 | -1.69407e-21 | 匹配 | — |
| m137 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Human toxicity, non-cancer | 1.30719e-15 | 1.30719e-15 | 1.97215e-31 | 匹配 | — |
| m137 | prod-d-neg21c20 | Climate change - fossil | 9.13628e-06 | 9.13628e-06 | -1.69407e-21 | 匹配 | — |
| m137 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 1.30719e-15 | 1.30719e-15 | 1.97215e-31 | 匹配 | — |
| m137 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Resource use, fossils | 9.39419e-05 | 9.39419e-05 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Resource use, minerals and metals | 5.77934e-14 | 5.77934e-14 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Water use (AWARE) | 0.000303 | 0.000303 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Land use | 1.84311e-05 | 1.84311e-05 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Eutrophication, freshwater | 8.9038e-10 | 8.9038e-10 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Particulate matter | 2.31798e-13 | 2.31798e-13 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Photochemical ozone formation, human health | 7.86878e-09 | 7.86878e-09 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Acidification | 1.41911e-08 | 1.41911e-08 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Eutrophication, terrestrial | 2.9899e-08 | 2.9899e-08 | -6.61744e-24 | 匹配 | — |
| m137 | prod-d-neg21c20 | Eutrophication, marine | 2.73021e-09 | 2.73021e-09 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Ozone depletion | 3.19203e-14 | 3.19203e-14 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Ionising radiation, human health | 4.82985e-07 | 4.82985e-07 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m137 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 8.78591e-09 | 8.78591e-09 | 1.65436e-24 | 匹配 | — |
| m138 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.27534e-07 | 1.27534e-07 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Climate change (total) | 0.000247 | 0.000247 | 5.42101e-20 | 匹配 | — |
| m138 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Human toxicity, non-cancer | 2.67164e-14 | 2.67164e-14 | -6.31089e-30 | 匹配 | — |
| m138 | prod-d-neg21c20 | Climate change - fossil | 0.000247 | 0.000247 | 5.42101e-20 | 匹配 | — |
| m138 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 4.25369e-15 | 4.25369e-15 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 2.24627e-14 | 2.24627e-14 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Resource use, fossils | 0.000626 | 0.000626 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Resource use, minerals and metals | 4.45672e-13 | 4.45672e-13 | -5.04871e-29 | 匹配 | — |
| m138 | prod-d-neg21c20 | Water use (AWARE) | 4.62067e-06 | 4.62067e-06 | 2.5411e-21 | 匹配 | — |
| m138 | prod-d-neg21c20 | Land use | 0.000309 | 0.000309 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Eutrophication, freshwater | 2.21563e-09 | 2.21563e-09 | 4.1359e-25 | 匹配 | — |
| m138 | prod-d-neg21c20 | Particulate matter | 1.86672e-12 | 1.86672e-12 | 4.03897e-28 | 匹配 | — |
| m138 | prod-d-neg21c20 | Photochemical ozone formation, human health | 2.10017e-07 | 2.10017e-07 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Acidification | 1.69522e-07 | 1.69522e-07 | -2.64698e-23 | 匹配 | — |
| m138 | prod-d-neg21c20 | Eutrophication, terrestrial | 8.36634e-07 | 8.36634e-07 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Eutrophication, marine | 7.63969e-08 | 7.63969e-08 | 1.32349e-23 | 匹配 | — |
| m138 | prod-d-neg21c20 | Ozone depletion | 1.98845e-12 | 1.98845e-12 | 0 | 匹配 | — |
| m138 | prod-d-neg21c20 | Ionising radiation, human health | 1.01874e-05 | 1.01874e-05 | -3.38813e-21 | 匹配 | — |
| m138 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.15847e-09 | 6.15847e-09 | 8.27181e-25 | 匹配 | — |
| m138 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.21375e-07 | 1.21375e-07 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.82803e-05 | 1.82803e-05 | -6.77626e-21 | 匹配 | — |
| m139 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Climate change (total) | 0.007172 | 0.007172 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.98541e-13 | 9.98541e-13 | -2.01948e-28 | 匹配 | — |
| m139 | prod-d-neg21c20 | Climate change - fossil | 0.007172 | 0.007172 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 9.01317e-13 | 9.01317e-13 | -2.01948e-28 | 匹配 | — |
| m139 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 9.72241e-14 | 9.72241e-14 | -1.26218e-29 | 匹配 | — |
| m139 | prod-d-neg21c20 | Resource use, fossils | 0.076343 | 0.076343 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40869e-07 | 7.40869e-07 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Water use (AWARE) | 0.00094 | 0.00094 | -2.1684e-19 | 匹配 | — |
| m139 | prod-d-neg21c20 | Land use | 0.022917 | 0.022917 | 3.46945e-18 | 匹配 | — |
| m139 | prod-d-neg21c20 | Eutrophication, freshwater | 6.3218e-07 | 6.3218e-07 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Particulate matter | 3.1225e-10 | 3.1225e-10 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.39434e-05 | 1.39434e-05 | 1.69407e-21 | 匹配 | — |
| m139 | prod-d-neg21c20 | Acidification | 1.88893e-05 | 1.88893e-05 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.37948e-05 | 5.37948e-05 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Eutrophication, marine | 4.93054e-06 | 4.93054e-06 | 8.47033e-22 | 匹配 | — |
| m139 | prod-d-neg21c20 | Ozone depletion | 1.83573e-10 | 1.83573e-10 | -2.58494e-26 | 匹配 | — |
| m139 | prod-d-neg21c20 | Ionising radiation, human health | 0.000237 | 0.000237 | 5.42101e-20 | 匹配 | — |
| m139 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.68695e-06 | 6.68695e-06 | 0 | 匹配 | — |
| m139 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.15934e-05 | 1.15934e-05 | -1.69407e-21 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.026931 | 0.026931 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Climate change (total) | 1.10019 | 1.10019 | -2.22045e-16 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.38344e-10 | 3.38344e-10 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.10019 | 1.10019 | -2.22045e-16 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.38344e-10 | 3.38344e-10 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Resource use, fossils | 45.721682 | 45.721682 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.14258e-09 | 2.14258e-09 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.092786 | 0.092786 | 1.38778e-17 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Land use | 2.309415 | 2.309415 | 4.44089e-16 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 6.69826e-05 | 6.69826e-05 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Particulate matter | 1.83444e-08 | 1.83444e-08 | -3.30872e-24 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.004233 | 0.004233 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Acidification | 0.002357 | 0.002357 | -4.33681e-19 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.004707 | 0.004707 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00043 | 0.00043 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Ozone depletion | 2.7066e-07 | 2.7066e-07 | 1.58819e-22 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.027458 | 0.027458 | 6.93889e-18 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000103 | 0.000103 | 0 | 匹配 | — |
| m14 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.026827 | 0.026827 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.82265e-05 | 1.82265e-05 | -3.38813e-21 | 匹配 | — |
| m140 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Climate change (total) | 0.007119 | 0.007119 | -8.67362e-19 | 匹配 | — |
| m140 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.90523e-13 | 9.90523e-13 | -4.03897e-28 | 匹配 | — |
| m140 | prod-d-neg21c20 | Climate change - fossil | 0.007119 | 0.007119 | -8.67362e-19 | 匹配 | — |
| m140 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 8.93299e-13 | 8.93299e-13 | -3.02923e-28 | 匹配 | — |
| m140 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 9.72241e-14 | 9.72241e-14 | -1.26218e-29 | 匹配 | — |
| m140 | prod-d-neg21c20 | Resource use, fossils | 0.075776 | 0.075776 | 1.38778e-17 | 匹配 | — |
| m140 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40872e-07 | 7.40872e-07 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Water use (AWARE) | 0.000936 | 0.000936 | -1.0842e-19 | 匹配 | — |
| m140 | prod-d-neg21c20 | Land use | 0.023086 | 0.023086 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Eutrophication, freshwater | 6.27806e-07 | 6.27806e-07 | 1.05879e-22 | 匹配 | — |
| m140 | prod-d-neg21c20 | Particulate matter | 3.10861e-10 | 3.10861e-10 | -5.16988e-26 | 匹配 | — |
| m140 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.3895e-05 | 1.3895e-05 | 1.69407e-21 | 匹配 | — |
| m140 | prod-d-neg21c20 | Acidification | 1.88035e-05 | 1.88035e-05 | -3.38813e-21 | 匹配 | — |
| m140 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.36106e-05 | 5.36106e-05 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Eutrophication, marine | 4.91372e-06 | 4.91372e-06 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Ozone depletion | 1.83183e-10 | 1.83183e-10 | -2.58494e-26 | 匹配 | — |
| m140 | prod-d-neg21c20 | Ionising radiation, human health | 0.000234 | 0.000234 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.68695e-06 | 6.68695e-06 | 0 | 匹配 | — |
| m140 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.15396e-05 | 1.15396e-05 | -3.38813e-21 | 匹配 | — |
| m141 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.80772e-05 | 1.80772e-05 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Climate change (total) | 0.006966 | 0.006966 | -8.67362e-19 | 匹配 | — |
| m141 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.68074e-13 | 9.68074e-13 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Climate change - fossil | 0.006966 | 0.006966 | -8.67362e-19 | 匹配 | — |
| m141 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 8.7085e-13 | 8.7085e-13 | -2.01948e-28 | 匹配 | — |
| m141 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 9.72241e-14 | 9.72241e-14 | -1.26218e-29 | 匹配 | — |
| m141 | prod-d-neg21c20 | Resource use, fossils | 0.074116 | 0.074116 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40875e-07 | 7.40875e-07 | 1.05879e-22 | 匹配 | — |
| m141 | prod-d-neg21c20 | Water use (AWARE) | 0.000931 | 0.000931 | 2.1684e-19 | 匹配 | — |
| m141 | prod-d-neg21c20 | Land use | 0.023472 | 0.023472 | 3.46945e-18 | 匹配 | — |
| m141 | prod-d-neg21c20 | Eutrophication, freshwater | 6.14318e-07 | 6.14318e-07 | 1.05879e-22 | 匹配 | — |
| m141 | prod-d-neg21c20 | Particulate matter | 3.07e-10 | 3.07e-10 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.37597e-05 | 1.37597e-05 | 1.69407e-21 | 匹配 | — |
| m141 | prod-d-neg21c20 | Acidification | 1.85643e-05 | 1.85643e-05 | 3.38813e-21 | 匹配 | — |
| m141 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.30941e-05 | 5.30941e-05 | 1.35525e-20 | 匹配 | — |
| m141 | prod-d-neg21c20 | Eutrophication, marine | 4.86655e-06 | 4.86655e-06 | 1.69407e-21 | 匹配 | — |
| m141 | prod-d-neg21c20 | Ozone depletion | 1.81918e-10 | 1.81918e-10 | -5.16988e-26 | 匹配 | — |
| m141 | prod-d-neg21c20 | Ionising radiation, human health | 0.000223 | 0.000223 | -2.71051e-20 | 匹配 | — |
| m141 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.68695e-06 | 6.68695e-06 | 0 | 匹配 | — |
| m141 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.13903e-05 | 1.13903e-05 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.86421e-05 | 1.86421e-05 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Climate change (total) | 0.007554 | 0.007554 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Human toxicity, non-cancer | 1.05252e-12 | 1.05252e-12 | -4.03897e-28 | 匹配 | — |
| m142 | prod-d-neg21c20 | Climate change - fossil | 0.007554 | 0.007554 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 9.55296e-13 | 9.55296e-13 | -4.03897e-28 | 匹配 | — |
| m142 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 9.72241e-14 | 9.72241e-14 | -1.26218e-29 | 匹配 | — |
| m142 | prod-d-neg21c20 | Resource use, fossils | 0.080593 | 0.080593 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40871e-07 | 7.40871e-07 | -1.05879e-22 | 匹配 | — |
| m142 | prod-d-neg21c20 | Water use (AWARE) | 0.000975 | 0.000975 | 5.42101e-19 | 匹配 | — |
| m142 | prod-d-neg21c20 | Land use | 0.023444 | 0.023444 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Eutrophication, freshwater | 6.66062e-07 | 6.66062e-07 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Particulate matter | 3.21156e-10 | 3.21156e-10 | -5.16988e-26 | 匹配 | — |
| m142 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.42748e-05 | 1.42748e-05 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Acidification | 1.94537e-05 | 1.94537e-05 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.5065e-05 | 5.5065e-05 | 6.77626e-21 | 匹配 | — |
| m142 | prod-d-neg21c20 | Eutrophication, marine | 5.04652e-06 | 5.04652e-06 | 8.47033e-22 | 匹配 | — |
| m142 | prod-d-neg21c20 | Ozone depletion | 1.88895e-10 | 1.88895e-10 | -5.16988e-26 | 匹配 | — |
| m142 | prod-d-neg21c20 | Ionising radiation, human health | 0.000261 | 0.000261 | 5.42101e-20 | 匹配 | — |
| m142 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.68695e-06 | 6.68695e-06 | 0 | 匹配 | — |
| m142 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.19551e-05 | 1.19551e-05 | -1.69407e-21 | 匹配 | — |
| m143 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.78826e-05 | 1.78826e-05 | -3.38813e-21 | 匹配 | — |
| m143 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Climate change (total) | 0.007065 | 0.007065 | -8.67362e-19 | 匹配 | — |
| m143 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.85316e-13 | 9.85316e-13 | -2.01948e-28 | 匹配 | — |
| m143 | prod-d-neg21c20 | Climate change - fossil | 0.007065 | 0.007065 | -8.67362e-19 | 匹配 | — |
| m143 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 8.88091e-13 | 8.88091e-13 | -1.00974e-28 | 匹配 | — |
| m143 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 9.72245e-14 | 9.72245e-14 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Resource use, fossils | 0.075061 | 0.075061 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Resource use, minerals and metals | 2.69192e-08 | 2.69192e-08 | 3.30872e-24 | 匹配 | — |
| m143 | prod-d-neg21c20 | Water use (AWARE) | 0.000913 | 0.000913 | 6.50521e-19 | 匹配 | — |
| m143 | prod-d-neg21c20 | Land use | 0.022494 | 0.022494 | 3.46945e-18 | 匹配 | — |
| m143 | prod-d-neg21c20 | Eutrophication, freshwater | 6.18689e-07 | 6.18689e-07 | -1.05879e-22 | 匹配 | — |
| m143 | prod-d-neg21c20 | Particulate matter | 3.06755e-10 | 3.06755e-10 | 5.16988e-26 | 匹配 | — |
| m143 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.35642e-05 | 1.35642e-05 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Acidification | 1.85211e-05 | 1.85211e-05 | -3.38813e-21 | 匹配 | — |
| m143 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.23853e-05 | 5.23853e-05 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Eutrophication, marine | 4.8018e-06 | 4.8018e-06 | 0 | 匹配 | — |
| m143 | prod-d-neg21c20 | Ozone depletion | 1.78438e-10 | 1.78438e-10 | -2.58494e-26 | 匹配 | — |
| m143 | prod-d-neg21c20 | Ionising radiation, human health | 0.000235 | 0.000235 | 2.71051e-20 | 匹配 | — |
| m143 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.69087e-06 | 6.69087e-06 | 8.47033e-22 | 匹配 | — |
| m143 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.11917e-05 | 1.11917e-05 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.82818e-05 | 1.82818e-05 | -3.38813e-21 | 匹配 | — |
| m144 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Climate change (total) | 0.007176 | 0.007176 | -1.73472e-18 | 匹配 | — |
| m144 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.98814e-13 | 9.98814e-13 | -4.03897e-28 | 匹配 | — |
| m144 | prod-d-neg21c20 | Climate change - fossil | 0.007176 | 0.007176 | -1.73472e-18 | 匹配 | — |
| m144 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 9.0159e-13 | 9.0159e-13 | -2.01948e-28 | 匹配 | — |
| m144 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 9.72241e-14 | 9.72241e-14 | -1.26218e-29 | 匹配 | — |
| m144 | prod-d-neg21c20 | Resource use, fossils | 0.076494 | 0.076494 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40869e-07 | 7.40869e-07 | -1.05879e-22 | 匹配 | — |
| m144 | prod-d-neg21c20 | Water use (AWARE) | 0.000939 | 0.000939 | 7.58942e-19 | 匹配 | — |
| m144 | prod-d-neg21c20 | Land use | 0.022872 | 0.022872 | -3.46945e-18 | 匹配 | — |
| m144 | prod-d-neg21c20 | Eutrophication, freshwater | 6.31107e-07 | 6.31107e-07 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Particulate matter | 3.11997e-10 | 3.11997e-10 | -5.16988e-26 | 匹配 | — |
| m144 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.3946e-05 | 1.3946e-05 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Acidification | 1.88812e-05 | 1.88812e-05 | -6.77626e-21 | 匹配 | — |
| m144 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.38086e-05 | 5.38086e-05 | -6.77626e-21 | 匹配 | — |
| m144 | prod-d-neg21c20 | Eutrophication, marine | 4.9318e-06 | 4.9318e-06 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Ozone depletion | 1.85355e-10 | 1.85355e-10 | -2.58494e-26 | 匹配 | — |
| m144 | prod-d-neg21c20 | Ionising radiation, human health | 0.000237 | 0.000237 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.68695e-06 | 6.68695e-06 | 0 | 匹配 | — |
| m144 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.15949e-05 | 1.15949e-05 | -1.69407e-21 | 匹配 | — |
| m145 | prod-d-neg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Ecotoxicity, freshwater | 1.82926e-05 | 1.82926e-05 | -3.38813e-21 | 匹配 | — |
| m145 | prod-d-neg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Climate change (total) | 0.006953 | 0.006953 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Human toxicity, non-cancer | 9.75059e-13 | 9.75059e-13 | -4.03897e-28 | 匹配 | — |
| m145 | prod-d-neg21c20 | Climate change - fossil | 0.006953 | 0.006953 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Human toxicity, non-cancer - organics | 9.00298e-13 | 9.00298e-13 | -1.00974e-28 | 匹配 | — |
| m145 | prod-d-neg21c20 | Human toxicity, non-cancer - inorganics | 7.47614e-14 | 7.47614e-14 | -1.26218e-29 | 匹配 | — |
| m145 | prod-d-neg21c20 | Resource use, fossils | 0.076069 | 0.076069 | 0 | 匹配 | — |
| m145 | prod-d-neg21c20 | Resource use, minerals and metals | 7.40869e-07 | 7.40869e-07 | -1.05879e-22 | 匹配 | — |
| m145 | prod-d-neg21c20 | Water use (AWARE) | 0.000937 | 0.000937 | 1.0842e-18 | 匹配 | — |
| m145 | prod-d-neg21c20 | Land use | 0.023357 | 0.023357 | 6.93889e-18 | 匹配 | — |
| m145 | prod-d-neg21c20 | Eutrophication, freshwater | 6.3199e-07 | 6.3199e-07 | 1.05879e-22 | 匹配 | — |
| m145 | prod-d-neg21c20 | Particulate matter | 3.11864e-10 | 3.11864e-10 | -5.16988e-26 | 匹配 | — |
| m145 | prod-d-neg21c20 | Photochemical ozone formation, human health | 1.38434e-05 | 1.38434e-05 | 1.69407e-21 | 匹配 | — |
| m145 | prod-d-neg21c20 | Acidification | 1.88091e-05 | 1.88091e-05 | 3.38813e-21 | 匹配 | — |
| m145 | prod-d-neg21c20 | Eutrophication, terrestrial | 5.33581e-05 | 5.33581e-05 | 1.35525e-20 | 匹配 | — |
| m145 | prod-d-neg21c20 | Eutrophication, marine | 4.89066e-06 | 4.89066e-06 | 1.69407e-21 | 匹配 | — |
| m145 | prod-d-neg21c20 | Ozone depletion | 1.83082e-10 | 1.83082e-10 | 2.58494e-26 | 匹配 | — |
| m145 | prod-d-neg21c20 | Ionising radiation, human health | 0.000229 | 0.000229 | 8.13152e-20 | 匹配 | — |
| m145 | prod-d-neg21c20 | Ecotoxicity, freshwater - inorganics | 6.6808e-06 | 6.6808e-06 | 8.47033e-22 | 匹配 | — |
| m145 | prod-d-neg21c20 | Ecotoxicity, freshwater - organics | 1.16118e-05 | 1.16118e-05 | -3.38813e-21 | 匹配 | — |
| m146 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.31164e-05 | 1.31164e-05 | 1.69407e-21 | 匹配 | — |
| m146 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Climate change (total) | 0.007161 | 0.007161 | -8.67362e-19 | 匹配 | — |
| m146 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.0015e-12 | 1.0015e-12 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Climate change - fossil | 0.007161 | 0.007161 | -8.67362e-19 | 匹配 | — |
| m146 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 9.50485e-13 | 9.50485e-13 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 5.10162e-14 | 5.10162e-14 | 6.31089e-30 | 匹配 | — |
| m146 | prod-e-deg21c20 | Resource use, fossils | 0.077146 | 0.077146 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Resource use, minerals and metals | 2.47662e-07 | 2.47662e-07 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Water use (AWARE) | 0.000687 | 0.000687 | 5.42101e-19 | 匹配 | — |
| m146 | prod-e-deg21c20 | Land use | 0.025807 | 0.025807 | 3.46945e-18 | 匹配 | — |
| m146 | prod-e-deg21c20 | Eutrophication, freshwater | 6.92739e-07 | 6.92739e-07 | 1.05879e-22 | 匹配 | — |
| m146 | prod-e-deg21c20 | Particulate matter | 2.41355e-10 | 2.41355e-10 | -5.16988e-26 | 匹配 | — |
| m146 | prod-e-deg21c20 | Photochemical ozone formation, human health | 8.31532e-06 | 8.31532e-06 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Acidification | 1.47263e-05 | 1.47263e-05 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Eutrophication, terrestrial | 3.09838e-05 | 3.09838e-05 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Eutrophication, marine | 2.84528e-06 | 2.84528e-06 | -4.23516e-22 | 匹配 | — |
| m146 | prod-e-deg21c20 | Ozone depletion | 1.55399e-10 | 1.55399e-10 | 0 | 匹配 | — |
| m146 | prod-e-deg21c20 | Ionising radiation, human health | 0.000237 | 0.000237 | 2.71051e-20 | 匹配 | — |
| m146 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 3.89278e-06 | 3.89278e-06 | -8.47033e-22 | 匹配 | — |
| m146 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 9.22361e-06 | 9.22361e-06 | -1.69407e-21 | 匹配 | — |
| m147 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Ecotoxicity, freshwater | 2.31614e-06 | 2.31614e-06 | -4.23516e-22 | 匹配 | — |
| m147 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Climate change (total) | 0.000398 | 0.000398 | -5.42101e-20 | 匹配 | — |
| m147 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Human toxicity, non-cancer | 2.75589e-14 | 2.75589e-14 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Climate change - fossil | 0.000398 | 0.000398 | -5.42101e-20 | 匹配 | — |
| m147 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 2.75589e-14 | 2.75589e-14 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Resource use, fossils | 0.005008 | 0.005008 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Resource use, minerals and metals | 6.47097e-14 | 6.47097e-14 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Water use (AWARE) | 6.25879e-06 | 6.25879e-06 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Land use | 0.000261 | 0.000261 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Eutrophication, freshwater | 3.81932e-09 | 3.81932e-09 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Particulate matter | 9.06174e-11 | 9.06174e-11 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Photochemical ozone formation, human health | 6.31104e-06 | 6.31104e-06 | -8.47033e-22 | 匹配 | — |
| m147 | prod-e-deg21c20 | Acidification | 5.67321e-06 | 5.67321e-06 | 8.47033e-22 | 匹配 | — |
| m147 | prod-e-deg21c20 | Eutrophication, terrestrial | 2.54346e-05 | 2.54346e-05 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Eutrophication, marine | 2.32255e-06 | 2.32255e-06 | 4.23516e-22 | 匹配 | — |
| m147 | prod-e-deg21c20 | Ozone depletion | 3.3105e-11 | 3.3105e-11 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Ionising radiation, human health | 1.9791e-07 | 1.9791e-07 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m147 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 2.31614e-06 | 2.31614e-06 | -4.23516e-22 | 匹配 | — |
| m148 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Ecotoxicity, freshwater | 2.38391e-07 | 2.38391e-07 | -2.64698e-23 | 匹配 | — |
| m148 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Climate change (total) | 2.92097e-05 | 2.92097e-05 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Human toxicity, non-cancer | 2.69149e-15 | 2.69149e-15 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Climate change - fossil | 2.92097e-05 | 2.92097e-05 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 2.65671e-15 | 2.65671e-15 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 3.47727e-17 | 3.47727e-17 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Resource use, fossils | 0.000378 | 0.000378 | -5.42101e-20 | 匹配 | — |
| m148 | prod-e-deg21c20 | Resource use, minerals and metals | 8.58275e-15 | 8.58275e-15 | -1.57772e-30 | 匹配 | — |
| m148 | prod-e-deg21c20 | Water use (AWARE) | 6.39941e-07 | 6.39941e-07 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Land use | 1.7921e-05 | 1.7921e-05 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Eutrophication, freshwater | 3.32791e-10 | 3.32791e-10 | 5.16988e-26 | 匹配 | — |
| m148 | prod-e-deg21c20 | Particulate matter | 6.02617e-12 | 6.02617e-12 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Photochemical ozone formation, human health | 2.90238e-07 | 2.90238e-07 | 5.29396e-23 | 匹配 | — |
| m148 | prod-e-deg21c20 | Acidification | 2.15982e-07 | 2.15982e-07 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Eutrophication, terrestrial | 1.11487e-06 | 1.11487e-06 | 0 | 匹配 | — |
| m148 | prod-e-deg21c20 | Eutrophication, marine | 1.01804e-07 | 1.01804e-07 | 1.32349e-23 | 匹配 | — |
| m148 | prod-e-deg21c20 | Ozone depletion | 2.59251e-12 | 2.59251e-12 | -4.03897e-28 | 匹配 | — |
| m148 | prod-e-deg21c20 | Ionising radiation, human health | 2.19697e-07 | 2.19697e-07 | -2.64698e-23 | 匹配 | — |
| m148 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 9.53341e-12 | 9.53341e-12 | 1.61559e-27 | 匹配 | — |
| m148 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 2.38382e-07 | 2.38382e-07 | -2.64698e-23 | 匹配 | — |
| m149 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Ecotoxicity, freshwater | 9.82606e-09 | 9.82606e-09 | -1.65436e-24 | 匹配 | — |
| m149 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Climate change (total) | 1.02179e-05 | 1.02179e-05 | -1.69407e-21 | 匹配 | — |
| m149 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.46194e-15 | 1.46194e-15 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Climate change - fossil | 1.02179e-05 | 1.02179e-05 | -1.69407e-21 | 匹配 | — |
| m149 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 1.46194e-15 | 1.46194e-15 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Resource use, fossils | 0.000105 | 0.000105 | -1.35525e-20 | 匹配 | — |
| m149 | prod-e-deg21c20 | Resource use, minerals and metals | 6.46355e-14 | 6.46355e-14 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Water use (AWARE) | 0.000339 | 0.000339 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Land use | 2.06131e-05 | 2.06131e-05 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Eutrophication, freshwater | 9.95791e-10 | 9.95791e-10 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Particulate matter | 2.5924e-13 | 2.5924e-13 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Photochemical ozone formation, human health | 8.80036e-09 | 8.80036e-09 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Acidification | 1.58712e-08 | 1.58712e-08 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Eutrophication, terrestrial | 3.34387e-08 | 3.34387e-08 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Eutrophication, marine | 3.05344e-09 | 3.05344e-09 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Ozone depletion | 3.56993e-14 | 3.56993e-14 | -6.31089e-30 | 匹配 | — |
| m149 | prod-e-deg21c20 | Ionising radiation, human health | 5.40165e-07 | 5.40165e-07 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m149 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 9.82606e-09 | 9.82606e-09 | -1.65436e-24 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000563 | 0.000563 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Climate change (total) | 0.777011 | 0.777011 | 1.11022e-16 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 8.4738e-11 | 8.4738e-11 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.777011 | 0.777011 | 1.11022e-16 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 8.4738e-11 | 8.4738e-11 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Resource use, fossils | 9.708195 | 9.708195 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.54921e-09 | 1.54921e-09 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.045885 | 0.045885 | 2.08167e-17 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Land use | 2.88292 | 2.88292 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.59788e-05 | 2.59788e-05 | 3.38813e-21 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Particulate matter | 6.95414e-08 | 6.95414e-08 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002252 | 0.002252 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Acidification | 0.003383 | 0.003383 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.009038 | 0.009038 | -1.73472e-18 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000825 | 0.000825 | -1.0842e-19 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Ozone depletion | 5.08697e-08 | 5.08697e-08 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.013405 | 0.013405 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m15 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000563 | 0.000563 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.42508e-07 | 1.42508e-07 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Climate change (total) | 0.000274 | 0.000274 | 5.42101e-20 | 匹配 | — |
| m150 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Human toxicity, non-cancer | 2.95664e-14 | 2.95664e-14 | -6.31089e-30 | 匹配 | — |
| m150 | prod-e-deg21c20 | Climate change - fossil | 0.000274 | 0.000274 | 5.42101e-20 | 匹配 | — |
| m150 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 4.75068e-15 | 4.75068e-15 | 1.57772e-30 | 匹配 | — |
| m150 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 2.48157e-14 | 2.48157e-14 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Resource use, fossils | 0.0007 | 0.0007 | 2.1684e-19 | 匹配 | — |
| m150 | prod-e-deg21c20 | Resource use, minerals and metals | 4.9819e-13 | 4.9819e-13 | 2.01948e-28 | 匹配 | — |
| m150 | prod-e-deg21c20 | Water use (AWARE) | 5.16353e-06 | 5.16353e-06 | 8.47033e-22 | 匹配 | — |
| m150 | prod-e-deg21c20 | Land use | 0.000345 | 0.000345 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Eutrophication, freshwater | 2.47403e-09 | 2.47403e-09 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Particulate matter | 2.08315e-12 | 2.08315e-12 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Photochemical ozone formation, human health | 2.33389e-07 | 2.33389e-07 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Acidification | 1.88433e-07 | 1.88433e-07 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Eutrophication, terrestrial | 9.29345e-07 | 9.29345e-07 | -1.05879e-22 | 匹配 | — |
| m150 | prod-e-deg21c20 | Eutrophication, marine | 8.48627e-08 | 8.48627e-08 | 0 | 匹配 | — |
| m150 | prod-e-deg21c20 | Ozone depletion | 2.22365e-12 | 2.22365e-12 | 8.07794e-28 | 匹配 | — |
| m150 | prod-e-deg21c20 | Ionising radiation, human health | 1.13914e-05 | 1.13914e-05 | 5.0822e-21 | 匹配 | — |
| m150 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 6.80356e-09 | 6.80356e-09 | 8.27181e-25 | 匹配 | — |
| m150 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 1.35705e-07 | 1.35705e-07 | 2.64698e-23 | 匹配 | — |
| m151 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.58233e-05 | 1.58233e-05 | -3.38813e-21 | 匹配 | — |
| m151 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Climate change (total) | 0.007872 | 0.007872 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.06278e-12 | 1.06278e-12 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Climate change - fossil | 0.007872 | 0.007872 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 9.86913e-13 | 9.86913e-13 | 2.01948e-28 | 匹配 | — |
| m151 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 7.58666e-14 | 7.58666e-14 | -1.26218e-29 | 匹配 | — |
| m151 | prod-e-deg21c20 | Resource use, fossils | 0.083337 | 0.083337 | -2.77556e-17 | 匹配 | — |
| m151 | prod-e-deg21c20 | Resource use, minerals and metals | 2.47662e-07 | 2.47662e-07 | -5.29396e-23 | 匹配 | — |
| m151 | prod-e-deg21c20 | Water use (AWARE) | 0.001038 | 0.001038 | 6.50521e-19 | 匹配 | — |
| m151 | prod-e-deg21c20 | Land use | 0.026451 | 0.026451 | -6.93889e-18 | 匹配 | — |
| m151 | prod-e-deg21c20 | Eutrophication, freshwater | 7.0036e-07 | 7.0036e-07 | 1.05879e-22 | 匹配 | — |
| m151 | prod-e-deg21c20 | Particulate matter | 3.40341e-10 | 3.40341e-10 | -1.03398e-25 | 匹配 | — |
| m151 | prod-e-deg21c20 | Photochemical ozone formation, human health | 1.51588e-05 | 1.51588e-05 | -5.0822e-21 | 匹配 | — |
| m151 | prod-e-deg21c20 | Acidification | 2.08198e-05 | 2.08198e-05 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Eutrophication, terrestrial | 5.84961e-05 | 5.84961e-05 | -2.03288e-20 | 匹配 | — |
| m151 | prod-e-deg21c20 | Eutrophication, marine | 5.35755e-06 | 5.35755e-06 | -1.69407e-21 | 匹配 | — |
| m151 | prod-e-deg21c20 | Ozone depletion | 1.93356e-10 | 1.93356e-10 | -7.75482e-26 | 匹配 | — |
| m151 | prod-e-deg21c20 | Ionising radiation, human health | 0.000249 | 0.000249 | 0 | 匹配 | — |
| m151 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 3.8996e-06 | 3.8996e-06 | -8.47033e-22 | 匹配 | — |
| m151 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 1.19237e-05 | 1.19237e-05 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.57685e-05 | 1.57685e-05 | -3.38813e-21 | 匹配 | — |
| m152 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Climate change (total) | 0.007818 | 0.007818 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.05462e-12 | 1.05462e-12 | -2.01948e-28 | 匹配 | — |
| m152 | prod-e-deg21c20 | Climate change - fossil | 0.007818 | 0.007818 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 9.78755e-13 | 9.78755e-13 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 7.58666e-14 | 7.58666e-14 | -1.26218e-29 | 匹配 | — |
| m152 | prod-e-deg21c20 | Resource use, fossils | 0.08276 | 0.08276 | -1.38778e-17 | 匹配 | — |
| m152 | prod-e-deg21c20 | Resource use, minerals and metals | 2.47665e-07 | 2.47665e-07 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Water use (AWARE) | 0.001034 | 0.001034 | 1.73472e-18 | 匹配 | — |
| m152 | prod-e-deg21c20 | Land use | 0.026623 | 0.026623 | -6.93889e-18 | 匹配 | — |
| m152 | prod-e-deg21c20 | Eutrophication, freshwater | 6.9591e-07 | 6.9591e-07 | 1.05879e-22 | 匹配 | — |
| m152 | prod-e-deg21c20 | Particulate matter | 3.38927e-10 | 3.38927e-10 | -1.03398e-25 | 匹配 | — |
| m152 | prod-e-deg21c20 | Photochemical ozone formation, human health | 1.51096e-05 | 1.51096e-05 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Acidification | 2.07324e-05 | 2.07324e-05 | 6.77626e-21 | 匹配 | — |
| m152 | prod-e-deg21c20 | Eutrophication, terrestrial | 5.83087e-05 | 5.83087e-05 | -6.77626e-21 | 匹配 | — |
| m152 | prod-e-deg21c20 | Eutrophication, marine | 5.34044e-06 | 5.34044e-06 | 0 | 匹配 | — |
| m152 | prod-e-deg21c20 | Ozone depletion | 1.92959e-10 | 1.92959e-10 | -5.16988e-26 | 匹配 | — |
| m152 | prod-e-deg21c20 | Ionising radiation, human health | 0.000246 | 0.000246 | -5.42101e-20 | 匹配 | — |
| m152 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 3.8996e-06 | 3.8996e-06 | -8.47033e-22 | 匹配 | — |
| m152 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 1.18689e-05 | 1.18689e-05 | -3.38813e-21 | 匹配 | — |
| m153 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.58894e-05 | 1.58894e-05 | -3.38813e-21 | 匹配 | — |
| m153 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Climate change (total) | 0.007898 | 0.007898 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.06711e-12 | 1.06711e-12 | 2.01948e-28 | 匹配 | — |
| m153 | prod-e-deg21c20 | Climate change - fossil | 0.007898 | 0.007898 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 9.9046e-13 | 9.9046e-13 | 4.03897e-28 | 匹配 | — |
| m153 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 7.66493e-14 | 7.66493e-14 | -1.26218e-29 | 匹配 | — |
| m153 | prod-e-deg21c20 | Resource use, fossils | 0.083589 | 0.083589 | -1.38778e-17 | 匹配 | — |
| m153 | prod-e-deg21c20 | Resource use, minerals and metals | 2.47662e-07 | 2.47662e-07 | 5.29396e-23 | 匹配 | — |
| m153 | prod-e-deg21c20 | Water use (AWARE) | 0.00104 | 0.00104 | -2.1684e-19 | 匹配 | — |
| m153 | prod-e-deg21c20 | Land use | 0.026519 | 0.026519 | -6.93889e-18 | 匹配 | — |
| m153 | prod-e-deg21c20 | Eutrophication, freshwater | 7.04091e-07 | 7.04091e-07 | 2.11758e-22 | 匹配 | — |
| m153 | prod-e-deg21c20 | Particulate matter | 3.4116e-10 | 3.4116e-10 | -1.55096e-25 | 匹配 | — |
| m153 | prod-e-deg21c20 | Photochemical ozone formation, human health | 1.51925e-05 | 1.51925e-05 | -3.38813e-21 | 匹配 | — |
| m153 | prod-e-deg21c20 | Acidification | 2.08865e-05 | 2.08865e-05 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Eutrophication, terrestrial | 5.86021e-05 | 5.86021e-05 | -2.03288e-20 | 匹配 | — |
| m153 | prod-e-deg21c20 | Eutrophication, marine | 5.36723e-06 | 5.36723e-06 | -1.69407e-21 | 匹配 | — |
| m153 | prod-e-deg21c20 | Ozone depletion | 1.93635e-10 | 1.93635e-10 | -7.75482e-26 | 匹配 | — |
| m153 | prod-e-deg21c20 | Ionising radiation, human health | 0.00025 | 0.00025 | 0 | 匹配 | — |
| m153 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 3.89981e-06 | 3.89981e-06 | -8.47033e-22 | 匹配 | — |
| m153 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 1.19896e-05 | 1.19896e-05 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.5825e-05 | 1.5825e-05 | -3.38813e-21 | 匹配 | — |
| m154 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Climate change (total) | 0.007876 | 0.007876 | -1.73472e-18 | 匹配 | — |
| m154 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.06308e-12 | 1.06308e-12 | -4.03897e-28 | 匹配 | — |
| m154 | prod-e-deg21c20 | Climate change - fossil | 0.007876 | 0.007876 | -1.73472e-18 | 匹配 | — |
| m154 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 9.87218e-13 | 9.87218e-13 | -2.01948e-28 | 匹配 | — |
| m154 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 7.58666e-14 | 7.58666e-14 | -1.26218e-29 | 匹配 | — |
| m154 | prod-e-deg21c20 | Resource use, fossils | 0.083505 | 0.083505 | -1.38778e-17 | 匹配 | — |
| m154 | prod-e-deg21c20 | Resource use, minerals and metals | 2.47662e-07 | 2.47662e-07 | -5.29396e-23 | 匹配 | — |
| m154 | prod-e-deg21c20 | Water use (AWARE) | 0.001038 | 0.001038 | -4.33681e-19 | 匹配 | — |
| m154 | prod-e-deg21c20 | Land use | 0.026401 | 0.026401 | -6.93889e-18 | 匹配 | — |
| m154 | prod-e-deg21c20 | Eutrophication, freshwater | 6.99162e-07 | 6.99162e-07 | 1.05879e-22 | 匹配 | — |
| m154 | prod-e-deg21c20 | Particulate matter | 3.40058e-10 | 3.40058e-10 | -1.55096e-25 | 匹配 | — |
| m154 | prod-e-deg21c20 | Photochemical ozone formation, human health | 1.51617e-05 | 1.51617e-05 | -3.38813e-21 | 匹配 | — |
| m154 | prod-e-deg21c20 | Acidification | 2.08106e-05 | 2.08106e-05 | -3.38813e-21 | 匹配 | — |
| m154 | prod-e-deg21c20 | Eutrophication, terrestrial | 5.85114e-05 | 5.85114e-05 | -2.03288e-20 | 匹配 | — |
| m154 | prod-e-deg21c20 | Eutrophication, marine | 5.35895e-06 | 5.35895e-06 | -2.5411e-21 | 匹配 | — |
| m154 | prod-e-deg21c20 | Ozone depletion | 1.95345e-10 | 1.95345e-10 | -7.75482e-26 | 匹配 | — |
| m154 | prod-e-deg21c20 | Ionising radiation, human health | 0.000249 | 0.000249 | 0 | 匹配 | — |
| m154 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 3.8996e-06 | 3.8996e-06 | -8.47033e-22 | 匹配 | — |
| m154 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 1.19254e-05 | 1.19254e-05 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Ecotoxicity, freshwater | 1.58372e-05 | 1.58372e-05 | -3.38813e-21 | 匹配 | — |
| m155 | prod-e-deg21c20 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Climate change (total) | 0.00763 | 0.00763 | -8.67362e-19 | 匹配 | — |
| m155 | prod-e-deg21c20 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Human toxicity, non-cancer | 1.03683e-12 | 1.03683e-12 | -2.01948e-28 | 匹配 | — |
| m155 | prod-e-deg21c20 | Climate change - fossil | 0.00763 | 0.00763 | -8.67362e-19 | 匹配 | — |
| m155 | prod-e-deg21c20 | Human toxicity, non-cancer - organics | 9.8578e-13 | 9.8578e-13 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Human toxicity, non-cancer - inorganics | 5.10509e-14 | 5.10509e-14 | -6.31089e-30 | 匹配 | — |
| m155 | prod-e-deg21c20 | Resource use, fossils | 0.083031 | 0.083031 | -1.38778e-17 | 匹配 | — |
| m155 | prod-e-deg21c20 | Resource use, minerals and metals | 2.47662e-07 | 2.47662e-07 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Water use (AWARE) | 0.001035 | 0.001035 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Land use | 0.026943 | 0.026943 | -3.46945e-18 | 匹配 | — |
| m155 | prod-e-deg21c20 | Eutrophication, freshwater | 7.00151e-07 | 7.00151e-07 | 1.05879e-22 | 匹配 | — |
| m155 | prod-e-deg21c20 | Particulate matter | 3.39914e-10 | 3.39914e-10 | -1.03398e-25 | 匹配 | — |
| m155 | prod-e-deg21c20 | Photochemical ozone formation, human health | 1.50485e-05 | 1.50485e-05 | -1.69407e-21 | 匹配 | — |
| m155 | prod-e-deg21c20 | Acidification | 2.07312e-05 | 2.07312e-05 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Eutrophication, terrestrial | 5.8014e-05 | 5.8014e-05 | -1.35525e-20 | 匹配 | — |
| m155 | prod-e-deg21c20 | Eutrophication, marine | 5.31353e-06 | 5.31353e-06 | -8.47033e-22 | 匹配 | — |
| m155 | prod-e-deg21c20 | Ozone depletion | 1.92807e-10 | 1.92807e-10 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Ionising radiation, human health | 0.00024 | 0.00024 | 0 | 匹配 | — |
| m155 | prod-e-deg21c20 | Ecotoxicity, freshwater - inorganics | 3.89279e-06 | 3.89279e-06 | -8.47033e-22 | 匹配 | — |
| m155 | prod-e-deg21c20 | Ecotoxicity, freshwater - organics | 1.19444e-05 | 1.19444e-05 | -3.38813e-21 | 匹配 | — |
| m156 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.003826 | 0.003826 | 4.33681e-19 | 匹配 | — |
| m156 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Climate change (total) | 2.78324 | 2.78324 | 4.44089e-16 | 匹配 | — |
| m156 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Human toxicity, non-cancer | 3.68524e-10 | 3.68524e-10 | -5.16988e-26 | 匹配 | — |
| m156 | prod-f-fixorigin | Climate change - fossil | 2.78324 | 2.78324 | 4.44089e-16 | 匹配 | — |
| m156 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 3.67811e-10 | 3.67811e-10 | -5.16988e-26 | 匹配 | — |
| m156 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.12507e-13 | 7.12507e-13 | -1.00974e-28 | 匹配 | — |
| m156 | prod-f-fixorigin | Resource use, fossils | 26.665509 | 26.665509 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Resource use, minerals and metals | 2.84576e-05 | 2.84576e-05 | 6.77626e-21 | 匹配 | — |
| m156 | prod-f-fixorigin | Water use (AWARE) | 0.148268 | 0.148268 | -1.11022e-16 | 匹配 | — |
| m156 | prod-f-fixorigin | Land use | 7.355591 | 7.355591 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Eutrophication, freshwater | 0.000394 | 0.000394 | -5.42101e-20 | 匹配 | — |
| m156 | prod-f-fixorigin | Particulate matter | 1.46139e-07 | 1.46139e-07 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.003282 | 0.003282 | 0 | 匹配 | — |
| m156 | prod-f-fixorigin | Acidification | 0.006035 | 0.006035 | 8.67362e-19 | 匹配 | — |
| m156 | prod-f-fixorigin | Eutrophication, terrestrial | 0.012428 | 0.012428 | 1.73472e-18 | 匹配 | — |
| m156 | prod-f-fixorigin | Eutrophication, marine | 0.001135 | 0.001135 | 2.1684e-19 | 匹配 | — |
| m156 | prod-f-fixorigin | Ozone depletion | 3.3531e-08 | 3.3531e-08 | 6.61744e-24 | 匹配 | — |
| m156 | prod-f-fixorigin | Ionising radiation, human health | 0.040539 | 0.040539 | -6.93889e-18 | 匹配 | — |
| m156 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0.001006 | 0.001006 | 2.1684e-19 | 匹配 | — |
| m156 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.00282 | 0.00282 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.001516 | 0.001516 | -2.1684e-19 | 匹配 | — |
| m157 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Climate change (total) | 0.264562 | 0.264562 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Human toxicity, non-cancer | 1.81129e-11 | 1.81129e-11 | -6.46235e-27 | 匹配 | — |
| m157 | prod-f-fixorigin | Climate change - fossil | 0.264562 | 0.264562 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 1.81129e-11 | 1.81129e-11 | -6.46235e-27 | 匹配 | — |
| m157 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Resource use, fossils | 3.326304 | 3.326304 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Resource use, minerals and metals | 4.38024e-11 | 4.38024e-11 | 6.46235e-27 | 匹配 | — |
| m157 | prod-f-fixorigin | Water use (AWARE) | 0.004124 | 0.004124 | 8.67362e-19 | 匹配 | — |
| m157 | prod-f-fixorigin | Land use | 0.167881 | 0.167881 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Eutrophication, freshwater | 2.52902e-06 | 2.52902e-06 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Particulate matter | 6.20025e-08 | 6.20025e-08 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.004295 | 0.004295 | -8.67362e-19 | 匹配 | — |
| m157 | prod-f-fixorigin | Acidification | 0.003872 | 0.003872 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Eutrophication, terrestrial | 0.017339 | 0.017339 | -3.46945e-18 | 匹配 | — |
| m157 | prod-f-fixorigin | Eutrophication, marine | 0.001583 | 0.001583 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Ozone depletion | 2.19435e-08 | 2.19435e-08 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Ionising radiation, human health | 0.000131 | 0.000131 | -2.71051e-20 | 匹配 | — |
| m157 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m157 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.001516 | 0.001516 | -2.1684e-19 | 匹配 | — |
| m158 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Ecotoxicity, freshwater | 7.7772e-05 | 7.7772e-05 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Climate change (total) | 0.009373 | 0.009373 | 1.73472e-18 | 匹配 | — |
| m158 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Human toxicity, non-cancer | 8.58579e-13 | 8.58579e-13 | -1.00974e-28 | 匹配 | — |
| m158 | prod-f-fixorigin | Climate change - fossil | 0.009373 | 0.009373 | 1.73472e-18 | 匹配 | — |
| m158 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 8.52734e-13 | 8.52734e-13 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 5.84522e-15 | 5.84522e-15 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Resource use, fossils | 0.120725 | 0.120725 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Resource use, minerals and metals | 4.85115e-14 | 4.85115e-14 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Water use (AWARE) | 0.000184 | 0.000184 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Land use | 0.005291 | 0.005291 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Eutrophication, freshwater | 9.96675e-08 | 9.96675e-08 | 2.64698e-23 | 匹配 | — |
| m158 | prod-f-fixorigin | Particulate matter | 1.36328e-09 | 1.36328e-09 | 2.06795e-25 | 匹配 | — |
| m158 | prod-f-fixorigin | Photochemical ozone formation, human health | 8.73316e-05 | 8.73316e-05 | 1.35525e-20 | 匹配 | — |
| m158 | prod-f-fixorigin | Acidification | 6.49635e-05 | 6.49635e-05 | 1.35525e-20 | 匹配 | — |
| m158 | prod-f-fixorigin | Eutrophication, terrestrial | 0.000332 | 0.000332 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Eutrophication, marine | 3.03491e-05 | 3.03491e-05 | 3.38813e-21 | 匹配 | — |
| m158 | prod-f-fixorigin | Ozone depletion | 8.40988e-10 | 8.40988e-10 | -1.03398e-25 | 匹配 | — |
| m158 | prod-f-fixorigin | Ionising radiation, human health | 5.20071e-06 | 5.20071e-06 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 1.60255e-09 | 1.60255e-09 | 0 | 匹配 | — |
| m158 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 7.77704e-05 | 7.77704e-05 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Ecotoxicity, freshwater | 5.51503e-05 | 5.51503e-05 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Climate change (total) | 0.010696 | 0.010696 | -1.73472e-18 | 匹配 | — |
| m159 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Human toxicity, non-cancer | 1.16293e-12 | 1.16293e-12 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Climate change - fossil | 0.010696 | 0.010696 | -1.73472e-18 | 匹配 | — |
| m159 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 1.16293e-12 | 1.16293e-12 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Resource use, fossils | 0.174457 | 0.174457 | 2.77556e-17 | 匹配 | — |
| m159 | prod-f-fixorigin | Resource use, minerals and metals | 9.24554e-11 | 9.24554e-11 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Water use (AWARE) | 0.001014 | 0.001014 | -4.33681e-19 | 匹配 | — |
| m159 | prod-f-fixorigin | Land use | 0.077879 | 0.077879 | 1.38778e-17 | 匹配 | — |
| m159 | prod-f-fixorigin | Eutrophication, freshwater | 4.85921e-07 | 4.85921e-07 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Particulate matter | 9.40677e-10 | 9.40677e-10 | 2.06795e-25 | 匹配 | — |
| m159 | prod-f-fixorigin | Photochemical ozone formation, human health | 5.96821e-05 | 5.96821e-05 | 6.77626e-21 | 匹配 | — |
| m159 | prod-f-fixorigin | Acidification | 4.70962e-05 | 4.70962e-05 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Eutrophication, terrestrial | 0.000227 | 0.000227 | 2.71051e-20 | 匹配 | — |
| m159 | prod-f-fixorigin | Eutrophication, marine | 2.07124e-05 | 2.07124e-05 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Ozone depletion | 7.41931e-10 | 7.41931e-10 | -2.06795e-25 | 匹配 | — |
| m159 | prod-f-fixorigin | Ionising radiation, human health | 0.00215 | 0.00215 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m159 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 5.51503e-05 | 5.51503e-05 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000173 | 0.000173 | -5.42101e-20 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Climate change (total) | 0.180373 | 0.180373 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.58072e-11 | 2.58072e-11 | -6.46235e-27 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.180373 | 0.180373 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.58072e-11 | 2.58072e-11 | -6.46235e-27 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.854652 | 1.854652 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.14099e-09 | 1.14099e-09 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.019323 | 0.019323 | -6.93889e-18 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Land use | 0.363876 | 0.363876 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.75784e-05 | 1.75784e-05 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Particulate matter | 4.57628e-09 | 4.57628e-09 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000155 | 0.000155 | -2.71051e-20 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Acidification | 0.00028 | 0.00028 | -5.42101e-20 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.00059 | 0.00059 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Eutrophication, marine | 5.39013e-05 | 5.39013e-05 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Ozone depletion | 6.30187e-10 | 6.30187e-10 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.009535 | 0.009535 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m16 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000173 | 0.000173 | -5.42101e-20 | 匹配 | — |
| m160 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.005475 | 0.005475 | 1.73472e-18 | 匹配 | — |
| m160 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Climate change (total) | 3.067871 | 3.067871 | 8.88178e-16 | 匹配 | — |
| m160 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Human toxicity, non-cancer | 3.88658e-10 | 3.88658e-10 | 5.16988e-26 | 匹配 | — |
| m160 | prod-f-fixorigin | Climate change - fossil | 3.067871 | 3.067871 | 8.88178e-16 | 匹配 | — |
| m160 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 3.8794e-10 | 3.8794e-10 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.18352e-13 | 7.18352e-13 | -1.00974e-28 | 匹配 | — |
| m160 | prod-f-fixorigin | Resource use, fossils | 30.286995 | 30.286995 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Resource use, minerals and metals | 2.84577e-05 | 2.84577e-05 | 3.38813e-21 | 匹配 | — |
| m160 | prod-f-fixorigin | Water use (AWARE) | 0.15359 | 0.15359 | -2.77556e-17 | 匹配 | — |
| m160 | prod-f-fixorigin | Land use | 7.606642 | 7.606642 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Eutrophication, freshwater | 0.000397 | 0.000397 | -5.42101e-20 | 匹配 | — |
| m160 | prod-f-fixorigin | Particulate matter | 2.10446e-07 | 2.10446e-07 | -5.29396e-23 | 匹配 | — |
| m160 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.007724 | 0.007724 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Acidification | 0.010019 | 0.010019 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Eutrophication, terrestrial | 0.030326 | 0.030326 | 3.46945e-18 | 匹配 | — |
| m160 | prod-f-fixorigin | Eutrophication, marine | 0.002769 | 0.002769 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Ozone depletion | 5.70574e-08 | 5.70574e-08 | 6.61744e-24 | 匹配 | — |
| m160 | prod-f-fixorigin | Ionising radiation, human health | 0.042825 | 0.042825 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0.001006 | 0.001006 | 0 | 匹配 | — |
| m160 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.004469 | 0.004469 | 8.67362e-19 | 匹配 | — |
| m161 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.002435 | 0.002435 | 4.33681e-19 | 匹配 | — |
| m161 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Climate change (total) | 1.253164 | 1.253164 | -4.44089e-16 | 匹配 | — |
| m161 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Human toxicity, non-cancer | 1.35823e-10 | 1.35823e-10 | -5.16988e-26 | 匹配 | — |
| m161 | prod-f-fixorigin | Climate change - fossil | 1.253164 | 1.253164 | -4.44089e-16 | 匹配 | — |
| m161 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 1.35104e-10 | 1.35104e-10 | -2.58494e-26 | 匹配 | — |
| m161 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.18352e-13 | 7.18352e-13 | -1.00974e-28 | 匹配 | — |
| m161 | prod-f-fixorigin | Resource use, fossils | 12.727704 | 12.727704 | -1.77636e-15 | 匹配 | — |
| m161 | prod-f-fixorigin | Resource use, minerals and metals | 4.49112e-06 | 4.49112e-06 | 8.47033e-22 | 匹配 | — |
| m161 | prod-f-fixorigin | Water use (AWARE) | 0.092833 | 0.092833 | -4.16334e-17 | 匹配 | — |
| m161 | prod-f-fixorigin | Land use | 3.96106 | 3.96106 | 4.44089e-16 | 匹配 | — |
| m161 | prod-f-fixorigin | Eutrophication, freshwater | 0.000149 | 0.000149 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Particulate matter | 1.20467e-07 | 1.20467e-07 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.005682 | 0.005682 | 8.67362e-19 | 匹配 | — |
| m161 | prod-f-fixorigin | Acidification | 0.005992 | 0.005992 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Eutrophication, terrestrial | 0.022763 | 0.022763 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Eutrophication, marine | 0.002079 | 0.002079 | -4.33681e-19 | 匹配 | — |
| m161 | prod-f-fixorigin | Ozone depletion | 3.92898e-08 | 3.92898e-08 | 6.61744e-24 | 匹配 | — |
| m161 | prod-f-fixorigin | Ionising radiation, human health | 0.034038 | 0.034038 | 6.93889e-18 | 匹配 | — |
| m161 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 9.47168e-06 | 9.47168e-06 | 0 | 匹配 | — |
| m161 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.002425 | 0.002425 | 4.33681e-19 | 匹配 | — |
| m162 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.005565 | 0.005565 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Climate change (total) | 3.163046 | 3.163046 | 4.44089e-16 | 匹配 | — |
| m162 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Human toxicity, non-cancer | 4.0252e-10 | 4.0252e-10 | 1.03398e-25 | 匹配 | — |
| m162 | prod-f-fixorigin | Climate change - fossil | 3.163046 | 3.163046 | 4.44089e-16 | 匹配 | — |
| m162 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 4.01801e-10 | 4.01801e-10 | 5.16988e-26 | 匹配 | — |
| m162 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.18352e-13 | 7.18352e-13 | -1.00974e-28 | 匹配 | — |
| m162 | prod-f-fixorigin | Resource use, fossils | 31.291835 | 31.291835 | 3.55271e-15 | 匹配 | — |
| m162 | prod-f-fixorigin | Resource use, minerals and metals | 3.17196e-05 | 3.17196e-05 | 6.77626e-21 | 匹配 | — |
| m162 | prod-f-fixorigin | Water use (AWARE) | 0.165213 | 0.165213 | -5.55112e-17 | 匹配 | — |
| m162 | prod-f-fixorigin | Land use | 7.785442 | 7.785442 | -8.88178e-16 | 匹配 | — |
| m162 | prod-f-fixorigin | Eutrophication, freshwater | 0.000405 | 0.000405 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Particulate matter | 2.12168e-07 | 2.12168e-07 | -2.64698e-23 | 匹配 | — |
| m162 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.007799 | 0.007799 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Acidification | 0.010153 | 0.010153 | 1.73472e-18 | 匹配 | — |
| m162 | prod-f-fixorigin | Eutrophication, terrestrial | 0.030611 | 0.030611 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Eutrophication, marine | 0.002795 | 0.002795 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Ozone depletion | 5.73217e-08 | 5.73217e-08 | -6.61744e-24 | 匹配 | — |
| m162 | prod-f-fixorigin | Ionising radiation, human health | 0.048752 | 0.048752 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0.001006 | 0.001006 | 0 | 匹配 | — |
| m162 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.004559 | 0.004559 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.005471 | 0.005471 | 1.73472e-18 | 匹配 | — |
| m163 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Climate change (total) | 3.063224 | 3.063224 | 4.44089e-16 | 匹配 | — |
| m163 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Human toxicity, non-cancer | 3.87985e-10 | 3.87985e-10 | 5.16988e-26 | 匹配 | — |
| m163 | prod-f-fixorigin | Climate change - fossil | 3.063224 | 3.063224 | 4.44089e-16 | 匹配 | — |
| m163 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 3.87267e-10 | 3.87267e-10 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.18352e-13 | 7.18352e-13 | -1.00974e-28 | 匹配 | — |
| m163 | prod-f-fixorigin | Resource use, fossils | 30.29187 | 30.29187 | 3.55271e-15 | 匹配 | — |
| m163 | prod-f-fixorigin | Resource use, minerals and metals | 2.84577e-05 | 2.84577e-05 | 6.77626e-21 | 匹配 | — |
| m163 | prod-f-fixorigin | Water use (AWARE) | 0.153713 | 0.153713 | -8.32667e-17 | 匹配 | — |
| m163 | prod-f-fixorigin | Land use | 7.606202 | 7.606202 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Eutrophication, freshwater | 0.000397 | 0.000397 | -5.42101e-20 | 匹配 | — |
| m163 | prod-f-fixorigin | Particulate matter | 2.10334e-07 | 2.10334e-07 | -2.64698e-23 | 匹配 | — |
| m163 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.00772 | 0.00772 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Acidification | 0.010012 | 0.010012 | 1.73472e-18 | 匹配 | — |
| m163 | prod-f-fixorigin | Eutrophication, terrestrial | 0.03031 | 0.03031 | 3.46945e-18 | 匹配 | — |
| m163 | prod-f-fixorigin | Eutrophication, marine | 0.002768 | 0.002768 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Ozone depletion | 5.70276e-08 | 5.70276e-08 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Ionising radiation, human health | 0.045397 | 0.045397 | -6.93889e-18 | 匹配 | — |
| m163 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0.001006 | 0.001006 | 0 | 匹配 | — |
| m163 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.004465 | 0.004465 | 1.73472e-18 | 匹配 | — |
| m164 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.00548 | 0.00548 | 8.67362e-19 | 匹配 | — |
| m164 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Climate change (total) | 3.072518 | 3.072518 | 8.88178e-16 | 匹配 | — |
| m164 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Human toxicity, non-cancer | 3.89331e-10 | 3.89331e-10 | 1.03398e-25 | 匹配 | — |
| m164 | prod-f-fixorigin | Climate change - fossil | 3.072518 | 3.072518 | 8.88178e-16 | 匹配 | — |
| m164 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 3.88612e-10 | 3.88612e-10 | 5.16988e-26 | 匹配 | — |
| m164 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.18352e-13 | 7.18352e-13 | -1.00974e-28 | 匹配 | — |
| m164 | prod-f-fixorigin | Resource use, fossils | 30.282119 | 30.282119 | 3.55271e-15 | 匹配 | — |
| m164 | prod-f-fixorigin | Resource use, minerals and metals | 2.84577e-05 | 2.84577e-05 | 6.77626e-21 | 匹配 | — |
| m164 | prod-f-fixorigin | Water use (AWARE) | 0.153467 | 0.153467 | 2.77556e-17 | 匹配 | — |
| m164 | prod-f-fixorigin | Land use | 7.607082 | 7.607082 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Eutrophication, freshwater | 0.000397 | 0.000397 | -1.0842e-19 | 匹配 | — |
| m164 | prod-f-fixorigin | Particulate matter | 2.10557e-07 | 2.10557e-07 | -2.64698e-23 | 匹配 | — |
| m164 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.007728 | 0.007728 | 1.73472e-18 | 匹配 | — |
| m164 | prod-f-fixorigin | Acidification | 0.010026 | 0.010026 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Eutrophication, terrestrial | 0.030342 | 0.030342 | 6.93889e-18 | 匹配 | — |
| m164 | prod-f-fixorigin | Eutrophication, marine | 0.002771 | 0.002771 | 4.33681e-19 | 匹配 | — |
| m164 | prod-f-fixorigin | Ozone depletion | 5.70872e-08 | 5.70872e-08 | 6.61744e-24 | 匹配 | — |
| m164 | prod-f-fixorigin | Ionising radiation, human health | 0.040254 | 0.040254 | 6.93889e-18 | 匹配 | — |
| m164 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0.001006 | 0.001006 | 0 | 匹配 | — |
| m164 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.004474 | 0.004474 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Ecotoxicity, freshwater | 0.004228 | 0.004228 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Climate change (total) | 2.840828 | 2.840828 | 1.33227e-15 | 匹配 | — |
| m165 | prod-f-fixorigin | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Human toxicity, non-cancer | 3.74343e-10 | 3.74343e-10 | 5.16988e-26 | 匹配 | — |
| m165 | prod-f-fixorigin | Climate change - fossil | 2.840828 | 2.840828 | 1.33227e-15 | 匹配 | — |
| m165 | prod-f-fixorigin | Human toxicity, non-cancer - organics | 3.73625e-10 | 3.73625e-10 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Human toxicity, non-cancer - inorganics | 7.18352e-13 | 7.18352e-13 | -1.00974e-28 | 匹配 | — |
| m165 | prod-f-fixorigin | Resource use, fossils | 27.382484 | 27.382484 | 3.55271e-15 | 匹配 | — |
| m165 | prod-f-fixorigin | Resource use, minerals and metals | 2.84577e-05 | 2.84577e-05 | 3.38813e-21 | 匹配 | — |
| m165 | prod-f-fixorigin | Water use (AWARE) | 0.150333 | 0.150333 | -5.55112e-17 | 匹配 | — |
| m165 | prod-f-fixorigin | Land use | 7.480246 | 7.480246 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Eutrophication, freshwater | 0.000396 | 0.000396 | -5.42101e-20 | 匹配 | — |
| m165 | prod-f-fixorigin | Particulate matter | 1.49946e-07 | 1.49946e-07 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Photochemical ozone formation, human health | 0.003601 | 0.003601 | 4.33681e-19 | 匹配 | — |
| m165 | prod-f-fixorigin | Acidification | 0.006273 | 0.006273 | 8.67362e-19 | 匹配 | — |
| m165 | prod-f-fixorigin | Eutrophication, terrestrial | 0.01359 | 0.01359 | 1.73472e-18 | 匹配 | — |
| m165 | prod-f-fixorigin | Eutrophication, marine | 0.001241 | 0.001241 | 2.1684e-19 | 匹配 | — |
| m165 | prod-f-fixorigin | Ozone depletion | 3.78007e-08 | 3.78007e-08 | 6.61744e-24 | 匹配 | — |
| m165 | prod-f-fixorigin | Ionising radiation, human health | 0.041127 | 0.041127 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Ecotoxicity, freshwater - inorganics | 0.001006 | 0.001006 | 0 | 匹配 | — |
| m165 | prod-f-fixorigin | Ecotoxicity, freshwater - organics | 0.003222 | 0.003222 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Ecotoxicity, freshwater | 0.305177 | 0.305177 | 1.11022e-16 | 匹配 | — |
| m166 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Climate change (total) | 108.741525 | 108.741525 | -1.42109e-14 | 匹配 | — |
| m166 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Human toxicity, non-cancer | 1.68835e-08 | 1.68835e-08 | 9.92617e-24 | 匹配 | — |
| m166 | prod-g-elementa | Climate change - fossil | 108.741525 | 108.741525 | -1.42109e-14 | 匹配 | — |
| m166 | prod-g-elementa | Human toxicity, non-cancer - organics | 1.62644e-08 | 1.62644e-08 | 6.61744e-24 | 匹配 | — |
| m166 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 6.19075e-10 | 6.19075e-10 | 1.03398e-25 | 匹配 | — |
| m166 | prod-g-elementa | Resource use, fossils | 1153.622072 | 1153.622072 | -2.27374e-13 | 匹配 | — |
| m166 | prod-g-elementa | Resource use, minerals and metals | 0.001357 | 0.001357 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Water use (AWARE) | 12.430324 | 12.430324 | 8.88178e-15 | 匹配 | — |
| m166 | prod-g-elementa | Land use | 220.249034 | 220.249034 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Eutrophication, freshwater | 0.011947 | 0.011947 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Particulate matter | 3.31007e-06 | 3.31007e-06 | 1.27055e-21 | 匹配 | — |
| m166 | prod-g-elementa | Photochemical ozone formation, human health | 0.132621 | 0.132621 | -2.77556e-17 | 匹配 | — |
| m166 | prod-g-elementa | Acidification | 0.203459 | 0.203459 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Eutrophication, terrestrial | 0.421495 | 0.421495 | -1.11022e-16 | 匹配 | — |
| m166 | prod-g-elementa | Eutrophication, marine | 0.038396 | 0.038396 | -1.38778e-17 | 匹配 | — |
| m166 | prod-g-elementa | Ozone depletion | 3.07429e-06 | 3.07429e-06 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Ionising radiation, human health | 2.710547 | 2.710547 | 1.33227e-15 | 匹配 | — |
| m166 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.011384 | 0.011384 | 0 | 匹配 | — |
| m166 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.293792 | 0.293792 | 1.11022e-16 | 匹配 | — |
| m167 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Ecotoxicity, freshwater | 0.014878 | 0.014878 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Climate change (total) | 2.47512 | 2.47512 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Human toxicity, non-cancer | 1.75572e-10 | 1.75572e-10 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Climate change - fossil | 2.47512 | 2.47512 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Human toxicity, non-cancer - organics | 1.75572e-10 | 1.75572e-10 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Resource use, fossils | 31.22118 | 31.22118 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Resource use, minerals and metals | 3.87093e-10 | 3.87093e-10 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Water use (AWARE) | 0.039673 | 0.039673 | 6.93889e-18 | 匹配 | — |
| m167 | prod-g-elementa | Land use | 1.729606 | 1.729606 | 2.22045e-16 | 匹配 | — |
| m167 | prod-g-elementa | Eutrophication, freshwater | 2.39602e-05 | 2.39602e-05 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Particulate matter | 5.28962e-07 | 5.28962e-07 | -1.05879e-22 | 匹配 | — |
| m167 | prod-g-elementa | Photochemical ozone formation, human health | 0.03729 | 0.03729 | -6.93889e-18 | 匹配 | — |
| m167 | prod-g-elementa | Acidification | 0.033309 | 0.033309 | 6.93889e-18 | 匹配 | — |
| m167 | prod-g-elementa | Eutrophication, terrestrial | 0.149736 | 0.149736 | 2.77556e-17 | 匹配 | — |
| m167 | prod-g-elementa | Eutrophication, marine | 0.013673 | 0.013673 | 1.73472e-18 | 匹配 | — |
| m167 | prod-g-elementa | Ozone depletion | 2.07236e-07 | 2.07236e-07 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Ionising radiation, human health | 0.001242 | 0.001242 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m167 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.014878 | 0.014878 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Ecotoxicity, freshwater | 0.000237 | 0.000237 | 2.71051e-20 | 匹配 | — |
| m168 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Climate change (total) | 0.02842 | 0.02842 | -3.46945e-18 | 匹配 | — |
| m168 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Human toxicity, non-cancer | 2.6008e-12 | 2.6008e-12 | 4.03897e-28 | 匹配 | — |
| m168 | prod-g-elementa | Climate change - fossil | 0.02842 | 0.02842 | -3.46945e-18 | 匹配 | — |
| m168 | prod-g-elementa | Human toxicity, non-cancer - organics | 2.6008e-12 | 2.6008e-12 | 4.03897e-28 | 匹配 | — |
| m168 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Resource use, fossils | 0.368232 | 0.368232 | 5.55112e-17 | 匹配 | — |
| m168 | prod-g-elementa | Resource use, minerals and metals | 1.20596e-13 | 1.20596e-13 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Water use (AWARE) | 0.00056 | 0.00056 | 1.0842e-19 | 匹配 | — |
| m168 | prod-g-elementa | Land use | 0.016007 | 0.016007 | 3.46945e-18 | 匹配 | — |
| m168 | prod-g-elementa | Eutrophication, freshwater | 3.03791e-07 | 3.03791e-07 | 1.05879e-22 | 匹配 | — |
| m168 | prod-g-elementa | Particulate matter | 4.17601e-09 | 4.17601e-09 | 8.27181e-25 | 匹配 | — |
| m168 | prod-g-elementa | Photochemical ozone formation, human health | 0.000267 | 0.000267 | -5.42101e-20 | 匹配 | — |
| m168 | prod-g-elementa | Acidification | 0.000199 | 0.000199 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Eutrophication, terrestrial | 0.001016 | 0.001016 | -2.1684e-19 | 匹配 | — |
| m168 | prod-g-elementa | Eutrophication, marine | 9.2809e-05 | 9.2809e-05 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Ozone depletion | 2.56535e-09 | 2.56535e-09 | 4.1359e-25 | 匹配 | — |
| m168 | prod-g-elementa | Ionising radiation, human health | 1.57419e-05 | 1.57419e-05 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m168 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.000237 | 0.000237 | 2.71051e-20 | 匹配 | — |
| m169 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Ecotoxicity, freshwater | 0.4767 | 0.4767 | 1.11022e-16 | 匹配 | — |
| m169 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Climate change (total) | 494.062016 | 494.062016 | 5.68434e-14 | 匹配 | — |
| m169 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Human toxicity, non-cancer | 7.09004e-08 | 7.09004e-08 | -1.32349e-23 | 匹配 | — |
| m169 | prod-g-elementa | Climate change - fossil | 494.062016 | 494.062016 | 5.68434e-14 | 匹配 | — |
| m169 | prod-g-elementa | Human toxicity, non-cancer - organics | 7.08919e-08 | 7.08919e-08 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 8.49121e-12 | 8.49121e-12 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Resource use, fossils | 4656.404294 | 4656.404294 | 9.09495e-13 | 匹配 | — |
| m169 | prod-g-elementa | Resource use, minerals and metals | 0.000163 | 0.000163 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Water use (AWARE) | 45.095975 | 45.095975 | 4.9738e-14 | 匹配 | — |
| m169 | prod-g-elementa | Land use | 816.630464 | 816.630464 | -2.27374e-13 | 匹配 | — |
| m169 | prod-g-elementa | Eutrophication, freshwater | 0.048136 | 0.048136 | 2.08167e-17 | 匹配 | — |
| m169 | prod-g-elementa | Particulate matter | 1.26321e-05 | 1.26321e-05 | 5.0822e-21 | 匹配 | — |
| m169 | prod-g-elementa | Photochemical ozone formation, human health | 0.426878 | 0.426878 | 5.55112e-17 | 匹配 | — |
| m169 | prod-g-elementa | Acidification | 0.772114 | 0.772114 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Eutrophication, terrestrial | 1.621609 | 1.621609 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Eutrophication, marine | 0.148076 | 0.148076 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Ozone depletion | 1.57393e-06 | 1.57393e-06 | 2.11758e-22 | 匹配 | — |
| m169 | prod-g-elementa | Ionising radiation, human health | 5.921506 | 5.921506 | 0 | 匹配 | — |
| m169 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.000592 | 0.000592 | 1.0842e-19 | 匹配 | — |
| m169 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.476108 | 0.476108 | 1.11022e-16 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000216 | 0.000216 | -2.71051e-20 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Climate change (total) | 0.223753 | 0.223753 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.21174e-11 | 3.21174e-11 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.223753 | 0.223753 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.21174e-11 | 3.21174e-11 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Resource use, fossils | 2.108823 | 2.108823 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.80222e-09 | 1.80222e-09 | -2.06795e-25 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.02043 | 0.02043 | 6.93889e-18 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Land use | 0.369557 | 0.369557 | 5.55112e-17 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.17624e-05 | 2.17624e-05 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Particulate matter | 5.71868e-09 | 5.71868e-09 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000193 | 0.000193 | -5.42101e-20 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Acidification | 0.00035 | 0.00035 | -5.42101e-20 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000734 | 0.000734 | -1.0842e-19 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Eutrophication, marine | 6.70299e-05 | 6.70299e-05 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Ozone depletion | 5.31447e-10 | 5.31447e-10 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.002675 | 0.002675 | 4.33681e-19 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m17 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000216 | 0.000216 | -2.71051e-20 | 匹配 | — |
| m170 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Ecotoxicity, freshwater | 0.014313 | 0.014313 | 6.93889e-18 | 匹配 | — |
| m170 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Climate change (total) | 6.766937 | 6.766937 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Human toxicity, non-cancer | 8.8986e-10 | 8.8986e-10 | 2.06795e-25 | 匹配 | — |
| m170 | prod-g-elementa | Climate change - fossil | 6.766937 | 6.766937 | 0 | 匹配 | — |
| m170 | prod-g-elementa | Human toxicity, non-cancer - organics | 8.03903e-10 | 8.03903e-10 | 2.06795e-25 | 匹配 | — |
| m170 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 8.59566e-11 | 8.59566e-11 | 1.29247e-26 | 匹配 | — |
| m170 | prod-g-elementa | Resource use, fossils | 68.840937 | 68.840937 | 2.84217e-14 | 匹配 | — |
| m170 | prod-g-elementa | Resource use, minerals and metals | 2.68231e-08 | 2.68231e-08 | 3.30872e-24 | 匹配 | — |
| m170 | prod-g-elementa | Water use (AWARE) | 0.68518 | 0.68518 | 1.11022e-16 | 匹配 | — |
| m170 | prod-g-elementa | Land use | 10.003447 | 10.003447 | 1.77636e-15 | 匹配 | — |
| m170 | prod-g-elementa | Eutrophication, freshwater | 0.000422 | 0.000422 | 5.42101e-20 | 匹配 | — |
| m170 | prod-g-elementa | Particulate matter | 1.22374e-07 | 1.22374e-07 | 5.29396e-23 | 匹配 | — |
| m170 | prod-g-elementa | Photochemical ozone formation, human health | 0.006641 | 0.006641 | 1.73472e-18 | 匹配 | — |
| m170 | prod-g-elementa | Acidification | 0.008454 | 0.008454 | 1.73472e-18 | 匹配 | — |
| m170 | prod-g-elementa | Eutrophication, terrestrial | 0.024123 | 0.024123 | 3.46945e-18 | 匹配 | — |
| m170 | prod-g-elementa | Eutrophication, marine | 0.002203 | 0.002203 | 4.33681e-19 | 匹配 | — |
| m170 | prod-g-elementa | Ozone depletion | 1.90239e-07 | 1.90239e-07 | 5.29396e-23 | 匹配 | — |
| m170 | prod-g-elementa | Ionising radiation, human health | 0.225639 | 0.225639 | 2.77556e-17 | 匹配 | — |
| m170 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.004471 | 0.004471 | 8.67362e-19 | 匹配 | — |
| m170 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.009842 | 0.009842 | 1.73472e-18 | 匹配 | — |
| m171 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Ecotoxicity, freshwater | 0.811305 | 0.811305 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Climate change (total) | 612.074018 | 612.074018 | 1.13687e-13 | 匹配 | — |
| m171 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Human toxicity, non-cancer | 8.88519e-08 | 8.88519e-08 | -1.32349e-23 | 匹配 | — |
| m171 | prod-g-elementa | Climate change - fossil | 612.074018 | 612.074018 | 1.13687e-13 | 匹配 | — |
| m171 | prod-g-elementa | Human toxicity, non-cancer - organics | 8.81384e-08 | 8.81384e-08 | -1.32349e-23 | 匹配 | — |
| m171 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m171 | prod-g-elementa | Resource use, fossils | 5910.456715 | 5910.456715 | -3.63798e-12 | 匹配 | — |
| m171 | prod-g-elementa | Resource use, minerals and metals | 0.00152 | 0.00152 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Water use (AWARE) | 58.251712 | 58.251712 | 4.9738e-14 | 匹配 | — |
| m171 | prod-g-elementa | Land use | 1048.628558 | 1048.628558 | -2.27374e-13 | 匹配 | — |
| m171 | prod-g-elementa | Eutrophication, freshwater | 0.06053 | 0.06053 | -1.38778e-17 | 匹配 | — |
| m171 | prod-g-elementa | Particulate matter | 1.65977e-05 | 1.65977e-05 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Photochemical ozone formation, human health | 0.603697 | 0.603697 | -2.22045e-16 | 匹配 | — |
| m171 | prod-g-elementa | Acidification | 1.017535 | 1.017535 | -2.22045e-16 | 匹配 | — |
| m171 | prod-g-elementa | Eutrophication, terrestrial | 2.21798 | 2.21798 | -4.44089e-16 | 匹配 | — |
| m171 | prod-g-elementa | Eutrophication, marine | 0.202441 | 0.202441 | -8.32667e-17 | 匹配 | — |
| m171 | prod-g-elementa | Ozone depletion | 5.04825e-06 | 5.04825e-06 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Ionising radiation, human health | 8.85895 | 8.85895 | -3.55271e-15 | 匹配 | — |
| m171 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m171 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.794858 | 0.794858 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Ecotoxicity, freshwater | 0.336115 | 0.336115 | -5.55112e-17 | 匹配 | — |
| m172 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Climate change (total) | 118.876306 | 118.876306 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Human toxicity, non-cancer | 1.80584e-08 | 1.80584e-08 | 3.30872e-24 | 匹配 | — |
| m172 | prod-g-elementa | Climate change - fossil | 118.876306 | 118.876306 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Human toxicity, non-cancer - organics | 1.73448e-08 | 1.73448e-08 | 3.30872e-24 | 匹配 | — |
| m172 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m172 | prod-g-elementa | Resource use, fossils | 1262.173324 | 1262.173324 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Resource use, minerals and metals | 0.001516 | 0.001516 | 2.1684e-19 | 匹配 | — |
| m172 | prod-g-elementa | Water use (AWARE) | 13.220608 | 13.220608 | -1.77636e-15 | 匹配 | — |
| m172 | prod-g-elementa | Land use | 234.048378 | 234.048378 | -2.84217e-14 | 匹配 | — |
| m172 | prod-g-elementa | Eutrophication, freshwater | 0.012561 | 0.012561 | 1.73472e-18 | 匹配 | — |
| m172 | prod-g-elementa | Particulate matter | 3.9925e-06 | 3.9925e-06 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Photochemical ozone formation, human health | 0.177785 | 0.177785 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Acidification | 0.247138 | 0.247138 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Eutrophication, terrestrial | 0.59997 | 0.59997 | -1.11022e-16 | 匹配 | — |
| m172 | prod-g-elementa | Eutrophication, marine | 0.054693 | 0.054693 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Ozone depletion | 3.87684e-06 | 3.87684e-06 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Ionising radiation, human health | 2.963297 | 2.963297 | 4.44089e-16 | 匹配 | — |
| m172 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m172 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.319668 | 0.319668 | -5.55112e-17 | 匹配 | — |
| m173 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Ecotoxicity, freshwater | 0.336115 | 0.336115 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Climate change (total) | 142.48405 | 142.48405 | -5.68434e-14 | 匹配 | — |
| m173 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Human toxicity, non-cancer | 1.80584e-08 | 1.80584e-08 | 3.30872e-24 | 匹配 | — |
| m173 | prod-g-elementa | Climate change - fossil | 142.48405 | 142.48405 | -5.68434e-14 | 匹配 | — |
| m173 | prod-g-elementa | Human toxicity, non-cancer - organics | 1.73449e-08 | 1.73449e-08 | 3.30872e-24 | 匹配 | — |
| m173 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m173 | prod-g-elementa | Resource use, fossils | 1551.475573 | 1551.475573 | -4.54747e-13 | 匹配 | — |
| m173 | prod-g-elementa | Resource use, minerals and metals | 0.001545 | 0.001545 | 2.1684e-19 | 匹配 | — |
| m173 | prod-g-elementa | Water use (AWARE) | 27.137204 | 27.137204 | -3.55271e-15 | 匹配 | — |
| m173 | prod-g-elementa | Land use | 2326.629405 | 2326.629405 | 4.54747e-13 | 匹配 | — |
| m173 | prod-g-elementa | Eutrophication, freshwater | 0.020199 | 0.020199 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Particulate matter | 3.9925e-06 | 3.9925e-06 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Photochemical ozone formation, human health | 0.177785 | 0.177785 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Acidification | 0.247138 | 0.247138 | 2.77556e-17 | 匹配 | — |
| m173 | prod-g-elementa | Eutrophication, terrestrial | 0.59997 | 0.59997 | -1.11022e-16 | 匹配 | — |
| m173 | prod-g-elementa | Eutrophication, marine | 0.054693 | 0.054693 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Ozone depletion | 3.88864e-06 | 3.88864e-06 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Ionising radiation, human health | 3.622906 | 3.622906 | 4.44089e-16 | 匹配 | — |
| m173 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m173 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.319668 | 0.319668 | -5.55112e-17 | 匹配 | — |
| m174 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Ecotoxicity, freshwater | 0.718449 | 0.718449 | -1.11022e-16 | 匹配 | — |
| m174 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Climate change (total) | 516.456522 | 516.456522 | -1.13687e-13 | 匹配 | — |
| m174 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Human toxicity, non-cancer | 7.49427e-08 | 7.49427e-08 | -2.64698e-23 | 匹配 | — |
| m174 | prod-g-elementa | Climate change - fossil | 516.456522 | 516.456522 | -1.13687e-13 | 匹配 | — |
| m174 | prod-g-elementa | Human toxicity, non-cancer - organics | 7.42292e-08 | 7.42292e-08 | -2.64698e-23 | 匹配 | — |
| m174 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m174 | prod-g-elementa | Resource use, fossils | 5350.210542 | 5350.210542 | -9.09495e-13 | 匹配 | — |
| m174 | prod-g-elementa | Resource use, minerals and metals | 0.001518 | 0.001518 | 2.1684e-19 | 匹配 | — |
| m174 | prod-g-elementa | Water use (AWARE) | 55.812638 | 55.812638 | -4.26326e-14 | 匹配 | — |
| m174 | prod-g-elementa | Land use | 1036.105986 | 1036.105986 | -2.27374e-13 | 匹配 | — |
| m174 | prod-g-elementa | Eutrophication, freshwater | 0.051308 | 0.051308 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Particulate matter | 1.40796e-05 | 1.40796e-05 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Photochemical ozone formation, human health | 0.520208 | 0.520208 | -1.11022e-16 | 匹配 | — |
| m174 | prod-g-elementa | Acidification | 0.864687 | 0.864687 | 1.11022e-16 | 匹配 | — |
| m174 | prod-g-elementa | Eutrophication, terrestrial | 1.901074 | 1.901074 | -4.44089e-16 | 匹配 | — |
| m174 | prod-g-elementa | Eutrophication, marine | 0.173503 | 0.173503 | -5.55112e-17 | 匹配 | — |
| m174 | prod-g-elementa | Ozone depletion | 5.2659e-06 | 5.2659e-06 | -1.69407e-21 | 匹配 | — |
| m174 | prod-g-elementa | Ionising radiation, human health | 23.981174 | 23.981174 | -3.55271e-15 | 匹配 | — |
| m174 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m174 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.702002 | 0.702002 | -1.11022e-16 | 匹配 | — |
| m175 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Ecotoxicity, freshwater | 0.465559 | 0.465559 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Climate change (total) | 268.662046 | 268.662046 | -5.68434e-14 | 匹配 | — |
| m175 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Human toxicity, non-cancer | 3.73793e-08 | 3.73793e-08 | 6.61744e-24 | 匹配 | — |
| m175 | prod-g-elementa | Climate change - fossil | 268.662046 | 268.662046 | -5.68434e-14 | 匹配 | — |
| m175 | prod-g-elementa | Human toxicity, non-cancer - organics | 3.66657e-08 | 3.66657e-08 | 6.61744e-24 | 匹配 | — |
| m175 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m175 | prod-g-elementa | Resource use, fossils | 4766.278161 | 4766.278161 | -9.09495e-13 | 匹配 | — |
| m175 | prod-g-elementa | Resource use, minerals and metals | 0.001519 | 0.001519 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Water use (AWARE) | 45.756834 | 45.756834 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Land use | 926.469166 | 926.469166 | -4.54747e-13 | 匹配 | — |
| m175 | prod-g-elementa | Eutrophication, freshwater | 0.02411 | 0.02411 | 6.93889e-18 | 匹配 | — |
| m175 | prod-g-elementa | Particulate matter | 6.3709e-06 | 6.3709e-06 | 2.5411e-21 | 匹配 | — |
| m175 | prod-g-elementa | Photochemical ozone formation, human health | 0.297486 | 0.297486 | -1.11022e-16 | 匹配 | — |
| m175 | prod-g-elementa | Acidification | 0.418319 | 0.418319 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Eutrophication, terrestrial | 1.067942 | 1.067942 | -2.22045e-16 | 匹配 | — |
| m175 | prod-g-elementa | Eutrophication, marine | 0.097426 | 0.097426 | -1.38778e-17 | 匹配 | — |
| m175 | prod-g-elementa | Ozone depletion | 1.1474e-05 | 1.1474e-05 | -1.69407e-21 | 匹配 | — |
| m175 | prod-g-elementa | Ionising radiation, human health | 88.665844 | 88.665844 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m175 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.449112 | 0.449112 | -5.55112e-17 | 匹配 | — |
| m176 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Ecotoxicity, freshwater | 0.520336 | 0.520336 | -2.22045e-16 | 匹配 | — |
| m176 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Climate change (total) | 333.504936 | 333.504936 | -1.13687e-13 | 匹配 | — |
| m176 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Human toxicity, non-cancer | 4.57082e-08 | 4.57082e-08 | -6.61744e-24 | 匹配 | — |
| m176 | prod-g-elementa | Climate change - fossil | 333.504936 | 333.504936 | -1.13687e-13 | 匹配 | — |
| m176 | prod-g-elementa | Human toxicity, non-cancer - organics | 4.49947e-08 | 4.49947e-08 | -1.32349e-23 | 匹配 | — |
| m176 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m176 | prod-g-elementa | Resource use, fossils | 5390.541944 | 5390.541944 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Resource use, minerals and metals | 0.001518 | 0.001518 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Water use (AWARE) | 44.109965 | 44.109965 | -2.84217e-14 | 匹配 | — |
| m176 | prod-g-elementa | Land use | 748.671332 | 748.671332 | -1.13687e-13 | 匹配 | — |
| m176 | prod-g-elementa | Eutrophication, freshwater | 0.024642 | 0.024642 | 3.46945e-18 | 匹配 | — |
| m176 | prod-g-elementa | Particulate matter | 6.75633e-06 | 6.75633e-06 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Photochemical ozone formation, human health | 0.351078 | 0.351078 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Acidification | 0.468492 | 0.468492 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Eutrophication, terrestrial | 1.285643 | 1.285643 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Eutrophication, marine | 0.117305 | 0.117305 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Ozone depletion | 1.78248e-05 | 1.78248e-05 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Ionising radiation, human health | 68.410239 | 68.410239 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m176 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.503889 | 0.503889 | -2.22045e-16 | 匹配 | — |
| m177 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Ecotoxicity, freshwater | 0.804155 | 0.804155 | -2.22045e-16 | 匹配 | — |
| m177 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Climate change (total) | 604.711813 | 604.711813 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Human toxicity, non-cancer | 8.78114e-08 | 8.78114e-08 | -1.32349e-23 | 匹配 | — |
| m177 | prod-g-elementa | Climate change - fossil | 604.711813 | 604.711813 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Human toxicity, non-cancer - organics | 8.71239e-08 | 8.71239e-08 | -1.32349e-23 | 匹配 | — |
| m177 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 6.87566e-10 | 6.87566e-10 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Resource use, fossils | 5838.002953 | 5838.002953 | -2.72848e-12 | 匹配 | — |
| m177 | prod-g-elementa | Resource use, minerals and metals | 0.001356 | 0.001356 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Water use (AWARE) | 57.74621 | 57.74621 | 3.55271e-14 | 匹配 | — |
| m177 | prod-g-elementa | Land use | 1039.794444 | 1039.794444 | -2.27374e-13 | 匹配 | — |
| m177 | prod-g-elementa | Eutrophication, freshwater | 0.060065 | 0.060065 | -1.38778e-17 | 匹配 | — |
| m177 | prod-g-elementa | Particulate matter | 1.62563e-05 | 1.62563e-05 | 0 | 匹配 | — |
| m177 | prod-g-elementa | Photochemical ozone formation, human health | 0.594404 | 0.594404 | -1.11022e-16 | 匹配 | — |
| m177 | prod-g-elementa | Acidification | 1.001984 | 1.001984 | -2.22045e-16 | 匹配 | — |
| m177 | prod-g-elementa | Eutrophication, terrestrial | 2.18176 | 2.18176 | -4.44089e-16 | 匹配 | — |
| m177 | prod-g-elementa | Eutrophication, marine | 0.199136 | 0.199136 | -8.32667e-17 | 匹配 | — |
| m177 | prod-g-elementa | Ozone depletion | 4.99248e-06 | 4.99248e-06 | -8.47033e-22 | 匹配 | — |
| m177 | prod-g-elementa | Ionising radiation, human health | 8.642607 | 8.642607 | -3.55271e-15 | 匹配 | — |
| m177 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016102 | 0.016102 | -3.46945e-18 | 匹配 | — |
| m177 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.788053 | 0.788053 | -2.22045e-16 | 匹配 | — |
| m178 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Ecotoxicity, freshwater | 0.809794 | 0.809794 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Climate change (total) | 611.209714 | 611.209714 | -1.13687e-13 | 匹配 | — |
| m178 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Human toxicity, non-cancer | 8.8745e-08 | 8.8745e-08 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Climate change - fossil | 611.209714 | 611.209714 | -1.13687e-13 | 匹配 | — |
| m178 | prod-g-elementa | Human toxicity, non-cancer - organics | 8.804e-08 | 8.804e-08 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.05032e-10 | 7.05032e-10 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Resource use, fossils | 5902.335812 | 5902.335812 | -2.72848e-12 | 匹配 | — |
| m178 | prod-g-elementa | Resource use, minerals and metals | 0.001361 | 0.001361 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Water use (AWARE) | 58.186841 | 58.186841 | 5.68434e-14 | 匹配 | — |
| m178 | prod-g-elementa | Land use | 1046.578274 | 1046.578274 | -2.27374e-13 | 匹配 | — |
| m178 | prod-g-elementa | Eutrophication, freshwater | 0.060363 | 0.060363 | -6.93889e-18 | 匹配 | — |
| m178 | prod-g-elementa | Particulate matter | 1.65707e-05 | 1.65707e-05 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Photochemical ozone formation, human health | 0.602732 | 0.602732 | -1.11022e-16 | 匹配 | — |
| m178 | prod-g-elementa | Acidification | 1.015818 | 1.015818 | -2.22045e-16 | 匹配 | — |
| m178 | prod-g-elementa | Eutrophication, terrestrial | 2.21438 | 2.21438 | -8.88178e-16 | 匹配 | — |
| m178 | prod-g-elementa | Eutrophication, marine | 0.202112 | 0.202112 | -1.11022e-16 | 匹配 | — |
| m178 | prod-g-elementa | Ozone depletion | 4.64575e-06 | 4.64575e-06 | 1.69407e-21 | 匹配 | — |
| m178 | prod-g-elementa | Ionising radiation, human health | 8.833096 | 8.833096 | 0 | 匹配 | — |
| m178 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.015855 | 0.015855 | -3.46945e-18 | 匹配 | — |
| m178 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.793939 | 0.793939 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Ecotoxicity, freshwater | 0.478662 | 0.478662 | -2.77556e-16 | 匹配 | — |
| m179 | prod-g-elementa | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Climate change (total) | 303.96157 | 303.96157 | -5.68434e-14 | 匹配 | — |
| m179 | prod-g-elementa | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Human toxicity, non-cancer | 3.97024e-08 | 3.97024e-08 | -1.32349e-23 | 匹配 | — |
| m179 | prod-g-elementa | Climate change - fossil | 303.96157 | 303.96157 | -5.68434e-14 | 匹配 | — |
| m179 | prod-g-elementa | Human toxicity, non-cancer - organics | 3.89889e-08 | 3.89889e-08 | -1.98523e-23 | 匹配 | — |
| m179 | prod-g-elementa | Human toxicity, non-cancer - inorganics | 7.13523e-10 | 7.13523e-10 | -1.03398e-25 | 匹配 | — |
| m179 | prod-g-elementa | Resource use, fossils | 6047.008823 | 6047.008823 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Resource use, minerals and metals | 0.001517 | 0.001517 | 2.1684e-19 | 匹配 | — |
| m179 | prod-g-elementa | Water use (AWARE) | 41.582626 | 41.582626 | -2.84217e-14 | 匹配 | — |
| m179 | prod-g-elementa | Land use | 547.09058 | 547.09058 | -2.27374e-13 | 匹配 | — |
| m179 | prod-g-elementa | Eutrophication, freshwater | 0.01497 | 0.01497 | 1.73472e-18 | 匹配 | — |
| m179 | prod-g-elementa | Particulate matter | 4.20998e-06 | 4.20998e-06 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Photochemical ozone formation, human health | 0.319649 | 0.319649 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Acidification | 0.348695 | 0.348695 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Eutrophication, terrestrial | 1.185155 | 1.185155 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Eutrophication, marine | 0.108129 | 0.108129 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Ozone depletion | 2.66432e-05 | 2.66432e-05 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Ionising radiation, human health | 85.879587 | 85.879587 | -2.84217e-14 | 匹配 | — |
| m179 | prod-g-elementa | Ecotoxicity, freshwater - inorganics | 0.016447 | 0.016447 | 0 | 匹配 | — |
| m179 | prod-g-elementa | Ecotoxicity, freshwater - organics | 0.462215 | 0.462215 | -2.22045e-16 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000203 | 0.000203 | -2.71051e-20 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Climate change (total) | 0.212175 | 0.212175 | -2.77556e-17 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.031e-11 | 3.031e-11 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.212175 | 0.212175 | -2.77556e-17 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.031e-11 | 3.031e-11 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Resource use, fossils | 2.277329 | 2.277329 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.12078e-09 | 1.12078e-09 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.020951 | 0.020951 | -6.93889e-18 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Land use | 0.307295 | 0.307295 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.99983e-05 | 1.99983e-05 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Particulate matter | 5.25404e-09 | 5.25404e-09 | -8.27181e-25 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000183 | 0.000183 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Acidification | 0.000325 | 0.000325 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000696 | 0.000696 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Eutrophication, marine | 6.35823e-05 | 6.35823e-05 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Ozone depletion | 1.47828e-09 | 1.47828e-09 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.013779 | 0.013779 | 1.73472e-18 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m18 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000203 | 0.000203 | -2.71051e-20 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.51824e-05 | 2.51824e-05 | -6.77626e-21 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Climate change (total) | 0.012408 | 0.012408 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.6775e-12 | 1.6775e-12 | -4.03897e-28 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.012408 | 0.012408 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.55379e-12 | 1.55379e-12 | -2.01948e-28 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.23709e-13 | 1.23709e-13 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.125033 | 0.125033 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 9.35207e-07 | 9.35207e-07 | -1.05879e-22 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001285 | 0.001285 | 4.33681e-19 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Land use | 1.426515 | 1.426515 | 2.22045e-16 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.42233e-06 | 1.42233e-06 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Particulate matter | 4.80725e-10 | 4.80725e-10 | -1.03398e-25 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 1.55953e-05 | 1.55953e-05 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Acidification | 2.59901e-05 | 2.59901e-05 | -3.38813e-21 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 5.79335e-05 | 5.79335e-05 | -6.77626e-21 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Eutrophication, marine | 5.30882e-06 | 5.30882e-06 | -8.47033e-22 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Ozone depletion | 3.83345e-10 | 3.83345e-10 | 5.16988e-26 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000361 | 0.000361 | 0 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 8.01406e-06 | 8.01406e-06 | -1.69407e-21 | 匹配 | — |
| m180 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.71684e-05 | 1.71684e-05 | -6.77626e-21 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.40437e-05 | 2.40437e-05 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Climate change (total) | 0.010457 | 0.010457 | -1.73472e-18 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.39205e-12 | 1.39205e-12 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.010457 | 0.010457 | -1.73472e-18 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.28601e-12 | 1.28601e-12 | 4.03897e-28 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.06036e-13 | 1.06036e-13 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.105943 | 0.105943 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.01614e-07 | 8.01614e-07 | 1.05879e-22 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001077 | 0.001077 | 1.51788e-18 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Land use | 1.224095 | 1.224095 | 4.44089e-16 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.17549e-06 | 1.17549e-06 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Particulate matter | 4.13371e-10 | 4.13371e-10 | -5.16988e-26 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 1.47967e-05 | 1.47967e-05 | 1.69407e-21 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Acidification | 2.27401e-05 | 2.27401e-05 | -3.38813e-21 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 5.44687e-05 | 5.44687e-05 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Eutrophication, marine | 4.98978e-06 | 4.98978e-06 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Ozone depletion | 3.56949e-10 | 3.56949e-10 | 1.03398e-25 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000267 | 0.000267 | 0 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 6.86919e-06 | 6.86919e-06 | 1.69407e-21 | 匹配 | — |
| m181 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.71745e-05 | 1.71745e-05 | 3.38813e-21 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.40954e-05 | 2.40954e-05 | 6.77626e-21 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Climate change (total) | 0.010942 | 0.010942 | -1.73472e-18 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.43906e-12 | 1.43906e-12 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.010942 | 0.010942 | -1.73472e-18 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.32991e-12 | 1.32991e-12 | 2.01948e-28 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.09155e-13 | 1.09155e-13 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.113862 | 0.113862 | -1.38778e-17 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.25184e-07 | 8.25184e-07 | 2.11758e-22 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001121 | 0.001121 | 8.67362e-19 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Land use | 1.258936 | 1.258936 | 4.44089e-16 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.21128e-06 | 1.21128e-06 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Particulate matter | 5.41659e-10 | 5.41659e-10 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 2.21379e-05 | 2.21379e-05 | 6.77626e-21 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Acidification | 3.01928e-05 | 3.01928e-05 | 6.77626e-21 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 8.53961e-05 | 8.53961e-05 | 1.35525e-20 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Eutrophication, marine | 7.81437e-06 | 7.81437e-06 | 0 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Ozone depletion | 3.82184e-10 | 3.82184e-10 | 5.16988e-26 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.0004 | 0.0004 | -5.42101e-20 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 7.07123e-06 | 7.07123e-06 | 8.47033e-22 | 匹配 | — |
| m182 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.70242e-05 | 1.70242e-05 | 3.38813e-21 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 3.56193e-05 | 3.56193e-05 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Climate change (total) | 0.016175 | 0.016175 | -3.46945e-18 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.12731e-12 | 2.12731e-12 | 8.07794e-28 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.016175 | 0.016175 | -3.46945e-18 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.96595e-12 | 1.96595e-12 | 8.07794e-28 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.61359e-13 | 1.61359e-13 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.168318 | 0.168318 | 5.55112e-17 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.21984e-06 | 1.21984e-06 | 2.11758e-22 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001657 | 0.001657 | 1.0842e-18 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Land use | 1.861035 | 1.861035 | 4.44089e-16 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.79059e-06 | 1.79059e-06 | 2.11758e-22 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Particulate matter | 8.00713e-10 | 8.00713e-10 | 3.10193e-25 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 3.27256e-05 | 3.27256e-05 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Acidification | 4.46328e-05 | 4.46328e-05 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000126 | 0.000126 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.15517e-05 | 1.15517e-05 | 0 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Ozone depletion | 5.64968e-10 | 5.64968e-10 | 2.06795e-25 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000592 | 0.000592 | 2.1684e-19 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.04531e-05 | 1.04531e-05 | -1.69407e-21 | 匹配 | — |
| m183 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 2.51662e-05 | 2.51662e-05 | 6.77626e-21 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.13705e-05 | 2.13705e-05 | -6.77626e-21 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Climate change (total) | 0.009945 | 0.009945 | -3.46945e-18 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.31574e-12 | 1.31574e-12 | -4.03897e-28 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.009945 | 0.009945 | -3.46945e-18 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.21544e-12 | 1.21544e-12 | -2.01948e-28 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.00304e-13 | 1.00304e-13 | -2.52435e-29 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.1044 | 0.1044 | -1.38778e-17 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 7.58275e-07 | 7.58275e-07 | -2.11758e-22 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001022 | 0.001022 | 4.33681e-19 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Land use | 1.156272 | 1.156272 | -4.44089e-16 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.09922e-06 | 1.09922e-06 | -2.11758e-22 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Particulate matter | 4.49371e-10 | 4.49371e-10 | -1.55096e-25 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 1.73319e-05 | 1.73319e-05 | -3.38813e-21 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Acidification | 2.48583e-05 | 2.48583e-05 | -6.77626e-21 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 6.62243e-05 | 6.62243e-05 | -1.35525e-20 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Eutrophication, marine | 6.06237e-06 | 6.06237e-06 | -1.69407e-21 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Ozone depletion | 3.59002e-10 | 3.59002e-10 | -1.03398e-25 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000364 | 0.000364 | 5.42101e-20 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 6.49788e-06 | 6.49788e-06 | -8.47033e-22 | 匹配 | — |
| m184 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.48726e-05 | 1.48726e-05 | -5.0822e-21 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 5.81589e-05 | 5.81589e-05 | 6.77626e-21 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Climate change (total) | 0.0244 | 0.0244 | 3.46945e-18 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.47968e-12 | 3.47968e-12 | -4.03897e-28 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.0244 | 0.0244 | 3.46945e-18 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.27937e-12 | 3.27937e-12 | -4.03897e-28 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 2.00306e-13 | 2.00306e-13 | 5.04871e-29 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.251726 | 0.251726 | 5.55112e-17 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.16103e-06 | 1.16103e-06 | 2.11758e-22 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.00261 | 0.00261 | 8.67362e-19 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Land use | 1.581719 | 1.581719 | 2.22045e-16 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.6999e-06 | 2.6999e-06 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Particulate matter | 8.89476e-10 | 8.89476e-10 | 1.03398e-25 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 3.32515e-05 | 3.32515e-05 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Acidification | 5.09384e-05 | 5.09384e-05 | 6.77626e-21 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000118 | 0.000118 | 0 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.07885e-05 | 1.07885e-05 | 1.69407e-21 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Ozone depletion | 7.72422e-10 | 7.72422e-10 | 3.10193e-25 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000665 | 0.000665 | 2.1684e-19 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.02642e-05 | 1.02642e-05 | 1.69407e-21 | 匹配 | — |
| m185 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 4.78947e-05 | 4.78947e-05 | 1.35525e-20 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 6.31495e-05 | 6.31495e-05 | 1.35525e-20 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Climate change (total) | 0.026165 | 0.026165 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.74781e-12 | 3.74781e-12 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.026165 | 0.026165 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.53691e-12 | 3.53691e-12 | 4.03897e-28 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 2.10901e-13 | 2.10901e-13 | 5.04871e-29 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.270466 | 0.270466 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.18354e-06 | 1.18354e-06 | 4.23516e-22 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.002806 | 0.002806 | -8.67362e-19 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Land use | 1.585194 | 1.585194 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.88641e-06 | 2.88641e-06 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Particulate matter | 9.48756e-10 | 9.48756e-10 | 0 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 3.58912e-05 | 3.58912e-05 | 1.35525e-20 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Acidification | 5.46079e-05 | 5.46079e-05 | 1.35525e-20 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000127 | 0.000127 | 2.71051e-20 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.16006e-05 | 1.16006e-05 | 3.38813e-21 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Ozone depletion | 8.29984e-10 | 8.29984e-10 | 2.06795e-25 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000709 | 0.000709 | 2.1684e-19 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.05084e-05 | 1.05084e-05 | 1.69407e-21 | 匹配 | — |
| m186 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 5.26411e-05 | 5.26411e-05 | 1.35525e-20 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 8.29106e-05 | 8.29106e-05 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Climate change (total) | 0.033387 | 0.033387 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.83113e-12 | 4.83113e-12 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.033387 | 0.033387 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.5736e-12 | 4.5736e-12 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 2.57532e-13 | 2.57532e-13 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.346703 | 0.346703 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.32741e-06 | 1.32741e-06 | -2.11758e-22 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.003603 | 0.003603 | 2.1684e-18 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Land use | 1.692856 | 1.692856 | 2.22045e-16 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.65699e-06 | 3.65699e-06 | -4.23516e-22 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Particulate matter | 1.19559e-09 | 1.19559e-09 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 4.64952e-05 | 4.64952e-05 | 6.77626e-21 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Acidification | 6.96359e-05 | 6.96359e-05 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000163 | 0.000163 | -2.71051e-20 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.48968e-05 | 1.48968e-05 | -1.69407e-21 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Ozone depletion | 1.0641e-09 | 1.0641e-09 | 2.06795e-25 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000892 | 0.000892 | 0 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.19273e-05 | 1.19273e-05 | 1.69407e-21 | 匹配 | — |
| m187 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 7.09833e-05 | 7.09833e-05 | 1.35525e-20 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000105 | 0.000105 | 1.35525e-20 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Climate change (total) | 0.041118 | 0.041118 | -6.93889e-18 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.00555e-12 | 6.00555e-12 | -1.61559e-27 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.041118 | 0.041118 | -6.93889e-18 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.70162e-12 | 5.70162e-12 | -8.07794e-28 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 3.03936e-13 | 3.03936e-13 | -5.04871e-29 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.428788 | 0.428788 | 5.55112e-17 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.42599e-06 | 1.42599e-06 | -2.11758e-22 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.004463 | 0.004463 | 8.67362e-19 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Land use | 1.708077 | 1.708077 | 2.22045e-16 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 4.47392e-06 | 4.47392e-06 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Particulate matter | 1.45524e-09 | 1.45524e-09 | -2.06795e-25 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 5.80574e-05 | 5.80574e-05 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Acidification | 8.57084e-05 | 8.57084e-05 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000202 | 0.000202 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.84538e-05 | 1.84538e-05 | 3.38813e-21 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Ozone depletion | 1.31623e-09 | 1.31623e-09 | 2.06795e-25 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.001085 | 0.001085 | -2.1684e-19 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.2997e-05 | 1.2997e-05 | 0 | 匹配 | — |
| m188 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 9.17728e-05 | 9.17728e-05 | 1.35525e-20 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 6.16326e-05 | 6.16326e-05 | 1.35525e-20 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Climate change (total) | 0.025536 | 0.025536 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.65778e-12 | 3.65778e-12 | 8.07794e-28 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.025536 | 0.025536 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.45195e-12 | 3.45195e-12 | 8.07794e-28 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 2.05835e-13 | 2.05835e-13 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.263969 | 0.263969 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.15511e-06 | 1.15511e-06 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.002739 | 0.002739 | -2.60209e-18 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Land use | 1.547117 | 1.547117 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.81707e-06 | 2.81707e-06 | 4.23516e-22 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Particulate matter | 9.25966e-10 | 9.25966e-10 | -1.03398e-25 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 3.50291e-05 | 3.50291e-05 | -6.77626e-21 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Acidification | 5.32962e-05 | 5.32962e-05 | -1.35525e-20 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000124 | 0.000124 | -5.42101e-20 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.13219e-05 | 1.13219e-05 | -1.69407e-21 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Ozone depletion | 8.10047e-10 | 8.10047e-10 | 1.03398e-25 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000692 | 0.000692 | 0 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.0256e-05 | 1.0256e-05 | 1.69407e-21 | 匹配 | — |
| m189 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 5.13767e-05 | 5.13767e-05 | 1.35525e-20 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000204 | 0.000204 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Climate change (total) | 0.211307 | 0.211307 | 2.77556e-17 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.03819e-11 | 3.03819e-11 | 6.46235e-27 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.211307 | 0.211307 | 2.77556e-17 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.03819e-11 | 3.03819e-11 | 6.46235e-27 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.964285 | 1.964285 | -2.22045e-16 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.12288e-09 | 1.12288e-09 | 2.06795e-25 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.018698 | 0.018698 | 3.46945e-18 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Land use | 0.333235 | 0.333235 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.06945e-05 | 2.06945e-05 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Particulate matter | 5.44071e-09 | 5.44071e-09 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000183 | 0.000183 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Acidification | 0.000332 | 0.000332 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000694 | 0.000694 | 1.0842e-19 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Eutrophication, marine | 6.33375e-05 | 6.33375e-05 | 1.35525e-20 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Ozone depletion | 3.10273e-10 | 3.10273e-10 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.001763 | 0.001763 | 2.1684e-19 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m19 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000204 | 0.000204 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.31598e-05 | 2.31598e-05 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Climate change (total) | 0.013514 | 0.013514 | -1.73472e-18 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.79586e-12 | 1.79586e-12 | 4.03897e-28 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.013514 | 0.013514 | -1.73472e-18 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.69197e-12 | 1.69197e-12 | 4.03897e-28 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.03891e-13 | 1.03891e-13 | 1.26218e-29 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.1359 | 0.1359 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.42166e-07 | 4.42166e-07 | 1.58819e-22 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.00141 | 0.00141 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Land use | 1.455538 | 1.455538 | 4.44089e-16 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.56135e-06 | 1.56135e-06 | 2.11758e-22 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Particulate matter | 5.20177e-10 | 5.20177e-10 | 1.03398e-25 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 1.67584e-05 | 1.67584e-05 | 3.38813e-21 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Acidification | 2.83452e-05 | 2.83452e-05 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 6.22041e-05 | 6.22041e-05 | 1.35525e-20 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Eutrophication, marine | 5.69644e-06 | 5.69644e-06 | 8.47033e-22 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Ozone depletion | 4.0061e-10 | 4.0061e-10 | 1.03398e-25 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000379 | 0.000379 | 0 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 5.26911e-06 | 5.26911e-06 | 8.47033e-22 | 匹配 | — |
| m190 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.78907e-05 | 1.78907e-05 | 3.38813e-21 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.55541e-05 | 2.55541e-05 | -3.38813e-21 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Climate change (total) | 0.0128 | 0.0128 | -1.73472e-18 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.73295e-12 | 1.73295e-12 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.0128 | 0.0128 | -1.73472e-18 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.60924e-12 | 1.60924e-12 | -2.01948e-28 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.23709e-13 | 1.23709e-13 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.129399 | 0.129399 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 9.35209e-07 | 9.35209e-07 | -2.11758e-22 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001322 | 0.001322 | -6.50521e-19 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Land use | 1.427057 | 1.427057 | 2.22045e-16 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.45713e-06 | 1.45713e-06 | -2.11758e-22 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Particulate matter | 4.89873e-10 | 4.89873e-10 | -2.06795e-25 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 1.59358e-05 | 1.59358e-05 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Acidification | 2.65699e-05 | 2.65699e-05 | -6.77626e-21 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 5.92382e-05 | 5.92382e-05 | -6.77626e-21 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Eutrophication, marine | 5.42797e-06 | 5.42797e-06 | -8.47033e-22 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Ozone depletion | 3.88812e-10 | 3.88812e-10 | 0 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000385 | 0.000385 | -5.42101e-20 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 8.01406e-06 | 8.01406e-06 | -1.69407e-21 | 匹配 | — |
| m191 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.754e-05 | 1.754e-05 | 3.38813e-21 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.01364 | 0.01364 | 3.46945e-18 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Climate change (total) | 14.701757 | 14.701757 | 1.77636e-15 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.29958e-09 | 2.29958e-09 | 4.1359e-25 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Climate change - fossil | 14.701757 | 14.701757 | 1.77636e-15 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.83658e-09 | 1.83658e-09 | 2.06795e-25 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 4.62995e-10 | 4.62995e-10 | 5.16988e-26 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Resource use, fossils | 134.484037 | 134.484037 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.54428e-08 | 6.54428e-08 | -1.32349e-23 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1.299464 | 1.299464 | 2.22045e-16 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Land use | 38.129258 | 38.129258 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.002151 | 0.002151 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Particulate matter | 4.6632e-07 | 4.6632e-07 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.016413 | 0.016413 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Acidification | 0.03817 | 0.03817 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.060259 | 0.060259 | -6.93889e-18 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.005503 | 0.005503 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Ozone depletion | 1.032e-07 | 1.032e-07 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.562106 | 0.562106 | 1.11022e-16 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000127 | 0.000127 | 0 | 匹配 | — |
| m2 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.013513 | 0.013513 | 1.73472e-18 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 3.75436e-05 | 3.75436e-05 | 6.77626e-21 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Climate change (total) | 0.042734 | 0.042734 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 5.46767e-12 | 5.46767e-12 | -1.61559e-27 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.042734 | 0.042734 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.46767e-12 | 5.46767e-12 | -1.61559e-27 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.423795 | 0.423795 | 5.55112e-17 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.7311e-09 | 3.7311e-09 | 8.27181e-25 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.011045 | 0.011045 | 5.20417e-18 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Land use | 0.600508 | 0.600508 | 1.11022e-16 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 4.97671e-06 | 4.97671e-06 | 8.47033e-22 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Particulate matter | 9.48724e-10 | 9.48724e-10 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 3.30688e-05 | 3.30688e-05 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Acidification | 5.86592e-05 | 5.86592e-05 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000126 | 0.000126 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.14619e-05 | 1.14619e-05 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Ozone depletion | 2.48703e-10 | 2.48703e-10 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000386 | 0.000386 | -5.42101e-20 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m20 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 3.75436e-05 | 3.75436e-05 | 6.77626e-21 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 4.36968e-05 | 4.36968e-05 | 6.77626e-21 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Climate change (total) | 0.046163 | 0.046163 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.28573e-12 | 6.28573e-12 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.046163 | 0.046163 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.28573e-12 | 6.28573e-12 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.445931 | 0.445931 | 5.55112e-17 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.64829e-10 | 3.64829e-10 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.014545 | 0.014545 | 1.73472e-17 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Land use | 0.537487 | 0.537487 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 4.78963e-06 | 4.78963e-06 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Particulate matter | 1.10628e-09 | 1.10628e-09 | 2.06795e-25 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 3.80238e-05 | 3.80238e-05 | -6.77626e-21 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Acidification | 6.80551e-05 | 6.80551e-05 | -1.35525e-20 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000144 | 0.000144 | -2.71051e-20 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.31379e-05 | 1.31379e-05 | -1.69407e-21 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Ozone depletion | 1.99601e-10 | 1.99601e-10 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000362 | 0.000362 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m21 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 4.36968e-05 | 4.36968e-05 | 6.77626e-21 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000224 | 0.000224 | -2.71051e-20 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Climate change (total) | 0.233691 | 0.233691 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.34248e-11 | 3.34248e-11 | -6.46235e-27 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.233691 | 0.233691 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.34248e-11 | 3.34248e-11 | -6.46235e-27 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Resource use, fossils | 2.254756 | 2.254756 | 4.44089e-16 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 9.90656e-10 | 9.90656e-10 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.02038 | 0.02038 | 1.04083e-17 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Land use | 0.309332 | 0.309332 | 5.55112e-17 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.172e-05 | 2.172e-05 | -3.38813e-21 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Particulate matter | 5.76912e-09 | 5.76912e-09 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000202 | 0.000202 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Acidification | 0.000357 | 0.000357 | -5.42101e-20 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000768 | 0.000768 | 1.0842e-19 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Eutrophication, marine | 7.01729e-05 | 7.01729e-05 | 1.35525e-20 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Ozone depletion | 1.61624e-09 | 1.61624e-09 | 2.06795e-25 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.001875 | 0.001875 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m22 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000224 | 0.000224 | -2.71051e-20 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000196 | 0.000196 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Climate change (total) | 0.202907 | 0.202907 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.91407e-11 | 2.91407e-11 | -6.46235e-27 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.202907 | 0.202907 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.91407e-11 | 2.91407e-11 | -6.46235e-27 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.891977 | 1.891977 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.15986e-09 | 1.15986e-09 | -2.06795e-25 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.019081 | 0.019081 | 6.93889e-18 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Land use | 0.359698 | 0.359698 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.98125e-05 | 1.98125e-05 | 3.38813e-21 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Particulate matter | 5.20508e-09 | 5.20508e-09 | 8.27181e-25 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000175 | 0.000175 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Acidification | 0.000318 | 0.000318 | -5.42101e-20 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000666 | 0.000666 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Eutrophication, marine | 6.07792e-05 | 6.07792e-05 | 6.77626e-21 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Ozone depletion | 3.78402e-10 | 3.78402e-10 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.00169 | 0.00169 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m23 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000196 | 0.000196 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.84827e-05 | 2.84827e-05 | -3.38813e-21 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Climate change (total) | 0.031007 | 0.031007 | -3.46945e-18 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.02952e-12 | 4.02952e-12 | -8.07794e-28 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.031007 | 0.031007 | -3.46945e-18 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.02952e-12 | 4.02952e-12 | -8.07794e-28 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.30323 | 0.30323 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.69006e-10 | 8.69006e-10 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.01288 | 0.01288 | 3.46945e-18 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Land use | 0.550702 | 0.550702 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.50673e-06 | 3.50673e-06 | -4.23516e-22 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Particulate matter | 7.11413e-10 | 7.11413e-10 | 1.03398e-25 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 2.44197e-05 | 2.44197e-05 | -3.38813e-21 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Acidification | 4.37488e-05 | 4.37488e-05 | -6.77626e-21 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 9.21427e-05 | 9.21427e-05 | -1.35525e-20 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Eutrophication, marine | 8.41397e-06 | 8.41397e-06 | -1.69407e-21 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Ozone depletion | 1.21791e-10 | 1.21791e-10 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000246 | 0.000246 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m24 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 2.84827e-05 | 2.84827e-05 | -3.38813e-21 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000167 | 0.000167 | 2.71051e-20 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Climate change (total) | 0.175144 | 0.175144 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.48439e-11 | 2.48439e-11 | 3.23117e-27 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.175144 | 0.175144 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.48439e-11 | 2.48439e-11 | 3.23117e-27 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Resource use, fossils | 2.207801 | 2.207801 | 4.44089e-16 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.51888e-09 | 1.51888e-09 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.020745 | 0.020745 | 1.04083e-17 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Land use | 0.317857 | 0.317857 | 5.55112e-17 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.66329e-05 | 1.66329e-05 | -3.38813e-21 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Particulate matter | 4.26882e-09 | 4.26882e-09 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.00015 | 0.00015 | -2.71051e-20 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Acidification | 0.000265 | 0.000265 | -5.42101e-20 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000572 | 0.000572 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Eutrophication, marine | 5.22013e-05 | 5.22013e-05 | 6.77626e-21 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Ozone depletion | 1.6253e-09 | 1.6253e-09 | 4.1359e-25 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.027151 | 0.027151 | 3.46945e-18 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m25 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000167 | 0.000167 | 2.71051e-20 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.004889 | 0.004889 | 8.67362e-19 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Climate change (total) | 0.830135 | 0.830135 | 1.11022e-16 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.18885e-10 | 1.18885e-10 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.830135 | 0.830135 | 1.11022e-16 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.18885e-10 | 1.18885e-10 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Resource use, fossils | 9.455146 | 9.455146 | -1.77636e-15 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.44121e-09 | 2.44121e-09 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.04625 | 0.04625 | -2.08167e-17 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Land use | 0.919102 | 0.919102 | -2.22045e-16 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.97054e-05 | 3.97054e-05 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Particulate matter | 1.04096e-08 | 1.04096e-08 | -1.65436e-24 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.0011 | 0.0011 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Acidification | 0.000824 | 0.000824 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.002366 | 0.002366 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000216 | 0.000216 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Ozone depletion | 3.90443e-08 | 3.90443e-08 | -6.61744e-24 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.020723 | 0.020723 | 3.46945e-18 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m26 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.004889 | 0.004889 | 8.67362e-19 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.002499 | 0.002499 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Climate change (total) | 0.460877 | 0.460877 | -5.55112e-17 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.41726e-11 | 6.41726e-11 | -1.29247e-26 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.460877 | 0.460877 | -5.55112e-17 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.41726e-11 | 6.41726e-11 | -1.29247e-26 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Resource use, fossils | 5.206181 | 5.206181 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.47661e-09 | 2.47661e-09 | 4.1359e-25 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.04259 | 0.04259 | -6.93889e-18 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Land use | 0.84275 | 0.84275 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.85017e-05 | 3.85017e-05 | -6.77626e-21 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Particulate matter | 1.1483e-08 | 1.1483e-08 | -1.65436e-24 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000411 | 0.000411 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Acidification | 0.000661 | 0.000661 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.001588 | 0.001588 | 2.1684e-19 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000145 | 0.000145 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Ozone depletion | 9.57587e-09 | 9.57587e-09 | 1.65436e-24 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.020772 | 0.020772 | -3.46945e-18 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.002069 | 0.002069 | 0 | 匹配 | — |
| m27 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.00043 | 0.00043 | -5.42101e-20 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000639 | 0.000639 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Climate change (total) | 0.419737 | 0.419737 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 9.7096e-11 | 9.7096e-11 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.419737 | 0.419737 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 9.7096e-11 | 9.7096e-11 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Resource use, fossils | 44.5 | 44.5 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.05154 | 0.05154 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Land use | 1.6692 | 1.6692 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.3e-05 | 3.3e-05 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Particulate matter | 9.44e-09 | 9.44e-09 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001001 | 0.001001 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Acidification | 0.001976 | 0.001976 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.003834 | 0.003834 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00035 | 0.00035 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Ozone depletion | 2.888e-07 | 2.888e-07 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.00171 | 0.00171 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m28 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000639 | 0.000639 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.001098 | 0.001098 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Climate change (total) | 1.143449 | 1.143449 | -2.22045e-16 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.46834e-10 | 3.46834e-10 | 5.16988e-26 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.143449 | 1.143449 | -2.22045e-16 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.56229e-10 | 1.56229e-10 | -2.58494e-26 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.90605e-10 | 1.90605e-10 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Resource use, fossils | 12.837671 | 12.837671 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.29583e-09 | 3.29583e-09 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.059047 | 0.059047 | 1.38778e-17 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Land use | 1.843783 | 1.843783 | -2.22045e-16 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 6.21174e-05 | 6.21174e-05 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Particulate matter | 6.76206e-08 | 6.76206e-08 | -1.32349e-23 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001413 | 0.001413 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Acidification | 0.00256 | 0.00256 | 4.33681e-19 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.005446 | 0.005446 | 8.67362e-19 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000497 | 0.000497 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Ozone depletion | 3.78676e-08 | 3.78676e-08 | 6.61744e-24 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.027923 | 0.027923 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 5.2257e-05 | 5.2257e-05 | 0 | 匹配 | — |
| m29 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.001046 | 0.001046 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.002441 | 0.002441 | 4.33681e-19 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Climate change (total) | 2.377932 | 2.377932 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.12978e-10 | 3.12978e-10 | 5.16988e-26 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.377932 | 2.377932 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.12978e-10 | 3.12978e-10 | 5.16988e-26 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Resource use, fossils | 21.527697 | 21.527697 | -3.55271e-15 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.95138e-06 | 3.95138e-06 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.095683 | 0.095683 | 1.38778e-17 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Land use | 6.268672 | 6.268672 | -8.88178e-16 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000352 | 0.000352 | -5.42101e-20 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Particulate matter | 1.37491e-07 | 1.37491e-07 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002832 | 0.002832 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Acidification | 0.005209 | 0.005209 | 8.67362e-19 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.010708 | 0.010708 | -1.73472e-18 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000978 | 0.000978 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Ozone depletion | 1.59158e-08 | 1.59158e-08 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.025901 | 0.025901 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m3 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.002441 | 0.002441 | 4.33681e-19 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.013041 | 0.013041 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Climate change (total) | 1.142053 | 1.142053 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.30886e-10 | 1.30886e-10 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.142053 | 1.142053 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.29666e-10 | 1.29666e-10 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.2201e-12 | 1.2201e-12 | -2.01948e-28 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Resource use, fossils | 8.567846 | 8.567846 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.73688e-09 | 1.73688e-09 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.04016 | 0.04016 | 2.77556e-17 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Land use | 0.673174 | 0.673174 | -1.11022e-16 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.50782e-05 | 3.50782e-05 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Particulate matter | 1.21067e-08 | 1.21067e-08 | -1.65436e-24 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001165 | 0.001165 | 2.1684e-19 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Acidification | 0.001658 | 0.001658 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.005961 | 0.005961 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00044 | 0.00044 | 5.42101e-20 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Ozone depletion | 2.37487e-08 | 2.37487e-08 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.014816 | 0.014816 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.012367 | 0.012367 | 0 | 匹配 | — |
| m30 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000674 | 0.000674 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.002613 | 0.002613 | -4.33681e-19 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Climate change (total) | 0.285619 | 0.285619 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.89243e-10 | 3.89243e-10 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.285619 | 0.285619 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.89243e-10 | 3.89243e-10 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Resource use, fossils | 24.692 | 24.692 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.288e-14 | 6.288e-14 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.008882 | 0.008882 | -1.73472e-18 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Land use | 0.495196 | 0.495196 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 7.27584e-05 | 7.27584e-05 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Particulate matter | 4.544e-11 | 4.544e-11 | 6.46235e-27 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 9.16903e-05 | 9.16903e-05 | -1.35525e-20 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Acidification | 9.544e-06 | 9.544e-06 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 1.8744e-05 | 1.8744e-05 | -3.38813e-21 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.7116e-06 | 1.7116e-06 | -2.11758e-22 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Ozone depletion | 1.3376e-09 | 1.3376e-09 | -2.06795e-25 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.00092 | 0.00092 | -1.0842e-19 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m31 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.002613 | 0.002613 | -4.33681e-19 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.010558 | 0.010558 | -1.73472e-18 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Climate change (total) | 1.223444 | 1.223444 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.23588e-11 | 3.23588e-11 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.223444 | 1.223444 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.23588e-11 | 3.23588e-11 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Resource use, fossils | 3.902304 | 3.902304 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.14863e-10 | 4.14863e-10 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.008607 | 0.008607 | -1.73472e-18 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Land use | 0.498952 | 0.498952 | -5.55112e-17 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 7.52499e-06 | 7.52499e-06 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Particulate matter | 5.78904e-09 | 5.78904e-09 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001751 | 0.001751 | 2.1684e-19 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Acidification | 0.001373 | 0.001373 | 2.1684e-19 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.007407 | 0.007407 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000676 | 0.000676 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Ozone depletion | 2.22577e-08 | 2.22577e-08 | 3.30872e-24 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.003672 | 0.003672 | 4.33681e-19 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.010344 | 0.010344 | 0 | 匹配 | — |
| m32 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000215 | 0.000215 | -2.71051e-20 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 3.12221e-07 | 3.12221e-07 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Climate change (total) | 0.000325 | 0.000325 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.64529e-14 | 4.64529e-14 | -6.31089e-30 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.000325 | 0.000325 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.64529e-14 | 4.64529e-14 | -6.31089e-30 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.003338 | 0.003338 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.05378e-12 | 2.05378e-12 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.010772 | 0.010772 | 1.73472e-18 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Land use | 0.000655 | 0.000655 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.1641e-08 | 3.1641e-08 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Particulate matter | 8.2373e-12 | 8.2373e-12 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 2.7963e-07 | 2.7963e-07 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Acidification | 5.04303e-07 | 5.04303e-07 | 1.05879e-22 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 1.06251e-06 | 1.06251e-06 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Eutrophication, marine | 9.70224e-08 | 9.70224e-08 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Ozone depletion | 1.13434e-12 | 1.13434e-12 | 2.01948e-28 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 1.71636e-05 | 1.71636e-05 | 3.38813e-21 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m33 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 3.12221e-07 | 3.12221e-07 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 5.50581e-05 | 5.50581e-05 | 6.77626e-21 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Climate change (total) | 0.014576 | 0.014576 | 1.73472e-18 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.79889e-12 | 1.79889e-12 | -2.01948e-28 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.014576 | 0.014576 | 1.73472e-18 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.79889e-12 | 1.79889e-12 | -2.01948e-28 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.164733 | 0.164733 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 5.7073e-11 | 5.7073e-11 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.001076 | 0.001076 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Land use | 0.577724 | 0.577724 | 1.11022e-16 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.43332e-06 | 1.43332e-06 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Particulate matter | 6.53999e-10 | 6.53999e-10 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 4.48757e-05 | 4.48757e-05 | -6.77626e-21 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Acidification | 4.01804e-05 | 4.01804e-05 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000164 | 0.000164 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.50069e-05 | 1.50069e-05 | 1.69407e-21 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Ozone depletion | 5.33109e-10 | 5.33109e-10 | -1.03398e-25 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.00048 | 0.00048 | -5.42101e-20 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m34 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 5.50581e-05 | 5.50581e-05 | 6.77626e-21 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.016678 | 0.016678 | 3.46945e-18 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Climate change (total) | 7.761274 | 7.761274 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 9.48883e-10 | 9.48883e-10 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Climate change - fossil | 7.761274 | 7.761274 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 9.48077e-10 | 9.48077e-10 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 8.05587e-13 | 8.05587e-13 | -1.00974e-28 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Resource use, fossils | 92.620891 | 92.620891 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.000907 | 0.000907 | -2.1684e-19 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.659243 | 0.659243 | 1.11022e-16 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Land use | 22.989435 | 22.989435 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.001437 | 0.001437 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Particulate matter | 2.02571e-07 | 2.02571e-07 | -2.64698e-23 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.00805 | 0.00805 | 1.73472e-18 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Acidification | 0.015101 | 0.015101 | -1.73472e-18 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.030483 | 0.030483 | 3.46945e-18 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.002714 | 0.002714 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Ozone depletion | 1.78705e-06 | 1.78705e-06 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.290338 | 0.290338 | -5.55112e-17 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.00819 | 0.00819 | 0 | 匹配 | — |
| m35 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.008488 | 0.008488 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.012468 | 0.012468 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Climate change (total) | 9.725226 | 9.725226 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.21908e-09 | 1.21908e-09 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Climate change - fossil | 9.725226 | 9.725226 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.21908e-09 | 1.21908e-09 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Resource use, fossils | 96.363192 | 96.363192 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.26508e-06 | 2.26508e-06 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Water use (AWARE) | 4.065442 | 4.065442 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Land use | 34.12782 | 34.12782 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.001052 | 0.001052 | -2.1684e-19 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Particulate matter | 3.72553e-07 | 3.72553e-07 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.01427 | 0.01427 | 1.73472e-18 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Acidification | 0.024063 | 0.024063 | 3.46945e-18 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.05354 | 0.05354 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.004889 | 0.004889 | 8.67362e-19 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Ozone depletion | 1.97404e-07 | 1.97404e-07 | -2.64698e-23 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.191437 | 0.191437 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m36 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.012468 | 0.012468 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Climate change (total) | 0.015 | 0.015 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.015 | 0.015 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.09 | 0.09 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Land use | 0.5564 | 0.5564 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Particulate matter | 2.88596e-08 | 2.88596e-08 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.00015 | 0.00015 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Acidification | 0.000111 | 0.000111 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000639 | 0.000639 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Eutrophication, marine | 5.835e-05 | 5.835e-05 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Ozone depletion | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m37 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.011385 | 0.011385 | -1.73472e-18 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Climate change (total) | 12.463805 | 12.463805 | 1.77636e-15 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.69466e-09 | 1.69466e-09 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Climate change - fossil | 12.463805 | 12.463805 | 1.77636e-15 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.69466e-09 | 1.69466e-09 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Resource use, fossils | 117.030019 | 117.030019 | 1.42109e-14 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.99857e-08 | 4.99857e-08 | 6.61744e-24 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.925727 | 0.925727 | 5.55112e-16 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Land use | 107.069393 | 107.069393 | -1.42109e-14 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000875 | 0.000875 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Particulate matter | 5.63486e-07 | 5.63486e-07 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.013126 | 0.013126 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Acidification | 0.027489 | 0.027489 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.049309 | 0.049309 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.004503 | 0.004503 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Ozone depletion | 2.95393e-08 | 2.95393e-08 | -6.61744e-24 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.418946 | 0.418946 | -5.55112e-17 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m38 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.011385 | 0.011385 | -1.73472e-18 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000281 | 0.000281 | -5.42101e-20 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Climate change (total) | 0.292367 | 0.292367 | -5.55112e-17 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.18308e-11 | 4.18308e-11 | 6.46235e-27 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.292367 | 0.292367 | -5.55112e-17 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.18308e-11 | 4.18308e-11 | 6.46235e-27 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Resource use, fossils | 3.006205 | 3.006205 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.84943e-09 | 1.84943e-09 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.036689 | 0.036689 | -1.38778e-17 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Land use | 0.589806 | 0.589806 | -1.11022e-16 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.84928e-05 | 2.84928e-05 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Particulate matter | 7.41769e-09 | 7.41769e-09 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000252 | 0.000252 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Acidification | 0.000454 | 0.000454 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000957 | 0.000957 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Eutrophication, marine | 8.73687e-05 | 8.73687e-05 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Ozone depletion | 1.02147e-09 | 1.02147e-09 | 2.06795e-25 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.015456 | 0.015456 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m39 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000281 | 0.000281 | -5.42101e-20 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000442 | 0.000442 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Climate change (total) | 1.277419 | 1.277419 | -2.22045e-16 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.5936e-11 | 6.5936e-11 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.277419 | 1.277419 | -2.22045e-16 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.5936e-11 | 6.5936e-11 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Resource use, fossils | 4.931457 | 4.931457 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.05387e-10 | 2.05387e-10 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.005205 | 0.005205 | 8.67362e-19 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Land use | 1.14942 | 1.14942 | 2.22045e-16 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.3639e-05 | 1.3639e-05 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Particulate matter | 7.33192e-08 | 7.33192e-08 | 1.32349e-23 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000922 | 0.000922 | 1.0842e-19 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Acidification | 0.001753 | 0.001753 | -2.1684e-19 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.003567 | 0.003567 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000326 | 0.000326 | 5.42101e-20 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Ozone depletion | 7.1407e-09 | 7.1407e-09 | -8.27181e-25 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.001908 | 0.001908 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m4 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000442 | 0.000442 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.069689 | 0.069689 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Climate change (total) | 2.304453 | 2.304453 | 4.44089e-16 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.78149e-10 | 3.78149e-10 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.304453 | 2.304453 | 4.44089e-16 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.71518e-10 | 3.71518e-10 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 6.631e-12 | 6.631e-12 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Resource use, fossils | 33.899644 | 33.899644 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.64819e-09 | 1.64819e-09 | 2.06795e-25 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.068338 | 0.068338 | 1.38778e-17 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Land use | 1.173546 | 1.173546 | -4.44089e-16 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 7.06066e-05 | 7.06066e-05 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Particulate matter | 3.01874e-08 | 3.01874e-08 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002555 | 0.002555 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Acidification | 0.005089 | 0.005089 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.016789 | 0.016789 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000964 | 0.000964 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Ozone depletion | 1.24766e-07 | 1.24766e-07 | 2.64698e-23 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.015409 | 0.015409 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.06721 | 0.06721 | 0 | 匹配 | — |
| m40 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.002479 | 0.002479 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000832 | 0.000832 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Climate change (total) | 0.900707 | 0.900707 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.24184e-10 | 1.24184e-10 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.900707 | 0.900707 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.24184e-10 | 1.24184e-10 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Resource use, fossils | 10.508361 | 10.508361 | -1.77636e-15 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.52885e-09 | 4.52885e-09 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.078303 | 0.078303 | 2.77556e-17 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Land use | 1.577906 | 1.577906 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 7.06966e-05 | 7.06966e-05 | -1.35525e-20 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Particulate matter | 2.19059e-08 | 2.19059e-08 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000811 | 0.000811 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Acidification | 0.001253 | 0.001253 | 2.1684e-19 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.003152 | 0.003152 | -4.33681e-19 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000288 | 0.000288 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Ozone depletion | 2.43894e-08 | 2.43894e-08 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.038049 | 0.038049 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m41 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000832 | 0.000832 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000703 | 0.000703 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Climate change (total) | 0.505704 | 0.505704 | 1.11022e-16 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.06806e-10 | 1.06806e-10 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.505704 | 0.505704 | 1.11022e-16 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.06806e-10 | 1.06806e-10 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Resource use, fossils | 47 | 47 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.06013 | 0.06013 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Land use | 1.9474 | 1.9474 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.3e-05 | 3.3e-05 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Particulate matter | 9.44e-09 | 9.44e-09 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001003 | 0.001003 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Acidification | 0.001976 | 0.001976 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.003834 | 0.003834 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00035 | 0.00035 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Ozone depletion | 3.04e-07 | 3.04e-07 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.001824 | 0.001824 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m42 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000703 | 0.000703 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.001759 | 0.001759 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Climate change (total) | 0.30403 | 0.30403 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.67014e-10 | 2.67014e-10 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.30403 | 0.30403 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.67014e-10 | 2.67014e-10 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Resource use, fossils | 39.2 | 39.2 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.019327 | 0.019327 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Land use | 0.8346 | 0.8346 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.155e-05 | 1.155e-05 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Particulate matter | 5.6e-10 | 5.6e-10 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000406 | 0.000406 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Acidification | 0.000259 | 0.000259 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.001491 | 0.001491 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000136 | 0.000136 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Ozone depletion | 2.736e-07 | 2.736e-07 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.002508 | 0.002508 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m43 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.001759 | 0.001759 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000406 | 0.000406 | -5.42101e-20 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Climate change (total) | 0.422333 | 0.422333 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.04259e-11 | 6.04259e-11 | -2.58494e-26 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.422333 | 0.422333 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.04259e-11 | 6.04259e-11 | -2.58494e-26 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Resource use, fossils | 4.342555 | 4.342555 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.67155e-09 | 2.67155e-09 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.053834 | 0.053834 | -4.16334e-17 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Land use | 0.851993 | 0.851993 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 4.11587e-05 | 4.11587e-05 | -6.77626e-21 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Particulate matter | 1.07151e-08 | 1.07151e-08 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000364 | 0.000364 | 5.42101e-20 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Acidification | 0.000656 | 0.000656 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.001382 | 0.001382 | 2.1684e-19 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000126 | 0.000126 | 2.71051e-20 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Ozone depletion | 1.47554e-09 | 1.47554e-09 | -2.06795e-25 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.022326 | 0.022326 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m44 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000406 | 0.000406 | -5.42101e-20 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.017334 | 0.017334 | 3.46945e-18 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Climate change (total) | 4.592348 | 4.592348 | -8.88178e-16 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.39857e-10 | 4.39857e-10 | 5.16988e-26 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Climate change - fossil | 4.592348 | 4.592348 | -8.88178e-16 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.38406e-10 | 4.38406e-10 | 5.16988e-26 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.45139e-12 | 1.45139e-12 | 2.01948e-28 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Resource use, fossils | 61.443231 | 61.443231 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 7.44561e-09 | 7.44561e-09 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.185812 | 0.185812 | 5.55112e-17 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Land use | 4.707448 | 4.707448 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.00015 | 0.00015 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Particulate matter | 6.12745e-08 | 6.12745e-08 | 1.32349e-23 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.0035 | 0.0035 | 4.33681e-19 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Acidification | 0.005555 | 0.005555 | 8.67362e-19 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.015274 | 0.015274 | 1.73472e-18 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00127 | 0.00127 | 2.1684e-19 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Ozone depletion | 3.12226e-07 | 3.12226e-07 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.064532 | 0.064532 | 0 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.014711 | 0.014711 | 5.20417e-18 | 匹配 | — |
| m45 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.002623 | 0.002623 | 4.33681e-19 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.021536 | 0.021536 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Climate change (total) | 21.698396 | 21.698396 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.57728e-09 | 2.57728e-09 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Climate change - fossil | 21.698396 | 21.698396 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.57713e-09 | 2.57713e-09 | -4.1359e-25 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.46412e-13 | 1.46412e-13 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Resource use, fossils | 199.265855 | 199.265855 | -5.68434e-14 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.011023 | 0.011023 | 1.73472e-18 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1.963465 | 1.963465 | 8.88178e-16 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Land use | 43.945159 | 43.945159 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.006269 | 0.006269 | -8.67362e-19 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Particulate matter | 5.00051e-07 | 5.00051e-07 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.017757 | 0.017757 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Acidification | 0.032324 | 0.032324 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.066442 | 0.066442 | -1.38778e-17 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.006055 | 0.006055 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Ozone depletion | 3.05992e-05 | 3.05992e-05 | 0 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.909068 | 0.909068 | -1.11022e-16 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.001484 | 0.001484 | 2.1684e-19 | 匹配 | — |
| m46 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.020052 | 0.020052 | -3.46945e-18 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.00746 | 0.00746 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Climate change (total) | 2.609212 | 2.609212 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.6086e-10 | 3.6086e-10 | 5.16988e-26 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.609212 | 2.609212 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.6086e-10 | 3.6086e-10 | 5.16988e-26 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Resource use, fossils | 71.680916 | 71.680916 | 1.42109e-14 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 5.51812e-09 | 5.51812e-09 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.185038 | 0.185038 | -8.32667e-17 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Land use | 3.932713 | 3.932713 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000134 | 0.000134 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Particulate matter | 3.61361e-08 | 3.61361e-08 | -6.61744e-24 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.003089 | 0.003089 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Acidification | 0.004088 | 0.004088 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.009592 | 0.009592 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000876 | 0.000876 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Ozone depletion | 4.05652e-07 | 4.05652e-07 | 5.29396e-23 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.064594 | 0.064594 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m47 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.00746 | 0.00746 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.013408 | 0.013408 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Climate change (total) | 3.013921 | 3.013921 | -4.44089e-16 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.39387e-10 | 4.39387e-10 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Climate change - fossil | 3.013921 | 3.013921 | -4.44089e-16 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.39387e-10 | 4.39387e-10 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Resource use, fossils | 74.706911 | 74.706911 | 1.42109e-14 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.59908e-09 | 6.59908e-09 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.202896 | 0.202896 | 2.77556e-17 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Land use | 4.221116 | 4.221116 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000154 | 0.000154 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Particulate matter | 4.14441e-08 | 4.14441e-08 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.003989 | 0.003989 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Acidification | 0.004443 | 0.004443 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.010521 | 0.010521 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000961 | 0.000961 | 1.0842e-19 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Ozone depletion | 4.12384e-07 | 4.12384e-07 | 5.29396e-23 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.079242 | 0.079242 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m48 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.013408 | 0.013408 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000108 | 0.000108 | 1.35525e-20 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Climate change (total) | 2.431628 | 2.431628 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.59774e-10 | 2.59774e-10 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.431628 | 2.431628 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.63433e-12 | 5.63433e-12 | -1.61559e-27 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 2.5414e-10 | 2.5414e-10 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.407809 | 0.407809 | 5.55112e-17 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.08459e-10 | 2.08459e-10 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.003556 | 0.003556 | 4.33681e-19 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Land use | 0.291389 | 0.291389 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.36869e-06 | 3.36869e-06 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Particulate matter | 3.84352e-09 | 3.84352e-09 | -8.27181e-25 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001242 | 0.001242 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Acidification | 0.000965 | 0.000965 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.005272 | 0.005272 | -8.67362e-19 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000481 | 0.000481 | -5.42101e-20 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Ozone depletion | 2.20544e-10 | 2.20544e-10 | 5.16988e-26 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.001745 | 0.001745 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 6.9676e-05 | 6.9676e-05 | 0 | 匹配 | — |
| m49 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 3.78487e-05 | 3.78487e-05 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000546 | 0.000546 | -1.0842e-19 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Climate change (total) | 0.627845 | 0.627845 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 8.20107e-11 | 8.20107e-11 | -2.58494e-26 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.627845 | 0.627845 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 8.20107e-11 | 8.20107e-11 | -2.58494e-26 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Resource use, fossils | 8.670191 | 8.670191 | 1.77636e-15 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.92866e-09 | 1.92866e-09 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.099817 | 0.099817 | -4.16334e-17 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Land use | 39.681921 | 39.681921 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 9.07442e-05 | 9.07442e-05 | -1.35525e-20 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Particulate matter | 8.27318e-09 | 8.27318e-09 | -1.65436e-24 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000574 | 0.000574 | -1.0842e-19 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Acidification | 0.000698 | 0.000698 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.002292 | 0.002292 | -4.33681e-19 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000209 | 0.000209 | -2.71051e-20 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Ozone depletion | 3.96975e-08 | 3.96975e-08 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.016472 | 0.016472 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m5 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000546 | 0.000546 | -1.0842e-19 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.012025 | 0.012025 | 1.73472e-18 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Climate change (total) | 12.969798 | 12.969798 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.05068e-09 | 2.05068e-09 | 4.1359e-25 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Climate change - fossil | 12.969798 | 12.969798 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.60117e-09 | 1.60117e-09 | 2.06795e-25 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 4.4951e-10 | 4.4951e-10 | -5.16988e-26 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Resource use, fossils | 115.423456 | 115.423456 | 1.42109e-14 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 5.75908e-08 | 5.75908e-08 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1.128216 | 1.128216 | -6.66134e-16 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Land use | 35.318563 | 35.318563 | -7.10543e-15 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.001982 | 0.001982 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Particulate matter | 4.2459e-07 | 4.2459e-07 | -5.29396e-23 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.014793 | 0.014793 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Acidification | 0.035214 | 0.035214 | -6.93889e-18 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.054094 | 0.054094 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00494 | 0.00494 | -8.67362e-19 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Ozone depletion | 7.08362e-08 | 7.08362e-08 | -1.32349e-23 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.47271 | 0.47271 | 5.55112e-17 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000123 | 0.000123 | 0 | 匹配 | — |
| m50 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.011902 | 0.011902 | 3.46945e-18 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.684986 | 0.684986 | -1.11022e-16 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Climate change (total) | 193.627983 | 193.627983 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.37216e-08 | 2.37216e-08 | 3.30872e-24 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Climate change - fossil | 193.627983 | 193.627983 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.37205e-08 | 2.37205e-08 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.03709e-12 | 1.03709e-12 | 2.01948e-28 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Resource use, fossils | 2300.666079 | 2300.666079 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.239112 | 1.239112 | -2.22045e-16 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Water use (AWARE) | 46.854765 | 46.854765 | 7.10543e-15 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Land use | 743.549788 | 743.549788 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.024236 | 0.024236 | -3.46945e-18 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Particulate matter | 9.67134e-06 | 9.67134e-06 | -1.69407e-21 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.663921 | 0.663921 | -1.11022e-16 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Acidification | 0.650806 | 0.650806 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 2.484638 | 2.484638 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.226795 | 0.226795 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Ozone depletion | 9.08187e-06 | 9.08187e-06 | -1.69407e-21 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 4.3919 | 4.3919 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.010512 | 0.010512 | 0 | 匹配 | — |
| m51 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.674475 | 0.674475 | -1.11022e-16 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000277 | 0.000277 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Climate change (total) | 0.284313 | 0.284313 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.12597e-11 | 4.12597e-11 | 6.46235e-27 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.284313 | 0.284313 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.12597e-11 | 4.12597e-11 | 6.46235e-27 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Resource use, fossils | 2.617577 | 2.617577 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.66528e-15 | 6.66528e-15 | 7.88861e-31 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.024564 | 0.024564 | 6.93889e-18 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Land use | 0.262532 | 0.262532 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.75124e-05 | 2.75124e-05 | 3.38813e-21 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Particulate matter | 7.4359e-09 | 7.4359e-09 | 8.27181e-25 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000248 | 0.000248 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Acidification | 0.000452 | 0.000452 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000941 | 0.000941 | -1.0842e-19 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Eutrophication, marine | 8.59073e-05 | 8.59073e-05 | -1.35525e-20 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Ozone depletion | 1.41786e-10 | 1.41786e-10 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.002378 | 0.002378 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m52 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000277 | 0.000277 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 8.46032e-05 | 8.46032e-05 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Climate change (total) | 0.107999 | 0.107999 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.28458e-11 | 1.28458e-11 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.107999 | 0.107999 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.28458e-11 | 1.28458e-11 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.85024 | 1.85024 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.007355 | 0.007355 | -2.60209e-18 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Land use | 0.095033 | 0.095033 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 5.4516e-07 | 5.4516e-07 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Particulate matter | 1.30432e-10 | 1.30432e-10 | -2.58494e-26 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 8.41925e-05 | 8.41925e-05 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Acidification | 6.03248e-05 | 6.03248e-05 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000347 | 0.000347 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Eutrophication, marine | 3.17113e-05 | 3.17113e-05 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Ozone depletion | 1.29139e-08 | 1.29139e-08 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000118 | 0.000118 | -1.35525e-20 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m53 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 8.46032e-05 | 8.46032e-05 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.05645e-06 | 2.05645e-06 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Climate change (total) | 0.002883 | 0.002883 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.21973e-14 | 3.21973e-14 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.002883 | 0.002883 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.21973e-14 | 3.21973e-14 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.0392 | 0.0392 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.19436e-12 | 4.19436e-12 | 8.07794e-28 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.012896 | 0.012896 | 1.73472e-18 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Land use | 0.556713 | 0.556713 | -1.11022e-16 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 6.6594e-07 | 6.6594e-07 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Particulate matter | 1.704e-12 | 1.704e-12 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 4.08386e-07 | 4.08386e-07 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Acidification | 3.579e-07 | 3.579e-07 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 7.029e-07 | 7.029e-07 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Eutrophication, marine | 6.4185e-08 | 6.4185e-08 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Ozone depletion | 5.016e-11 | 5.016e-11 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 3.078e-07 | 3.078e-07 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m54 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 2.05645e-06 | 2.05645e-06 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Climate change (total) | 0.003301 | 0.003301 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.003301 | 0.003301 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Resource use, fossils | 3.03 | 3.03 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.027917 | 0.027917 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Land use | 0.06955 | 0.06955 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.98e-06 | 1.98e-06 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Particulate matter | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Acidification | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Ozone depletion | 1.824e-09 | 1.824e-09 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.1518 | 0.1518 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m55 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 3.966e-11 | 3.966e-11 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Climate change (total) | 0.0102 | 0.0102 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.57995e-18 | 1.57995e-18 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.0102 | 0.0102 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.57995e-18 | 1.57995e-18 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.125 | 0.125 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.2759e-08 | 1.2759e-08 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.006013 | 0.006013 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Land use | 0.90415 | 0.90415 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.3e-06 | 3.3e-06 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Particulate matter | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Acidification | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Ozone depletion | 5.1e-12 | 5.1e-12 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000285 | 0.000285 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m56 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 3.966e-11 | 3.966e-11 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 1.0576e-11 | 1.0576e-11 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Climate change (total) | 0.0036 | 0.0036 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.2132e-19 | 4.2132e-19 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.0036 | 0.0036 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.2132e-19 | 4.2132e-19 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.045 | 0.045 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.8736e-10 | 4.8736e-10 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Land use | 0.2782 | 0.2782 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.32e-06 | 1.32e-06 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Particulate matter | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Acidification | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Ozone depletion | 1.36e-12 | 1.36e-12 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m57 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.0576e-11 | 1.0576e-11 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.025087 | 0.025087 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Climate change (total) | 8.988596 | 8.988596 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.20311e-09 | 1.20311e-09 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Climate change - fossil | 8.988596 | 8.988596 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.2014e-09 | 1.2014e-09 | 2.06795e-25 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.70815e-12 | 1.70815e-12 | 4.03897e-28 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Resource use, fossils | 98.511137 | 98.511137 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.94447e-08 | 3.94447e-08 | 6.61744e-24 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.696525 | 0.696525 | -1.11022e-16 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Land use | 13.367828 | 13.367828 | -1.77636e-15 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000957 | 0.000957 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Particulate matter | 1.74856e-07 | 1.74856e-07 | -2.64698e-23 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.01067 | 0.01067 | 1.73472e-18 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Acidification | 0.014341 | 0.014341 | 0 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.044368 | 0.044368 | 6.93889e-18 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.003905 | 0.003905 | 4.33681e-19 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Ozone depletion | 2.3755e-07 | 2.3755e-07 | -2.64698e-23 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.331749 | 0.331749 | 5.55112e-17 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.017313 | 0.017313 | 3.46945e-18 | 匹配 | — |
| m58 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.007774 | 0.007774 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000866 | 0.000866 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Climate change (total) | 0.10373 | 0.10373 | 1.38778e-17 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 9.49259e-12 | 9.49259e-12 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.10373 | 0.10373 | 1.38778e-17 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 9.49259e-12 | 9.49259e-12 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.344 | 1.344 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.30016e-12 | 8.30016e-12 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.002044 | 0.002044 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Land use | 0.127972 | 0.127972 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.1088e-06 | 1.1088e-06 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Particulate matter | 4.33352e-09 | 4.33352e-09 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000552 | 0.000552 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Acidification | 0.000378 | 0.000378 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.00192 | 0.00192 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000175 | 0.000175 | -2.71051e-20 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Ozone depletion | 9.3632e-09 | 9.3632e-09 | -1.65436e-24 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 5.7456e-05 | 5.7456e-05 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m59 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000866 | 0.000866 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.004142 | 0.004142 | -8.67362e-19 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Climate change (total) | 0.802737 | 0.802737 | 1.11022e-16 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.29935e-10 | 1.29935e-10 | -2.58494e-26 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.802737 | 0.802737 | 1.11022e-16 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.29935e-10 | 1.29935e-10 | -2.58494e-26 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Resource use, fossils | 11.027592 | 11.027592 | 1.77636e-15 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.51925e-09 | 2.51925e-09 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.113085 | 0.113085 | 8.32667e-17 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Land use | 41.45798 | 41.45798 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000103 | 0.000103 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Particulate matter | 1.07666e-08 | 1.07666e-08 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001134 | 0.001134 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Acidification | 0.0009 | 0.0009 | 1.0842e-19 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.002924 | 0.002924 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000267 | 0.000267 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Ozone depletion | 4.9777e-08 | 4.9777e-08 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.021497 | 0.021497 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m6 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.004142 | 0.004142 | -8.67362e-19 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 5.53452e-05 | 5.53452e-05 | -6.77626e-21 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Climate change (total) | 0.011066 | 0.011066 | 1.73472e-18 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.86551e-13 | 6.86551e-13 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.011066 | 0.011066 | 1.73472e-18 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.86551e-13 | 6.86551e-13 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.13795 | 0.13795 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.096e-12 | 2.096e-12 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.00016 | 0.00016 | -2.71051e-20 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Land use | 0.005175 | 0.005175 | -8.67362e-19 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.023e-07 | 1.023e-07 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Particulate matter | 3.18736e-09 | 3.18736e-09 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000213 | 0.000213 | 2.71051e-20 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Acidification | 0.000196 | 0.000196 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.00087 | 0.00087 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Eutrophication, marine | 7.94688e-05 | 7.94688e-05 | -1.35525e-20 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Ozone depletion | 8.9528e-10 | 8.9528e-10 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 5.301e-06 | 5.301e-06 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m60 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 5.53452e-05 | 5.53452e-05 | -6.77626e-21 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.024198 | 0.024198 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Climate change (total) | 20.64059 | 20.64059 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.84882e-09 | 2.84882e-09 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Climate change - fossil | 20.64059 | 20.64059 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.84882e-09 | 2.84882e-09 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Resource use, fossils | 207.36225 | 207.36225 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 9.78916e-08 | 9.78916e-08 | -1.32349e-23 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1.740127 | 1.740127 | 6.66134e-16 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Land use | 118.106701 | 118.106701 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.001612 | 0.001612 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Particulate matter | 7.39378e-07 | 7.39378e-07 | -1.05879e-22 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.020138 | 0.020138 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Acidification | 0.039072 | 0.039072 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.076264 | 0.076264 | -1.38778e-17 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.006964 | 0.006964 | -8.67362e-19 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Ozone depletion | 1.55356e-07 | 1.55356e-07 | 2.64698e-23 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.820151 | 0.820151 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.005068 | 0.005068 | 0 | 匹配 | — |
| m61 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.01913 | 0.01913 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.006969 | 0.006969 | 1.73472e-18 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Climate change (total) | 7.280079 | 7.280079 | -1.77636e-15 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 9.91993e-10 | 9.91993e-10 | 2.06795e-25 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Climate change - fossil | 7.280079 | 7.280079 | -1.77636e-15 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 9.91993e-10 | 9.91993e-10 | 2.06795e-25 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Resource use, fossils | 71.81187 | 71.81187 | 1.42109e-14 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.96016e-08 | 2.96016e-08 | -6.61744e-24 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.552706 | 0.552706 | 3.33067e-16 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Land use | 53.109531 | 53.109531 | -7.10543e-15 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000518 | 0.000518 | -1.0842e-19 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Particulate matter | 2.96345e-07 | 2.96345e-07 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.007449 | 0.007449 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Acidification | 0.014949 | 0.014949 | 1.73472e-18 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.028134 | 0.028134 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.002569 | 0.002569 | 4.33681e-19 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Ozone depletion | 5.4433e-08 | 5.4433e-08 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.264164 | 0.264164 | 5.55112e-17 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.00031 | 0.00031 | 0 | 匹配 | — |
| m62 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.006659 | 0.006659 | 1.73472e-18 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.015758 | 0.015758 | -3.46945e-18 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Climate change (total) | 7.111595 | 7.111595 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.04521e-09 | 1.04521e-09 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Climate change - fossil | 7.111595 | 7.111595 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.04521e-09 | 1.04521e-09 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Resource use, fossils | 80.397952 | 80.397952 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.92181e-08 | 2.92181e-08 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.557884 | 0.557884 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Land use | 49.458171 | 49.458171 | 7.10543e-15 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000521 | 0.000521 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Particulate matter | 2.8346e-07 | 2.8346e-07 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.008333 | 0.008333 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Acidification | 0.014731 | 0.014731 | -1.73472e-18 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.027687 | 0.027687 | -3.46945e-18 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.002528 | 0.002528 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Ozone depletion | 1.17814e-07 | 1.17814e-07 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.271083 | 0.271083 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000554 | 0.000554 | 0 | 匹配 | — |
| m63 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.015203 | 0.015203 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000797 | 0.000797 | 1.0842e-19 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Climate change (total) | 1.081534 | 1.081534 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.19694e-10 | 1.19694e-10 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.081534 | 1.081534 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.19694e-10 | 1.19694e-10 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Resource use, fossils | 12.492984 | 12.492984 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.735e-09 | 2.735e-09 | -4.1359e-25 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.062464 | 0.062464 | 1.38778e-17 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Land use | 2.481664 | 2.481664 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 4.77689e-05 | 4.77689e-05 | -1.35525e-20 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Particulate matter | 5.80781e-08 | 5.80781e-08 | 6.61744e-24 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001879 | 0.001879 | 2.1684e-19 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Acidification | 0.002743 | 0.002743 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.007515 | 0.007515 | 1.73472e-18 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000686 | 0.000686 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Ozone depletion | 5.4505e-08 | 5.4505e-08 | -6.61744e-24 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.028893 | 0.028893 | -3.46945e-18 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m64 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000797 | 0.000797 | 1.0842e-19 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.002339 | 0.002339 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Climate change (total) | 2.270771 | 2.270771 | -4.44089e-16 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.9737e-10 | 2.9737e-10 | -5.16988e-26 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.270771 | 2.270771 | -4.44089e-16 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.9737e-10 | 2.9737e-10 | -5.16988e-26 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Resource use, fossils | 20.396311 | 20.396311 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.78741e-07 | 2.78741e-07 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.082596 | 0.082596 | 1.38778e-17 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Land use | 6.067355 | 6.067355 | 8.88178e-16 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000343 | 0.000343 | -5.42101e-20 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Particulate matter | 1.35552e-07 | 1.35552e-07 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002747 | 0.002747 | -4.33681e-19 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Acidification | 0.005058 | 0.005058 | -8.67362e-19 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.010387 | 0.010387 | -1.73472e-18 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000949 | 0.000949 | -1.0842e-19 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Ozone depletion | 1.56182e-08 | 1.56182e-08 | -3.30872e-24 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.019228 | 0.019228 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m65 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.002339 | 0.002339 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000463 | 0.000463 | -5.42101e-20 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Climate change (total) | 0.63927 | 0.63927 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.9091e-11 | 6.9091e-11 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.63927 | 0.63927 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.9091e-11 | 6.9091e-11 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Resource use, fossils | 5.757156 | 5.757156 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.57386e-09 | 2.57386e-09 | 8.27181e-25 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.057591 | 0.057591 | -1.38778e-17 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Land use | 2.974105 | 2.974105 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000123 | 0.000123 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Particulate matter | 4.38521e-08 | 4.38521e-08 | 6.61744e-24 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000872 | 0.000872 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Acidification | 0.001391 | 0.001391 | 2.1684e-19 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.00344 | 0.00344 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000314 | 0.000314 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Ozone depletion | 1.23656e-08 | 1.23656e-08 | 1.65436e-24 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.02161 | 0.02161 | -6.93889e-18 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m66 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000463 | 0.000463 | -5.42101e-20 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.010386 | 0.010386 | -1.73472e-18 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Climate change (total) | 4.850845 | 4.850845 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.53422e-10 | 6.53422e-10 | 1.03398e-25 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Climate change - fossil | 4.850845 | 4.850845 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.53422e-10 | 6.53422e-10 | 1.03398e-25 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Resource use, fossils | 51.862196 | 51.862196 | -7.10543e-15 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.002196 | 0.002196 | -4.33681e-19 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.736497 | 0.736497 | -7.77156e-16 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Land use | 40.209816 | 40.209816 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.003019 | 0.003019 | -4.33681e-19 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Particulate matter | 2.50628e-07 | 2.50628e-07 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.009775 | 0.009775 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Acidification | 0.021616 | 0.021616 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.033794 | 0.033794 | 0 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.003086 | 0.003086 | 4.33681e-19 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Ozone depletion | 8.99464e-08 | 8.99464e-08 | 2.64698e-23 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.188127 | 0.188127 | -2.77556e-17 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.03435e-05 | 1.03435e-05 | 1.69407e-21 | 匹配 | — |
| m67 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.010376 | 0.010376 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 2.91302e-06 | 2.91302e-06 | -8.47033e-22 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Climate change (total) | 0.003032 | 0.003032 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.33405e-13 | 4.33405e-13 | -5.04871e-29 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.003032 | 0.003032 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.33405e-13 | 4.33405e-13 | -5.04871e-29 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.031165 | 0.031165 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.91618e-11 | 1.91618e-11 | 3.23117e-27 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.000432 | 0.000432 | 4.22839e-18 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Land use | 0.006222 | 0.006222 | -8.67362e-19 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 2.95211e-07 | 2.95211e-07 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Particulate matter | 8.26259e-11 | 8.26259e-11 | 1.29247e-26 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 2.63894e-06 | 2.63894e-06 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Acidification | 4.72735e-06 | 4.72735e-06 | 1.69407e-21 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 1.0041e-05 | 1.0041e-05 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Eutrophication, marine | 9.16889e-07 | 9.16889e-07 | 1.05879e-22 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Ozone depletion | 1.05834e-11 | 1.05834e-11 | 1.61559e-27 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.00016 | 0.00016 | -2.71051e-20 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m68 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 2.91302e-06 | 2.91302e-06 | -8.47033e-22 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.0005 | 0.0005 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Climate change (total) | 1.014175 | 1.014175 | 2.22045e-16 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 7.67313e-11 | 7.67313e-11 | -1.29247e-26 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.014175 | 1.014175 | 2.22045e-16 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 7.67313e-11 | 7.67313e-11 | -1.29247e-26 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Resource use, fossils | 5.363897 | 5.363897 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.28605e-09 | 3.28605e-09 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.05565 | 0.05565 | -6.93889e-18 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Land use | 1.187062 | 1.187062 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000183 | 0.000183 | 2.71051e-20 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Particulate matter | 2.03946e-08 | 2.03946e-08 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000485 | 0.000485 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Acidification | 0.000835 | 0.000835 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.00186 | 0.00186 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00017 | 0.00017 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Ozone depletion | 1.81494e-09 | 1.81494e-09 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.027462 | 0.027462 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m69 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.0005 | 0.0005 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.010188 | 0.010188 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Climate change (total) | 4.331952 | 4.331952 | 8.88178e-16 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 5.78378e-10 | 5.78378e-10 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Climate change - fossil | 4.331952 | 4.331952 | 8.88178e-16 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.78378e-10 | 5.78378e-10 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Resource use, fossils | 45.972232 | 45.972232 | -7.10543e-15 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.001425 | 0.001425 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.703174 | 0.703174 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Land use | 41.25608 | 41.25608 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.003109 | 0.003109 | 4.33681e-19 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Particulate matter | 2.45767e-07 | 2.45767e-07 | -5.29396e-23 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.009617 | 0.009617 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Acidification | 0.02161 | 0.02161 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.032996 | 0.032996 | 6.93889e-18 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.003013 | 0.003013 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Ozone depletion | 8.38283e-08 | 8.38283e-08 | -2.64698e-23 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.150871 | 0.150871 | 2.77556e-17 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m7 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.010188 | 0.010188 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000833 | 0.000833 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Climate change (total) | 0.348309 | 0.348309 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.76659e-11 | 3.76659e-11 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.348309 | 0.348309 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.76659e-11 | 3.76659e-11 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Resource use, fossils | 3.84342 | 3.84342 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 7.58499e-09 | 7.58499e-09 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.014636 | 0.014636 | -6.93889e-18 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Land use | 49.104118 | 49.104118 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.92575e-05 | 1.92575e-05 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Particulate matter | 1.16495e-08 | 1.16495e-08 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000725 | 0.000725 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Acidification | 0.000682 | 0.000682 | -1.0842e-19 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.002697 | 0.002697 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000246 | 0.000246 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Ozone depletion | 1.69948e-08 | 1.69948e-08 | 3.30872e-24 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.005759 | 0.005759 | -8.67362e-19 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m70 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000833 | 0.000833 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.003672 | 0.003672 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Climate change (total) | 2.960838 | 2.960838 | 8.88178e-16 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 4.18594e-10 | 4.18594e-10 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.960838 | 2.960838 | 8.88178e-16 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 4.18594e-10 | 4.18594e-10 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Resource use, fossils | 30.332314 | 30.332314 | 3.55271e-15 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.000565 | 0.000565 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.354338 | 0.354338 | 1.11022e-16 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Land use | 16.250259 | 16.250259 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000978 | 0.000978 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Particulate matter | 1.28131e-07 | 1.28131e-07 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.003809 | 0.003809 | 4.33681e-19 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Acidification | 0.011725 | 0.011725 | 1.73472e-18 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.012882 | 0.012882 | 3.46945e-18 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.001176 | 0.001176 | 2.1684e-19 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Ozone depletion | 1.88619e-08 | 1.88619e-08 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.130962 | 0.130962 | -2.77556e-17 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m71 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.003672 | 0.003672 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.02016 | 0.02016 | -3.46945e-18 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Climate change (total) | 14.321544 | 14.321544 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.2972e-09 | 2.2972e-09 | 4.1359e-25 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Climate change - fossil | 14.321544 | 14.321544 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.82971e-09 | 1.82971e-09 | -2.06795e-25 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 4.67491e-10 | 4.67491e-10 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Resource use, fossils | 129.859817 | 129.859817 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.40061e-08 | 6.40061e-08 | 1.32349e-23 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1.265998 | 1.265998 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Land use | 38.109336 | 38.109336 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.002125 | 0.002125 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Particulate matter | 5.29889e-07 | 5.29889e-07 | -1.05879e-22 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.016921 | 0.016921 | 3.46945e-18 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Acidification | 0.037759 | 0.037759 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.059117 | 0.059117 | 6.93889e-18 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.005398 | 0.005398 | 8.67362e-19 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Ozone depletion | 9.78286e-08 | 9.78286e-08 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.52618 | 0.52618 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000128 | 0.000128 | 0 | 匹配 | — |
| m72 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.020032 | 0.020032 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.027719 | 0.027719 | 3.46945e-18 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Climate change (total) | 10.868808 | 10.868808 | 1.77636e-15 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.8153e-09 | 1.8153e-09 | -2.06795e-25 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Climate change - fossil | 10.868808 | 10.868808 | 1.77636e-15 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.48716e-09 | 1.48716e-09 | 2.06795e-25 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 3.28142e-10 | 3.28142e-10 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Resource use, fossils | 105.423967 | 105.423967 | -1.42109e-14 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.92719e-08 | 4.92719e-08 | 6.61744e-24 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.959862 | 0.959862 | 5.55112e-16 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Land use | 28.543009 | 28.543009 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.001564 | 0.001564 | -2.1684e-19 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Particulate matter | 3.4321e-07 | 3.4321e-07 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.014145 | 0.014145 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Acidification | 0.027984 | 0.027984 | 3.46945e-18 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.044447 | 0.044447 | 0 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.004059 | 0.004059 | 8.67362e-19 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Ozone depletion | 1.17204e-07 | 1.17204e-07 | 1.32349e-23 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.405902 | 0.405902 | -5.55112e-17 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 8.99648e-05 | 8.99648e-05 | -1.35525e-20 | 匹配 | — |
| m73 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.027629 | 0.027629 | 3.46945e-18 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.008047 | 0.008047 | -1.73472e-18 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Climate change (total) | 4.171744 | 4.171744 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 5.67624e-10 | 5.67624e-10 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Climate change - fossil | 4.171744 | 4.171744 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.67624e-10 | 5.67624e-10 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Resource use, fossils | 44.209599 | 44.209599 | 7.10543e-15 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.001098 | 0.001098 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.6025 | 0.6025 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Land use | 32.368385 | 32.368385 | 7.10543e-15 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.002328 | 0.002328 | -4.33681e-19 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Particulate matter | 2.08582e-07 | 2.08582e-07 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.007728 | 0.007728 | 8.67362e-19 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Acidification | 0.018355 | 0.018355 | 3.46945e-18 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.026584 | 0.026584 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.002427 | 0.002427 | 4.33681e-19 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Ozone depletion | 6.837e-08 | 6.837e-08 | 1.32349e-23 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.158828 | 0.158828 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m74 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.008047 | 0.008047 | -1.73472e-18 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.010063 | 0.010063 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Climate change (total) | 9.069465 | 9.069465 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.49816e-09 | 1.49816e-09 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Climate change - fossil | 9.069465 | 9.069465 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.49816e-09 | 1.49816e-09 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Resource use, fossils | 114.544681 | 114.544681 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.95682e-08 | 4.95682e-08 | 6.61744e-24 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.863286 | 0.863286 | 6.66134e-16 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Land use | 16.740428 | 16.740428 | -3.55271e-15 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000837 | 0.000837 | -2.1684e-19 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Particulate matter | 3.42377e-07 | 3.42377e-07 | -5.29396e-23 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.008485 | 0.008485 | 1.73472e-18 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Acidification | 0.016837 | 0.016837 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.031731 | 0.031731 | 6.93889e-18 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.002898 | 0.002898 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Ozone depletion | 1.04581e-07 | 1.04581e-07 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.415529 | 0.415529 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m75 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.010063 | 0.010063 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 6.46966e-05 | 6.46966e-05 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Climate change (total) | 0.083992 | 0.083992 | 1.38778e-17 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 9.82326e-12 | 9.82326e-12 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.083992 | 0.083992 | 1.38778e-17 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 9.82326e-12 | 9.82326e-12 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Resource use, fossils | 2.170697 | 2.170697 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 7.36884e-10 | 7.36884e-10 | -1.03398e-25 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.012869 | 0.012869 | 8.67362e-18 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Land use | 0.142074 | 0.142074 | 2.77556e-17 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.09665e-06 | 1.09665e-06 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Particulate matter | 9.97421e-11 | 9.97421e-11 | 1.29247e-26 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 6.43825e-05 | 6.43825e-05 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Acidification | 4.61307e-05 | 4.61307e-05 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000266 | 0.000266 | 5.42101e-20 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Eutrophication, marine | 2.42498e-05 | 2.42498e-05 | -3.38813e-21 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Ozone depletion | 1.03263e-08 | 1.03263e-08 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.037611 | 0.037611 | 6.93889e-18 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m76 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 6.46966e-05 | 6.46966e-05 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 5.87532e-05 | 5.87532e-05 | -6.77626e-21 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Climate change (total) | 0.067982 | 0.067982 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 8.76956e-12 | 8.76956e-12 | -1.61559e-27 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.067982 | 0.067982 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 8.76956e-12 | 8.76956e-12 | -1.61559e-27 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.589798 | 1.589798 | -2.22045e-16 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.60599e-09 | 1.60599e-09 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.014762 | 0.014762 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Land use | 0.314148 | 0.314148 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 5.24219e-06 | 5.24219e-06 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Particulate matter | 1.07987e-09 | 1.07987e-09 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 5.43301e-05 | 5.43301e-05 | -6.77626e-21 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Acidification | 7.77101e-05 | 7.77101e-05 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000212 | 0.000212 | 2.71051e-20 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Eutrophication, marine | 1.93951e-05 | 1.93951e-05 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Ozone depletion | 3.446e-09 | 3.446e-09 | -4.1359e-25 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.038874 | 0.038874 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m77 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 5.87532e-05 | 5.87532e-05 | -6.77626e-21 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 8.35985e-05 | 8.35985e-05 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Climate change (total) | 0.097392 | 0.097392 | 1.38778e-17 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.25473e-11 | 1.25473e-11 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.097392 | 0.097392 | 1.38778e-17 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.25473e-11 | 1.25473e-11 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Resource use, fossils | 1.872945 | 1.872945 | -2.22045e-16 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 9.90249e-10 | 9.90249e-10 | -4.1359e-25 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.014015 | 0.014015 | -8.67362e-18 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Land use | 0.233504 | 0.233504 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 5.48343e-06 | 5.48343e-06 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Particulate matter | 1.25469e-09 | 1.25469e-09 | 2.06795e-25 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 7.86377e-05 | 7.86377e-05 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Acidification | 0.0001 | 0.0001 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.000311 | 0.000311 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Eutrophication, marine | 2.84117e-05 | 2.84117e-05 | -3.38813e-21 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Ozone depletion | 6.32653e-09 | 6.32653e-09 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.029687 | 0.029687 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m78 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 8.35985e-05 | 8.35985e-05 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.00369 | 0.00369 | -4.33681e-19 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Climate change (total) | 2.553177 | 2.553177 | 8.88178e-16 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.35712e-10 | 3.35712e-10 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.553177 | 2.553177 | 8.88178e-16 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.35712e-10 | 3.35712e-10 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Resource use, fossils | 24.298962 | 24.298962 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.56882e-05 | 2.56882e-05 | -6.77626e-21 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.122102 | 0.122102 | 1.38778e-17 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Land use | 6.823236 | 6.823236 | 8.88178e-16 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000384 | 0.000384 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Particulate matter | 1.38589e-07 | 1.38589e-07 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.003025 | 0.003025 | 4.33681e-19 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Acidification | 0.00564 | 0.00564 | -8.67362e-19 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.011416 | 0.011416 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.001042 | 0.001042 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Ozone depletion | 3.13943e-08 | 3.13943e-08 | 6.61744e-24 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.030967 | 0.030967 | 0 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.001072 | 0.001072 | 2.1684e-19 | 匹配 | — |
| m79 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.002618 | 0.002618 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000344 | 0.000344 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Climate change (total) | 0.876109 | 0.876109 | 1.11022e-16 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 5.11782e-11 | 5.11782e-11 | -6.46235e-27 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.876109 | 0.876109 | 1.11022e-16 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.11782e-11 | 5.11782e-11 | -6.46235e-27 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Resource use, fossils | 3.420527 | 3.420527 | -4.44089e-16 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 3.69687e-10 | 3.69687e-10 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.007238 | 0.007238 | 3.46945e-18 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Land use | 1.925027 | 1.925027 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 1.36988e-05 | 1.36988e-05 | 1.69407e-21 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Particulate matter | 5.10662e-08 | 5.10662e-08 | -6.61744e-24 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000671 | 0.000671 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Acidification | 0.001369 | 0.001369 | 2.1684e-19 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.002568 | 0.002568 | -4.33681e-19 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000235 | 0.000235 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Ozone depletion | 3.51317e-10 | 3.51317e-10 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.003191 | 0.003191 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m8 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000344 | 0.000344 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.013355 | 0.013355 | 1.73472e-18 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Climate change (total) | 8.065149 | 8.065149 | 1.77636e-15 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.06062e-09 | 1.06062e-09 | 2.06795e-25 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Climate change - fossil | 8.065149 | 8.065149 | 1.77636e-15 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.06011e-09 | 1.06011e-09 | 4.1359e-25 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 5.12444e-13 | 5.12444e-13 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Resource use, fossils | 83.918572 | 83.918572 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 6.57716e-07 | 6.57716e-07 | 1.05879e-22 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1.552029 | 1.552029 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Land use | 18.555955 | 18.555955 | 3.55271e-15 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000765 | 0.000765 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Particulate matter | 2.41316e-07 | 2.41316e-07 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.008659 | 0.008659 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Acidification | 0.014595 | 0.014595 | 1.73472e-18 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.033526 | 0.033526 | 6.93889e-18 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.003017 | 0.003017 | 4.33681e-19 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Ozone depletion | 1.49051e-07 | 1.49051e-07 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.262217 | 0.262217 | -5.55112e-17 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.005194 | 0.005194 | 0 | 匹配 | — |
| m80 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.008161 | 0.008161 | 3.46945e-18 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.234816 | 0.234816 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Climate change (total) | 75.850599 | 75.850599 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.19994e-08 | 1.19994e-08 | -1.65436e-24 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Climate change - fossil | 75.850599 | 75.850599 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.14724e-08 | 1.14724e-08 | -1.65436e-24 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 5.26992e-10 | 5.26992e-10 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Resource use, fossils | 834.149294 | 834.149294 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.000515 | 0.000515 | 1.0842e-19 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Water use (AWARE) | 9.607734 | 9.607734 | 1.77636e-15 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Land use | 159.22122 | 159.22122 | 2.84217e-14 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.008456 | 0.008456 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Particulate matter | 2.18519e-06 | 2.18519e-06 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.093239 | 0.093239 | 1.38778e-17 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Acidification | 0.141997 | 0.141997 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.28747 | 0.28747 | 5.55112e-17 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.026163 | 0.026163 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Ozone depletion | 1.55398e-06 | 1.55398e-06 | -2.11758e-22 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 1.990326 | 1.990326 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.010582 | 0.010582 | 0 | 匹配 | — |
| m81 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.224233 | 0.224233 | 2.77556e-17 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.002107 | 0.002107 | -4.33681e-19 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Climate change (total) | 1.103559 | 1.103559 | -2.22045e-16 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.48648e-10 | 1.48648e-10 | -2.58494e-26 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.103559 | 1.103559 | -2.22045e-16 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.35433e-10 | 1.35433e-10 | -2.58494e-26 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.32153e-11 | 1.32153e-11 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Resource use, fossils | 11.503485 | 11.503485 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 4.56665e-09 | 4.56665e-09 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.117294 | 0.117294 | -2.77556e-17 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Land use | 1.616133 | 1.616133 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 7.16714e-05 | 7.16714e-05 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Particulate matter | 1.99078e-08 | 1.99078e-08 | -3.30872e-24 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000991 | 0.000991 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Acidification | 0.00134 | 0.00134 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.003587 | 0.003587 | 8.67362e-19 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000328 | 0.000328 | 5.42101e-20 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Ozone depletion | 3.08703e-08 | 3.08703e-08 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.03842 | 0.03842 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000583 | 0.000583 | 0 | 匹配 | — |
| m82 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.001524 | 0.001524 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.018882 | 0.018882 | 3.46945e-18 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Climate change (total) | 5.627209 | 5.627209 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 8.83968e-10 | 8.83968e-10 | 1.03398e-25 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Climate change - fossil | 5.627209 | 5.627209 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 8.03914e-10 | 8.03914e-10 | 1.03398e-25 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 8.00541e-11 | 8.00541e-11 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Resource use, fossils | 84.035929 | 84.035929 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 9.31982e-08 | 9.31982e-08 | 2.64698e-23 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.536927 | 0.536927 | -3.33067e-16 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Land use | 9.44696 | 9.44696 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000381 | 0.000381 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Particulate matter | 1.14364e-07 | 1.14364e-07 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.006643 | 0.006643 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Acidification | 0.008138 | 0.008138 | 1.73472e-18 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.019368 | 0.019368 | -3.46945e-18 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.001769 | 0.001769 | -2.1684e-19 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Ozone depletion | 3.28897e-07 | 3.28897e-07 | 0 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.181499 | 0.181499 | 2.77556e-17 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 2.19479e-05 | 2.19479e-05 | -3.38813e-21 | 匹配 | — |
| m83 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.01886 | 0.01886 | 3.46945e-18 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.010002 | 0.010002 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Climate change (total) | 2.218253 | 2.218253 | 4.44089e-16 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.39286e-10 | 3.39286e-10 | -5.16988e-26 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.218253 | 2.218253 | 4.44089e-16 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.39286e-10 | 3.39286e-10 | -5.16988e-26 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Resource use, fossils | 44.509953 | 44.509953 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.39322e-09 | 8.39322e-09 | -1.65436e-24 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.209589 | 0.209589 | 8.32667e-17 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Land use | 3.841906 | 3.841906 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000148 | 0.000148 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Particulate matter | 4.00245e-08 | 4.00245e-08 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002821 | 0.002821 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Acidification | 0.003353 | 0.003353 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.007868 | 0.007868 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000718 | 0.000718 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Ozone depletion | 2.07592e-07 | 2.07592e-07 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.071504 | 0.071504 | 1.38778e-17 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.001283 | 0.001283 | 0 | 匹配 | — |
| m84 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.00872 | 0.00872 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 1.41749 | 1.41749 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Climate change (total) | 1051.867727 | 1051.867727 | 2.27374e-13 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.5479e-07 | 1.5479e-07 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Climate change - fossil | 1051.867727 | 1051.867727 | 2.27374e-13 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.35154e-07 | 1.35154e-07 | 2.64698e-23 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.9636e-08 | 1.9636e-08 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Resource use, fossils | 9926.879617 | 9926.879617 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.124672 | 0.124672 | -1.38778e-17 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Water use (AWARE) | 97.325672 | 97.325672 | -8.52651e-14 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Land use | 2998.194709 | 2998.194709 | 9.09495e-13 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.212774 | 0.212774 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Particulate matter | 3.68854e-05 | 3.68854e-05 | -6.77626e-21 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 1.196128 | 1.196128 | -2.22045e-16 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Acidification | 2.516889 | 2.516889 | -4.44089e-16 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 4.25115 | 4.25115 | -8.88178e-16 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.388073 | 0.388073 | -5.55112e-17 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Ozone depletion | 0.000298 | 0.000298 | -1.0842e-19 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 39.881551 | 39.881551 | 0 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.026535 | 0.026535 | -6.93889e-18 | 匹配 | — |
| m85 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 1.390954 | 1.390954 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.009807 | 0.009807 | 1.73472e-18 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Climate change (total) | 0.867899 | 0.867899 | 1.11022e-16 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.44754e-10 | 1.44754e-10 | 2.58494e-26 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.867899 | 0.867899 | 1.11022e-16 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.44356e-10 | 1.44356e-10 | 2.58494e-26 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 3.9786e-13 | 3.9786e-13 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Resource use, fossils | 12.188286 | 12.188286 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.43205e-09 | 8.43205e-09 | -1.65436e-24 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.049502 | 0.049502 | 1.38778e-17 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Land use | 88.443212 | 88.443212 | 1.42109e-14 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 4.91595e-05 | 4.91595e-05 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Particulate matter | 1.9412e-08 | 1.9412e-08 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.001698 | 0.001698 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Acidification | 0.001486 | 0.001486 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.004874 | 0.004874 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000411 | 0.000411 | -5.42101e-20 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Ozone depletion | 5.04055e-08 | 5.04055e-08 | -6.61744e-24 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.020691 | 0.020691 | 0 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.004033 | 0.004033 | 8.67362e-19 | 匹配 | — |
| m86 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.005774 | 0.005774 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.000973 | 0.000973 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Climate change (total) | 0.384427 | 0.384427 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 5.25344e-11 | 5.25344e-11 | 6.46235e-27 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.384427 | 0.384427 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 5.25344e-11 | 5.25344e-11 | 6.46235e-27 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Resource use, fossils | 5.48541 | 5.48541 | -8.88178e-16 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.54895e-05 | 8.54895e-05 | -1.35525e-20 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.05382 | 0.05382 | -8.32667e-17 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Land use | 2.683775 | 2.683775 | 4.44089e-16 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000195 | 0.000195 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Particulate matter | 1.69096e-08 | 1.69096e-08 | 3.30872e-24 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.000719 | 0.000719 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Acidification | 0.001489 | 0.001489 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.002423 | 0.002423 | -4.33681e-19 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.000221 | 0.000221 | -2.71051e-20 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Ozone depletion | 1.83757e-08 | 1.83757e-08 | 3.30872e-24 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.013114 | 0.013114 | -3.46945e-18 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.92389e-05 | 1.92389e-05 | 0 | 匹配 | — |
| m87 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.000954 | 0.000954 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 4.1643e-11 | 4.1643e-11 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Climate change (total) | 0.01071 | 0.01071 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 1.65895e-18 | 1.65895e-18 | 1.92593e-34 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Climate change - fossil | 0.01071 | 0.01071 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 1.65895e-18 | 1.65895e-18 | 1.92593e-34 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Resource use, fossils | 0.13125 | 0.13125 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.33969e-08 | 1.3397e-08 | -1.65436e-24 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.006314 | 0.006314 | -8.67362e-19 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Land use | 0.949357 | 0.949357 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.465e-06 | 3.465e-06 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Particulate matter | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Acidification | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Ozone depletion | 5.355e-12 | 5.355e-12 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.000299 | 0.000299 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m88 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 4.1643e-11 | 4.1643e-11 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.00462 | 0.00462 | -8.67362e-19 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Climate change (total) | 4.884703 | 4.884703 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 6.74786e-10 | 6.74786e-10 | -2.06795e-25 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Climate change - fossil | 4.884703 | 4.884703 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 6.60536e-10 | 6.60536e-10 | -2.06795e-25 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 1.42501e-11 | 1.42501e-11 | 1.61559e-27 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Resource use, fossils | 47.82347 | 47.82347 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 8.97388e-05 | 8.97388e-05 | 1.35525e-20 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.35954 | 0.35954 | -2.22045e-16 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Land use | 7.830565 | 7.830565 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000383 | 0.000383 | 1.0842e-19 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Particulate matter | 2.29787e-07 | 2.29787e-07 | -7.94093e-23 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.006072 | 0.006072 | 8.67362e-19 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Acidification | 0.010149 | 0.010149 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.023667 | 0.023667 | 3.46945e-18 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00216 | 0.00216 | 0 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Ozone depletion | 4.12642e-08 | 4.12642e-08 | 6.61744e-24 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.154072 | 0.154072 | 2.77556e-17 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0.000189 | 0.000189 | 2.71051e-20 | 匹配 | — |
| m89 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.004431 | 0.004431 | -8.67362e-19 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.01245 | 0.01245 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Climate change (total) | 2.497152 | 2.497152 | -4.44089e-16 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 3.29715e-10 | 3.29715e-10 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Climate change - fossil | 2.497152 | 2.497152 | -4.44089e-16 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 3.29715e-10 | 3.29715e-10 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Resource use, fossils | 54.396311 | 54.396311 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 5.04968e-09 | 5.04968e-09 | 1.65436e-24 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.146915 | 0.146915 | 2.77556e-17 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Land use | 3.382988 | 3.382988 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.000107 | 0.000107 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Particulate matter | 2.87375e-08 | 2.87375e-08 | -3.30872e-24 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.00317 | 0.00317 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Acidification | 0.003172 | 0.003172 | -4.33681e-19 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.007446 | 0.007446 | -8.67362e-19 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00068 | 0.00068 | -1.0842e-19 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Ozone depletion | 3.05123e-07 | 3.05123e-07 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.04417 | 0.04417 | -6.93889e-18 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m9 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.01245 | 0.01245 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 29.902556 | 29.902556 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Climate change (total) | 17072.619522 | 17072.619522 | 7.27596e-12 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.38916e-06 | 2.38916e-06 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Climate change - fossil | 17072.619522 | 17072.619522 | 7.27596e-12 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.38916e-06 | 2.38916e-06 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Resource use, fossils | 211746.771342 | 211746.771342 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 1.032227 | 1.032227 | 2.22045e-16 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Water use (AWARE) | 1406.605477 | 1406.605477 | -1.13687e-12 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Land use | 70423.659913 | 70423.659913 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 3.987717 | 3.987717 | -4.44089e-16 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Particulate matter | 0.000801 | 0.000801 | 1.0842e-19 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 23.201622 | 23.201622 | -3.55271e-15 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Acidification | 43.387376 | 43.387376 | 7.10543e-15 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 81.757143 | 81.757143 | -1.42109e-14 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Eutrophication, marine | 7.465617 | 7.465617 | -8.88178e-16 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Ozone depletion | 0.000463 | 0.000463 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 437.845324 | 437.845324 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m90 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 29.902556 | 29.902556 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.008869 | 0.008869 | 1.73472e-18 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Climate change (total) | 1.077582 | 1.077582 | -2.22045e-16 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 2.25538e-10 | 2.25538e-10 | -2.58494e-26 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Climate change - fossil | 1.077582 | 1.077582 | -2.22045e-16 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 2.25538e-10 | 2.25538e-10 | -2.58494e-26 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Resource use, fossils | 52.190373 | 52.190373 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 2.05378e-09 | 2.05378e-09 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.096071 | 0.096071 | -1.38778e-17 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Land use | 2.374252 | 2.374252 | 4.44089e-16 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 6.2034e-05 | 6.2034e-05 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Particulate matter | 1.59637e-08 | 1.59637e-08 | -3.30872e-24 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.002099 | 0.002099 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Acidification | 0.002166 | 0.002166 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.004594 | 0.004594 | 8.67362e-19 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.00042 | 0.00042 | 5.42101e-20 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Ozone depletion | 2.9115e-07 | 2.9115e-07 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.019024 | 0.019024 | -3.46945e-18 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 0 | 0 | 0 | 匹配 | — |
| m91 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.008869 | 0.008869 | 1.73472e-18 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater | 0.006592 | 0.006592 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Climate change (total) | 5.43988 | 5.43988 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer | 7.82445e-10 | 7.82445e-10 | 1.03398e-25 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Climate change - fossil | 5.43988 | 5.43988 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - organics | 7.15019e-10 | 7.15019e-10 | 1.03398e-25 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Human toxicity, non-cancer - inorganics | 6.74265e-11 | 6.74265e-11 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Resource use, fossils | 53.915618 | 53.915618 | 7.10543e-15 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Resource use, minerals and metals | 0.000257 | 0.000257 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Water use (AWARE) | 0.482395 | 0.482395 | 5.55112e-17 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Land use | 19.054281 | 19.054281 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Eutrophication, freshwater | 0.001191 | 0.001191 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Particulate matter | 2.23566e-07 | 2.23566e-07 | 5.29396e-23 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Photochemical ozone formation, human health | 0.00682 | 0.00682 | -8.67362e-19 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Acidification | 0.014338 | 0.014338 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Eutrophication, terrestrial | 0.024821 | 0.024821 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Eutrophication, marine | 0.002266 | 0.002266 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Ozone depletion | 5.97848e-08 | 5.97848e-08 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Ionising radiation, human health | 0.17547 | 0.17547 | -2.77556e-17 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - inorganics | 1.84859e-05 | 1.84859e-05 | 0 | 匹配 | — |
| m92 | sys-s-pv-plant-1kwh | Ecotoxicity, freshwater - organics | 0.006574 | 0.006574 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.038784 | 0.038784 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Climate change (total) | 40.602985 | 40.602985 | -7.10543e-15 | 匹配 | — |
| m93 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Human toxicity, non-cancer | 5.65648e-09 | 5.65648e-09 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Climate change - fossil | 40.602985 | 40.602985 | -7.10543e-15 | 匹配 | — |
| m93 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 5.65648e-09 | 5.65648e-09 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Resource use, fossils | 392.170394 | 392.170394 | 5.68434e-14 | 匹配 | — |
| m93 | prod-a-neg9r28 | Resource use, minerals and metals | 2.92041e-07 | 2.92041e-07 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Water use (AWARE) | 4.268237 | 4.268237 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Land use | 197.968406 | 197.968406 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Eutrophication, freshwater | 0.003481 | 0.003481 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Particulate matter | 1.27675e-06 | 1.27675e-06 | 2.11758e-22 | 匹配 | — |
| m93 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.037719 | 0.037719 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Acidification | 0.070972 | 0.070972 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.143096 | 0.143096 | -2.77556e-17 | 匹配 | — |
| m93 | prod-a-neg9r28 | Eutrophication, marine | 0.013067 | 0.013067 | -1.73472e-18 | 匹配 | — |
| m93 | prod-a-neg9r28 | Ozone depletion | 2.59061e-07 | 2.59061e-07 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Ionising radiation, human health | 0.697698 | 0.697698 | 1.11022e-16 | 匹配 | — |
| m93 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.000724 | 0.000724 | 0 | 匹配 | — |
| m93 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.03806 | 0.03806 | 6.93889e-18 | 匹配 | — |
| m94 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.052414 | 0.052414 | 1.38778e-17 | 匹配 | — |
| m94 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Climate change (total) | 54.605167 | 54.605167 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Human toxicity, non-cancer | 7.64351e-09 | 7.64351e-09 | 3.30872e-24 | 匹配 | — |
| m94 | prod-a-neg9r28 | Climate change - fossil | 54.605167 | 54.605167 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 7.63872e-09 | 7.63872e-09 | 3.30872e-24 | 匹配 | — |
| m94 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 4.78953e-12 | 4.78953e-12 | -8.07794e-28 | 匹配 | — |
| m94 | prod-a-neg9r28 | Resource use, fossils | 538.570782 | 538.570782 | 1.13687e-13 | 匹配 | — |
| m94 | prod-a-neg9r28 | Resource use, minerals and metals | 3.70505e-07 | 3.70505e-07 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Water use (AWARE) | 6.012039 | 6.012039 | -2.66454e-15 | 匹配 | — |
| m94 | prod-a-neg9r28 | Land use | 231.26034 | 231.26034 | -2.84217e-14 | 匹配 | — |
| m94 | prod-a-neg9r28 | Eutrophication, freshwater | 0.004758 | 0.004758 | 8.67362e-19 | 匹配 | — |
| m94 | prod-a-neg9r28 | Particulate matter | 1.65317e-06 | 1.65317e-06 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.050076 | 0.050076 | -6.93889e-18 | 匹配 | — |
| m94 | prod-a-neg9r28 | Acidification | 0.093315 | 0.093315 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.190135 | 0.190135 | -2.77556e-17 | 匹配 | — |
| m94 | prod-a-neg9r28 | Eutrophication, marine | 0.01736 | 0.01736 | -3.46945e-18 | 匹配 | — |
| m94 | prod-a-neg9r28 | Ozone depletion | 3.55999e-07 | 3.55999e-07 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Ionising radiation, human health | 1.449815 | 1.449815 | -2.22045e-16 | 匹配 | — |
| m94 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.001047 | 0.001047 | 0 | 匹配 | — |
| m94 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.051367 | 0.051367 | 1.38778e-17 | 匹配 | — |
| m95 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.044258 | 0.044258 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Climate change (total) | 46.269061 | 46.269061 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Human toxicity, non-cancer | 6.42133e-09 | 6.42133e-09 | -1.65436e-24 | 匹配 | — |
| m95 | prod-a-neg9r28 | Climate change - fossil | 46.269061 | 46.269061 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 6.41654e-09 | 6.41654e-09 | -1.65436e-24 | 匹配 | — |
| m95 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 4.78953e-12 | 4.78953e-12 | -8.07794e-28 | 匹配 | — |
| m95 | prod-a-neg9r28 | Resource use, fossils | 447.381385 | 447.381385 | 5.68434e-14 | 匹配 | — |
| m95 | prod-a-neg9r28 | Resource use, minerals and metals | 4.98927e-07 | 4.98927e-07 | -2.11758e-22 | 匹配 | — |
| m95 | prod-a-neg9r28 | Water use (AWARE) | 5.524699 | 5.524699 | 8.88178e-16 | 匹配 | — |
| m95 | prod-a-neg9r28 | Land use | 245.685741 | 245.685741 | 2.84217e-14 | 匹配 | — |
| m95 | prod-a-neg9r28 | Eutrophication, freshwater | 0.004019 | 0.004019 | 8.67362e-19 | 匹配 | — |
| m95 | prod-a-neg9r28 | Particulate matter | 1.44136e-06 | 1.44136e-06 | -2.11758e-22 | 匹配 | — |
| m95 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.042709 | 0.042709 | 6.93889e-18 | 匹配 | — |
| m95 | prod-a-neg9r28 | Acidification | 0.080232 | 0.080232 | 1.38778e-17 | 匹配 | — |
| m95 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.162055 | 0.162055 | 2.77556e-17 | 匹配 | — |
| m95 | prod-a-neg9r28 | Eutrophication, marine | 0.014796 | 0.014796 | 3.46945e-18 | 匹配 | — |
| m95 | prod-a-neg9r28 | Ozone depletion | 2.95507e-07 | 2.95507e-07 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Ionising radiation, human health | 0.790888 | 0.790888 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.001047 | 0.001047 | 0 | 匹配 | — |
| m95 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.043211 | 0.043211 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.078856 | 0.078856 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Climate change (total) | 82.057701 | 82.057701 | -1.42109e-14 | 匹配 | — |
| m96 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Human toxicity, non-cancer | 1.15015e-08 | 1.15015e-08 | 1.65436e-24 | 匹配 | — |
| m96 | prod-a-neg9r28 | Climate change - fossil | 82.057701 | 82.057701 | -1.42109e-14 | 匹配 | — |
| m96 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 1.14948e-08 | 1.14948e-08 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 6.67287e-12 | 6.67287e-12 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Resource use, fossils | 815.020561 | 815.020561 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Resource use, minerals and metals | 5.51654e-07 | 5.51654e-07 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Water use (AWARE) | 8.963915 | 8.963915 | 1.42109e-14 | 匹配 | — |
| m96 | prod-a-neg9r28 | Land use | 331.139476 | 331.139476 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Eutrophication, freshwater | 0.007192 | 0.007192 | 1.73472e-18 | 匹配 | — |
| m96 | prod-a-neg9r28 | Particulate matter | 2.45208e-06 | 2.45208e-06 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.074951 | 0.074951 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Acidification | 0.139174 | 0.139174 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.284612 | 0.284612 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Eutrophication, marine | 0.025986 | 0.025986 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Ozone depletion | 5.43628e-07 | 5.43628e-07 | 1.05879e-22 | 匹配 | — |
| m96 | prod-a-neg9r28 | Ionising radiation, human health | 2.40316 | 2.40316 | 0 | 匹配 | — |
| m96 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.001479 | 0.001479 | 2.1684e-19 | 匹配 | — |
| m96 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.077377 | 0.077377 | 1.38778e-17 | 匹配 | — |
| m97 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.067493 | 0.067493 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Climate change (total) | 70.443669 | 70.443669 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Human toxicity, non-cancer | 9.79873e-09 | 9.79873e-09 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Climate change - fossil | 70.443669 | 70.443669 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 9.79206e-09 | 9.79206e-09 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 6.67287e-12 | 6.67287e-12 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Resource use, fossils | 687.973638 | 687.973638 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Resource use, minerals and metals | 7.30574e-07 | 7.30574e-07 | 1.05879e-22 | 匹配 | — |
| m97 | prod-a-neg9r28 | Water use (AWARE) | 8.284942 | 8.284942 | 8.88178e-15 | 匹配 | — |
| m97 | prod-a-neg9r28 | Land use | 351.237239 | 351.237239 | -5.68434e-14 | 匹配 | — |
| m97 | prod-a-neg9r28 | Eutrophication, freshwater | 0.006163 | 0.006163 | 8.67362e-19 | 匹配 | — |
| m97 | prod-a-neg9r28 | Particulate matter | 2.15698e-06 | 2.15698e-06 | -4.23516e-22 | 匹配 | — |
| m97 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.064687 | 0.064687 | 1.38778e-17 | 匹配 | — |
| m97 | prod-a-neg9r28 | Acidification | 0.120947 | 0.120947 | -1.38778e-17 | 匹配 | — |
| m97 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.245489 | 0.245489 | -2.77556e-17 | 匹配 | — |
| m97 | prod-a-neg9r28 | Eutrophication, marine | 0.022414 | 0.022414 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Ozone depletion | 4.59349e-07 | 4.59349e-07 | 1.05879e-22 | 匹配 | — |
| m97 | prod-a-neg9r28 | Ionising radiation, human health | 1.48513 | 1.48513 | 0 | 匹配 | — |
| m97 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.001479 | 0.001479 | 2.1684e-19 | 匹配 | — |
| m97 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.066014 | 0.066014 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.106076 | 0.106076 | 2.77556e-17 | 匹配 | — |
| m98 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Climate change (total) | 34.032915 | 34.032915 | 7.10543e-15 | 匹配 | — |
| m98 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Human toxicity, non-cancer | 5.08986e-09 | 5.08986e-09 | 1.65436e-24 | 匹配 | — |
| m98 | prod-a-neg9r28 | Climate change - fossil | 34.032915 | 34.032915 | 7.10543e-15 | 匹配 | — |
| m98 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 4.75135e-09 | 4.75135e-09 | 1.65436e-24 | 匹配 | — |
| m98 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 3.38513e-10 | 3.38513e-10 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Resource use, fossils | 342.74042 | 342.74042 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Resource use, minerals and metals | 2.82547e-07 | 2.82547e-07 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Water use (AWARE) | 3.674255 | 3.674255 | 4.44089e-15 | 匹配 | — |
| m98 | prod-a-neg9r28 | Land use | 125.123964 | 125.123964 | 1.42109e-14 | 匹配 | — |
| m98 | prod-a-neg9r28 | Eutrophication, freshwater | 0.002971 | 0.002971 | 4.33681e-19 | 匹配 | — |
| m98 | prod-a-neg9r28 | Particulate matter | 1.02171e-06 | 1.02171e-06 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.031219 | 0.031219 | 3.46945e-18 | 匹配 | — |
| m98 | prod-a-neg9r28 | Acidification | 0.057208 | 0.057208 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.122834 | 0.122834 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Eutrophication, marine | 0.011411 | 0.011411 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Ozone depletion | 2.78168e-07 | 2.78168e-07 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Ionising radiation, human health | 1.187267 | 1.187267 | 4.44089e-16 | 匹配 | — |
| m98 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.069192 | 0.069192 | 0 | 匹配 | — |
| m98 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.036884 | 0.036884 | 1.38778e-17 | 匹配 | — |
| m99 | prod-a-neg9r28 | Human toxicity, cancer - inorganics | 0 | 0 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Ecotoxicity, freshwater | 0.110234 | 0.110234 | 2.77556e-17 | 匹配 | — |
| m99 | prod-a-neg9r28 | Climate change - land use and land use change | 0 | 0 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Human toxicity, cancer | 0 | 0 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Human toxicity, cancer - organics | 0 | 0 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Climate change (total) | 35.155514 | 35.155514 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Climate change - biogenic | 0 | 0 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Human toxicity, non-cancer | 5.22814e-09 | 5.22814e-09 | 1.65436e-24 | 匹配 | — |
| m99 | prod-a-neg9r28 | Climate change - fossil | 35.155514 | 35.155514 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Human toxicity, non-cancer - organics | 4.88963e-09 | 4.88963e-09 | 1.65436e-24 | 匹配 | — |
| m99 | prod-a-neg9r28 | Human toxicity, non-cancer - inorganics | 3.38509e-10 | 3.38509e-10 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Resource use, fossils | 356.149632 | 356.149632 | 5.68434e-14 | 匹配 | — |
| m99 | prod-a-neg9r28 | Resource use, minerals and metals | 0.007465 | 0.007465 | 1.73472e-18 | 匹配 | — |
| m99 | prod-a-neg9r28 | Water use (AWARE) | 3.953229 | 3.953229 | 1.33227e-15 | 匹配 | — |
| m99 | prod-a-neg9r28 | Land use | 129.538254 | 129.538254 | 2.84217e-14 | 匹配 | — |
| m99 | prod-a-neg9r28 | Eutrophication, freshwater | 0.003112 | 0.003112 | -4.33681e-19 | 匹配 | — |
| m99 | prod-a-neg9r28 | Particulate matter | 1.07917e-06 | 1.07917e-06 | -2.11758e-22 | 匹配 | — |
| m99 | prod-a-neg9r28 | Photochemical ozone formation, human health | 0.035184 | 0.035184 | -6.93889e-18 | 匹配 | — |
| m99 | prod-a-neg9r28 | Acidification | 0.061058 | 0.061058 | 6.93889e-18 | 匹配 | — |
| m99 | prod-a-neg9r28 | Eutrophication, terrestrial | 0.137572 | 0.137572 | -2.77556e-17 | 匹配 | — |
| m99 | prod-a-neg9r28 | Eutrophication, marine | 0.012757 | 0.012757 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Ozone depletion | 3.31859e-07 | 3.31859e-07 | -1.05879e-22 | 匹配 | — |
| m99 | prod-a-neg9r28 | Ionising radiation, human health | 1.21226 | 1.21226 | 4.44089e-16 | 匹配 | — |
| m99 | prod-a-neg9r28 | Ecotoxicity, freshwater - inorganics | 0.069151 | 0.069151 | 0 | 匹配 | — |
| m99 | prod-a-neg9r28 | Ecotoxicity, freshwater - organics | 0.041083 | 0.041083 | 1.38778e-17 | 匹配 | — |

### 模型图拓扑诊断
> 全量 191 个原生模型拓扑汇总：单模型最大过程数 39；含根截断模型 31 个；不可达节点 0 个；连接冲突 0 个；回路 0 个（完整逐模型图摘要见 `evidence/record.json`）。

| 算例 | 产品 | 过程数 | 截断端口 | 根截断 | 不可达数 | 连接冲突 | 回路数 | 谱半径 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m158 | prod-f-fixorigin | 4 | 1 | 1 | 0 | 0 | 0 | 0 |
| m159 | prod-f-fixorigin | 5 | 1 | 1 | 0 | 0 | 0 | 0 |
| m160 | prod-f-fixorigin | 20 | 2 | 1 | 0 | 0 | 0 | 0 |
| m161 | prod-f-fixorigin | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m162 | prod-f-fixorigin | 23 | 2 | 1 | 0 | 0 | 0 | 0 |
| m163 | prod-f-fixorigin | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m164 | prod-f-fixorigin | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m165 | prod-f-fixorigin | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m169 | prod-g-elementa | 15 | 1 | 1 | 0 | 0 | 0 | 0 |
| m170 | prod-g-elementa | 7 | 1 | 1 | 0 | 0 | 0 | 0 |
| m171 | prod-g-elementa | 33 | 2 | 1 | 0 | 0 | 0 | 0 |
| m172 | prod-g-elementa | 33 | 2 | 1 | 0 | 0 | 0 | 0 |
| m173 | prod-g-elementa | 34 | 2 | 1 | 0 | 0 | 0 | 0 |
| m174 | prod-g-elementa | 33 | 2 | 1 | 0 | 0 | 0 | 0 |
| m175 | prod-g-elementa | 33 | 2 | 1 | 0 | 0 | 0 | 0 |
| m176 | prod-g-elementa | 33 | 2 | 1 | 0 | 0 | 0 | 0 |
| m177 | prod-g-elementa | 39 | 2 | 1 | 0 | 0 | 0 | 0 |
| m178 | prod-g-elementa | 33 | 1 | 1 | 0 | 0 | 0 | 0 |
| m179 | prod-g-elementa | 33 | 2 | 1 | 0 | 0 | 0 | 0 |
| m180 | sys-s-pv-plant-1kwh | 18 | 2 | 1 | 0 | 0 | 0 | 0 |
| m181 | sys-s-pv-plant-1kwh | 18 | 2 | 1 | 0 | 0 | 0 | 0 |
| m182 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m183 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m184 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m185 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m186 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m187 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m188 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m189 | sys-s-pv-plant-1kwh | 19 | 2 | 1 | 0 | 0 | 0 | 0 |
| m190 | sys-s-pv-plant-1kwh | 18 | 2 | 1 | 0 | 0 | 0 | 0 |

### TIDAS 过程清单与引用一致性
> 共解析 TIDAS 过程 275 份（失败 0 份）；语义引用冲突 0 项（其中交换表变动 0 项、元数据变动 0 项）；仅格式/换行冗余副本 1 项（规范 JSON 一致，不阻断 L1）。

