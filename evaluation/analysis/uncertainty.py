"""Paired propagation, structural alternatives and sensitivity on explicit models."""

import numpy as np
from scipy.special import ndtr

from ..frozen import require
from ..native import number
from .measure import nonnegative, unique


def classify(lo, hi, delta):
    require(number(lo) <= number(hi) and nonnegative(delta) >= 0, "bad interval")
    if hi < -delta:
        return "lower"
    if lo > delta:
        return "higher"
    if -delta <= lo and hi <= delta:
        return "equivalent"
    return "unresolved"


def scenarios(s):
    delta = nonnegative(s["delta"])
    rows = unique(s["rows"])
    bounds = []
    for row in rows:
        require(row["basis"], "missing alternative basis")
        lo, hi = row["difference"]
        bounds.append(dict(id=row["id"], lo=lo, hi=hi, state=classify(lo, hi, delta)))
    lo = min(r["lo"] for r in bounds)
    hi = max(r["hi"] for r in bounds)
    return dict(branches=bounds, lo=lo, hi=hi, delta=delta, state=classify(lo, hi, delta), unit=s["unit"])


def flip(s):
    if "coefficients" in s:
        return polynomial(s)
    intercept = number(s["intercept"])
    slope = number(s["slope"])
    delta = nonnegative(s["delta"])
    l, h = map(number, s["range"])
    require(l <= h, "range")
    roots = []
    for threshold in sorted({-delta, 0.0, delta}):
        x = (threshold - intercept) / slope if slope else None
        roots.append(
            dict(threshold=threshold, root=x, attainable=l <= x <= h if slope else intercept == threshold)
        )
    ends = sorted([intercept + slope * x for x in (l, h)])
    return dict(roots=roots, range=ends, state=classify(*ends, delta))


def response(m, variables):
    result = number(m["base"])
    for name, coefficient in m.get("weights", {}).items():
        result = result + number(coefficient) * variables[name]
    for term in m.get("interactions", []):
        result = result + number(term["coefficient"]) * variables[term["x"]] * variables[term["y"]]
    return result


def simulate(s):
    # Gaussian copula correlations are latent normal correlations, never fitted here.
    n = s["n"]
    spec = s["variables"]
    require(type(n) is int and 2 <= n <= 1000000 and spec, "sample size")
    delta = nonnegative(s["delta"])
    k = len(spec)
    corr = np.asarray(s.get("latent_correlation", np.eye(k)), dtype=float)
    require(
        corr.shape == (k, k)
        and np.allclose(corr, corr.T)
        and np.allclose(np.diag(corr), 1)
        and np.linalg.eigvalsh(corr).min() >= -1e-10,
        "latent correlation",
    )
    if "latent_correlation" in s:
        require(s.get("order") == list(spec), "correlation variable order")
    rng = np.random.default_rng(s["seed"])
    u = ndtr(rng.multivariate_normal(np.zeros(k), corr, n, check_valid="raise"))
    variables = {}
    for i, (key, r) in enumerate(spec.items()):
        lo, hi = number(r["lo"]), number(r["hi"])
        require(lo < hi and r["source"] and r["unit"], "distribution basis")
        a = u[:, i]
        if r["distribution"] == "uniform":
            x = lo + (hi - lo) * a
        elif r["distribution"] == "triangular":
            m = number(r["mode"])
            require(lo <= m <= hi, "triangular mode")
            x = np.where(
                a < (m - lo) / (hi - lo),
                lo + np.sqrt(a * (hi - lo) * (m - lo)),
                hi - np.sqrt((1 - a) * (hi - lo) * (hi - m)),
            )
        else:
            raise ValueError("unsupported distribution")
        variables[key] = x
    a, b = [np.broadcast_to(response(s[side], variables), (n,)) for side in ("left", "right")]
    direction = s.get("direction", "right-left")
    require(direction in ("right-left", "left-right"), "specify comparison orientation")
    diff = a - b if direction == "left-right" else b - a
    require(np.isfinite(diff).all(), "nonfinite output")
    probs = lambda x: [float(np.mean(test)) for test in (x < -delta, abs(x) <= delta, x > delta)]
    from ..inputs import digest
    from .diagnostic import checkpoints
    from .propagation import distribution, frequencies

    violations = {}
    for row in s.get("checks", []):
        require(row["id"] not in violations, "duplicate physical constraint")
        value = np.broadcast_to(response(row, variables), (n,))
        outside = (value < number(row["lo"])) if "lo" in row else np.zeros(n, dtype=bool)
        if "hi" in row:
            outside |= value > number(row["hi"])
        require("hi" in row or "lo" in row, "constraint without a bound")
        violations[row["id"]] = dict(
            count=int(outside.sum()),
            rate=float(outside.mean()),
            first_indices=np.flatnonzero(outside)[:12].tolist(),
            mask_digest=digest(np.packbits(outside).tobytes().hex()),
        )

    return dict(
        checkpoints=checkpoints(diff, delta),
        paired=dict(
            left=distribution(a),
            right=distribution(b),
            variance=float(np.var(diff, ddof=1)),
            covariance=float(np.cov(a, b, ddof=1)[0, 1]),
            lo=float(diff.min()),
            hi=float(diff.max()),
            variances=[float(np.var(values, ddof=1)) for values in (a, b)],
            preview=[list(map(float, xyz)) for xyz in zip(a[:5], b[:5], diff[:5])],
            **({"draws": np.stack([a, b, diff], axis=1).tolist()} if s.get("retain") else {}),
            fingerprint=digest([a.tobytes().hex(), b.tobytes().hex()]),
        ),
        violations=violations,
        failures=[],
        n=n,
        seed=s["seed"],
        unit=s["unit"],
        direction=direction,
        model_scope="response",
        threshold=frequencies(diff, delta),
        order=list(spec),
        **distribution(diff),
        lower_equivalent_higher=probs(diff),
        half_run_drift=max(abs(x - y) for x, y in zip(probs(diff), probs(diff[: n // 2]))),
    )


def sensitivity(s):
    # Saltelli/Jansen estimators for independent uniform inputs. Interactions allowed.
    n = s["n"]
    require(type(n) is int and 32 <= n <= 500000 and s["basis"], "sensitivity design")
    rng = np.random.default_rng(s["seed"])
    keys = list(s["ranges"])
    require(keys, "empty ranges")
    a, b = {}, {}
    for key, (lo, hi) in s["ranges"].items():
        require(number(lo) < number(hi), "invalid range")
        a[key], b[key] = rng.uniform(lo, hi, (2, n))
    model = s["model"]
    f = lambda x: np.broadcast_to(response(model, x), (n,))
    fa, fb = f(a), f(b)
    var = float(np.var(np.r_[fa, fb], ddof=1))
    middle = {k: sum(v) / 2 for k, v in s["ranges"].items()}
    base = response(model, middle)
    output = {}
    for key, (lo, hi) in s["ranges"].items():
        alt = f({**a, key: b[key]})
        d = (hi - lo) * 1e-4
        h = lambda x: response(model, {**middle, key: middle[key] + x})
        slope = (h(d) - h(-d)) / (2 * d)
        output[key] = dict(
            slope=slope,
            elasticity=slope * middle[key] / base if abs(base) > 1e-12 else None,
            first=float(1 - np.mean((fb - alt) ** 2) / (2 * var)) if var else None,
            total=float(np.mean((fa - alt) ** 2) / (2 * var)) if var else None,
        )
    return dict(variance=var, indices=output, n=n, seed=s["seed"])


def morris(s):
    """Randomised one-factor trajectories on an even grid in normalised space."""
    n, levels = s["trajectories"], s["levels"]
    require(
        type(n) is int
        and 2 <= n <= 100000
        and type(levels) is int
        and levels >= 4
        and levels % 2 == 0
        and s["basis"]
        and s["ranges"],
        "Morris design",
    )
    keys = list(s["ranges"])
    limits = np.array([[number(x) for x in s["ranges"][k]] for k in keys])
    require(limits.shape == (len(keys), 2) and np.all(limits[:, 0] < limits[:, 1]), "Morris bounds")
    half = levels // 2
    step = half / (levels - 1)
    rng = np.random.default_rng(s["seed"])
    effects = np.empty((n, len(keys)))

    def evaluate(point):
        x = limits[:, 0] + (limits[:, 1] - limits[:, 0]) * point / (levels - 1)
        return response(s["model"], dict(zip(keys, x)))

    for i in range(n):
        direction = rng.choice([-1, 1], len(keys))
        point = rng.integers(0, half, len(keys)) + half * (direction < 0)
        y = evaluate(point)
        for j in rng.permutation(len(keys)):
            point[j] += direction[j] * half
            after = evaluate(point)
            effects[i, j] = (after - y) / (direction[j] * step)
            y = after
    require(np.isfinite(effects).all(), "Morris response")
    return dict(
        trajectories=n,
        step=step,
        levels=levels,
        seed=s["seed"],
        effects={
            k: dict(mu_star=float(abs(e).mean()), mean=float(e.mean()), sigma=float(e.std(ddof=1)))
            for k, e in zip(keys, effects.T)
        },
    )


def polynomial(s):
    """Bounded one-variable responses in ascending powers, including touching roots.

    Split the domain at all stationary points before bracketing. This is a
    numerical witness, not a global proof for an arbitrary analyst's program.
    """
    from numpy.polynomial import Polynomial
    from scipy.optimize import brentq

    c = [number(x) for x in s["coefficients"]]
    lo, hi = map(number, s["range"])
    require(c and lo <= hi and s.get("basis"), "有界多项式及证据")
    f = Polynomial(c).trim()
    delta = nonnegative(s["delta"])

    def near(x, y):
        return bool(np.isclose(x, y, atol=1e-12, rtol=1e-12))

    def roots(g):
        if g.degree() < 1:
            return []
        critical = [lo, *roots(g.deriv()), hi]
        vals = [float(g(v)) for v in critical]
        require(np.isfinite(vals).all(), "非有限值，须缩放后重算")
        candidates = [x for x, z in zip(critical, vals) if near(z, 0)]
        for l, r, a, b in zip(critical, critical[1:], vals, vals[1:]):
            if (a < 0 < b or b < 0 < a) and not (near(a, 0) or near(b, 0)):
                candidates.append(brentq(g, l, r))
        unique = []
        for x in sorted(candidates):
            if not unique or not near(unique[-1], x):
                unique.append(float(x))
        return unique

    out = []
    for threshold in sorted({-delta, 0.0, delta}):
        q = f - threshold
        hits = roots(q)
        if not hits:
            out.append(
                dict(threshold=threshold, root=None, attainable=bool(q.degree() == 0 and near(q(0), 0)))
            )
        for x in hits:
            error = float(q(x))
            require(abs(error) <= 1e-8 * max(1, abs(threshold)), "非线性根回代超差")
            out.append(
                dict(
                    threshold=threshold,
                    root=x,
                    attainable=True,
                    residual=error,
                    stationary=near(f.deriv()(x), 0),
                )
            )
    points = [lo, *roots(f.deriv()), hi]
    values = [float(f(x)) for x in points]
    bounds = [min(values), max(values)]
    return dict(roots=out, range=bounds, state=classify(*bounds, delta), stationary_points=points[1:-1])
