"""v7 Report edition builder: renders 3 HTML books, 3 Markdown books, 6 standardized flat CSVs
(+ detail CSVs), standalone remediation_backlog.json, evidence/locations & replay, seals
manifest.json atomically with 0600 permissions, and runs independent verification (Hard Invariant 3).
"""

import csv
import io
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from ..audit_check import check_evaluation
from ..decisions import check_decisions
from ..frozen import require, sha
from ..inputs import digest
from ..locators import encode, safe_resolve
from ..versions import EVALUATOR_VERSION
from .html import render_aspects_html, render_decisions_html, render_index_html
from .locations import (
    collect_cited_doc_aliases,
    collect_cited_refs,
    render_locations_html,
    render_replay_html,
)
from .markdown import render_aspects_md, render_decisions_md, render_report_md
from .tables import build_all_csv_tables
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


def _slim_baseline_for_record(baseline, *, baseline_sha256=""):
    """Strip giant sparse matrix/graph arrays (`detail`, `process_exchanges`, duplicate `documents`)
    from evidence/record.json while preserving 100% of panels, residuals, declarations, summaries,
    graph_summary, processes metadata, and conflicts needed for independent report verification."""
    slim_models = {}
    for case, m in baseline.get("models", {}).items():
        slim_panels = {
            ax: {
                k: p[k]
                for k in (
                    "name",
                    "version",
                    "unit",
                    "net",
                    "positive",
                    "negative_magnitude",
                    "cancellation",
                    "cf_nonzero",
                    "active_cf",
                    "zero_reason",
                )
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
        schema=baseline.get("schema", "lca-baseline/7"),
        evaluator_version=baseline.get("evaluator_version", EVALUATOR_VERSION),
        study_id=baseline.get("study_id"),
        release_sha256=baseline.get("release_sha256"),
        baseline_sha256=baseline_sha256,
        boundary=baseline.get("boundary", ""),
        indicators=list(baseline.get("indicators", [])),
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
    """Build a sealed v7 offline 3-book report edition atomically and verify it independently before returning."""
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
        schema="lca-report-record/7",
        evaluator_version=EVALUATOR_VERSION,
        intake=slim_intake,
        baseline=slim_baseline,
        audit=audit,
        decisions=dec_checked,
        scripts=scripts,
        remediation_backlog=audit["remediation_backlog"],
    )
    edition_hash = digest(record_core)[:12]
    edition_id = f"{audit['status']}-{edition_hash}"
    ev_links, _ = collect_cited_refs(intake, baseline, audit, dec_checked, scripts)
    cited_aliases = collect_cited_doc_aliases(ev_links, intake)
    meta = dict(
        edition=edition_id,
        status=audit["status"],
        evaluator_version=EVALUATOR_VERSION,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        packaged_documents=len(cited_aliases),
        total_approved_documents=len(intake.get("documents", {})),
    )
    bundle = dict(**record_core, meta=meta)

    remediation_backlog_doc = dict(
        schema="lca-remediation-backlog/1",
        study_id=intake["id"],
        company=intake.get("company", ""),
        production_version=intake.get("version", ""),
        evaluator_version=EVALUATOR_VERSION,
        items=audit["remediation_backlog"],
    )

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

    tables = build_all_csv_tables(bundle)
    sorted_tables = sorted(tables)

    with tempfile.TemporaryDirectory(prefix=".render-", dir=str(target_parent)) as stage_tmp:
        os.chmod(stage_tmp, 0o700)
        stage = Path(stage_tmp) / "edition"
        stage.mkdir(mode=0o700)

        # 1. Sealed slim record + standalone remediation_backlog.json + flat copies of CITED source documents
        _write_file_strict(stage / "evidence" / "record.json", encode(bundle))
        _write_file_strict(stage / "remediation_backlog.json", encode(remediation_backlog_doc))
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

        # 2. Style + 3 HTML books + evidence/replay pages
        _write_file_strict(stage / "style.css", STYLE_PATH.read_bytes())
        _write_file_strict(stage / "index.html", render_index_html(bundle, table_names=sorted_tables))
        _write_file_strict(stage / "aspects.html", render_aspects_html(bundle))
        _write_file_strict(stage / "decisions.html", render_decisions_html(bundle, table_names=sorted_tables))
        _write_file_strict(stage / "evidence" / "locations.html", render_locations_html(store, intake, baseline, audit, dec_checked, scripts))
        _write_file_strict(stage / "evidence" / "replay.html", render_replay_html(store, intake, baseline, audit, dec_checked, scripts))

        # 3. 3 Markdown books
        _write_file_strict(stage / "report.md", render_report_md(bundle, table_names=sorted_tables))
        _write_file_strict(stage / "aspects.md", render_aspects_md(bundle))
        _write_file_strict(stage / "decisions.md", render_decisions_md(bundle, table_names=sorted_tables))

        # 4. 6 Standardized flat CSV tables + optional detail CSVs
        for fname, (headers, rows) in tables.items():
            _write_file_strict(stage / "tables" / fname, _csv_bytes(headers, rows))

        # 5. Seal manifest.json
        outputs = {
            p.relative_to(stage).as_posix(): sha(p.read_bytes())
            for p in sorted(stage.rglob("*"))
            if p.is_file()
        }
        manifest = dict(
            schema="lca-report-manifest/7",
            evaluator_version=EVALUATOR_VERSION,
            edition=edition_id,
            status=audit["status"],
            record_sha256=outputs["evidence/record.json"],
            remediation_backlog_sha256=outputs["remediation_backlog.json"],
            outputs=outputs,
        )
        _write_file_strict(stage / "manifest.json", encode(manifest))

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
        schema="lca-report/7",
        evaluator_version=EVALUATOR_VERSION,
        edition=edition_id,
        status=audit["status"],
        directory=str(target_dir),
        index_html=str(target_dir / "index.html"),
        aspects_html=str(target_dir / "aspects.html"),
        decisions_html=str(target_dir / "decisions.html"),
        report_md=str(target_dir / "report.md"),
        aspects_md=str(target_dir / "aspects.md"),
        decisions_md=str(target_dir / "decisions.md"),
        remediation_backlog_json=str(target_dir / "remediation_backlog.json"),
        verified=True,
        tables=sorted_tables,
    )
