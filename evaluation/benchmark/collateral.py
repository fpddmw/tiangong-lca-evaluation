"""Layer-1 deterministic cross-version collateral diff & ref-swap detection.

Implements the `collateral_diff(v1, v2)` domain-plugin hook:
  1. Compares all shared models across ALL impact axes to surface shifts above threshold,
     distinguishing declared revision scope from unexplained collateral shifts on non-target
     indicators or sibling products.
  2. Tracks bit-identical preserved models (`prepared_sha256` parity) for `knowledge_retention`.
  3. Detects reference/provider swaps where the numerical exchange amount did not change
     (handling both same-exchange-ID swaps and shifted-exchange-ID swaps).

Strictly deterministic facts: zero subjective verdicts.
"""

from collections import defaultdict
import math
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from ..native import reference


def _normalize_model_scores(entry: Dict[str, Any]) -> Tuple[Dict[str, float], Optional[str]]:
    """Extract `{axis_id: net_score}` and optional `prepared_sha256` from baseline/lcia dicts."""
    sha = entry.get("prepared_sha256")
    if isinstance(entry.get("axes"), dict):
        scores = {}
        for k, v in entry["axes"].items():
            if isinstance(v, (int, float)):
                scores[str(k)] = float(v)
            elif isinstance(v, dict) and isinstance(v.get("amount"), (int, float)):
                scores[str(k)] = float(v["amount"])
            elif isinstance(v, dict) and isinstance(v.get("net"), (int, float)):
                scores[str(k)] = float(v["net"])
        return scores, sha
    if isinstance(entry.get("panels"), dict):
        return {
            str(k): float(p["net"])
            for k, p in entry["panels"].items()
            if isinstance(p, dict) and isinstance(p.get("net"), (int, float))
        }, sha
    if isinstance(entry.get("items"), list):
        return {
            str(it["id"]): float(it["amount"])
            for it in entry["items"]
            if isinstance(it, dict) and "id" in it and isinstance(it.get("amount"), (int, float))
        }, sha
    # Plain `{axis_id: float}` dict
    scores = {str(k): float(v) for k, v in entry.items() if isinstance(v, (int, float))}
    return scores, sha


def collateral_diff(
    models_before: Dict[str, Dict[str, Any]],
    models_after: Dict[str, Dict[str, Any]],
    *,
    claimed_models: Optional[Iterable[str]] = None,
    claimed_axes: Optional[Iterable[str]] = None,
    rel_threshold: float = 0.05,
    abs_zero_tol: float = 1e-12,
) -> Dict[str, Any]:
    """Compare two version snapshots across ALL shared models & impact axes.

    When `claimed_models` or `claimed_axes` is provided, any shift above `rel_threshold`
    (or sign flip / zero-nonzero transition) outside the declared `(claimed_models, claimed_axes)`
    scope is flagged under `unexplained_collateral_shifts` for Judge inspection.
    """
    claimed_m: Optional[Set[str]] = set(claimed_models) if claimed_models is not None else None
    claimed_a: Optional[Set[str]] = set(claimed_axes) if claimed_axes is not None else None

    shared = sorted(set(models_before) & set(models_after))
    added = sorted(set(models_after) - set(models_before))
    removed = sorted(set(models_before) - set(models_after))

    preserved_sha_count = 0
    comparable_sha_count = 0
    all_shifts: List[Dict[str, Any]] = []
    unexplained: List[Dict[str, Any]] = []

    for mid in shared:
        s_bef, sha_bef = _normalize_model_scores(models_before[mid])
        s_aft, sha_aft = _normalize_model_scores(models_after[mid])
        if sha_bef and sha_aft:
            comparable_sha_count += 1
            if sha_bef == sha_aft:
                preserved_sha_count += 1
        for ax in sorted(set(s_bef) | set(s_aft)):
            vb = s_bef.get(ax)
            va = s_aft.get(ax)
            if vb is None or va is None:
                continue
            delta_abs = va - vb
            zb = abs(vb) <= abs_zero_tol
            za = abs(va) <= abs_zero_tol
            if zb and za:
                continue
            delta_rel = (delta_abs / abs(vb)) if not zb else None
            sign_flip = (vb * va) < 0.0
            zero_transition = zb != za
            above = zero_transition or sign_flip or (delta_rel is not None and abs(delta_rel) >= rel_threshold)
            if not above:
                continue

            in_model_scope = True if claimed_m is None else (mid in claimed_m)
            in_axis_scope = True if claimed_a is None else (ax in claimed_a)
            declared_in_scope = in_model_scope and in_axis_scope

            rec = {
                "model_id": mid,
                "axis_id": ax,
                "before": vb,
                "after": va,
                "delta_abs": delta_abs,
                "delta_rel": delta_rel,
                "sign_flip": sign_flip,
                "zero_transition": zero_transition,
                "declared_in_scope": declared_in_scope,
            }
            all_shifts.append(rec)
            if not declared_in_scope:
                unexplained.append(rec)

    all_shifts.sort(
        key=lambda r: (
            1 if r["sign_flip"] or r["zero_transition"] else 0,
            abs(r["delta_rel"]) if r["delta_rel"] is not None else math.inf,
        ),
        reverse=True,
    )
    unexplained.sort(
        key=lambda r: (
            1 if r["sign_flip"] or r["zero_transition"] else 0,
            abs(r["delta_rel"]) if r["delta_rel"] is not None else math.inf,
        ),
        reverse=True,
    )

    max_unexplained_rel = max(
        (abs(r["delta_rel"]) for r in unexplained if r["delta_rel"] is not None),
        default=0.0,
    )

    return {
        "schema": "lca-bench-collateral-diff/1",
        "rel_threshold": rel_threshold,
        "shared_models_count": len(shared),
        "added_models": added,
        "removed_models": removed,
        "comparable_prepared_sha256_count": comparable_sha_count,
        "preserved_identical_prepared_sha256_count": preserved_sha_count,
        "total_shifts_above_threshold": len(all_shifts),
        "unexplained_collateral_shift_count": len(unexplained),
        "max_unexplained_delta_rel": max_unexplained_rel,
        "unexplained_collateral_shifts": unexplained,
        "all_shifts_above_threshold": all_shifts,
    }


def _connection_providers(model: Dict[str, Any]) -> Dict[Tuple[str, str], str]:
    """Map `(consumer_instance_id, consumer_exchange_id)` -> supplier `process@ver`."""
    inst_proc = {inst["id"]: reference(inst["process"]) for inst in model.get("instances", [])}
    out: Dict[Tuple[str, str], str] = {}
    for conn in model.get("connections", []):
        sup = conn.get("supplier") or {}
        con = conn.get("consumer") or {}
        sup_proc = inst_proc.get(sup.get("instanceId"))
        if sup_proc and con.get("instanceId") is not None and con.get("exchangeId") is not None:
            out[(str(con["instanceId"]), str(con["exchangeId"]))] = sup_proc
    return out


def detect_ref_swaps_without_value_change(
    prepared_before: Dict[str, Any],
    prepared_after: Dict[str, Any],
    *,
    rel_tol: float = 1e-9,
) -> Dict[str, Any]:
    """Detect upstream provider/reference swaps where exchange amount stayed identical.

    Matches both:
      - `same_exchange_id`: same `(consumer_process_uuid, exchange_id, flow, direction, unit)`
        with identical amount but different linked supplier `process@ver`.
      - `shifted_exchange_id`: exchange renumbered across versions (different `exchange_id`),
        matched uniquely within the same consumer process on `(flow, direction, unit, amount)`.
    """
    m_bef = prepared_before["model"]
    m_aft = prepared_after["model"]
    prov_bef = _connection_providers(m_bef)
    prov_aft = _connection_providers(m_aft)

    def _collect(model: Dict[str, Any], prov: Dict[Tuple[str, str], str]) -> Dict[str, List[Dict[str, Any]]]:
        by_proc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for inst in model.get("instances", []):
            p_uuid = inst["process"]["id"]
            for ex in inst.get("exchanges", []):
                sp = prov.get((str(inst["id"]), str(ex["id"])))
                if not sp:
                    continue
                by_proc[p_uuid].append(
                    {
                        "exchange_id": str(ex["id"]),
                        "flow": reference(ex["flow"]),
                        "direction": str(ex.get("direction") or ""),
                        "unit": str(ex.get("unit") or ""),
                        "amount": ex.get("amount"),
                        "supplier_process": sp,
                    }
                )
        return by_proc

    bef_map = _collect(m_bef, prov_bef)
    aft_map = _collect(m_aft, prov_aft)

    same_id_swaps: List[Dict[str, Any]] = []
    shifted_id_swaps: List[Dict[str, Any]] = []

    for p_uuid in sorted(set(bef_map) & set(aft_map)):
        eb_by_id = {e["exchange_id"]: e for e in bef_map[p_uuid]}
        ea_by_id = {e["exchange_id"]: e for e in aft_map[p_uuid]}
        matched_bef_ids: Set[str] = set()
        matched_aft_ids: Set[str] = set()

        # Pass 1: same exchange_id
        for eid in sorted(set(eb_by_id) & set(ea_by_id)):
            eb, ea = eb_by_id[eid], ea_by_id[eid]
            if (
                eb["flow"] == ea["flow"]
                and eb["direction"] == ea["direction"]
                and eb["unit"] == ea["unit"]
                and isinstance(eb["amount"], (int, float))
                and isinstance(ea["amount"], (int, float))
                and math.isclose(float(eb["amount"]), float(ea["amount"]), rel_tol=rel_tol, abs_tol=1e-12)
            ):
                matched_bef_ids.add(eid)
                matched_aft_ids.add(eid)
                if eb["supplier_process"] != ea["supplier_process"]:
                    same_id_swaps.append(
                        {
                            "consumer_process_uuid": p_uuid,
                            "match_mode": "same_exchange_id",
                            "exchange_id_before": eid,
                            "exchange_id_after": eid,
                            "flow": eb["flow"],
                            "unit": eb["unit"],
                            "amount": eb["amount"],
                            "supplier_before": eb["supplier_process"],
                            "supplier_after": ea["supplier_process"],
                        }
                    )

        # Pass 2: shifted exchange_id (match remaining exchanges by (flow, direction, unit, amount))
        rem_b = [e for eid, e in eb_by_id.items() if eid not in matched_bef_ids]
        rem_a = [e for eid, e in ea_by_id.items() if eid not in matched_aft_ids]
        used_a: Set[int] = set()
        for eb in rem_b:
            if not isinstance(eb["amount"], (int, float)):
                continue
            for idx_a, ea in enumerate(rem_a):
                if idx_a in used_a or not isinstance(ea["amount"], (int, float)):
                    continue
                if (
                    eb["flow"] == ea["flow"]
                    and eb["direction"] == ea["direction"]
                    and eb["unit"] == ea["unit"]
                    and math.isclose(float(eb["amount"]), float(ea["amount"]), rel_tol=rel_tol, abs_tol=1e-12)
                    and eb["supplier_process"] != ea["supplier_process"]
                ):
                    used_a.add(idx_a)
                    shifted_id_swaps.append(
                        {
                            "consumer_process_uuid": p_uuid,
                            "match_mode": "shifted_exchange_id",
                            "exchange_id_before": eb["exchange_id"],
                            "exchange_id_after": ea["exchange_id"],
                            "flow": eb["flow"],
                            "unit": eb["unit"],
                            "amount": eb["amount"],
                            "supplier_before": eb["supplier_process"],
                            "supplier_after": ea["supplier_process"],
                        }
                    )
                    break

    return {
        "schema": "lca-bench-ref-swaps/1",
        "same_exchange_id_swap_count": len(same_id_swaps),
        "shifted_exchange_id_swap_count": len(shifted_id_swaps),
        "total_ref_swap_no_value_change_count": len(same_id_swaps) + len(shifted_id_swaps),
        "swaps": same_id_swaps + shifted_id_swaps,
    }
