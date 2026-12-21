"""LP bounds by evidence layer. A row represents lower <= a @ x <= upper."""

from math import fsum, isclose, isfinite

from scipy.optimize import linprog

from .frozen import require


def solve(spec):
    names = list(spec["variables"])
    rows = spec["constraints"]
    require(
        names and len(set(names)) == len(names) and len({r["id"] for r in rows}) == len(rows),
        "duplicate id or no variables",
    )

    def vec(d):
        require(d and set(d) <= set(names) and all(isfinite(v) for v in d.values()), "coefficient")
        return [d.get(n, 0.0) for n in names]

    cost = vec(spec["target"])
    for r in rows:
        require(r["layer"] in ("H", "E", "S") and r["source"].strip(), r["id"])
        vec(r["a"])
        bounds = [r[k] for k in ("lo", "hi") if k in r]
        require(bounds and all(isfinite(v) for v in bounds) and bounds[0] <= bounds[-1], "invalid bounds")

    def opt(current, sign):
        A, b = [], []
        for r in current:
            v = vec(r["a"])
            if "lo" in r:
                A.append([-x for x in v])
                b.append(-r["lo"])
            if "hi" in r:
                A.append(v)
                b.append(r["hi"])
        res = linprog(
            [sign * x for x in cost], A_ub=A or None, b_ub=b or None, bounds=(None, None), method="highs"
        )
        require(res.status in (0, 2, 3), res.message)
        return res

    def interval(current):
        low = opt(current, 1)
        if low.status == 2:
            group = list(current)
            for r in current:
                subset = [v for v in group if v != r]
                if opt(subset, 0).status == 2:
                    group = subset
            return {"status": "infeasible", "conflict": [v["id"] for v in group]}
        high = opt(current, -1)
        require(high.status != 2, "solver disagreement")
        a = low.fun if low.success else None
        b = -high.fun if high.success else None
        witnesses = [dict(zip(names, res.x.tolist())) if res.success else None for res in (low, high)]
        active = []
        for x in witnesses:
            active.append(
                []
                if x is None
                else [
                    r["id"]
                    for r in current
                    if any(
                        isclose(fsum(x[n] * c for n, c in r["a"].items()), r[k], abs_tol=1e-8)
                        for k in ("lo", "hi")
                        if k in r
                    )
                ]
            )
        return dict(
            status="bounded" if low.success and high.success else "unbounded",
            lo=a,
            hi=b,
            width=b - a if a is not None and b is not None else None,
            witnesses=witnesses,
            active=active,
        )

    layers = {}
    history = []
    for level in ("H", "HE", "HES"):
        selected = [r for r in rows if r["layer"] in level]
        result = interval(selected)
        layers[level] = result
        if level == "HE":
            # Treat several rows from a single observation as one item.
            groups = list(dict.fromkeys(r.get("group", r["id"]) for r in selected if r["layer"] == "E"))
            current = [r for r in selected if r["layer"] == "H"]
            for g in groups:
                added = [r for r in selected if r["layer"] == "E" and r.get("group", r["id"]) == g]
                before = interval(current)
                current.extend(added)
                after = interval(current)
                increment = (
                    before["width"] - after["width"]
                    if before.get("width") is not None and after.get("width") is not None
                    else None
                )
                without = interval([r for r in selected if r not in added])
                width = without.get("width") if result.get("width") is not None else None
                history.append(
                    dict(
                        group=g,
                        before=before,
                        after=after,
                        sequential_gain=increment,
                        sequential_fraction=increment / before["width"]
                        if increment is not None and before["width"]
                        else None,
                        order=len(history) + 1,
                        inputs=[r["id"] for r in added],
                        without=without,
                        width_increase=None if width is None else width - result["width"],
                        reduction_percent=None if not width else 100 * (1 - result["width"] / width),
                    )
                )
    observation = layers["HE"]
    narrower = None
    if "claim" in spec and observation["status"] != "infeasible":
        l, h = spec["claim"]
        require(isfinite(l) and isfinite(h) and l <= h, "invalid claim")
        narrower = (
            observation["lo"] is None
            or observation["hi"] is None
            or l > observation["lo"] + 1e-7
            or h < observation["hi"] - 1e-7
        )
    return dict(problem=spec, layers=layers, evidence=history, claim_excludes_feasible_values=narrower)
