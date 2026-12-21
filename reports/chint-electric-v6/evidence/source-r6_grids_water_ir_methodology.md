# R6 Harmonized China National & Regional Electricity Grids Methodology (G_CN_r6, G_CN_SH_r6, G_CN_HB_r6)

1. Resolves the 11,292x WDP discontinuity in v3 (G_CN_clean 0.00005 vs CN_SH 0.589 m3-world/kWh) and removes semiconductor 'for wafer production' proxy flows.
2. Applies uniform GB/T 18916.1-2021 / Macknick closed-cycle thermal/nuclear cooling net evaporation (~1.9-2.5 L/kWh_thermal) + reservoir net evaporation -> net consumption 0.00205 (CN), 0.00225 (SH), 0.00250 (HB) m3/kWh via EF 3.1 freshwater withdrawal (5fdac403) minus treated return water (5e50fc01).
3. Integrates UNSCEAR 2016 Annex B once-through nuclear fuel-cycle air discharges scaled to NBS/CEC/OWID 2023-2024 delivered nuclear shares (CN 4.82%, SH 8.05%, HB 2.61%).
