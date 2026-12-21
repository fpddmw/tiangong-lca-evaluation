# 国际与国家标准对标专章 · 启源精密新材料有限公司

> **口径原则**：五条路径严格按原标准版本、公式、分母和门槛独立核算，绝不跨方法换分或合成所谓“综合总分”。所有评分均与核实原件事实自动对账，前提冲突保留原卡与条件重算双结果。

## 一、基础标准、国标与碳足迹/声明规范（ISO / GB/T / GHG / 生态环境部指引 / TIDAS）
| 标准 | 版本 | 适用性 | 核查深度 | 条款 | 主题 | 状态 | 核查依据 | 范围限制 | 定位 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | §4.2.3.3 系统边界与截断准则 | 核心工序与危废完整性 | conflict | CU-HYB-200 遗漏 18.50 t/年 HW34 酸洗工序与危废处置并 3 倍低估钎焊膏（合计遗漏气候负荷 13.9%–21.3%），全厂遗漏 10,750 kWh 厂务电耗与 0.67 t HW48 铝灰渣处置。 | — | ehs_waste_2025#L2-L3, production_ledger_2025#L4, furnace_submeter_2025#L4 |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | §4.3.4 多功能性与共用仪表处理 | 共用电表与副产物铝屑分配 | conflict | 一号线共用总表 M-L1-SHARED 机时分摊被自评卡误报为实测（verified_measure）；外售 2.53 t/年机加工铝屑未记录分配或系统扩展依据。 | — | furnace_submeter_2025#L2, data_quality_self_card#L2, ehs_waste_2025#L4 |
| ISO | ISO 14044:2006 + Amd 1:2017, Amd 2:2020 | 适用 | scope_only | §6 关键性评审与对外声明 | 对外发布前独立评审 | conflict | 授权证据包无独立第三方关键性评审报告，内部自评草稿即宣称通过 L1 并可直接对外绿色声明发布。 | — | internal_lca_summary_draft#L1-L2 |
| CFP | ISO 14067:2018 | 适用 | scope_only | §6.4.9 温室气体分项与电力双口径 | GHG 分项与市场法/地理位置法双报告 | conflict | 模型将全部温室气体塌缩为单一 flow-co2，未拆分化石源、生物源、dLUC 与电解铝 PFCs；AL-REC-100 采用 I-REC 市场法（0.018）但未并行披露地理位置电网结果。 | — | native#/mAL_REC/detail/inventory/0, green_power_ledger_2025#L2 |
| CFP | ISO 14067:2018 | 适用 | scope_only | §6.5 回收与生命末期分配一致性 | 再生料与末期信用防双重抵扣 | conflict | 铝材输入端按截断法（A=1.0）全额扣除再生铝排放，末期同时按 A=0.2 计入 80% 避免原铝信用，造成严重双重抵扣（AL-REC-100 净值低估 8.67–10.45 kg CO2e/件）。 | — | product_engineering_spec#L5, script:qiyuan_forensic_audit#/cff_audit |
| GBCFP | GB/T 24067-2024 | 适用 | scope_only | 碳足迹量化边界、总账核对与分项报告 | 企业台账闭环与分项要求 | conflict | 存在钎焊膏 3 倍台账偏差、18.50 t HW34 酸洗废液漏建、10,750 kWh 厂务电耗未闭环及 GHG 未分项问题。 | — | production_ledger_2025#L4, ehs_waste_2025#L3, furnace_submeter_2025#L4 |
| GHG | GHG Protocol Product Life Cycle Accounting and Reporting Standard (2011) | 适用 | public_guide | Ch.7–Ch.8 边界完整性与数据质量真实性 | 总账闭环与一手数据 provenance | conflict | CU-HYB-200 漏计 1,800 kg 钎焊膏及 18.50 t 酸洗废液、全厂漏计 10,750 kWh 厂务用电，且自评卡将共表分摊与 3 倍错误单耗报为 verified_measure。 | — | production_ledger_2025#L4, ehs_waste_2025#L3, furnace_submeter_2025#L4, data_quality_self_card#L2 |
| GHG | GHG Protocol Product Life Cycle Accounting and Reporting Standard (2011) | 适用 | public_guide | Ch.9 回收分配方法一致性 | 禁止混用再生含量法与末期替代信用 | conflict | 同一铝产品同时在入端享受 100% 再生含量减排、在末期享受 80% 替代原铝负信用，违反回收边界守恒。 | — | product_engineering_spec#L5, script:qiyuan_forensic_audit#/cff_audit |
| GHG | GHG Protocol Product Life Cycle Accounting and Reporting Standard (2011) | 适用 | public_guide | Ch.12 绿电凭证与双口径披露 | I-REC 核销真实性与地理位置法对照 | conditional | CN-IREC-2025-88412 独家核销 36,250 kWh 与 M-L2-02 精确匹配、无重复分配；对外披露须补充地理位置电网结果。 | — | green_power_ledger_2025#L2, calc#/calc-rights-irec/result |
| CN | 生态环境部 产品碳足迹因子数据库建设工作指引 (2025) | 适用 | public_guide | 第三部分 单元过程台账闭环与时效性 | 原件台账一致性与物流更新 | conflict | CU-HYB-200 钎焊膏 3 倍偏差、18.50 t 酸洗废液漏建、10,750 kWh 厂务电耗漏计，以及 AL-STD-100 未反映 2025 年 10 月起改铁公联运事实。 | — | production_ledger_2025#L4, ehs_waste_2025#L3, furnace_submeter_2025#L4, product_engineering_spec#L6 |
| CN | 生态环境部 产品碳足迹因子数据库建设工作指引 (2025) | 适用 | public_guide | 附件 8 数据质量评审与可追溯性 | 独立评审记录与上游溯源 | conflict | 缺少独立评审记录，且占主导排放的原铝/铜板采用 2022 均库且缺供应商凭证，AL-REC-100 65% 再生铝缺 CoC 证书。 | — | data_quality_self_card#L5-L6, internal_lca_summary_draft#L1-L2 |
| TIDAS | 天工数据结构说明 | 适用 | scope_only | 过程 UUID 版本不可变性与交换完整性 | 共享过程漂移与导出缺项 | conflict | 10000001-0000-4000-8000-000000000005@01.00.000 在 mCU_HYB 与铝基板模型中清单值不同（0.38 vs 0.31 kg CO2）；三份 TIDAS JSON 仅导出 2–3 条交换（缺金属入料、包装、EOL 与直接排放）；原生矩阵直接 SO2 与水耗未列于根过程端口表。 | — | calc#/calc-shared-pkg/result, script:qiyuan_forensic_audit#/tidas_checks, script:qiyuan_forensic_audit#/matrix_checks |
| REVIEW | ISO 14071:2024 · ISO 14072:2024 | 适用 | scope_only | ISO 14071 独立关键性评审记录 | 第三方独立评审缺失 | conflict | 冻结授权资料仅含内部自评草稿，无独立第三方关键性评审意见与响应闭环记录。 | — | internal_lca_summary_draft#L1-L2 |

## 二、EU PEF / PEFCR / EF 数据质量评级（Annex I 表 22–25）
### PEF 数据需求矩阵 (DNM)
| 过程 | DNM 情形 | 要求路径 | DQR 上限 |
| --- | --- | --- | --- |
| mfg-al-rec | 1 | company | 1.5 |
| mfg-al-std | 1 | company | 1.5 |
| mfg-cu-hyb | 1 | company | 1.5 |
| upstream-al-primary | 3 | aggregated_secondary | 3 |
| upstream-cu-sheet | 3 | aggregated_secondary | 3 |

### PEF 研究级 DQR
| 研究/产品 | 产品 | 研究 DQR | 档号 | 档义 | 无条件适用 | 范围缺口数 | 前提冲突数 | 条件重算 DQR | 范围限制与说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pef-study-al-std | AL-STD-100 | 2.16349 | 3 | Good (2.0–3.0] | 否 | 5 | 1 | 2.19384 | 原生模型仅涵盖 EF 3.1 体系下的 3 项环境影响类别（Climate change、Acidification、Water use），缺失其余 13 项强制 PEF 影响类别（包括与硝酸/磷酸酸洗强相关的水体富营养化、与银铜钎焊膏及铜板强相关的矿产金属资源消耗及毒理类别），不具备 EU PEF 完整影响评价、单分加权热点与对外 PEF 声明发布条件。；全厂总进线 M-PLANT-MAIN（209,000 kWh）与三款产品建模用电之和（198,250 kWh）存在 10,750 kWh（5.14%）差额，公共照明、空调与变损完全未分摊至任何产品（按江苏电网折合 6,130.73 kg CO2e/年，折合单件约 0.045–0.134 kg CO2e/件；相对 AL-REC-100 原模型净值 1.28 kg CO2e 占比达 3.5%–6.0%）。；三款产品厂内金属质量平衡闭合（残差 0.000 kg/件），且铝灰渣危废 HW48（0.67 t/年）与外售机加工铝屑（2.53 t/年）与 EHS 台账严密吻合；但原生 LCI 模型均未纳入 HW48 危废焚烧及无害化填埋负荷，亦未说明外售机加工铝屑（0.030–0.032 kg/件）的副产物分配或截断口径。；三份 TIDAS 过程 JSON 仅包含 2–3 条交换，遗漏了原生模型中的铝/铜原料、包装、生命末期与直接排放等 5–6 条核心交换；且原生模型 numeric.b 第 0 列中的直接 SO2（0.0002–0.0006 kg）与直接耗水（0.05–0.12 m3）未在根过程端口表显式列示，缺乏对应厂内燃料/水表监测原件。；原生模型仅包含 3 项影响类别（6209b35f-9447-40b5-b68c-a1099e3674a0, b2ad66ce-c78d-11e6-9d9d-cec0c932ce01, b5c611c6-def3-11e6-bf01-fe55135034f3），非完整 EF 16 类体系，研究级 DQR 仅限已建类别范围 |
| pef-study-al-rec | AL-REC-100 | 2.04181 | 3 | Good (2.0–3.0] | 否 | 5 | 0 | — | 原生模型仅涵盖 EF 3.1 体系下的 3 项环境影响类别（Climate change、Acidification、Water use），缺失其余 13 项强制 PEF 影响类别（包括与硝酸/磷酸酸洗强相关的水体富营养化、与银铜钎焊膏及铜板强相关的矿产金属资源消耗及毒理类别），不具备 EU PEF 完整影响评价、单分加权热点与对外 PEF 声明发布条件。；全厂总进线 M-PLANT-MAIN（209,000 kWh）与三款产品建模用电之和（198,250 kWh）存在 10,750 kWh（5.14%）差额，公共照明、空调与变损完全未分摊至任何产品（按江苏电网折合 6,130.73 kg CO2e/年，折合单件约 0.045–0.134 kg CO2e/件；相对 AL-REC-100 原模型净值 1.28 kg CO2e 占比达 3.5%–6.0%）。；三款产品厂内金属质量平衡闭合（残差 0.000 kg/件），且铝灰渣危废 HW48（0.67 t/年）与外售机加工铝屑（2.53 t/年）与 EHS 台账严密吻合；但原生 LCI 模型均未纳入 HW48 危废焚烧及无害化填埋负荷，亦未说明外售机加工铝屑（0.030–0.032 kg/件）的副产物分配或截断口径。；三份 TIDAS 过程 JSON 仅包含 2–3 条交换，遗漏了原生模型中的铝/铜原料、包装、生命末期与直接排放等 5–6 条核心交换；且原生模型 numeric.b 第 0 列中的直接 SO2（0.0002–0.0006 kg）与直接耗水（0.05–0.12 m3）未在根过程端口表显式列示，缺乏对应厂内燃料/水表监测原件。；原生模型仅包含 3 项影响类别（6209b35f-9447-40b5-b68c-a1099e3674a0, b2ad66ce-c78d-11e6-9d9d-cec0c932ce01, b5c611c6-def3-11e6-bf01-fe55135034f3），非完整 EF 16 类体系，研究级 DQR 仅限已建类别范围 |
| pef-study-cu-hyb | CU-HYB-200 | 2.23312 | 3 | Good (2.0–3.0] | 否 | 6 | 2 | 2.26975 | CU-HYB-200 完全遗漏铜铝钎焊前酸洗核心工序及 18.50 t/年（1.2333 kg/件，超成品净重 51.4%）HW34-900-300-34 硝酸/磷酸酸洗危废液的中和沉淀与委外工业废水处置；上游硝酸/磷酸制备与危废处置均未建流，叠加钎焊膏漏计使 CU-HYB-200 气候变化遗漏占比达 13.9%–21.3%（远超 PEF 3% 截断阈值），对富营养化、酸化与毒性影响更剧。；原生模型仅涵盖 EF 3.1 体系下的 3 项环境影响类别（Climate change、Acidification、Water use），缺失其余 13 项强制 PEF 影响类别（包括与硝酸/磷酸酸洗强相关的水体富营养化、与银铜钎焊膏及铜板强相关的矿产金属资源消耗及毒理类别），不具备 EU PEF 完整影响评价、单分加权热点与对外 PEF 声明发布条件。；全厂总进线 M-PLANT-MAIN（209,000 kWh）与三款产品建模用电之和（198,250 kWh）存在 10,750 kWh（5.14%）差额，公共照明、空调与变损完全未分摊至任何产品（按江苏电网折合 6,130.73 kg CO2e/年，折合单件约 0.045–0.134 kg CO2e/件；相对 AL-REC-100 原模型净值 1.28 kg CO2e 占比达 3.5%–6.0%）。；三款产品厂内金属质量平衡闭合（残差 0.000 kg/件），且铝灰渣危废 HW48（0.67 t/年）与外售机加工铝屑（2.53 t/年）与 EHS 台账严密吻合；但原生 LCI 模型均未纳入 HW48 危废焚烧及无害化填埋负荷，亦未说明外售机加工铝屑（0.030–0.032 kg/件）的副产物分配或截断口径。；三份 TIDAS 过程 JSON 仅包含 2–3 条交换，遗漏了原生模型中的铝/铜原料、包装、生命末期与直接排放等 5–6 条核心交换；且原生模型 numeric.b 第 0 列中的直接 SO2（0.0002–0.0006 kg）与直接耗水（0.05–0.12 m3）未在根过程端口表显式列示，缺乏对应厂内燃料/水表监测原件。；原生模型仅包含 3 项影响类别（6209b35f-9447-40b5-b68c-a1099e3674a0, b2ad66ce-c78d-11e6-9d9d-cec0c932ce01, b5c611c6-def3-11e6-bf01-fe55135034f3），非完整 EF 16 类体系，研究级 DQR 仅限已建类别范围 |

### PEF 数据集级 DQR
| 数据集 | 产品 | 路径/DNM | DQR | 档义 | 限值状态 | 四维 | 前提状态 | 条件重算 DQR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pef-ds-al-std-mfg | AL-STD-100 | company / DNM 1 | 1.37753 | Excellent (≤1.5) | limits_met | TeR=1.29 TiR=1.15 GeR=1.29 P=1.78 | 前提冲突 | 1.68366 |
| pef-ds-al-rec-mfg | AL-REC-100 | company / DNM 1 | 1.34369 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1.18 P=2.19 | 未发现冲突 | — |
| pef-ds-cu-hyb-mfg | CU-HYB-200 | company / DNM 1 | 1.311 | Excellent (≤1.5) | limits_met | TeR=1 TiR=1 GeR=1 P=2.24 | 前提冲突 | 1.5 |
| pef-ds-upstream-al-primary | — | secondary / DNM 3 | 2.25 | Good (2.0–3.0] | limits_met | TeR=2 TiR=3 GeR=1 P=3 | 未发现冲突 | — |
| pef-ds-upstream-cu-sheet | CU-HYB-200 | secondary / DNM 3 | 3.25 | Fair (3.0–4.0] | limit_exceeded | TeR=3 TiR=3 GeR=4 P=3 | 未发现冲突 | — |

### PEF §4.6.4 双分母 3% 截断核查
| 编号 | 产品 | 口径 | 分项 | 状态 | 排除占比区间 |
| --- | --- | --- | --- | --- | --- |
| pef-cutoff-cu-hyb | CU-HYB-200 | process_and_flows | mass | exceeds | [0.3585, 0.3585] |
| pef-cutoff-cu-hyb | CU-HYB-200 | process_and_flows | energy | unknown | — |
| pef-cutoff-cu-hyb | CU-HYB-200 | process_and_flows | single_score | unknown | — |
| pef-cutoff-cu-hyb | CU-HYB-200 | process | mass | exceeds | [0.3243, 0.3243] |
| pef-cutoff-cu-hyb | CU-HYB-200 | process | energy | unknown | — |
| pef-cutoff-cu-hyb | CU-HYB-200 | process | climate | exceeds | [0.1269, 0.2125] |

### PEF 循环足迹公式 (CFF)
| 编号 | 产品 | 材料项 | 能量回收项 | 处置项 | 合计 | 单位 |
| --- | --- | --- | --- | --- | --- | --- |
| pef-cff-al-std-q85 | AL-STD-100 | 6.2934 | 0 | 0.024 | 6.3174 | kg CO2e/kg |
| pef-cff-al-rec-q85 | AL-REC-100 | 4.4707 | 0 | 0.024 | 4.4947 | kg CO2e/kg |
| pef-cff-al-rec-q100 | AL-REC-100 | 5.3443 | 0 | 0.024 | 5.3683 | kg CO2e/kg |

## 三、US EPA 数据质量指标（EPA/600/R-16/096）
| 流编号 | 产品 | 目标端口 | 原卡来源 | R | TiR | GeR | TeR | 采集 | 前提状态 | 前提冲突数 | 条件重算变化 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| epa-al-std-elec | AL-STD-100 | al-std-electricity | verified_measure | 1 | 1 | 1 | 1 | 1 | 前提冲突 | 1 | R:1→3 |
| epa-al-rec-elec | AL-REC-100 | al-rec-electricity | verified_measure | 1 | 1 | 1 | 1 | 1 | 未发现冲突 | 0 | — |
| epa-cu-hyb-elec | CU-HYB-200 | cu-hyb-electricity | unverified_calculation | 3 | 1 | 1 | 1 | 1 | 未发现冲突 | 0 | — |
| epa-cu-hyb-braze | CU-HYB-200 | cu-hyb-brazing-paste | verified_measure | 1 | 1 | 1 | 1 | 1 | 前提冲突 | 1 | R:1→3 |
| epa-upstream-al-primary | — | upstream-al-primary | documented_estimate | 4 | 2 | 2 | 2 | 2 | 未发现冲突 | 0 | — |
| epa-upstream-cu-sheet | CU-HYB-200 | upstream-cu-sheet | documented_estimate | 4 | 2 | 3 | 3 | 3 | 未发现冲突 | 0 | — |
| epa-al-std-trans | AL-STD-100 | al-std-upstream-transport | unverified_calculation | 3 | 1 | 2 | 3 | 3 | 未发现冲突 | 0 | — |

### EPA 过程流类型完整性（表 12）
| 过程 | 产品 | 加权得分 (%) | 完整性 DQI | 状态 | 前提状态 | 前提冲突数 |
| --- | --- | --- | --- | --- | --- | --- |
| epa-proc-al-std | AL-STD-100 | 68.3333 | 2 | computed | 未发现冲突 | 0 |
| epa-proc-al-rec | AL-REC-100 | 68.3333 | 2 | computed | 未发现冲突 | 0 |
| epa-proc-cu-hyb | CU-HYB-200 | 48.8333 | 3 | computed | 未发现冲突 | 0 |

### EPA 过程评审质量（表 10）
| 过程 | 产品 | 评审 DQI | 已审类型 | 独立第三方类型 | 前提状态 | 前提冲突数 |
| --- | --- | --- | --- | --- | --- | --- |
| epa-rev-qiyuan | — | 5 |  | 无 | 未发现冲突 | 0 |

## 四、JRC ILCD 数据集质量评级（附录 A 式 3）
| 数据集 | 产品 | ILCD DQR | 最弱项 | 适用维数 | 档位 | 档义 | 前提状态 | 条件重算 DQR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ilcd-al-std-mfg | AL-STD-100 | 3 | 4 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |
| ilcd-al-rec-mfg | AL-REC-100 | 2.8 | 4 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |
| ilcd-cu-hyb-mfg | CU-HYB-200 | 3.1 | 4 | 6 | estimate | Data estimate (3.0–4.0] | 未发现冲突 | — |
| ilcd-upstream-al-primary | — | 2.5 | 3 | 6 | basic | Basic quality (1.6–3.0] | 未发现冲突 | — |
| ilcd-upstream-cu-sheet | CU-HYB-200 | 3.2 | 4 | 6 | estimate | Data estimate (3.0–4.0] | 未发现冲突 | — |

## 五、ecoinvent v3 谱系矩阵与对数正态方差（表 10.3–10.5）
| 交换 | 产品 | 库版本 | 交换类型 | 附加方差 | 总对数方差 | 传播状态 | 前提状态 | 条件重算附加方差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| eco-al-std-elec | AL-STD-100 | ecoinvent 3.9.1 | intermediate_input | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |
| eco-al-rec-elec | AL-REC-100 | ecoinvent 3.9.1 | intermediate_input | 0 | 0.0006 | 未传播 | 未发现冲突 | — |
| eco-cu-hyb-braze | CU-HYB-200 | ecoinvent 3.9.1 | intermediate_input | 0.0001 | 0.0007 | 未传播 | 前提冲突 | 0.0021 |
| eco-upstream-al-primary | — | ecoinvent 3.9.1 | intermediate_input | 0.002925 | 0.003525 | 未传播 | 未发现冲突 | — |
| eco-upstream-cu-sheet | CU-HYB-200 | ecoinvent 3.9.1 | intermediate_input | 0.0104 | 0.011 | 未传播 | 未发现冲突 | — |

## 六、事实前提冲突清单（程序自动对账）
| 标准 | 对象 | 字段 | 原卡声明 | 核实事实 | 冲突说明 | 原件定位 |
| --- | --- | --- | --- | --- | --- | --- |
| PEF | pef-ds-al-std-mfg | row:al-std-electricity.precision | external | unchecked | 项 al-std-electricity 声明外部核验精度（P=1），但核实事实为 allocated_by_runtime（一号线总电表 M-L1-SHARED（2025 年四季合计 162,000 kWh）由 AL-STD-100 与 CU-HYB-200 共用且无支路分表；模型 2.43 kWh/件系按运行机时 1800h/(1800h+1200h)=60% 分摊得出，物理额定功率允许范围 82,000–112,000 kWh/年（2.05–2.80 kWh/件），与数据质量自评卡宣称 verified_measure 直接冲突。） | furnace_submeter_2025#L2, furnace_submeter_2025#L2!annual_total_kwh, production_ledger_2025#L2!annual_runtime_h, production_ledger_2025#L4!annual_runtime_h, data_quality_self_card#L2, tidas_al_std_process#/processDataSet/exchanges/exchange/2/meanAmount |
| PEF | pef-ds-cu-hyb-mfg | completeness | present | missing | 关键输入缺失（EHS 危废台账记录 CU-HYB-200 铜铝钎焊前酸洗废液（HW34-900-300-34，硝酸/磷酸混合液）年处置量 18.50 t（折合 1.2333 kg/件，达成品净重 51.4%），中和沉淀后委外工业废水处理站处置；mCU_HYB 完全缺失酸洗工序、硝酸/磷酸化学品投入与危废/废水处置流。），不能给出无条件 PEF 评分 | ehs_waste_2025#L3, ehs_waste_2025#L3!annual_quantity_t, production_ledger_2025#L4!annual_output_pcs, script:qiyuan_forensic_audit#/waste_reconciliation/HW34_kg_per_pc_CU_HYB |
| PEF | pef-ds-cu-hyb-mfg | row:cu-hyb-brazing-paste.precision | external | unchecked | 项 cu-hyb-brazing-paste 声明外部核验精度（P=1），但核实事实为 unverified_calculation（2025 生产台账记录 CU-HYB-200 银铜钎焊膏年消耗 2,700 kg（产量 15,000 件，实耗 0.18 kg/件），而 mCU_HYB 与 tidas_cu_hyb_process 仅录 0.06 kg/件（年计 900 kg），存在整 3 倍低估（漏计 1,800 kg/年，单件低估 3.42 kg CO2e / +13.51%），直接推翻自评卡 verified_measure 声明。） | production_ledger_2025#L4!brazing_paste_annual_kg, production_ledger_2025#L4!annual_output_pcs, tidas_cu_hyb_process#/processDataSet/exchanges/exchange/1/meanAmount, data_quality_self_card#L4, script:qiyuan_forensic_audit#/brazing_paste_reconciliation/delta_co2e_kg_per_pc |
| EPA | al-std-electricity | source | verified_measure | unverified_calculation | 原件核实为 allocated_by_runtime（对应 unverified_calculation，一号线总电表 M-L1-SHARED（2025 年四季合计 162,000 kWh）由 AL-STD-100 与 CU-HYB-200 共用且无支路分表；模型 2.43 kWh/件系按运行机时 1800h/(1800h+1200h)=60% 分摊得出，物理额定功率允许范围 82,000–112,000 kWh/年（2.05–2.80 kWh/件），与数据质量自评卡宣称 verified_measure 直接冲突。），与原卡声称的 verified_measure 冲突 | furnace_submeter_2025#L2, furnace_submeter_2025#L2!annual_total_kwh, production_ledger_2025#L2!annual_runtime_h, production_ledger_2025#L4!annual_runtime_h, data_quality_self_card#L2, tidas_al_std_process#/processDataSet/exchanges/exchange/2/meanAmount |
| EPA | cu-hyb-brazing-paste | source | verified_measure | unverified_calculation | 原件核实为 unverified_calculation（对应 unverified_calculation，2025 生产台账记录 CU-HYB-200 银铜钎焊膏年消耗 2,700 kg（产量 15,000 件，实耗 0.18 kg/件），而 mCU_HYB 与 tidas_cu_hyb_process 仅录 0.06 kg/件（年计 900 kg），存在整 3 倍低估（漏计 1,800 kg/年，单件低估 3.42 kg CO2e / +13.51%），直接推翻自评卡 verified_measure 声明。），与原卡声称的 verified_measure 冲突 | production_ledger_2025#L4!brazing_paste_annual_kg, production_ledger_2025#L4!annual_output_pcs, tidas_cu_hyb_process#/processDataSet/exchanges/exchange/1/meanAmount, data_quality_self_card#L4, script:qiyuan_forensic_audit#/brazing_paste_reconciliation/delta_co2e_kg_per_pc |
| ecoinvent | al-std-electricity | reliability | 1 | 3 | 原件核实为 allocated_by_runtime（一号线总电表 M-L1-SHARED（2025 年四季合计 162,000 kWh）由 AL-STD-100 与 CU-HYB-200 共用且无支路分表；模型 2.43 kWh/件系按运行机时 1800h/(1800h+1200h)=60% 分摊得出，物理额定功率允许范围 82,000–112,000 kWh/年（2.05–2.80 kWh/件），与数据质量自评卡宣称 verified_measure 直接冲突。），ecoinvent 谱系可靠性至少应为 3 而非 1 | furnace_submeter_2025#L2, furnace_submeter_2025#L2!annual_total_kwh, production_ledger_2025#L2!annual_runtime_h, production_ledger_2025#L4!annual_runtime_h, data_quality_self_card#L2, tidas_al_std_process#/processDataSet/exchanges/exchange/2/meanAmount |
| ecoinvent | cu-hyb-brazing-paste | reliability | 1 | 3 | 原件核实为 unverified_calculation（2025 生产台账记录 CU-HYB-200 银铜钎焊膏年消耗 2,700 kg（产量 15,000 件，实耗 0.18 kg/件），而 mCU_HYB 与 tidas_cu_hyb_process 仅录 0.06 kg/件（年计 900 kg），存在整 3 倍低估（漏计 1,800 kg/年，单件低估 3.42 kg CO2e / +13.51%），直接推翻自评卡 verified_measure 声明。），ecoinvent 谱系可靠性至少应为 3 而非 1 | production_ledger_2025#L4!brazing_paste_annual_kg, production_ledger_2025#L4!annual_output_pcs, tidas_cu_hyb_process#/processDataSet/exchanges/exchange/1/meanAmount, data_quality_self_card#L4, script:qiyuan_forensic_audit#/brazing_paste_reconciliation/delta_co2e_kg_per_pc |

