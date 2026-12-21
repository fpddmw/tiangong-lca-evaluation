"""Separate coverage of expected operations from EPA's flow-type model."""

from decimal import Decimal
from fractions import Fraction

from ..frozen import require
from ..native import number
from .data_quality import epa_completeness_band
from .measure import unique


def epa(s):
    require(s["scope"] and s["basis"], "independent expected-flow basis")
    parts = {}
    total = Fraction(0)
    for r in unique(s["rows"]):
        expected, evaluated = r["expected"], r["evaluated"]
        require(
            type(expected) is int and type(evaluated) is int and 0 <= evaluated <= expected and r["basis"],
            "flow counts or applicability",
        )
        w = Fraction(str(number(r["weight"])))
        require(
            (w > 0 and expected > 0) or (expected == 0 and w == 0), "adjust weights for inapplicable types"
        )
        parts[r["id"]] = w * evaluated / expected if expected else Fraction(0)
        total += w
    require(total > 0, "empty applicable list")
    score = sum(parts.values()) * 100 / total
    # EPA Table 12 prints >80, 60–79, 40–59 and <40. Keep unassigned
    # fractions (and 80 itself) visible in both standalone and full results.
    grade = epa_completeness_band(score)
    return dict(
        score=float(score),
        dqi=grade,
        state="computed" if grade else "boundary_review",
        points={k: float(v * 100 / total) for k, v in parts.items()},
        original_weight=float(total),
    )


def graph(s):
    nodes = {n["id"]: n for n in unique(s["nodes"])}
    root = s["root"]
    require(root in nodes, "missing reference process")
    missing = []
    seen = set()
    todo = [root]
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        for target in nodes[key]["providers"]:
            if target not in nodes:
                missing.append([key, target])
            else:
                todo.append(target)
    return dict(
        missing=missing,
        unreachable=sorted(set(nodes) - seen),
        reachable=len(seen),
        state="open" if missing else "linked",
    )


def omission(s):
    require(s["unit"] and s["basis"], "scope")
    included = Decimal(str(number(s["included"])))
    require(included > 0, "positive included amount")
    lo = hi = Decimal(0)
    for item in unique(s["rows"]):
        a, b = map(number, item["range"])
        require(item["basis"] and 0 <= a <= b, "omission basis")
        lo += Decimal(str(a))
        hi += Decimal(str(b))
    return dict(
        lo=float(lo / (lo + included)),
        hi=float(hi / (hi + included)),
        excluded=[float(lo), float(hi)],
        unit=s["unit"],
    )
