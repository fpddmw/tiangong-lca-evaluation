# R6 Crude Oil ADPF Restoration & Trace Polymer LCI Basis (U_crude_oil_cn, U_abs_cn, U_pa6_cn)

1. Replaces 82816ed6 (which linked 435859a7 Product flow instead of EF 3.1 elementary resource) with U_crude_oil_cn referencing characterized EF 3.1 fe0acd60-3ddc-11dd-a6f8-0050c2490048@04.00.004 (crude oil in ground, 43.9614 MJ/kg = 1.05 * 41.868 MJ/kg NCV).
2. Closes Product A/B/C trace polymers (<0.025% transformer mass) via U_abs_cn (8f1317c1) and U_pa6_cn (7d983901) linked to U_crude_oil_cn and G_CN_r6.
