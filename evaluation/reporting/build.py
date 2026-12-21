"""Report edition builder: renders 4 HTML books, 4 Markdown books, CSV tables, evidence/replay,
seals manifest.json atomically with 0600 permissions, and runs independent verification (Hard Invariant 3).
"""

import csv
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import tempfile

from ..audit_check import check_evaluation
from ..baseline import resolve_axis_name
from ..decisions import check_decisions
from ..frozen import require, sha
from ..inputs import digest
from ..locators import safe_resolve, write_json
from .html import render_decisions_html, render_index_html, render_standards_html, render_technical_html
from .locations import collect_cited_doc_aliases, collect_cited_refs, render_locations_html, render_replay_html
from .markdown import format_epa_conditional, render_decisions_md, render_report_md, render_standards_md, render_technical_md
from .verify import verify_report

STYLE_PATH = Path(__file__).resolve().parent / "style.css"


def _csv_bytes(headers, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if x is None else str(x) for x in row])
    return buf.getvalue().encode("utf-8-sig")


def _write_file_strict(path, raw):
    """Write file atomically with O_EXCL|O_NOFOLLOW and 0600 mode (no CWE-276 permission race)."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(raw if isinstance(raw, bytes) else raw.encode("utf-8"))


def _build_tables(bundle):
    base = bundle["baseline"]
    audit = bundle["audit"]
    st = audit["standards"]
    dec = bundle.get("decisions")

    tables = {}

    # 1. use-matrix.csv (always)
    tables["use-matrix.csv"] = (
        ["id", "question_id", "use", "products", "original_question", "level", "summary", "conditions", "limitations", "counterexample", "scoped_alternative_level", "blockers_count"],
        [
            [
                v["id"],
                v.get("question_id") or "",
                v["use"],
                ",".join(v["products"]),
                v["original_question"],
                v["level"],
                v["summary"],
                v.get("conditions", ""),
                v.get("limitations", ""),
                v.get("counterexample", ""),
                (v.get("scoped_alternative") or {}).get("level", ""),
                len(v.get("blockers", [])),
            ]
            for v in audit["verdicts"]
        ],
    )

    # 2. recomputation.csv (always — full matrix recomputation across every model × axis!)
    recomp_rows = []
    for case, m in sorted(base.get("models", {}).items()):
        max_res = max((v["scaled"] for v in m["residuals"].values()), default=0.0)
        for ax, p in sorted(m["panels"].items()):
            ax_name = resolve_axis_name(ax, p.get("name"))
            recomp_rows.append(
                [case, m["product"], m["stage"], ax, ax_name, p["version"], p["unit"], p["net"], p["positive"], p["negative_magnitude"], p.get("cancellation"), max_res]
            )
    tables["recomputation.csv"] = (
        ["case", "product", "stage", "axis", "axis_name", "method_version", "unit", "net", "positive", "negative_magnitude", "cancellation", "max_scaled_residual"],
        recomp_rows,
    )

    # 3. lifecycle-audit.csv (always)
    tables["lifecycle-audit.csv"] = (
        ["id", "stage", "products", "status", "severity", "summary", "refs"],
        [
            [
                f["id"],
                f.get("stage", "cross_stage"),
                ",".join(f.get("products") or ([f["product"]] if f.get("product") else [])),
                f.get("status", ""),
                f.get("severity", ""),
                f.get("summary", ""),
                ";".join(f.get("refs", [])),
            ]
            for f in audit.get("lifecycle_audit", [])
        ],
    )

    # 4. standards-summary.csv (always)
    ss = st["summary"]
    cov = st.get("coverage", {})
    tables["standards-summary.csv"] = (
        ["family", "coverage_status", "primary_count", "secondary_count", "premise_conflicts", "normative_conflicts"],
        [
            ["PEF", cov.get("pef", {}).get("status", "evaluated"), ss["pef"]["study"], ss["pef"]["datasets"], ss["pef"]["premise_conflicts"], 0],
            ["EPA", cov.get("epa", {}).get("status", "evaluated"), ss["epa"]["processes"], ss["epa"]["flows"], ss["epa"]["premise_conflicts"], 0],
            ["ILCD", cov.get("ilcd", {}).get("status", "evaluated"), ss["ilcd"]["datasets"], 0, ss["ilcd"]["premise_conflicts"], 0],
            ["ecoinvent", cov.get("ecoinvent", {}).get("status", "evaluated"), 0, ss["ecoinvent"]["exchanges"], ss["ecoinvent"]["premise_conflicts"], 0],
            ["normative", cov.get("normative", {}).get("status", "evaluated"), ss["normative"]["standards"], ss["normative"]["clauses"], 0, ss["normative"]["conflicts"]],
        ],
    )

    # Conditional standard tables (independently verified against evidence/record.json!)
    if st["pef"]["study"]:
        tables["pef-study.csv"] = (
            ["id", "product", "dqr", "band", "band_label", "unconditional_eligible", "scope_caveats", "premise_conflicts", "conditional_dqr"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r["result"].get("dqr"),
                    r["result"].get("band"),
                    r["result"].get("band_label", ""),
                    str(r["unconditional_eligible"]).lower(),
                    len(r["scope_caveats"]),
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("dqr"),
                ]
                for r in st["pef"]["study"]
            ],
        )
    if st["pef"]["datasets"]:
        tables["pef-datasets.csv"] = (
            ["id", "product", "path", "route", "dqr", "band", "band_label", "premise_status", "premise_conflicts", "conditional_dqr"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("path", ""),
                    r["result"].get("route", ""),
                    r["result"].get("dqr"),
                    r["result"].get("band"),
                    r["result"].get("band_label", ""),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("dqr"),
                ]
                for r in st["pef"]["datasets"]
            ],
        )
    if st["epa"]["flows"]:
        tables["epa-flows.csv"] = (
            ["id", "product", "target", "card_source", "reliability", "temporal", "geographic", "technological", "collection", "premise_status", "premise_conflicts", "conditional_reliability", "conditional_changes"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("target") or "",
                    r["card_input"].get("source", ""),
                    r["result"].get("reliability"),
                    r["result"].get("temporal"),
                    r["result"].get("geographic"),
                    r["result"].get("technological"),
                    r["result"].get("collection"),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("reliability"),
                    format_epa_conditional(r) if r.get("conditional_result") else "",
                ]
                for r in st["epa"]["flows"]
            ],
        )
    if st["epa"]["processes"]:
        tables["epa-processes.csv"] = (
            ["id", "product", "target", "score", "dqi", "state", "premise_status", "premise_conflicts"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("target") or "",
                    r["result"].get("score"),
                    r["result"].get("dqi"),
                    r["result"].get("state"),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                ]
                for r in st["epa"]["processes"]
            ],
        )
    if st["epa"]["reviews"]:
        tables["epa-reviews.csv"] = (
            ["id", "product", "target", "dqi", "types", "independent_types", "premise_status", "premise_conflicts"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("target") or "",
                    r["result"].get("dqi"),
                    ";".join(r["result"].get("types", [])),
                    ";".join(r["result"].get("independent", [])),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                ]
                for r in st["epa"]["reviews"]
            ],
        )
    if st["ilcd"]["datasets"]:
        tables["ilcd-datasets.csv"] = (
            ["id", "product", "dqr", "weakest", "applicable", "band", "premise_status", "premise_conflicts", "conditional_dqr"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r["result"].get("dqr"),
                    r["result"].get("weakest"),
                    r["result"].get("applicable"),
                    r["result"].get("band"),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    (r.get("conditional_result") or {}).get("result", {}).get("dqr"),
                ]
                for r in st["ilcd"]["datasets"]
            ],
        )
    if st["ecoinvent"]["exchanges"]:
        tables["ecoinvent-exchanges.csv"] = (
            ["id", "product", "database_version", "additional_variance", "log_variance", "propagated", "premise_status", "premise_conflicts", "conditional_additional_variance"],
            [
                [
                    r["id"],
                    r.get("product") or "",
                    r.get("database_version", ""),
                    r["result"]["pedigree"].get("additional_variance"),
                    (r["result"].get("lognormal") or {}).get("log_variance"),
                    str(r["propagated"]).lower(),
                    r["premise_status"],
                    len(r["premise_conflicts"]),
                    ((r.get("conditional_result") or {}).get("result") or {}).get("pedigree", {}).get("additional_variance"),
                ]
                for r in st["ecoinvent"]["exchanges"]
            ],
        )
    if st["normative"]:
        norm_rows = [
            [s["code"], s["edition"], s["depth"], str(s["applicable"]).lower(), cl["clause"], cl["state"], cl["basis"]]
            for s in st["normative"]
            for cl in s["clauses"]
        ]
        if norm_rows:
            tables["normative-clauses.csv"] = (
                ["code", "edition", "depth", "applicable", "clause", "state", "basis"],
                norm_rows,
            )
    if dec and dec.get("chains"):
        tables["decisions.csv"] = (
            ["id", "topic", "products", "implementation_status", "execution_verified", "target", "before_value", "after_value", "unit", "refs_count"],
            [
                [
                    c["id"],
                    c["topic"],
                    ",".join(c["products"]),
                    c["implementation"]["status"],
                    "" if c["implementation"].get("execution_verified") is None else str(c["implementation"]["execution_verified"]).lower(),
                    c["implementation"].get("target", ""),
                    c["implementation"].get("before_value"),
                    c["implementation"].get("after_value"),
                    c["implementation"].get("unit", ""),
                    len(c["refs"]),
                ]
                for c in dec["chains"]
            ],
        )
        hi_csv_rows = [
            [
                c["id"],
                hi.get("version", ""),
                hi.get("at", ""),
                hi.get("actor", ""),
                hi.get("intervention", ""),
                hi.get("response", ""),
                hi.get("landed", ""),
                "" if hi.get("execution_verified") is None else str(hi["execution_verified"]).lower(),
                ";".join(hi.get("refs", [])),
            ]
            for c in dec["chains"]
            for hi in c.get("human_interventions", [])
        ]
        if hi_csv_rows:
            tables["human-interventions.csv"] = (
                ["chain_id", "version", "at", "actor", "intervention", "response", "landed", "execution_verified", "refs"],
                hi_csv_rows,
            )
    return tables


def _slim_baseline_for_record(baseline, *, baseline_sha256=""):
    """Strip giant sparse matrix/graph arrays (`detail`, `process_exchanges`, duplicate `documents`)
    from evidence/record.json while preserving 100% of panels, residuals, declarations, summaries,
    graph_summary, processes metadata, and conflicts needed for independent report verification."""
    slim_models = {}
    for case, m in baseline.get("models", {}).items():
        slim_panels = {
            ax: {
                k: p[k]
                for k in ("name", "version", "unit", "net", "positive", "negative_magnitude", "cancellation")
                if k in p
            }
            for ax, p in m.get("panels", {}).items()
        }
        slim_models[case] = dict(
            case=m["case"],
            product=m["product"],
            stage=m.get("stage", "cradle-to-grave"),
            scenario=m.get("scenario", "baseline"),
            status=m.get("status", "verified"),
            unit=m.get("unit"),
            demand=m.get("demand"),
            residuals=m.get("residuals", {}),
            panels=slim_panels,
            declarations=m.get("declarations", {}),
            declaration_conflicts=m.get("declaration_conflicts", []),
            graph_summary=m.get("graph_summary", {}),
        )
    return dict(
        schema=baseline.get("schema", "lca-baseline/6"),
        study_id=baseline.get("study_id"),
        release_sha256=baseline.get("release_sha256"),
        baseline_sha256=baseline_sha256,
        products=baseline.get("products", {}),
        models=slim_models,
        model_failures=baseline.get("model_failures", {}),
        excluded_models=baseline.get("excluded_models", []),
        processes=baseline.get("processes", []),
        process_failures=baseline.get("process_failures", []),
        reference_conflicts=baseline.get("reference_conflicts", []),
        formatting_duplicates=baseline.get("formatting_duplicates", []),
        deferred_count=baseline.get("deferred_count", 0),
        summary=baseline.get("summary", {}),
    )


def render_report(store, *, evaluation=None, decisions=None, out_dir=None):
    """Build a sealed offline report edition atomically and verify it independently before returning."""
    intake = store.load_intake()
    store.verify_evidence_integrity()
    baseline = store.load_baseline()
    baseline_file = store.path / "baseline.json"
    baseline_sha256 = sha(baseline_file.read_bytes()) if baseline_file.is_file() else ""
    scripts = store.load_scripts()

    ev_doc = evaluation if evaluation is not None else (store.load_evaluation() or {})
    dec_doc = decisions if decisions is not None else store.load_decisions()

    audit = check_evaluation(store, ev_doc, baseline=baseline, intake=intake, scripts=scripts)
    require(
        audit["status"] != "blocked",
        "cannot seal report while evaluation has integrity errors: "
        + "; ".join(f"[{e['code']}] {e['message']}" for e in audit["errors"]),
    )
    dec_checked = check_decisions(store, dec_doc, intake=intake, baseline=baseline, scripts=scripts) if dec_doc is not None else None
    if dec_checked is not None:
        require(
            dec_checked["status"] != "blocked",
            "cannot seal report while decisions have integrity errors: "
            + "; ".join(f"[{e['code']}] {e['message']}" for e in dec_checked["errors"]),
        )

    slim_intake = {k: ("<frozen-source>" if k == "project_root" else v) for k, v in intake.items()}
    slim_baseline = _slim_baseline_for_record(baseline, baseline_sha256=baseline_sha256)
    record_core = dict(
        schema="lca-report-record/6",
        intake=slim_intake,
        baseline=slim_baseline,
        audit=audit,
        decisions=dec_checked,
        scripts=scripts,
    )
    edition_hash = digest(record_core)[:12]
    edition_id = f"{audit['status']}-{edition_hash}"
    ev_links, _ = collect_cited_refs(intake, baseline, audit, dec_checked, scripts)
    cited_aliases = collect_cited_doc_aliases(ev_links, intake)
    meta = dict(
        edition=edition_id,
        status=audit["status"],
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        packaged_documents=len(cited_aliases),
        total_approved_documents=len(intake.get("documents", {})),
    )
    bundle = dict(**record_core, meta=meta)

    # Safety guards on output directory (forbid symlinks and overlap with study internals!)
    target_dir = Path(out_dir) if out_dir is not None else (store.reports_dir / edition_id)
    target_parent = target_dir.parent
    require(not target_parent.is_symlink() and not target_dir.is_symlink(), "symlinked report output path")
    if out_dir is not None:
        td_res = target_dir.resolve()
        sp_res = store.path.resolve()
        rep_res = store.reports_dir.resolve()
        if td_res.is_relative_to(sp_res) and not td_res.is_relative_to(rep_res):
            raise ValueError("out_dir cannot overlap study internals outside report/")
        require(not sp_res.is_relative_to(td_res), "out_dir cannot contain the study directory")
    target_parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if target_dir.exists():
        require(target_dir.is_dir(), f"report target exists and is not a directory: {target_dir}")

    tables = _build_tables(bundle)
    with tempfile.TemporaryDirectory(prefix=".render-", dir=str(target_parent)) as stage_tmp:
        os.chmod(stage_tmp, 0o700)
        stage = Path(stage_tmp) / "edition"
        stage.mkdir(mode=0o700)

        # 1. Sealed slim record + flat copies of CITED source documents only (keeps report package lean & shareable!)
        write_json(stage / "evidence" / "record.json", bundle)
        for alias in cited_aliases:
            doc = intake["documents"][alias]
            fname = doc["file"]
            require(
                isinstance(fname, str) and Path(fname).name == fname and "/" not in fname and "\\" not in fname,
                f"evidence filename must be flat for {alias}: {fname!r}",
            )
            src_path = safe_resolve(store.evidence_dir, fname)
            raw = src_path.read_bytes()
            require(sha(raw) == doc["sha256"], f"evidence digest mismatch for {alias}")
            _write_file_strict(stage / "evidence" / f"source-{fname}", raw)

        # 2. Style + 4 HTML books + evidence/replay pages
        _write_file_strict(stage / "style.css", STYLE_PATH.read_bytes())
        _write_file_strict(stage / "index.html", render_index_html(bundle, table_names=sorted(tables)))
        _write_file_strict(stage / "standards.html", render_standards_html(bundle))
        _write_file_strict(stage / "technical.html", render_technical_html(bundle))
        _write_file_strict(stage / "decisions.html", render_decisions_html(bundle))
        _write_file_strict(stage / "evidence" / "locations.html", render_locations_html(store, intake, baseline, audit, dec_checked, scripts))
        _write_file_strict(stage / "evidence" / "replay.html", render_replay_html(store, intake, baseline, audit, dec_checked, scripts))

        # 3. 4 Markdown books
        _write_file_strict(stage / "report.md", render_report_md(bundle))
        _write_file_strict(stage / "standards.md", render_standards_md(bundle))
        _write_file_strict(stage / "technical.md", render_technical_md(bundle))
        _write_file_strict(stage / "decisions.md", render_decisions_md(bundle))

        # 4. CSV tables
        for fname, (headers, rows) in tables.items():
            _write_file_strict(stage / "tables" / fname, _csv_bytes(headers, rows))

        # 5. Seal manifest.json
        outputs = {
            p.relative_to(stage).as_posix(): sha(p.read_bytes())
            for p in sorted(stage.rglob("*"))
            if p.is_file()
        }
        manifest = dict(
            schema="lca-report-manifest/6",
            edition=edition_id,
            status=audit["status"],
            record_sha256=outputs["evidence/record.json"],
            outputs=outputs,
        )
        write_json(stage / "manifest.json", manifest)

        # 6. Independent readback verification BEFORE atomic swap!
        ver = verify_report(stage)
        require(ver["ok"], "freshly rendered report failed independent verification: " + "; ".join(ver["errors"]))

        # 7. Non-destructive atomic directory swap (preserve prior edition if rename fails)
        backup = Path(stage_tmp) / "prev"
        moved_prev = False
        try:
            if target_dir.exists():
                os.rename(target_dir, backup)
                moved_prev = True
            os.rename(stage, target_dir)
        except Exception:
            if moved_prev and backup.exists() and not target_dir.exists():
                os.rename(backup, target_dir)
            raise

    return dict(
        edition=edition_id,
        status=audit["status"],
        directory=str(target_dir),
        index_html=str(target_dir / "index.html"),
        standards_html=str(target_dir / "standards.html"),
        technical_html=str(target_dir / "technical.html"),
        decisions_html=str(target_dir / "decisions.html"),
        report_md=str(target_dir / "report.md"),
        verified=True,
        tables=sorted(tables),
    )
