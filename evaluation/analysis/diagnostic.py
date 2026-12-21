"""Cross-checks on the locked method package, matrices, contribution tables and runs."""

from collections import defaultdict, deque
from math import fsum, isclose, isfinite

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from ..frozen import require
from ..native import DENSE_LIMIT, number, propagate, sparse_factor
from .measure import contribution, unique


def categories(s):
    actual = s["actual"]
    expected = s.get("expected", [])
    targets = (
        {r["id"]: r for r in unique([dict(id=v) if isinstance(v, str) else v for v in expected])}
        if expected
        else {}
    )
    rows = []
    for axis in sorted(actual.keys() | targets.keys()):
        target, observed = targets.get(axis, {}), actual.get(axis)
        if observed is None:
            state = "missing"
        elif any(observed.get(k) != target[k] for k in ("version", "unit") if k in target):
            state = "mismatch"
        elif axis not in targets:
            state = "unscoped" if not targets else "extra"
        elif not observed.get("unit") or not observed.get("version"):
            state = "incomplete"
        elif observed.get("active_cf") == 0 or observed["net"] == 0:
            state = "review_zero"
        elif not target.get("unit") or not target.get("version"):
            state = "identity_only"
        else:
            state = "matched"
        rows.append(dict(id=axis, expected=target, actual=observed, state=state))
    missing = [r["id"] for r in rows if r["state"] == "missing"]
    matched = sum(r["state"] == "matched" for r in rows)
    return dict(
        rows=rows,
        missing=missing,
        expected_count=len(targets),
        matched=matched,
        present=len(targets) - len(missing),
        identity_coverage=(len(targets) - len(missing)) / len(targets) if targets else None,
        observed_count=len(actual),
        coverage=matched / len(targets) if targets else None,
        state="computed" if targets and matched == len(targets) == len(rows) else "partial",
    )


def stages(s):
    require(s["unit"] and s["values"] and s["basis"], "stage basis")
    totals = defaultdict(list)
    unresolved = {}
    require(s["map"].keys() <= s["values"].keys(), "unknown stage item")
    for k, v in s["values"].items():
        split = s["map"].get(k)
        if not split:
            unresolved[k] = number(v)
            continue
        if isinstance(split, str):
            split = {split: 1}
        require(
            all(name and 0 <= number(w) <= 1 for name, w in split.items())
            and isclose(fsum(split.values()), 1, abs_tol=1e-12, rel_tol=1e-12),
            "stage shares",
        )
        for name, w in split.items():
            totals[name].append(number(v) * w)
    totals = {k: fsum(v) for k, v in totals.items()}
    total = number(s["total"])
    residual = total - fsum(totals.values())
    error = residual - fsum(unresolved.values())
    scale = max(abs(total), fsum(map(abs, s["values"].values())))
    return dict(
        unit=s["unit"],
        stages=totals,
        unassigned=unresolved,
        unassigned_absolute=fsum(map(abs, unresolved.values())),
        total=total,
        residual=residual,
        error=error,
        state="conflict" if abs(error) > 1e-9 * scale else "partial" if unresolved else "computed",
    )


def cycles(s):
    """SCC gains concern the compiled A, x=Ax+y. Negative coefficients are not silently clipped."""
    a = np.asarray(s["a"], float)
    y = np.asarray(s["y"], float)
    require(
        y.ndim == 1
        and len(y) > 0
        and a.shape == (len(y), len(y))
        and np.isfinite(a).all()
        and np.isfinite(y).all(),
        "technology shape",
    )
    size = len(y)
    _, labels = connected_components(csr_matrix(a), connection="strong")
    groups = defaultdict(list)
    for j, k in enumerate(labels):
        groups[int(k)].append(j)
    loops = []
    for block in groups.values():
        if len(block) == 1 and not a[block[0], block[0]]:
            continue
        x = a[np.ix_(block, block)]
        loops.append(
            dict(
                indices=block,
                gain=float(max(abs(np.linalg.eigvals(x)))),
                absolute_gain=float(max(abs(np.linalg.eigvals(np.abs(x))))),
            )
        )
    if size <= DENSE_LIMIT:
        matrix = np.eye(size) - a
        singular = np.linalg.svd(matrix, compute_uv=False)
        rank = int(np.count_nonzero(singular > singular[0] * size * np.finfo(float).eps))
        cond = float(singular[0] / singular[-1]) if singular[-1] else None
    else:
        matrix, lu = sparse_factor(a)
        rank = size
        norm = float(np.asarray(abs(matrix).sum(axis=0)).max())
        if np.min(a) >= 0 and all(loop["absolute_gain"] < 1 for loop in loops):
            # A convergent nonnegative network has a nonnegative inverse.
            inv_norm = float(lu.solve(np.ones(size), trans="T").max())
        else:
            # Exact absolute column sums one block at a time for signed networks.
            inv_norm = 0.0
            for start in range(0, size, 32):
                columns = np.arange(start, min(start + 32, size))
                rhs = np.zeros((size, len(columns)))
                rhs[columns, np.arange(len(columns))] = 1
                inv_norm = max(inv_norm, float(np.abs(lu.solve(rhs)).sum(axis=0).max()))
        cond = norm * inv_norm
    result = dict(
        cycles=loops,
        size=size,
        rank=rank,
        rank_basis="svd" if size <= DENSE_LIMIT else "LU pivots, not numerical SVD rank",
        condition_norm="2" if size <= DENSE_LIMIT else "1",
        condition=cond if cond and isfinite(cond) else None,
        spectral_radius=max((r["gain"] for r in loops), default=0),
        absolute_radius=max((r["absolute_gain"] for r in loops), default=0),
    )
    if rank < size:
        augmented = int(np.linalg.matrix_rank(np.column_stack((matrix, y))))
        return dict(**result, state="singular", solution="inconsistent" if augmented > rank else "nonunique")
    base = np.linalg.solve(matrix, y) if size <= DENSE_LIMIT else lu.solve(y)
    step = number(s.get("step", 1e-6))
    require(0 < step < 1, "relative coefficient perturbation")
    changes = []
    for sign in (-1, 1):
        try:
            delta = propagate(a * (1 + sign * step), y) - base
            changes.append(dict(step=sign * step, max_change=number(float(np.max(abs(delta))))))
        except (np.linalg.LinAlgError, ValueError):
            changes.append(dict(step=sign * step, max_change=None))
    review = (
        bool(loops)
        or bool(np.any(base < 0))
        or cond is None
        or cond * step >= 1
        or any(v["max_change"] is None for v in changes)
    )
    return dict(
        **result,
        state="review" if review else "computed",
        min_activity=float(min(base)),
        negative_activities=np.flatnonzero(base < 0).tolist(),
        perturbations=changes,
        max_change=max((x["max_change"] for x in changes if x["max_change"] is not None), default=None),
    )


def paths(s):
    """Each occurrence contributes only direct impact. Do not sum nested subsystem totals."""
    a = np.asarray(s["a"], float)
    demand = np.asarray(s["y"], float)
    f = np.asarray(s["factors"], float)
    depth, limit = s.get("depth", 4), s.get("limit", 128)
    require(
        demand.ndim == 1
        and a.shape == (len(demand), len(demand))
        and f.shape == demand.shape
        and all(np.isfinite(x).all() for x in (a, demand, f)),
        "path axes",
    )
    require(
        type(depth) is int and type(limit) is int and 0 <= depth <= 64 and 1 <= limit <= 100000, "path budget"
    )
    total = number(s["total"])
    gain = number(s["absolute_radius"]) if "absolute_radius" in s else cycles(s)["absolute_radius"]
    horizon = min(depth, 1) if gain >= 1 else depth
    todo = deque([([int(i)], float(demand[i])) for i in np.flatnonzero(demand)])
    rows = []
    stopped = False
    while todo and len(rows) < limit:
        path, q = todo.popleft()
        last = path[-1]
        rows.append(dict(indices=path, amount=q, factor=float(f[last]), impact=number(float(q * f[last]))))
        for j in np.flatnonzero(a[:, last]):
            if len(path) > horizon or len(todo) + len(rows) >= limit:
                stopped = True
                break
            todo.append((path + [int(j)], number(float(q * a[j, last]))))
    part = fsum(r["impact"] for r in rows)
    return dict(
        rows=rows,
        depth=horizon,
        limit=limit,
        order="breadth_first",
        total=total,
        sum=part,
        remainder=total - part,
        absolute_radius=gain,
        state="partial" if stopped or todo or gain >= 1 else "computed",
    )


def chain(s):
    """Adjacent differences only. Nulls break the chain. Explicit corrections are not cut-offs."""
    rows = unique(s["layers"])
    require(len(rows) > 1 and s["unit"], "expected layers and unit")
    missing, conflicts, edges = [], [], []
    for i, item in enumerate(rows):
        if item.get("value") is None or (item["id"] == "readback" and not item.get("independent")):
            missing.append(item["id"])
        else:
            number(item["value"])
            require(item.get("unit", s["unit"]) == s["unit"], "mismatched layer units")
            if i > 0 and rows[i - 1]["id"] not in missing:
                left = rows[i - 1]
                correction = number(item.get("adjustment", 0))
                require(not correction or item.get("basis"), "unexplained adjustment")
                expected = left["value"] + correction
                delta = item["value"] - expected
                if not isclose(expected, item["value"], rel_tol=1e-9):
                    conflicts.append(item["id"])
                edges.append(dict(left=left["id"], right=item["id"], delta=delta, adjustment=correction))
    return dict(
        layers=rows,
        edges=edges,
        unit=s["unit"],
        missing=missing,
        conflicts=conflicts,
        state="conflict" if conflicts else "partial" if missing else "computed",
    )


def aggregation(s):
    left, right = s["before"], s["after"]
    require(
        s["basis"] and all(left[k] and left[k] == right[k] for k in ("method", "unit", "scope")),
        "aligned aggregation comparison",
    )
    result = dict(change=number(right["total"]) - number(left["total"]), unit=left["unit"], missing=[])
    for name in ("nodes", "parameters", "explainable"):
        if left.get(name) is None or right.get(name) is None:
            result["missing"].append(name)
            continue
        a, b = left[name], right[name]
        require(len(set(a)) == len(a) and len(set(b)) == len(b), "duplicate aggregation object")
        result[name] = dict(
            before=len(a), after=len(b), lost=sorted(set(a) - set(b)), added=sorted(set(b) - set(a))
        )
    result["state"] = "partial" if result["missing"] else "computed"
    return result


def stability(s):
    """Compare absolute contribution hotspots including ties, on a fixed aligned basis."""
    variants = unique(s["variants"])
    require(len(variants) >= 2 and s["basis"], "comparable variants")
    ranks = defaultdict(list)
    sign = defaultdict(set)
    sets = []
    for v in variants:
        values = {k: abs(number(x)) for k, x in v["values"].items()}
        r = contribution(dict(values=values, unit=s["unit"], threshold=s.get("threshold", 0.8)))
        hot = {x["process"] for x in r["rows"] if x["screen"] == "priority"}
        sets.append(hot)
        ordered = sorted(values.values(), reverse=True)
        positions = {value: i + 1 for i, value in reversed(list(enumerate(ordered)))}
        for k, x in v["values"].items():
            ranks[k].append(positions[abs(x)])
            if x:
                sign[k].add(1 if x > 0 else -1)
    union = set.union(*sets)
    common = set.intersection(*sets)
    return dict(
        jaccard=len(common) / len(union) if union else None,
        convention="absolute",
        threshold=s.get("threshold", 0.8),
        ranks={k: [min(v), max(v)] for k, v in ranks.items()},
        reversed=sorted(k for k, v in sign.items() if len(v) > 1),
        changes=[
            dict(id=v["id"], hot=sorted(h), entered=sorted(h - sets[0]), left=sorted(sets[0] - h))
            for v, h in zip(variants, sets)
        ],
        state="computed" if union else "partial",
    )


def checkpoints(draws, delta):
    from .propagation import frequencies

    return [
        dict(
            n=n,
            quantiles=np.quantile(draws[:n], [0.05, 0.5, 0.95]).tolist(),
            frequencies=frequencies(draws[:n], delta) if delta is not None else {},
        )
        for n in sorted({len(draws) // 4, len(draws) // 2, len(draws)})
        if n > 0
    ]


def convergence(s):
    runs = s["runs"]
    require(runs and len({x["seed"] for x in runs}) == len(runs), "provide distinct seeds")
    freq_tol = number(s.get("frequency_tolerance", 0.01))
    qtol = s.get("quantile_tolerance")
    require(0 <= freq_tol <= 1 and (qtol is None or number(qtol) >= 0), "invalid drift tolerance")
    pairs = []
    failures = []
    finals = []
    enough = len(runs) >= 2
    for r in runs:
        pts = r["checkpoints"]
        require(pts and type(r["seed"]) is int, "record checkpoints and seed")
        failures.extend(dict(seed=r["seed"], failure=x) for x in r["failures"])
        enough &= len(pts) >= 3
        for a, b in zip(pts, pts[1:]):
            require(0 < a["n"] < b["n"], "increasing sample sizes")
            enough &= a["n"] * 2 == b["n"]
            pairs.append((a, b))
        finals.append(pts[-1])
    for i, item in enumerate(finals):
        pairs.extend((item, x) for x in finals[:i])
    enough &= len({x["n"] for x in finals}) == 1

    def drift(a, b):
        require(
            len(a["quantiles"]) == len(b["quantiles"])
            and a["quantiles"]
            and a["frequencies"].keys() == b["frequencies"].keys(),
            "comparable statistics",
        )
        q = max(abs(number(x) - number(y)) for x, y in zip(a["quantiles"], b["quantiles"]))
        p = max(
            (
                abs(number(x) - number(b["frequencies"][k]))
                for k, x in a["frequencies"].items()
                if k not in ("delta", "definition")
            ),
            default=None,
        )
        return dict(n=[a["n"], b["n"]], quantile=q, frequency=p)

    changes = [drift(a, b) for a, b in pairs]
    complete = bool(enough and not failures and qtol is not None)
    stable = (
        all(x["quantile"] <= qtol and (x["frequency"] is None or x["frequency"] <= freq_tol) for x in changes)
        if complete
        else None
    )
    return dict(
        state="computed" if stable else "review" if complete else "partial",
        changes=changes,
        stable=stable,
        seeds=[r["seed"] for r in runs],
        failures=failures,
        sizes=[x["n"] for x in finals],
        frequency_tolerance=freq_tol,
        quantile_tolerance=qtol,
    )
