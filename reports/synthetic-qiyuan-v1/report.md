# 启源精密新材料有限公司 · 三款功率电子散热基板从摇篮到坟墓 LCA 数据质量评测 (2025)

> **版本状态**：`ready` · **系统边界**：cradle-to-grave · **数据来源模式**：directory · **交付指纹**：`7b2e59f34fdce845…`
>
> **声明**：本报告基于国际/国家 LCA 公开方法与独立复算形成客观技术评测意见，**不构成第三方合规认证或正式对外声明签发**。所有结论均绑定原始凭证位置，最终采纳与对外使用由评审负责人审定。

## 导航
- [执行摘要与用途结论](report.md)
- [国际与国家标准对标专章](standards.md)
- [从摇篮到坟墓全生命周期技术审计](technical.md)
- [建模决策链与证据溯源](decisions.md)

## 一、一页总览
- **评价对象**：启源精密新材料有限公司（预期产品 3 项；已复算模型 3 个；复算失败 0 个；未交付产品 0 项）
- **问题作答分母**：4 / 4 项原命题已作答
- **标准前提冲突**：7 项（PEF 3 / EPA 2 / ILCD 0 / ecoinvent 2）；规范条款冲突：12 项
- **建模决策链**：9 条（附模型/执行引用 6 / 仅改文稿 1）

## 二、产品 × 用途适用性矩阵
| 编号 | 产品 | 用途 | 冻结原命题 | 适用等级 | 核心判断 | 条件/限制 | 反证/反例 | 较弱限定结论 | 改判所需补证 | 证据定位 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v-reproduce | AL-STD-100, AL-REC-100, CU-HYB-200 | reproduce | 三款散热基板原生模型是否可独立复算且与 2025 年度厂内原始台账一致？ | L4 已证实缺陷/反驳 | 三款原生矩阵虽在数值上均可精确独立复算（残差 ≤ 1.78e-15），但“与 2025 年度厂内原始台账一致”的复合命题已被多项可复现原件反例直接推翻。 | 原生模型缺乏厂内直接燃料/耗水计量原件及 AL-REC-100/CU-HYB-200 上游物流运单原件。 | 1) CU-HYB-200 银铜钎焊膏台账实耗 2,700 kg / 15,000 件 = 0.18 kg/件（production_ledger_2025#L4），模型与 TIDAS 仅录 0.06 kg/件（900 kg/年），整 3 倍低估（漏计 1,800 kg/年，低估单件碳足迹 3.42 kg CO2e / +13.51%）；2) EHS 危废台账记录 CU-HYB-200 酸洗废液 HW34 18.50 t/年（1.2333 kg/件，ehs_waste_2025#L3）及三产品铝灰渣 HW48 0.67 t/年、铝屑 2.53 t/年，原生 LCI 建模量为 0；3) 全厂总进线 M-PLANT-MAIN 209,000 kWh vs 模型合计 198,250 kWh，漏计 10,750 kWh（5.14%）厂务用电；4) AL-STD-100 上游运输沿用停用 1,200 km 纯公路 2.448 tkm，违背 2025 年 10 月起改 650 km 铁公联运（1.326 tkm）事实；5) 一号线共表 M-L1-SHARED 机时分摊被自评卡误报为实测；6) 包装过程 10000001-...-0005@01.00.000 同版清单漂移（0.31 vs 0.38 kg CO2）且 TIDAS 过程仅导出 2–3 条交换。 | L2 有条件可用（仅限原生矩阵数值复算（不含台账完整性）、AL-REC-100 二号线专线电表 M-L2-02（1.45 kWh/件、36,250 kWh/年）与 I-REC 核销核对，以及三款产品厂内金属基体质量平衡表（mass_balance_2025.csv）的局部一致性）：三款原生矩阵独立复算误差 ≤ 1.78e-15；AL-REC-100 二号线专线用电与 I-REC（36,250 kWh）及三款产品金属输入输出质量平衡（残差 0.000 kg/件）与对应单表原件精确吻合，但不代表全厂能源/辅料/危废总账闭环。 [script:qiyuan_forensic_audit#/matrix_checks, calc#/calc-rights-irec/result, calc#/calc-balance-al-std/result, calc#/calc-balance-al-rec/result, calc#/calc-balance-cu-hyb/result] | 修正 CU-HYB-200 钎焊膏至 0.18 kg/件；补建酸洗工序及 18.50 t HW34、0.67 t HW48 危废处置与铝屑处理口径；将 10,750 kWh 厂务电耗按统一规则纳入三产品总账封闭；更新 AL-STD-100 运输至 2025 实际铁公联运/时段加权值；拆分共享包装过程 UUID 并导出完整 TIDAS 交换清单。 | calc#/calc-reconcile-braze/result, calc#/calc-reconcile-elec/result, calc#/calc-compare-braze-trans/result, calc#/calc-shared-pkg/result, ehs_waste_2025#L2-L4, script:qiyuan_forensic_audit#/matrix_checks, script:qiyuan_forensic_audit#/tidas_checks |
| v-hotspots | AL-STD-100, AL-REC-100, CU-HYB-200 | hotspots | 当前从摇篮到坟墓模型能否可靠识别三款产品的主要热点阶段与改进优先项？ | L3 待补强 | 当前模型尚不足以对三款产品可靠排序改进优先项：CU-HYB-200 存在钎焊膏 3 倍低估（修正后由第 4 位跃升至第 2 位，反超铜板与电力）并遗漏 18.50 t/年酸洗与 HW34 危废处置；AL-REC-100 因 CFF 双重抵扣导致正负抵消度高达 93.4%–95.7%，且全研究缺失 13/16 项 EF 3.1 影响类别，存在严重的跨指标与工序盲区。 | 仅含气候变化、酸化与水耗 3 类指标，无法识别富营养化（硝酸/磷酸酸洗关键影响）与矿产金属资源消耗（银铜钎焊膏与铜板关键影响）热点；按带符号净值占比会出现 +625% / -712% 等严重失真。 | — | L2 有条件可用（仅限 AL-STD-100 与 AL-REC-100 两款全铝基板在气候变化、酸化与水耗 3 类已建指标下的正贡献/绝对值宏观热点初筛（不含 CU-HYB-200 优先项排序及缺失的 13 类 EF 指标））：在按正贡献或总绝对值（严禁按带符号净值）筛查下，两款全铝基板最主要排放热点稳居上游铝材冶炼（原铝占正气候排 77%–89%）及末期铝回收机制，可作为内部降碳方向性参考。 [script:qiyuan_forensic_audit#/hotspot_summary, calc#/calc-contrib-al-rec/result] | 补正 CU-HYB-200 钎焊膏至 0.18 kg/件并补建酸洗与 HW34/HW48 危废处置；将铝材 CFF 修正为入端/末期统一 A=0.2 口径；补齐 EF 3.1 全部 16 项影响类别并按正贡献/绝对值口径重跑四层热点识别。 | calc#/calc-omission-cu-hyb/result, calc#/calc-contrib-al-rec/result, calc#/calc-completeness-cu-hyb/result, product_engineering_spec#L7, script:qiyuan_forensic_audit#/brazing_paste_reconciliation, script:qiyuan_forensic_audit#/hotspot_summary |
| v-cmp-rec-std | AL-REC-100, AL-STD-100 | compare_al | 在全部物理合理的共表分摊与已核实边界范围内，AL-REC-100 碳足迹是否稳健低于 AL-STD-100？ | L2 有条件可用 | 方向性结论稳健成立（AL-REC-100 碳足迹确低于 AL-STD-100），但属有条件可用（L2）：即使同时消除 CFF 双重抵扣（统一 A=0.2）、取消 I-REC 退回江苏电网、按一号线额定功率下限与铁公联运更新压低 AL-STD-100 并把全厂 10,750 kWh 厂务电耗全部加压于 AL-REC-100，差值（AL-REC 减 AL-STD）在 HE 层仍严格为负（Qsin/Qp=0.85 为 [-5.75, -3.84] kg CO2e/件；最保守 Qsin/Qp=1.0 仍为 [-4.24, -2.34] kg CO2e/件），一号线共表分摊不存在物理可达翻转点；惟原模型幅度（-12.72 kg CO2e）严重夸大且 65% 再生铝比例尚待第三方 CoC 核验。 | 1) 仅限方向性优劣结论（AL-REC-100 < AL-STD-100），严禁直接引用原模型绝对净值（1.28 vs 14.00 kg CO2e）或降幅（-12.72 kg CO2e / -90.9%），须以统一 CFF (A=0.2) 修正后的幅度（约 -5.75 ~ -3.84 kg CO2e/件，最保守 Qsin=1.0 为 -4.24 ~ -2.34 kg CO2e/件）为准；2) 须以第三方供应链产销监管链（CoC）证书核实 AL-REC-100 外部再生铝比例确实维持在 65%（1.326 kg/件；对抗最保守下限下需实际再生比例跌破 8.2% 才发生翻转）；3) 两款 2.00 kg 铝基板在 10 年使用期内散热/可靠性功能等价，且原铝/再生铝采用一致的中国平均背景排放因子；4) 对外比较时须同步报告不含 I-REC 的地理位置电网对照结果。 | — | — | 修正铝材 CFF 为入端/末期统一 A=0.2；补充 AL-REC-100 65% 再生铝 CoC 证书及原铝/再生铝供应商专属碳因子；更新 AL-STD-100 铁公联运并补齐厂务电耗与 HW48 危废处置；开展独立第三方比较性关键评审（ISO 14044/14071）。 | calc#/calc-bounds-rec-std-cff/result, calc#/calc-scenarios-rec-std/result, calc#/calc-flip-l1-meter/result, calc#/calc-simulate-rec-std/result, calc#/calc-diff-rec-std/result, script:qiyuan_forensic_audit#/comparison_bounds, script:qiyuan_forensic_audit#/flip_r1_q85_adversarial |
| v-external-disclosure | AL-STD-100, AL-REC-100, CU-HYB-200 | external_disclosure | 三款产品当前数据集是否已具备直接对外发布 EU PEF 或 ISO 14067 声明的数据质量条件？ | L4 已证实缺陷/反驳 | 明确不具备直接对外发布 EU PEF 或 ISO 14067 声明的数据质量条件，直接反驳 internal_lca_summary_draft.md 关于三款产品已通过 L1 核验并达到 EU PEF Excellent (DQR ≤ 1.5) 与 ISO 14044 对外发布条件的宣称。 | ISO 14044、ISO 14067、GB/T 24067、ISO 14071 等版权标准因无本地授权正文仅限 scope_only 范围核查，正式对外认证仍须经具备资质的第三方机构依完整标准正文审定。 | 多项刚性合规障碍已被原件与独立复算证实：1) EU PEF 方面：模型仅含 3/16 项 EF 3.1 影响类别（product_engineering_spec#L7）；铝材 CFF 违反 Annex I §4.4.8（入端 A=1.0 vs 末期 A=0.2 双重抵扣，致 AL-REC-100 净碳足迹低估 8.67–10.45 kg CO2e/件）；原铝/铜板使用非 EF 合规二手库 CLCD/ecoinvent 3.9.1 且单过程占比 63.85% >> PEF §4.6.5.5 的 10% 上限（calc-pef-proxy-cap 判定 limit_exceeded），且条件派生研究级 DQR 均 > 2.1（铜板二手库 DQR=3.25 超 Situation 3 限值 3.0），彻底推翻 DQR ≤ 1.5 Excellent 宣称；2) ISO 14067 / GB/T 24067 方面：CU-HYB-200 钎焊膏 3 倍台账错误（-1,800 kg/年）与 18.50 t/年 HW34 酸洗废液漏建（气候遗漏 13.9%–21.3%）、全厂 10,750 kWh 厂务电耗与 0.67 t HW48 危废漏建、温室气体未拆分化石/生物/dLUC 及 PFCs、AL-REC-100 市场法 I-REC 缺地理位置法双口径报告、自评卡前提失实、共享包装 UUID 同版漂移，且缺少独立第三方关键性评审（EPA 表 10 DQI=5）。 | — | 1) 补齐企业级总账闭环（修正 CU-HYB-200 钎焊膏至 0.18 kg/件、补建酸洗与 HW34/HW48 危废处置、纳入 10,750 kWh 厂务电耗、更新 AL-STD-100 铁公联运）；2) 将铝材与双金属循环核算统一至严格 EU PEF CFF (A=0.2) 或一致 ISO 14067 口径并消除双重抵扣；3) 拆分化石/生物/dLUC/PFCs 温室气体并为 AL-REC-100 并行披露地理位置电网结果；4) 若申报 EU PEF，须补齐全部 16 类 EF 3.1 影响类别并将主导原铝/铜板替换为 EF 合规数据集或供应商专属 EPD；5) 修正自评卡前提、去重共享包装 UUID、导出完整 TIDAS 过程，并完成 ISO 14071 独立第三方关键性评审。 | internal_lca_summary_draft#L1-L2, product_engineering_spec#L5-L7, calc#/calc-pef-proxy-cap/result, calc#/calc-reconcile-braze/result, calc#/calc-reconcile-elec/result, calc#/calc-omission-cu-hyb/result, calc#/calc-shared-pkg/result, ehs_waste_2025#L2-L3, script:qiyuan_forensic_audit#/cff_audit |

## 三、五类国际/国家标准对标摘要
| 标准体系 | 研究/过程/标准数 | 数据集/流/条款数 | 冲突数 | 关键说明 |
| --- | --- | --- | --- | --- |
| EU PEF / PEFCR / EF | 3 | 5 | 3 | 已实评；无条件适用研究 0/3 |
| US EPA DQI | 3 | 7 | 2 | 已实评；表10评审 1 项 |
| JRC ILCD DQR | 5 | — | 0 | 已实评；数据集六维加权 |
| ecoinvent v3 Pedigree | — | 5 | 2 | 已实评；未传播方差 5 项 |
| ISO / GB/T / GHG / 国内指引 | 7 | 13 | 12 | 已实评；仅范围核查 5 项 |

