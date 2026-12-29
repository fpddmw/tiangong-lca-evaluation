"""Read-only version comparison between two frozen v7 evaluation studies.

Cleanly separates `(production_version, evaluator_version)` changes, detects renamed
evidence documents, compares models with unit/demand/version guards, and diffs
6-aspect profiles (I–VI), standard summaries, remediation backlogs, and declared claims.
"""

import math
from collections import defaultdict

from .audit_check import check_evaluation
from .standards_eval import ASPECTS_ORDER
from .store import StudyStore
from .versions import EVALUATOR_VERSION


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
    """Compare two frozen v7 studies across versions, documents, models, 6 aspects, standards, backlog & claims."""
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

    versions = dict(
        before=dict(
            production_version=ia.get("version"),
            evaluator_version=ia.get("evaluator_version"),
            study_schema=ia.get("schema"),
            branch=ia.get("branch"),
            boundary=ia.get("boundary"),
            indicators=list(ia.get("indicators", [])),
        ),
        after=dict(
            production_version=ib.get("version"),
            evaluator_version=ib.get("evaluator_version"),
            study_schema=ib.get("schema"),
            branch=ib.get("branch"),
            boundary=ib.get("boundary"),
            indicators=list(ib.get("indicators", [])),
        ),
    )
    evaluator_changed = bool(
        versions["before"]["evaluator_version"] != versions["after"]["evaluator_version"]
        or versions["before"]["study_schema"] != versions["after"]["study_schema"]
    )

    if evidence_changed and models_changed:
        prod_attr = "model_and_evidence_changed"
    elif models_changed:
        prod_attr = "model_changed"
    elif evidence_changed:
        prod_attr = "evidence_changed"
    else:
        prod_attr = "re_evaluation_only"

    if evaluator_changed:
        attribution = "evaluator_version_changed" if prod_attr == "re_evaluation_only" else f"evaluator_version_changed+{prod_attr}"
    else:
        attribution = prod_attr

    aspect_changes = {}
    backlog_changes = None
    claim_changes = []
    standards_delta = None
    eval_status = None
    ea, eb = sa.load_evaluation(), sb.load_evaluation()
    if ea is not None and eb is not None and sa.has_baseline() and sb.has_baseline():
        ca = check_evaluation(sa, ea)
        cb = check_evaluation(sb, eb)
        eval_status = dict(before=ca["status"], after=cb["status"])
        standards_delta = dict(before=ca["standards"]["summary"], after=cb["standards"]["summary"])

        for aid in ASPECTS_ORDER:
            pa = ca["aspect_profiles"][aid]
            pb = cb["aspect_profiles"][aid]
            aspect_changes[aid] = dict(
                code=pb["code"],
                title=pb["title"],
                before_status=pa["status"],
                after_status=pb["status"],
                changed=bool(
                    pa["status"] != pb["status"]
                    or pa["findings_count"] != pb["findings_count"]
                    or len(pa["premise_conflicts"]) != len(pb["premise_conflicts"])
                    or len(pa["normative_conflicts"]) != len(pb["normative_conflicts"])
                    or pa["open_gaps"] != pb["open_gaps"]
                ),
                before_findings=pa["findings_count"],
                after_findings=pb["findings_count"],
                before_open_gaps=list(pa["open_gaps"]),
                after_open_gaps=list(pb["open_gaps"]),
                before_premise_conflicts=len(pa["premise_conflicts"]),
                after_premise_conflicts=len(pb["premise_conflicts"]),
                before_normative_conflicts=len(pa["normative_conflicts"]),
                after_normative_conflicts=len(pb["normative_conflicts"]),
            )

        bla = {x["id"]: x for x in ca["remediation_backlog"]}
        blb = {x["id"]: x for x in cb["remediation_backlog"]}
        backlog_changes = dict(
            before_count=len(bla),
            after_count=len(blb),
            closed=[
                dict(id=k, severity=bla[k]["severity"], aspect_id=bla[k]["aspect_id"], root_cause=bla[k]["root_cause"], summary=bla[k]["summary"])
                for k in sorted(bla.keys() - blb.keys())
            ],
            added=[
                dict(id=k, severity=blb[k]["severity"], aspect_id=blb[k]["aspect_id"], root_cause=blb[k]["root_cause"], summary=blb[k]["summary"])
                for k in sorted(blb.keys() - bla.keys())
            ],
            persisting=[
                dict(
                    id=k,
                    before_severity=bla[k]["severity"],
                    after_severity=blb[k]["severity"],
                    aspect_id=blb[k]["aspect_id"],
                    root_cause=blb[k]["root_cause"],
                    summary=blb[k]["summary"],
                )
                for k in sorted(bla.keys() & blb.keys())
            ],
        )

        cla = {c["id"]: c for c in ca["declared_claims"]}
        clb = {c["id"]: c for c in cb["declared_claims"]}
        cmp_fields = ("status", "summary", "conditions", "counterexample", "blockers", "mapped_aspects", "mapped_standards")
        for cid in sorted(cla.keys() | clb.keys()):
            x, y = cla.get(cid), clb.get(cid)
            if x and y:
                changed_fields = [f for f in cmp_fields if x.get(f) != y.get(f)]
                if changed_fields:
                    claim_changes.append(
                        dict(
                            claim_id=cid,
                            before_status=x["status"],
                            after_status=y["status"],
                            changed_fields=changed_fields,
                            attribution=attribution,
                        )
                    )
            elif y:
                claim_changes.append(dict(claim_id=cid, before_status=None, after_status=y["status"], attribution="added"))
            else:
                claim_changes.append(dict(claim_id=cid, before_status=x["status"], after_status=None, attribution="removed"))

    return dict(
        schema="lca-diff/7",
        evaluator_version=EVALUATOR_VERSION,
        before=dict(id=before_id, version=ia.get("version"), evaluator_version=ia.get("evaluator_version"), release_sha256=ia.get("release_sha256")),
        after=dict(id=after_id, version=ib.get("version"), evaluator_version=ib.get("evaluator_version"), release_sha256=ib.get("release_sha256")),
        versions=versions,
        evaluator_changed=evaluator_changed,
        evidence_changed=evidence_changed,
        models_changed=models_changed,
        production_attribution=prod_attr,
        attribution=attribution,
        documents=doc_changes,
        products=product_changes,
        model_lifecycle=model_lifecycle,
        model_deltas=model_deltas,
        evaluation_status=eval_status,
        aspect_changes=aspect_changes,
        standards_delta=standards_delta,
        remediation_backlog=backlog_changes,
        claim_changes=claim_changes,
    )
