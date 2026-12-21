"""Read-only version comparison between two frozen v6 evaluation studies."""

from collections import defaultdict
import math

from .audit_check import check_evaluation
from .store import StudyStore


def _model_keys(models_dict):
    """Assign unambiguous comparison keys: (product, stage, scenario) when unique, else include case."""
    counts = defaultdict(int)
    for m in models_dict.values():
        counts[(m["product"], m.get("stage", "cradle-to-grave"), m.get("scenario", "baseline"))] += 1
    out = {}
    for case, m in models_dict.items():
        base_key = (m["product"], m.get("stage", "cradle-to-grave"), m.get("scenario", "baseline"))
        key = (*base_key, case) if counts[base_key] > 1 else (*base_key, None)
        out[key] = m
    return out


def compare_studies(before_id, after_id, *, base=None):
    """Compare two frozen v6 studies: documents (with rename detection), models, standards, and verdicts."""
    sa = StudyStore(before_id, base=base)
    sb = StudyStore(after_id, base=base)
    ia, ib = sa.load_intake(), sb.load_intake()

    docs_a = {k: v["sha256"] for k, v in ia.get("documents", {}).items()}
    docs_b = {k: v["sha256"] for k, v in ib.get("documents", {}).items()}
    shas_a = set(docs_a.values())
    shas_b = set(docs_b.values())
    added_keys = sorted(docs_b.keys() - docs_a.keys())
    removed_keys = sorted(docs_a.keys() - docs_b.keys())
    renamed = []
    pure_added = []
    pure_removed = list(removed_keys)
    for k in added_keys:
        if docs_b[k] in shas_a:
            src_alias = next((rk for rk in pure_removed if docs_a[rk] == docs_b[k]), None)
            if src_alias:
                renamed.append(dict(before=src_alias, after=k, sha256=docs_b[k]))
                pure_removed.remove(src_alias)
                continue
        pure_added.append(k)
    changed_docs = sorted(k for k in docs_a.keys() & docs_b.keys() if docs_a[k] != docs_b[k])
    doc_changes = dict(
        added=pure_added,
        removed=pure_removed,
        renamed=renamed,
        changed=changed_docs,
        unchanged=sorted(k for k in docs_a.keys() & docs_b.keys() if docs_a[k] == docs_b[k]),
    )
    evidence_changed = bool(shas_a != shas_b or changed_docs)

    # Detect model input/failure changes independently of document aliases
    m_digests_a = {
        (m["product"], m.get("stage", "cradle-to-grave"), m.get("scenario", "baseline"), m["case"]): m.get("input_digests", {})
        for m in ia.get("models", [])
    }
    m_digests_b = {
        (m["product"], m.get("stage", "cradle-to-grave"), m.get("scenario", "baseline"), m["case"]): m.get("input_digests", {})
        for m in ib.get("models", [])
    }
    models_changed = bool(
        m_digests_a != m_digests_b or ia.get("excluded_models", []) != ib.get("excluded_models", [])
    )

    prods_a = {p["id"] for p in ia.get("products", [])}
    prods_b = {p["id"] for p in ib.get("products", [])}
    product_changes = dict(added=sorted(prods_b - prods_a), removed=sorted(prods_a - prods_b), common=sorted(prods_a & prods_b))

    model_deltas = []
    model_lifecycle = dict(added=[], removed=[], failure_changes=[])
    if sa.has_baseline() and sb.has_baseline():
        ba, bb = sa.load_baseline(), sb.load_baseline()
        ka, kb = _model_keys(ba.get("models", {})), _model_keys(bb.get("models", {}))
        model_lifecycle["added"] = [dict(product=k[0], stage=k[1], scenario=k[2], case=kb[k]["case"]) for k in sorted(kb.keys() - ka.keys())]
        model_lifecycle["removed"] = [dict(product=k[0], stage=k[1], scenario=k[2], case=ka[k]["case"]) for k in sorted(ka.keys() - kb.keys())]
        if ba.get("model_failures") != bb.get("model_failures"):
            models_changed = True
            model_lifecycle["failure_changes"] = dict(before=ba.get("model_failures", {}), after=bb.get("model_failures", {}))
        for key in sorted(ka.keys() & kb.keys()):
            ma, mb = ka[key], kb[key]
            prod, stage, scen, _ = key
            for axis in sorted(ma["panels"].keys() | mb["panels"].keys()):
                if axis not in ma["panels"]:
                    model_deltas.append(dict(product=prod, stage=stage, scenario=scen, axis=axis, status="axis_added", after=mb["panels"][axis]["net"], unit=mb["panels"][axis]["unit"]))
                    continue
                if axis not in mb["panels"]:
                    model_deltas.append(dict(product=prod, stage=stage, scenario=scen, axis=axis, status="axis_removed", before=ma["panels"][axis]["net"], unit=ma["panels"][axis]["unit"]))
                    continue
                pa, pb = ma["panels"][axis], mb["panels"][axis]
                mismatches = []
                if ma.get("unit") != mb.get("unit"):
                    mismatches.append(f"ref_unit:{ma.get('unit')}!={mb.get('unit')}")
                if not math.isclose(ma.get("demand", 0), mb.get("demand", 0), rel_tol=1e-9, abs_tol=1e-12):
                    mismatches.append(f"demand:{ma.get('demand')}!={mb.get('demand')}")
                if pa["unit"] != pb["unit"]:
                    mismatches.append(f"impact_unit:{pa['unit']}!={pb['unit']}")
                if pa.get("version") != pb.get("version"):
                    mismatches.append(f"method_version:{pa.get('version')}!={pb.get('version')}")
                if mismatches:
                    model_deltas.append(
                        dict(
                            product=prod,
                            stage=stage,
                            scenario=scen,
                            axis=axis,
                            status="basis_mismatch",
                            basis_mismatch=mismatches,
                            before=pa["net"],
                            after=pb["net"],
                            delta=None,
                        )
                    )
                else:
                    delta = pb["net"] - pa["net"]
                    model_deltas.append(
                        dict(
                            product=prod,
                            stage=stage,
                            scenario=scen,
                            axis=axis,
                            status="comparable",
                            unit=pa["unit"],
                            method_version=pa.get("version"),
                            before=pa["net"],
                            after=pb["net"],
                            delta=delta,
                            relative=delta / pa["net"] if pa["net"] else None,
                        )
                    )

    if evidence_changed and models_changed:
        attr_tag = "model_and_evidence_changed"
    elif models_changed:
        attr_tag = "model_changed"
    elif evidence_changed:
        attr_tag = "evidence_changed"
    else:
        attr_tag = "reassessment_without_new_evidence"

    verdict_changes = []
    standards_delta = None
    eval_status = None
    ea, eb = sa.load_evaluation(), sb.load_evaluation()
    if ea is not None and eb is not None and sa.has_baseline() and sb.has_baseline():
        ca = check_evaluation(sa, ea)
        cb = check_evaluation(sb, eb)
        eval_status = dict(before=ca["status"], after=cb["status"])
        standards_delta = dict(before=ca["standards"]["summary"], after=cb["standards"]["summary"])
        va = {v.get("question_id") or v["id"]: v for v in ca["verdicts"]}
        vb = {v.get("question_id") or v["id"]: v for v in cb["verdicts"]}
        cmp_fields = ("level", "summary", "conditions", "limitations", "counterexample", "scoped_alternative", "blockers")
        for qid in sorted(va.keys() | vb.keys()):
            x, y = va.get(qid), vb.get(qid)
            if x and y:
                changed_fields = [f for f in cmp_fields if x.get(f) != y.get(f)]
                if changed_fields:
                    verdict_changes.append(
                        dict(
                            question_id=qid,
                            before_level=x["level"],
                            after_level=y["level"],
                            changed_fields=changed_fields,
                            attribution=attr_tag,
                        )
                    )
            elif y:
                verdict_changes.append(dict(question_id=qid, before_level=None, after_level=y["level"], attribution="added"))
            else:
                verdict_changes.append(dict(question_id=qid, before_level=x["level"], after_level=None, attribution="removed"))

    return dict(
        schema="lca-diff/6",
        before=dict(id=before_id, version=ia.get("version"), release_sha256=ia.get("release_sha256")),
        after=dict(id=after_id, version=ib.get("version"), release_sha256=ib.get("release_sha256")),
        evidence_changed=evidence_changed,
        models_changed=models_changed,
        documents=doc_changes,
        products=product_changes,
        model_lifecycle=model_lifecycle,
        model_deltas=model_deltas,
        evaluation_status=eval_status,
        standards_delta=standards_delta,
        verdict_changes=verdict_changes,
    )
