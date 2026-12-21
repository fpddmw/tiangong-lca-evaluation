"""Zero-dependency environment and .env path configuration for the v7 LCA evaluation workbench.

Resolution precedence for all configurable roots:
  1. Explicit CLI flag / function argument (`--projects`, `--base`)
  2. Process environment variables (`TIANGONG_LCA_*`, alias `LCA_*`)
  3. Local `.env` file at repository root (Git-ignored; relative paths resolved from repo root)
  4. Safe built-in default (zero hardcoded external repo names)
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS_ENV_KEYS = ("TIANGONG_LCA_PROJECTS_DIR", "LCA_PROJECTS_DIR")
STUDIES_ENV_KEYS = ("TIANGONG_LCA_STUDIES_DIR", "LCA_STUDIES_DIR")


def read_dotenv_value(env_path, keys):
    """Read the first matching key from a local non-symlink .env file."""
    path = Path(env_path)
    if not path.is_file() or path.is_symlink():
        return None
    found = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        if k in keys and v:
            found[k] = v
    for k in keys:
        if k in found:
            return found[k]
    return None


def _resolve_env_or_dotenv_path(keys, *, root=ROOT, env=None):
    base_root = Path(root)
    env_map = os.environ if env is None else env
    raw = next((env_map.get(k, "").strip() for k in keys if env_map.get(k, "").strip()), None)
    if not raw:
        raw = read_dotenv_value(base_root / ".env", keys)
    if not raw:
        return None
    candidate = Path(raw).expanduser()
    return candidate if candidate.is_absolute() else (base_root / candidate)


def resolve_studies_base(base=None, *, root=ROOT, env=None, default_base=None):
    """Resolve studies storage directory: --base > TIANGONG_LCA_STUDIES_DIR > .env > .local/studies."""
    base_root = Path(root)
    if base is not None:
        return Path(base).expanduser()
    configured = _resolve_env_or_dotenv_path(STUDIES_ENV_KEYS, root=base_root, env=env)
    if configured is not None:
        return configured
    return Path(default_base) if default_base is not None else (base_root / ".local" / "studies")


def resolve_projects_root(projects=None, *, root=ROOT, env=None):
    """Resolve production projects root: --projects > TIANGONG_LCA_PROJECTS_DIR > .env > unique sibling discovery."""
    base_root = Path(root)
    if projects is not None:
        return Path(projects).expanduser()
    configured = _resolve_env_or_dotenv_path(PROJECTS_ENV_KEYS, root=base_root, env=env)
    if configured is not None:
        return configured

    # Zero-hardcode fallback: discover a unique sibling repo containing projects/.release-index
    parent = base_root.parent
    candidates = []
    if parent.is_dir():
        for sibling in sorted(parent.iterdir()):
            if sibling == base_root or sibling.is_symlink() or not sibling.is_dir():
                continue
            proj = sibling / "projects"
            idx = proj / ".release-index"
            if proj.is_dir() and not proj.is_symlink() and idx.is_dir() and not idx.is_symlink():
                candidates.append(proj)
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        names = ", ".join(p.parent.name for p in candidates)
        raise ValueError(
            f"发现多个包含 projects/.release-index 的相邻仓库 ({names})，请通过环境变量 "
            "TIANGONG_LCA_PROJECTS_DIR、本仓 .env 或 --projects 明确指定生产仓 projects 目录"
        )
    raise ValueError(
        "未配置生产仓 projects 目录：请通过环境变量 TIANGONG_LCA_PROJECTS_DIR（或 LCA_PROJECTS_DIR）、"
        "本仓 .env 或 --projects 指定"
    )
