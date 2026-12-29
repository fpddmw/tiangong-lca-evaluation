"""File access, digests, timestamps and atomic output for Layer 3."""

import hashlib
import json
import os
import re
import shutil
import stat
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, List, Optional, Sequence, Set

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def require(cond: Any, message: str) -> None:
    if not cond:
        raise ValueError(message)


def is_valid_sha256(val: Any) -> bool:
    return isinstance(val, str) and bool(_SHA256_RE.match(val))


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


def _extract_ref_path(ref: str) -> str:
    base = ref.strip().split("#", 1)[0].split(" (", 1)[0].strip()
    return base.lstrip("./")


def _validate_refs_in_manifest(refs: List[str], visible_rels: Set[str], label: str) -> None:
    for r in refs:
        require(isinstance(r, str) and bool(r.strip()), f"{label}: empty ref")
        rp = _extract_ref_path(r)
        matched = rp in visible_rels or any(v.startswith(rp.rstrip("/") + "/") for v in visible_rels)
        require(matched, f"{label}: cited ref not found in view_manifest: {r!r}")
