"""Paired, seeded re-solves of explicit LCA models with shared uncertainty factors."""

import math

import numpy as np

from ..frozen import require
from ..native import number
from .data_quality import pedigree
from .measure import nonnegative
from .modelling import matrix


def lognormal(s):
    q = pedigree(s)
    median = number(s["median"])
    require(
        median > 0 and s["unit"] and s["variance_basis"], "positive exchange magnitude and variance basis"
    )
    var = nonnegative(s["basic_variance"]) + q["additional_variance"]
    sigma = math.sqrt(var)
    return dict(
        **q,
        log_variance=var,
        mu=math.log(median),
        sigma=sigma,
        median=median,
        arithmetic_mean=median * math.exp(var / 2),
        factor_2sigma=math.exp(2 * sigma),
        unit=s["unit"],
    )


def distribution(a):
    levels = [0.025, 0.05, 0.5, 0.95, 0.975]
    low, p05, median, p95, high = np.quantile(a, levels).tolist()
    return dict(
        mean=float(a.mean()),
        sd=float(a.std(ddof=1)),
        quantiles=[p05, median, p95],
        quantile_levels=[0.05, 0.5, 0.95],
        central_90=[p05, p95],
        central_95=[low, high],
    )


def frequencies(d, delta):
    return dict(
        delta=delta,
        lower=float(np.mean(d < -delta)),
        equivalent=float(np.mean(abs(d) <= delta)),
        higher=float(np.mean(d > delta)),
        below_zero=float(np.mean(d < 0)),
        above_zero=float(np.mean(d > 0)),
        definition="lower: d < -delta | equivalent: |d| <= delta | higher: d > delta",
    )


def propagate(s):
    n = s["n"]
    require(type(n) is int and 2 <= n <= 1000000 and s["basis"] and s["unit"], "sample size or scope")
    rng = np.random.default_rng(s["seed"])
    draws = {}
    names = sorted(s["variables"])
    require(names, "empty variables")
    for key in names:
        v = s["variables"][key]
        require(v["basis"], "parameter source")
        if v["distribution"] == "lognormal":
            draws[key] = rng.lognormal(number(v["mu"]), nonnegative(v["sigma"]), n)
        elif v["distribution"] == "uniform":
            require(number(v["lo"]) < number(v["hi"]), "reversed uniform range")
            draws[key] = rng.uniform(v["lo"], v["hi"], n)
        elif v["distribution"] == "triangular":
            draws[key] = rng.triangular(number(v["lo"]), number(v["mode"]), number(v["hi"]), n)
        else:
            raise ValueError("unsupported distribution")
    used = set()

    def run(m):
        arrays = dict(zip("abcy", matrix(m)))
        idx = m["impact_index"]
        require(type(idx) is int and 0 <= idx < len(arrays["c"]), "method axis")
        targets = set()
        for b in m["bindings"]:
            a = arrays[b["array"]]
            coords = tuple(b["index"])
            require(
                len(coords) == a.ndim
                and all(type(i) is int and 0 <= i < dim for i, dim in zip(coords, a.shape)),
                "coordinate",
            )
            point = b["array"], coords
            require(point not in targets, "duplicate parameter binding")
            targets.add(point)
            used.add(b["variable"])
        result = []
        for i in range(n):
            for b in m["bindings"]:
                arrays[b["array"]][tuple(b["index"])] = draws[b["variable"]][i] * number(b.get("factor", 1))
            try:
                x = np.linalg.solve(np.eye(len(arrays["a"])) - arrays["a"], arrays["y"])
            except np.linalg.LinAlgError as e:
                point = {k: float(v[i]) for k, v in draws.items()}
                raise ValueError(f"singular draw {i} · seed={s['seed']} · {point}") from e
            result.append(float(arrays["c"][idx] @ (arrays["b"] @ x)))
        require(np.isfinite(result).all(), "non-finite propagation")
        return np.array(result)

    from .diagnostic import checkpoints

    left = run(s["left"])
    out = dict(
        checkpoints=checkpoints(left, None),
        failures=[],
        n=n,
        seed=s["seed"],
        unit=s["unit"],
        left=distribution(left),
        model_scope="native"
        if all("native_case" in s[k] for k in ("left", "right") if k in s)
        else "specified_matrix",
        dimensions={k: len(s[k]["a"]) for k in ("left", "right") if k in s},
        variables=names,
        basis=s["basis"],
    )
    if "right" in s:
        require(s["left"]["method"] == s["right"]["method"] and s["left"]["method"], "incompatible methods")
        right = run(s["right"])
        diff = left - right
        delta = nonnegative(s["delta"])

        def probs(d):
            return [float(a.mean()) for a in (d < -delta, abs(d) <= delta, d > delta)]

        out.update(
            checkpoints=checkpoints(diff, delta),
            right=distribution(right),
            direction="left-right",
            difference=distribution(diff),
            threshold=frequencies(diff, delta),
            frequencies=probs(diff),
            half_run_drift=max(abs(a - b) for a, b in zip(probs(diff), probs(diff[: n // 2]))),
        )
    require(used == set(names), "unbound variables")
    return out
