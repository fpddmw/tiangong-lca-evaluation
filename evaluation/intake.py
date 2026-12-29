"""Subject-neutral dual intake: production frozen releases (lca-handoff/1 + lca-release/1)
and universal frozen local dataset directories (human-authored or third-party LCA packages).

Strictly read-only on inputs, atomic staging on write (never leaves partial directories or
overwrites legacy studies), never executes delivered scripts or follows symlinks, and
isolates production self-evaluations/opinions so data quality assessment stays objective.
"""

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import unicodedata

from . import EVALUATOR_VERSION
from .baseline import resolve_axis_name
from .config import resolve_projects_root
from .frozen import Snapshot, checked, infer_actor, is_human_event, require, sha
from .inputs import COMPARISON_FIELDS, Mapped, digest, evidence_blob, ident, timeline
from .locators import read_json, safe_resolve, safe_resolve_dir
from .materials import classify, is_self_eval_path, role, structured
from .native import cutoffs, number
from .standards_eval import ASPECTS_META, load_standards_registry
from .store import StudyStore, write_immutable_bytes


def pinned(entry, expected):
    """Read and digest-verify a pinned production delivery.json (lca-release/1)."""
    entry = Path(entry).absolute()
    root = entry.parents[2]
    require(
        entry.name == "delivery.json"
        and entry.parent.parent.name == "releases"
        and not any(p.is_symlink() for p in (entry.parent, entry.parent.parent, root)),
        "expected project/releases/version/delivery.json",
    )
    d = json.loads(checked(entry, expected))
    require(d["schema"] == "lca-release/1", "release format")
    for k in d["lock"]:
        ident(k)
    return root, d


def inspect_release(entry, expected):
    """Return read-only metadata, candidate documents, and isolated opinion files of a pinned release."""
    root, d = pinned(entry, expected)
    return dict(
        project=str(root),
        sha256=expected,
        products=d["plan"]["products"],
        models=d["models"],
        warnings=d["warnings"],
        expected_models=d["plan"].get("expected_models", []),
        held={
            k: [
                p
                for p in files
                if role(p) == "deferred"
                and (
                    p.startswith("enterprise/sources/")
                    or (
                        p.startswith("runs/")
                        and len(p.split("/")) >= 4
                        and p.split("/")[2] in ("work", "sources", "refs")
                    )
                )
            ]
            for k, files in d["files"].items()
        },
        candidates={
            k: [
                p
                for p in files
                if role(p) != "deferred"
                and (
                    p.startswith("enterprise/sources/")
                    or (
                        p.startswith("runs/")
                        and len(p.split("/")) >= 4
                        and p.split("/")[2] in ("sources", "work", "refs")
                    )
                )
            ]
            for k, files in d["files"].items()
        },
    )


def _parse_values_declarations(raw, path, alias, axes):
    """Verify and parse the strict numeric declaration subset only (no free text, scripts, or assessments)."""
    require(classify(dict(path=path, role="declaration"), raw) == "declaration", "reserved material in numeric delivery")

    def unique_pairs(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate delivery key")
        return obj

    values = json.loads(raw, object_pairs_hook=unique_pairs)
    require(isinstance(values, dict), "numeric delivery must be an object")
    require(set(values) == {a["id"] for a in axes}, "numeric delivery axis coverage")
    declarations = {}
    for axis in axes:
        key = ident(axis["id"])
        v = values[key]
        require(isinstance(v, dict), "numeric delivery axis entry must be an object")
        require(
            set(v) <= {"amount", "unit", "version", "terms"}
            and "amount" in v
            and "unit" in v
            and "version" in v
            and v["unit"] == axis["unit"]
            and v["version"] == axis["version"],
            "numeric delivery keys/unit/version",
        )
        number(v["amount"])
        base = alias + "#/" + key
        terms = v.get("terms", [])
        require(isinstance(terms, list), "invalid terms")
        ids = set()
        for t in terms:
            require(
                isinstance(t, dict)
                and set(t) <= {"id", "port", "amount"}
                and "id" in t
                and "amount" in t
                and ident(t["id"]) not in ids,
                "invalid or repeated adjustment",
            )
            ids.add(t["id"])
            if "port" in t:
                require(
                    isinstance(t["port"], str)
                    and len(t["port"].split("/")) == 2
                    and all(ident(x) for x in t["port"].split("/")),
                    "invalid adjustment port",
                )
            number(t["amount"])
        declarations[key] = dict(
            source=base + "/amount",
            version=v["version"],
            unit=v["unit"],
            terms=[f"{base}/terms/{i}/amount" for i in range(len(terms))],
            ports=[t.get("port") for t in terms],
            term_ids=[t["id"] for t in terms],
        )
    return declarations


def bind_values(snap, delivered, path, alias, axes):
    """Admit the numeric declaration subset only. No free text, scripts, or assessments."""
    require(path.endswith(".json") and path.startswith("runs/") and "/work/" in path, "invalid values file")
    doc = dict(label=delivered["label"], path=path, role="declaration", delivered_sha256=delivered["sha"])
    require(snap.files[path] == doc["delivered_sha256"], "wrong values digest")
    raw = evidence_blob(snap, path)
    declarations = _parse_values_declarations(raw, path, alias, axes)
    return doc, declarations

ALLOWED_EVIDENCE_EXTS = {".json", ".csv", ".xlsx", ".pdf", ".md", ".txt", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".webp"}
SCRIPT_EXTS = {".py", ".sh", ".js", ".mjs", ".ts", ".bat", ".ps1"}
RESERVED_ALIASES = frozenset(
    {"native", "baseline", "standards", "decisions", "evaluation", "commission", "survey", "science", "calc", "script", "history"}
)

_CLIMATE_AXIS_RE = re.compile(
    r"(?i)(?:climate|gwp\d*[a-z]?|carbon|cfp|ghg|co2e?|碳足迹|气候变化|全球变暖|"
    r"6209b35f-9447-40b5-b68c-a1099e3674a0|7fce5b3a-66b8-4ce1-91e8-a925aee1f186)"
)


def _normalized(text):
    return unicodedata.normalize("NFKC", text).strip().casefold()


def _utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slug(text, fallback="item", limit=45):
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(text or "")).strip("-._")
    if not cleaned or not re.match(r"[A-Za-z0-9]", cleaned):
        cleaned = fallback + ("-" + cleaned if cleaned else "")
    return cleaned[:limit]


def _check_non_overlap(src_root, dest_path):
    s = Path(src_root).resolve()
    d = Path(dest_path).resolve()
    require(not d.is_relative_to(s) and not s.is_relative_to(d), "source and study directories must not overlap")


def discover_release(company, *, projects=None):
    """Look up verified release receipts in <projects>/.release-index (lca-handoff/1)."""
    proj_root = resolve_projects_root(projects)
    index = proj_root / ".release-index"
    require(not proj_root.is_symlink() and not index.is_symlink(), "symlinked release index")
    name = _normalized(company)
    require(name, "missing company name")
    matches, entries = set(), {}
    for folder in sorted(index.iterdir()) if index.exists() else []:
        require(not folder.is_symlink(), "symlinked index folder")
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        for path in sorted(folder.glob("*.json")):
            require(not path.is_symlink(), "symlinked receipt")
            receipt = read_json(path)
            project, version = receipt["project"], receipt["version"]
            require(
                receipt.get("schema") == "lca-handoff/1"
                and project == folder.name
                and version + ".json" == path.name
                and all(re.fullmatch(r"[\w-][\w.-]{0,99}", v) for v in (project, version))
                and re.fullmatch(r"[a-f0-9]{64}", receipt["sha256"])
                and isinstance(receipt.get("aliases"), list),
                "invalid handoff receipt",
            )
            entries.setdefault(project, {})[version] = receipt["sha256"]
            if name in {_normalized(v) for v in [project, *receipt["aliases"]]}:
                matches.add(project)
    require(matches, "未找到已核验的交付名称，请确认名称或使用 --dir 接收本地数据包。")
    require(len(matches) == 1, "名称对应多个项目，请指定确切代号: " + ", ".join(sorted(matches)))
    project = matches.pop()
    return project, entries[project]


def latest_version(versions):
    if len(versions) == 1:
        return next(iter(versions))
    require(
        all(re.fullmatch(r"v(0|[1-9][0-9]{0,12})", v) for v in versions),
        "无法唯一排序版本，请显式指定 --version: " + ", ".join(sorted(versions)),
    )
    return max(versions, key=lambda v: int(v[1:]))


def _ordered_versions_up_to(versions, target_ver):
    """Return (ordered_versions, skipped_unsortable) from earliest up to target_ver."""
    if re.fullmatch(r"v(0|[1-9][0-9]{0,12})", target_ver):
        target_num = int(target_ver[1:])
        numeric = []
        skipped = []
        for v in versions:
            if re.fullmatch(r"v(0|[1-9][0-9]{0,12})", v):
                if int(v[1:]) <= target_num:
                    numeric.append(v)
            else:
                skipped.append(v)
        return sorted(numeric, key=lambda v: int(v[1:])), sorted(skipped)
    return [target_ver], sorted(v for v in versions if v != target_ver)


def _natural_label_key(name):
    return [(0, int(tok), "") if tok.isdigit() else (1, 0, tok.casefold()) for tok in re.split(r"(\d+)", str(name))]


def _timestamp_bounds(ts_list):
    """Return (earliest, latest) comparing timezone-aware ISO timestamps accurately when parseable."""
    if not ts_list:
        return None, None
    parsed = []
    for raw in ts_list:
        s = str(raw)
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                parsed.append((dt.astimezone(timezone.utc), s))
                continue
        except ValueError:
            pass
        return min(ts_list), max(ts_list)
    parsed.sort(key=lambda item: item[0])
    return parsed[0][1], parsed[-1][1]


def _check_safe_rel_path(rel, label="path"):
    require(
        isinstance(rel, str)
        and rel.strip()
        and not PurePosixPath(rel).is_absolute()
        and not any(p.startswith(".") for p in PurePosixPath(rel).parts),
        f"unsafe {label} {rel!r}",
    )


def _make_alias(rel_path, used_lower):
    base = _slug(PurePosixPath(rel_path).stem, fallback="doc", limit=70)
    cand = base
    n = 2
    while cand.casefold() in used_lower or cand.casefold() in RESERVED_ALIASES:
        cand = f"{base}-{n}"
        n += 1
    used_lower.add(cand.casefold())
    return ident(cand)


def _is_tidas_process(raw):
    try:
        obj = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return False
    return structured(obj) == "process"


def _axis_is_climate(axis):
    ax_id = str(axis.get("id") or "")
    ax_name = resolve_axis_name(ax_id, axis.get("name") or axis.get("shortDescription"))
    ax_unit = str(axis.get("unit") or "")
    return bool(_CLIMATE_AXIS_RE.search(f"{ax_id} {ax_name} {ax_unit}"))


def _normalize_indicators(raw_indicators, model_axis_specs):
    if raw_indicators is not None:
        require(isinstance(raw_indicators, list) and raw_indicators, "indicators must be a non-empty list of strings")
        out = []
        seen = set()
        for item in raw_indicators:
            require(isinstance(item, str) and item.strip(), f"invalid indicator entry {item!r}")
            cleaned = item.strip()
            if cleaned not in seen:
                seen.add(cleaned)
                out.append(cleaned)
        return out
    if model_axis_specs and all(len(axes) == 1 and _axis_is_climate(axes[0]) for axes in model_axis_specs):
        return ["GWP100"]
    return ["EF3.1-25"]


def _normalize_background_db(raw_bg):
    if raw_bg is None:
        return {}
    require(isinstance(raw_bg, dict), "background_db must be a JSON object")
    return dict(raw_bg)


def _normalize_branch(raw_branch, default):
    val = default if raw_branch is None else raw_branch
    require(isinstance(val, str) and val.strip(), f"invalid branch {val!r}")
    return val.strip()


def _normalize_boundary(raw_boundary, default="cradle-to-grave"):
    val = default if raw_boundary is None else raw_boundary
    require(isinstance(val, str) and val.strip(), f"invalid boundary {val!r}")
    return val.strip()


def _normalize_declared_claims(raw_claims, product_ids, ordered_product_ids, stage_store, documents):
    if raw_claims is None:
        return []
    require(isinstance(raw_claims, list), "declared_claims must be a list")
    reg_codes = set(load_standards_registry().keys())
    cache = {}
    out = []
    seen = set()
    for c in raw_claims:
        require(isinstance(c, dict), "each declared_claim must be an object")
        cid = ident(c.get("id"))
        require(cid not in seen, f"duplicate declared_claim id {cid}")
        seen.add(cid)
        claim_text = c.get("claim_text")
        require(isinstance(claim_text, str) and claim_text.strip(), f"missing claim_text on declared_claim {cid}")
        claim_text = claim_text.strip()

        source_ref = c.get("source_ref")
        if source_ref is not None:
            require(isinstance(source_ref, str) and source_ref.strip() and "#" in source_ref, f"invalid source_ref on declared_claim {cid}: {source_ref!r}")
            source_ref = source_ref.strip()
            prefix = source_ref.partition("#")[0]
            if prefix not in ("native", "baseline", "calc") and not prefix.startswith("script:"):
                stage_store.validate_evidence_ref(source_ref, cache, intake={"documents": documents})

        if c.get("products") is not None:
            c_prods = c["products"]
            require(
                isinstance(c_prods, list)
                and c_prods
                and len(c_prods) == len(set(c_prods))
                and set(c_prods) <= product_ids,
                f"invalid products on declared_claim {cid}",
            )
            c_prods = list(c_prods)
        elif c.get("product") is not None:
            require(isinstance(c["product"], str) and c["product"] in product_ids, f"invalid product on declared_claim {cid}")
            c_prods = [c["product"]]
        else:
            c_prods = list(ordered_product_ids)

        kind = c.get("kind") or c.get("claim_type") or "claim"
        require(isinstance(kind, str) and kind.strip(), f"invalid kind on declared_claim {cid}")
        kind = kind.strip()

        evidence_refs = c.get("evidence_refs")
        if evidence_refs is not None:
            require(
                isinstance(evidence_refs, list)
                and all(isinstance(r, str) and bool(r.strip()) for r in evidence_refs),
                f"invalid evidence_refs on declared_claim {cid}",
            )
            evidence_refs = [r.strip() for r in evidence_refs]

        direction = c.get("direction")
        if direction is not None:
            require(isinstance(direction, str) and direction.strip(), f"invalid direction on declared_claim {cid}")
            direction = direction.strip()

        left = c.get("left")
        right = c.get("right")
        if left is not None:
            require(isinstance(left, str) and left in product_ids, f"invalid left product on declared_claim {cid}")
        if right is not None:
            require(isinstance(right, str) and right in product_ids, f"invalid right product on declared_claim {cid}")

        mapped_aspects = c.get("mapped_aspects")
        if mapped_aspects is not None:
            require(
                isinstance(mapped_aspects, list) and all(isinstance(a, str) and a in ASPECTS_META for a in mapped_aspects),
                f"invalid mapped_aspects on declared_claim {cid}",
            )
            mapped_aspects = list(dict.fromkeys(mapped_aspects))
        else:
            mapped_aspects = []

        mapped_standards = c.get("mapped_standards")
        if mapped_standards is not None:
            require(
                isinstance(mapped_standards, list) and all(isinstance(s, str) and s in reg_codes for s in mapped_standards),
                f"invalid mapped_standards on declared_claim {cid}",
            )
            mapped_standards = list(dict.fromkeys(mapped_standards))
        else:
            mapped_standards = []

        entry = dict(
            id=cid,
            claim_text=claim_text,
            source_ref=source_ref,
            products=c_prods,
            kind=kind,
            mapped_aspects=mapped_aspects,
            mapped_standards=mapped_standards,
        )
        # Optional qualifiers from the original statement. Do not infer them from the wording.
        if kind == "compare" or direction or (left and right) or "comparison_scope" in c:
            for key in COMPARISON_FIELDS:
                if key in c:
                    entry[key] = c[key]
        if direction is not None:
            entry["direction"] = direction
        if left is not None:
            entry["left"] = left
        if right is not None:
            entry["right"] = right
        if evidence_refs is not None:
            entry["evidence_refs"] = evidence_refs
        out.append(entry)
    return out


def _normalize_products(raw_products):
    require(isinstance(raw_products, list) and raw_products, "products must be a non-empty list")
    out = []
    seen = set()
    for p in raw_products:
        require(isinstance(p, dict), "each product must be an object")
        pid = ident(p["id"])
        require(pid not in seen, f"duplicate product id {pid}")
        seen.add(pid)
        out.append(
            {
                k: v
                for k, v in p.items()
                if k in ("id", "name", "site", "year", "unit", "functional_unit", "boundary", "output")
            }
        )
    return out


def _is_eligible_release_evidence_path(path):
    p = PurePosixPath(path)
    parts = p.parts
    return (
        len(parts) >= 3
        and not p.is_absolute()
        and str(p) == path
        and all(not k.startswith(".") for k in parts)
        and not is_self_eval_path(path)
        and not set(parts).intersection({"trajectory", "evaluation", "distillation"})
        and (
            parts[:2] == ("enterprise", "sources")
            or (parts[0] == "runs" and parts[2] in ("work", "sources", "refs"))
        )
        and p.suffix.lower() in {".md", ".json", ".txt", ".csv", ".yaml", ".yml", ".pdf", ".png", ".jpg", ".xlsx"}
    )


def intake_release(
    company,
    *,
    version=None,
    study=None,
    projects=None,
    base=None,
    branch=None,
    boundary=None,
    indicators=None,
    declared_claims=None,
    include_history=True,
):
    """Receive a pinned production release (lca-handoff/1 + lca-release/1) atomically into a clean v7 study."""
    proj_root = resolve_projects_root(projects)
    project_name, versions = discover_release(company, projects=proj_root)
    ver = version or latest_version(versions)
    require(ver in versions, f"version {ver} not registered for {project_name}")
    entry = proj_root / project_name / "releases" / ver / "delivery.json"
    expected_sha = versions[ver]
    root, d = pinned(entry, expected_sha)
    plan = d["plan"]

    release_meta = plan.get("release")
    if release_meta is not None:
        require(
            release_meta.get("project") == project_name
            and release_meta.get("version") == ver
            and isinstance(release_meta.get("owner"), str)
            and release_meta["owner"].strip(),
            "wrong delivery owner or version",
        )

    series = digest([str(proj_root.resolve()), project_name])[:10]
    study_id = ident(study or f"{_slug(project_name, 'proj', 40)}-{_slug(ver, 'v1', 20)}-{series}")
    final_store = StudyStore(study_id, base=base)
    require(not final_store.occupied(), f"study path already exists (v7 or legacy archive): {study_id}")
    _check_non_overlap(root, final_store.path)

    products = _normalize_products(plan.get("products"))
    ordered_product_ids = [p["id"] for p in products]
    product_ids = set(ordered_product_ids)
    final_branch = _normalize_branch(branch if branch is not None else plan.get("branch"), "workbench-icml")
    final_boundary = _normalize_boundary(boundary if boundary is not None else plan.get("boundary"), "cradle-to-grave")
    final_bg_db = _normalize_background_db(plan.get("background_db"))

    # Validate unique expected_models & unique delivered models before touching disk
    raw_expected = plan.get("expected_models", [])
    expected_map = {}
    for x in raw_expected:
        k = (x["label"], x["directory"])
        require(k not in expected_map, f"duplicate expected model {k}")
        expected_map[k] = x

    unassigned_case_dirs = {
        w.get("directory")
        for w in (d.get("warnings") or [])
        if isinstance(w, dict)
        and w.get("directory")
        and w.get("missing") == ["case_assignment"]
    }

    seen_delivery_models = set()
    for cand in d.get("models", []):
        k = (cand["label"], cand["directory"])
        require(k not in seen_delivery_models, f"duplicate delivered model {k}")
        seen_delivery_models.add(k)

    cfg_stub = dict(project=str(root), lock=d["lock"])
    snaps = {lbl: Snapshot(cfg_stub, lbl) for lbl in d["lock"]}
    rel_info = inspect_release(entry, expected_sha)

    final_store.base.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".stage-{study_id}-", dir=str(final_store.base)) as stage_root:
        os.chmod(stage_root, 0o700)
        stage_store = StudyStore(study_id, base=stage_root)
        stage_store.init_dirs()

        documents = {}
        deferred = []
        tidas_processes = []
        used_aliases = set()
        seen_cases = set()
        claimed_paths = set()  # (label, path) belonging to model triplets or values declarations
        model_axis_specs = []

        # 1. Process models and values declarations FIRST so they are never duplicated into generic evidence
        models = []
        excluded_models = []
        used_values = set()
        for idx, cand in enumerate(d.get("models", []), 1):
            lbl, prefix = cand["label"], cand["directory"]
            exp = expected_map.get((lbl, prefix), {})
            if cand.get("missing"):
                excluded_models.append(
                    dict(
                        label=lbl,
                        directory=prefix,
                        products=cand.get("products", []),
                        reason="计算输入缺件",
                        missing=cand["missing"],
                    )
                )
                continue
            if expected_map and (lbl, prefix) not in expected_map and prefix in unassigned_case_dirs:
                snap = snaps[lbl]
                view = Mapped(snap, prefix, cand["layout"])
                require(all(d["files"][lbl][f] == v for f, v in view.archive.items()), "release model binding mismatch")
                for p_arc in sorted(view.archive):
                    claimed_paths.add((lbl, p_arc))
                    deferred.append(dict(label=lbl, path=p_arc, reason="unassigned_split_release_model"))
                continue
            case_id = ident(exp.get("case") or f"m{idx}")
            require(case_id not in seen_cases, f"duplicate model case id {case_id}")
            seen_cases.add(case_id)

            prod = exp.get("product") or (cand["products"][0] if len(cand.get("products", [])) == 1 else "")
            require(prod in cand.get("products", []) and prod in product_ids, f"invalid model product {prod!r}")
            snap = snaps[lbl]
            view = Mapped(snap, prefix, cand["layout"])
            require(all(d["files"][lbl][f] == v for f, v in view.archive.items()), "release model binding mismatch")
            for p_arc in view.archive:
                claimed_paths.add((lbl, p_arc))

            prepared = view.get(prefix + "/output/prepared.json")
            result = view.get(prefix + "/output/result.json")
            calc = view.get(prefix + "/calc_lcia.json")
            model_axis_specs.append(list(prepared["numeric"]["methodAxes"]))

            declarations = None
            val_path = exp.get("values")
            if val_path:
                require((lbl, val_path) not in used_values, "duplicate delivery values binding")
                used_values.add((lbl, val_path))
                claimed_paths.add((lbl, val_path))
                val_alias = ident("values-" + case_id)
                require(val_alias.casefold() not in used_aliases, f"values alias collision {val_alias}")
                used_aliases.add(val_alias.casefold())
                _, declarations = bind_values(
                    snap,
                    dict(label=lbl, sha=d["files"][lbl][val_path]),
                    val_path,
                    val_alias,
                    prepared["numeric"]["methodAxes"],
                )
                val_raw = evidence_blob(snap, val_path)
                val_file = val_alias + ".json"
                write_immutable_bytes(val_raw, stage_store.evidence_dir, val_file)
                documents[val_alias] = dict(
                    alias=val_alias,
                    file=val_file,
                    role="declaration",
                    sha256=sha(val_raw),
                    bytes=len(val_raw),
                    label=lbl,
                    source_path=val_path,
                    tidas_process=False,
                )

            dependencies = []
            for ref in exp.get("dependencies", []):
                name = ref["path"]
                require(name.startswith("runs/") and "/work/" in name, "dependency scope")
                h = Snapshot(cfg_stub, ref["label"]).files[name]
                checked(root / "trajectory" / "_files" / h, h)
                dependencies.append(h)

            root_links = [
                dict(
                    flow_uuid=x["flow"].split("@")[0],
                    flow_version=x["flow"].split("@")[1],
                    amount=x["amount"],
                    direction=x["direction"],
                )
                for x in cutoffs(prepared["model"])
            ]
            record = dict(
                case=case_id,
                amount=math.fsum(prepared["numeric"]["y"]),
                root_unlinked=root_links,
                cutoff_count=len(prepared["model"]["cutoffs"]),
                complete=result["completeLciaScores"],
                scores={v["id"]: v["amount"] for v in calc["items"]},
            )
            models.append(
                dict(
                    case=case_id,
                    product=prod,
                    label=lbl,
                    directory=prefix,
                    layout=cand["layout"],
                    stage=exp.get("stage", "cradle-to-grave"),
                    scenario=exp.get("scenario", "baseline"),
                    role=exp.get("role", "baseline"),
                    revision=exp.get("revision", lbl),
                    methods={a["id"]: a["id"] for a in prepared["numeric"]["methodAxes"]},
                    record=record,
                    declarations=declarations,
                    dependency_hashes=sorted(set(dependencies)),
                    assumption_hashes={
                        ident(k): sha(json.dumps(v, sort_keys=True, allow_nan=False).encode())
                        for k, v in exp.get("assumptions", {}).items()
                    },
                    input_digests=view.archive,
                )
            )

        # 2. Admit remaining non-deferred evidence documents (NEVER swallow digest/symlink errors!)
        seen_sha = {}
        for lbl, paths in rel_info["held"].items():
            for p in sorted(paths):
                if (lbl, p) not in claimed_paths:
                    reason = "self_eval_directory_isolated" if is_self_eval_path(p) else "isolated_by_path_role"
                    deferred.append(dict(label=lbl, path=p, reason=reason))

        for lbl, paths in rel_info["candidates"].items():
            snap = snaps[lbl]
            for path in sorted(paths):
                if (lbl, path) in claimed_paths:
                    continue
                if not _is_eligible_release_evidence_path(path):
                    deferred.append(dict(label=lbl, path=path, reason="ineligible_evidence_path_or_ext"))
                    continue
                # Digest verification MUST abort intake on any tampering or symlink!
                raw = evidence_blob(snap, path)
                require(d["files"][lbl][path] == sha(raw), f"release digest mismatch for {lbl}:{path}")
                doc_role = classify(dict(label=lbl, path=path), raw)
                if doc_role == "deferred":
                    deferred.append(dict(label=lbl, path=path, reason="production_opinion_isolated"))
                    continue
                h = sha(raw)
                if h in seen_sha:
                    documents[seen_sha[h]].setdefault("duplicate_paths", []).append(f"{lbl}:{path}")
                    continue
                alias = _make_alias(path, used_aliases)
                ext = PurePosixPath(path).suffix.lower()
                filename = alias + ext
                write_immutable_bytes(raw, stage_store.evidence_dir, filename)
                is_tidas = ext == ".json" and _is_tidas_process(raw)
                if is_tidas:
                    tidas_processes.append(alias)
                documents[alias] = dict(
                    alias=alias,
                    file=filename,
                    role=doc_role,
                    sha256=h,
                    bytes=len(raw),
                    label=lbl,
                    source_path=path,
                    tidas_process=is_tidas,
                )
                seen_sha[h] = alias

        # 3. Optional isolated read-only longitudinal history packet (earliest registered version -> target version)
        has_history = False
        timeline_labels = list(plan.get("timeline", []))
        history_lock = dict(d["lock"])
        history_versions = []
        history_gaps = []
        if include_history:
            ordered_vers, skipped_vers = _ordered_versions_up_to(versions, ver)
            if skipped_vers:
                history_gaps.append(f"存在非标准版本命名未纳入自动串联：{', '.join(skipped_vers)}。")
            merged_timeline = []
            merged_lock = {}
            label_version_map = {}
            target_tl_set = set(plan.get("timeline", []))
            for v_name in ordered_vers:
                if v_name == ver:
                    v_d = d
                    v_tl = list(plan.get("timeline", []))
                    v_lock = d["lock"]
                else:
                    v_entry = proj_root / project_name / "releases" / v_name / "delivery.json"
                    try:
                        _, v_d = pinned(v_entry, versions[v_name])
                        raw_v_tl = v_d.get("plan", {}).get("timeline")
                        v_tl = list(raw_v_tl or [])
                        v_lock = v_d.get("lock") or {}
                        require(isinstance(v_lock, dict), "invalid lock map")
                    except (ValueError, KeyError, TypeError, OSError) as exc:
                        history_gaps.append(f"早期版本 {v_name} 交付清单不可用或校验未通过（{exc}），已跳过。")
                        history_versions.append(dict(version=v_name, timeline=[], status="unavailable", note=str(exc)))
                        continue
                if not v_tl:
                    history_versions.append(dict(version=v_name, timeline=[], status="no_timeline"))
                    continue
                loaded_labels = []
                for lbl in v_tl:
                    lbl_sha = v_lock.get(lbl)
                    if not lbl_sha:
                        if v_name == ver:
                            require(False, f"missing lock entry for timeline snapshot {lbl}")
                        history_gaps.append(f"早期版本 {v_name} 快照 {lbl} 缺少指纹锁定，已跳过。")
                        continue
                    if v_name != ver and lbl not in target_tl_set and lbl in d["lock"] and d["lock"][lbl] != lbl_sha:
                        history_gaps.append(f"早期版本 {v_name} 快照 {lbl} 与目标版 {ver} 锁表存在同名指纹冲突，已跳过。")
                        continue
                    if lbl in merged_lock:
                        if merged_lock[lbl] == lbl_sha:
                            loaded_labels.append(lbl)
                        elif v_name == ver:
                            # Target release explicitly locks this label with a newer manifest SHA
                            history_gaps.append(f"早期快照 {lbl} 指纹与目标版 {ver} 不一致，已改按目标版锁定加载。")
                            merged_lock[lbl] = lbl_sha
                            label_version_map[lbl] = ver
                            if lbl in merged_timeline:
                                merged_timeline.remove(lbl)
                            merged_timeline.append(lbl)
                            loaded_labels.append(lbl)
                        else:
                            history_gaps.append(f"早期版本 {v_name} 快照 {lbl} 与前序版本存在指纹冲突，已跳过。")
                        continue
                    if v_name != ver:
                        try:
                            Snapshot(dict(project=str(root), lock={lbl: lbl_sha}), lbl, timeline=True).timeline_index()
                        except (ValueError, KeyError, TypeError, OSError) as exc:
                            history_gaps.append(f"早期版本 {v_name} 轨迹快照 {lbl} 不可读（{exc}），已跳过。")
                            continue
                    merged_lock[lbl] = lbl_sha
                    merged_timeline.append(lbl)
                    label_version_map.setdefault(lbl, v_name)
                    loaded_labels.append(lbl)
                history_versions.append(
                    dict(
                        version=v_name,
                        timeline=loaded_labels,
                        status="loaded" if loaded_labels else "unavailable",
                    )
                )
            if merged_timeline:
                # Never overwrite verified earlier timeline locks with unrelated target lock entries
                history_lock = dict(merged_lock)
                for k, v in d["lock"].items():
                    if k not in history_lock:
                        history_lock[k] = v
                try:
                    trace_cfg = dict(
                        project=str(root),
                        lock=history_lock,
                        timeline=merged_timeline,
                        trace_sources=[],
                    )
                    packet = timeline(trace_cfg)
                    timeline_labels = merged_timeline
                except ValueError as exc:
                    # If an earlier version's cross-snapshot version link is corrupt, fall back to target timeline cleanly
                    if set(merged_timeline) != target_tl_set and plan.get("timeline"):
                        history_gaps.append(f"早期版本跨快照链接校验未通过（{exc}），已回退仅加载目标版 {ver} 轨迹。")
                        timeline_labels = list(plan.get("timeline", []))
                        history_lock = dict(d["lock"])
                        trace_cfg = dict(
                            project=str(root),
                            lock=history_lock,
                            timeline=timeline_labels,
                            trace_sources=[],
                        )
                        packet = timeline(trace_cfg)
                    else:
                        raise
                for ev_ref, ev in packet.get("events", {}).items():
                    ev_lbl = ev_ref.rsplit(".e", 1)[0]
                    if not ev.get("version") and ev_lbl in label_version_map:
                        ev["version"] = label_version_map[ev_lbl]
                packet["versions"] = history_versions
                if history_gaps:
                    packet["history_gaps"] = history_gaps
                lim_parts = [p for p in (plan.get("timeline_limitation"), *history_gaps) if p]
                if lim_parts:
                    packet["limitation"] = "；".join(lim_parts)
                stage_store.save_history_packet(packet)
                has_history = True

        final_indicators = _normalize_indicators(
            indicators if indicators is not None else plan.get("indicators"),
            model_axis_specs,
        )
        final_claims = _normalize_declared_claims(
            declared_claims if declared_claims is not None else plan.get("declared_claims"),
            product_ids,
            ordered_product_ids,
            stage_store,
            documents,
        )

        intake = dict(
            schema=StudyStore.SCHEMA,
            evaluator_version=EVALUATOR_VERSION,
            id=study_id,
            source_mode="release",
            branch=final_branch,
            company=company,
            project_code=project_name,
            project_root=str(root),
            version=ver,
            title=f"{company} · 生命周期数据质量评测 ({ver})",
            release_sha256=expected_sha,
            lock=d["lock"],
            history_lock=history_lock,
            history_versions=history_versions,
            warnings=d.get("warnings", []),
            timeline_limitation="；".join(p for p in (plan.get("timeline_limitation"), *history_gaps) if p) or None,
            scope=plan.get("scope", ""),
            boundary=final_boundary,
            indicators=final_indicators,
            background_db=final_bg_db,
            period=plan.get("period", ""),
            products=products,
            declared_claims=final_claims,
            documents=documents,
            tidas_processes=tidas_processes,
            deferred=deferred,
            models=models,
            excluded_models=excluded_models,
            timeline=timeline_labels,
            has_history=has_history,
            protocol=dict(absolute_tolerance={}, relative_tolerance=1e-9),
            created_at=_utc_now(),
        )
        stage_store.save_intake(intake)
        os.rename(stage_store.path, final_store.path)
    return intake


def _walk_safe_files(root_dir):
    """Collect all regular files under root_dir, strictly rejecting any symlinks."""
    root = Path(root_dir)
    require(root.is_dir() and not root.is_symlink(), f"invalid source directory {root_dir}")
    root_resolved = root.resolve()
    files = []

    def visit(cur):
        for entry in sorted(cur.iterdir(), key=lambda p: p.name):
            require(not entry.is_symlink(), f"symlinked file or directory rejected: {entry}")
            if entry.name.startswith(".") or entry.name in ("__pycache__", "node_modules"):
                continue
            if entry.is_dir():
                visit(entry)
            elif entry.is_file():
                require(entry.resolve().is_relative_to(root_resolved), f"file escapes directory: {entry}")
                files.append(entry)

    visit(root)
    return files


def _detect_matrix_triplet(directory):
    """Detect native or flat layout safely using safe_resolve (rejecting symlinks)."""
    d = Path(directory)
    candidates = [
        ("native", ("output/prepared.json", "output/result.json", "calc_lcia.json")),
        ("flat", ("prepared.json", "result.json", "lcia_25.json")),
        ("flat", ("prepared.json", "result.json", "calc_lcia.json")),
        ("flat", ("prepared.json", "result.json", "lcia.json")),
    ]
    for layout, rels in candidates:
        resolved = []
        ok = True
        for r in rels:
            try:
                resolved.append(safe_resolve(d, r))
            except ValueError:
                ok = False
                break
        if ok:
            return layout, tuple(resolved)
    return None, None


def intake_directory(
    source_dir,
    *,
    study=None,
    company=None,
    title=None,
    base=None,
    branch=None,
    boundary=None,
    indicators=None,
    declared_claims=None,
    include_history=True,
):
    """Receive any frozen local LCA dataset folder atomically into a clean v7 study."""
    src = Path(source_dir)
    all_files = _walk_safe_files(src)
    manifest_path = src / "manifest.json"
    if manifest_path.exists():
        require(manifest_path.is_file() and not manifest_path.is_symlink(), "invalid manifest.json")
        manifest = read_json(manifest_path)
        require(isinstance(manifest, dict), "manifest.json must be a JSON object")
    else:
        manifest = {}

    comp = company or manifest.get("company") or src.name
    ver = manifest.get("version") or "v1"
    raw_digest = sha(
        json.dumps(
            [(p.relative_to(src).as_posix(), sha(p.read_bytes())) for p in all_files],
            ensure_ascii=False,
        ).encode()
    )
    study_id = ident(study or f"{_slug(comp, 'dataset', 40)}-{_slug(ver, 'v1', 20)}-{raw_digest[:8]}")
    final_store = StudyStore(study_id, base=base)
    require(not final_store.occupied(), f"study path already exists (v7 or legacy archive): {study_id}")
    _check_non_overlap(src, final_store.path)

    final_branch = _normalize_branch(branch if branch is not None else manifest.get("branch"), "external")
    final_boundary = _normalize_boundary(boundary if boundary is not None else manifest.get("boundary"), "cradle-to-grave")
    final_bg_db = _normalize_background_db(manifest.get("background_db"))

    # Resolve model specs first (auto-discover if omitted, strictly skipping self_eval/)
    model_specs = manifest.get("models")
    if model_specs is not None:
        require(isinstance(model_specs, list), "manifest.models must be a list")
    else:
        model_specs = []
        seen_dirs = set()
        for f in all_files:
            rel_f = f.relative_to(src).as_posix()
            if is_self_eval_path(rel_f):
                continue
            if f.name == "prepared.json":
                cand_dir = f.parent.parent if (f.parent != src and f.parent.name == "output") else f.parent
                if cand_dir not in seen_dirs:
                    layout, _ = _detect_matrix_triplet(cand_dir)
                    if layout:
                        seen_dirs.add(cand_dir)
                        rel_dir = cand_dir.relative_to(src).as_posix()
                        prod_id = _slug(cand_dir.name, "P1", 40) if cand_dir != src else "P1"
                        model_specs.append(dict(case=ident(f"m{len(model_specs)+1}"), product=prod_id, directory=rel_dir))

    # Normalize products BEFORE binding models so product IDs are validated strictly
    if "products" in manifest:
        products = _normalize_products(manifest["products"])
    elif model_specs:
        products = _normalize_products(
            [dict(id=p, name=p) for p in dict.fromkeys(m["product"] for m in model_specs)]
        )
    else:
        products = _normalize_products([dict(id="P1", name=comp)])
    ordered_product_ids = [p["id"] for p in products]
    product_ids = set(ordered_product_ids)

    final_store.base.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".stage-{study_id}-", dir=str(final_store.base)) as stage_root:
        os.chmod(stage_root, 0o700)
        stage_store = StudyStore(study_id, base=stage_root)
        stage_store.init_dirs()

        documents = {}
        deferred = []
        tidas_processes = []
        used_aliases = set()
        admitted_doc_files = set()
        claimed_model_files = set()
        used_values_files = set()
        models = []
        model_axis_specs = []
        seen_cases = set()
        for idx, m in enumerate(model_specs, 1):
            require(isinstance(m, dict), "each model spec must be an object")
            case_id = ident(m.get("case") or f"m{idx}")
            require(case_id not in seen_cases, f"duplicate model case id {case_id}")
            seen_cases.add(case_id)
            require(m.get("product") in product_ids, f"model {case_id} references undeclared product {m.get('product')!r}")
            rel_dir = m["directory"]
            require(not is_self_eval_path(rel_dir), f"self_eval model directory rejected: {rel_dir!r}")
            m_dir = safe_resolve_dir(src, rel_dir)
            layout, triplet = _detect_matrix_triplet(m_dir)
            require(layout is not None, f"incomplete or unsafe matrix triplet in {rel_dir}")
            dest_case = stage_store.models_dir / case_id
            dest_case.mkdir(mode=0o700, parents=True, exist_ok=False)
            canonical_names = ("prepared.json", "result.json", "calc_lcia.json")
            input_digests = {}
            for src_file, canon in zip(triplet, canonical_names):
                claimed_model_files.add(src_file.resolve())
                raw = src_file.read_bytes()
                write_immutable_bytes(raw, dest_case, canon)
                input_digests[canon] = sha(raw)
            prepared = read_json(dest_case / "prepared.json")
            result = read_json(dest_case / "result.json")
            calc_raw = read_json(dest_case / "calc_lcia.json")
            calc = {"items": calc_raw, "count": len(calc_raw)} if isinstance(calc_raw, list) else calc_raw
            model_axis_specs.append(list(prepared["numeric"]["methodAxes"]))

            declarations = None
            val_spec = m.get("values")
            values_path = None
            if val_spec is not None:
                _check_safe_rel_path(val_spec, "models.values")
                require(not is_self_eval_path(val_spec), f"self_eval path rejected in models.values: {val_spec!r}")
                require(val_spec.endswith(".json"), f"invalid values file {val_spec!r}")
                values_path = safe_resolve(src, val_spec)
            else:
                auto_val = m_dir / "values.json"
                if auto_val.exists() or auto_val.is_symlink():
                    values_path = safe_resolve(m_dir, "values.json")
            if values_path is not None:
                val_res = values_path.resolve()
                require(val_res not in used_values_files, "duplicate delivery values binding")
                used_values_files.add(val_res)
                val_rel = values_path.relative_to(src).as_posix()
                require(not is_self_eval_path(val_rel), f"self_eval path rejected in models.values: {val_rel!r}")
                claimed_model_files.add(val_res)
                admitted_doc_files.add(val_res)
                val_alias = ident("values-" + case_id)
                require(
                    val_alias.casefold() not in RESERVED_ALIASES and val_alias.casefold() not in used_aliases,
                    f"values alias collision {val_alias}",
                )
                used_aliases.add(val_alias.casefold())
                val_raw = values_path.read_bytes()
                declarations = _parse_values_declarations(val_raw, val_rel, val_alias, prepared["numeric"]["methodAxes"])
                val_file = val_alias + ".json"
                write_immutable_bytes(val_raw, stage_store.evidence_dir, val_file)
                documents[val_alias] = dict(
                    alias=val_alias,
                    file=val_file,
                    role="declaration",
                    sha256=sha(val_raw),
                    bytes=len(val_raw),
                    source_path=val_rel,
                    tidas_process=False,
                )

            root_links = [
                dict(
                    flow_uuid=x["flow"].split("@")[0],
                    flow_version=x["flow"].split("@")[1],
                    amount=x["amount"],
                    direction=x["direction"],
                )
                for x in cutoffs(prepared["model"])
            ]
            record = dict(
                case=case_id,
                amount=math.fsum(prepared["numeric"]["y"]),
                root_unlinked=root_links,
                cutoff_count=len(prepared["model"]["cutoffs"]),
                complete=result["completeLciaScores"],
                scores={v["id"]: v["amount"] for v in calc["items"]},
            )
            models.append(
                dict(
                    case=case_id,
                    product=m["product"],
                    directory=rel_dir,
                    layout=layout,
                    stage=m.get("stage", "cradle-to-grave"),
                    scenario=m.get("scenario", "baseline"),
                    role=m.get("role", "baseline"),
                    revision=m.get("revision", ver),
                    methods=m.get("methods") or {a["id"]: a["id"] for a in prepared["numeric"]["methodAxes"]},
                    record=record,
                    declarations=declarations,
                    input_digests=input_digests,
                )
            )

        # Optional local history events (supports both legacy single history/events.jsonl and multi-version v1->vN streams)
        history_files = set()
        history_events = {}
        history_statements = {}
        history_coverage = {}
        history_versions = []
        timeline_labels = []
        raw_hist = manifest.get("history")
        if raw_hist is not None:
            require(isinstance(raw_hist, dict), "manifest.history must be a JSON object")
        else:
            raw_hist = {}

        def _alloc_hist_label(base_label):
            cand = ident(base_label)
            n = 2
            while cand in history_coverage:
                cand = ident(f"{base_label}-{n}")
                n += 1
            return cand

        def _ingest_local_stream(lbl, ev_path, notes_list=None, ver_tag=None):
            lbl = ident(lbl)
            require(lbl not in history_coverage, f"duplicate history version label {lbl}")
            timeline_labels.append(lbl)
            count = 0
            human_count = 0
            ts_list = []
            if ev_path is not None:
                history_files.add(ev_path.resolve())
                for row_num, line in enumerate(ev_path.read_text(encoding="utf-8-sig").splitlines(), 1):
                    if not line.strip():
                        continue
                    ev = json.loads(line)
                    require(isinstance(ev, dict), f"history {lbl} line {row_num} must be a JSON object")
                    ref = f"{lbl}.e{row_num}"
                    raw_ev_meta = ev.get("evidence")
                    ev_meta = {}
                    if isinstance(raw_ev_meta, dict):
                        for ek in ("action", "status", "exit_code", "output", "command", "path", "targets", "files"):
                            if ek in raw_ev_meta:
                                ev_meta[ek] = raw_ev_meta[ek]
                    elif (ev.get("tool") or ev.get("call")) and ev.get("output"):
                        ev_meta = {
                            k: v
                            for k, v in (
                                ("action", ev.get("action") or ("solve" if ev.get("tool") in ("solve", "run", "execute") else None)),
                                ("status", ev.get("status")),
                                ("exit_code", ev.get("exit_code")),
                                ("output", ev.get("output")),
                            )
                            if v is not None
                        }
                    actor = infer_actor(ev)
                    is_human = is_human_event(ev)
                    if is_human:
                        human_count += 1
                    at_val = ev.get("at")
                    if at_val:
                        ts_list.append(str(at_val))
                    ev_ver = ev.get("version") or ver_tag
                    history_events[ref] = dict(
                        row=row_num,
                        at=at_val,
                        kind=ev.get("kind") or ev.get("event") or "note",
                        actor=actor,
                        human_in_the_loop=is_human,
                        version=ev_ver,
                        stage=ev.get("stage"),
                        session=ev.get("session") or "main",
                        text=ev.get("text") or "",
                        tool=ev.get("tool"),
                        call=ev.get("call"),
                        turn=ev.get("turn"),
                        evidence=ev_meta,
                        source_line=row_num,
                        duplicates=[],
                    )
                    count += 1
            for j, note in enumerate(notes_list or [], 1):
                history_statements[f"{lbl}.h{j}"] = (
                    note if isinstance(note, dict) else dict(topic="note", statement=str(note), claimed_by_author=True)
                )
            earliest_at, latest_at = _timestamp_bounds(ts_list)
            history_coverage[lbl] = dict(
                type="local_history",
                version=ver_tag or lbl,
                recorded_events=count,
                visible_events=count,
                human_events=human_count,
            )
            history_versions.append(
                dict(
                    version=ver_tag or lbl,
                    timeline=[lbl],
                    status="loaded",
                    events=count,
                    human_events=human_count,
                    earliest=earliest_at,
                    latest=latest_at,
                )
            )

        raw_versions = raw_hist.get("versions") if include_history else None
        if not include_history:
            pass
        elif raw_versions is not None:
            require("events" not in raw_hist, "manifest.history cannot specify both versions and events")
            require(isinstance(raw_versions, list) and raw_versions, "manifest.history.versions must be a non-empty list")
            for idx_v, vspec in enumerate(raw_versions, 1):
                require(isinstance(vspec, dict), "each manifest.history.versions entry must be an object")
                lbl = ident(vspec.get("label") or vspec.get("version") or f"v{idx_v}")
                v_ev_rel = vspec.get("events")
                if v_ev_rel is not None:
                    _check_safe_rel_path(v_ev_rel, "history.versions.events")
                    require(not is_self_eval_path(v_ev_rel), f"self_eval path rejected in history.versions.events: {v_ev_rel!r}")
                v_ev_path = safe_resolve(src, v_ev_rel) if v_ev_rel is not None else None
                v_notes = vspec.get("notes", [])
                require(isinstance(v_notes, list), f"manifest.history.versions[{lbl}].notes must be a list")
                require(v_ev_path is not None or bool(v_notes), f"manifest.history.versions[{lbl}] must provide events or notes")
                _ingest_local_stream(lbl, v_ev_path, v_notes, ver_tag=vspec.get("version") or lbl)
            if raw_hist.get("notes") is not None:
                require(isinstance(raw_hist["notes"], list), "manifest.history.notes must be a list")
                last_lbl = timeline_labels[-1]
                base_n = sum(1 for k in history_statements if k.startswith(last_lbl + ".h"))
                for j, note in enumerate(raw_hist["notes"], base_n + 1):
                    history_statements[f"{last_lbl}.h{j}"] = (
                        note if isinstance(note, dict) else dict(topic="note", statement=str(note), claimed_by_author=True)
                    )
        else:
            explicit_hist_rel = raw_hist.get("events")
            sub_event_files = []
            if explicit_hist_rel is None:
                for f in all_files:
                    rp = f.relative_to(src).parts
                    if is_self_eval_path(f.relative_to(src).as_posix()):
                        continue
                    if len(rp) == 3 and rp[0] == "history" and rp[2] == "events.jsonl":
                        sub_event_files.append((rp[1], f))
                sub_event_files.sort(key=lambda item: _natural_label_key(item[0]))
            if sub_event_files:
                for sub_name, ev_f in sub_event_files:
                    lbl = _alloc_hist_label(_slug(sub_name, "v", 40))
                    _ingest_local_stream(lbl, ev_f, ver_tag=sub_name)
                raw_notes = raw_hist.get("notes", [])
                require(isinstance(raw_notes, list), "manifest.history.notes must be a list")
                if (src / "history" / "events.jsonl").exists():
                    root_ev = safe_resolve(src, "history/events.jsonl")
                    root_lbl = _alloc_hist_label("h_root" if "h1" in history_coverage else "h1")
                    _ingest_local_stream(root_lbl, root_ev, notes_list=raw_notes)
                elif raw_notes:
                    last_lbl = timeline_labels[-1]
                    for j, note in enumerate(raw_notes, 1):
                        history_statements[f"{last_lbl}.h{j}"] = (
                            note if isinstance(note, dict) else dict(topic="note", statement=str(note), claimed_by_author=True)
                        )
            else:
                hist_path = None
                if explicit_hist_rel is not None:
                    _check_safe_rel_path(explicit_hist_rel, "history.events")
                    require(not is_self_eval_path(explicit_hist_rel), f"self_eval path rejected in history.events: {explicit_hist_rel!r}")
                    hist_path = safe_resolve(src, explicit_hist_rel)
                elif (src / "history" / "events.jsonl").exists():
                    hist_path = safe_resolve(src, "history/events.jsonl")
                raw_notes = raw_hist.get("notes", [])
                require(isinstance(raw_notes, list), "manifest.history.notes must be a list")
                if hist_path is not None or raw_notes:
                    _ingest_local_stream("h1", hist_path, notes_list=raw_notes, ver_tag=None)

        # Admit evidence documents
        explicit_docs = manifest.get("documents")
        require(explicit_docs is None or isinstance(explicit_docs, dict), "manifest.documents must be an object")

        def admit_one(file_path, forced_alias=None, rel_override=None):
            admitted_doc_files.add(file_path.resolve())
            rel = rel_override or file_path.relative_to(src).as_posix()
            ext = file_path.suffix.lower()
            if ext in SCRIPT_EXTS:
                deferred.append(dict(path=rel, reason="executable_script_excluded_from_evidence"))
                return
            if ext not in ALLOWED_EVIDENCE_EXTS:
                deferred.append(dict(path=rel, reason=f"unsupported_extension_{ext}"))
                return
            raw = file_path.read_bytes()
            doc_role = classify(dict(path=rel), raw)
            if doc_role == "deferred":
                deferred.append(dict(path=rel, reason="opinion_or_self_assessment_isolated"))
                return
            if forced_alias is not None:
                alias = ident(forced_alias)
                require(alias.casefold() not in RESERVED_ALIASES, f"reserved document alias {alias}")
                require(alias.casefold() not in used_aliases, f"duplicate document alias {alias}")
                used_aliases.add(alias.casefold())
            else:
                alias = _make_alias(rel, used_aliases)
            filename = alias + ext
            write_immutable_bytes(raw, stage_store.evidence_dir, filename)
            is_tidas = ext == ".json" and _is_tidas_process(raw)
            if is_tidas:
                tidas_processes.append(alias)
            documents[alias] = dict(
                alias=alias,
                file=filename,
                role=doc_role,
                sha256=sha(raw),
                bytes=len(raw),
                source_path=rel,
                tidas_process=is_tidas,
            )

        if explicit_docs is not None:
            for alias, rel in explicit_docs.items():
                require(isinstance(rel, str) and not any(p.startswith(".") for p in PurePosixPath(rel).parts), f"unsafe doc path {rel!r}")
                require(not is_self_eval_path(rel), f"self_eval path rejected in manifest.documents: {rel!r}")
                target = safe_resolve(src, rel)
                admit_one(target, forced_alias=alias, rel_override=rel)
            # Still record any discovered self_eval/ files transparently in deferred
            for f in all_files:
                rel = f.relative_to(src).as_posix()
                if is_self_eval_path(rel):
                    deferred.append(dict(path=rel, reason="self_eval_directory_isolated"))
        else:
            for f in all_files:
                res_f = f.resolve()
                rel = f.relative_to(src).as_posix()
                if is_self_eval_path(rel):
                    deferred.append(dict(path=rel, reason="self_eval_directory_isolated"))
                    continue
                if res_f == manifest_path.resolve() or res_f in claimed_model_files or res_f in history_files:
                    continue
                if f.relative_to(src).parts[0] == "history":
                    continue
                admit_one(f)

        # Admit non-events text/JSON files inside history/ as SHA-pinned local history handles (for human meeting notes/logs)
        local_hist_exts = {".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".toml"}
        history_handles = {}
        used_hist_aliases = set(used_aliases)
        for f in (all_files if include_history else []):
            rel_parts = f.relative_to(src).parts
            res_f = f.resolve()
            if rel_parts[0] != "history" or res_f in history_files or res_f in claimed_model_files or res_f in admitted_doc_files:
                continue
            rel = f.relative_to(src).as_posix()
            if is_self_eval_path(rel):
                if not any(d.get("path") == rel for d in deferred):
                    deferred.append(dict(path=rel, reason="self_eval_directory_isolated"))
                continue
            ext = f.suffix.lower()
            if ext not in local_hist_exts or ext in SCRIPT_EXTS:
                continue
            raw = f.read_bytes()
            if classify(dict(path=rel), raw) == "deferred":
                deferred.append(dict(path=rel, reason="opinion_or_self_assessment_isolated"))
                continue
            h_alias = _make_alias(rel, used_hist_aliases)
            local_fname = f"handle-{h_alias}{ext}"
            write_immutable_bytes(raw, stage_store.history_dir, local_fname)
            h_desc = dict(
                path=rel,
                local_file=local_fname,
                sha256=sha(raw),
                bytes=len(raw),
                lines=len(raw.splitlines()),
                role="history_doc",
            )
            if len(rel_parts) >= 3:
                h_desc["label"] = rel_parts[1]
            history_handles[h_alias] = h_desc

        raw_session_sha = raw_hist.get("raw_session_sha256")
        if raw_session_sha is not None:
            if isinstance(raw_session_sha, str):
                require(
                    bool(raw_session_sha.strip()),
                    "manifest.history.raw_session_sha256 must be a non-empty string or non-empty mapping of strings",
                )
                raw_session_sha = raw_session_sha.strip()
            elif isinstance(raw_session_sha, dict):
                require(
                    bool(raw_session_sha)
                    and all(
                        isinstance(k, str) and bool(k.strip()) and isinstance(v, str) and bool(v.strip())
                        for k, v in raw_session_sha.items()
                    ),
                    "manifest.history.raw_session_sha256 must be a non-empty string or non-empty mapping of strings",
                )
                norm_sha_map = {k.strip(): v.strip() for k, v in raw_session_sha.items()}
                require(
                    len(norm_sha_map) == len(raw_session_sha),
                    "duplicate keys in manifest.history.raw_session_sha256",
                )
                raw_session_sha = norm_sha_map
            else:
                require(
                    False,
                    "manifest.history.raw_session_sha256 must be a non-empty string or non-empty mapping of strings",
                )

        has_history = False
        if include_history and (history_events or history_statements or history_handles or raw_session_sha):
            if not history_coverage:
                timeline_labels = ["h1"]
                history_coverage = dict(
                    h1=dict(type="local_history", version=ver, recorded_events=0, visible_events=0, human_events=0)
                )
            packet = dict(
                schema="lca-visible/3",
                aliases={},
                coverage=history_coverage,
                versions=history_versions,
                events=history_events,
                statements=history_statements,
                handles=history_handles,
                sessions={},
                changes=[],
            )
            if raw_hist.get("limitation"):
                packet["limitation"] = raw_hist["limitation"]
            if raw_session_sha is not None:
                packet["raw_session_sha256"] = raw_session_sha
            stage_store.save_history_packet(packet)
            has_history = True

        final_indicators = _normalize_indicators(
            indicators if indicators is not None else manifest.get("indicators"),
            model_axis_specs,
        )
        final_claims = _normalize_declared_claims(
            declared_claims if declared_claims is not None else manifest.get("declared_claims"),
            product_ids,
            ordered_product_ids,
            stage_store,
            documents,
        )

        intake = dict(
            schema=StudyStore.SCHEMA,
            evaluator_version=EVALUATOR_VERSION,
            id=study_id,
            source_mode="directory",
            branch=final_branch,
            company=comp,
            project_root=str(src.resolve()),
            version=ver,
            title=title or manifest.get("title") or f"{comp} · 生命周期数据质量评测 ({ver})",
            release_sha256=raw_digest,
            source_schema=manifest.get("schema").strip() if isinstance(manifest.get("schema"), str) and manifest.get("schema").strip() else None,
            source_release_sha256=manifest.get("release_sha256").strip() if isinstance(manifest.get("release_sha256"), str) and manifest.get("release_sha256").strip() else None,
            warnings=[],
            timeline_limitation=raw_hist.get("limitation"),
            scope=manifest.get("scope", ""),
            boundary=final_boundary,
            indicators=final_indicators,
            background_db=final_bg_db,
            period=manifest.get("period", ""),
            products=products,
            declared_claims=final_claims,
            documents=documents,
            tidas_processes=tidas_processes,
            deferred=deferred,
            models=models,
            excluded_models=[],
            timeline=timeline_labels if has_history else [],
            history_versions=history_versions if has_history else [],
            has_history=has_history,
            protocol=manifest.get("protocol") or dict(absolute_tolerance={}, relative_tolerance=1e-9),
            created_at=_utc_now(),
        )
        stage_store.save_intake(intake)
        os.rename(stage_store.path, final_store.path)
    return intake
