"""Identity masking, protected scientific terms, and preservation checks for anonymous views."""

import csv
import io
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Sequence, Set, Tuple

from .io_compat import check_no_symlink_target, read_json

_ALWAYS_PROTECTED_UNITS = frozenset({"kg", "g", "t", "l", "h", "s", "co2", "co2e", "ch4", "n2o", "item", "unit", "pef", "epa", "ilcd", "iso", "gb", "gbcfp", "ghg", "epd", "cn", "tidas", "gwp", "gwp100", "ef3.1", "ef3.1-25"})
_CASE_SENSITIVE_UNITS = frozenset({"m", "m2", "m3", "cm", "mm", "km", "mg", "ml", "tkm", "hr", "min", "kw", "mw", "kwh", "mwh", "mj", "gj", "kj", "j"})
_UNIT_STANDARD_CASINGS = frozenset({"kW", "MW", "kWh", "MWh", "MJ", "GJ", "kJ", "mL", "L"})
_CAPABILITY_ANCHOR_IDS = frozenset({"M1", "M2", "M3", "M4", "M5", "M6"})
_VIEW_STRUCTURAL_TOKENS = frozenset({
    "report", "aspects", "decisions", "overview", "l2_overview", "manifest", "view_manifest",
    "commission", "record", "evidence_index", "remediation_backlog", "products", "models",
    "claims", "facts", "notes", "tables", "evidence", "history", "summary", "readme", "index",
    "questions", "scripts", "baseline", "intake", "audit", "standards", "boundary", "coverage",
    "status", "kind", "direction", "id", "unit", "units", "process", "processes", "flow", "flows",
    "method", "methods", "result", "results", "table", "data", "metadata", "config", "schema",
    "version", "versions", "log", "logs", "diff", "check", "verify",
})

_UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
_HOST_PATH_RE = re.compile(r"(/(?:Users|home|private/var|var/folders)/[^\s\"'<>|)\]]+|[A-Za-z]:\\[^\s\"'<>|)\]]+)")


def _tokens_from_mapping(mdoc: Dict[str, Any], extra: Sequence[str] = ()) -> Tuple[List[str], List[str]]:
    rid = mdoc.get("real_identity") or {}
    auto_toks = list(rid.get("auto_identity_tokens") or [])
    exp_toks = list(rid.get("explicit_identity_tokens") or []) + list(extra)
    if not auto_toks and not exp_toks:
        exp_toks = list(rid.get("redacted_identity_tokens") or [])
    return auto_toks, exp_toks


def _is_protected_token(tok: str, *, explicit: bool = False) -> bool:
    t = tok.strip()
    if not t or _UUID_RE.match(t):
        return True
    try:
        float(t)
        return True
    except ValueError:
        pass
    tl = t.lower()
    if tl in _ALWAYS_PROTECTED_UNITS:
        return True
    if tl in _CASE_SENSITIVE_UNITS:
        return (not explicit) or (t == tl) or (t in _UNIT_STANDARD_CASINGS)
    return (not explicit) and t.isascii() and len(t) <= 2


def _is_generic_doc_token(tok: str, protected_values: Sequence[str], protected_keys: Set[str]) -> bool:
    t = tok.strip()
    if not t:
        return True
    tl = t.lower()
    stem_l = Path(t).stem.lower()
    if tl in _VIEW_STRUCTURAL_TOKENS or stem_l in _VIEW_STRUCTURAL_TOKENS or tl in protected_keys:
        return True
    return any(tl in pv for pv in protected_values if pv)


def _collect_protected_keys_and_values(orig_rec: Dict[str, Any]) -> Tuple[Set[str], List[str]]:
    keys: Set[str] = set()
    def _walk(obj: Any, *, skip_docs: bool = False) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if skip_docs and k == "documents":
                    continue
                keys.add(str(k).lower())
                _walk(v)
        elif isinstance(obj, list):
            for x in obj:
                _walk(x)
    _walk(orig_rec, skip_docs=True)
    vals: List[str] = []
    for cl in (orig_rec.get("audit") or {}).get("declared_claims") or []:
        if isinstance(cl, dict):
            for fld in ("id", "status", "kind", "direction", "relation", "unit"):
                if cl.get(fld):
                    vals.append(str(cl[fld]).lower())
    for mk, mv in ((orig_rec.get("baseline") or {}).get("models") or {}).items():
        vals.append(str(mk).lower())
        if isinstance(mv, dict):
            if mv.get("unit"):
                vals.append(str(mv["unit"]).lower())
            for ax, pv in (mv.get("panels") or {}).items():
                vals.append(str(ax).lower())
                if isinstance(pv, dict) and pv.get("unit"):
                    vals.append(str(pv["unit"]).lower())
    return keys, vals


def _token_pat(tok: str, *, explicit: bool = False, ident_bound: bool = False) -> re.Pattern[str]:
    esc, flags = re.escape(tok), (0 if tok.lower() in _CASE_SENSITIVE_UNITS else re.I)
    if ident_bound and tok.isascii() and (tok[0].isalnum() or tok[0] == "_") and (tok[-1].isalnum() or tok[-1] == "_"):
        return re.compile(rf"(?<![A-Za-z0-9_]){esc}(?![A-Za-z0-9_])", flags)
    if tok.isascii() and tok[0].isalnum() and tok[-1].isalnum() and (len(tok) <= 4 or (explicit and len(tok) <= 6)):
        return re.compile(rf"(?<![A-Za-z0-9]){esc}(?![A-Za-z0-9])", flags)
    return re.compile(esc, flags)


class _Anonymizer:
    """Deterministic redactor & leak scanner for known identity tokens and host paths."""

    def __init__(self, replacements: Sequence[Tuple[Any, ...]], forbidden: Sequence[Tuple[Any, ...]]) -> None:
        seen_p: Set[Tuple[str, bool, bool]] = set()
        self._pairs: List[Tuple[str, re.Pattern[str]]] = []
        norm_repls = [(r[0], r[1], bool(r[2]), bool(r[3]) if len(r) > 3 else False) for r in replacements]
        for raw, repl, exp, ib in sorted(norm_repls, key=lambda kv: (len(str(kv[0])), kv[2]), reverse=True):
            t = str(raw or "").strip()
            if t and not _is_protected_token(t, explicit=exp):
                key = (t if t.lower() in _CASE_SENSITIVE_UNITS else t.lower(), exp, ib)
                if key not in seen_p:
                    seen_p.add(key)
                    self._pairs.append((repl, _token_pat(t, explicit=exp, ident_bound=ib)))
        seen_f: Set[Tuple[str, bool, bool]] = set()
        self._forbidden: List[Tuple[int, re.Pattern[str]]] = []
        norm_forb = [(f[0], bool(f[1]), bool(f[2]) if len(f) > 2 else False) for f in forbidden]
        for raw, exp, ib in sorted(((str(x or "").strip(), e, b) for x, e, b in norm_forb), key=lambda kv: len(kv[0]), reverse=True):
            if raw and not _is_protected_token(raw, explicit=exp):
                key = (raw if raw.lower() in _CASE_SENSITIVE_UNITS else raw.lower(), exp, ib)
                if key not in seen_f:
                    seen_f.add(key)
                    self._forbidden.append((len(self._forbidden), _token_pat(raw, explicit=exp, ident_bound=ib)))
        self._actors: Dict[str, str] = {}
        self._sessions: Dict[str, str] = {}

    def scrub_text(self, text: str) -> str:
        for repl, pat in self._pairs:
            text = pat.sub(repl, text)
        return _HOST_PATH_RE.sub("[ANON_HOST_PATH]", text)

    def scrub_obj(self, obj: Any, key_hint: str = "") -> Any:
        if isinstance(obj, str):
            lk = key_hint.lower()
            if lk in ("actor", "author", "owner", "reviewer", "user_name", "team"):
                return self._actors.setdefault(obj.strip(), f"anon_actor_{len(self._actors) + 1:02d}") if obj.strip() else ""
            if lk in ("session", "session_id", "thread_id"):
                return self._sessions.setdefault(obj.strip(), f"anon_session_{len(self._sessions) + 1:02d}") if obj.strip() else ""
            return "[ANON_SOURCE_PATH]" if lk in ("project_root", "source_dir", "report_dir", "abs_path") else self.scrub_text(obj)
        if isinstance(obj, list):
            return [self.scrub_obj(x, key_hint) for x in obj]
        if isinstance(obj, dict):
            return {(self.scrub_text(k) if isinstance(k, str) else k): self.scrub_obj(v, str(k)) for k, v in obj.items()}
        return obj

    def find_leaks(self, text: str, extra: Sequence[Tuple[int, re.Pattern[str]]] = ()) -> List[int]:
        hits = [i for i, pat in self._forbidden if pat.search(text)] + [i for i, pat in extra if pat.search(text)]
        if _HOST_PATH_RE.search(text):
            hits.append(-1)
        return sorted(set(hits))

    def scan_dir(
        self, root: Path, extra_frags: Sequence[str] = (), *, exempt_score_judge_model: bool = False
    ) -> List[Dict[str, Any]]:
        extra = [(10000 + i, _token_pat(str(f).strip(), explicit=False)) for i, f in enumerate(extra_frags) if str(f or "").strip() and not _is_protected_token(str(f).strip(), explicit=False)]
        leaks: List[Dict[str, Any]] = []
        for cur, dirs, files in os.walk(root):
            dirs[:], cp = sorted(dirs), Path(cur)
            for name in dirs + sorted(files):
                rel = (cp / name).relative_to(root).as_posix()
                if hits := self.find_leaks(rel, extra):
                    leaks.append({"rel": rel, "loc": "path", "tokens": hits})
            for fn in sorted(files):
                fp = cp / fn
                rel = fp.relative_to(root).as_posix()
                if fp.is_symlink():
                    leaks.append({"rel": rel, "loc": "symlink", "tokens": []})
                    continue
                raw_text = fp.read_bytes().decode("utf-8", errors="ignore")
                hits: List[int] = []
                if exempt_score_judge_model and fn == "scores.json":
                    try:
                        sdoc = json.loads(raw_text)
                    except ValueError:
                        sdoc = None
                    if isinstance(sdoc, dict) and sdoc.get("schema") == "lca-bench-scores/1" and isinstance(sdoc.get("judge_model"), str):
                        if _HOST_PATH_RE.search(sdoc["judge_model"]):
                            hits.append(-1)
                        without_jm = {k: v for k, v in sdoc.items() if k != "judge_model"}
                        hits = sorted(set(hits + self.find_leaks(json.dumps(without_jm, ensure_ascii=False), extra)))
                    else:
                        hits = self.find_leaks(raw_text, extra)
                else:
                    hits = self.find_leaks(raw_text, extra)
                if hits:
                    leaks.append({"rel": rel, "loc": "content", "tokens": hits})
        return leaks


def _check_preservation(orig_rec: Dict[str, Any], anon_rec: Dict[str, Any], orig_csv: str, anon_csv: str) -> Dict[str, Any]:
    errs: List[str] = []
    oc, ac = (orig_rec.get("audit") or {}).get("declared_claims") or [], (anon_rec.get("audit") or {}).get("declared_claims") or []
    if len(oc) != len(ac) or any(o.get(k) != a.get(k) for o, a in zip(oc, ac) for k in ("id", "status", "kind", "direction", "relation", "unit")):
        errs.append("declared_claims_altered")
    om, am = (orig_rec.get("baseline") or {}).get("models") or {}, (anon_rec.get("baseline") or {}).get("models") or {}
    if len(om) != len(am):
        errs.append("baseline_models_count_altered")
    else:
        for mv1, mv2 in zip(om.values(), am.values()):
            if mv1.get("unit") != mv2.get("unit") or mv1.get("demand") != mv2.get("demand"):
                errs.append("model_unit_or_demand_altered")
            p1, p2 = mv1.get("panels") or {}, mv2.get("panels") or {}
            if sorted(p1) != sorted(p2) or any(p1[ax].get(k) != p2[ax].get(k) for ax in p1 for k in ("unit", "net", "positive", "negative_magnitude")):
                errs.append("model_panel_values_altered")
    r1, r2 = list(csv.reader(io.StringIO(orig_csv.lstrip("\ufeff")))), list(csv.reader(io.StringIO(anon_csv.lstrip("\ufeff"))))
    if len(r1) != len(r2):
        errs.append("recomputation_csv_rows_altered")
    else:
        for row1, row2 in zip(r1[1:], r2[1:]):
            for c1, c2 in zip(row1, row2):
                try:
                    if not math.isclose(float(c1), float(c2), rel_tol=1e-12, abs_tol=1e-12):
                        errs.append("recomputation_csv_numeric_altered")
                except ValueError:
                    pass
    return {"ok": not errs, "errors": sorted(set(errs))}


def audit_directory_for_identity_leaks(
    target_dir: Path, *, mapping_path: Path, layer3_capability_mode: bool = True, extra_identity_tokens: Sequence[str] = ()
) -> Dict[str, Any]:
    tdir, mp = Path(target_dir), Path(mapping_path)
    check_no_symlink_target(tdir)
    mdoc = read_json(mp)
    auto_toks, exp_toks = _tokens_from_mapping(mdoc, extra_identity_tokens)
    ib_toks = set((mdoc.get("real_identity") or {}).get("ident_bound_identity_tokens") or [])
    forb, cap_warnings = [(t, False, t in ib_toks) for t in auto_toks], []
    for t in exp_toks:
        if layer3_capability_mode and str(t).strip().upper() in _CAPABILITY_ANCHOR_IDS:
            cap_warnings.append(str(t).strip())
        else:
            forb.append((t, True))
    leaks = _Anonymizer([], forb).scan_dir(tdir, [mp.name, str(mp.resolve())], exempt_score_judge_model=True)
    return {"ok": not leaks, "leaks": leaks, "capability_namespace_warnings": sorted(set(cap_warnings))}


def _scrub_json_strings(obj: Any, scrub_fn: Any) -> Any:
    if isinstance(obj, str):
        return scrub_fn(obj)
    if isinstance(obj, list):
        return [_scrub_json_strings(x, scrub_fn) for x in obj]
    if isinstance(obj, dict):
        return {(scrub_fn(k) if isinstance(k, str) else k): _scrub_json_strings(v, scrub_fn) for k, v in obj.items()}
    return obj
