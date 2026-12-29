"""Layer-1 deterministic claim-conditional driver attribution & modeling reflexivity probes.

Implements the `extract_drivers(artifact, claim)` domain-plugin hook across four explicit
claim mathematical forms (`level`, `abs_delta`, `rel_delta`, `ranking`) plus purely structural
modeling/sampling reflexivity facts (unit pass-through edges, bilateral active-flow depth,
and cross-scenario UUID pairing / uncertainty drift).

Strictly zero subjective verdicts: outputs exact numerical & structural facts only.
"""

import math
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ..native import propagate, reference, solve_activities
from .io_compat import require

ALLOWED_CLAIM_KINDS = ("level", "abs_delta", "rel_delta", "ranking", "hotspot")


def _process_keys(prepared: Dict[str, Any]) -> Tuple[List[str], List[str], Dict[str, Dict[str, Any]]]:
    """Return per-column process keys (`uuid@ver`), instance IDs, and instance lookup."""
    model = prepared["model"]
    views = prepared["numeric"]["views"]
    inst_by_id = {inst["id"]: inst for inst in model["instances"]}
    col_procs: List[str] = []
    col_insts: List[str] = []
    for v in views:
        iid = v["port"]["instanceId"]
        col_insts.append(iid)
        col_procs.append(reference(inst_by_id[iid]["process"]))
    return col_procs, col_insts, inst_by_id


def _resolve_axis_index(method_axes: List[Dict[str, Any]], axis_id: Optional[str]) -> Tuple[int, str, str]:
    require(len(method_axes) > 0, "prepared.numeric.methodAxes must be non-empty")
    if axis_id is None:
        ax = method_axes[0]
        return 0, str(ax["id"]), str(ax.get("unit") or "")
    for idx, ax in enumerate(method_axes):
        if ax.get("id") == axis_id or reference(ax) == axis_id:
            return idx, str(ax["id"]), str(ax.get("unit") or "")
    raise ValueError(f"axis_id {axis_id!r} not found in prepared.numeric.methodAxes")


def solve_prepared(prepared: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically re-solve (I - A)x = y, g = B x, h = C g and adjoint multipliers."""
    num = prepared["numeric"]
    a = np.asarray(num["a"], dtype=np.float64)
    b = np.asarray(num["b"], dtype=np.float64)
    c = np.asarray(num["c"], dtype=np.float64)
    y = np.asarray(num["y"], dtype=np.float64)

    x = solve_activities(a, y)
    with np.errstate(all="ignore"):
        g = np.dot(b, x)
        h = np.dot(c, g)
        factors = np.dot(c, b)  # shape: (n_axes, n_cols)
    require(
        bool(np.all(np.isfinite(x)) and np.all(np.isfinite(g)) and np.all(np.isfinite(h))),
        "non-finite native solution in solve_prepared",
    )
    # Adjoint multipliers: total[k, i] = (C B (I - A)^-1)_{k, i}
    total = propagate(a, factors.T, transpose=True).T
    col_procs, col_insts, inst_by_id = _process_keys(prepared)
    axes = num["methodAxes"]
    return {
        "a": a,
        "b": b,
        "c": c,
        "y": y,
        "x": x,
        "g": g,
        "h": h,
        "factors": factors,
        "total": total,
        "axes": axes,
        "col_procs": col_procs,
        "col_insts": col_insts,
        "inst_by_id": inst_by_id,
    }


def _direct_by_process(solved: Dict[str, Any], axis_idx: int) -> Dict[str, float]:
    direct = solved["factors"][axis_idx] * solved["x"]
    agg: Dict[str, float] = defaultdict(float)
    for pid, val in zip(solved["col_procs"], direct):
        agg[pid] += float(val)
    return dict(agg)


def _edge_sensitivities(solved: Dict[str, Any], axis_idx: int) -> List[Dict[str, Any]]:
    """Exact local derivatives dH_k/dA_ij and log-slopes A_ij * dH_k/dA_ij for all nonzero edges."""
    a = solved["a"]
    x = solved["x"]
    total = solved["total"][axis_idx]
    col_procs = solved["col_procs"]
    rows, cols = np.nonzero(a)
    out: List[Dict[str, Any]] = []
    for i, j in zip(rows, cols):
        aij = float(a[i, j])
        deriv = float(total[i] * x[j])
        log_slope = float(aij * deriv)
        out.append(
            {
                "row": int(i),
                "col": int(j),
                "supplier_process": col_procs[int(i)],
                "consumer_process": col_procs[int(j)],
                "coefficient": aij,
                "derivative": deriv,
                "log_slope": log_slope,
            }
        )
    out.sort(key=lambda r: abs(r["log_slope"]), reverse=True)
    return out


def extract_drivers(
    prepared_a: Dict[str, Any],
    *,
    claim_kind: str,
    axis_id: Optional[str] = None,
    prepared_b: Optional[Dict[str, Any]] = None,
    top_k: int = 10,
) -> Dict[str, Any]:
    """Compute exact claim-conditional driver weights w_j(c) and flipping thresholds.

    - `level`: process direct shares & technosphere edge log-slopes for single model A.
    - `abs_delta` / `ranking`: exact decomposition of H(A) - H(B), shared-component
      cancellation accounting, and per-driver flipping thresholds delta_q_star.
    - `rel_delta`: exact first-order log-sensitivity of (H(A) - H(B)) / H(B), exposing
      both differential drivers AND shared components acting through the denominator H(B).
    """
    require(claim_kind in ALLOWED_CLAIM_KINDS, f"claim_kind must be in {ALLOWED_CLAIM_KINDS}, got {claim_kind!r}")
    sa = solve_prepared(prepared_a)
    ax_idx_a, resolved_ax, unit_a = _resolve_axis_index(sa["axes"], axis_id)
    ha = float(sa["h"][ax_idx_a])
    da = _direct_by_process(sa, ax_idx_a)

    if claim_kind in ("level", "hotspot"):
        gross = math.fsum(abs(v) for v in da.values())
        proc_rows = []
        cum_abs = 0.0
        for rank, (pid, val) in enumerate(sorted(da.items(), key=lambda kv: abs(kv[1]), reverse=True), 1):
            g_share = (abs(val) / gross) if gross > 0 else 0.0
            cum_abs += g_share
            proc_rows.append(
                {
                    "rank": rank,
                    "process": pid,
                    "direct_contribution": val,
                    "gross_share": g_share,
                    "cumulative_gross_share": min(1.0, cum_abs) if gross > 0 else 0.0,
                    "signed_net_share": (val / ha) if abs(ha) > 0 else None,
                }
            )
        edges = _edge_sensitivities(sa, ax_idx_a)
        edge_gross = math.fsum(abs(e["log_slope"]) for e in edges)
        for e in edges:
            e["relative_log_weight"] = (abs(e["log_slope"]) / edge_gross) if edge_gross > 0 else 0.0
        out: Dict[str, Any] = {
            "schema": "lca-bench-drivers/1",
            "claim_kind": claim_kind,
            "axis_id": resolved_ax,
            "unit": unit_a,
            "net_score": ha,
            "gross_magnitude": gross,
            "top_process_drivers": proc_rows[:top_k],
            "top_edge_drivers": edges[:top_k],
        }
        if claim_kind == "hotspot":
            top1 = proc_rows[0]["gross_share"] if proc_rows else 0.0
            top3 = min(1.0, math.fsum(r["gross_share"] for r in proc_rows[:3])) if proc_rows else 0.0
            out["hotspot_summary"] = {
                "nonzero_process_count": sum(1 for r in proc_rows if abs(r["direct_contribution"]) > 0),
                "top1_gross_share": top1,
                "top3_gross_coverage": top3,
            }
        return out

    require(prepared_b is not None, f"claim_kind={claim_kind!r} requires prepared_b")
    sb = solve_prepared(prepared_b)
    ax_idx_b, _, unit_b = _resolve_axis_index(sb["axes"], resolved_ax)
    hb = float(sb["h"][ax_idx_b])
    db = _direct_by_process(sb, ax_idx_b)

    # Align by base_uuid (stripping @version) so minor version bumps pair properly rather than
    # splitting into synthetic +new / -old entries; preserve full uuid@version strings for auditability.
    def _group_by_base_uuid(dmap: Dict[str, float]) -> Tuple[Dict[str, float], Dict[str, List[str]]]:
        vals: Dict[str, float] = defaultdict(float)
        refs: Dict[str, List[str]] = defaultdict(list)
        for pkey, val in sorted(dmap.items()):
            bu = pkey.split("@", 1)[0]
            vals[bu] += val
            refs[bu].append(pkey)
        return dict(vals), dict(refs)

    da_base, refs_a = _group_by_base_uuid(da)
    db_base, refs_b = _group_by_base_uuid(db)

    delta = ha - hb
    rel_delta = (delta / hb) if abs(hb) > 0 else None
    all_base_uuids = sorted(set(da_base) | set(db_base))

    rows = []
    cancelled_shared_gross = 0.0
    for bu in all_base_uuids:
        va = da_base.get(bu, 0.0)
        vb = db_base.get(bu, 0.0)
        dv = va - vb
        shared_overlap = min(abs(va), abs(vb)) if (va * vb > 0) else 0.0
        cancelled_shared_gross += shared_overlap
        # Flipping threshold: relative perturbation on this driver in A alone to make delta = 0
        flip_rel_a = (-delta / va) if abs(va) > 0 else None
        # Relative change sensitivity of r = (H_A - H_B) / H_B to a common multiplicative scale (1+eps)
        # applied identically to both va and vb: dr/deps = (va*hb - vb*ha) / hb^2
        common_rel_sens = ((va * hb - vb * ha) / (hb * hb)) if abs(hb) > 0 else None
        pa_refs = refs_a.get(bu) or []
        pb_refs = refs_b.get(bu) or []
        disp_proc = pa_refs[0] if (pa_refs and pa_refs == pb_refs) else bu
        rows.append(
            {
                "process": disp_proc,
                "base_uuid": bu,
                "processes_a": pa_refs,
                "processes_b": pb_refs,
                "value_a": va,
                "value_b": vb,
                "delta_a_minus_b": dv,
                "shared_overlap_cancelled_in_abs_delta": shared_overlap,
                "flip_rel_change_on_a_alone": flip_rel_a,
                "rel_delta_common_scale_sensitivity": common_rel_sens,
            }
        )

    abs_delta_gross = math.fsum(abs(r["delta_a_minus_b"]) for r in rows)
    rel_sens_gross = math.fsum(abs(r["rel_delta_common_scale_sensitivity"] or 0.0) for r in rows)
    for r in rows:
        r["abs_delta_weight"] = (abs(r["delta_a_minus_b"]) / abs_delta_gross) if abs_delta_gross > 0 else 0.0
        r["rel_delta_weight"] = (
            abs(r["rel_delta_common_scale_sensitivity"] or 0.0) / rel_sens_gross if rel_sens_gross > 0 else 0.0
        )

    sort_key = (
        (lambda r: abs(r["rel_delta_common_scale_sensitivity"] or 0.0))
        if claim_kind == "rel_delta"
        else (lambda r: abs(r["delta_a_minus_b"]))
    )
    rows.sort(key=sort_key, reverse=True)

    return {
        "schema": "lca-bench-drivers/1",
        "claim_kind": claim_kind,
        "match_mode": "base_uuid_exact",
        "match_caveat": (
            "Processes paired strictly by base UUID (ignoring @version); cross-product wrappers "
            "assigning distinct UUIDs to identical upstream sources or split twin-layer processes "
            "require physical-flow verification."
        ),
        "axis_id": resolved_ax,
        "unit_a": unit_a,
        "unit_b": unit_b,
        "score_a": ha,
        "score_b": hb,
        "abs_delta": delta,
        "rel_delta": rel_delta,
        "ranking_sign": ("A > B" if delta > 0 else ("A < B" if delta < 0 else "A == B")),
        "shared_overlap_cancelled_gross": cancelled_shared_gross,
        "top_drivers": rows[:top_k],
    }


def _unit_pass_through_edges(solved: Dict[str, Any], axis_idx: int) -> Dict[str, Any]:
    """Identify technosphere edges with A[i,j] == 1.0 and their uniform-CV first-order variance share."""
    edges = _edge_sensitivities(solved, axis_idx)
    total_var_proxy = math.fsum(e["log_slope"] ** 2 for e in edges)
    unit_edges = []
    unit_var_proxy = 0.0
    for e in edges:
        if math.isclose(e["coefficient"], 1.0, rel_tol=1e-9, abs_tol=1e-9):
            v = e["log_slope"] ** 2
            unit_var_proxy += v
            unit_edges.append(
                {
                    **e,
                    "uniform_cv_variance_share": (v / total_var_proxy) if total_var_proxy > 0 else 0.0,
                }
            )
    return {
        "total_nonzero_edges": len(edges),
        "unit_edge_count": len(unit_edges),
        "unit_edges_uniform_cv_variance_share": (unit_var_proxy / total_var_proxy) if total_var_proxy > 0 else 0.0,
        "unit_edges": unit_edges,
    }


_UNCERTAINTY_KEYS = ("uncertaintyDistributionType", "uncertainty", "relativeStandardDeviation95In", "rsd95")


def _extract_exchange_signatures(
    prepared: Dict[str, Any],
) -> Tuple[Dict[Tuple[str, str, str, str], List[Dict[str, Any]]], bool]:
    """Group model exchanges by (flow_ref, direction, unit, exchange_id) and detect uncertainty field presence."""
    out: Dict[Tuple[str, str, str, str], List[Dict[str, Any]]] = defaultdict(list)
    has_unc_field = False
    for inst in prepared["model"]["instances"]:
        proc_ref = reference(inst["process"])
        proc_uuid = inst["process"]["id"]
        for ex in inst.get("exchanges", []):
            if any(k in ex for k in _UNCERTAINTY_KEYS):
                has_unc_field = True
            key = (reference(ex["flow"]), str(ex.get("direction") or ""), str(ex.get("unit") or ""), str(ex.get("id")))
            out[key].append(
                {
                    "instance_id": inst["id"],
                    "process": proc_ref,
                    "process_uuid": proc_uuid,
                    "amount": ex.get("amount"),
                    "uncertainty": ex.get("uncertaintyDistributionType") or ex.get("uncertainty"),
                    "rsd95": ex.get("relativeStandardDeviation95In") or ex.get("rsd95"),
                }
            )
    return out, has_unc_field


def probe_modeling_reflexivity(
    prepared_a: Dict[str, Any],
    *,
    prepared_b: Optional[Dict[str, Any]] = None,
    axis_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute structural/numerical modeling & sampling reflexivity diagnostics (zero verdicts).

    Reports:
      1. `unit_pass_through_edges`: edges with A[i,j] == 1.0 and their uniform-CV variance share.
      2. `bilateral_inventory_depth` (if prepared_b): active elementary flow counts & depth ratio.
      3. `pairing_and_uncertainty_drift` (if prepared_b): exchanges keeping identical amount while
         changing process UUID (broken paired MC sampling) or changing uncertainty/RSD95.
         When `prepared.json` omits exchange uncertainty metadata, reports
         `uncertainty_observability="not_observable_in_prepared"` and `None` instead of `0`.
    """
    sa = solve_prepared(prepared_a)
    ax_idx_a, resolved_ax, _ = _resolve_axis_index(sa["axes"], axis_id)
    active_a = int(np.count_nonzero(np.abs(sa["g"]) > 0))
    res: Dict[str, Any] = {
        "schema": "lca-bench-reflexivity/1",
        "axis_id": resolved_ax,
        "model_a_active_elementary_flows": active_a,
        "model_a_unit_pass_through": _unit_pass_through_edges(sa, ax_idx_a),
    }

    if prepared_b is None:
        return res

    sb = solve_prepared(prepared_b)
    ax_idx_b, _, _ = _resolve_axis_index(sb["axes"], resolved_ax)
    active_b = int(np.count_nonzero(np.abs(sb["g"]) > 0))
    res["model_b_active_elementary_flows"] = active_b
    res["model_b_unit_pass_through"] = _unit_pass_through_edges(sb, ax_idx_b)
    lo, hi = min(active_a, active_b), max(active_a, active_b)
    # Also inspect active elementary flows per column for processes unique to A vs unique to B
    # (catches bilateral asymmetry even when shared upstream processes mask model-level flow counts)
    set_a = {p.split("@", 1)[0] for p in sa["col_procs"]}
    set_b = {p.split("@", 1)[0] for p in sb["col_procs"]}
    uniq_a = {
        sa["col_procs"][j]: int(np.count_nonzero(np.abs(sa["b"][:, j]) > 0))
        for j in range(len(sa["col_procs"]))
        if sa["col_procs"][j].split("@", 1)[0] not in set_b
    }
    uniq_b = {
        sb["col_procs"][j]: int(np.count_nonzero(np.abs(sb["b"][:, j]) > 0))
        for j in range(len(sb["col_procs"]))
        if sb["col_procs"][j].split("@", 1)[0] not in set_a
    }
    max_ua = max(uniq_a.values(), default=0)
    max_ub = max(uniq_b.values(), default=0)
    u_lo, u_hi = min(max_ua, max_ub), max(max_ua, max_ub)
    res["bilateral_inventory_depth"] = {
        "active_flows_a": active_a,
        "active_flows_b": active_b,
        "depth_ratio": (hi / lo) if lo > 0 else (math.inf if hi > 0 else 1.0),
        "unique_proc_max_flows_a": max_ua,
        "unique_proc_max_flows_b": max_ub,
        "unique_proc_depth_ratio": (u_hi / u_lo) if u_lo > 0 else (math.inf if u_hi > 0 else 1.0),
    }

    # Check unchanged-amount exchanges whose process UUID or uncertainty metadata shifted
    sig_a, has_unc_a = _extract_exchange_signatures(prepared_a)
    sig_b, has_unc_b = _extract_exchange_signatures(prepared_b)
    has_unc = has_unc_a or has_unc_b
    uuid_breaks: List[Dict[str, Any]] = []
    unc_drifts: List[Dict[str, Any]] = []
    for key in sorted(set(sig_a) & set(sig_b)):
        la, lb = sig_a[key], sig_b[key]
        if len(la) != 1 or len(lb) != 1:
            continue
        ea, eb = la[0], lb[0]
        amt_a, amt_b = ea.get("amount"), eb.get("amount")
        same_amt = (
            isinstance(amt_a, (int, float))
            and isinstance(amt_b, (int, float))
            and math.isclose(float(amt_a), float(amt_b), rel_tol=1e-9, abs_tol=1e-12)
        )
        if not same_amt:
            continue
        if ea["process_uuid"] != eb["process_uuid"]:
            uuid_breaks.append(
                {
                    "flow": key[0],
                    "direction": key[1],
                    "unit": key[2],
                    "exchange_id": key[3],
                    "amount": amt_a,
                    "process_a": ea["process"],
                    "process_b": eb["process"],
                }
            )
        if has_unc and (ea.get("rsd95") != eb.get("rsd95") or ea.get("uncertainty") != eb.get("uncertainty")):
            unc_drifts.append(
                {
                    "flow": key[0],
                    "direction": key[1],
                    "unit": key[2],
                    "exchange_id": key[3],
                    "amount": amt_a,
                    "rsd95_a": ea.get("rsd95"),
                    "rsd95_b": eb.get("rsd95"),
                    "uncertainty_a": ea.get("uncertainty"),
                    "uncertainty_b": eb.get("uncertainty"),
                }
            )

    drift_block: Dict[str, Any] = {
        "uncertainty_observability": "prepared_json" if has_unc else "not_observable_in_prepared",
        "same_amount_uuid_break_count": len(uuid_breaks),
        "same_amount_uncertainty_drift_count": len(unc_drifts) if has_unc else None,
        "same_amount_uuid_breaks": uuid_breaks,
        "same_amount_uncertainty_drifts": unc_drifts,
    }
    if not has_unc:
        drift_block["uncertainty_note"] = (
            "prepared.json omits exchange uncertainty fields; audit raw TIDAS processDataSet JSONs directly if needed."
        )
    res["pairing_and_uncertainty_drift"] = drift_block
    return res
