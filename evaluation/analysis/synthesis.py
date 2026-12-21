"""Multi-product shared process consistency and 7-gate external benchmark comparability."""

from collections import defaultdict

from ..frozen import require
from .measure import compare, unique


def shared(s):
    groups = defaultdict(list)
    for item in unique(s["rows"]):
        require(item["product"] and item["version"] and item["scope"], "process identity")
        groups[item["process"]].append(item)
    return dict(
        groups={
            k: dict(
                products=sorted({r["product"] for r in rows}),
                variants=[list(v) for v in sorted({(r["version"], r["scope"]) for r in rows})],
                inspect=len({(r["version"], r["scope"]) for r in rows}) > 1,
            )
            for k, rows in groups.items()
        }
    )


def benchmark(s):
    rows = []
    gates = ("function", "boundary", "method", "period", "geography", "units", "rules")
    for r in unique(s["rows"]):
        require(r["locator"] and r["basis"], "original table locator")
        include = all(r.get(k) is True for k in gates)
        rows.append(dict(r, comparable=include))
    result = compare(dict(s, rows=rows))
    for v, r in zip(result["rows"], rows):
        v["unresolved"] = [k for k in gates if r.get(k) is not True]
        v["locator"] = r["locator"]
    result["state"] = "review_comparability" if any(r["unresolved"] for r in result["rows"]) else "computed"
    result["transcription_conflicts"] = [
        r["id"] for r in result["rows"] if r["transcription_error"] not in (None, 0)
    ]
    return result
