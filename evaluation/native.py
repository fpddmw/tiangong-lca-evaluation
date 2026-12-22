"""Independent numerical checks for Tiangong local calculations."""

import math
from collections import Counter, defaultdict

import numpy as np

from .frozen import require


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=0.0)


def number(x):
    require(type(x) in (int, float) and math.isfinite(x), f"Invalid number {x!r}")
    return x


def equation(matrix, x, target, offset=None):
    """Return largest absolute and locally scaled errors. x = A x + y for this engine."""
    require(len(matrix) == len(target) and len(target) > 0, "row count")
    if offset is None:
        offset = [0.0] * len(target)
    require(len(offset) == len(target), "offset length")
    errors = []
    for row, y, actual in zip(matrix, offset, target):
        require(len(row) == len(x), "column count")
        terms = [v * a for v, a in zip(row, x) if v]
        expected = math.fsum(terms + [number(y)])
        diff = number(abs(expected - number(actual)))
        scale = max(abs(y) + math.fsum(map(abs, terms)), abs(actual))
        errors.append((diff, diff / scale if scale else 0.0))
    return {
        "abs": max(e[0] for e in errors),
        "scaled": max(e[1] for e in errors),
        "abs_row": max(range(len(errors)), key=lambda j: errors[j][0]),
        "scaled_row": max(range(len(errors)), key=lambda j: errors[j][1]),
    }


def reference(flow):
    return flow["id"] + "@" + flow["version"]


def cutoffs(model):
    root = model["reference"]["instanceId"]
    exchanges = {(i["id"], e["id"]): e for i in model["instances"] for e in i["exchanges"]}
    rows = []
    for item in model["cutoffs"]:
        port = item["port"]
        if port["instanceId"] == root:
            e = exchanges[root, port["exchangeId"]]
            rows.append(
                {
                    "exchange": e["id"],
                    "flow": reference(e["flow"]),
                    "direction": e["direction"],
                    "amount": number(e["amount"]),
                    "unit": e["unit"],
                }
            )
    return rows


DENSE_LIMIT = 384


def sparse_factor(a):
    """LU for I-A in CSC format. Frozen JSON may still use a dense source layout."""
    from scipy.sparse import csc_matrix, eye
    from scipy.sparse.linalg import splu

    matrix = eye(len(a), format="csc") - csc_matrix(a)
    try:
        return matrix, splu(matrix)
    except RuntimeError as e:
        raise ValueError("稀疏分解失败，秩和可解性需独立核实") from e


def propagate(a, demand, *, transpose=False):
    """Solve vectors or blocks of right hand sides without forming an inverse."""
    size = len(a)
    if size <= DENSE_LIMIT:
        return np.linalg.solve(np.eye(size) - (a.T if transpose else a), demand)
    _, lu = sparse_factor(a)
    b = np.asarray(demand, dtype=float)
    y = np.empty_like(b)
    mode = "T" if transpose else "N"
    if b.ndim == 1:
        y = lu.solve(b, trans=mode)
    else:
        for pos in range(0, b.shape[1], 32):
            block = slice(pos, pos + 32)
            y[:, block] = lu.solve(b[:, block], trans=mode)
    require(np.all(np.isfinite(y)), "nonfinite sparse result")
    return y


def solve_activities(a, y):
    """Use the exact topological evaluation order on DAGs.

    Pivot round-off, even 55.00000000000001, can invert a strict percentile
    comparison. Never fix this by rounding an authority's cutoff.
    """
    from collections import deque
    from math import fsum

    sources = [np.flatnonzero(row).tolist() for row in a]
    counts = [len(row) for row in sources]
    edges = [[] for _ in sources]
    for i, upstream in enumerate(sources):
        for j in upstream:
            edges[j].append(i)
    todo = deque(i for i, x in enumerate(counts) if not x)
    x = np.zeros_like(y, dtype=float)
    done = 0
    while todo:
        i = todo.popleft()
        x[i] = fsum([y[i]] + [a[i, j] * x[j] for j in sources[i]])
        done += 1
        for j in edges[i]:
            counts[j] -= 1
            if not counts[j]:
                todo.append(j)
    if done != len(y):
        return propagate(a, y)
    return x


def profile(prepared, x, vector, name):
    """Re-solve the whole system. Attribute direct burdens by compiler port, not by sort order."""
    n, model = prepared["numeric"], prepared["model"]
    axes = [a["id"] for a in n["methodAxes"]]
    a, b, c, y = [np.asarray(n[k], dtype=float) for k in ("a", "b", "c", "y")]
    solution = solve_activities(a, y)
    require(np.allclose(solution, x, rtol=1e-9, atol=1e-9), f"{name} solver")
    factors = c @ b
    direct = factors * solution
    views = n["views"]
    processes = {item["id"]: reference(item["process"]) for item in model["instances"]}
    ids = [reference_id["port"]["instanceId"] for reference_id in views]
    require(len(set(processes)) == len(model["instances"]), name + " duplicate instance")
    contributions = defaultdict(lambda: defaultdict(float))
    for j, instance in enumerate(ids):
        pid = processes[instance]
        for k, val in zip(axes, direct[:, j]):
            contributions[pid][k] += float(val)

    def check_sum(terms, axis, where):
        # Cancellation is judged on gross magnitudes, not a fixed tolerance in arbitrary units.
        error = abs(math.fsum(terms) - vector[axis])
        require(error <= 1e-9 * max(abs(vector[axis]), math.fsum(map(abs, terms))), f"{name} {where} {axis}")

    for k, terms in zip(axes, direct):
        check_sum(list(map(float, terms)), k, "direct")
    # First-tier paths include all upstream burdens, even for networks with loops.
    roots = np.flatnonzero(y)
    require(len(roots) == 1 and views[roots[0]]["port"] == model["reference"], name + " reference")
    root = int(roots[0])
    total = propagate(a, factors.T, transpose=True).T
    paths = {f"root/{processes[ids[root]]}": dict(zip(axes, map(float, factors[:, root] * y[root])))}
    for j in np.flatnonzero(a[:, root]):
        key = f"{j}/{processes[ids[j]]}"
        paths[key] = dict(zip(axes, map(float, total[:, j] * a[j, root] * y[root])))
    for k in axes:
        check_sum([p[k] for p in paths.values()], k, "paths")
    seen = {root}
    todo = [root]
    while todo:
        for j in np.flatnonzero(a[:, todo.pop()]):
            if j not in seen:
                seen.add(int(j))
                todo.append(int(j))
    missing = [ids[j] for j in range(len(ids)) if j not in seen]
    exchange = {(i["id"], e["id"]): e for i in model["instances"] for e in i["exchanges"]}
    conflicts = []
    for link in model["connections"]:
        up, down = [exchange[v["instanceId"], v["exchangeId"]] for v in (link["supplier"], link["consumer"])]
        if up["flow"] != down["flow"] or up["unit"] != down["unit"] or up["direction"] == down["direction"]:
            conflicts.append(link)
    inactive_cf = np.flatnonzero((c == 0).all(axis=0) & (np.abs(b @ solution) > 0))
    unit_map = {
        reference(instance["process"]): {e["id"]: e["unit"] for e in instance["exchanges"]}
        for instance in model["instances"]
    }
    # Exact local derivative dH_k / dA_ij = (CB(I-A)^-1)_ki x_j.
    # Keep every slope so the strongest input never substitutes for the full range.
    row_i, col_j = np.nonzero(a)
    active = np.abs(b @ solution) > 0
    influences = {}
    for axis, key in enumerate(axes):
        changes = total[axis, row_i] * a[row_i, col_j] * solution[col_j]
        n_edges = len(changes)
        peak = int(np.argmax(np.abs(changes))) if n_edges else None
        nz_f = np.flatnonzero(c[axis])
        if len(nz_f):
            elem_terms = (c[axis, nz_f][:, None] * b[nz_f, :]) * solution[None, :]
            term_pos = float(np.sum(elem_terms[elem_terms > 0]))
            term_neg = float(-np.sum(elem_terms[elem_terms < 0]))
        else:
            term_pos = 0.0
            term_neg = 0.0
        influences[key] = dict(
            tested=n_edges,
            slopes=[
                dict(
                    row=int(i),
                    column=int(j),
                    coefficient=float(a[i, j]),
                    derivative=float(total[axis, i] * solution[j]),
                    log_slope=number(float(s)),
                )
                for i, j, s in zip(row_i, col_j, changes)
            ],
            pair=[int(row_i[peak]), int(col_j[peak])] if n_edges else None,
            log_slope=float(changes[peak]) if n_edges else 0.0,
            cf_nonzero=int(len(nz_f)),
            active_cf=int(np.count_nonzero((c[axis] != 0) & active)),
            term_positive=term_pos,
            term_negative_magnitude=term_neg,
        )
    from .analysis.diagnostic import cycles
    from .analysis.diagnostic import paths as trace_paths

    structure = cycles(dict(a=a, y=y))
    decomposition = {
        axis: trace_paths(
            dict(
                a=a, y=y, factors=factors[i], total=vector[axis], absolute_radius=structure["absolute_radius"]
            )
        )
        for i, axis in enumerate(axes)
    }
    return dict(contributions), dict(
        stability=structure,
        paths=decomposition,
        reference=model["reference"],
        connections=model["connections"],
        columns=[
            dict(instance=k, process=processes[k], exchange=str(views[j]["port"].get("exchangeId", "")))
            for j, k in enumerate(ids)
        ],
        ports=[
            dict(
                instance=i["id"],
                process=reference(i["process"]),
                exchange=str(e["id"]),
                direction=e["direction"],
                unit=e["unit"],
                flow=reference(e["flow"]),
                amount=e.get("amount"),
            )
            for i in model["instances"]
            for e in i["exchanges"]
        ],
        influences=influences,
        # Sparse B coordinates are needed for local response of elementary flows.
        # The characterisation factors are already preserved by inventory row.
        activity=solution.tolist(),
        elementary={f"{i}/{j}": float(b[i, j]) for i, j in zip(*np.nonzero(b))},
        cutoff_ports=[
            str(x["port"]["instanceId"]) + "/" + str(x["port"]["exchangeId"])
            for x in model.get("cutoffs", [])
        ],
        exchange_units=unit_map,
        unreachable=missing,
        link_review=conflicts,
        first_tier=paths,
        axes_without_cf=[n["inventoryAxes"][j] for j in inactive_cf],
        active_axes=int(np.count_nonzero(b @ solution)),
    )


def native(snapshot, directory, record, methods):
    prefix = directory + "/output/"
    prepared = snapshot.get(prefix + "prepared.json")
    calc = snapshot.get(prefix + "result.json")
    lcia = snapshot.get(directory + "/calc_lcia.json")
    n = prepared["numeric"]
    name = record["case"]
    require(
        prepared["modelHash"] == calc["modelHash"]
        and calc["preparedArtifactSha256"] == snapshot.files[prefix + "prepared.json"],
        f"{name} binding",
    )
    require(calc["completeLciaScores"] and record["complete"], f"{name} incomplete")
    require(len(n["views"]) == len(calc["x"]) and len(n["inventoryAxes"]) == len(calc["g"]), f"{name} axes")
    residuals = {
        k: equation(n[k], calc[x], calc[z], n["y"] if k == "a" else None)
        for k, x, z in [("a", "x", "x"), ("b", "x", "g"), ("c", "g", "h")]
    }
    require(all(v["scaled"] <= 1e-9 for v in residuals.values()), f"{name} equations: {residuals}")
    axes = n["methodAxes"]
    items = {v["id"]: v for v in lcia["items"]}
    declared = record.get("scores", record.get("ef31_25"))
    require(
        len(axes) == len(calc["h"]) == len(lcia["items"]) == lcia["count"] == len(methods)
        and {a["id"] for a in axes} == set(methods) == set(items) == set(declared),
        f"{name} method coverage",
    )
    vector = {}
    units = {}
    for axis, h in zip(axes, calc["h"]):
        key = axis["id"]
        item = items[key]
        require(
            reference(axis) == reference(item)
            and axis["unit"] == item["unit"]
            and close(h, number(item["amount"]))
            and close(h, number(declared[key])),
            f"{name} method/version/unit/value {key}",
        )
        vector[key] = h
        units[key] = [axis["version"], axis["unit"]]
    root = cutoffs(prepared["model"])
    logged = Counter(
        (a["flow_uuid"] + "@" + a["flow_version"], a["direction"], a["amount"])
        for a in record["root_unlinked"]
    )
    require(
        logged == Counter((a["flow"], a["direction"], a["amount"]) for a in root)
        and len(prepared["model"]["cutoffs"]) == record["cutoff_count"],
        f"{name} cutoff records",
    )
    ref = n["reference"]
    require(math.isclose(math.fsum(n["y"]), record["amount"]), f"{name} demand")
    impacts, graph = profile(prepared, calc["x"], vector, name)
    inventory = [
        {
            "axis": ax,
            "quantity": number(value),
            "factors": {m["id"]: number(row[j]) for m, row in zip(axes, n["c"])},
            "contributions": {m["id"]: number(row[j] * value) for m, row in zip(axes, n["c"])},
        }
        for j, (ax, value) in enumerate(zip(n["inventoryAxes"], calc["g"]))
    ]
    return (
        vector,
        units,
        {
            "inventory": inventory,
            "residuals": residuals,
            "root_cutoffs": root,
            "cutoffs": record["cutoff_count"],
            "direct": impacts,
            "graph": graph,
            "reference": reference(ref["flow"]),
            "unit": ref["unit"],
            "demand": record["amount"],
            "delivered": {
                k: dict(solved=vector[k], calculated=items[k]["amount"], recorded=declared[k]) for k in vector
            },
        },
    )
