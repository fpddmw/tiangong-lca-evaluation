"""Quantitative screens: physical balance intervals, contribution hotspots, and multilingual TIDAS text."""

from fractions import Fraction
from math import fsum, isfinite

from .frozen import require


def _finite_fraction(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError("invalid interval")
    try:
        ok = isfinite(x)
    except OverflowError as exc:
        raise ValueError("invalid interval") from exc
    require(ok, "invalid interval")
    return Fraction(str(x))


def _fraction_to_finite_float(val, reason="balance overflow"):
    if val == 0:
        return 0.0
    try:
        out = float(val)
    except OverflowError as exc:
        raise ValueError(reason) from exc
    require(isfinite(out), reason)
    return 0.0 if out == 0 else out


def balance(rows):
    """Each interval is in one common unit and boundary, with nonnegative magnitude."""
    require(rows, "empty balance")
    require(len({(r["unit"], r["boundary"], r["quantity"]) for r in rows}) == 1, "mixed basis")
    lo_f, hi_f = Fraction(0), Fraction(0)
    for row in rows:
        sign = {"input": 1, "output": -1, "stock_increase": -1, "stock_decrease": 1}[row["role"]]
        a, b = row["interval"]
        fa, fb = _finite_fraction(a), _finite_fraction(b)
        require(0 <= fa <= fb, "invalid interval")
        lo_f += fa if sign > 0 else -fb
        hi_f += fb if sign > 0 else -fa
    l = _fraction_to_finite_float(lo_f)
    h = _fraction_to_finite_float(hi_f)
    return dict(lo=l, hi=h, zero_possible=lo_f <= 0 <= hi_f)


def hotspots(contributions, threshold=0.8):
    require(0 < threshold <= 1, "threshold")
    require(all(isfinite(x) for x in contributions.values()), "nonfinite contribution")
    pos = fsum(v for v in contributions.values() if v > 0)
    cum, rows, boundary_value = 0.0, [], None
    for pid, amount in sorted(contributions.items(), key=lambda item: -item[1]):
        frac = amount / pos if pos and amount > 0 else None
        label = (
            "negative"
            if amount < 0
            else "zero"
            if not amount
            else "priority"
            if cum < threshold or amount == boundary_value
            else "rest"
        )
        if label == "priority":
            boundary_value = amount
        cum += frac or 0
        rows.append(dict(process=pid, value=amount, positive_share=frac, screen=label))
    return rows


def text(entries):
    if not isinstance(entries, list):
        entries = [entries]
    for code in ("zh", "en"):
        for item in entries:
            if item.get("@xml:lang") == code:
                return item["#text"]
    return ""
