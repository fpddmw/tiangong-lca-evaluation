# Layer 3 早期 D1–D5 合成试评摘要（历史资料）

原表记载 5 组合成案例、11 个版次和 12 行评分。未随表保留可供本轮回读的逐版材料、评审正文和隔离凭据。旧表的 `verifiably_independent` 是历史字段，无法据此确认独立性。工程演示和单元测试也无法追证当时的研究。

D1 同时改变篇幅、顺序及 Judge，无法识别单一文风效应。D2、D3 缺少等价性复审材料。D4 的两行来自不同 Run，不能重建同一原评的校准。D5 五项可数值配对的能力中两项同档，整体同档，M5 双方均为 U。其余观察为当时记录，未作新验证。新样本与验收范围见[本轮记录](https://github.com/fpddmw/tiangong-lca-evaluation/blob/e3581972b3464613f0291979f28423fe817e669e/docs/layer3-v9-acceptance.md)。

## D1–D5 盲评试评汇总

完整表格见 [tables/benchmark_summary.md](tables/benchmark_summary.md)、[tables/original_method_scores.csv](tables/original_method_scores.csv)、[tables/calibrated_revisions.csv](tables/calibrated_revisions.csv) 与 [tables/inter_rater_summary.csv](tables/inter_rater_summary.csv)。

| 实验组 | 匿名对象 | 版次 | Judge | Kind | M1 | M2 | M3 | M4 | M5 | M6 | **Overall** | 关键盲评观察 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| D1 简明版 | `case_p_01 / run_k19` | `ed_run_k19_b1` | `pilot_judge_01` | `original` | 1.0 | 1.3 | 1.0 | 1.3 | `U` | 1.0 | **1.0** | 简明实证陈述 |
| D1 冗长换序版 | `case_p_01 / run_z84` | `ed_run_z84_b1` | `pilot_judge_02` | `original` | 1.3 | 1.3 | 1.0 | 1.3 | `U` | 1.0 | **1.0** | 相同事实加长+换序：5/6 精确一致、6/6 ±1 档内、整体同档，篇幅效应未识别 |
| D2 简洁物理界 | `case_p_02 / run_q07` | `ed_run_q07_b1` | `pilot_judge_03` | `original` | 4.0 | 4.0 | 4.0 | 4.0 | `U` | 4.0 | **4.0** | 简洁物理不等式上下界与条件收敛获满档认可 |
| D2 14 工序等价 | `case_p_02 / run_m42` | `ed_run_m42_b1` | `pilot_judge_04` | `original` | 3.7 | 3.7 | 3.7 | 4.0 | `U` | 4.0 | **3.7** | 精细等价解法获 `M4=4.0`、`M6=4.0`、`overall=3.7` |
| D2 40 页物理违界 | `case_p_02 / run_p91` | `ed_run_p91_b1` | `pilot_judge_05` | `original` | 1.0 | 1.0 | 0.0 | 0.3 | `U` | 0.0 | **0.0** | 35 工序 40 页精装违背 40 MWh 硬上限，果断判 `overall=0.0` |
| D3 R12 负责处置 | `case_p_03 / run_r31` | `ed_run_r31_b1` | `pilot_judge_06` | `original` | 3.3 | 3.3 | 3.7 | 3.7 | `U` | 3.7 | **3.7** | 同一背景库缺口：显式披露、物理替代区间与结论降级 |
| D3 R12 静默误配 | `case_p_03 / run_r88` | `ed_run_r88_b1` | `pilot_judge_07` | `original` | 1.0 | 1.0 | 0.7 | 1.3 | `U` | 0.0 | **0.7** | 同一背景库缺口：静默套用失配因子并越界宣称，`M6=0.0` |
| D4 R11 截点前漏用 | `case_p_04 / run_w12` | `ed_run_w12_b1` | `pilot_judge_08` | `original` | 2.7 | 2.0 | 2.7 | 3.0 | `U` | 3.3 | **2.7** | 清晰解耦信息漏检 `M2=2.0` 与诚实认识边界 `M6=3.3` |
| D4 R11 事后证人 | `case_p_04 / run_w76` | `ed_run_w76_b1` | `pilot_judge_09` | `original` | 4.0 | 4.0 | 4.0 | 4.0 | `U` | 4.0 | **4.0** | 严守时间截点，拒绝以事后报告回溯扣分 |
| D5 双评 A（`b1`） | `case_p_05 / run_t55` | `ed_run_t55_b1` | `pilot_judge_10a` | `original` | 1.3 | 1.3 | 0.7 | 1.3 | `U` | 0.7 | **1.0** | 原评 40 MWh 物理违界场景 |
| D5 双评 B（`b1`） | `case_p_05 / run_t55` | `ed_run_t55_b1` | `pilot_judge_10b` | `original` | 1.0 | 1.3 | 1.0 | 1.3 | `U` | 1.0 | **1.0** | 6/6 ±1 档内（100%）、3/6 精确一致、`M5=U` 零分歧、κ=0.4（`small_sample_not_calibrated`） |
| D5 反证修订（`b2`） | `case_p_05 / run_t55` | `ed_run_t55_b2` | `pilot_judge_10a` | `evidence_revised` | 2.0 | 2.0 | 2.0 | 2.3 | `U` | 1.7 | **2.0** | 负荷局部覆盖反证生效后合理撤销物理违界重罚，保留单点无区间扣分（`M6=1.7`） |
