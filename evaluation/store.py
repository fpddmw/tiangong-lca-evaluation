"""Minimal local study storage, immutable versioned snapshots, and read-only legacy archive access.

All writes stay strictly under .local/studies/<study_id> with 0700/0600 permissions.
Never scans .local/studies/ or mutates historical archives.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .config import resolve_studies_base
from .frozen import require, sha
from .inputs import digest, ident
from .locators import read_json, read_locator, safe_resolve, validate_locator, write_json

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = ROOT / ".local" / "studies"
BASE = DEFAULT_BASE


def _resolved_base(base=None):
    if base is not None:
        return Path(base).expanduser()
    if BASE != DEFAULT_BASE:
        return Path(BASE)
    return resolve_studies_base(None, root=ROOT, default_base=DEFAULT_BASE)


def _utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _safe_study_dir(study_id, base=None):
    key = ident(study_id)
    root = _resolved_base(base)
    if root == DEFAULT_BASE:
        require(not root.parent.is_symlink(), "symlinked .local directory")
    require(not root.is_symlink(), "symlinked studies root")
    path = root / key
    require(not path.is_symlink(), "symlinked study directory")
    return path


def write_immutable_bytes(src_bytes, dest_dir, filename):
    """Write immutable bytes atomically with O_EXCL|O_NOFOLLOW and 0600 mode (no dangling symlink or perm race)."""
    dest = Path(dest_dir)
    require(dest.is_dir() and not dest.is_symlink(), f"invalid destination directory {dest_dir}")
    require(
        isinstance(filename, str)
        and filename.strip()
        and Path(filename).name == filename
        and "/" not in filename
        and "\\" not in filename,
        f"unsafe filename {filename!r}",
    )
    target = dest / filename
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(target, flags, 0o600)
    except FileExistsError as exc:
        raise ValueError(f"duplicate evidence filename {filename}") from exc
    with os.fdopen(fd, "wb") as handle:
        handle.write(src_bytes)
    return target


class StudyStore:
    """Clean, versioned local workspace for a single v7 LCA evaluation study."""

    SCHEMA = "lca-eval-study/7"
    LEGACY_SCHEMAS = frozenset({"lca-eval-study/6"})

    def __init__(self, study_id, *, base=None):
        self.id = ident(study_id)
        self.base = _resolved_base(base)
        self.path = _safe_study_dir(self.id, self.base)

    @property
    def evidence_dir(self):
        return self.path / "evidence"

    @property
    def models_dir(self):
        return self.path / "models"

    @property
    def scripts_dir(self):
        return self.path / "scripts"

    @property
    def history_dir(self):
        return self.path / "history"

    @property
    def versions_dir(self):
        return self.path / "versions"

    @property
    def reports_dir(self):
        return self.path / "report"

    def exists(self):
        return (self.path / "intake.json").is_file() and not (self.path / "intake.json").is_symlink()

    def occupied(self):
        """True if ANY directory, file, or symlink (including legacy v5 archive) exists at self.path."""
        return self.path.exists() or self.path.is_symlink()

    def init_dirs(self):
        self.base.mkdir(mode=0o700, parents=True, exist_ok=True)
        for sub in (
            self.path,
            self.evidence_dir,
            self.models_dir,
            self.scripts_dir,
            self.history_dir,
            self.versions_dir,
            self.reports_dir,
        ):
            require(not sub.is_symlink(), f"symlinked study subdirectory {sub.name}")
            sub.mkdir(mode=0o700, parents=True, exist_ok=True)

    def save_intake(self, intake):
        require(intake.get("schema") == self.SCHEMA and intake.get("id") == self.id, "invalid v7 intake")
        self.init_dirs()
        return write_json(self.path / "intake.json", intake)

    def load_intake(self):
        p = self.path / "intake.json"
        if not p.is_file() and (self.path / "lock.json").is_file():
            require(
                False,
                f"study {self.id} is a legacy v5 archive (lock.json); use archive for read-only inspection or run a fresh v7 intake",
            )
        require(p.is_file() and not p.is_symlink(), f"study {self.id} not initialized (missing intake.json)")
        data = read_json(p)
        schema = data.get("schema")
        if schema in self.LEGACY_SCHEMAS:
            require(
                False,
                f"study {self.id} is a legacy {schema} archive; use archive for read-only inspection or run a fresh v7 intake",
            )
        require(
            schema == self.SCHEMA,
            f"study {self.id} has schema {schema!r} (expected {self.SCHEMA}); use archive for legacy inspection or run a fresh v7 intake",
        )
        return data

    def save_baseline(self, baseline):
        return write_json(self.path / "baseline.json", baseline)

    def load_baseline(self):
        p = self.path / "baseline.json"
        require(p.is_file() and not p.is_symlink(), f"baseline not run for study {self.id}")
        return read_json(p)

    def has_baseline(self):
        p = self.path / "baseline.json"
        return p.is_file() and not p.is_symlink()

    def save_history_packet(self, packet):
        require(not self.history_dir.is_symlink(), "symlinked history directory")
        self.history_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        return write_json(self.history_dir / "packet.json", packet)

    def load_history_packet(self):
        p = self.history_dir / "packet.json"
        if not p.is_file():
            return None
        require(not p.is_symlink(), "symlinked history packet")
        return read_json(p)

    def _save_versioned(self, kind, payload):
        require(not self.versions_dir.is_symlink(), "symlinked versions directory")
        self.versions_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        fp = digest(payload)
        stamp = _utc_stamp()
        archive_path = self.versions_dir / f"{kind}-{stamp}-{fp[:8]}.json"
        write_json(archive_path, payload)
        current_path = self.path / f"{kind}.json"
        write_json(current_path, payload)
        return dict(path=str(current_path), snapshot=str(archive_path), sha256=fp)

    def save_evaluation(self, payload):
        return self._save_versioned("evaluation", payload)

    def load_evaluation(self):
        p = self.path / "evaluation.json"
        if not p.is_file():
            return None
        require(not p.is_symlink(), "symlinked evaluation.json")
        return read_json(p)

    def save_decisions(self, payload):
        return self._save_versioned("decisions", payload)

    def load_decisions(self):
        p = self.path / "decisions.json"
        if not p.is_file():
            return None
        require(not p.is_symlink(), "symlinked decisions.json")
        return read_json(p)

    def read_evidence(self, ref, cache=None, *, intake=None):
        inv = self.load_intake() if intake is None else intake
        return read_locator(self.evidence_dir, inv["documents"], ref, cache)

    def validate_evidence_ref(self, ref, cache=None, *, intake=None):
        inv = self.load_intake() if intake is None else intake
        require(isinstance(ref, str) and "#" in ref, f"invalid evidence locator {ref!r}")
        alias, _, pos = ref.partition("#")
        require(alias in inv["documents"] and pos, f"unknown evidence alias in {ref!r}")
        validate_locator(alias, pos, inv["documents"][alias], self.evidence_dir, cache)

    def register_script(self, spec):
        """Record an independent reviewer/Agent Python script and its JSON result with SHA-256 provenance."""
        intake = self.load_intake()
        sid = ident(spec["id"])
        require(isinstance(spec.get("title"), str) and spec["title"].strip(), "script title required")
        require(isinstance(spec.get("basis"), str) and spec["basis"].strip(), "script basis required")
        require(isinstance(spec.get("reproduce"), str) and spec["reproduce"].strip(), "reproduce command required")
        refs = spec.get("refs", [])
        require(isinstance(refs, list) and refs, "script requires at least one source locator in refs")
        prods = spec.get("products", [])
        require(isinstance(prods, list), "script products must be a list")
        valid_products = {p["id"] for p in intake["products"]}
        require(set(prods) <= valid_products, "script references unknown product")
        cache = {}
        for ref in refs:
            self.validate_evidence_ref(ref, cache, intake=intake)
        script_path = safe_resolve(self.scripts_dir, spec["script"])
        result_path = safe_resolve(self.scripts_dir, spec["result"])
        script_sha = sha(script_path.read_bytes())
        # Hash and parse from the exact same bytes (prevents TOCTOU)
        result_raw = result_path.read_bytes()
        result_sha = sha(result_raw)
        result_data = json.loads(result_raw)
        entry = dict(
            id=sid,
            title=spec["title"],
            basis=spec["basis"],
            reproduce=spec["reproduce"],
            script=spec["script"],
            script_sha256=script_sha,
            result=spec["result"],
            result_sha256=result_sha,
            refs=refs,
            products=prods,
            recorded_at=_utc_stamp(),
            summary=spec.get("summary", ""),
            outputs=result_data,
        )
        index_path = self.scripts_dir / "index.json"
        if index_path.exists():
            require(not index_path.is_symlink(), "symlinked scripts index")
            index = read_json(index_path)
        else:
            index = {}
        index[sid] = entry
        write_json(index_path, index)
        return entry

    def load_scripts(self):
        index_path = self.scripts_dir / "index.json"
        if not index_path.is_file():
            return {}
        require(not index_path.is_symlink(), "symlinked scripts index")
        return read_json(index_path)

    def verify_evidence_integrity(self):
        """Verify every pinned file under evidence/ still matches its intake SHA-256."""
        intake = self.load_intake()
        for alias, doc in intake["documents"].items():
            path = safe_resolve(self.evidence_dir, doc["file"])
            actual = sha(path.read_bytes())
            require(actual == doc["sha256"], f"evidence tampered for {alias} ({doc['file']})")
        return True


def _safe_list_names(directory, *, dirs_only=False):
    if not directory.exists():
        return []
    require(directory.is_dir() and not directory.is_symlink(), f"symlinked archive directory {directory.name}")
    names = []
    for p in sorted(directory.iterdir(), key=lambda x: x.name):
        require(not p.is_symlink(), f"symlinked archive entry {p.name}")
        if (dirs_only and p.is_dir()) or (not dirs_only and p.is_file()):
            names.append(p.name)
    return names


def archive_view(study_id, *, base=None):
    """Read-only inspection of a v7 study or historical v6/v5 study without mutating files."""
    path = _safe_study_dir(study_id, base)
    require(path.is_dir(), f"study directory not found: {study_id}")
    intake_p = path / "intake.json"
    if intake_p.exists():
        require(intake_p.is_file() and not intake_p.is_symlink(), "symlinked intake.json")
        intake = read_json(intake_p)
        schema = intake.get("schema", "lca-eval-study/6")
        is_legacy_v6 = schema == "lca-eval-study/6"
        view = dict(
            schema=schema,
            id=study_id,
            title=intake.get("title", ""),
            company=intake.get("company", ""),
            version=intake.get("version", ""),
            evaluator_version=intake.get("evaluator_version"),
            source_mode=intake.get("source_mode", ""),
            branch=intake.get("branch"),
            boundary=intake.get("boundary"),
            indicators=intake.get("indicators", []),
            declared_claims=len(intake.get("declared_claims", [])),
            products=[p["id"] for p in intake.get("products", [])],
            documents=len(intake.get("documents", {})),
            models=len(intake.get("models", [])),
            has_baseline=(path / "baseline.json").is_file() and not (path / "baseline.json").is_symlink(),
            has_evaluation=(path / "evaluation.json").is_file() and not (path / "evaluation.json").is_symlink(),
            has_decisions=(path / "decisions.json").is_file() and not (path / "decisions.json").is_symlink(),
            versions=_safe_list_names(path / "versions", dirs_only=False),
            reports=_safe_list_names(path / "report", dirs_only=True),
            readonly_legacy=schema != StudyStore.SCHEMA,
        )
        if is_legacy_v6:
            view["note"] = "只读历史归档（v6，旧 L1–L4 体系）。本工作台不改写旧研究，新评请另立研究代号执行 v7 接收。"
        elif schema != StudyStore.SCHEMA:
            view["note"] = f"只读历史归档（{schema}）。本工作台不改写旧研究，新评请另立研究代号执行 v7 接收。"
        return view
    # Read-only legacy v5 archive view
    lock_p = path / "lock.json"
    require(lock_p.is_file() and not lock_p.is_symlink(), f"unrecognized study format in {study_id}")
    lock = read_json(lock_p)
    inv_dir = path / "inventory"
    inv = {}
    if inv_dir.exists():
        require(inv_dir.is_dir() and not inv_dir.is_symlink(), "symlinked legacy inventory dir")
        inv_p = inv_dir / "index.json"
        if inv_p.exists():
            require(inv_p.is_file() and not inv_p.is_symlink(), "symlinked legacy inventory index")
            inv = read_json(inv_p)
    return dict(
        schema="legacy-v5-readonly",
        id=study_id,
        title=lock.get("title", ""),
        release_sha256=lock.get("release_sha256"),
        products=[p["id"] for p in inv.get("products", [])] if isinstance(inv.get("products"), list) else [],
        documents=len(inv.get("documents", {})) if isinstance(inv.get("documents"), dict) else 0,
        reports=_safe_list_names(path / "report", dirs_only=True),
        readonly_legacy=True,
        note="只读历史归档（v5）。本工作台不改写旧研究，新评请另立研究代号。",
    )
