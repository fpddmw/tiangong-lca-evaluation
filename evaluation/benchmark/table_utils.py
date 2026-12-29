"""Common numeric formatting, CSV output, ordinal agreement and optional exploratory stats."""

import csv
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


def _mean(vals: Iterable[Optional[float]]) -> Optional[float]:
    nums = [float(v) for v in vals if v is not None]
    return (sum(nums) / len(nums)) if nums else None


def _r3(val: Optional[float]) -> Optional[float]:
    return round(val, 3) if val is not None else None


def _ratio(num: int, den: int) -> Optional[float]:
    return (float(num) / float(den)) if den > 0 else None


def _fmt_pct(v: Optional[float]) -> str:
    return "—" if v is None else f"{v * 100.0:.0f}%"


def _write_csv(path: Path, rows: list[dict], fieldnames=None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None and not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(fieldnames) if fieldnames is not None else list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _linear_weighted_kappa_5pt(pairs: List[Tuple[int, int]]) -> Dict[str, Any]:
    n, k = len(pairs), 5
    if n < 2:
        return {"value": None, "n_pairs": n, "weights": "linear_5pt_ordinal", "caveat": "insufficient_pairs"}
    obs = sum(abs(a - b) / float(k - 1) for a, b in pairs) / float(n)
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    exp = sum((na / float(n)) * (nb / float(n)) * (abs(i - j) / float(k - 1)) for i, na in ca.items() for j, nb in cb.items())
    if exp <= 1e-12:
        return {"value": None, "n_pairs": n, "weights": "linear_5pt_ordinal", "caveat": "zero_expected_disagreement"}
    return {
        "value": round(1.0 - obs / exp, 4),
        "n_pairs": n,
        "weights": "linear_5pt_ordinal",
        "caveat": "small_sample_not_calibrated" if n < 30 else "verify_blinding_and_independence",
    }


def _is_strongly_connected(nodes: List[str], edges: Dict[str, set]) -> bool:
    if len(nodes) < 2:
        return False

    def _reachable(start: str, adj: Dict[str, set]) -> set:
        seen, stack = {start}, [start]
        while stack:
            cur = stack.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    rev: Dict[str, set] = defaultdict(set)
    for u, nbrs in edges.items():
        for v in nbrs:
            rev[v].add(u)
    root = nodes[0]
    return len(_reachable(root, edges)) == len(nodes) and len(_reachable(root, rev)) == len(nodes)


def compute_exploratory_bradley_terry(pairwise_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Optional exploratory Bradley-Terry MLE on decisive pairwise comparisons only.

    Non-decisive outcomes (substantially_equivalent, mixed_strengths, insufficient_evidence)
    are reported transparently and NEVER coerced into wins or forced rankings.
    """
    outcome_counts = Counter(str(r.get("outcome") or "") for r in pairwise_rows)
    unique_cases = sorted({str(r.get("case_id") or "") for r in pairwise_rows if r.get("case_id")})
    wins: Dict[Tuple[str, str], int] = defaultdict(int)
    totals: Dict[Tuple[str, str], int] = defaultdict(int)
    win_adj: Dict[str, set] = defaultdict(set)
    methods_set: set = set()
    decisive_count = 0

    for row in pairwise_rows:
        ma = str(row.get("method_a") or row.get("run_a") or "").strip()
        mb = str(row.get("method_b") or row.get("run_b") or "").strip()
        out = str(row.get("outcome") or "").strip()
        if not ma or not mb or ma == mb:
            continue
        methods_set.add(ma)
        methods_set.add(mb)
        if out == "run_a_better":
            wins[(ma, mb)] += 1
            totals[(ma, mb)] += 1
            totals[(mb, ma)] += 1
            win_adj[ma].add(mb)
            decisive_count += 1
        elif out == "run_b_better":
            wins[(mb, ma)] += 1
            totals[(ma, mb)] += 1
            totals[(mb, ma)] += 1
            win_adj[mb].add(ma)
            decisive_count += 1

    methods = sorted(methods_set)
    caveat = (
        "small_sample_exploratory_only_do_not_use_as_core_conclusion"
        if len(unique_cases) < 5
        else "exploratory_only_do_not_replace_qualitative_comparison"
    )
    base_result: Dict[str, Any] = {
        "exploratory_only": True,
        "n_cases": len(unique_cases),
        "n_total_pairs": len(pairwise_rows),
        "n_decisive_pairs": decisive_count,
        "n_non_decisive_pairs": len(pairwise_rows) - decisive_count,
        "outcome_counts": dict(sorted(outcome_counts.items())),
        "caveat": caveat,
    }
    if len(methods) < 2 or decisive_count < 2:
        return {**base_result, "status": "not_estimable", "reason": "insufficient_decisive_pairs", "methods": []}
    if not _is_strongly_connected(methods, win_adj):
        return {
            **base_result,
            "status": "not_estimable",
            "reason": "decisive_win_graph_not_strongly_connected",
            "methods": [
                {
                    "method": m,
                    "decisive_wins": sum(wins[(m, o)] for o in methods if o != m),
                    "decisive_losses": sum(wins[(o, m)] for o in methods if o != m),
                    "strength": None,
                    "log_strength": None,
                }
                for m in methods
            ],
        }

    # Standard MM fixed-point iteration for Bradley-Terry MLE
    p = {m: 1.0 for m in methods}
    w_tot = {m: sum(wins[(m, o)] for o in methods if o != m) for m in methods}
    for _ in range(500):
        p_new: Dict[str, float] = {}
        max_diff = 0.0
        for m in methods:
            denom = sum(totals[(m, o)] / (p[m] + p[o]) for o in methods if o != m and totals[(m, o)] > 0)
            p_new[m] = (w_tot[m] / denom) if denom > 0 else p[m]
        gmean = math.exp(sum(math.log(max(v, 1e-12)) for v in p_new.values()) / len(methods))
        for m in methods:
            p_new[m] /= gmean
            max_diff = max(max_diff, abs(p_new[m] - p[m]))
        p = p_new
        if max_diff < 1e-10:
            break

    rows = [
        {
            "method": m,
            "decisive_wins": w_tot[m],
            "decisive_losses": sum(wins[(o, m)] for o in methods if o != m),
            "strength": round(p[m], 4),
            "log_strength": round(math.log(max(p[m], 1e-12)), 4),
        }
        for m in sorted(methods, key=lambda x: (-p[x], x))
    ]
    return {**base_result, "status": "estimated_exploratory", "reason": "", "methods": rows}
