"""Independent methods. Discrete observations, continuous aggregates and eligibility are different."""

from datetime import date
from fractions import Fraction
from math import fsum

from ..frozen import require
from ..native import number
from .measure import unique
from .significance import dec, select

AXES = ("TeR", "TiR", "GeR", "P")

PEF_BAND_LABELS = {
    1: "Excellent (≤1.5)",
    2: "Very good (1.5–2.0]",
    3: "Good (2.0–3.0]",
    4: "Fair (3.0–4.0]",
    5: "Poor (>4.0)",
}

ILCD_BAND_LABELS = {
    "high": "High quality (≤1.6)",
    "basic": "Basic quality (1.6–3.0]",
    "estimate": "Data estimate (3.0–4.0]",
    "outside_table": "Outside table (>4.0)",
}


def pef_band(score):
    """PEF Annex I Table 22 band from an exact Fraction or finite float in [1, 5]."""
    val = score if isinstance(score, Fraction) else Fraction(str(number(score)))
    require(1 <= val <= 5, f"PEF DQR score out of scale [1, 5]: {score}")
    return 1 + sum(val > Fraction(str(t)) for t in (1.5, 2, 3, 4))


def pef_band_label(band):
    require(band in PEF_BAND_LABELS, f"invalid PEF band {band}")
    return PEF_BAND_LABELS[band]


def ilcd_band(score):
    """JRC ILCD Handbook Annex A Table 7 band from Fraction or finite float in [1, 5]."""
    val = score if isinstance(score, Fraction) else Fraction(str(number(score)))
    require(1 <= val <= 5, f"ILCD DQR score out of scale [1, 5]: {score}")
    return (
        "high"
        if val <= Fraction("1.6")
        else "basic"
        if val <= 3
        else "estimate"
        if val <= 4
        else "outside_table"
    )


def epa_completeness_band(score):
    """US EPA/600/R-16/096 Table 12 completeness DQI band (>80, 60–79, 40–59, <40) in [0, 100]."""
    val = score if isinstance(score, Fraction) else Fraction(str(number(score)))
    require(0 <= val <= 100, f"EPA completeness score out of range [0, 100]: {score}")
    if val > 80:
        return 1
    if 60 <= val <= 79:
        return 2
    if 40 <= val <= 59:
        return 3
    if val < 40:
        return 4
    return None


def fact(x, values):
    require(isinstance(x, str) and x in values, "unresolved or invalid observation: " + str(x))
    return values.index(x) + 1


def boolean(x):
    require(type(x) is bool, "explicit yes/no needed")
    return x


def route(s):
    if boolean(s["operated"]):
        return "1"
    if not boolean(s["access"]):
        return "3"
    require(s["option"] in ("1", "2"), "select supplier data option")
    return "2." + s["option"]


def dnm(s):
    records = {}
    require(
        "processes" in s,
        "expected processes array (examples/methods/pef-dnm.json). For a dataset use calc pef-dqr",
    )
    for r in unique(s["processes"]):
        require(r["basis"], "company control evidence")
        branch = route(r)
        records[r["id"]] = dict(
            route=branch,
            limit=1.5 if branch in ("1", "2.1") else 3,
            procedure={
                "1": "company",
                "2.1": "company",
                "2.2": "replace_transport_and_power",
                "3": "aggregated_secondary",
            }[branch],
        )
    return dict(processes=records)


def aggregate(rows):
    unique(rows)
    w = {r["id"]: Fraction(str(number(r["weight"]))) for r in rows}
    denom = sum(w.values())
    require(
        denom > 0 and min(w.values()) >= 0, "positive contribution basis required, review credits separately"
    )
    means = {}
    for k in AXES:
        require(all(1 <= number(r[k]) <= 5 for r in rows), "original/aggregate DQR range")
        means[k] = sum(w[r["id"]] * Fraction(str(r[k])) for r in rows) / denom
    score = sum(means.values()) / 4
    return dict(
        dimensions={k: float(v) for k, v in means.items()},
        dqr=float(score),
        dqr_fraction=str(score),
        weights={k: float(v / denom) for k, v in w.items()},
        band=pef_band(score),
    )


def company(s):
    items = unique(s["rows"])
    require(
        s["all_ef_categories"] is True and s["complete_partition"] is True,
        "require all EF weighted impacts and complete denominator",
    )
    values = {r["id"]: dec(r["impact"]) for r in items}
    require(all(v >= 0 for v in values.values()), "credits require separate review")
    total = dec(s["total_impact"])
    require(
        total > 0 and abs(sum(values.values()) - total) <= total * dec(1e-13), "total contribution mismatch"
    )
    total = sum(values.values())
    groups = {}
    chosen = set()
    for kind in ("activity", "direct"):
        pool = {r["id"]: values[r["id"]] for r in items if r["kind"] == kind}
        if kind == "direct" and not pool:
            require(s.get("no_direct_basis"), "justify absence of direct exchanges")
            continue
        groups[kind] = select(pool, target=total if kind == "activity" else None)
        chosen.update(groups[kind]["selected"])
    require(all(r["kind"] in ("activity", "direct") for r in items), "unknown data type")
    if any(g["state"] != "computed" for g in groups.values()):
        return dict(state="unresolved", groups=groups, reason="80% denominator unreachable or zero")
    scores = []
    failed = []
    for r in items:
        if r["id"] not in chosen:
            continue
        require(r["basis"], "Table 23 evidence")
        require(type(r["period"]) is int and 1 <= r["period"] <= 3, "outside Table 23 period")
        tech = fact(r["technology"], ["exact", "proxy"])
        geo = fact(r["geography"], ["exact", "partial"])
        precision = fact(r["precision"], ["external", "internal_reviewed", "unchecked", "estimate_reviewed"])
        row = dict(id=r["id"], weight=r["impact"], TeR=tech, TiR=r["period"], GeR=geo, P=min(precision, 3))
        scores.append(row)
        if max(tech, geo, row["TiR"]) > 2 or row["P"] > 3:
            failed.append(r["id"])
    return dict(**aggregate(scores), groups=groups, rows=scores, item_limits_exceeded=failed)


def time_score(r):
    if r["valid_until"] is None:
        return 5
    v = date.fromisoformat(r["valid_until"])
    p = date.fromisoformat(r["publication"])
    if p <= v:
        require(
            not r.get("valid_from") or p >= date.fromisoformat(r["valid_from"]), "publication before validity"
        )
        return 1
    for i, step in enumerate((2, 4, 6), 2):
        try:
            end = v.replace(year=v.year + step)
        except ValueError:
            end = v.replace(year=v.year + step, day=28)
        if p <= end:
            return i
    return 5


def secondary(s, branch):
    require(s["ef_compliant"] is True, "EF secondary data required")
    original = {k: number(s["original"][k]) for k in AXES}
    require(all(1 <= v <= 5 for v in original.values()), "original quality range")
    dims = original.copy()
    if branch == "2.2":
        require(
            s["disaggregated"] is True
            and all(s[k] for k in ("transport_distance_ref", "transport_ref", "power_ref")),
            "missing supply-chain substitutions",
        )
        dims["GeR"] = float(dec(original["GeR"]) * dec(0.7))
    else:
        require(s["aggregated"] is True, "aggregated secondary dataset required")
    if branch == "2.2" or boolean(s["most_relevant"]):
        dims.update(
            TeR=fact(s["technology"], ["exact", "mix", "partial", "similar", "different"]), TiR=time_score(s)
        )
        if branch == "3":
            dims["GeR"] = fact(
                s["geography"], ["country", "region", "one_region", "similar_outside", "different"]
            )
    if dims["GeR"] < 1:
        return dict(
            state="unresolved", dimensions=dims, reason="30% adjustment below scale, check applicable rule"
        )
    return aggregate([dict(id="secondary", weight=1, **dims)])


def pef(s):
    require(s["basis"], "DNM and table evidence")
    if s["path"] == "study":
        rows = unique(s["rows"])
        require(
            len(s["relevant"]) == len(rows)
            and set(s["relevant"]) == {r["id"] for r in rows}
            and all(r["basis"] for r in rows)
            and s["single_score"] is True,
            "most-relevant processes with overall EF weights",
        )
        return dict(**aggregate(rows), state="computed", route="study")
    branch = route(s)
    own = branch in ("1", "2.1")
    require(s["path"] == ("company" if own else "secondary"), "wrong DNM route")
    if own:
        require(not s.get("ilcd_el"), "company-specific route cannot substitute an ILCD proxy")
        require(s["company_specific"] is True, "company-specific evidence")
        result = company(s)
    elif s.get("ilcd_el") is True:
        require(
            s["proxy_basis"] and 0 <= number(s["combined_proxy_share"]) <= 1,
            "proxy hierarchy and cumulative share",
        )
        return dict(
            state="excluded_from_recalculation" if s["combined_proxy_share"] <= 0.10 else "limit_exceeded",
            route=branch,
            limit=0.10,
        )
    else:
        result = secondary(s, branch)
    limit = 1.5 if own else 3.0
    if "dqr" in result:
        met = Fraction(result["dqr_fraction"]) <= limit
        result.update(
            dataset_limit_met=met,
            state="limits_met" if met and not result.get("item_limits_exceeded") else "limit_exceeded",
        )
    return dict(**result, limit=limit, route=branch)


def ilcd(s):
    xs = []
    for k in ("TeR", "GR", "TiR", "C", "P", "M"):
        n = s["ratings"][k]
        require(
            type(n) is int and 0 <= n <= 5 and s["basis"][k], "ILCD scores or documented non-applicability"
        )
        if n:
            xs.append(n)
    require(xs, "no applicable dimensions")
    score = Fraction(sum(xs) + 4 * max(xs), len(xs) + 4)
    return dict(
        dqr=float(score),
        weakest=max(xs),
        applicable=len(xs),
        band=ilcd_band(score),
    )


def epa(s):
    require(s["basis"], "EPA flow evidence")

    def temporal(years):
        if years is None:
            return 5
        require(number(years) >= 0, "year difference")
        return None if years == 15 else 1 + sum(years >= x for x in (3, 6, 10, 15))

    def technology(xs):
        require(len(xs) == 4, "design, conditions, quality, scale")
        return 5 - sum(boolean(x) for x in xs)

    def collection(w):
        if w is None:
            return 5
        require(0 <= number(w) <= 1, "invalid share")
        if 0.79 < w <= 0.8 or 0.59 < w < 0.6:
            return None
        return 1 + sum(w < x for x in (0.8, 0.6, 0.4)) + int(not boolean(s["adequate_period"]))

    def reliability(x):
        return [1, 2, 2, 3, 4, 5][
            fact(
                x,
                [
                    "verified_measure",
                    "verified_calculation",
                    "unverified_measure",
                    "unverified_calculation",
                    "documented_estimate",
                    "undocumented_estimate",
                ],
            )
            - 1
        ]

    def geographic(x):
        return fact(x, ["same", "related1", "related2", "related_more", "different"])

    out, missing, bounds = {}, [], []
    for name, column, fn in (
        ("temporal", "years", temporal),
        ("geographic", "geography", geographic),
        ("technological", "technology", technology),
        ("reliability", "source", reliability),
        ("collection", "market_share", collection),
    ):
        try:
            out[name] = fn(s[column])
            if out[name] is None:
                bounds.append(name)
        except KeyError as exc:
            missing.append(exc.args[0])
            out[name] = None
    if missing:
        out["missing"] = missing
    if bounds:
        out["boundaries"] = bounds
    return dict(**out, state="missing" if missing else "boundary_review" if bounds else "computed")


VARIANCE = {
    "reliability": [0, 0.0006, 0.002, 0.008, 0.04],
    "completeness": [0, 0.0001, 0.0006, 0.002, 0.008],
    "temporal": [0, 0.0002, 0.002, 0.008, 0.04],
    "geographic": [0, 0.000025, 0.0001, 0.0006, 0.002],
    "technology": [0, 0.0006, 0.008, 0.04, 0.12],
}


def pedigree(s):
    add = {}
    for k, values in VARIANCE.items():
        rating = s["ratings"][k]
        require(type(rating) is int and 1 <= rating <= 5 and s["basis"][k], "pedigree grade and evidence")
        add[k] = values[rating - 1]
    return dict(additional=add, additional_variance=fsum(add.values()))
