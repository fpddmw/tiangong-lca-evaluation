"""Foreground modelling. The evidence for substitutability remains a scientific judgment."""

import math

import numpy as np

from ..frozen import require
from ..native import number
from .data_quality import boolean
from .measure import nonnegative
from .significance import dec


def matrix(s):
    for key in ("a", "b", "c", "y"):
        for item in s[key]:
            for v in [item] if key == "y" else item:
                number(v)
    a, b, c, y = [np.array(s[k], dtype=float) for k in ("a", "b", "c", "y")]
    require(
        y.ndim == 1
        and a.shape == (len(y), len(y))
        and b.ndim == c.ndim == 2
        and b.shape[1] == len(y)
        and c.shape[1] == len(b),
        "matrix axes",
    )
    require(all(v.size and np.isfinite(v).all() for v in (a, b, c, y)), "empty or nonfinite input")
    return a, b, c, y


def solve(s):
    a, b, c, y = matrix(s)
    sys = np.eye(len(y)) - a
    try:
        x = np.linalg.solve(sys, y)
    except np.linalg.LinAlgError as exc:
        raise ValueError("singular model") from exc
    g = b @ x
    h = c @ g
    require(np.isfinite(h).all(), "nonfinite results")
    return dict(
        x=x.tolist(),
        g=g.tolist(),
        h=h.tolist(),
        residual=float(np.max(abs(sys @ x - y))),
        condition=float(np.linalg.cond(sys)),
    )


def multifunction(s):
    require(s["basis"], "document category rule and reasoning")
    kind = s["relation"]
    if kind in ("meter", "utility", "separate"):
        return dict(
            state="investigate_service" if kind == "utility" else "reconstruct_inventory", joint=False
        )
    require(kind == "joint", "resolve relationship first")
    options = []
    for k in ["subdivision", "expansion"]:
        require(s[k]["basis"], k)
        if boolean(s[k]["feasible"]):
            options.append(k)
    if not options:
        require(s["physical"]["basis"], "mechanism evidence")
        options = ["physical"] if boolean(s["physical"]["feasible"]) else ["other_justified"]
    return dict(
        joint=True, options=options, state="consistent_path" if s["selected"] in options else "review_choice"
    )


def substitution(s):
    require(s["unit"] and s["basis"] and boolean(s["equivalent"]), "functional equivalence unresolved")
    credit = nonnegative(s["coproduct"]) * nonnegative(s["replacement_ratio"]) * number(s["avoided_per_unit"])
    return dict(credit=credit, net=number(s["joint"]) - credit, unit=s["unit"])


def cff(s):
    require(s["unit"] and s["basis"] and s["quality_basis"], "CFF factor provenance")
    a, b, r1, r2, r3, heat, power = [
        number(s[k]) for k in ("A", "B", "R1", "R2", "R3", "heat", "electricity")
    ]
    require(0.2 <= a <= 0.8 and all(0 <= v <= 1 for v in (b, r1, r2, r3, heat, power)), "CFF factors")
    require(b == 0 or s.get("annex_II_C_ref"), "non-default B")
    require(dec(r2) + dec(r3) <= 1 and dec(heat) + dec(power) <= 1, "inconsistent fractions")
    ev, er, eol, evs, eer, eh, ee, ed = [
        number(s[k])
        for k in ("Ev", "Erecycled", "ErecyclingEoL", "Ev_star", "Eer", "Eheat", "Eelectricity", "Ed")
    ]
    qi, qo, lhv = [nonnegative(s[k]) for k in ("Qin_over_Qp", "Qout_over_Qp", "LHV")]
    material = (1 - r1) * ev + r1 * (a * er + (1 - a) * ev * qi) + (1 - a) * r2 * (eol - evs * qo)
    energy = (1 - b) * r3 * (eer - lhv * (heat * eh + power * ee))
    disposal = float(1 - dec(r2) - dec(r3)) * ed
    return dict(
        material=material,
        energy=energy,
        disposal=disposal,
        total=math.fsum([material, energy, disposal]),
        unit=s["unit"],
    )
