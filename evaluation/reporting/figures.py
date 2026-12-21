"""Clean, self-contained inline SVG charts for publication-grade v7 offline LCA reports."""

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
    width = 740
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
        f'<div class="svg-wrap" data-figure="recomputation-bar"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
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

    width = 740
    left_pad = 200
    right_pad = 155
    plot_w = width - left_pad - right_pad
    row_h = 30
    top_pad = 36
    height = top_pad + len(valid) * row_h + 26

    def sx(v):
        return left_pad + (v - vmin) / (vmax - vmin) * plot_w

    zx = sx(0.0)
    parts = [
        f'<div class="svg-wrap" data-figure="interval-bounds"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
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


def pef_dqr_comparison_chart(title, rows):
    """PEF DQR 1..5 chart comparing original vs fact-reconciled conditional DQR.

    rows = [(label, orig_dqr, cond_dqr_or_none, has_caveat), ...]
    """
    valid = []
    for item in rows or []:
        lbl = item[0]
        orig = _finite_float(item[1])
        cond = _finite_float(item[2]) if len(item) > 2 else None
        cav = bool(item[3]) if len(item) > 3 else False
        if orig is not None:
            valid.append((lbl, orig, cond, cav))
    if not valid:
        return ""

    has_cond = any(c is not None for _, _, c, _ in valid)
    width = 780
    left_pad = 175
    right_pad = 225
    plot_w = width - left_pad - right_pad
    row_h = 38 if has_cond else 30
    top_pad = 58 if has_cond else 46
    height = top_pad + len(valid) * row_h + 26

    def sx(v):
        return left_pad + (max(1.0, min(5.0, v)) - 1.0) / 4.0 * plot_w

    parts = [
        f'<div class="svg-wrap" data-figure="pef-dqr"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
        f'<text x="8" y="18" font-size="13" font-weight="600" fill="#0f172a">{escape(title)} (PEF DQR 1–5，越小越优)</text>',
    ]
    if has_cond:
        parts.extend(
            [
                '<rect x="8" y="25" width="12" height="9" rx="2" fill="#2563eb"/>',
                '<text x="24" y="33" font-size="11" fill="#334155">原卡 DQR（无限制）</text>',
                '<rect x="132" y="25" width="12" height="9" rx="2" fill="#d97706"/>',
                '<text x="148" y="33" font-size="11" fill="#334155">原卡 DQR（含范围/前提限制）</text>',
                '<rect x="308" y="25" width="12" height="9" rx="2" fill="#dc2626"/>',
                '<text x="324" y="33" font-size="11" fill="#334155">事实对账条件重算 DQR</text>',
            ]
        )

    for idx, (thresh, lbl) in enumerate(((1.5, "1.5 优"), (2.0, "2.0 良+"), (3.0, "3.0 良"), (4.0, "4.0 般"))):
        tx = sx(thresh)
        ty = top_pad - (15 if idx == 0 else 7)
        parts.append(f'<line x1="{tx:.1f}" y1="{top_pad - 4}" x2="{tx:.1f}" y2="{height - 16}" stroke="#cbd5e1" stroke-dasharray="3,3"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty}" font-size="10.5" text-anchor="middle" fill="#64748b">{lbl}</text>')

    for i, (label, orig, cond, has_caveat) in enumerate(valid):
        y = top_pad + i * row_h
        x_orig = sx(orig)
        orig_color = "#d97706" if has_caveat else ("#16a34a" if orig <= 1.5 else "#2563eb" if orig <= 3.0 else "#dc2626")
        parts.append(f'<text x="{left_pad - 8}" y="{y + 17}" font-size="12" text-anchor="end" fill="#334155">{escape(str(label)[:22])}</text>')
        if has_cond:
            parts.append(f'<rect x="{left_pad}" y="{y + 4}" width="{max(x_orig - left_pad, 4):.1f}" height="12" rx="2" fill="{orig_color}"/>')
            if cond is not None:
                x_cond = sx(cond)
                parts.append(f'<rect x="{left_pad}" y="{y + 19}" width="{max(x_cond - left_pad, 4):.1f}" height="12" rx="2" fill="#dc2626"/>')
                txt_x = max(x_orig, x_cond) + 6
                lbl_txt = f"{fmt_num(orig, 4)} → {fmt_num(cond, 4)}" + (" (受限)" if has_caveat else "")
            else:
                txt_x = x_orig + 6
                lbl_txt = fmt_num(orig, 4) + (" (受限)" if has_caveat else "")
            parts.append(f'<text x="{txt_x:.1f}" y="{y + 18}" font-size="11.5" fill="#0f172a">{escape(lbl_txt)}</text>')
        else:
            parts.append(f'<rect x="{left_pad}" y="{y + 5}" width="{max(x_orig - left_pad, 4):.1f}" height="15" rx="3" fill="{orig_color}"/>')
            suffix = " (有范围/前提限制)" if has_caveat else ""
            parts.append(f'<text x="{x_orig + 6:.1f}" y="{y + 16}" font-size="11.5" fill="#0f172a">{escape(fmt_num(orig, 4))}{suffix}</text>')
    parts.append("</svg></div>")
    return "\n".join(parts)


ROOT_CAUSE_PALETTE = (
    ("foreground_evidence_gap", "前景取证缺口", "#d97706"),
    ("foreground_modeling_error", "前景建模误差", "#dc2626"),
    ("background_db_gap", "背景库缺口", "#7c3aed"),
    ("unspecified", "未归类", "#64748b"),
)


def aspect_gaps_root_cause_chart(title, aspect_rows):
    """6-Aspect stacked horizontal bar chart of open backlog items by root_cause.

    aspect_rows = [(label, {root_cause: count, ...}), ...]
    """
    if not aspect_rows:
        return ""
    totals = [sum(int(counts.get(rc, 0)) for rc, _, _ in ROOT_CAUSE_PALETTE) for _, counts in aspect_rows]
    max_total = max(totals, default=0)
    if max_total == 0:
        return ""

    width = 780
    left_pad = 225
    right_pad = 85
    plot_w = width - left_pad - right_pad
    row_h = 30
    top_pad = 54
    height = top_pad + len(aspect_rows) * row_h + 22
    scale = plot_w / max_total

    parts = [
        f'<div class="svg-wrap" data-figure="aspect-gaps"><svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" aria-label="{escape(title)}">',
        f'<text x="8" y="18" font-size="13" font-weight="600" fill="#0f172a">{escape(title)}</text>',
    ]
    lx = 8
    for _, rc_label, color in ROOT_CAUSE_PALETTE:
        parts.append(f'<rect x="{lx}" y="26" width="12" height="10" rx="2" fill="{color}"/>')
        parts.append(f'<text x="{lx + 16}" y="35" font-size="11" fill="#334155">{escape(rc_label)}</text>')
        lx += 116

    for i, ((label, counts), total) in enumerate(zip(aspect_rows, totals)):
        y = top_pad + i * row_h
        parts.append(
            f'<text x="{left_pad - 8}" y="{y + 16}" font-size="12" text-anchor="end" fill="#334155">{escape(str(label)[:28])}</text>'
        )
        cur_x = float(left_pad)
        for rc, _, color in ROOT_CAUSE_PALETTE:
            cnt = int(counts.get(rc, 0))
            if cnt > 0:
                seg_w = max(cnt * scale, 2.0)
                parts.append(f'<rect x="{cur_x:.1f}" y="{y + 4}" width="{seg_w:.1f}" height="16" rx="2" fill="{color}"/>')
                cur_x += seg_w
        parts.append(f'<text x="{cur_x + 6:.1f}" y="{y + 16}" font-size="11.5" fill="#0f172a">{total} 项</text>')

    parts.append("</svg></div>")
    return "\n".join(parts)
