"""Portable path resolution, SHA-256 helpers, and migrated research-asset compatibility.

Supports seamless resolution of historical `workspace://tiangong-lca-research/...`,
`repo://...`, `workspace://...`, and enterprise-relative locators after unifying
research assets into `.local/benchmarks/` (or `TIANGONG_LCA_BENCHMARKS_DIR`).
"""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_VERSION_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")

RUNS_SCHEMA = "lca-research-runs/1"
BAE_SCHEMA = "lca-research-bae/1"
SCRIPTS_SCHEMA = "lca-research-scripts/1"

ALLOWED_BAE_STATUSES = (
    "established",
    "bounded_or_conditional",
    "refuted",
    "open_uncertainty",
)
ALLOWED_CHALLENGE_STATUSES = (
    "confirmed",
    "resolved_in_later_eval",
    "under_review",
    "withdrawn",
)
OBSERVABLE_CONDITION_FIELDS = (
    "material_existence",
    "tool_and_capability_access",
    "producer_actual_usage",
    "trace_observability",
)


def require(cond: Any, message: str) -> None:
    if not cond:
        raise ValueError(message)


def is_valid_sha256(val: Any) -> bool:
    return isinstance(val, str) and bool(_SHA256_RE.match(val))


def is_valid_version_token(val: Any) -> bool:
    return isinstance(val, str) and bool(_VERSION_TOKEN_RE.match(val)) and ".." not in val


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"non-standard JSON numeric constant rejected: {token!r}")


def strict_json_loads(text: str) -> Any:
    return json.loads(text, parse_constant=_reject_json_constant)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_no_symlink_target(path: Path) -> None:
    p = Path(path)
    require(not p.is_symlink(), f"symlink rejected: {p}")


def safe_subpath(base: Path, rel: str) -> Path:
    """Resolve `rel` under `base` while rejecting absolute paths, `..`, and any symlink."""
    require(isinstance(rel, str) and bool(rel.strip()), f"invalid empty relative path: {rel!r}")
    require("\\" not in rel, f"backslash rejected in portable path: {rel!r}")
    posix = PurePosixPath(rel.strip())
    require(not posix.is_absolute(), f"absolute path rejected inside subpath: {rel!r}")
    parts = [pt for pt in posix.parts if pt not in ("", ".")]
    require(bool(parts) and all(pt != ".." for pt in parts), f"path traversal rejected: {rel!r}")

    base_path = Path(base)
    require(not base_path.is_symlink(), f"symlinked base directory rejected: {base_path}")
    cur = base_path
    for pt in parts:
        cur = cur / pt
        require(not cur.is_symlink(), f"symlink component rejected: {cur}")
    res_base = base_path.resolve()
    res_cur = cur.resolve()
    require(res_cur.is_relative_to(res_base), f"path escapes base directory: {rel!r}")
    return cur


def sha256_file(path: Path) -> str:
    p = Path(path)
    require(not p.is_symlink() and p.is_file(), f"expected regular non-symlink file: {p}")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json_sha256(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return sha256_bytes(payload.encode("utf-8"))


def sha256_directory_tree(
    root: Path, *, ignore_names: Tuple[str, ...] = (".DS_Store", "__pycache__")
) -> Tuple[str, Dict[str, str]]:
    base = Path(root)
    require(not base.is_symlink() and base.is_dir(), f"expected regular non-symlink directory: {base}")
    base_res = base.resolve()
    file_hashes: Dict[str, str] = {}

    def walk(cur: Path) -> None:
        for entry in sorted(cur.iterdir(), key=lambda p: p.name):
            require(not entry.is_symlink(), f"symlink rejected inside pinned directory: {entry}")
            if entry.name in ignore_names or entry.name.startswith("."):
                continue
            if entry.is_dir():
                walk(entry)
            elif entry.is_file():
                require(entry.resolve().is_relative_to(base_res), f"path escapes directory: {entry}")
                rel = entry.relative_to(base).as_posix()
                file_hashes[rel] = sha256_file(entry)

    walk(base)
    return canonical_json_sha256(sorted(file_hashes.items())), file_hashes


def read_json(path: Path) -> Any:
    p = Path(path)
    require(not p.is_symlink() and p.is_file(), f"missing or symlink JSON file: {p}")
    return strict_json_loads(p.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso_utc(ts: str) -> datetime:
    """Parse an ISO-8601 timestamp with explicit timezone into UTC datetime."""
    require(isinstance(ts, str) and bool(ts.strip()), f"invalid empty timestamp: {ts!r}")
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    require(dt.tzinfo is not None, f"timestamp must include timezone (UTC/offset): {ts!r}")
    return dt.astimezone(timezone.utc)


def _check_no_path_overlap(target: Path, protected: Sequence[Path]) -> None:
    t_res = target.resolve()
    for raw in protected:
        if raw is None:
            continue
        p_res = Path(raw).resolve()
        require(
            t_res != p_res and not t_res.is_relative_to(p_res) and not p_res.is_relative_to(t_res),
            f"output path overlaps protected path: {target} <-> {raw}",
        )


def guard_output_dir(
    out_dir: Path,
    *,
    marker_file: str,
    force: bool = False,
    protected_paths: Sequence[Path] = (),
) -> Path:
    """Protect existing non-empty directories and input trees from accidental deletion.

    - Refuses symlinked targets and targets overlapping any protected input/parent/child path.
    - Refuses non-empty existing directories that do NOT contain `marker_file`, even with `force=True`.
    - Refuses existing marker-owned directories unless `force=True` is explicitly passed.
    """
    target = Path(out_dir)
    check_no_symlink_target(target)
    _check_no_path_overlap(target, protected_paths)
    if target.exists():
        require(target.is_dir(), f"output path exists and is not a directory: {target}")
        if any(target.iterdir()):
            marker = target / marker_file
            require(
                marker.is_file() and not marker.is_symlink(),
                f"refusing to overwrite existing non-empty directory without {marker_file!r}: {target}",
            )
            require(force, f"refusing to overwrite existing output directory {target} without force=True")
    return target


def guard_output_file(
    path: Path,
    *,
    force: bool = False,
    forbidden_parents: Sequence[Path] = (),
) -> Path:
    """Protect existing files and forbidden parent directories from silent overwrite."""
    target = Path(path)
    check_no_symlink_target(target)
    _check_no_path_overlap(target, forbidden_parents)
    if target.exists():
        require(target.is_file(), f"output file path exists and is not a regular file: {target}")
        require(force, f"refusing to overwrite existing file {target} without force=True")
    return target


def _make_tree_writable(root: Path) -> None:
    for cur, dirs, files in os.walk(root):
        cp = Path(cur)
        try:
            os.chmod(cp, stat.S_IRWXU)
        except OSError:
            pass
        for name in files:
            fp = cp / name
            if not fp.is_symlink():
                try:
                    os.chmod(fp, stat.S_IRUSR | stat.S_IWUSR)
                except OSError:
                    pass


def atomic_replace_dir(
    stage_dir: Path,
    target_dir: Path,
    *,
    marker_file: str,
    force: bool = False,
    protected_paths: Sequence[Path] = (),
) -> None:
    """Atomically publish a validated staging directory to `target_dir` without risking existing assets."""
    target = guard_output_dir(target_dir, marker_file=marker_file, force=force, protected_paths=protected_paths)
    target.parent.mkdir(parents=True, exist_ok=True)
    backup: Optional[Path] = None
    if target.exists():
        _make_tree_writable(target)
        backup = stage_dir.parent / ".replaced_old"
        os.rename(target, backup)
    try:
        try:
            os.chmod(stage_dir, 0o755)
        except OSError:
            pass
        os.rename(stage_dir, target)
    except Exception:
        if backup is not None and backup.exists() and not target.exists():
            os.rename(backup, target)
        raise
    if backup is not None and backup.exists():
        shutil.rmtree(backup, ignore_errors=True)


def eval_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_workspace_root(workspace_root: Optional[Path] = None) -> Path:
    if workspace_root is not None:
        return Path(workspace_root).resolve()
    env_val = os.environ.get("TIANGONG_WORKSPACE_ROOT")
    if env_val and env_val.strip():
        return Path(env_val.strip()).expanduser().resolve()
    return eval_repo_root().parent.resolve()


def default_benchmarks_root(benchmarks_root: Optional[Path] = None) -> Path:
    if benchmarks_root is not None:
        return Path(benchmarks_root).resolve()
    env_val = os.environ.get("TIANGONG_LCA_BENCHMARKS_DIR")
    if env_val and env_val.strip():
        return Path(env_val.strip()).expanduser().resolve()
    return (eval_repo_root() / ".local" / "benchmarks").resolve()


def resolve_portable_path(
    raw: str,
    *,
    enterprise_dir: Path,
    workspace_root: Optional[Path] = None,
    benchmarks_root: Optional[Path] = None,
    allow_absolute: bool = False,
) -> Path:
    """Resolve portable references while staying backward-compatible with `tiangong-lca-research`."""
    require(isinstance(raw, str) and bool(raw.strip()), f"invalid empty path: {raw!r}")
    wroot = default_workspace_root(workspace_root)
    broot = default_benchmarks_root(benchmarks_root)
    text = raw.strip()

    if text.startswith("workspace://"):
        rel = text[len("workspace://"):].lstrip("/")
        if rel.startswith("tiangong-lca-research/"):
            sub = rel[len("tiangong-lca-research/"):]
            if broot.is_dir():
                migrated = safe_subpath(broot, sub)
                if migrated.exists():
                    return migrated
        return safe_subpath(wroot, rel)

    if text.startswith("repo://"):
        rel = text[len("repo://"):].lstrip("/")
        if broot.is_dir():
            cand = safe_subpath(broot, rel)
            if cand.exists():
                return cand
        legacy = wroot / "tiangong-lca-research"
        if legacy.is_dir():
            cand = safe_subpath(legacy, rel)
            if cand.exists():
                return cand
        return safe_subpath(broot if broot.is_dir() else eval_repo_root(), rel)

    p = Path(text)
    if p.is_absolute():
        require(allow_absolute, f"absolute path rejected in portable reference: {raw!r}")
        check_no_symlink_target(p)
        return p
    return safe_subpath(enterprise_dir, text)


def _check_nonempty_str(val: Any, label: str, errors: List[str]) -> None:
    if not isinstance(val, str) or not val.strip():
        errors.append(f"{label} must be a non-empty string")


def _validate_local_ref(ref: str, enterprise_dir: Path, errors: List[str], label: str) -> None:
    if not isinstance(ref, str) or not ref.strip():
        errors.append(f"{label}: empty evidence ref")
        return
    if ref.startswith("case://") or ref.startswith("script://"):
        rel = ref.split("://", 1)[1].split("#", 1)[0]
        base = enterprise_dir / ("cases" if ref.startswith("case://") else "scripts")
        try:
            target = safe_subpath(base, rel)
        except ValueError as exc:
            errors.append(f"{label}: invalid local ref ({ref}): {exc}")
            return
        if not target.is_file():
            errors.append(f"{label}: referenced local file missing ({ref})")


def validate_bae_compat(bae_path: Path, *, enterprise_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Validate migrated `lca-research-bae/1` ledger structure and local evidence links."""
    path = Path(bae_path)
    check_no_symlink_target(path)
    ent_dir = Path(enterprise_dir) if enterprise_dir is not None else path.parent.parent
    doc = read_json(path)
    errors: List[str] = []
    warnings: List[str] = []

    if not isinstance(doc, dict):
        return {"ok": False, "path": str(path), "errors": ["BAE document must be a JSON object"], "warnings": []}
    if doc.get("schema") != BAE_SCHEMA:
        errors.append(f"schema must be {BAE_SCHEMA!r}, got {doc.get('schema')!r}")
    _check_nonempty_str(doc.get("enterprise"), "enterprise", errors)
    ver = doc.get("version")
    if not is_valid_version_token(ver):
        errors.append(f"version must be a safe version token, got {ver!r}")

    parent_ver = doc.get("parent_version")
    if parent_ver is not None:
        if not is_valid_version_token(parent_ver) or parent_ver == ver:
            errors.append(f"invalid parent_version: {parent_ver!r}")
        else:
            parent_file = safe_subpath(path.parent, f"bae-{parent_ver}.json")
            if not parent_file.is_file():
                errors.append(f"parent_version {parent_ver!r} declared but {parent_file.name} not found")

    items = doc.get("items")
    if not isinstance(items, list):
        errors.append("items must be a list")
        items = []

    seen_ids: Set[str] = set()
    for idx, item in enumerate(items):
        lbl = f"items[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{lbl} must be an object")
            continue
        iid = item.get("id")
        _check_nonempty_str(iid, f"{lbl}.id", errors)
        if isinstance(iid, str):
            if iid in seen_ids:
                errors.append(f"duplicate item id: {iid}")
            seen_ids.add(iid)
        _check_nonempty_str(item.get("title"), f"{lbl}.title", errors)
        _check_nonempty_str(item.get("question"), f"{lbl}.question", errors)
        status = item.get("status")
        if status not in ALLOWED_BAE_STATUSES:
            errors.append(f"{lbl}.status invalid: {status!r}")
        _check_nonempty_str(item.get("current_understanding"), f"{lbl}.current_understanding", errors)
        refs = item.get("evidence_refs", [])
        if not isinstance(refs, list):
            errors.append(f"{lbl}.evidence_refs must be a list")
        else:
            if status in ("established", "refuted") and not refs:
                errors.append(f"{lbl} ({iid}): status={status!r} requires at least one evidence_ref")
            for r in refs:
                _validate_local_ref(r, ent_dir, errors, f"{lbl}({iid})")
        for j_idx, jdg in enumerate(item.get("judgments") or []):
            jlbl = f"{lbl}.judgments[{j_idx}]"
            if not isinstance(jdg, dict):
                errors.append(f"{jlbl} must be an object")
                continue
            conds = jdg.get("conditions")
            if isinstance(conds, dict):
                unknown_c = set(conds) - set(OBSERVABLE_CONDITION_FIELDS)
                if unknown_c:
                    errors.append(f"{jlbl}.conditions has unknown fields: {sorted(unknown_c)}")

    for idx, ch in enumerate(doc.get("eval_challenges") or []):
        clbl = f"eval_challenges[{idx}]"
        if not isinstance(ch, dict):
            errors.append(f"{clbl} must be an object")
            continue
        if ch.get("status") not in ALLOWED_CHALLENGE_STATUSES:
            errors.append(f"{clbl}.status invalid: {ch.get('status')!r}")
        crefs = ch.get("evidence_refs", [])
        if not isinstance(crefs, list) or not crefs:
            errors.append(f"{clbl}: requires non-empty evidence_refs")
        else:
            for r in crefs:
                _validate_local_ref(r, ent_dir, errors, clbl)

    return {
        "ok": len(errors) == 0,
        "path": str(path.resolve()),
        "enterprise": doc.get("enterprise"),
        "version": ver,
        "item_count": len(items),
        "eval_challenge_count": len(doc.get("eval_challenges") or []),
        "errors": errors,
        "warnings": warnings,
    }


def verify_runs_compat(
    enterprise_dir: Path,
    *,
    workspace_root: Optional[Path] = None,
    benchmarks_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verify SHA-256 digests and cross-repo bindings in migrated `runs.json`."""
    ent_dir = Path(enterprise_dir)
    check_no_symlink_target(ent_dir)
    wroot = default_workspace_root(workspace_root)
    broot = default_benchmarks_root(benchmarks_root)
    doc = read_json(safe_subpath(ent_dir, "runs.json"))
    require(doc.get("schema") == RUNS_SCHEMA, f"invalid runs.json schema: {doc.get('schema')!r}")

    errors: List[str] = []
    missing_local: List[str] = []
    verified = 0
    for run in doc.get("runs", []):
        rid = str(run.get("run_id") or "")
        mode = run.get("mode", "delivery-pkg")
        r_issues: List[str] = []
        r_missing: List[str] = []

        delivery = run.get("delivery") or {}
        if delivery.get("path"):
            dpath = resolve_portable_path(
                delivery["path"], enterprise_dir=ent_dir, workspace_root=wroot, benchmarks_root=broot
            )
            if not dpath.exists():
                r_missing.append(f"delivery:{delivery['path']}")
            elif mode == "delivery-pkg":
                m_sha = sha256_file(safe_subpath(dpath, "manifest.json"))
                t_sha, _ = sha256_directory_tree(dpath)
                if m_sha != delivery.get("manifest_sha256"):
                    r_issues.append("delivery_manifest_sha256_mismatch")
                if t_sha != delivery.get("tree_sha256"):
                    r_issues.append("delivery_tree_sha256_mismatch")
            else:
                if sha256_file(dpath) != delivery.get("delivery_sha256"):
                    r_issues.append("release_delivery_sha256_mismatch")

        eval_rep = run.get("eval_report") or {}
        if eval_rep.get("path"):
            epath = resolve_portable_path(
                eval_rep["path"], enterprise_dir=ent_dir, workspace_root=wroot, benchmarks_root=broot
            )
            if not epath.exists():
                r_missing.append(f"eval_report:{eval_rep['path']}")
            else:
                mpath = safe_subpath(epath, "manifest.json")
                if sha256_file(mpath) != eval_rep.get("manifest_sha256"):
                    r_issues.append("eval_manifest_sha256_mismatch")
                manifest = read_json(mpath)
                for rel, exp in sorted((manifest.get("outputs") or {}).items()):
                    tp = safe_subpath(epath, rel)
                    if not tp.is_file() or sha256_file(tp) != exp:
                        r_issues.append(f"eval_output_mismatch:{rel}")

        if r_issues:
            errors.extend(f"{rid}:{x}" for x in r_issues)
        elif r_missing:
            missing_local.extend(f"{rid}:{x}" for x in r_missing)
        else:
            verified += 1

    return {
        "enterprise": doc.get("enterprise"),
        "ok": len(errors) == 0,
        "all_present_locally": len(errors) == 0 and len(missing_local) == 0,
        "verified_count": verified,
        "total_runs": len(doc.get("runs", [])),
        "errors": errors,
        "missing_local": missing_local,
    }


def run_enterprise_scripts_compat(
    enterprise_dir: Path,
    *,
    workspace_root: Optional[Path] = None,
    benchmarks_root: Optional[Path] = None,
    timeout_sec: int = 120,
) -> Dict[str, Any]:
    """Verify SHA-256 and execute migrated enterprise replay scripts cleanly."""
    ent_dir = Path(enterprise_dir)
    check_no_symlink_target(ent_dir)
    wroot = default_workspace_root(workspace_root)
    broot = default_benchmarks_root(benchmarks_root)
    scripts_dir = safe_subpath(ent_dir, "scripts")
    doc = read_json(safe_subpath(scripts_dir, "manifest.json"))
    require(doc.get("schema") == SCRIPTS_SCHEMA, f"invalid scripts manifest schema: {doc.get('schema')!r}")

    results: List[Dict[str, Any]] = []
    all_ok = True
    for entry in doc.get("scripts", []):
        sid = str(entry.get("id") or "")
        script_path = safe_subpath(scripts_dir, entry["script"])
        actual_sha = sha256_file(script_path)
        if actual_sha != entry.get("sha256"):
            all_ok = False
            results.append({"id": sid, "status": "sha256_mismatch"})
            continue

        missing_deps = []
        for req_ref in entry.get("requires_paths", []):
            target = resolve_portable_path(
                req_ref, enterprise_dir=ent_dir, workspace_root=wroot, benchmarks_root=broot
            )
            if not target.exists():
                missing_deps.append(req_ref)
        if missing_deps:
            results.append({"id": sid, "status": "skipped_missing_local_dependency", "missing": missing_deps})
            continue

        fmt_ctx = {
            "workspace_root": str(wroot),
            "enterprise_dir": str(ent_dir.resolve()),
            "scripts_dir": str(scripts_dir.resolve()),
        }
        raw_args = [str(a).format(**fmt_ctx) for a in entry.get("args", [])]
        env = dict(os.environ)
        env["TIANGONG_WORKSPACE_ROOT"] = str(wroot)
        env["TIANGONG_LCA_BENCHMARKS_DIR"] = str(broot)
        t0 = time.monotonic()
        proc = subprocess.run(
            [sys.executable, "-B", str(script_path.resolve()), *raw_args],
            cwd=str(scripts_dir.resolve()),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        missing_anchors = [s for s in entry.get("expected_substrings", []) if s not in combined]
        ok = proc.returncode == int(entry.get("expected_exit_code", 0)) and not missing_anchors
        if not ok:
            all_ok = False
        results.append(
            {
                "id": sid,
                "status": "passed" if ok else "failed",
                "elapsed_sec": round(time.monotonic() - t0, 3),
                "missing_anchors": missing_anchors,
                "stderr_preview": (proc.stderr or "")[:400] if not ok else "",
            }
        )

    return {
        "enterprise": doc.get("enterprise"),
        "ok": all_ok,
        "passed": sum(1 for r in results if r["status"] == "passed"),
        "failed": sum(1 for r in results if r["status"] == "failed"),
        "results": results,
    }


def _extract_ref_path(ref: str) -> str:
    base = ref.strip().split("#", 1)[0].split(" (", 1)[0].strip()
    return base.lstrip("./")


def _validate_refs_in_manifest(refs: List[str], visible_rels: Set[str], label: str) -> None:
    for r in refs:
        require(isinstance(r, str) and bool(r.strip()), f"{label}: empty ref")
        rp = _extract_ref_path(r)
        matched = rp in visible_rels or any(v.startswith(rp.rstrip("/") + "/") for v in visible_rels)
        require(matched, f"{label}: cited ref not found in view_manifest: {r!r}")
