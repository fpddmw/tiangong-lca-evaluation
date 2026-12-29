"""Common numeric formatting and CSV output. No ratings or protocol selection."""

import csv
from pathlib import Path
from typing import Iterable, Optional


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
