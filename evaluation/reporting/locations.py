"""Offline evidence locator index (evidence/locations.html) and history replay (evidence/replay.html) for v7 3-book reports."""

from html import escape
import json
from urllib.parse import quote

from ..decisions import open_history
from ..inputs import digest
from ..locators import lookup, read_locator
from ..standards_eval import ASPECTS_ORDER

_NORMATIVE_DEFAULT_ASPECT = {
    "ISO40": "I_significance",
    "CFP": "II_completeness",
    "GBCFP": "II_completeness",
    "FORMAT": "III_data_quality",
    "TIDAS": "IV_modelling",
    "EPD": "VI_enterprise_consistency",
    "REVIEW": "VI_enterprise_consistency",
}

_COVERAGE_DEFAULT_ASPECT = {
    "pef": "III_data_quality",
    "epa": "III_data_quality",
    "ilcd": "III_data_quality",
    "ecoinvent": "V_uncertainty",
    "normative": "II_completeness",
}


def loc_anchor(ref):
    return "loc-" + digest(str(ref))[:14]


def ev_anchor(ref):
    return "ev-" + digest(str(ref))[:14]


def backlog_anchor(item_id):
    return "backlog-" + digest(str(item_id))[:14]


def is_evidence_ref(ref, intake):
    """True when ref resolves to evidence documents, baseline/native, calc, or script outputs.
    History events, ranges, statements, AND history handle slices (e.g. work_notes#L1-L5) return False."""
    if not isinstance(ref, str) or "#" not in ref:
        return False
    prefix = ref.partition("#")[0]
    docs = intake.get("documents", {}) if isinstance(intake, dict) else {}
    return prefix in docs or prefix in ("baseline", "native", "calc") or prefix.startswith("script:")


def collect_cited_refs(intake, baseline, audit, decisions, scripts):
    """Collect every distinct locator cited across all 3 v7 books, routing evidence vs history accurately."""
    evidence_backlinks = {}
    history_backlinks = {}

    def add(ref, source_page, source_anchor, label):
        if not isinstance(ref, str) or not ref.strip():
            return
        target = evidence_backlinks if is_evidence_ref(ref, intake) else history_backlinks
        links = target.setdefault(ref, [])
        entry = (source_page, source_anchor, label)
        if entry not in links:
            links.append(entry)

    # 1. Baseline declarations -> Aspect II in aspects.html
    for case, m in (baseline or {}).get("models", {}).items():
        for ax, decl in (m.get("declarations") or {}).items():
            if decl.get("source"):
                add(decl["source"], "../aspects.html", f"decl-{case}-{ax}", f"声明 {case}/{ax}")

    # 2. Verified facts -> Aspect III facts ledger in aspects.html
    for f in audit.get("facts", []):
        for r in f.get("refs", []):
            add(r, "../aspects.html", f"fact-{f['id']}", f"事实 {f['id']}")
        if f.get("value_ref"):
            add(f["value_ref"], "../aspects.html", f"fact-{f['id']}", f"事实数值 {f['id']}")

    # 3. 6-Aspect findings -> respective chapters in aspects.html
    aspects_map = audit.get("aspects") or {}
    seen_finding_refs = set()
    for aid in ASPECTS_ORDER:
        for f in aspects_map.get(aid, {}).get("findings", []):
            seen_finding_refs.add(f["id"])
            for r in f.get("refs", []):
                add(r, "../aspects.html", f"finding-{f['id']}", f"发现 {f['id']}")
            if f.get("recompute_ref"):
                add(f["recompute_ref"], "../aspects.html", f"finding-{f['id']}", f"复算 {f['id']}")
    for f in audit.get("findings", []):
        if f["id"] not in seen_finding_refs:
            for r in f.get("refs", []):
                add(r, "../aspects.html", f"finding-{f['id']}", f"发现 {f['id']}")
            if f.get("recompute_ref"):
                add(f["recompute_ref"], "../aspects.html", f"finding-{f['id']}", f"复算 {f['id']}")

    # 4. Embedded calculations -> respective aspect chapters in aspects.html
    for cid, c in audit.get("calculations", {}).items():
        for r in c.get("refs", []):
            add(r, "../aspects.html", f"calc-{cid}", f"计算 {cid}")
        for b in c.get("source_bindings", []) or []:
            if isinstance(b, dict) and b.get("ref"):
                add(b["ref"], "../aspects.html", f"calc-{cid}", f"计算数值绑定 {cid}")

    # 5. Registered independent scripts -> scripts appendix in aspects.html
    for sid, sc in (scripts or {}).items():
        for r in sc.get("refs", []):
            add(r, "../aspects.html", f"script-{sid}", f"脚本 {sid}")

    # 6. Authoritative standards -> respective aspect chapters & premise-conflicts table in aspects.html
    standards = audit.get("standards", {})
    for fam, key, default_aid in (
        ("pef", "datasets", "III_data_quality"),
        ("pef", "study", "III_data_quality"),
        ("pef", "hotspots", "I_significance"),
        ("pef", "cutoffs", "II_completeness"),
        ("pef", "cff", "IV_modelling"),
        ("epa", "flows", "III_data_quality"),
        ("epa", "processes", "II_completeness"),
        ("epa", "reviews", "III_data_quality"),
        ("ilcd", "datasets", "III_data_quality"),
        ("ecoinvent", "exchanges", "V_uncertainty"),
    ):
        for rec in standards.get(fam, {}).get(key, []):
            aid = rec.get("aspect_id") or default_aid
            for r in rec.get("refs", []):
                add(r, "../aspects.html", f"aspect-{aid}", f"{fam.upper()} {rec.get('id')}")
            for c in rec.get("premise_conflicts", []):
                for r in c.get("refs", []):
                    add(r, "../aspects.html", "std-conflicts", f"{fam.upper()} 冲突")
    for st in standards.get("normative", []):
        clauses = st.get("clauses", [])
        first_aid = clauses[0].get("aspect_id") if clauses else _NORMATIVE_DEFAULT_ASPECT.get(st["code"], "II_completeness")
        for r in st.get("authorized_text_refs", []):
            add(r, "../aspects.html", f"aspect-{first_aid}", f"{st['code']} 正文")
        for cl in clauses:
            c_aid = cl.get("aspect_id") or first_aid
            for r in cl.get("refs", []):
                add(r, "../aspects.html", f"aspect-{c_aid}", f"{st['code']} {cl['clause']}")
    for fam, cov in standards.get("coverage", {}).items():
        c_aid = _COVERAGE_DEFAULT_ASPECT.get(fam, "III_data_quality")
        for r in cov.get("refs", []):
            add(r, "../aspects.html", f"aspect-{c_aid}", f"{fam.upper()} 适用说明")

    # 7. Production-declared claims -> Core Table 3 in index.html
    for cl in audit.get("declared_claims", []):
        if cl.get("source_ref"):
            add(cl["source_ref"], "../index.html", f"claim-{cl['id']}", f"声明原文 {cl['id']}")
        for r in cl.get("evidence_refs", []):
            add(r, "../index.html", f"claim-{cl['id']}", f"声明核验 {cl['id']}")
    for q in (audit.get("claims_denominator") or {}).get("unanswered_details", []):
        if q.get("source_ref"):
            add(q["source_ref"], "../index.html", f"claim-{q['id']}", f"待核验声明 {q['id']}")

    # 8. Remediation backlog -> Core Table 2 in index.html
    for item in audit.get("remediation_backlog", []):
        anc = backlog_anchor(item["id"])
        for r in item.get("refs", []):
            add(r, "../index.html", anc, f"缺口 {item['id']}")

    # 9. Modeling decision chains -> Book 3 decisions.html
    for ch in (decisions or {}).get("chains", []):
        for r in ch.get("refs", []):
            add(r, "../decisions.html", f"chain-{ch['id']}", f"决策 {ch['id']}")
        for step in ch.get("evolution", []) or []:
            for r in step.get("refs", []) or []:
                add(r, "../decisions.html", f"chain-{ch['id']}", f"演进 {ch['id']}")
        for hi in ch.get("human_interventions", []) or []:
            for r in hi.get("refs", []) or []:
                add(r, "../decisions.html", f"chain-{ch['id']}", f"人工介入 {ch['id']}")

    return evidence_backlinks, history_backlinks


def collect_cited_doc_aliases(ev_links, intake):
    """Return sorted document aliases from intake['documents'] actually cited in the report."""
    docs = intake.get("documents", {})
    cited = set()
    for ref in ev_links:
        prefix, _, _ = ref.partition("#")
        if prefix in docs:
            cited.add(prefix)
    return sorted(cited)


def _page_shell(title, body, active):
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<link rel="stylesheet" href="../style.css">
</head>
<body>
<header class="topbar">
  <div class="brand">{escape(title)}</div>
  <nav>
    <a href="../index.html">1. 执行总览与六维画像</a>
    <a href="../aspects.html">2. 六大方面标准审查</a>
    <a href="../decisions.html">3. 决策溯源与附件</a>
    <a href="locations.html" class="{'active' if active == 'loc' else ''}">原件定位</a>
    <a href="replay.html" class="{'active' if active == 'rep' else ''}">历史回放</a>
  </nav>
</header>
<main>{body}</main>
</body>
</html>
"""


def render_locations_html(store, intake, baseline, audit, decisions, scripts):
    ev_links, _ = collect_cited_refs(intake, baseline, audit, decisions, scripts)
    docs = intake.get("documents", {})
    cited_aliases = collect_cited_doc_aliases(ev_links, intake)
    cache = {}
    cards = [
        '<div class="card"><h1>原件定位与只读摘录索引</h1>'
        f'<p class="muted">本页保存所有被引用的原始凭证定位、SHA-256 指纹与只读摘录，支持与 3 册报告双向回查。'
        f'接收总账共核准原件 {len(docs)} 份，本报告实际引用并打包 {len(cited_aliases)} 份核心原件，共 {len(ev_links)} 处精确引用定位。</p></div>'
    ]

    inv_rows = []
    for alias in cited_aliases:
        d = docs[alias]
        href = "source-" + quote(d["file"], safe="")
        inv_rows.append(
            f'<tr><td class="mono">{escape(alias)}</td>'
            f'<td><a href="{escape(href)}">{escape(d["file"])}</a></td>'
            f'<td>{escape(d.get("role", ""))}</td>'
            f'<td class="mono">{escape(d["sha256"][:16])}…</td>'
            f'<td class="num">{d.get("bytes", 0)}</td></tr>'
        )
    cards.append(
        f'<div class="card"><h2>本次报告引用并封存的原始凭证（{len(cited_aliases)} / {len(docs)} 份）</h2>'
        '<table><thead><tr><th>别名</th><th>归档文件</th><th>类别</th><th>SHA-256</th><th class="num">字节</th></tr></thead>'
        f'<tbody>{"".join(inv_rows) or "<tr><td colspan=5>本次报告未直接引用外部原件文件</td></tr>"}</tbody></table></div>'
    )

    for ref in sorted(ev_links):
        aid = loc_anchor(ref)
        prefix, _, pos = ref.partition("#")
        if prefix in docs:
            val = read_locator(store.evidence_dir, docs, ref, cache)
            excerpt = val if isinstance(val, str) else json.dumps(val, ensure_ascii=False, indent=2)
            href = "source-" + quote(docs[prefix]["file"], safe="")
            source_link = f'<a href="{escape(href)}">打开原件 ({escape(docs[prefix]["file"])})</a>'
        elif prefix in ("baseline", "native"):
            val = lookup(baseline if prefix == "baseline" else baseline.get("models", {}), "#" + pos)
            excerpt = json.dumps(val, ensure_ascii=False, indent=2)
            source_link = "来自封存基线复算 (baseline.json)"
        elif prefix == "calc":
            val = lookup(audit.get("calculations", {}), "#" + pos)
            excerpt = json.dumps(val, ensure_ascii=False, indent=2)
            source_link = "来自确定性算子复算"
        elif prefix.startswith("script:"):
            sid = prefix.split(":", 1)[1]
            val = lookup(scripts[sid]["outputs"], "#" + pos)
            excerpt = json.dumps(val, ensure_ascii=False, indent=2)
            source_link = f"来自独立验证脚本 {escape(sid)}"
        else:
            raise ValueError(f"unroutable evidence ref {ref}")

        if not str(excerpt).strip():
            excerpt = "(empty value)"
        backs = " ".join(
            f'<a class="ref-pill" href="{escape(page)}#{escape(quote(anc, safe="-_."))}">↩ {escape(lbl)}</a>'
            for page, anc, lbl in ev_links[ref]
        )
        cards.append(
            f'<div class="card" id="{aid}">'
            f'<h3 class="mono">{escape(ref)}</h3>'
            f'<p class="muted">{source_link} &nbsp;|&nbsp; 引用位置：{backs}</p>'
            f'<pre class="excerpt">{escape(str(excerpt)[:4000])}</pre>'
            f'</div>'
        )
    return _page_shell(f"{intake.get('company', '')} · 原件定位索引", "\n".join(cards), "loc")


def render_replay_html(store, intake, baseline, audit, decisions, scripts):
    _, hist_links = collect_cited_refs(intake, baseline, audit, decisions, scripts)
    hist = open_history(store, intake=intake)
    cards = [
        '<div class="card"><h1>建模历史与决策依据回放</h1>'
        f'<p class="muted">本页保存决策链引用的历史事件、前后文原话及同期历史文件片段，支持一键跳回对应决策卡片。引用历史位置 {len(hist_links)} 处。</p></div>'
    ]
    if hist is None or not hist_links:
        cards.append('<div class="card"><p class="muted">本版未包含历史事件包或决策链仅引用原始凭证文件（详见原件定位页）。</p></div>')
    else:
        for ref in sorted(hist_links):
            aid = ev_anchor(ref)
            backs = " ".join(
                f'<a class="ref-pill" href="{escape(page)}#{escape(quote(anc, safe="-_."))}">↩ {escape(lbl)}</a>'
                for page, anc, lbl in hist_links[ref]
            )
            around = hist.around(ref, radius=2)
            body_json = json.dumps(around, ensure_ascii=False, indent=2)
            cards.append(
                f'<div class="card" id="{aid}">'
                f'<h3 class="mono">{escape(ref)}</h3>'
                f'<p class="muted">引用位置：{backs}</p>'
                f'<pre class="excerpt">{escape(body_json[:5000])}</pre>'
                f'</div>'
            )
    return _page_shell(f"{intake.get('company', '')} · 历史回放", "\n".join(cards), "rep")
