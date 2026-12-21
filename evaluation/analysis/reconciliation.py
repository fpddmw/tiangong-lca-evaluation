"""Domain-specific LCA cross-checks: site power balance, renewable rights, and GHG breakdown."""

from collections import defaultdict
from math import fsum, isclose

from ..frozen import require
from ..native import number
from .measure import nonnegative, unique


def power(r):
    require(r["unit"] == "kWh" and r["site"] and r["month"] and r["factor_unit"], "厂月、电量和因子单位待核")
    entries = unique(r["supply"])
    incoming = fsum(nonnegative(t["inflow"]) for t in entries)
    load, export, loss = [nonnegative(r[k]) for k in ("consumed", "export", "loss")]
    stock = number(r["storage_change"])
    used = fsum(nonnegative(t["used"]) for t in entries)
    flags = [t["id"] for t in entries if t["used"] > t["inflow"] + max(-stock, 0)]
    weighted = fsum(t["used"] * number(t["factor"]) for t in entries)
    residual = incoming - load - export - loss - stock
    named = fsum(nonnegative(t["claimed"]) for t in r.get("rights", []))
    return dict(
        site=r["site"],
        month=r["month"],
        unit="kWh",
        consumption=load,
        weighted_sum=weighted,
        factor_unit=r["factor_unit"],
        factor=weighted / load if load and isclose(load, used) else None,
        residual=residual,
        unassigned=load - used,
        overdraw=flags,
        rights=named,
        conflict=bool(flags or abs(residual) > 1e-8 or not isclose(load, used) or named > load),
    )


def rights(records):
    # The same serial number carries one entitlement even across sites.
    groups = defaultdict(list)
    for r in records:
        for v in r.get("rights", []):
            groups[v["registry"], v["id"], v["vintage"]].append(
                dict(v, site=r["site"], month=r["month"], account=r["id"])
            )
    out = {}
    for k, rows in groups.items():
        issued = {nonnegative(v["issued"]) for v in rows}
        allocated = fsum(nonnegative(v["claimed"]) for v in rows)
        rest = next(iter(issued)) - allocated if len(issued) == 1 else None
        out["/".join(map(str, k))] = dict(
            issued=sorted(issued),
            claimed=allocated,
            remaining=rest,
            accounts=rows,
            conflict=rest is None or rest < 0 or len(rows) > 1 and any(r.get("exclusive") for r in rows),
        )
    return out


def gases(r):
    by = defaultdict(list)
    rows = []
    for v in unique(r["rows"]):
        require(
            v["unit"] == "kg" and v["kind"] == "gas" and not v.get("already_characterized"),
            "已是当量或非气体质量，不能二次表征",
        )
        require(
            v["flow"]
            and v["version"]
            and v["horizon"] == r["horizon"]
            and v["method"] == r["method"]
            and v["sign"] in ("release", "removal"),
            "流、符号、时域或方法版本不符",
        )
        amount = nonnegative(v["amount"]) * (1 if v["sign"] == "release" else -1)
        value = amount * number(v["factor"])
        rows.append(dict(v, quantity=amount, impact=value))
        by[v["origin"]].append(value)
    totals = {k: fsum(v) for k, v in by.items()}
    reasons = (
        sorted({"fossil", "biogenic", "land_use"} - totals.keys() - set(r.get("absent_basis", {})))
        if r.get("pef")
        else []
    )
    check = {k: totals.get(k, 0) - number(n) for k, n in r.get("declared", {}).items() if k in totals}
    return dict(
        rows=rows,
        totals=totals,
        unit="kg CO2e",
        value=fsum(totals.values()),
        missing=reasons,
        discrepancies=check,
        conflict=any(abs(v) > 1e-10 for v in check.values()),
    )
