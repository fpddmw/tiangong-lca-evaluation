"""Common numeric formatting and CSV output. No ratings or protocol selection."""

import csv
from collections import Counter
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


def _linear_weighted_kappa_13pt(pairs: List[Tuple[int, int]]) -> Dict[str, Any]:
    n, k = len(pairs), 13
    if n < 2:
        return {"value": None, "n_pairs": n, "weights": "linear_13pt_ordinal", "caveat": "insufficient_pairs"}
    obs = sum(abs(a - b) / float(k - 1) for a, b in pairs) / float(n)
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    exp = sum((na / float(n)) * (nb / float(n)) * (abs(i - j) / float(k - 1)) for i, na in ca.items() for j, nb in cb.items())
    if exp <= 1e-12:
        return {"value": None, "n_pairs": n, "weights": "linear_13pt_ordinal", "caveat": "zero_expected_disagreement"}
    return {
        "value": round(1.0 - obs / exp, 4),
        "n_pairs": n,
        "weights": "linear_13pt_ordinal",
        "caveat": "small_sample_not_calibrated" if n < 30 else "verify_blinding_and_independence",
    }
