"""Annex I §6.3. Inputs are harmonised, characterised contributions, not raw inventories."""

from collections import defaultdict
from decimal import Decimal

from ..frozen import require
from ..native import number
from .measure import unique


def dec(x):
    return Decimal(str(number(x)))


def select(values, *, absolute=False, strict=False, minimum=1, target=None):
    amounts = {k: abs(v) if absolute else v for k, v in values.items()}
    total = sum(amounts.values()) if target is None else target
    if total <= 0 or not values:
        return dict(state="unresolved", denominator=float(total), selected=[], rows=[])
    rows = []
    selected = []
    running = Decimal(0)
    last = None
    for k in sorted(amounts, key=lambda k: (-amounts[k], k)):
        v = amounts[k]
        include = (
            len(selected) < minimum
            or running * 5 < total * 4
            or (strict and running * 5 == total * 4)
            or last == v
        )
        if include:
            selected.append(k)
            last = v
        running += v
        rows.append(
            dict(
                id=k,
                amount=float(values[k]),
                fraction=float(v / total),
                cumulative=float(running / total),
                included=include,
            )
        )
    enough = running * 5 > total * 4 if strict else running * 5 >= total * 4
    return dict(
        state="computed" if enough and len(selected) >= minimum else "unresolved",
        denominator=float(total),
        selected=selected,
        rows=rows,
    )


def hotspots(s):
    require(s["basis"] and s["method_version"] and s["use_stage"], "EF basis, version and use stage")
    cats = unique(s["categories"])
    require(
        len(cats) >= 3 and set(s["expected_categories"]) == {r["id"] for r in cats},
        "provide complete category set",
    )
    scores = {}
    expanded = {}
    for cat in cats:
        require(cat["unit"], "impact unit")
        nf, weight = dec(cat["normalisation"]), dec(cat["weight"])
        require(nf > 0 and weight >= 0, "invalid factors")
        parts = defaultdict(lambda: defaultdict(Decimal))
        flow = defaultdict(lambda: defaultdict(lambda: defaultdict(Decimal)))
        for r in cat["processes"]:
            st, p = r["stage"], r["process"]
            require(st and p, "stage and UUID")
            parts[st][p] += dec(r["impact"])
            for kind in ("flows", "direct"):
                for key, x in r.get(kind, {}).items():
                    flow[st, p][kind][key] += dec(x)
        stage = {k: sum(v.values()) for k, v in parts.items()}
        total = sum(stage.values())
        require(
            parts and abs(total - dec(cat["total"])) <= max(abs(total), 1) * Decimal("1e-9"),
            "impacts do not close",
        )
        scores[cat["id"]] = total / nf * weight
        expanded[cat["id"]] = (stage, parts, flow)
    require(abs(sum(dec(c["weight"]) for c in cats) - 1) <= Decimal("0.0001"), "weights must sum to one")
    chosen = select(scores, minimum=3)
    output = {}
    missing = []
    for k in chosen["selected"]:
        stage, parts, flow = expanded[k]
        use = s["use_stage"]
        total = sum(stage.values())
        if total <= 0:
            missing.append([k, "nonpositive stage denominator"])
            continue
        stages = {"all": select(stage, strict=True)}
        share = stage.get(use, 0) / total
        if share > Decimal(".5") and len(stage) > 1:
            stages["other"] = select({st: v for st, v in stage.items() if st != use}, strict=True)
        if any(v["state"] != "computed" for v in stages.values()):
            missing.append([k, "stage denominator"])
        groups = (
            {"all": list(stage)}
            if share < Decimal(".5")
            else {"use": [use], "other": [st for st in stage if st != use]}
        )
        pools = {}
        details = []
        for name, sts in groups.items():
            if not sts:
                continue
            keys = sorted((st, p) for st in sts for p in parts[st])
            by_id = {f"{st}/{p}": (st, p) for st, p in keys}
            require(len(keys) == len(by_id), "ambiguous process id")
            pool = select({i: parts[st][p] for i, (st, p) in by_id.items()}, absolute=True, strict=True)
            pools[name] = pool
            if pool["state"] != "computed":
                missing.append([k, name, "empty pool"])
            for i in pool["selected"]:
                pair = by_id[i]
                record = dict(process=i)
                for kind in ("flows", "direct"):
                    f = flow[pair][kind]
                    if not f:
                        if kind == "flows" or s.get("level1") is True:
                            missing.append([k, i, kind])
                        continue
                    if kind == "flows":
                        value = parts[pair[0]][pair[1]]
                        require(
                            abs(sum(f.values()) - value) <= max(abs(value), 1) * Decimal("1e-9"),
                            "flow contribution mismatch",
                        )
                    record[kind] = select(f, absolute=True)
                    if record[kind]["state"] != "computed":
                        missing.append([k, i, kind])
                details.append(record)
        output[k] = dict(use_share=float(share), stages=stages, processes=pools, elementary=details)
    return dict(
        categories=chosen,
        detail=output,
        missing=missing,
        state="partial" if missing else chosen["state"],
        tie_policy="include boundary ties",
        version=s["method_version"],
    )


def difference(s):
    require(s["basis"] and s["unit"], "comparison scope")
    a, b = s["left"], s["right"]
    values = {k: dec(a.get(k, 0)) - dec(b.get(k, 0)) for k in sorted(set(a) | set(b))}
    require(values, "empty model")
    return dict(
        delta=float(sum(values.values())),
        unit=s["unit"],
        direction="left-right",
        drivers=select(values, absolute=True, strict=True),
    )
