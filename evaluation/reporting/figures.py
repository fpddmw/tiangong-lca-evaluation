"""Clean, self-contained inline SVG charts for publication-grade offline LCA reports."""

from html import escape
import math


def fmt_num(val, digits=4):
    if val is None:
        return "—"
    if isinstance(val, bool):
        return "是" if val else "否"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        if not math.isfinite(val):
            return "—"
        if val == 0:
            return "0"
        if abs(val) >= 1e6 or abs(val) < 1e-4:
            return f"{val:.{digits}g}"
        s = f"{val:.{digits}f}".rstrip("0").rstrip(".")
        if s in ("", "-", "-0", "0"):
            return f"{val:.{digits}g}"
        return s
    return str(val)


def _finite_float(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    f = float(v)
    return f if math.isfinite(f) else None


def bar_chart(title, rows, unit):
    """Horizontal bar chart supporting positive & negative values. rows = [(label, value), ...]."""
    valid = [(lbl, f) for lbl, v in (rows or []) if (f := _finite_float(v)) is not None]
    if not valid:
        return ""
    max_abs = max((abs(v) for _, v in valid), default=1.0) or 1.0
    width = 720
    left_pad = 220
    right_pad = 120
    plot_w = width - left_pad - right_pad
    has_neg = any(v < 0 for _, v in valid)
    zero_x = left_pad + (plot_w / 2 if has_neg else 0)
    scale = (plot_w / 2 if has_neg else plot_w) / max_abs
    row_h = 28
    top_pad = 36
    height = top_pad + len(valid) * row_h + 24

    parts = [
        f'<div class="svg-wrap"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
        f'<text x="8" y="20" font-size="13" font-weight="600" fill="#0f172a">{escape(title)} ({escape(unit)})</text>',
        f'<line x1="{zero_x:.1f}" y1="{top_pad - 6}" x2="{zero_x:.1f}" y2="{height - 14}" stroke="#94a3b8" stroke-width="1"/>',
    ]
    for i, (label, val) in enumerate(valid):
        y = top_pad + i * row_h
        bar_w = abs(val) * scale
        x = zero_x if val >= 0 else zero_x - bar_w
        fill = "#2563eb" if val >= 0 else "#059669"
        parts.append(
            f'<text x="{left_pad - 8}" y="{y + 16}" font-size="12" text-anchor="end" fill="#334155">{escape(str(label)[:30])}</text>'
        )
        if val != 0:
            parts.append(f'<rect x="{x:.1f}" y="{y + 4}" width="{max(bar_w, 1.5):.1f}" height="16" rx="3" fill="{fill}"/>')
        txt_x = (x + bar_w + 6) if val >= 0 else (zero_x + 6)
        parts.append(
            f'<text x="{txt_x:.1f}" y="{y + 16}" font-size="11.5" fill="#0f172a">{escape(fmt_num(val))}</text>'
        )
    parts.append("</svg></div>")
    return "\n".join(parts)


def interval_chart(title, rows, unit):
    """Range/interval plot with dashed zero reference line. rows = [(label, lo, hi), ...]."""
    valid = []
    for item in rows or []:
        lbl, lo, hi = item[0], _finite_float(item[1]), _finite_float(item[2])
        if lo is not None and hi is not None and lo <= hi:
            valid.append((lbl, lo, hi))
    if not valid:
        return ""
    lo_all = min(min(r[1] for r in valid), 0.0)
    hi_all = max(max(r[2] for r in valid), 0.0)
    span = (hi_all - lo_all) or 1.0
    pad = span * 0.12
    vmin, vmax = lo_all - pad, hi_all + pad

    width = 720
    left_pad = 200
    right_pad = 150
    plot_w = width - left_pad - right_pad
    row_h = 30
    top_pad = 36
    height = top_pad + len(valid) * row_h + 26

    def sx(v):
        return left_pad + (v - vmin) / (vmax - vmin) * plot_w

    zx = sx(0.0)
    parts = [
        f'<div class="svg-wrap"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
        f'<text x="8" y="20" font-size="13" font-weight="600" fill="#0f172a">{escape(title)} ({escape(unit)})</text>',
        f'<line x1="{zx:.1f}" y1="{top_pad - 6}" x2="{zx:.1f}" y2="{height - 18}" stroke="#dc2626" stroke-dasharray="4,3" stroke-width="1.2"/>',
        f'<text x="{zx:.1f}" y="{height - 5}" font-size="11" text-anchor="middle" fill="#dc2626">0</text>',
    ]
    for i, (label, lo, hi) in enumerate(valid):
        y = top_pad + i * row_h + 12
        x1, x2 = sx(lo), sx(hi)
        crosses = lo <= 0 <= hi
        color = "#d97706" if crosses else "#2563eb"
        parts.append(
            f'<text x="{left_pad - 8}" y="{y + 4}" font-size="12" text-anchor="end" fill="#334155">{escape(str(label)[:26])}</text>'
        )
        parts.append(f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{x1:.1f}" cy="{y}" r="3.5" fill="{color}"/>')
        parts.append(f'<circle cx="{x2:.1f}" cy="{y}" r="3.5" fill="{color}"/>')
        parts.append(
            f'<text x="{width - right_pad + 8}" y="{y + 4}" font-size="11.5" fill="#0f172a">[{escape(fmt_num(lo))}, {escape(fmt_num(hi))}]</text>'
        )
    parts.append("</svg></div>")
    return "\n".join(parts)


def dqr_chart(title, rows):
    """PEF DQR 1..5 scale bar chart with Table 22 threshold markers. rows = [(label, dqr, has_caveat), ...]."""
    valid = [(lbl, f, bool(cav)) for lbl, dqr, cav in (rows or []) if (f := _finite_float(dqr)) is not None]
    if not valid:
        return ""
    width = 740
    left_pad = 160
    right_pad = 195
    plot_w = width - left_pad - right_pad
    row_h = 30
    top_pad = 44
    height = top_pad + len(valid) * row_h + 26

    def sx(v):
        return left_pad + (max(1.0, min(5.0, v)) - 1.0) / 4.0 * plot_w

    parts = [
        f'<div class="svg-wrap"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
        f'<text x="8" y="18" font-size="13" font-weight="600" fill="#0f172a">{escape(title)} (PEF DQR 1–5，越小越优)</text>',
    ]
    for idx, (thresh, lbl) in enumerate(((1.5, "1.5 优"), (2.0, "2.0 良+"), (3.0, "3.0 良"), (4.0, "4.0 般"))):
        tx = sx(thresh)
        ty = top_pad - (16 if idx == 0 else 8)
        parts.append(f'<line x1="{tx:.1f}" y1="{top_pad - 4}" x2="{tx:.1f}" y2="{height - 18}" stroke="#cbd5e1" stroke-dasharray="3,3"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty}" font-size="10.5" text-anchor="middle" fill="#64748b">{lbl}</text>')

    for i, (label, dqr, has_caveat) in enumerate(valid):
        y = top_pad + i * row_h
        x2 = sx(dqr)
        color = "#d97706" if has_caveat else ("#16a34a" if dqr <= 1.5 else "#2563eb" if dqr <= 3.0 else "#dc2626")
        parts.append(f'<text x="{left_pad - 8}" y="{y + 16}" font-size="12" text-anchor="end" fill="#334155">{escape(str(label)[:20])}</text>')
        parts.append(f'<rect x="{left_pad}" y="{y + 5}" width="{max(x2 - left_pad, 4):.1f}" height="15" rx="3" fill="{color}"/>')
        suffix = " (有范围/前提限制)" if has_caveat else ""
        parts.append(f'<text x="{x2 + 6:.1f}" y="{y + 16}" font-size="11.5" fill="#0f172a">{escape(fmt_num(dqr, 4))}{suffix}</text>')
    parts.append("</svg></div>")
    return "\n".join(parts)
