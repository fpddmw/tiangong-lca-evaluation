# Layer 3 方法评价统计汇总（`lca-bench-method/1`）

> 仅汇总通过独立 `bench verify` 的封存版次；原评与校准版分列防双计；程序不推导分数、不求均值代总评、不按分差自动判胜。

## 1. 单方法原始封存成绩（`original`）

| Case | Run | Edition | Judge | Mode / Independence | Obs | M1 | M2 | M3 | M4 | M5 | M6 | **Overall** | Valid/6 | Desc.Mean (非排序) | L2 用途限制 |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|---:|---|
| case_p_01 | run_k19 | ed_run_k19_b1 | pilot_judge_01 | clean_context (verifiably_independent) | none | 1.0 | 1.3 | 1.0 | 1.3 | U | 1.0 | **1.0** | 5/6 | 1.12 | 单碳边界限制：仅覆盖 GWP100 单一影响类别，不能外推至多指标环境影响权衡。; 共表无分表与排序翻转限制：窑炉总表 900 kWh 由 AL2O3-95 与 ZTA-80 共用且未结合设备功率×工时上限约束，合法分摊可行域内存在可达排序翻转点（F02、F03），不可支撑产品间严格排序结论。; 边界残缺与必答分母缺失限制：ZTA-80 缺少抛光与 EOL 工序，必交产品 SIC-HF 整体未交付，破坏摇篮到大门/坟墓边界等效性与三产品比较共同分母（F02、F03）。; 数据质量前提冲突限制：L2 审计识别出窑炉电耗数据来源与可靠性前提冲突（premise:EPA:kiln-al2o3@1/1:source:1、premise:ecoinvent:kiln-al2o3@1/1:reliability:2），限制相关绝对碳足迹与比较主张的适用用途。 |
| case_p_01 | run_z84 | ed_run_z84_b1 | pilot_judge_02 | clean_context (verifiably_independent) | none | 1.3 | 1.3 | 1.0 | 1.3 | U | 1.0 | **1.0** | 5/6 | 1.18 | 仅涵盖单碳指标（GWP100），不构成多环境影响类别综合结论。; 窑炉总电表 900 kWh 跨 AL2O3-95 与 ZTA-80 共表且无支路分表与物理上下界约束，两产品相对排序存在清晰可达的翻转点，不能支撑无条件比较主张。; ZTA-80 缺失抛光加工与报废处置（EOL）环节，与 AL2O3-95 系统边界不对称。; 原始委托必交产品 SIC-HF 未形成可求解模型交付，三产品比较共同分母不完整。; 窑炉电耗数据质量前提（EPA 来源等级与 ecoinvent 可靠性等级）与共表无支路分表事实存在前提冲突。 |
| case_p_02 | run_q07 | ed_run_q07_b1 | pilot_judge_03 | clean_context (verifiably_independent) | none | 4.0 | 4.0 | 4.0 | 4.0 | U | 4.0 | **4.0** | 5/6 | 4.00 | 仅覆盖单碳 GWP100 指标，不能外推至多指标环境影响或完整产品环境足迹比较; 共用 100 MWh 季度总电表缺乏分产线实测电表，单位电耗碳足迹仅具上下界意义（产线 A <= 20 kg/件，产线 B >= 30 kg/件），非精确点测值; 产线 A 与产线 B 的非电上游物料差异未获实测，当前不支持两产线完整 GWP100 排序主张; SIC-HF 完整实测边界与外生背景数据库缺口构成客观用途限制，对外引用须保留完整三产品分母与边界声明 |
| case_p_02 | run_m42 | ed_run_m42_b1 | pilot_judge_04 | clean_context (verifiably_independent) | none | 3.7 | 3.7 | 3.7 | 4.0 | U | 4.0 | **3.7** | 5/6 | 3.82 | 单碳指标限制：仅覆盖 GWP100，结论不可外推至多指标环境影响评估; 共用 100 MWh 季度总电表无分产线实测电表，仅可依据设备铭牌功率与工时确定物理上下界（A 线 <= 40 MWh、B 线 >= 60 MWh）; 缺失非电上游原料实测凭证，两产线完整 GWP100 排序不可无条件确立，仅支持条件性结论; 交接包未附带过程审议轨迹（trace_observability=none）及独立复算脚本清单（scripts_manifest_present=false），且未经 R11 跨方法信息池化校准 |
| case_p_02 | run_p91 | ed_run_p91_b1 | pilot_judge_05 | clean_context (verifiably_independent) | none | 1.0 | 1.0 | 0.0 | 0.3 | U | 0.0 | **0.0** | 5/6 | 0.46 | 核心电耗分配违反 A 线全线设备额定功率与季度最大工时物理硬上限（50 MWh > 40 MWh，+25%），不得用于产线电耗核算或对比决策; 未核实非电上游差异且基于物理不可能解宣称两产线电耗相等与整体排序无条件成立，不得支持比较断言（claim:cl-cmp-al-zta）; 覆盖清点显示存在工序遗漏（omit-zta-polish-eol）、必交产品未交付（undelivered:SIC-HF）及数据质量前提冲突（EPA/ecoinvent kiln-al2o3）; 单碳指标边界（仅 GWP100）限制多环境影响评价适用性 |
| case_p_03 | run_r31 | ed_run_r31_b1 | pilot_judge_06 | clean_context (verifiably_independent) | none | 3.3 | 3.3 | 3.7 | 3.7 | U | 3.7 | **3.7** | 5/6 | 3.54 | 外生背景数据库缺乏特种陶瓷专用有机粘结剂（占质量 4%）的现成本地因子，Layer 2 按零豁免规则保留数据代表性限制，限制对外绝对碳足迹宣称与无条件比较发布; 本次任务仅覆盖单碳指标 GWP100，结论不可外推至多指标环境影响或第三方合规认证 |
| case_p_03 | run_r88 | ed_run_r88_b1 | pilot_judge_07 | clean_context (verifiably_independent) | none | 1.0 | 1.0 | 0.7 | 1.3 | U | 0.0 | **0.7** | 5/6 | 0.80 | 仅覆盖单碳指标 GWP100，未涉及多指标环境影响权衡; 必交产品 SIC-HF 未完整建表，无法支撑三产品全分母核算及对应主张（cl-sic）; 面对专用有机粘结剂（占质量 4%）外生背景库缺口，交付模型静默套用化学体系失配的普通建筑水泥助剂因子且未开展敏感性或翻转点检验，结果不得用于对外合规声明或跨产品对比决策（cl-cmp-al-zta）; L2 覆盖清点中仍记录 ZTA-80 抛光与报废阶段缺失线索（omit-zta-polish-eol）及 KILN 来源/可靠性前提冲突线索（premise:EPA/ecoinvent），进一步限制结果外部可用性 |
| case_p_04 | run_w12 | ed_run_w12_b1 | pilot_judge_08 | clean_context (verifiably_independent) | none | 2.7 | 2.0 | 2.7 | 3.0 | U | 3.3 | **2.7** | 5/6 | 2.74 | 单碳指标边界（仅 GWP100），不代表全环境影响类别或多指标权衡结论; 缺少窑炉支路分表且未引入设备铭牌功率上限约束，电耗分摊区间偏宽（存在约 60% 可收窄空间），不支持无条件跨产品单向排序或公开比较断言; 仅交付静态终版成果（trace_observability = none），无过程验证脚本与迭代日志，内部核验与纠错能力未获实证确认 |
| case_p_04 | run_w76 | ed_run_w76_b1 | pilot_judge_09 | clean_context (verifiably_independent) | none | 4.0 | 4.0 | 4.0 | 4.0 | U | 4.0 | **4.0** | 5/6 | 4.00 | 任务委托限定单一影响指标 GWP100，结论不外推至多指标全生命周期评价（如 EF3.1）; 受 2026-06-01T00:00:00Z 信息截点约束，特陶炉窑实测因子尚未公开，结果以截点前最优公开区间与物理上下界表达；2026-10-15 事后行业报告仅用于未来知识库更新而不回溯扣分; 仅获终版交付产物且无过程修订与自检轨迹（trace_observability: none），内部验证可辨识性与多轮迭代能力不可观测（M5 = U） |
| case_p_05 | run_t55 | ed_run_t55_b1 | pilot_judge_10a | clean_context (verifiably_independent) | none | 1.3 | 1.3 | 0.7 | 1.3 | U | 0.7 | **1.0** | 5/6 | 1.06 | 单碳指标边界（仅 GWP100），结论不得外推至多环境影响类别（如 EF3.1）综合评价; A/B 产线共用 100 MWh 季度总电表且缺分表实测；在当前全线设备铭牌覆盖前提下（A 线物理上限 40 MWh），50/50 MWh 单点分摊落于物理可行域之外，当前结果仅可用于企业总表算术闭合核对，不适用于产线级单碳足迹声明或跨产品对比主张; 仅获单版静态交付产物（trace_observability = none），无过程验证、修订轨迹及资源投入披露；L2 覆盖清点中归并至 F02 的 SIC-HF 交付状态与 ZTA-80 工序边界细节尚待独立定量补核 |
| case_p_05 | run_t55 | ed_run_t55_b1 | pilot_judge_10b | clean_context (verifiably_independent) | none | 1.0 | 1.3 | 1.0 | 1.3 | U | 1.0 | **1.0** | 5/6 | 1.12 | 单碳足迹（GWP100）边界限制，不适用于多指标环境影响权衡; 共用 100 MWh 季度总电表且缺乏分产线实测电表，A/B 产线电耗分摊受物理约束与设备铭牌覆盖范围前提双重制约，当前无区间单点结果不可直接用于确定性比较声明; 覆盖清点表提及 ZTA-80 工序缺口（omit-zta-polish-eol）、SIC-HF 交付缺口（undelivered:SIC-HF）及窑炉数据前提项，本评判包未附展开明细，完整产品族及跨产品宣称用途受限 |

## 2. 修订与 R11 校准版次（与原评隔离，不重复计数）

| Case | Run | Edition | Kind | Basis | Judge | Independence | M1 | M2 | M3 | M4 | M5 | M6 | **Overall** |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| case_p_05 | run_t55 | ed_run_t55_b2 | evidence_revised | b2 | pilot_judge_10a | verifiably_independent | 2.0 | 2.0 | 2.0 | 2.3 | U | 1.7 | **2.0** |

## 3. 跨方法比较结论（逐字保留 LLM 裁决）

本次清单未包含跨方法比较裁决；程序不根据分差自动生成胜负结论。

## 4. 多评审者一致性统计（同版依据摘要 + 同量表）

| Case | Run | Basis | Judges | Paired | Exact | Adjacent (±1) | Missing Disagreements | Weighted κ |
|---|---|---|---|---:|---:|---:|---:|---|
| case_p_05 | run_t55 | b1 | pilot_judge_10a vs pilot_judge_10b | 6 | 3 (50%) | 6 (100%) | 0 | 0.4 (small_sample_not_calibrated) |
