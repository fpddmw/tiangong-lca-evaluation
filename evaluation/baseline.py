"""Deterministic one-shot baseline audit for any v7 study (release or local directory).

Re-solves all native matrices independently (Mx=f, g=Bx, h=Cg) for both single-axis (e.g. GWP100)
and multi-axis (e.g. EF 3.1 25-axis) models, verifies all physical byte digests BEFORE numerical
error handling (so tampering always aborts loudly), reconciles declared values & cutoff port
adjustments, inventories TIDAS processes and structural references, and computes disjoint product
delivery denominators.
"""

import json
import math
from collections import defaultdict
from pathlib import Path

from .analysis.measure import close_enough, contribution
from .frozen import Snapshot, checked, require, sha
from .inputs import Mapped, read_process
from .locators import read_json, read_locator, safe_resolve
from .native import native, number
from .units import ALLOWED_ERRORS
from .versions import EVALUATOR_VERSION

# Standard EU JRC EF 3.1 ILCD LCIA method UUID -> human-readable category name.
# Used as a deterministic label fallback when prepared.json / calc_lcia.json only carries raw method UUIDs.
EF31_CATEGORY_NAMES = {
    "6209b35f-9447-40b5-b68c-a1099e3674a0": "Climate change (total)",
    "7fce5b3a-66b8-4ce1-91e8-a925aee1f186": "Climate change - fossil",
    "706261af-a357-4cc0-a50a-f3033fcbd556": "Climate change - biogenic",
    "14af9ca7-aa1d-4832-b1d9-ab05a06dcb12": "Climate change - land use and land use change",
    "b5c629d6-def3-11e6-bf01-fe55135034f3": "Ozone depletion",
    "b5c632be-def3-11e6-bf01-fe55135034f3": "Ionising radiation, human health",
    "b5c610fe-def3-11e6-bf01-fe55135034f3": "Photochemical ozone formation, human health",
    "b5c602c6-def3-11e6-bf01-fe55135034f3": "Particulate matter",
    "7cfdcfcf-b222-4b26-888a-a55f9fbf7ac8": "Human toxicity, non-cancer",
    "9d1d43a2-e1aa-4c16-acd4-3dd8a6a2fb85": "Human toxicity, non-cancer - inorganics",
    "8c3141e9-1f15-43b5-bff2-182e49893a46": "Human toxicity, non-cancer - organics",
    "2299222a-bbd8-474f-9d4f-4dd1f18aea7c": "Human toxicity, cancer",
    "01500b74-7ffb-463e-9bd4-72f17c2263ff": "Human toxicity, cancer - inorganics",
    "503699e0-eca9-4089-8bf8-e0f49c93e578": "Human toxicity, cancer - organics",
    "b5c611c6-def3-11e6-bf01-fe55135034f3": "Acidification",
    "b53ec18f-7377-4ad3-86eb-cc3f4f276b2b": "Eutrophication, freshwater",
    "b5c619fa-def3-11e6-bf01-fe55135034f3": "Eutrophication, marine",
    "b5c614d2-def3-11e6-bf01-fe55135034f3": "Eutrophication, terrestrial",
    "05316e7a-b254-4bea-9cf0-6bf33eb5c630": "Ecotoxicity, freshwater",
    "dacd48b5-4da5-49aa-aff4-cd5f5495c037": "Ecotoxicity, freshwater - inorganics",
    "fd530f00-9325-424a-92ef-aaac67922fd9": "Ecotoxicity, freshwater - organics",
    "b2ad6890-c78d-11e6-9d9d-cec0c932ce01": "Land use",
    "b2ad66ce-c78d-11e6-9d9d-cec0c932ce01": "Water use (AWARE)",
    "b2ad6110-c78d-11e6-9d9d-cec0c932ce01": "Resource use, fossils",
    "b2ad6494-c78d-11e6-9d9d-cec0c932ce01": "Resource use, minerals and metals",
}


def resolve_axis_name(axis_id, fallback=None):
    """Resolve an LCIA axis UUID or code to a human-readable category name."""
    if isinstance(fallback, str) and fallback.strip() and fallback.strip().lower() != str(axis_id).lower():
        return fallback.strip()
    low = str(axis_id).lower()
    if low in EF31_CATEGORY_NAMES:
        return EF31_CATEGORY_NAMES[low]
    return str(fallback or axis_id)


def _canonical_json_sha256(obj):
    """Key-order-independent and whitespace-independent SHA-256 of finite JSON."""
    return sha(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))


class LocalMapped:
    """Read-only adapter matching inputs.Mapped for locally copied directory-mode models."""

    def __init__(self, case_dir, prefix, digests):
        self.case_dir = Path(case_dir)
        self.prefix = prefix
        self.files = {
            f"{prefix}/output/prepared.json": digests["prepared.json"],
            f"{prefix}/output/result.json": digests["result.json"],
            f"{prefix}/calc_lcia.json": digests["calc_lcia.json"],
        }
        self._map = {
            f"{prefix}/output/prepared.json": "prepared.json",
            f"{prefix}/output/result.json": "result.json",
            f"{prefix}/calc_lcia.json": "calc_lcia.json",
        }
        self._blobs = {}

    def verify_all(self):
        """Verify symlink safety and SHA-256 of ALL 3 model inputs before any computation."""
        for key, fname in self._map.items():
            path = safe_resolve(self.case_dir, fname)
            self._blobs[key] = checked(path, self.files[key])

    def get(self, name):
        require(name in self._map, f"not in local model packet: {name}")
        raw = self._blobs[name] if name in self._blobs else checked(safe_resolve(self.case_dir, self._map[name]), self.files[name])
        obj = json.loads(raw)
        if name.endswith("/calc_lcia.json") and isinstance(obj, list):
            return {"items": obj, "count": len(obj)}
        return obj


def _verify_model_integrity(mode, store, snaps, item):
    """Verify physical byte integrity & symlink safety OUTSIDE numerical try/except (P0-4)."""
    case = item["case"]
    prefix = item["directory"]
    if mode == "release":
        snap = snaps[item["label"]]
        view = Mapped(snap, prefix, item.get("layout", "native"))
        require(view.archive == item["input_digests"], f"release model digests changed for {case}")
        for h in view.files.values():
            checked(snap.base / "_files" / h, h)
        return view
    view = LocalMapped(store.models_dir / case, prefix, item["input_digests"])
    view.verify_all()
    return view


def _reconcile_declarations(store, intake, item, panels, cutoff_ports):
    decls = item.get("declarations") or {}
    if not decls:
        return {}
    protocol = intake.get("protocol", {})
    docs = intake["documents"]
    known_cutoffs = set(cutoff_ports or [])
    cache = {}
    out = {}
    for axis_id, decl in decls.items():
        if axis_id not in panels:
            out[axis_id] = dict(status="missing_axis", matched=False, source=decl["source"])
            continue
        panel = panels[axis_id]
        unit = panel["unit"]
        version = panel["version"]
        unit_ok = ("unit" not in decl or decl["unit"] == unit) and ("version" not in decl or decl["version"] == version)
        declared_val = number(read_locator(store.evidence_dir, docs, decl["source"], cache))
        recomputed = panel["net"]
        term_vals = [number(read_locator(store.evidence_dir, docs, t, cache)) for t in decl.get("terms", [])]
        terms_total = math.fsum(term_vals)
        reconstructed = math.fsum([recomputed, *term_vals])
        residual = declared_val - reconstructed
        # Gross-scaled tolerance prevents false conflict on 0.0 float cancellation (e.g. 0.0 vs 1e-16)
        gross = math.fsum([abs(declared_val), abs(recomputed), *(abs(v) for v in term_vals)])
        rel = protocol.get("relative_tolerance", 1e-9)
        tol_map = protocol.get("absolute_tolerance", {})
        abs_tol = tol_map.get(unit, 0.0) if isinstance(tol_map, dict) else tol_map
        arith_matched = (
            abs(residual) <= abs_tol + rel * gross
            if gross > 0
            else close_enough(declared_val, reconstructed, unit, protocol)
        )
        ports = [p for p in decl.get("ports", []) if p is not None]
        unknown_ports = sorted(set(ports) - known_cutoffs)
        unmapped_ports = sorted(known_cutoffs - set(ports)) if ports else []
        matched = bool(unit_ok and arith_matched and not unknown_ports)
        out[axis_id] = dict(
            declared=declared_val,
            recomputed=recomputed,
            adjustments=terms_total,
            reconstructed=reconstructed,
            difference=declared_val - recomputed,
            residual=residual,
            unit=unit,
            unit_version_matched=unit_ok,
            unknown_ports=unknown_ports,
            unmapped_cutoff_ports=unmapped_ports,
            matched=matched,
            source=decl["source"],
        )
    for axis_id in panels:
        if axis_id not in out:
            out[axis_id] = dict(status="undeclared_axis", matched=False)
    return out


def _audit_tidas_processes(store, intake):
    processes = []
    process_failures = []
    registry = defaultdict(lambda: defaultdict(list))

    for alias in intake.get("tidas_processes", []):
        doc = intake["documents"][alias]
        path = safe_resolve(store.evidence_dir, doc["file"])
        try:
            data = read_json(path)
            proc = read_process(data)
            proc["canonical_sha256"] = _canonical_json_sha256(data)
            proc["exchanges_sha256"] = _canonical_json_sha256(proc["rows"])
        except ALLOWED_ERRORS as exc:
            process_failures.append(dict(source=alias, file=doc["file"], reason=f"{type(exc).__name__}: {exc}"))
            continue
        proc["source"] = alias
        proc["sha256"] = doc["sha256"]
        processes.append(proc)
        registry["process"][proc["id"]].append(
            dict(
                source=alias,
                raw_sha256=doc["sha256"],
                canonical_sha256=proc["canonical_sha256"],
                exchanges_sha256=proc["exchanges_sha256"],
            )
        )

    return processes, process_failures, registry


def run_baseline(store):
    """Execute all deterministic baseline computations and persist baseline.json."""
    intake = store.load_intake()
    store.verify_evidence_integrity()
    mode = intake["source_mode"]

    models_out = {}
    model_failures = {}
    snaps = {}
    if mode == "release":
        cfg_stub = dict(project=intake["project_root"], lock=intake["lock"])
        snaps = {lbl: Snapshot(cfg_stub, lbl) for lbl in intake["lock"]}

    for item in intake.get("models", []):
        case = item["case"]
        prefix = item["directory"]
        # P0-4: Physical byte integrity MUST be verified BEFORE numerical try/except!
        view = _verify_model_integrity(mode, store, snaps, item)
        try:
            scores, units, detail = native(view, prefix, item["record"], item["methods"])
            lcia_names = {}
            prep_doc = view.get(prefix + "/output/prepared.json")
            for ax in (prep_doc.get("numeric", {}).get("methodAxes", []) if isinstance(prep_doc, dict) else []):
                if isinstance(ax, dict) and ax.get("id"):
                    nm = ax.get("name") or ax.get("shortDescription")
                    if isinstance(nm, str) and nm.strip():
                        lcia_names[ax["id"]] = nm.strip()
            lcia_doc = view.get(prefix + "/calc_lcia.json")
            for row in (lcia_doc.get("items", []) if isinstance(lcia_doc, dict) else []):
                if isinstance(row, dict) and row.get("id"):
                    nm = row.get("name") or row.get("shortDescription")
                    if isinstance(nm, str) and nm.strip():
                        lcia_names[row["id"]] = nm.strip()
            panels = {}
            influences = detail["graph"].get("influences", {})
            zero_cf_axes = []
            for axis_id, total in scores.items():
                inf = influences.get(axis_id, {})
                cf_nonzero = int(inf.get("cf_nonzero", 0))
                active_cf = int(inf.get("active_cf", 0))
                term_pos = float(inf.get("term_positive", 0.0))
                term_neg = float(inf.get("term_negative_magnitude", 0.0))
                contrib = contribution(
                    dict(
                        total=total,
                        unit=units[axis_id][1],
                        values={k: v[axis_id] for k, v in detail["direct"].items()},
                    )
                )
                if cf_nonzero == 0:
                    zero_reason = "no_factor"
                    zero_cf_axes.append(axis_id)
                elif term_pos == 0.0 and term_neg == 0.0:
                    zero_reason = "no_active_inventory"
                elif (
                    term_pos > 0.0
                    and term_neg > 0.0
                    and abs(contrib["net"]) <= 1e-9 * (term_pos + term_neg)
                ):
                    zero_reason = "cancellation"
                else:
                    zero_reason = None
                panels[axis_id] = dict(
                    name=resolve_axis_name(axis_id, lcia_names.get(axis_id) or item["methods"].get(axis_id)),
                    version=units[axis_id][0],
                    cf_nonzero=cf_nonzero,
                    active_cf=active_cf,
                    zero_reason=zero_reason,
                    **contrib,
                )
            decl_check = _reconcile_declarations(store, intake, item, panels, detail["graph"]["cutoff_ports"])
            models_out[case] = dict(
                case=case,
                product=item["product"],
                stage=item.get("stage", "cradle-to-grave"),
                scenario=item.get("scenario", "baseline"),
                status="verified",
                unit=detail["unit"],
                demand=detail["demand"],
                axes=list(panels.keys()),
                axis_count=len(panels),
                residuals=detail["residuals"],
                panels=panels,
                declarations=decl_check,
                declaration_conflicts=[k for k, v in decl_check.items() if not v.get("matched", False)],
                graph_summary=dict(
                    processes=len(detail["graph"]["columns"]),
                    ports=len(detail["graph"]["ports"]),
                    cutoffs=len(detail["graph"]["cutoff_ports"]),
                    root_cutoffs=len(detail["root_cutoffs"]),
                    unreachable=detail["graph"]["unreachable"],
                    link_conflicts=detail["graph"]["link_review"],
                    axes_without_cf=detail["graph"]["axes_without_cf"],
                    zero_cf_axes=zero_cf_axes,
                    cycles=detail["graph"]["stability"].get("cycles", []),
                    spectral_radius=detail["graph"]["stability"].get("absolute_radius"),
                ),
                detail=detail,
            )
        except ALLOWED_ERRORS as exc:
            model_failures[case] = dict(
                case=case,
                product=item["product"],
                status="failed",
                reason=f"{type(exc).__name__}: {exc}",
            )

    processes, process_failures, registry = _audit_tidas_processes(store, intake)
    want_proc_refs = []
    for case, m in models_out.items():
        for col in m["detail"]["graph"]["columns"]:
            want_proc_refs.append((case, col["process"]))

    # Structural reference checks (distinguish true semantic/exchange conflicts from formatting-only duplicates!)
    id_conflicts = []
    formatting_duplicates = []
    for pid, entries in sorted(registry["process"].items()):
        raw_hashes = {e["raw_sha256"] for e in entries}
        if len(raw_hashes) <= 1:
            continue
        canon_hashes = {e["canonical_sha256"] for e in entries}
        sources = sorted(e["source"] for e in entries)
        if len(canon_hashes) == 1:
            formatting_duplicates.append(
                dict(kind="process", id=pid, reason="formatting_only_duplicate", sources=sources)
            )
        else:
            ex_hashes = {e["exchanges_sha256"] for e in entries}
            change_scope = "exchanges_changed" if len(ex_hashes) > 1 else "metadata_changed"
            id_conflicts.append(
                dict(
                    kind="process",
                    id=pid,
                    reason="same_id_different_content",
                    change_scope=change_scope,
                    sources=sources,
                )
            )
    known_procs = set(registry["process"])
    if known_procs:
        seen_wv = set()
        for case, pid in want_proc_refs:
            if pid not in known_procs and (case, pid) not in seen_wv:
                uuid = pid.split("@")[0]
                if any(k.split("@")[0] == uuid for k in known_procs):
                    seen_wv.add((case, pid))
                    id_conflicts.append(dict(kind="process", id=pid, case=case, reason="wrong_version"))

    # Disjoint product delivery denominator partitioning
    expected_products = [p["id"] for p in intake["products"]]
    ok_prods = {m["product"] for m in models_out.values()}
    fail_prods = {m["product"] for m in model_failures.values()}
    verified_only = [p for p in expected_products if p in ok_prods and p not in fail_prods]
    partial_failed = [p for p in expected_products if p in ok_prods and p in fail_prods]
    failed_only = [p for p in expected_products if p not in ok_prods and p in fail_prods]
    undelivered_products = [p for p in expected_products if p not in ok_prods and p not in fail_prods]

    # Document metadata summary (byte-safe line count supports GBK/GB18030 factory CSVs)
    doc_summary = {}
    for alias, doc in intake["documents"].items():
        path = safe_resolve(store.evidence_dir, doc["file"])
        ext = path.suffix.lower()
        meta = dict(
            alias=alias,
            file=doc["file"],
            role=doc["role"],
            sha256=doc["sha256"],
            bytes=doc["bytes"],
            tidas_process=doc.get("tidas_process", False),
        )
        if ext in (".txt", ".md", ".csv", ".json"):
            meta["lines"] = len(path.read_bytes().splitlines())
        doc_summary[alias] = meta

    baseline = dict(
        schema="lca-baseline/7",
        evaluator_version=EVALUATOR_VERSION,
        study_id=intake["id"],
        release_sha256=intake["release_sha256"],
        boundary=intake.get("boundary", ""),
        indicators=list(intake.get("indicators", [])),
        products=dict(
            expected=expected_products,
            delivered=sorted(ok_prods),
            verified_only=verified_only,
            partial_failed=partial_failed,
            failed=failed_only,
            undelivered=undelivered_products,
        ),
        models=models_out,
        model_failures=model_failures,
        excluded_models=intake.get("excluded_models", []),
        processes=[
            dict(
                id=p["id"],
                name=p["name"],
                year=p["year"],
                geography=p["geography"],
                source=p["source"],
                exchanges=len(p["rows"]),
            )
            for p in processes
        ],
        process_failures=process_failures,
        # Keyed by source alias so duplicate process IDs with different content never overwrite each other
        process_exchanges={p["source"]: dict(process_id=p["id"], rows=p["rows"]) for p in processes},
        reference_conflicts=id_conflicts,
        formatting_duplicates=formatting_duplicates,
        documents=doc_summary,
        deferred_count=len(intake.get("deferred", [])),
        summary=dict(
            expected_products=len(expected_products),
            verified_models=len(models_out),
            failed_models=len(model_failures),
            excluded_models=len(intake.get("excluded_models", [])),
            undelivered_products=len(undelivered_products),
            tidas_processes=len(processes),
            process_failures=len(process_failures),
            documents=len(doc_summary),
            deferred=len(intake.get("deferred", [])),
            declaration_conflicts=sum(len(m["declaration_conflicts"]) for m in models_out.values()),
            reference_conflicts=len(id_conflicts),
            formatting_duplicates=len(formatting_duplicates),
        ),
    )
    store.save_baseline(baseline)
    return baseline
