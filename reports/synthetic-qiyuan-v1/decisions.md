# 建模决策链与变更脉络 · 启源精密新材料有限公司

> **整理范围**：基于已核准的 2025 年度本地工作历史（h1.e1–h1.e4）、三版建模工作纪要（modeling_notes_v1–v3）、工艺与系统边界技术说明（product_engineering_spec）、厂内原始台账（生产/电表/绿证/质量平衡/EHS 危废）、TIDAS 过程清单及三款散热基板（AL-STD-100、AL-REC-100、CU-HYB-200）原生矩阵复算结果，梳理关键建模选择、备选方案取舍与实际入模状态。  
> **原始轨迹覆盖**：h1（2025-07-15T10:00:00Z → 2026-01-19T09:30:00Z） · 识别人类/用户介入事件 0 条  
> **可见性限制**：本研究为本地目录（directory 模式）冻结交付的单一版本（v1，对应历史中 2026-01-14 的 v0.2 求解导出），未存档 v0.1 首版原生矩阵或过程文件快照，因此 v0.1 基线取值（如一号线 50/50 均分电量、二号线电网因子 0.5703 kg CO2e/kWh）仅可回溯至 modeling_notes_v1 与 h1.e1 文本纪要，无法对 v0.1 与 v0.2/v1 做矩阵级差异比对；历史轨迹仅含 4 条人工摘要事件（其中仅 h1.e3 附带求解执行输出 solve-v02），缺少逐项参数编辑日志，亦未记录全厂公共用电（M-PLANT-MAIN 含 10,750 kWh 空调/照明/变损）、铝灰渣危废（HW48 0.67 t/年）与机加工铝屑外售（SW-AL-SWARF 2.53 t/年）的边界取舍讨论；docs/review_record_2025.md 按独立审计隔离规则处于 deferred 状态，未纳入本次整理。

| 编号 | 决策议题 | 涉及产品 | 落地状态 | 落地目标 | 前后数值变化 | 引用数 |
| --- | --- | --- | --- | --- | --- | --- |
| D1 | 一号线共用总表（M-L1-SHARED）在 AL-STD-100 与 CU-HYB-200 间的电量分摊由 50/50 均分切换为 60%:40% 机时分摊 | AL-STD-100, CU-HYB-200 | 声明已落地（附模型/执行引用） | mAL_STD (ports/4) & mCU_HYB (ports/5) 及对应 TIDAS 过程 @ v0.2/v1 | 50 → 60 % (AL-STD-100 共表占比) | 11 |
| D2 | 二号线 AL-REC-100 电力排放因子由江苏电网均价切换为专属核销 I-REC 风电绿证 | AL-REC-100 | 声明已落地（附模型/执行引用） | mAL_REC (ports/4 & inst-elec-irec ports/21) 及 tidas_al_rec_process @ v0.2/v1 | 0.5703 → 0.018 kg CO2e/kWh | 11 |
| D3 | AL-STD-100 原铝锭上游运输路线由 1,200 km 纯公路变更为 650 km 铁公联运（仅更新说明文稿，未进入求解矩阵） | AL-STD-100 | 仅修改文稿/说明 | product_engineering_spec.md#L6（mAL_STD 矩阵与 tidas_al_std_process 均未更新） | 2.448 → 1.326 tkm/件 (仅说明文稿变更；矩阵仍为 2.448) | 7 |
| D4 | CU-HYB-200 上游铜板背景数据维持 ecoinvent 3.9.1 全球二级均值（暂缓替换供应商再生铜实测清单） | CU-HYB-200 | 仅讨论未落地 | mCU_HYB (inst-cu-sheet / flow-cu-sheet，本版维持全球二级均值未改) | — | 4 |
| D5 | CU-HYB-200 铜铝钎焊前酸洗废液（HW34）委外处置暂不纳入本版系统边界（列入二期清单） | CU-HYB-200 | 仅讨论未落地 | mCU_HYB (detail/graph/columns，未纳入本版求解矩阵) | — | 5 |
| D6 | CU-HYB-200 银铜钎焊膏单耗按 Q2 试产工艺单暂定 0.06 kg/件入模（未随 2025 全年台账 0.18 kg/件修订） | CU-HYB-200 | 声明已落地（附模型/执行引用） | mCU_HYB (ports/3 flow-ag-cu-braze) & tidas_cu_hyb_process @ v0.1→v0.2/v1 | — → 0.06 kg/件 (试产暂定值入模；全年台账均值 0.18 未更新) | 8 |
| D7 | 生命末期（EoL）采用 EU PEF 循环足迹公式（CFF）并区分单金属铝与铜铝复合基板回收信用 | AL-STD-100, AL-REC-100, CU-HYB-200 | 声明已落地（附模型/执行引用） | mAL_STD & mAL_REC (inst-eol-al, ports/6 & 29) / mCU_HYB (inst-eol-bimetal, ports/7 & 34) | — → -4.5512 kg CO2e/kg (单金属铝 EoL；CU-HYB 为 -0.592) | 8 |
| D8 | 系统边界与前景物料口径：厂内压铸浇口料按闭环净入料建模、被动使用期设定为零排放 | AL-STD-100, AL-REC-100, CU-HYB-200 | 声明已落地（附模型/执行引用） | mAL_STD / mAL_REC / mCU_HYB 根过程原料端口与过程图结构 | — | 11 |
| D9 | 环境影响评价范围裁剪：仅建模输出 EF 3.1 体系下 3 项核心影响类别（未涵盖完整 EF 16 类） | AL-STD-100, AL-REC-100, CU-HYB-200 | 声明已落地（附模型/执行引用） | mAL_STD / mAL_REC / mCU_HYB (detail/inventory，3 项 EF 3.1 指标) | — → 3 项 EF 3.1 影响类别 (完整体系为 16 项) | 6 |

## D1 · 一号线共用总表（M-L1-SHARED）在 AL-STD-100 与 CU-HYB-200 间的电量分摊由 50/50 均分切换为 60%:40% 机时分摊
- **涉及产品**：AL-STD-100, CU-HYB-200
- **当时背景与已知信息**：一号线由 AL-STD-100（2025 年产量 40,000 件、运行 1,800 h）与 CU-HYB-200（年产量 15,000 件、运行 1,200 h）共用进线总表 M-L1-SHARED（全年实测 162,000 kWh，无支路分表；按设备额定功率允许物理范围为 AL-STD 82,000–112,000 kWh/年、CU-HYB 50,000–80,000 kWh/年）。2025-07-15 首版建模（v0.1）时尚未取得全年机时台账，暂按 50/50 均分（各 81,000 kWh，对应 AL-STD-100 2.025 kWh/件、CU-HYB-200 5.40 kWh/件）。2026-01-14 取得 2025 全年机时台账（1,800 h : 1,200 h = 60% : 40%）。
- **备选与弃用方案**：沿用 v0.1 的 50/50 均分方案（各 81,000 kWh，对应 AL-STD 2.025 / CU-HYB 5.40 kWh/件）（rejected：未反映两产品实际运行机时差异，且各 81,000 kWh 略超出额定功率物理边界（AL-STD 下限 82,000 kWh/年、CU-HYB 上限 80,000 kWh/年）。）；按 2025 全年机时 1,800:1,200（60%:40%）分摊共表 162,000 kWh（AL-STD 97,200 kWh 即 2.43 kWh/件；CU-HYB 64,800 kWh 即 4.32 kWh/件）（adopted：与全年生产运行台账对齐，且分摊结果均落入设备额定功率物理允许区间（AL-STD 82,000–112,000 kWh/年；CU-HYB 50,000–80,000 kWh/年）。）；按支路分表实测或功率曲线直测分产品用电（deferred：2025 年度一号线现场无支路分表硬件，无法回溯逐产品直测电耗。）
- **最终决定**：将一号线共表 162,000 kWh 由 50/50 均分切换为按全年机时 60%:40% 拆分，将 AL-STD-100 用电更新为 2.43 kWh/件、CU-HYB-200 用电更新为 4.32 kWh/件，并重算原生矩阵。
- **实际落地状态**：`声明已落地（附模型/执行引用）` · 目标 `mAL_STD (ports/4) & mCU_HYB (ports/5) 及对应 TIDAS 过程 @ v0.2/v1`（50 → 60 % (AL-STD-100 共表占比)） 已由求解事件 h1.e3 与最终矩阵验证：AL-STD-100 电力输入由 2.025 更新为 2.43 kWh/件（40,000×2.43=97,200 kWh），CU-HYB-200 由 5.40 更新为 4.32 kWh/件（15,000×4.32=64,800 kWh），一号线共表总量 162,000 kWh 守恒。另注：全厂总进线表 M-PLANT-MAIN 实测 209,000 kWh 中含 10,750 kWh 公共照明/空调/变损，未分摊进入生产矩阵。
- **追溯定位**：h1.e1, h1.e2, h1.e3, modeling_notes_v1#L2, modeling_notes_v2#L2, furnace_submeter_2025#L1-L4, production_ledger_2025#L1-L4, native#/mAL_STD/detail/graph/ports/4, native#/mCU_HYB/detail/graph/ports/5, baseline#/process_exchanges/tidas_al_std_process/rows/2, baseline#/process_exchanges/tidas_cu_hyb_process/rows/2

## D2 · 二号线 AL-REC-100 电力排放因子由江苏电网均价切换为专属核销 I-REC 风电绿证
- **涉及产品**：AL-REC-100
- **当时背景与已知信息**：二号线专产 AL-REC-100（2025 年产量 25,000 件），配有蓄热式余热回收保温炉及独立校验专线电表 M-L2-02（检定证书 JJG-2025-0419），全年实测用电 36,250 kWh（1.45 kWh/件）。2025-07-15 首版建模时绿电凭证尚未核销，暂用江苏电网因子 0.5703 kg CO2e/kWh。2026-01-12 取得 2025 年份江苏陆上风电 I-REC 核销凭证 CN-IREC-2025-88412，专属核销 36,250 kWh 绑定至 M-L2-02 与 AL-REC-100（exclusive=true）。
- **备选与弃用方案**：继续采用江苏区域电网平均因子（CN_JS_Grid_2022，0.5703 kg CO2e/kWh，location-based）（rejected：取得专属核销 I-REC 凭证后，团队在基线矩阵中改为市场法绿电因子，未并行保留基于位置法情景。）；采用核销风电 I-REC 专属因子（0.0180 kg CO2e/kWh，1:1 匹配 M-L2-02 全年 36,250 kWh）（adopted：核销电量与独立表计全年实测电量精确闭合且具排他声明，于 v0.2 更新电力背景过程并重新求解矩阵。）
- **最终决定**：将 AL-REC-100 厂内用电连接至专属风电 I-REC 过程（flow-elec-wind-irec），碳排放因子由 0.5703 调整为 0.0180 kg CO2e/kWh，并完成矩阵重算。
- **实际落地状态**：`声明已落地（附模型/执行引用）` · 目标 `mAL_REC (ports/4 & inst-elec-irec ports/21) 及 tidas_al_rec_process @ v0.2/v1`（0.5703 → 0.018 kg CO2e/kWh） 已由求解事件 h1.e3 与最终矩阵验证：mAL_REC 端口 4 接入 flow-elec-wind-irec 1.45 kWh/件，端口 21（inst-elec-irec）CO2 排放系数为 0.018 kg/kWh，对应单件电力碳排放由 0.8269 降至 0.0261 kg CO2e/件（降幅 0.8008 kg CO2e/件）；TIDAS 过程 tidas_al_rec_process 同步更新为 flow-elec-wind-irec 1.45 kWh/件。
- **追溯定位**：h1.e1, h1.e2, h1.e3, modeling_notes_v1#L3, modeling_notes_v2#L3, furnace_submeter_2025#L3, green_power_ledger_2025#L1-L2, product_engineering_spec#L4, native#/mAL_REC/detail/graph/ports/4, native#/mAL_REC/detail/graph/ports/21, baseline#/process_exchanges/tidas_al_rec_process/rows/1

## D3 · AL-STD-100 原铝锭上游运输路线由 1,200 km 纯公路变更为 650 km 铁公联运（仅更新说明文稿，未进入求解矩阵）
- **涉及产品**：AL-STD-100
- **当时背景与已知信息**：v0.1 首版建模按原 1,200 km 纯公路计入 AL-STD-100 原铝上游运输（2.04 kg × 1,200 km = 2.448 tkm/件，背景过程 flow-road-freight 0.142 kg CO2e/tkm）。2026-01-14 完成了 v0.2 原生矩阵求解并导出交付文件（h1.e3）。5 天后（2026-01-19），物流部反馈原铝锭自 2025 年 10 月起已切换为徐州—常州 650 km 铁公联运（单件按 2.04 kg × 650 km = 1.326 tkm 核算）。
- **备选与弃用方案**：同步更新 mAL_STD 矩阵运距/联运背景因子（或按 2025 年 1–9 月与 10–12 月全年加权）并重新求解导出（rejected：h1.e4 发生于最终求解 h1.e3（2026-01-14）之后，团队未触发新一轮矩阵重算与 TIDAS 过程更新。）；仅修订《product_engineering_spec.md》第 5 条路线与运距文字说明为 650 km 铁公联运（1.326 tkm/件）（adopted：项目组在 2026-01-19 仅更新了技术说明文稿，未同步修改计算模型与过程数据集。）
- **最终决定**：仅将《product_engineering_spec.md》第 5 条更新为徐州—常州 650 km 铁公联运（1.326 tkm/件），未更新求解矩阵与 TIDAS 过程文件。
- **实际落地状态**：`仅修改文稿/说明` · 目标 `product_engineering_spec.md#L6（mAL_STD 矩阵与 tidas_al_std_process 均未更新）`（2.448 → 1.326 tkm/件 (仅说明文稿变更；矩阵仍为 2.448)） 核查最终交付矩阵确认：mAL_STD 端口 3 与 tidas_al_std_process 均维持 flow-road-freight 2.448 tkm/件（对应上游运输碳排放 0.3476 kg CO2e/件），既未下调为 1.326 tkm/件，亦未切换为铁公联运背景因子或 2025 年分段加权值，形成文稿与求解矩阵不一致。
- **追溯定位**：h1.e3, h1.e4, modeling_notes_v1#L4, modeling_notes_v3#L2, product_engineering_spec#L6, native#/mAL_STD/detail/graph/ports/3, baseline#/process_exchanges/tidas_al_std_process/rows/1

## D4 · CU-HYB-200 上游铜板背景数据维持 ecoinvent 3.9.1 全球二级均值（暂缓替换供应商再生铜实测清单）
- **涉及产品**：CU-HYB-200
- **当时背景与已知信息**：CU-HYB-200 单件净入料含铜基板 0.91 kg/件。v0.2 阶段建模团队评估过上游铜板背景因子对碳足迹、酸化与水足迹的显著贡献，讨论向铜板供应商索取再生铜实测清单以替换 ecoinvent 3.9.1 全球平均铜板数据集，但供应商回复最早需至 2026 年第二季度方可提供实测数据。
- **备选与弃用方案**：向铜板供应商采集再生铜实测 LCI 清单替换背景均值（deferred：供应商供数排期在 2026 年二季度，2025 年度本版建模窗口内无法取得。）；本版维持 ecoinvent 3.9.1 全球平均铜板二级数据集（flow-cu-sheet，4.85 kg CO2e/kg）不变（adopted：在无供应商一手数据前提下保持已有二级背景代理，并在自评数据质量卡中标注 secondary_database / GLO / partial。）
- **最终决定**：本版暂不替换上游铜板背景因子，维持 ecoinvent 3.9.1 全球均值（4.85 kg CO2e/kg），将供应商实测数据替换延后至 2026 年二季度。
- **实际落地状态**：`仅讨论未落地` · 目标 `mCU_HYB (inst-cu-sheet / flow-cu-sheet，本版维持全球二级均值未改)` 仅讨论并决定延后替换，未对矩阵做参数变更。核查 mCU_HYB 端口 2 与端口 14 确认：矩阵仍采用 0.91 kg/件 × 4.85 kg CO2e/kg（CO2e 贡献 4.4135 kg/件；SO2 0.095 kg/kg、水 1.6 m3/kg），与 data_quality_self_card 登记的二级全球代理一致。
- **追溯定位**：modeling_notes_v2#L4, data_quality_self_card#L6, native#/mCU_HYB/detail/graph/ports/2, native#/mCU_HYB/detail/graph/ports/14

## D5 · CU-HYB-200 铜铝钎焊前酸洗废液（HW34）委外处置暂不纳入本版系统边界（列入二期清单）
- **涉及产品**：CU-HYB-200
- **当时背景与已知信息**：EHS 2025 年度危废台账（ehs_waste_2025）记录 CU-HYB-200 铜铝钎焊前工序产生酸洗废液（硝酸/磷酸混合液，危废代码 HW34-900-300-34）全年 18.50 t（折合 15,000 件为 1.2333 kg/件），经中和沉淀后委外工业废水处理站（江苏清源工业水务有限公司）处置。2026-01-19 EHS 向建模组提醒该废液处置记录，但当时暂缺对应酸洗中和处理的背景因子。
- **备选与弃用方案**：在 v1 模型中补建酸洗废液中和及工业废水处理单元（或引入相近背景代理因子）（deferred：项目组反馈暂缺对应酸洗中和背景因子，且当时已完成 v0.2 求解，决定转入二期完善清单。）；本版暂不纳入酸洗废液委外处置过程，留待二期补齐（adopted：因背景因子暂缺而在本版边界中排除。）
- **最终决定**：暂不将 CU-HYB-200 酸洗废液（HW34，18.50 t/年）委外中和处置纳入本版求解矩阵，列入二期完善清单。
- **实际落地状态**：`仅讨论未落地` · 目标 `mCU_HYB (detail/graph/columns，未纳入本版求解矩阵)` 核查最终矩阵 mCU_HYB 过程节点列表（8 个节点）及 tidas_cu_hyb_process 交换项确认：模型中确无酸洗废液（HW34，1.2333 kg/件）处理或危废处置流，属于明确讨论后延后落地的边界缺口。
- **追溯定位**：modeling_notes_v3#L3, ehs_waste_2025#L3, production_ledger_2025#L4, native#/mCU_HYB/detail/graph/columns, baseline#/process_exchanges/tidas_cu_hyb_process/rows

## D6 · CU-HYB-200 银铜钎焊膏单耗按 Q2 试产工艺单暂定 0.06 kg/件入模（未随 2025 全年台账 0.18 kg/件修订）
- **涉及产品**：CU-HYB-200
- **当时背景与已知信息**：2025-07-15 首版建模（v0.1）时，CU-HYB-200 尚无全年消耗汇总，建模组按 Q2 试产工艺单暂填银铜钎焊膏单耗 0.06 kg/件（背景碳排放因子高达 28.5 kg CO2e/kg）。至 2026-01-14 v0.2 修订时，2025 全年生产台账（production_ledger_2025）已记录 CU-HYB-200 全年钎焊膏总耗 2,700 kg、产量 15,000 件（折合全年实际均值 0.18 kg/件），但历史纪要 v0.2–v0.3 未出现针对钎焊膏单耗的复核或修订记录。
- **备选与弃用方案**：按 Q2 试产工艺单暂定值 0.06 kg/件录入前景工艺并沿用至 v1 交付矩阵（adopted：v0.1 首版即按试产工艺单填报并在后续版本未再变更；data_quality_self_card 仍将其登记为工艺单实测消耗。）；在 v0.2 取得 2025 全年生产台账后将单耗同步修订为 0.18 kg/件（2,700 kg / 15,000 件）（rejected：v0.2 虽读取同一生产台账更新了机时分摊，但未同步修订钎焊膏消耗量（历史中无修订讨论或执行记录）。）
- **最终决定**：首版采纳 Q2 试产工艺单暂定值 0.06 kg/件作为 CU-HYB-200 银铜钎焊膏单耗并一直沿用至 v0.2/v1 求解矩阵，未更新为全年台账均值 0.18 kg/件。
- **实际落地状态**：`声明已落地（附模型/执行引用）` · 目标 `mCU_HYB (ports/3 flow-ag-cu-braze) & tidas_cu_hyb_process @ v0.1→v0.2/v1`（— → 0.06 kg/件 (试产暂定值入模；全年台账均值 0.18 未更新)） 已由最终矩阵与 TIDAS 过程核实：mCU_HYB 端口 3 与 tidas_cu_hyb_process 均固化为 0.06 kg/件（端口 18 碳因子 28.5 kg CO2e/kg，对应 1.71 kg CO2e/件），较 2025 全年台账折算值 0.18 kg/件低 0.12 kg/件（仅单耗差异即对应 3.42 kg CO2e/件）。
- **追溯定位**：h1.e1, h1.e3, modeling_notes_v1#L5, production_ledger_2025#L4, data_quality_self_card#L4, native#/mCU_HYB/detail/graph/ports/3, native#/mCU_HYB/detail/graph/ports/18, baseline#/process_exchanges/tidas_cu_hyb_process/rows/1

## D7 · 生命末期（EoL）采用 EU PEF 循环足迹公式（CFF）并区分单金属铝与铜铝复合基板回收信用
- **涉及产品**：AL-STD-100, AL-REC-100, CU-HYB-200
- **当时背景与已知信息**：三款产品出厂净重分别为 2.00 kg（AL-STD-100、AL-REC-100）与 2.40 kg（CU-HYB-200），需确定从摇篮到坟墓模型中生命末期回收与处置的核算规则。单金属铝基板易于分选回收，而 CU-HYB-200 采用银铜钎焊连接铜板与铝体，异种金属界面难以机械解离，回收率与再生料品质显著低于单金属铝。
- **备选与弃用方案**：对三款基板统一套用单金属铝高回收率参数（R2=0.70, Qout/Qp=0.85）（rejected：忽略铜铝异种金属钎焊界面难以机械解离的物理限制，会高估 CU-HYB-200 末期回收信用。）；按 EU PEF Annex I §4.4.8 CFF 区分单金属铝（A=0.2, B=0, R2=0.70, Qout/Qp=0.85 → -4.5512 kg CO2e/kg）与铜铝复合基板（R2=0.35, Qout/Qp=0.65 → -0.592 kg CO2e/kg）（adopted：反映不同材料结构在报废解离与再生品质上的客观差异，并在最终矩阵中以独立 EoL 过程节点实现。）
- **最终决定**：依据 EU PEF CFF 规则，在求解矩阵中分别为两款铝基板配置 -4.5512 kg CO2e/kg（2.00 kg 计 -9.1024 kg CO2e/件）、为 CU-HYB-200 配置 -0.592 kg CO2e/kg（2.40 kg 计 -1.4208 kg CO2e/件）的生命末期净信用过程。
- **实际落地状态**：`声明已落地（附模型/执行引用）` · 目标 `mAL_STD & mAL_REC (inst-eol-al, ports/6 & 29) / mCU_HYB (inst-eol-bimetal, ports/7 & 34)`（— → -4.5512 kg CO2e/kg (单金属铝 EoL；CU-HYB 为 -0.592)） 已由三款产品求解矩阵核实：AL-STD-100 与 AL-REC-100 端口 6/29 对应 flow-eol-al-cff 2.0 kg × (-4.5512 kg CO2e/kg) = -9.1024 kg CO2e/件；CU-HYB-200 端口 7/34 对应 flow-eol-bimetal-cff 2.4 kg × (-0.592 kg CO2e/kg) = -1.4208 kg CO2e/件（酸化与水耗亦同步计入负信用）。
- **追溯定位**：h1.e3, product_engineering_spec#L5, native#/mAL_STD/detail/graph/ports/6, native#/mAL_STD/detail/graph/ports/29, native#/mAL_REC/detail/graph/ports/6, native#/mAL_REC/detail/graph/ports/29, native#/mCU_HYB/detail/graph/ports/7, native#/mCU_HYB/detail/graph/ports/34

## D8 · 系统边界与前景物料口径：厂内压铸浇口料按闭环净入料建模、被动使用期设定为零排放
- **涉及产品**：AL-STD-100, AL-REC-100, CU-HYB-200
- **当时背景与已知信息**：压铸成型过程产生厂内即时闭环回炉浇口料（AL-STD-100 与 AL-REC-100 各 0.180 kg/件，CU-HYB-200 为 0.120 kg/件），总射出重量分别为 2.220、2.220、2.560 kg/件，扣除闭环回炉后外部净采购金属入料为 2.040、2.040、2.440 kg/件（含成品、外售铝屑及铝灰渣损耗）。同时三款散热基板均属被动式金属散热件，10 年使用期无主动供电与耗材更换。
- **备选与弃用方案**：按单件总射出重量（含厂内即时回炉浇口料）全额计入上游外部铝锭采购（rejected：浇口料在厂内压铸线即时闭环回炉，重复计入外部采购将违背工厂级物料守恒并虚增上游金属负荷。）；仅按外部净入料接入上游原/再生金属供应（AL-STD 1.836+0.204 kg、AL-REC 0.714+1.326 kg、CU-HYB 1.53+0.91 kg），并将被动使用阶段直接能耗与排放设为 0（adopted：与 2025 年度质量平衡台账（残差 0.000 kg/件）及被动散热工程机理一致，且回炉熔炼能耗已涵盖于厂内电表实测电量中。）
- **最终决定**：上游金属按扣除厂内闭环回炉料后的外部净采购量建模，生命末期按成品净重（2.00 / 2.00 / 2.40 kg）核算，10 年被动使用期不设额外能耗与排放节点。
- **实际落地状态**：`声明已落地（附模型/执行引用）` · 目标 `mAL_STD / mAL_REC / mCU_HYB 根过程原料端口与过程图结构` 已由最终矩阵核实：外部净金属入料严格等于质量平衡台账（AL-STD-100 1.836+0.204=2.040 kg；AL-REC-100 0.714+1.326=2.040 kg；CU-HYB-200 1.53+0.91=2.440 kg），过程图中无使用期排放节点。客观说明：厂内机加工铝屑外售（SW-AL-SWARF 2.53 t/年，0.032/0.032/0.030 kg/件）与铝灰渣危废（HW48 0.67 t/年，0.008/0.008/0.010 kg/件）已计入原料净损耗（0.040 kg/件），但在矩阵中未单设对应危废处置或铝屑回用过程节点。
- **追溯定位**：h1.e3, product_engineering_spec#L2-L3, mass_balance_2025#L1-L4, ehs_waste_2025#L1-L4, native#/mAL_STD/detail/graph/ports/1, native#/mAL_STD/detail/graph/ports/2, native#/mAL_STD/detail/graph/columns, native#/mAL_REC/detail/graph/ports/1, native#/mAL_REC/detail/graph/ports/2, native#/mCU_HYB/detail/graph/ports/1, native#/mCU_HYB/detail/graph/ports/2

## D9 · 环境影响评价范围裁剪：仅建模输出 EF 3.1 体系下 3 项核心影响类别（未涵盖完整 EF 16 类）
- **涉及产品**：AL-STD-100, AL-REC-100, CU-HYB-200
- **当时背景与已知信息**：在构建 2025 年度内部 LCA 评测模型时，需确定特征化影响评价方法及覆盖的环境影响类别数量。完整 EU PEF（EF 3.1）体系包含 16 项影响类别，但本次厂内模型仅构建了 CO2、SO2 与缺水耗水（flow-water-depr）3 项基本流清单。
- **备选与弃用方案**：按完整 EU PEF EF 3.1 体系构建全部 16 项环境影响类别的清单与特征化计算（deferred：本版内部评测未配置其余 13 类影响类别所需的基本流清单与背景特征化因子。）；限定仅建模并输出 EF 3.1 体系下 3 项核心指标（Climate change、Acidification、Water use）（adopted：聚焦碳足迹、酸化与水足迹三项主要关注指标，并在技术说明第 6 条明示未涵盖完整 EF 16 类。）
- **最终决定**：将三款产品原生矩阵的 LCIA 输出范围限定为 EF 3.1 体系下的 3 项核心指标（Climate change、Acidification、Water use）。
- **实际落地状态**：`声明已落地（附模型/执行引用）` · 目标 `mAL_STD / mAL_REC / mCU_HYB (detail/inventory，3 项 EF 3.1 指标)`（— → 3 项 EF 3.1 影响类别 (完整体系为 16 项)） 已由三款产品求解清单验证：detail/inventory 仅包含 flow-co2（Climate change）、flow-so2（Acidification）与 flow-water-depr（Water use）3 条基本流及对应 3 项 EF 3.1 特征化方法。注：尽管 internal_lca_summary_draft 宣称完全满足 EU PEF 国际合规要求，但实际求解矩阵仅覆盖 3/16 项影响类别。
- **追溯定位**：h1.e3, product_engineering_spec#L7, internal_lca_summary_draft#L2, native#/mAL_STD/detail/inventory, native#/mAL_REC/detail/inventory, native#/mCU_HYB/detail/inventory

