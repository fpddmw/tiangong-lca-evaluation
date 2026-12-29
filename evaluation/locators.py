"""Read-only JSON/CSV/XLSX/PDF/text locator validation and extraction."""

import csv
import ctypes
import errno as _errno
import hashlib
import json
import logging
import os
import re
import sys
import tempfile
from pathlib import Path, PurePosixPath

from .frozen import require
from .native import number

_CLONE_NOFOLLOW = 0x0001
_CLONE_FALLBACK_ERRNOS = frozenset(
    {
        _errno.EXDEV,
        _errno.ENOTSUP,
        getattr(_errno, "EOPNOTSUPP", _errno.ENOTSUP),
        _errno.ENOSYS,
        _errno.EPERM,
        _errno.EACCES,
        _errno.EINVAL,
    }
)
_DARWIN_CLONEFILE = None
if sys.platform == "darwin":
    try:
        _libc = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
        _libc.clonefile.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
        _libc.clonefile.restype = ctypes.c_int
        _DARWIN_CLONEFILE = _libc.clonefile
    except OSError:
        _DARWIN_CLONEFILE = None


def encode(data, *, compact=False):
    if compact:
        return (json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def read_json(path):
    return json.loads(Path(path).read_bytes())


def write_json(path, data, *, compact=False):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        os.chmod(tmp, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(encode(data, compact=compact))
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return path


def sha256_path(path):
    """Stream SHA-256 hex digest of a regular non-symlink file without loading it all into RAM."""
    p = Path(path)
    require(not p.is_symlink() and p.is_file(), f"expected regular non-symlink file: {p}")
    h = hashlib.sha256()
    with p.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def clone_or_copy_file(src, dst, *, mode=0o600):
    """Create a new regular non-symlink file at `dst` with identical content to `src`.

    On macOS APFS volumes, uses copy-on-write `clonefile(CLONE_NOFOLLOW)` for near-zero disk
    overhead while preserving independent inodes, full non-symlink safety, and strict O_EXCL
    semantics (refuses to overwrite existing `dst`). Falls back to chunked atomic byte copy
    on other platforms or across volumes.
    """
    src_p, dst_p = Path(src), Path(dst)
    require(not src_p.is_symlink() and src_p.is_file(), f"expected regular non-symlink source file: {src_p}")
    require(not dst_p.exists() and not dst_p.is_symlink(), f"refusing to overwrite existing destination file: {dst_p}")
    dst_p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)

    if _DARWIN_CLONEFILE is not None:
        ctypes.set_errno(0)
        rc = _DARWIN_CLONEFILE(os.fsencode(src_p), os.fsencode(dst_p), ctypes.c_uint32(_CLONE_NOFOLLOW))
        if rc == 0:
            if mode is not None:
                os.chmod(dst_p, mode)
            return dst_p
        err = ctypes.get_errno()
        if err == _errno.EEXIST:
            raise ValueError(f"refusing to overwrite existing destination file: {dst_p}")
        if err not in _CLONE_FALLBACK_ERRNOS:
            raise OSError(err, os.strerror(err), str(src_p), None, str(dst_p))

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    file_mode = 0o600 if mode is None else mode
    try:
        fd = os.open(dst_p, flags, file_mode)
    except FileExistsError as exc:
        raise ValueError(f"refusing to overwrite existing destination file: {dst_p}") from exc
    try:
        with os.fdopen(fd, "wb") as out_h, src_p.open("rb") as in_h:
            while True:
                chunk = in_h.read(1024 * 1024)
                if not chunk:
                    break
                out_h.write(chunk)
        if mode is not None:
            os.chmod(dst_p, mode)
    except Exception:
        dst_p.unlink(missing_ok=True)
        raise
    return dst_p


def copy_tree_cloned(src_dir, dst_dir, *, preserve_symlinks=False):
    """Clone a directory tree using APFS CoW `clone_or_copy_file` for regular files."""
    src_root, dst_root = Path(src_dir), Path(dst_dir)
    require(src_root.is_dir() and not src_root.is_symlink(), f"invalid source directory: {src_root}")
    require(not dst_root.exists() and not dst_root.is_symlink(), f"destination already exists: {dst_root}")
    dst_root.mkdir(mode=0o700, parents=True, exist_ok=False)
    for cur, dirs, files in os.walk(src_root, followlinks=False):
        cur_p = Path(cur)
        rel_dir = cur_p.relative_to(src_root)
        target_dir = dst_root / rel_dir
        target_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        for d in list(dirs):
            dp = cur_p / d
            if dp.is_symlink():
                if preserve_symlinks:
                    os.symlink(os.readlink(dp), target_dir / d)
                    dirs.remove(d)
                else:
                    raise ValueError(f"symlink directory rejected: {dp}")
            else:
                (target_dir / d).mkdir(mode=0o700, parents=True, exist_ok=True)
        for fn in files:
            fp = cur_p / fn
            dst_f = target_dir / fn
            if fp.is_symlink():
                if preserve_symlinks:
                    os.symlink(os.readlink(fp), dst_f)
                else:
                    raise ValueError(f"symlink file rejected: {fp}")
            else:
                st_mode = fp.stat().st_mode & 0o777
                clone_or_copy_file(fp, dst_f, mode=st_mode)
    return dst_root


def _valid_array_index(token):
    """RFC 6901 array index: '0' or ASCII non-zero digit followed by ASCII digits."""
    return token == "0" or (token.isascii() and token.isdigit() and not token.startswith("0"))


def lookup(obj, suffix):
    """Resolve an RFC 6901 JSON Pointer prefixed with '#/' (with '#/' returning the root object)."""
    require(isinstance(suffix, str) and suffix.startswith("#/"), "expected JSON pointer")
    if suffix == "#/":
        return obj
    for token in suffix[2:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(obj, list):
            require(_valid_array_index(key), "invalid RFC 6901 array index " + key)
            idx = int(key)
            require(0 <= idx < len(obj), "array index out of range " + suffix)
            obj = obj[idx]
        else:
            require(isinstance(obj, dict) and key in obj, "missing JSON pointer " + suffix)
            obj = obj[key]
    return obj


def safe_resolve(root, rel_file):
    """Resolve rel_file strictly under root, forbidding absolute paths, '..', and symlinks."""
    require(root is not None, "missing evidence root directory")
    require(isinstance(rel_file, str) and rel_file.strip(), "missing relative source filename")
    rel = PurePosixPath(rel_file)
    require(
        not rel.is_absolute()
        and not Path(rel_file).is_absolute()
        and ".." not in rel.parts
        and rel.parts
        and not any(p in ("", ".") for p in rel.parts),
        f"unsafe source path {rel_file}",
    )
    base = Path(root)
    require(base.is_dir() and not base.is_symlink(), "invalid or symlinked evidence root")
    base_resolved = base.resolve()
    cur = base
    for part in rel.parts:
        cur = cur / part
        require(not cur.is_symlink(), f"symlinked path component {part}")
    resolved = cur.resolve()
    require(resolved.is_relative_to(base_resolved), f"source escapes root {rel_file}")
    require(cur.is_file(), f"missing source file {rel_file}")
    return cur


def safe_resolve_dir(root, rel_dir):
    """Resolve rel_dir strictly under root (allowing '' or '.' as root), forbidding '..', symlinks, and hidden parts."""
    require(root is not None, "missing root directory")
    base = Path(root)
    require(base.is_dir() and not base.is_symlink(), "invalid or symlinked root directory")
    if rel_dir in ("", "."):
        return base
    require(isinstance(rel_dir, str) and rel_dir.strip(), "invalid directory path")
    rel = PurePosixPath(rel_dir)
    require(
        not rel.is_absolute()
        and not Path(rel_dir).is_absolute()
        and ".." not in rel.parts
        and rel.parts
        and not any(p in ("", ".") or p.startswith(".") for p in rel.parts),
        f"unsafe directory path {rel_dir}",
    )
    base_resolved = base.resolve()
    cur = base
    for part in rel.parts:
        cur = cur / part
        require(not cur.is_symlink(), f"symlinked directory component {part}")
    resolved = cur.resolve()
    require(resolved.is_relative_to(base_resolved), f"directory escapes root {rel_dir}")
    require(cur.is_dir(), f"missing directory {rel_dir}")
    return cur


def _decode_file_text(path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _read_text_lines(path, alias=None, cache=None):
    key = ("lines", alias or str(path))
    if cache is not None and key in cache:
        return cache[key]
    lines = _decode_file_text(path).splitlines()
    if cache is not None:
        cache[key] = lines
    return lines


def _read_csv_rows(path, alias=None, cache=None):
    key = ("csv", alias or str(path))
    if cache is not None and key in cache:
        return cache[key]
    rows = list(csv.reader(_decode_file_text(path).splitlines()))
    if cache is not None:
        cache[key] = rows
    return rows


def _read_json_cached(path, alias=None, cache=None):
    key = ("json", alias or str(path))
    if cache is not None and key in cache:
        return cache[key]
    obj = read_json(path)
    if cache is not None:
        cache[key] = obj
    return obj


def _extract(alias, pos, info, root, cache=None):
    """Validate and return the value at alias#pos in one consistent pass."""
    require(isinstance(pos, str) and pos.strip(), "empty locator selector")
    source = safe_resolve(root, info["file"])
    suffix = source.suffix.lower()
    if suffix == ".json" and pos.startswith("/"):
        return lookup(_read_json_cached(source, alias, cache), "#" + pos)
    if suffix in (".jpg", ".jpeg", ".png", ".webp"):
        require(pos == "image", "use alias#image")
        return dict(image=info["file"], sha256=info.get("sha256"))
    if suffix == ".xlsx":
        import openpyxl

        match = re.fullmatch(r"(.+)!([A-Z]{1,3})([1-9][0-9]*)", pos)
        require(match, "expected Sheet!A1")
        book = openpyxl.load_workbook(source, read_only=True, data_only=True, keep_links=False)
        try:
            require(match[1] in book.sheetnames, "missing sheet " + match[1])
            val = book[match[1]][match[2] + match[3]].value
            require(val is not None and not (isinstance(val, str) and not val.strip()), "missing cell value")
            return val
        finally:
            book.close()
    if suffix == ".csv" and "!" in pos:
        row, column = pos.split("!", 1)
        require(re.fullmatch(r"L?[1-9][0-9]*", row) and int(row.lstrip("L")) > 1, "expected L2!column")
        target = int(row.lstrip("L"))
        records = _read_csv_rows(source, alias, cache)
        header = records[0] if records else []
        require(header.count(column) == 1, "missing or ambiguous column " + column)
        require(target <= len(records), f"CSV row outside file {alias} (file has {len(records)} rows)")
        cells = records[target - 1]
        require(len(cells) == len(header) and cells[header.index(column)].strip(), "missing CSV value")
        raw = cells[header.index(column)]
        try:
            return number(float(raw))
        except ValueError:
            return raw
    if suffix == ".pdf":
        match = re.fullmatch(r"(?:page=)?([1-9][0-9]*)", pos)
        require(match, "invalid PDF locator " + alias + "#" + pos)
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError

        try:
            pages = PdfReader(source).pages
            idx = int(match[1])
            require(idx <= len(pages), f"page outside evidence {alias} (file has {len(pages)} pages)")
            return pages[idx - 1].extract_text()
        except PyPdfError as exc:
            raise ValueError(f"unreadable PDF evidence {alias}#{pos}: {exc}") from exc
    match = re.fullmatch(r"L?([1-9][0-9]*)(?:-L?([1-9][0-9]*))?", pos)
    require(match, "invalid source locator " + alias + "#" + pos)
    start = int(match[1])
    end = int(match[2] or start)
    require(start <= end, "reversed line range")
    require(suffix in (".txt", ".json", ".md", ".csv", ".py", ".yaml", ".yml", ".toml"), "unsupported text format")
    lines = _read_text_lines(source, alias, cache)
    require(end <= len(lines), f"line outside evidence {alias} (file has {len(lines)} lines)")
    return lines[start - 1] if end == start else "\n".join(lines[start - 1 : end])


def validate_locator(alias, pos, info, root, cache=None):
    """Validate that alias#pos resolves to a real, non-empty location inside root."""
    _extract(alias, pos, info, root, cache)


def read_locator(root, docs, ref, cache=None):
    """Read the exact value/excerpt at alias#pos from authorized docs."""
    require(isinstance(ref, str) and "#" in ref, "use an authorized source locator: " + str(ref))
    alias, _, pos = ref.partition("#")
    require(alias in docs and pos, "use an authorized source locator: " + str(ref))
    return _extract(alias, pos, docs[alias], root, cache)
