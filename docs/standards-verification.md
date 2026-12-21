# 五类国际与国家 LCA 标准算子独立科学核验报告 (v7 对齐)

本文档记录对本工作台已实现的五类国际/国家标准算子与对账逻辑的**独立原始规范核验**结果。核验不依赖既有仓内单元测试，而是对照原始公开规范原文、官方算例与独立解析手算逐条比对，明确给出：已核实一致的公式与表项、核验发现并修正的偏差、以及程序不替代人工审定的已知边界与原表歧义区。

在 **v7（`7.0.0`）** 架构下，这五类经核验的权威标准路径直接映射到**六大评价方面（Ⅰ–Ⅵ）**，全面替代已废除的旧版 `L1–L4` / `V1–V4` 自创分级；所有标准算子、前提冲突判定与 `declared_claims` 核验对 `root_cause: "background_db_gap"` 一律保持**零豁免**。

> **复现说明**：本文列出的全部官方算例与解析基准均已固化为独立断言，见 [tests/test_calculators.py](../tests/test_calculators.py)（`test_primary_standard_published_worked_examples`）与 [tests/test_standards.py](../tests/test_standards.py)（`test_honest_3state_premise_status_and_ecoinvent_footnote6`），可通过 `make test` 一键复核。

---

## 一、原始权威文本核验来源与六大方面归属

| 标准体系 | 核验依据（原始出版物） | 核验深度 | 对应实现文件 | v7 归属方面 |
|---|---|---|---|---|
| **1. EU PEF / PEFCR / EF 3.1** | European Commission Recommendation (EU) 2021/2279 Annex I（含 2022-05-23 勘误） | 公开条款、表 20–29、§4.4.8、§4.6.4、§4.6.5、§6.3 逐条核对 | `evaluation/analysis/{data_quality,significance,modelling,measure}.py`, `evaluation/standards_eval.py` | 热点→Ⅰ；截断→Ⅱ；DNM/DQR→Ⅲ；CFF→Ⅳ |
| **2. US EPA DQI** | US EPA/600/R-16/096 (*Guidance on Data Quality Assessment for Life Cycle Inventory Data*, 2016) | 逐页核对官方 PDF 原文（表 5–13、图 1–2、式 1 及 Tub Grinder 官方算例） | `evaluation/analysis/{data_quality,completeness_methods,exchange_quality}.py`, `evaluation/standards_eval.py` | 表 12 完整性→Ⅱ；流级五维与表 10 评审→Ⅲ |
| **3. JRC ILCD DQR** | JRC ILCD Handbook: *General guide for Life Cycle Assessment – Detailed guidance* (2010) | 逐页核对官方 PDF 原文 Annex A（表 5–8、式 3、脚注 218–221） | `evaluation/analysis/data_quality.py`, `evaluation/standards_eval.py` | 数据集六维 DQR→Ⅲ |
| **4. ecoinvent v3 Pedigree** | Weidema et al. (2013), *Overview and methodology: Data quality guideline for the ecoinvent database version 3*, Report No. 1 | 逐页核对官方 PDF 原文 §10.1–10.3（表 10.3–10.5、脚注 5–6、方差叠加公式） | `evaluation/analysis/{data_quality,propagation,uncertainty}.py`, `evaluation/standards_eval.py` | 谱系方差与配对传播→Ⅴ |
| **5. 基础标准与国内指引** | ISO 14040/14044/14067/14025/14027/14071/14072/14074、GB/T 24040/24044/24067-2024/43620、GHG Protocol Product Standard (2011)、生态环境部《产品碳足迹因子数据库建设工作指引》(2025)、TIDAS | 公开指南逐节核查；受版权保护之 ISO/GB/T 严格限定为 `scope_only` 诚实护栏 | `standards/sources.json`, `evaluation/standards_eval.py` | 按标准代码与条款主题映射至 Ⅰ–Ⅵ |

---

## 二、五类标准逐项公式、表项与算例核验矩阵

### 1. EU PEF / PEFCR / EF 3.1

| 规范条款 | 原规范要求 | 代码实现核查结果 | 已知边界 / 审慎说明 |
|---|---|---|---|
| **Annex I 表 22（DQR 分档）** | `DQR = (TeR + GeR + TiR + P) / 4`；≤1.5 Excellent，(1.5, 2.0] Very good，(2.0, 3.0] Good，(3.0, 4.0] Fair，>4.0 Poor | **一致**（`data_quality.py:pef_band` 使用精确 `Fraction`，杜绝浮点舍入越档） | `1.500001` 严格落入 Very good |
| **§4.6.5.2 & 表 23（企业专属数据集）** | 最相关活动数据取占**数据集总环境影响** ≥80% 项，最相关直接基本流取占**直接基本流总影响** ≥80% 项；`P=1` 涵盖经外部核验的实测或计算，`P=2` 为内部核验并经合理性检查，`P=3` 为未检查或经合理性检查的计算估算；单项上限 `TeR/TiR/GeR ≤ 2`、`P ≤ 3`，数据集整体 `DQR ≤ 1.5` | **一致**（`data_quality.py:company` 精确区分活动数据 `target=total` 与直接基本流 `target=None`；`standards_eval.py` 允许 `verified_calculation + independent_verified=True` 获得 `P=1`） | 若直接基本流占比 >20% 导致活动数据总和无法达到总影响 80%（如水泥煅烧等高直排工艺），算子返回 `state="unresolved"` 提示人工按行业 PEFCR 处置，不私自改写分母 |
| **§4.6.5.3–4.6.5.4 & 表 25（二级数据集）** | DNM 情形 2.2 替换电力与运输后原 `GeR` 降低 30%（`×0.7`），`TeR/TiR` 按表 25 重评，`P` 保持原值；情形 3 使用聚合二级库并按表 25 重评；`TiR` 按超 `valid_until` 的 `≤0 / ≤+2y / ≤+4y / ≤+6y / >+6y` 分别判 1–5 档；限值 `DQR ≤ 3.0` | **一致**（`data_quality.py:secondary`, `time_score`） | 若原 `GeR=1` 乘 `0.7` 得 `0.7 < 1`，算子返回 `unresolved` 提醒核对适用规则，不擅自截断 |
| **§4.6.5.5（ILCD-EL 代理 10% 上限）** | 非 EF 合规 ILCD-EL 代理累计贡献 `≤10%` 时排除于研究级 DQR 重算；`>10%` 则触发 `limit_exceeded` | **一致**（`data_quality.py:pef`, `standards_eval.py:_eval_pef` 阻断超限产品输出局部研究级 DQR） | 仅检查已声明的累计占比，实际占比真实性需结合矩阵贡献核对 |
| **§4.6.5.8（研究级 DQR 聚合与单碳范围适配）** | 仅基于最相关过程按总 EF 单一评分权重分别加权平均 `TeR, TiR, GeR, P`，再求四维均值 | **一致**（`standards_eval.py:_eval_pef` 强制从已算底层数据集派生；缺失底层明细一律返回 `state="unresolved"`；v7 当 `intake.indicators` 仅含单碳足迹如 `GWP100` 且未提交 PEF 块时自动标记 `pef` 为 `not_applicable`） | 若在单碳范围或原生轴不足 EF 16 类时显式评估研究级 DQR，程序仍自动挂载 EF 类别范围 caveat 并禁止 `unconditional_eligible` |
| **§6.3.1–6.3.5（四层热点识别）** | 重要类别 ≥80%（至少 3 类）；重要阶段 >80%，若使用阶段**严格大于 50%**（§6.3.2：`share > 0.5`）则另行排除使用阶段重算；重要过程 >80%（绝对值），若使用阶段**小于 50%**（§6.3.3：`share < 0.5`）全周期统一识别，否则（`≥50%`）分使用阶段与其余阶段分别识别；重要基本流 ≥80%（绝对值） | **一致**（核对原规范确认 `significance.py` 中 §6.3.2 `>0.5` 与 §6.3.3 `<0.5` 的细微差异严格忠实于原文） | 输入须为同版 EF 归一化/加权结果 |
| **§4.6.4（3% 截断规则）** | 过程级（质量、能量及每项影响类别）严格 `<3%`；过程+流级（质量、能量、单一评分）`≤3%` | **一致**（`measure.py:cutoff`, `cutoff_details` 使用精确 `Fraction` 判别） | 截断分子分母须为全系统同口径最终排除项 |
| **§4.4.8（循环足迹公式 CFF）** | 材料项 $(1-R_1)E_v + R_1(AE_{\text{rec}} + (1-A)E_v\frac{Q_{s,\text{in}}}{Q_p}) + (1-A)R_2(E_{\text{rec,EoL}} - E_v^*\frac{Q_{s,\text{out}}}{Q_p})$；能量项 $(1-B)R_3(E_{ER} - \text{LHV}(X_{ER,h}E_{SE,h} + X_{ER,e}E_{SE,e}))$；处置项 $(1-R_2-R_3)E_d$；$A\in[0.2,0.8]$，默认 $B=0$ | **一致**（`modelling.py:cff` 与独立解析手算误差 `<1e-12`） | 质量比 $Q_s/Q_p$ 及 $A/B$ 取值合理性须结合 Annex C 与物理证据审定 |

### 2. US EPA/600/R-16/096（逐页对照官方 PDF 核验）

| 规范表项 | 官方 PDF 原文口径 | 代码实现核查结果 | 独立算例 / 边界核验 |
|---|---|---|---|
| **表 5（Flow Reliability，p. 10）** | 1=已核实实测；2=已核实计算或未核实实测；3=未核实计算；4=有文档估算；5=无文档估算。原文明确规定：**计算与模型在任何情况下不得评 1 分** | **一致**（`data_quality.py:epa`, `standards_eval.py:_reconcile_epa_flow` 严禁任何计算/分摊数据评 1 分） | 已对照 p. 10 原文逐句确认 |
| **表 6（Temporal Correlation，p. 11）** | 1=`<3y`, 2=`<6y`, 3=`<10y`, 4=`<15y`, 5=未知或 `>15y`（原文存在恰好 `15y` 处的表面空隙） | **一致**（`years == 15` 显式返回 `None` 与 `state="boundary_review"`，不擅自替表填补） | `0, 2.9→1`, `3→2`, `6→3`, `10→4`, `15→boundary_review`, `15.1/None→5` |
| **表 7（Geographical Correlation，p. 12）** | 1=同分辨率同区域，2=差1级相关，3=差2级相关，4=超2级相关，5=不同区域 | **一致** | — |
| **表 8（Technological Correlation，p. 13）** | 按工艺设计、运行条件、物料质量、工艺规模四类匹配数判 1–5 分（全同=1，全异=5） | **一致**（`5 - sum(matched)`） | — |
| **表 9（Data Collection Methods，p. 14）** | 1=`>80%` 充足周期；2=`60–79%` 充足或 `>80%` 较短；3=`40–59%` 充足或 `60–79%` 较短；4=`<40%` 充足或 `40–59%` 较短；5=未知或少数厂点较短周期 | **一致**（`(0.79, 0.80]` 与 `(0.59, 0.60)` 显式返回 `boundary_review`） | 原表确实印 `>80%` 与 `60-79%`，未归属 `80%` 及小数空隙 |
| **表 10（Process Review，p. 15）** | 1=至少两类独立第三方评审（如 LCA 与行业专家）；2=至少两类评审且含至少一类第三方；3=第三方评审；4=内部评审；5=无文档评审 | **一致**（`exchange_quality.py:reviewed` 按**独立评审专家类型去重**而非按人数计数） | 两位同类型第三方仅得 3 分，符合脚注 1 |
| **表 12 & 表 13（Process Completeness，p. 16–26）** | 不适用流型权重置零后按式 [1] 重归一至 100 分；分档：`>80%`=1, `60–79%`=2, `40–59%`=3, `<40%`=4 | **一致**（**官方 Tub Grinder 表 13 算例**：原始适用权重 `[1,2,4,1,1,1,1]` 共 11，已评/预期 `[1/1, 1/1, 2/3, 0/1, 0/1, 1/1, 0/1]`，算子得精确值 `2000/33 = 60.6061%` [原表取整印 61]、`DQI=2`，完全一致！） | `(79, 80]` 与 `(59, 60)` 保持 `boundary_review` |

### 3. JRC ILCD Handbook (2010)（逐页对照官方 PDF 核验）

| 规范条款 | 官方 PDF 原文口径 | 代码实现核查结果 | 独立算例核验 |
|---|---|---|---|
| **Annex A 式 3 & 表 7（p. 332–333）** | $\text{DQR} = (\text{TeR}+\text{GR}+\text{TiR}+C+P+M + 4X_w)/(i+4)$；0 表示有据不适用且不计入 $i$；最弱项 $X_w$ 即使并列亦只额外乘 4 一次（脚注 220）；分档：$\le 1.6$ High，$(1.6, 3.0]$ Basic，$(3.0, 4.0]$ Data estimate | **一致**（`data_quality.py:ilcd`, `ilcd_band` 使用精确 `Fraction`） | **官方表 8 算例**：`TeR=1, GR=0, TiR=3, C=2, P=3, M=2` → `(1+3+2+3+2+4×3)/(5+4) = 23/9 = 2.5556`（原文印 `2.56`）、`"basic"`，完全一致！ |

### 4. ecoinvent v3 Pedigree & 不确定性传播（逐页对照官方 PDF 核验）

| 规范条款 | 官方 PDF 原文口径 | 代码实现核查结果 | 核验发现与修正 |
|---|---|---|---|
| **表 10.5（附加方差矩阵，p. 77）** | 5 维 × 5 档共 25 个基础正态分布方差 $\sigma_i^2$：Reliability `[0, 0.0006, 0.002, 0.008, 0.04]`；Completeness `[0, 0.0001, 0.0006, 0.002, 0.008]`；Temporal `[0, 0.0002, 0.002, 0.008, 0.04]`；Geographic `[0, 2.5e-5, 0.0001, 0.0006, 0.002]`；Technology `[0, 0.0006, 0.008, 0.04, 0.12]` | **25 项全部 100% 一致**（`data_quality.py:VARIANCE`） | — |
| **§10.1–10.2（方差叠加与对数正态，p. 74–77）** | 独立分量假设下 $\sigma_{\text{total}}^2 = \sigma_b^2 + \sum \sigma_i^2$；$\mu=\ln(\text{median})$，$\sigma=\sqrt{\sigma_{\text{total}}^2}$，算术均值 $\text{median}\cdot e^{\sigma^2/2}$，95% 置信因子 $e^{2\sigma}$；**参考产品不叠加谱系方差**（p. 76） | **一致**（`propagation.py:lognormal`, `standards_eval.py:_reconcile_ecoinvent` 拦截 `reference_product` 与 `already_included` 双计） | **修正 1 项前提对账偏差**：依据 Weidema (2013) **表 10.4 脚注 6（p. 76）**，*基于实测输入的已核实计算可评 1 分，仅含假设的计算才降为 2 或 3 分*（区别于 US EPA 表 5 严禁计算评 1 分）。仅当 `verified_calculation + independent_verified=True` 时放行 ecoinvent `reliability=1`，而共表分摊/未核实计算仍严格拦截 |
| **配对传播与全局敏感性** | 共享变量跨比较对象配对抽样（保留协方差）；Jansen (1999) / Saltelli (2010) 一阶 $S_i = 1 - \frac{\text{mean}((f_B - f_{AB}^{(i)})^2)}{2V}$ 与总效 $S_{Ti} = \frac{\text{mean}((f_A - f_{AB}^{(i)})^2)}{2V}$；Morris 网格步长 $\Delta = \frac{p/2}{p-1}$ | **一致**（`propagation.py:propagate`, `uncertainty.py:simulate/sensitivity/morris` 已通过线性解析基准 $y=2x_1+x_2$ 验算 $S_1\approx 0.8, S_2\approx 0.2$） | 响应面代理仅代表显式输入函数，不替代完整矩阵重解；模型结构误差与人工录入错误不在谱系方差覆盖范围内（§10.3）；未接入全模型传播的谱系方差须标 `propagated: false` 并纳入 `remediation_backlog.json` |

### 5. 基础标准、国标与碳足迹/声明规范（诚实深度护栏）

- **公开指南**（`GHG` 2011、`CN` 生态环境部 2025 指引）：登记官方公开地址与章节检查范围，核查深度标为 `public_guide`。
- **受版权保护标准**（`ISO40`, `ISO`, `CFP`, `GB`, `GBCFP`, `FORMAT`, `EPD`, `REVIEW`, `TIDAS`）：在 [standards/sources.json](../standards/sources.json) 标记为 `仅范围`；除非评审者显式提供授权正文引用 `authorized_text_refs`，程序强制保持 `depth="scope_only"` 并将任何 `supported` 自动降级为 `scope_checked`，同时在硬不变量 2 中阻断仅靠 `scope_only` 标准将 `declared_claims` 判为 `met`。

---

## 三、核验结论与审定边界

1. **定量公式与表项准确**：五类标准核心算子中，EU PEF 表 22–25/§4.4.8/§4.6.4/§4.6.5/§6.3、US EPA 表 5–13、JRC ILCD 式 3/表 7–8、ecoinvent v3 表 10.5 及配对传播/Jansen 敏感性算子，均已通过原规范原文与官方算例独立核验；并在 v7 中无缝映射至六大评价方面（Ⅰ–Ⅵ）与非豁免根因路由体系。
2. **程序不能替代的专业审定**：原始数据的定性代表性判档（如技术八条件、地域政治层级定义、CFF 质量比 $Q_s/Q_p$ 取值、是否真正满足 EF 16 类全类别要求、以及原始企业凭证真实性）始终属于评审专家的科学判断职责；程序通过三态前提对账（`conflict` / `no_conflict_found` / `unverified`）与条件重算辅助暴露矛盾，**不将“未发现冲突”等同于“已证实正确”**。
