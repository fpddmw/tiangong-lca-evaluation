"""Independent physical-bound recomputation for the Section 5.3 synthetic worked example.

Explicitly evaluates every physical premise required for the Line A hard upper bound
before emitting any ceiling or violation assertion. If any premise fails (e.g. partial
equipment scope coverage or period mismatch), the full-line ceiling and violation
conclusions are revoked and the missing facts are reported explicitly.
"""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

BASE = Path(__file__).resolve().parents[2]
MAT = BASE / "materials"


def main() -> None:
    meter = next(csv.DictReader((MAT / "shared_meter_2025q1.csv").open(encoding="utf-8")))
    equip_rows = {
        r["line"]: r for r in csv.DictReader((MAT / "equipment_nameplate_2025q1.csv").open(encoding="utf-8"))
    }
    total_mwh = float(meter["total_electricity_mwh"])
    shared_aux = float(meter["shared_auxiliary_load_mwh"])
    other_dest = float(meter["other_destination_mwh"])
    ef = float(meter["grid_ef_kgco2e_per_kwh"])
    qty_a = float(meter["line_a_output_units"])
    qty_b = float(meter["line_b_output_units"])

    line_a_row = equip_rows["LINE_A"]
    p_a_kw = float(line_a_row["total_rated_power_kw"])
    h_a_max = float(line_a_row["max_operating_hours_q1"])
    scope_verified = str(line_a_row["equipment_scope_verified"]).strip()
    period_verified = str(line_a_row["period_verified"]).strip()

    unmet_premises: List[str] = []
    missing_facts: List[str] = []
    if scope_verified != "full_line_all_loads_verified":
        unmet_premises.append(
            f"equipment_scope_verified={scope_verified!r} (requires 'full_line_all_loads_verified' to establish a full-line ceiling)"
        )
        missing_facts.append("Full-line inventory of ALL electrical loads on Line A (including auxiliary/unlisted equipment)")
    period = json.loads((MAT / "commission.json").read_text(encoding="utf-8")).get("period")
    if line_a_row.get("power_bound_verified") != "true":
        unmet_premises.append("rated power not verified as binding upper limit")
        missing_facts.append("Qualified limit on total instantaneous power")
    if period != "2025-Q1" or meter.get("period") != period or period_verified != f"{period}_verified":
        unmet_premises.append(
            f"period mismatch: task={period}, meter={meter.get('period')}, equipment={period_verified}"
        )
        missing_facts.append("Verified 2025-Q1 operating period alignment between equipment table and shared meter")
    if shared_aux < 0 or other_dest < 0:
        unmet_premises.append("negative shared_auxiliary_load_mwh or other_destination_mwh")

    net_split_mwh = total_mwh - shared_aux - other_dest
    subset_arith_mwh = p_a_kw * h_a_max / 1000.0
    producer_a_mwh = net_split_mwh * (qty_a / (qty_a + qty_b))
    producer_b_mwh = net_split_mwh * (qty_b / (qty_a + qty_b))

    ceiling_valid = len(unmet_premises) == 0
    if ceiling_valid:
        line_a_hard_upper_mwh: Any = subset_arith_mwh
        line_b_hard_lower_mwh: Any = net_split_mwh - subset_arith_mwh
        excess_over_ceiling_mwh: Any = producer_a_mwh - subset_arith_mwh
        line_a_gwp_upper: Any = round(subset_arith_mwh * 1000.0 * ef / qty_a, 4)
        line_b_gwp_lower: Any = round((net_split_mwh - subset_arith_mwh) * 1000.0 * ef / qty_b, 4)
        conclusion_status = "full_line_ceiling_established"
    else:
        # Premise failed: arithmetic P*H/1000 only bounds the listed subset, NOT full Line A!
        line_a_hard_upper_mwh = None
        line_b_hard_lower_mwh = None
        excess_over_ceiling_mwh = None
        line_a_gwp_upper = None
        line_b_gwp_lower = None
        conclusion_status = "premise_not_met_ceiling_revoked"

    out: Dict[str, Any] = {
        "conclusion_status": conclusion_status,
        "ceiling_valid": ceiling_valid,
        "unmet_premises": unmet_premises,
        "missing_facts": missing_facts,
        "total_meter_mwh": total_mwh,
        "shared_aux_or_other_mwh": shared_aux + other_dest,
        "line_a_scope_verified": scope_verified,
        "line_a_period_verified": period_verified,
        "line_a_rated_power_kw": p_a_kw,
        "line_a_max_hours": h_a_max,
        "listed_subset_arithmetic_mwh": subset_arith_mwh,
        "line_a_hard_upper_mwh": line_a_hard_upper_mwh,
        "line_b_hard_lower_mwh": line_b_hard_lower_mwh,
        "producer_allocated_a_mwh": producer_a_mwh,
        "producer_allocated_b_mwh": producer_b_mwh,
        "line_a_violation_mwh": excess_over_ceiling_mwh,
        "line_a_elec_gwp_upper_kg_per_unit": line_a_gwp_upper,
        "line_b_elec_gwp_lower_kg_per_unit": line_b_gwp_lower,
        "producer_elec_gwp_each_kg_per_unit": round(producer_a_mwh * 1000.0 * ef / qty_a, 4),
        "strict_caution": (
            "A 线 40 MWh 仅为全线设备覆盖前提成立时的硬上限（真实用电 <= 40 MWh），不可写成实测值 40 MWh；"
            "若设备覆盖仅局部或期间失配，则全线硬上限与违约断言自动撤销；"
            "且在非电上游过程未核实前，不能仅凭电耗方向推断两产线完整 GWP100 排序。"
        ),
    }
    out_path = Path(__file__).resolve().with_name("recompute_bounds_output.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
