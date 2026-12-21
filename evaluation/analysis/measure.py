"""Measurements conditional on definitions supplied by the reviewer."""

from collections import defaultdict
from fractions import Fraction
from math import fsum, isclose

from ..diagnostics import _finite_fraction, _fraction_to_finite_float, balance, hotspots
from ..frozen import require
from ..native import number


def nonnegative(x):
    require(number(x) >= 0, "negative quantity")
    return x


def unique(rows):
    ids = [r["id"] for r in rows]
    require(ids and all(ids) and len(set(ids)) == len(ids), "empty or duplicate IDs")
    return rows


def contribution(s):
    values = {k: number(v) for k, v in s["values"].items()}
    require(values and s["unit"], "missing contribution basis")
    pos = fsum(max(0, v) for v in values.values())
    neg = fsum(max(0, -v) for v in values.values())
    gross = pos + neg
    net = fsum(values.values())
    if "total" in s:
        require(isclose(number(s["total"]), net, abs_tol=1e-9, rel_tol=1e-9), "contribution sum")
    rows = hotspots(values, s.get("threshold", 0.8))
    for r in rows:
        r["absolute_share"] = abs(r["value"]) / gross if gross else None
        r["net_share"] = r["value"] / net if abs(net) > 1e-9 * gross else None
    return dict(
        net=net,
        positive=pos,
        negative_magnitude=neg,
        gross=gross,
        cancellation=1 - abs(net) / gross if gross else None,
        rows=rows,
        unit=s["unit"],
    )


def completeness(s):
    expected = unique(s["expected"])
    actual = set(s["modelled"])
    states = defaultdict(list)
    for item in expected:
        key = item["id"]
        state = item.get("state", "unknown")
        require(state in ("unknown", "background", "excluded", "omitted", "candidate", "pending"), key)
        if state in ("background", "excluded", "omitted"):
            require(item.get("basis"), f"{key} requires evidence")
        if key in actual:
            require(state not in ("excluded", "omitted"), "contradictory scope")
            state = "foreground"
        states[state].append(key)
    covered = len(states["foreground"]) + len(states["background"])
    explained = covered + len(states["excluded"])
    # Only explicitly justified out-of-scope objects leave the denominator.
    require(len({r.get("kind", s.get("kind", "item")) for r in expected}) == 1, "split different populations")
    n = len(expected) - len(states["excluded"])
    return dict(
        groups=dict(states),
        applicable=n,
        covered=covered,
        coverage=covered / n if n else None,
        pending=len(states["pending"]),
        excluded=len(states["excluded"]),
        total=len(expected),
        explained=explained / len(expected),
        conservative=covered / len(expected),
        extra=sorted(actual - {r["id"] for r in expected}),
    )


def ledger(s):
    rows = s["rows"]
    require(
        rows and all(r.get("boundary") and r.get("quantity") and r.get("unit") for r in rows),
        "incomplete scope",
    )
    result = balance(rows)
    a_f = b_f = c_f = Fraction(0)
    for r in rows:
        l, h = map(nonnegative, r["interval"])
        mid = (_finite_fraction(l) + _finite_fraction(h)) / 2
        if r["role"] == "input":
            a_f += mid
        elif r["role"] == "output":
            b_f += mid
        else:
            c_f += mid if r["role"] == "stock_increase" else -mid
    flow_f = max(a_f, b_f + abs(c_f))
    mid_f = a_f - b_f - c_f
    midpoint = _fraction_to_finite_float(mid_f)
    relative_midpoint = _fraction_to_finite_float(abs(mid_f) / flow_f) if flow_f else None
    return dict(
        **result,
        unit=rows[0]["unit"],
        boundary=rows[0]["boundary"],
        midpoint=midpoint,
        relative_midpoint=relative_midpoint,
        assumption="独立区间。有关联约束时另用联合求界",
    )


def close_enough(a, b, unit, protocol):
    tol = protocol.get("absolute_tolerance", {})
    absolute = tol.get(unit, 0) if isinstance(tol, dict) else tol
    rel = nonnegative(protocol.get("relative_tolerance", 1e-9))
    return abs(number(a) - number(b)) <= nonnegative(absolute) + (rel * max(abs(a), abs(b)) if a and b else 0)


def cutoff_basis(x, units=None):
    require(
        x.get("scope") == "final_exclusions"
        and all(
            isinstance(x.get(k), str) and x[k].strip()
            for k in ("denominator_basis", "exclusion_basis", "closure_basis")
        ),
        "PEF 截断仅用于已核实的最终排除项，原生差额请使用 declarations",
    )
    for block in ("process", "process_and_flows"):
        for key, item in x.get(block, {}).items():
            if item is None:
                continue
            u = item.get("numerator_unit")
            require(u and u == item.get("denominator_unit"), "cutoff units")
            if units and key in units:
                require(u == units[key], "method and cutoff units differ")
            if units and key in ("mass", "energy"):
                from ..units import UNITS

                require(u in UNITS and UNITS[u][0] == key, "cutoff basis dimension")
            require(item.get("basis") and item.get("resolved") is True, "omit unresolved cutoff axes")
    return x


def cutoff(s):
    # Numerators and denominators are given on the same full-system basis.
    def test(row, strict):
        if row is None:
            return {"state": "unknown"}
        denom = nonnegative(row["total"])
        l, h = map(nonnegative, row["excluded"])
        require(l <= h, "reversed cutoff range")
        if not denom or not row.get("basis"):
            return {"state": "unknown"}
        require(h <= denom, "cutoff exceeds total")
        l, h = Fraction(str(l)) / Fraction(str(denom)), Fraction(str(h)) / Fraction(str(denom))
        over = lambda v: 100 * v >= 3 if strict else 100 * v > 3
        return dict(
            lo=float(l), hi=float(h), state="exceeds" if over(l) else "uncertain" if over(h) else "within"
        )

    cats = s["categories"]
    require(
        cats and len(set(cats)) == len(cats) and not set(cats).intersection({"mass", "energy"}),
        "specify impact categories",
    )
    results = {}
    for name, keys, strict in [
        ("process_and_flows", ["mass", "energy", "single_score"], False),
        ("process", ["mass", "energy", *cats], True),
    ]:
        results[name] = {k: test(s.get(name, {}).get(k), strict) for k in keys}
    return results


def quality(s):
    rows = unique(s["rows"])
    require(s["basis"], "missing weight basis")
    dimensions = {}
    for d in ("R", "T", "G", "Y", "P"):
        bins = [0.0] * 5
        graded = 0
        pending = []
        unknown_weight = []
        total = 0.0
        for row in rows:
            w = row.get("weight")
            q = row.get(d)
            if q not in (None, "U"):
                require(type(q) is int and 1 <= q <= 5 and row.get("basis"), "grade or evidence")
                graded += 1
            else:
                pending.append(row["id"])
            if w is None:
                unknown_weight.append(row["id"])
                continue
            total += nonnegative(w)
            if q not in (None, "U"):
                bins[q - 1] += w
        covered = fsum(bins)
        weak = fsum(bins[3:])
        dimensions[d] = dict(
            bins=bins,
            total_known_weight=total,
            graded=graded,
            count=len(rows),
            covered=covered,
            pending=pending,
            unknown_weight=unknown_weight,
            coverage=covered / total if total and not unknown_weight else None,
            known_weight_coverage=covered / total if total else None,
            weak_of_graded=weak / covered if covered else None,
            weak_of_total=weak / total if total and not unknown_weight else None,
            mean=fsum((i + 1) * b for i, b in enumerate(bins)) / covered if covered else None,
        )
    return dict(basis=s["basis"], dimensions=dimensions)


def dqr(s):
    # Preselected relevant items only. Table interpretation stays with the reviewer.
    rows = unique(s["rows"])
    keys = ["TeR", "GeR", "TiR", "P"]
    require(s["basis"] and s["path"] in ("company", "secondary", "study"), "DQR scope")
    total = sum(Fraction(str(nonnegative(r["weight"]))) for r in rows)
    require(total > 0, "empty weights")
    for row in rows:
        require(
            row["basis"]
            and all(
                1 <= number(row[k]) <= 5 and (s["path"] != "company" or type(row[k]) is int) for k in keys
            ),
            "invalid DQR",
        )
    dims = {k: sum(Fraction(str(r["weight"])) * Fraction(str(r[k])) for r in rows) / total for k in keys}
    score = sum(dims.values()) / 4
    return dict(
        dimensions={k: float(v) for k, v in dims.items()},
        dqr=float(score),
        scope="aggregation_only",
        dataset_limit_met=score <= Fraction("1.5") if s["path"] == "company" else None,
        band=1 + sum(score > Fraction(str(t)) for t in (1.5, 2, 3, 4)),
        item_limits_exceeded=[r["id"] for r in rows if r["P"] > 3 or max(r[k] for k in keys[:3]) > 2]
        if s["path"] == "company"
        else None,
    )


def allocation(s):
    total = nonnegative(s["total"])
    direct = nonnegative(s.get("direct", 0))
    other = nonnegative(s.get("outside", 0))
    require(total >= direct + other and s["unit"], "allocation pool")
    pool = total - direct - other
    rows = unique(s["products"])
    for r in rows:
        require(nonnegative(r["output"]) > 0, "invalid output")
    schemes = {}
    for name, config in s["schemes"].items():
        require(config["kind"] in ("per_unit", "total") and config["basis"], "driver type or basis")
        drivers = [nonnegative(r[name]) * (r["output"] if config["kind"] == "per_unit" else 1) for r in rows]
        denom = fsum(drivers)
        require(denom > 0, "zero allocation denominator")
        shares = {
            r["id"]: dict(share=x / denom, amount=pool * x / denom, per_unit=pool * x / denom / r["output"])
            for r, x in zip(rows, drivers)
        }
        schemes[name] = dict(products=shares, residual=pool - fsum(r["amount"] for r in shares.values()))
    require(schemes, "no allocation driver")
    return dict(schemes=schemes, pool=pool, unit=s["unit"], conditional=s.get("exhaustive") is not True)


def compare(s):
    require(s["unit"] and s["basis"], "comparison basis")
    out = []
    for r in unique(s["rows"]):
        a, b = number(r["model"]), number(r["reference"])
        allowed = r["comparable"] is True
        d = a - b if allowed else None
        out.append(
            dict(
                id=r["id"],
                difference=d,
                relative=d / b if allowed and abs(b) > nonnegative(s.get("epsilon", 1e-10)) else None,
                transcription_error=number(r["quoted"]) - b if "quoted" in r else None,
            )
        )
    return dict(rows=out, unit=s["unit"])


def reconcile(s):
    # Only sum non-overlapping products on a common accounting basis.
    require(s["unit"] and s["basis"], "total basis")
    values = {r["id"]: nonnegative(r["output"]) * number(r["intensity"]) for r in unique(s["products"])}
    rest = number(s["total"]) - fsum(values.values()) - number(s.get("other", 0))
    return dict(products=values, residual=rest, unit=s["unit"])


def evidence(s):
    groups = defaultdict(list)
    for r in unique(s["rows"]):
        l, h = r["interval"]
        require(number(l) <= number(h) and r["quantity"] and r["unit"] and r["scope"], "invalid observation")
        groups[r["quantity"], r["unit"], r["scope"]].append(r)
    results = []
    for (quantity, unit, scope), items in groups.items():
        lo = max(r["interval"][0] for r in items)
        hi = min(r["interval"][1] for r in items)
        results.append(
            dict(
                quantity=quantity,
                unit=unit,
                scope=scope,
                count=len(items),
                clusters=sorted({r["cluster"] for r in items if r.get("cluster")}),
                unassigned=sum(not r.get("cluster") for r in items),
                intersection=[lo, hi] if lo <= hi else None,
                gap=max(lo - hi, 0),
            )
        )
    return dict(groups=results)


def cutoff_details(packet, units=None):
    """Keep the good cells if another unit or exclusion interval cannot be resolved."""
    if units is None:
        units = packet.get("units")
    first = dict(packet, process={}, process_and_flows={})
    cutoff_basis(first, units)  # provenance is shared
    layout = cutoff(first)
    for domain, block in layout.items():
        for axis in block:
            row = packet.get(domain, {}).get(axis)
            record = dict(comparator="<" if domain == "process" else "≤", threshold=0.03, axis=axis)
            if row is None:
                block[axis] = dict(record, state="unknown", reason="缺分项")
                continue
            try:
                local = dict(first, **{domain: {axis: row}})
                cutoff_basis(local, units)
                item = cutoff(local)[domain][axis]
                record.update(
                    numerator=row["excluded"],
                    denominator=row["total"],
                    unit=row["numerator_unit"],
                    basis=row["basis"],
                    exclusions=row.get("items", packet.get("items", [])),
                )
                if record["exclusions"]:
                    members = unique(record["exclusions"])
                    for i in members:
                        require(i.get("basis") and i["unit"] == record["unit"], "排除明细缺依据或单位冲突")
                        lo, hi = map(nonnegative, i["range"])
                        require(lo <= hi, "排除区间反向")
                    require(
                        all(
                            isclose(
                                fsum(i["range"][b] for i in members),
                                record["numerator"][b],
                                rel_tol=1e-10,
                                abs_tol=1e-14,
                            )
                            for b in (0, 1)
                        ),
                        "排除明细与累计分子不符",
                    )
                if item["state"] == "unknown":
                    record.update(reason="缺正分母")
                block[axis] = dict(record, **item)
            except (KeyError, ArithmeticError, ValueError, TypeError, IndexError) as exc:
                block[axis] = dict(record, state="invalid", reason=str(exc))
    return layout
