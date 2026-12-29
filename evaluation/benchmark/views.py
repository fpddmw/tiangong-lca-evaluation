"""Layer 3 (`lca-bench-method/1` & `lca-bench-method/2`) verified L2 intake, deterministic identity redaction,
controlled supplemental drill-down, and strict time-boundary blind-decision views.

Re-exports legacy v8 view helpers from `.legacy_v8` for backward compatibility.
"""

import csv
import io
import json
import math
import os
import re
import secrets
import shutil
import stat
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from .io_compat import (
    atomic_replace_dir,
    canonical_json_sha256,
    check_no_symlink_target,
    guard_output_dir,
    guard_output_file,
    parse_iso_utc,
    read_json,
    require,
    safe_subpath,
    sha256_file,
    utc_now,
    write_json,
)
from ..versions import ALLOWED_PROTOCOLS, BENCHMARK_PROTOCOL_V1, BENCHMARK_PROTOCOL_V2, RUBRIC_VERSION_V2
from .io_compat import _extract_ref_path, _validate_refs_in_manifest

METHOD_VIEW_SCHEMA = "lca-bench-method-view/1"
PRIVILEGED_MAPPING_SCHEMA = "lca-bench-privileged-mapping/1"
BLIND_DECISION_VIEW_SCHEMA = "lca-bench-blind-decision-view/1"
BLIND_DECISION_LOCK_SCHEMA = "lca-bench-blind-decision-lock/1"

ALLOWED_SCOPE_STATUSES: Tuple[str, ...] = ("specified", "open", "unknown")
_SCOPE_DIM_TO_LIST_KEY = {"products": "required_products", "claims": "mandatory_claims", "indicators": "required_indicators"}

ALLOWED_MATERIAL_AVAILABILITY = ("obtained_pre_cutoff", "public_unobtained_pre_cutoff", "post_cutoff", "unknown_time")
STRICT_EX_ANTE_AVAILABILITY = ("obtained_pre_cutoff", "public_unobtained_pre_cutoff")
ALLOWED_PROVENANCE_TAGS = ("commission", "source_document", "verified_fact", "l2_audit", "production_claim", "history_self_report", "l3_finding")

_L2_CORE_BOOKS = ("report.md", "aspects.md", "decisions.md")
_L2_CORE_TABLES = (
    "tables/aspects-standards.csv", "tables/recomputation.csv", "tables/gaps-backlog.csv",
    "tables/facts-premises.csv", "tables/declared-claims.csv", "tables/decisions-effort.csv",
)
_EXEC_EXTS = frozenset({".py", ".pyc", ".sh", ".bash", ".zsh", ".bat", ".cmd", ".ps1", ".js", ".mjs", ".ts", ".rb", ".pl", ".php", ".exe", ".dll", ".so", ".dylib", ".command", ".jar"})
_TEXT_EXTS = frozenset({".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".yaml", ".yml", ".xml", ".html", ".htm", ".css", ".log"})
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
_TS_KEYS = frozenset({"created_at", "timestamp", "ts", "at", "published_at", "updated_at", "recorded_at", "event_time", "modified_at", "generated_at", "available_at"})
_UNSAFE_TIME_RE = re.compile(r"\b(mtime|st_mtime|file[_\s-]?mtime|latest)\b", re.I)
_FORBIDDEN_SRC_RE = re.compile(r"(^|/)(self[_-]eval|self[_-]assessment|bae-v\d+|eval_challenges|retrospective|privileged_mapping|identity_map)", re.I)
_HOST_PATH_RE = re.compile(r"(/(?:Users|home|private/var|var/folders)/[^\s\"'<>|)\]]+|[A-Za-z]:\\[^\s\"'<>|)\]]+)")
_SEVERITY_RANK = {"S3": 5, "SU": 4, "S2": 3, "S1": 2, "S0": 1, "": 0}
_DEFAULT_RESIDUAL_ANONYMITY_RISK = (
    "Deterministic redaction removes known identity tokens and host paths while preserving "
    "product codes, capacities, and physical parameters required for auditability; "
    "product-line nomenclature or domain-specific registries may still carry residual identifiability."
)


def _file_entry(path: Path, rel: str, **extra: Any) -> Dict[str, Any]:
    return {"rel": rel, "sha256": sha256_file(path), "bytes": path.stat().st_size, **extra}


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


def _check_safe_evidence_source(src: Path, label: str) -> None:
    p = Path(src)
    check_no_symlink_target(p)
    require(not _FORBIDDEN_SRC_RE.search(p.as_posix()) and not _FORBIDDEN_SRC_RE.search(label.replace("\\", "/")), f"blocked forbidden source: {Path(label).name}")
    require(p.suffix.lower() not in _EXEC_EXTS, f"blocked executable delivery script (ext={p.suffix.lower()})")
    require(p.is_file(), "missing authorized evidence source file")


def _stage_evidence_artifact(
    src: Path, *, dst_root: Path, rel_dir: str, ev_id: str, anonymizer: _Anonymizer, provenance: str, vetted_excerpt: str = "", masked_scope: str = ""
) -> Tuple[str, Dict[str, Any], str]:
    ext = src.suffix.lower()
    if ext in _TEXT_EXTS:
        cleaned, rel_dst, mode = anonymizer.scrub_text(src.read_text(encoding="utf-8", errors="replace")), f"{rel_dir.rstrip('/')}/{ev_id}{ext}", "text_anonymized"
    else:
        rel_dst = f"{rel_dir.rstrip('/')}/{ev_id}.redacted_attachment.md"
        ex = anonymizer.scrub_text(vetted_excerpt.strip())
        ms = anonymizer.scrub_text(masked_scope.strip() or f"raw {ext or 'binary'} binary omitted to prevent metadata leak")
        cleaned = f"# 脱敏附件摘录（{ev_id}）\n\n- 原始类型：`{ext or 'binary'}`\n- 遮蔽范围：{ms}\n- 原件校验：由受信材料准备者核实原件 SHA-256\n\n" + (f"## 核准匿名摘录\n\n{ex}\n" if ex else "未提供文本摘录。\n")
        mode = "binary_vetted_excerpt" if ex else "binary_redacted_notice"
    dst = safe_subpath(dst_root, rel_dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(cleaned, encoding="utf-8")
    return rel_dst, _file_entry(dst, rel_dst, provenance=provenance), mode


def _extract_l2_tracked_items(record: Dict[str, Any], *, qualified: bool = True) -> Dict[str, Any]:
    """Extract canonically deduplicated L2 critical items, verified positives, and lossless source-prefixed navigation."""
    audit, intake, baseline = record.get("audit") or {}, record.get("intake") or {}, record.get("baseline") or {}
    crit_by_id: Dict[str, Dict[str, Any]] = {}
    pos_by_id: Dict[str, Dict[str, Any]] = {}
    nav_aspect_statuses: Dict[str, Any] = {}
    finding_raw_ids: Set[str] = set()
    nav_findings: List[Dict[str, Any]] = []
    nav_backlog: List[Dict[str, Any]] = []
    nav_claims: List[Dict[str, Any]] = []
    nav_fact_conflicts: List[Dict[str, Any]] = []
    nav_undelivered: List[Dict[str, Any]] = []
    nav_model_failures: List[Dict[str, Any]] = []

    def _key(source: str, raw: str) -> str:
        return f"{source}:{raw}" if qualified and raw else raw

    def _add_crit(iid: str, cat: str, sev: str = "", asp: str = "", products: Sequence[str] = (), summary: str = "") -> None:
        key = str(iid or "").strip()
        if not key:
            return
        prods = sorted({str(p) for p in products if str(p or "").strip()})
        if key not in crit_by_id:
            crit_by_id[key] = {"id": key, "category": cat, "source_channels": [cat], "severity": sev, "aspect": asp, "products": prods, "summary": summary, "provenance": "l2_audit"}
        else:
            e = crit_by_id[key]
            e["source_channels"] = sorted(set(e["source_channels"] + [cat]))
            if _SEVERITY_RANK.get(sev, 0) > _SEVERITY_RANK.get(e["severity"], 0):
                e["severity"] = sev
            e["aspect"] = e["aspect"] or asp
            e["products"] = sorted(set(e["products"] + prods))
            e["summary"] = e["summary"] or summary

    for aid, adata in sorted((audit.get("aspects") or {}).items()):
        if not isinstance(adata, dict):
            continue
        nav_aspect_statuses[aid] = adata.get("status")
        for f in adata.get("findings") or []:
            if not isinstance(f, dict):
                continue
            fid, sev, st = str(f.get("id") or "").strip(), str(f.get("severity") or ""), str(f.get("status") or "")
            f_prods = sorted({str(p) for p in (f.get("products") or []) if str(p or "").strip()})
            if fid:
                finding_raw_ids.add(fid)
                nav_findings.append({
                    "nav_id": f"finding:{fid}",
                    "raw_id": fid,
                    "aspect": aid,
                    "severity": sev,
                    "status": st,
                    "impact_share_est": f.get("impact_share_est"),
                    "root_cause": f.get("root_cause"),
                    "products": f_prods,
                    "summary": str(f.get("summary") or ""),
                })
            if sev in ("S3", "SU") or st in ("conflict", "omitted", "missing"):
                _add_crit(_key("finding", fid), "l2_finding", sev, aid, f_prods, str(f.get("summary") or ""))
            elif st == "verified" and fid and (key := _key("finding", fid)) not in pos_by_id:
                pos_by_id[key] = {"id": key, "category": "l2_verified_positive", "source_channels": ["l2_finding"], "aspect": aid, "products": f_prods, "summary": str(f.get("summary") or ""), "provenance": "l2_audit"}
    for b in record.get("remediation_backlog") or audit.get("remediation_backlog") or []:
        if not isinstance(b, dict):
            continue
        bid, sev = str(b.get("id") or "").strip(), str(b.get("severity") or "")
        src = str(b.get("issue_type") or b.get("source") or b.get("kind") or "backlog")
        b_prods = sorted({str(p) for p in (b.get("products") or []) if str(p or "").strip()})
        if bid:
            nav_backlog.append({
                "nav_id": f"backlog:{bid}",
                "raw_id": bid,
                "issue_type": src,
                "severity": sev,
                "aspect_id": str(b.get("aspect_id") or ""),
                "impact_share_est": b.get("impact_share_est"),
                "root_cause": b.get("root_cause"),
                "products": b_prods,
                "summary": str(b.get("summary") or ""),
            })
        is_finding_mirror = qualified and src.startswith("finding:")
        if is_finding_mirror:
            is_crit_backlog = sev in ("S3", "SU") or src in ("finding:conflict", "finding:omitted", "finding:missing") or _key("finding", bid) in crit_by_id
        else:
            is_crit_backlog = sev in ("S3", "SU") or any(k in (src + bid).lower() for k in ("premise", "conflict", "evidence", "failure", "undelivered", "refuted", "not_met"))
        if is_crit_backlog:
            # Only aliases emitted by L2 itself share a coverage entry. Keep the original nav_id.
            key = _key("backlog", bid)
            if qualified and bid:
                if (src.startswith("finding:") and (bid in finding_raw_ids or _key("finding", bid) in crit_by_id)) or (
                    src in ("finding", "finding_gap") and _key("finding", bid) in crit_by_id
                ):
                    key = _key("finding", bid)
                elif (src in ("claim_refuted", "claim_not_met") and bid.startswith("claim:")) or (
                    src == "product_undelivered" and bid.startswith("undelivered:")
                ):
                    key = bid
                elif src == "fact_provenance_conflict" and bid.startswith("fact_provenance:"):
                    key = _key("fact_conflict", bid.partition(":")[2])
                elif src == "model_failed" and bid.startswith("model_failed:"):
                    key = _key("model_failure", bid.partition(":")[2])
                nav_backlog[-1]["coverage_id"] = key
            _add_crit(key, f"l2_backlog:{src}", sev, str(b.get("aspect_id") or ""), b_prods, str(b.get("summary") or ""))
    for fc in audit.get("fact_provenance_conflicts") or []:
        if not isinstance(fc, dict):
            continue
        fcid = str(fc.get("fact_id") or fc.get("id") or "fact-conflict").strip()
        nav_fact_conflicts.append({"nav_id": f"fact_conflict:{fcid}", "raw_id": fcid, "message": str(fc.get("message") or "")})
        _add_crit(_key("fact_conflict", fcid), "l2_evidence_level_conflict", "S2", "III_data_quality", summary=str(fc.get("message") or ""))
    for up in (baseline.get("products") or {}).get("undelivered") or [] if isinstance(baseline.get("products"), dict) else []:
        up_s = str(up).strip()
        if up_s:
            nav_undelivered.append({"nav_id": f"undelivered:{up_s}", "raw_id": up_s, "product": up_s})
            _add_crit(f"undelivered:{up_s}", "l2_undelivered_product", "S3", "II_completeness", [up_s], f"Product {up_s} undelivered")
    for mc, mi in sorted((baseline.get("model_failures") or {}).items()):
        mc_s = str(mc).strip()
        if mc_s:
            nav_model_failures.append({"nav_id": f"model_failure:{mc_s}", "raw_id": mc_s, "model": mc_s, "detail": str(mi)})
            _add_crit(f"model_failure:{mc_s}", "l2_model_failure", "S3", "II_completeness", summary=str(mi))
    claims = audit.get("declared_claims") or []
    answered = {str(cl.get("id") or "").strip() for cl in claims if isinstance(cl, dict)}
    for cl in claims:
        if not isinstance(cl, dict):
            continue
        cid, cst = str(cl.get("id") or "").strip(), str(cl.get("status") or "")
        c_prods = sorted({str(p) for p in (cl.get("products") or []) if str(p or "").strip()})
        c_asps = list(cl.get("mapped_aspects") or [])
        if cid:
            nav_claims.append({
                "nav_id": f"claim:{cid}",
                "raw_id": cid,
                "status": cl.get("status"),
                "products": c_prods,
                "mapped_aspects": c_asps,
                "unanswered_frozen": False,
                "summary": str(cl.get("summary") or ""),
            })
        if cst in ("refuted", "not_met", "undelivered", "unanswered", "unknown"):
            _add_crit(_key("claim", cid), f"l2_claim:{cst}", "S3" if cst in ("refuted", "undelivered") else "S2", ",".join(c_asps), c_prods, str(cl.get("summary") or ""))
    for fcl in intake.get("declared_claims") or []:
        if not isinstance(fcl, dict):
            continue
        fcid = str(fcl.get("id") or "").strip()
        if fcid and fcid not in answered:
            f_prods = sorted({str(p) for p in (fcl.get("products") or []) if str(p or "").strip()})
            nav_claims.append({
                "nav_id": f"claim:{fcid}",
                "raw_id": fcid,
                "status": None,
                "products": f_prods,
                "mapped_aspects": [],
                "unanswered_frozen": True,
                "summary": str(fcl.get("claim_text") or ""),
            })
            _add_crit(_key("claim", fcid), "l2_claim:unanswered", "SU", products=f_prods, summary=str(fcl.get("claim_text") or ""))
    for cid in crit_by_id:
        pos_by_id.pop(cid, None)
    return {
        "critical_items": list(crit_by_id.values()), "verified_positives": list(pos_by_id.values()), "declared_claims": claims,
        "not_evaluated_aspects": [aid for aid, ad in sorted((audit.get("aspects") or {}).items()) if isinstance(ad, dict) and ad.get("status") == "not_evaluated"],
        "navigation": {
            "aspect_statuses": nav_aspect_statuses,
            "all_findings": nav_findings,
            "all_backlog": nav_backlog,
            "all_claims": nav_claims,
            "fact_conflicts": nav_fact_conflicts,
            "undelivered_products": nav_undelivered,
            "model_failures": nav_model_failures,
        },
    }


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


def _resolve_view_protocol(commission: Dict[str, Any], protocol: Optional[str]) -> str:
    if protocol is not None:
        resolved = str(protocol)
    elif commission.get("protocol") is not None:
        resolved = str(commission["protocol"])
    elif commission.get("rubric_version") == RUBRIC_VERSION_V2 or "scope_status" in commission:
        resolved = BENCHMARK_PROTOCOL_V2
    else:
        resolved = BENCHMARK_PROTOCOL_V1
    require(resolved in ALLOWED_PROTOCOLS, f"unsupported protocol: {resolved!r}")
    return resolved


def _validate_commission_scope_status(commission: Dict[str, Any]) -> None:
    if "scope_status" not in commission:
        return
    scope_status = commission["scope_status"]
    require(isinstance(scope_status, dict), "commission.scope_status must be a dict")
    for dim, st in scope_status.items():
        require(dim in _SCOPE_DIM_TO_LIST_KEY, f"unknown scope_status dimension: {dim!r}")
        require(st in ALLOWED_SCOPE_STATUSES, f"invalid scope_status[{dim!r}]: {st!r}")
        list_key = _SCOPE_DIM_TO_LIST_KEY[dim]
        lst = commission.get(list_key, [])
        if st == "specified":
            require(isinstance(lst, list) and len(lst) > 0, f"commission.{list_key} must be non-empty when scope_status.{dim} == 'specified'")
            ids = [v.get("id") if isinstance(v, dict) else v for v in lst]
            require(all(isinstance(v, str) and v.strip() for v in ids), f"commission.{list_key} needs explicit IDs")
        else:
            require(lst == [], f"commission.{list_key} must be absent or empty for {st} scope")


def assemble_method_view(
    l2_report_dir: Path, *, commission: Dict[str, Any], out_dir: Path, mapping_out_path: Path,
    case_id: Optional[str] = None, run_id: Optional[str] = None, method_alias: Optional[str] = None,
    cross_case_method_key: Optional[str] = None, protocol: Optional[str] = None,
    identity_tokens: Sequence[str] = (),
    extra_attachments: Sequence[Dict[str, Any]] = (), force: bool = False,
) -> Dict[str, Any]:
    """Verify original L2 report read-only, stage anonymized view safely, and isolate privileged mapping outside `out_dir`."""
    from ..reporting.verify import verify_report

    require(isinstance(commission, dict), "commission must be a JSON object")
    resolved_protocol = _resolve_view_protocol(commission, protocol)
    _validate_commission_scope_status(commission)

    rep_dir, out_root, map_path = Path(l2_report_dir), Path(out_dir), Path(mapping_out_path)
    check_no_symlink_target(rep_dir)
    require(rep_dir.is_dir(), "L2 report directory does not exist")
    for att in extra_attachments:
        require(isinstance(att, dict) and att.get("authorized", True) is True, "extra attachment not authorized")
    att_paths = [Path(att["src"]) for att in extra_attachments]
    guard_output_dir(out_root, marker_file="view_manifest.json", force=force, protected_paths=[rep_dir, map_path, *att_paths])
    guard_output_file(map_path, force=force, forbidden_parents=[out_root, rep_dir])

    ver = verify_report(rep_dir)
    if not ver.get("ok"):
        raise ValueError("L2 report failed independent verification: " + "; ".join(_HOST_PATH_RE.sub("[L2_PATH]", str(e)) for e in (ver.get("errors") or [])[:6]))

    orig_man_p, orig_rec_p, orig_bl_p = safe_subpath(rep_dir, "manifest.json"), safe_subpath(rep_dir, "evidence/record.json"), safe_subpath(rep_dir, "remediation_backlog.json")
    orig_man, orig_rec, orig_bl = read_json(orig_man_p), read_json(orig_rec_p), read_json(orig_bl_p)
    orig_man_sha, orig_rec_sha = sha256_file(orig_man_p), sha256_file(orig_rec_p)
    anon_case, anon_run, anon_method = case_id or f"case_{secrets.token_hex(4)}", run_id or f"run_{secrets.token_hex(4)}", method_alias or f"method_{secrets.token_hex(3)}"
    intake, audit, decisions = orig_rec.get("intake") or {}, orig_rec.get("audit") or {}, orig_rec.get("decisions")

    repls, forb, auto_toks, exp_toks, ib_toks = [], [], [], [], []
    def _add_id(val: Any, repl: str, *, explicit: bool = False, ident_bound: bool = False) -> None:
        s = str(val or "").strip()
        if not s:
            return
        if _is_protected_token(s, explicit=explicit):
            if explicit:
                raise ValueError(f"cannot use protected physical unit/standard/number as identity token: {s!r}")
            return
        repls.append((s, repl, explicit, ident_bound)); forb.append((s, explicit, ident_bound))
        (exp_toks if explicit else auto_toks).append(s)
        if ident_bound and not explicit:
            ib_toks.append(s)

    for v, r in ((intake.get("company"), f"[{anon_case}]"), (intake.get("id"), anon_run), (intake.get("title"), f"匿名研究 {anon_case} ({anon_run})"), (rep_dir.name, anon_run), (str(rep_dir.resolve()), "[ANON_L2_SOURCE]")):
        _add_id(v, r, explicit=False)
    if isinstance(intake.get("project_root"), str) and intake["project_root"] != "<frozen-source>":
        _add_id(intake["project_root"], "[ANON_SOURCE_PATH]", explicit=False)
    for i, tok in enumerate(identity_tokens, 1):
        _add_id(tok, f"[ANON_ID_{i:02d}]", explicit=True)

    protected_keys, protected_values = _collect_protected_keys_and_values(orig_rec)
    ev_dir, alias_to_ev, packaged = safe_subpath(rep_dir, "evidence"), {}, []
    for alias, dinfo in sorted((intake.get("documents") or {}).items()):
        fname = str(dinfo.get("file") or "")
        if fname and (pkg_p := ev_dir / f"source-{fname}").exists():
            _check_safe_evidence_source(pkg_p, fname)
            ev_id = f"EV-{len(packaged) + 1:03d}"
            alias_to_ev[alias] = ev_id
            packaged.append((ev_id, pkg_p, alias, fname))
            _add_id(f"source-{fname}", ev_id, explicit=False)
            for tok in (fname, Path(fname).stem, alias):
                if not _is_generic_doc_token(tok, protected_values, protected_keys):
                    _add_id(tok, ev_id, explicit=False, ident_bound=True)

    anon = _Anonymizer(repls, forb)
    out_root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".l3-view-", dir=str(out_root.parent)) as tmp:
        stage, staged = Path(tmp) / "view", []
        stage.mkdir(mode=0o700)
        def _put(rel: str, data: Any, prov: str, *, is_json: bool = False) -> None:
            dst = safe_subpath(stage, rel)
            if is_json:
                write_json(dst, data)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True); dst.write_text(str(data), encoding="utf-8")
            staged.append(_file_entry(dst, rel, provenance=prov))

        anon_comm = anon.scrub_obj(commission)
        anon_comm.update({"case_id": anon_case, "run_id": anon_run, "method_alias": anon_method})
        _put("commission.json", anon_comm, "commission", is_json=True)
        for book in _L2_CORE_BOOKS:
            _put(f"l2/{book}", anon.scrub_text(safe_subpath(rep_dir, book).read_text(encoding="utf-8")), "l2_audit")

        orig_recomp = safe_subpath(rep_dir, "tables/recomputation.csv").read_text(encoding="utf-8-sig")
        anon_recomp, staged_tables = "", []
        for cp in sorted(safe_subpath(rep_dir, "tables").glob("*.csv")):
            check_no_symlink_target(cp)
            rel_t = f"tables/{cp.name}"
            cleaned_csv = anon.scrub_text(cp.read_text(encoding="utf-8-sig").lstrip("\ufeff"))
            if rel_t == "tables/recomputation.csv":
                anon_recomp = cleaned_csv
            _put(f"l2/{rel_t}", cleaned_csv, "l2_audit")
            staged_tables.append(rel_t)
        for req_t in _L2_CORE_TABLES:
            require(req_t in staged_tables, f"missing required L2 table: {req_t}")

        anon_bl = anon.scrub_obj(orig_bl); anon_bl.update({"study_id": anon_run, "company": f"[{anon_case}]"})
        _put("l2/remediation_backlog.json", anon_bl, "l2_audit", is_json=True)

        anon_rec = anon.scrub_obj(orig_rec)
        requestable, private_docs = {}, {}
        if isinstance(anon_rec.get("intake"), dict):
            anon_rec["intake"].update({"id": anon_run, "company": f"[{anon_case}]", "project_root": "[ANON_SOURCE_PATH]"})
            docs = {}
            for i, (alias, doc) in enumerate((intake.get("documents") or {}).items(), 1):
                doc_id = alias_to_ev.get(alias, f"UNPACKAGED_{i:03d}")
                entry = dict(anon.scrub_obj(doc), file=doc_id, packaged_in_l2=alias in alias_to_ev)
                docs[doc_id] = entry
                if resolved_protocol == BENCHMARK_PROTOCOL_V2 and alias not in alias_to_ev:
                    # Surface only metadata already visible in the L2 record. No access to the study here.
                    requestable[doc_id] = {"label": entry.get("alias"), "role": entry.get("role")}
                    private_docs[doc_id] = {"alias": alias, "sha256": doc["sha256"]}
            anon_rec["intake"]["documents"] = docs
            if isinstance(anon_rec["intake"].get("deferred"), list):
                anon_rec["intake"]["deferred"] = [{"item": f"DEFERRED-{i:03d}", "reason": anon.scrub_text(str(d.get("reason") if isinstance(d, dict) else "isolated"))} for i, d in enumerate(anon_rec["intake"]["deferred"], 1)]
        if isinstance(anon_rec.get("baseline"), dict):
            anon_rec["baseline"]["study_id"] = anon_run
        for sdoc in (anon_rec.get("scripts") or {}).values():
            if isinstance(sdoc, dict):
                sdoc["execution_policy"] = "non_executable_data_only"
        _put("l2/evidence/record.json", anon_rec, "l2_audit", is_json=True)

        ev_index, ev_map = [], {}
        def _ingest_ev(ev_id: str, src_p: Path, orig_alias: str, rel_dir: str, prov: str, source_tag: str, excerpt: str = "", mscope: str = "") -> None:
            rel_dst, ent, mode = _stage_evidence_artifact(src_p, dst_root=stage, rel_dir=rel_dir, ev_id=ev_id, anonymizer=anon, provenance=prov, vetted_excerpt=excerpt, masked_scope=mscope)
            staged.append(ent)
            ev_index.append({"evidence_id": ev_id, "rel": rel_dst, "sha256": ent["sha256"], "clean_mode": mode, "provenance": prov, "source_kind": source_tag})
            ev_map[ev_id] = {"original_alias": orig_alias, "original_file": src_p.name, "original_sha256": sha256_file(src_p), "staged_rel": rel_dst, "source": source_tag}

        for ev_id, src_p, orig_alias, _ in packaged:
            _ingest_ev(ev_id, src_p, orig_alias, "evidence/sources", "source_document", "l2_packaged")
        for att in extra_attachments:
            att_p, att_lbl = Path(att["src"]), str(att.get("label") or Path(att["src"]).name)
            _check_safe_evidence_source(att_p, att_lbl)
            prov = str(att.get("provenance") or "source_document")
            require(prov != "verified_fact" and prov in ALLOWED_PROVENANCE_TAGS, f"invalid provenance: {prov!r}")
            _ingest_ev(f"EV-{len(ev_index) + 1:03d}", att_p, att_lbl, "evidence/attachments", prov, "extra_attachment", str(att.get("vetted_excerpt") or ""), str(att.get("masked_scope") or ""))

        tracked = _extract_l2_tracked_items(anon_rec, qualified=resolved_protocol == BENCHMARK_PROTOCOL_V2)
        # Navigation only. These are L2 references, not verified implementations.
        decision_table = "l2/tables/decisions-effort.csv"
        with (stage / decision_table).open(encoding="utf-8-sig", newline="") as stream:
            chains = {row["chain_id"]: row["refs"] for row in csv.DictReader(stream) if row.get("chain_id")}
        _put("l2_overview.json", {
            "schema": "lca-bench-l2-overview/1", "case_id": anon_case, "run_id": anon_run, "method_alias": anon_method,
            "l2_report_integrity": {"verified": True, "evaluator_version": orig_man.get("evaluator_version"), "original_l2_edition": anon.scrub_text(str(orig_man.get("edition") or "")), "original_l2_manifest_sha256": orig_man_sha, "original_l2_record_sha256": orig_rec_sha},
            "l2_audit_status": {"status": audit.get("status"), "is_draft": audit.get("status") != "ready", "has_decisions": decisions is not None, "has_history": bool(intake.get("has_history", False)), "not_evaluated_aspects": tracked["not_evaluated_aspects"]},
            "research_sources": {
                "decisions": {"book": "l2/decisions.md", "table": decision_table,
                              "record_ref": "l2/evidence/record.json#/decisions", "refs_by_chain": chains,
                              "ref_scope": "这里是 L2 引用。原事件、输入和模型细节是否可见，须按视图与证据索引核实。"},
                "facts": "l2/tables/facts-premises.csv", "claims": "l2/tables/declared-claims.csv",
                "sources": "evidence/evidence_index.json",
            },
            "l2_audited_findings": {"provenance": "l2_audit", "challengeable": True, "boundary": intake.get("boundary"), "indicators": intake.get("indicators"), "critical_items": tracked["critical_items"], "verified_positives": tracked["verified_positives"], "declared_claims": tracked["declared_claims"]},
            "l2_navigation": tracked["navigation"],
        }, "l2_audit", is_json=True)
        index = {"schema": "lca-bench-evidence-index/1", "items": ev_index}
        if private_docs:
            # An authorized attachment may already supply the same document at first reading.
            by_hash = {ev_map[x["evidence_id"]]["original_sha256"]: x for x in ev_index}
            for key, doc in private_docs.items():
                if doc["sha256"] in by_hash:
                    by_hash[doc["sha256"]]["document_id"] = key
                    requestable.pop(key)
            index["requestable"] = requestable
        _put("evidence/evidence_index.json", index, "source_document", is_json=True)

        pres = _check_preservation(orig_rec, anon_rec, orig_recomp, anon_recomp)
        require(pres["ok"], "anonymization damaged scientific integrity: " + "; ".join(pres["errors"]))
        manifest = {
            "schema": METHOD_VIEW_SCHEMA, "protocol": resolved_protocol, "stage": "method_research_view", "view_revision": 1,
            "case_id": anon_case, "run_id": anon_run, "method_alias": anon_method, "created_at": utc_now(), "anonymized": True,
            "redaction_scope": "known_identity_tokens_and_host_paths", "residual_anonymity_risk": _DEFAULT_RESIDUAL_ANONYMITY_RISK,
            "revoked": False, "original_l2_verified": True,
            "original_l2_manifest_sha256": orig_man_sha, "original_l2_record_sha256": orig_rec_sha,
            "l2_audit_status": audit.get("status"), "has_decisions": decisions is not None, "preservation_check": pres,
            "visible_files_count": len(staged), "visible_files": sorted(staged, key=lambda x: x["rel"]), "unavailable_evidence_requests": [],
        }
        vman_p = stage / "view_manifest.json"
        write_json(vman_p, manifest)
        if leaks := anon.scan_dir(stage, [map_path.name, str(map_path.resolve()), rep_dir.name, str(rep_dir.resolve())]):
            raise ValueError("anonymization_leak_detected: " + ", ".join(f"{h['rel']}({h['loc']}:{h['tokens']})" for h in leaks[:5]))
        require(not verify_view_files_on_disk(stage, manifest), "incomplete staged view")
        vman_sha = sha256_file(vman_p)
        atomic_replace_dir(stage, out_root, marker_file="view_manifest.json", force=force, protected_paths=[rep_dir, map_path, *att_paths])

    write_json(map_path, {
        "schema": PRIVILEGED_MAPPING_SCHEMA, "case_id": anon_case, "run_id": anon_run, "method_alias": anon_method,
        "cross_case_method_key": cross_case_method_key, "created_at": manifest["created_at"], "revoked": False, "exposed_sessions": [],
        "real_identity": {
            "company": intake.get("company"), "study_id": intake.get("id"), "production_version": intake.get("version"),
            "l2_report_dir": str(rep_dir.resolve()), "original_l2_manifest_sha256": orig_man_sha,
            "redacted_identity_tokens": auto_toks + exp_toks, "auto_identity_tokens": auto_toks, "explicit_identity_tokens": exp_toks, "ident_bound_identity_tokens": ib_toks,
        },
        "unpackaged_documents": private_docs, "evidence_id_map": ev_map, "derived_view_dir": str(out_root.resolve()), "derived_view_manifest_sha256": vman_sha,
    })
    os.chmod(map_path, stat.S_IRUSR | stat.S_IWUSR)
    return manifest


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


def derive_redacted_view(
    view_dir: Path,
    *,
    mapping_path: Path,
    out_dir: Path,
    mapping_out_path: Path,
    extra_identity_tokens: Sequence[str] = (),
    case_id: Optional[str] = None,
    run_id: Optional[str] = None,
    method_alias: Optional[str] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Derive a secondary redacted view with updated manifest/evidence SHA-256 digests and preserved scientific values."""
    vdir, mp, out_root, map_out = Path(view_dir), Path(mapping_path), Path(out_dir), Path(mapping_out_path)
    check_no_symlink_target(vdir)
    check_no_symlink_target(mp)
    vman_p = safe_subpath(vdir, "view_manifest.json")
    vman, mdoc = read_json(vman_p), read_json(mp)
    require(vman.get("schema") == METHOD_VIEW_SCHEMA and not vman.get("revoked"), "invalid or revoked method view")
    require(not mp.resolve().is_relative_to(vdir.resolve()) and mdoc.get("run_id") == vman.get("run_id"), "invalid privileged mapping")
    parent_vman_sha = sha256_file(vman_p)
    require(mdoc.get("derived_view_manifest_sha256") == parent_vman_sha, "mapping/view revision mismatch")
    require(not verify_view_files_on_disk(vdir, vman), "cannot derive from a contaminated view")
    require(map_out.resolve() != mp.resolve(), "mapping_out_path cannot overwrite source mapping")

    guard_output_dir(out_root, marker_file="view_manifest.json", force=force, protected_paths=[vdir, mp, map_out])
    guard_output_file(map_out, force=force, forbidden_parents=[vdir, out_root])

    old_case = str(vman["case_id"])
    old_run = str(vman["run_id"])
    old_method = str(vman.get("method_alias") or "")
    new_case = str(case_id).strip() if case_id is not None else old_case
    new_run = str(run_id).strip() if run_id is not None else old_run
    new_method = str(method_alias).strip() if method_alias is not None else old_method
    require(bool(new_case) and bool(new_run) and bool(new_method), "derived case_id, run_id, and method_alias must be non-empty")

    orig_auto, orig_exp = _tokens_from_mapping(mdoc)
    ib_toks = list((mdoc.get("real_identity") or {}).get("ident_bound_identity_tokens") or [])
    ib_set = set(ib_toks)
    clean_extra: List[str] = []
    for raw in extra_identity_tokens:
        tok = str(raw or "").strip()
        if not tok:
            continue
        if _is_protected_token(tok, explicit=True):
            raise ValueError(f"cannot use protected physical unit/standard/number as identity token: {tok!r}")
        if tok not in clean_extra:
            clean_extra.append(tok)

    new_ids = {new_case, new_run, new_method}
    repls: List[Tuple[Any, ...]] = []
    forb: List[Tuple[Any, ...]] = [(t, False, t in ib_set) for t in orig_auto] + [(t, True, False) for t in orig_exp]
    changed_old_ids: List[str] = []
    for old_val, new_val in ((old_case, new_case), (old_run, new_run), (old_method, new_method)):
        if old_val and old_val != new_val:
            repls.append((old_val, new_val, True, True))
            if old_val not in new_ids:
                forb.append((old_val, True, True))
                changed_old_ids.append(old_val)
    base_idx = len(orig_exp)
    for i, tok in enumerate(clean_extra, 1):
        repls.append((tok, f"[ANON_ID_{base_idx + i:02d}]", True, False))
        forb.append((tok, True, False))
    anon = _Anonymizer(repls, forb)

    orig_rec = read_json(safe_subpath(vdir, "l2/evidence/record.json"))
    orig_recomp = safe_subpath(vdir, "l2/tables/recomputation.csv").read_text(encoding="utf-8-sig")

    out_root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".l3-redact-", dir=str(out_root.parent)) as tmp:
        stage = shutil.copytree(vdir, Path(tmp) / "view", symlinks=False)
        vis_entries = [dict(e) for e in (vman.get("visible_files") or []) if isinstance(e, dict) and e.get("rel")]
        for entry in vis_entries:
            rel = str(entry["rel"])
            if rel == "evidence/evidence_index.json":
                continue
            fp = safe_subpath(stage, rel)
            if fp.suffix.lower() not in _TEXT_EXTS:
                continue
            if not os.access(fp, os.W_OK):
                os.chmod(fp, stat.S_IRUSR | stat.S_IWUSR)
            if fp.suffix.lower() == ".json":
                scrubbed = _scrub_json_strings(read_json(fp), anon.scrub_text)
                if rel in ("commission.json", "l2_overview.json") and isinstance(scrubbed, dict):
                    scrubbed.update({"case_id": new_case, "run_id": new_run, "method_alias": new_method})
                elif rel == "l2/remediation_backlog.json" and isinstance(scrubbed, dict):
                    scrubbed.update({"study_id": new_run, "company": f"[{new_case}]"})
                elif rel == "l2/evidence/record.json" and isinstance(scrubbed, dict):
                    if isinstance(scrubbed.get("intake"), dict):
                        scrubbed["intake"].update({"id": new_run, "company": f"[{new_case}]"})
                    if isinstance(scrubbed.get("baseline"), dict):
                        scrubbed["baseline"]["study_id"] = new_run
                write_json(fp, scrubbed)
            else:
                txt = fp.read_text(encoding="utf-8", errors="replace")
                fp.write_text(anon.scrub_text(txt), encoding="utf-8")

        ev_idx_p = safe_subpath(stage, "evidence/evidence_index.json")
        if ev_idx_p.is_file():
            ev_idx = _scrub_json_strings(read_json(ev_idx_p), anon.scrub_text)
            for item in ev_idx.get("items") or []:
                if isinstance(item, dict) and item.get("rel"):
                    efp = safe_subpath(stage, str(item["rel"]))
                    if efp.is_file():
                        item["sha256"] = sha256_file(efp)
            write_json(ev_idx_p, ev_idx)

        new_rec = read_json(safe_subpath(stage, "l2/evidence/record.json"))
        new_recomp = safe_subpath(stage, "l2/tables/recomputation.csv").read_text(encoding="utf-8-sig")
        pres = _check_preservation(orig_rec, new_rec, orig_recomp, new_recomp)
        require(pres["ok"], "secondary redaction damaged scientific integrity: " + "; ".join(pres["errors"]))

        new_vis: List[Dict[str, Any]] = []
        for entry in vis_entries:
            rel = str(entry["rel"])
            fp = safe_subpath(stage, rel)
            updated = dict(entry)
            updated["sha256"] = sha256_file(fp)
            updated["bytes"] = fp.stat().st_size
            new_vis.append(updated)

        now = utc_now()
        new_vman = dict(vman)
        new_vman.update({
            "view_revision": int(vman.get("view_revision", 1)) + 1,
            "case_id": new_case,
            "run_id": new_run,
            "method_alias": new_method,
            "updated_at": now,
            "parent_view_manifest_sha256": parent_vman_sha,
            "redaction_scope": "known_identity_tokens_and_host_paths_derived",
            "residual_anonymity_risk": str(vman.get("residual_anonymity_risk") or _DEFAULT_RESIDUAL_ANONYMITY_RISK),
            "preservation_check": pres,
            "visible_files_count": len(new_vis),
            "visible_files": sorted(new_vis, key=lambda x: x["rel"]),
        })
        new_vman_p = stage / "view_manifest.json"
        write_json(new_vman_p, new_vman)
        if leaks := anon.scan_dir(stage, [mp.name, str(mp.resolve()), map_out.name, str(map_out.resolve())]):
            raise ValueError("anonymization_leak_detected: " + ", ".join(f"{h['rel']}({h['loc']}:{h['tokens']})" for h in leaks[:5]))
        ferrs = verify_view_files_on_disk(stage, new_vman)
        require(not ferrs, "derived view integrity check failed: " + "; ".join(ferrs[:4]))
        new_vman_sha = sha256_file(new_vman_p)
        atomic_replace_dir(stage, out_root, marker_file="view_manifest.json", force=force, protected_paths=[vdir, mp, map_out])

    merged_auto = list(dict.fromkeys(orig_auto + changed_old_ids))
    merged_exp = list(dict.fromkeys(orig_exp + clean_extra))
    merged_ib = list(dict.fromkeys(ib_toks + changed_old_ids))
    new_mdoc = dict(mdoc)
    new_rid = dict(mdoc.get("real_identity") or {})
    new_rid.update({
        "auto_identity_tokens": merged_auto,
        "explicit_identity_tokens": merged_exp,
        "ident_bound_identity_tokens": merged_ib,
        "redacted_identity_tokens": list(dict.fromkeys(merged_auto + merged_exp)),
    })
    new_mdoc.update({
        "case_id": new_case,
        "run_id": new_run,
        "method_alias": new_method,
        "updated_at": now,
        "parent_view_manifest_sha256": parent_vman_sha,
        "real_identity": new_rid,
        "derived_view_dir": str(out_root.resolve()),
        "derived_view_manifest_sha256": new_vman_sha,
    })
    write_json(map_out, new_mdoc)
    os.chmod(map_out, stat.S_IRUSR | stat.S_IWUSR)
    return new_vman


def revoke_anonymized_view(view_dir: Path, *, mapping_path: Path, reason: str, exposed_sessions: Sequence[str] = ()) -> Dict[str, Any]:
    vman_p = safe_subpath(Path(view_dir), "view_manifest.json")
    vman = read_json(vman_p)
    vman.update({"revoked": True, "revoked_at": utc_now(), "revocation_reason": str(reason or "identity_leak"), "exposed_sessions": sorted(set(list(vman.get("exposed_sessions") or []) + list(exposed_sessions)))})
    write_json(vman_p, vman)
    if (mp := Path(mapping_path)).is_file():
        mdoc = read_json(mp)
        mdoc.update({k: vman[k] for k in ("revoked", "revoked_at", "revocation_reason", "exposed_sessions")})
        write_json(mp, mdoc)
    return vman


def supplement_method_view(
    view_dir: Path, *, mapping_path: Path, request_id: str, requests: Sequence[Dict[str, Any]], extra_identity_tokens: Sequence[str] = (),
    out_dir: Optional[Path] = None, mapping_out_path: Optional[Path] = None
) -> Dict[str, Any]:
    vdir, mp = Path(view_dir), Path(mapping_path)
    vman_p = safe_subpath(vdir, "view_manifest.json")
    vman, mdoc = read_json(vman_p), read_json(mp)
    require(vman.get("schema") == METHOD_VIEW_SCHEMA and not vman.get("revoked"), "invalid or revoked method view")
    require(not mp.resolve().is_relative_to(vdir.resolve()) and mdoc.get("run_id") == vman.get("run_id"), "invalid privileged mapping")

    require(mdoc.get("derived_view_manifest_sha256") == sha256_file(vman_p), "mapping/view revision mismatch")
    require(not verify_view_files_on_disk(vdir, vman), "cannot supplement a contaminated view")
    require((out_dir is None) == (mapping_out_path is None), "specify both new view and mapping targets")
    target, dest = Path(out_dir or vdir), Path(mapping_out_path or mp)
    marker = "view_manifest.json"
    protected = [mp, dest] + [Path(r["src"]) for r in requests if r.get("src")]
    if out_dir is not None:
        protected.append(vdir)
        guard_output_file(dest, force=False, forbidden_parents=[vdir, target])
    guard_output_dir(target, marker_file=marker, force=out_dir is None, protected_paths=protected)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = shutil.copytree(vdir, Path(tmp) / "view", symlinks=True)
        result = _supplement_stage(stage, mdoc, request_id, requests, extra_identity_tokens)
        require(not verify_view_files_on_disk(stage, result["manifest"]), "invalid supplemented view")
        atomic_replace_dir(stage, target, marker_file=marker, force=out_dir is None, protected_paths=protected)
    mdoc.update(derived_view_dir=str(target.resolve()))
    write_json(dest, mdoc)
    os.chmod(dest, 0o600)
    return result


def _supplement_stage(vdir, mdoc, request_id, requests, extra_identity_tokens):
    vman_p = vdir / "view_manifest.json"
    vman = read_json(vman_p)
    auto_toks, exp_toks = _tokens_from_mapping(mdoc, extra_identity_tokens)
    ib_toks = set((mdoc.get("real_identity") or {}).get("ident_bound_identity_tokens") or [])
    anon = _Anonymizer(
        [(t, f"[ANON_SUP_A{i:02d}]", False, t in ib_toks) for i, t in enumerate(auto_toks, 1)]
        + [(t, f"[ANON_SUP_E{i:02d}]", True, False) for i, t in enumerate(exp_toks, 1)],
        [(t, False, t in ib_toks) for t in auto_toks] + [(t, True, False) for t in exp_toks],
    )
    ev_idx_p = safe_subpath(vdir, "evidence/evidence_index.json")
    ev_idx = read_json(ev_idx_p) if ev_idx_p.is_file() else {"schema": "lca-bench-evidence-index/1", "items": []}
    ev_map = dict(mdoc.get("evidence_id_map") or {})
    vis = {f["rel"]: f for f in (vman.get("visible_files") or []) if isinstance(f, dict) and f.get("rel")}
    unavail, added, rejected, now = list(vman.get("unavailable_evidence_requests") or []), [], [], utc_now()

    def _reject(scope: str, reason: str, note: str) -> None:
        rec = {"request_id": request_id, "scope_missing": scope, "reason": reason, "recorded_at": now, "r11_note": note}
        unavail.append(rec); rejected.append(rec)

    docs = mdoc.get("unpackaged_documents", {})
    by_alias = {d["alias"]: key for key, d in docs.items()}
    for idx, req in enumerate(requests, 1):
        alias = str(req.get("doc_alias") or "")
        doc_id = alias if alias in docs else by_alias.get(alias)
        scope = doc_id or anon.scrub_text(str(req.get("scope") or req.get("label") or f"request_{idx}"))
        if doc_id:
            ev_idx.get("requestable", {}).pop(doc_id, None)
        if req.get("authorized") is not True:
            _reject(scope, "unauthorized", "未获授权仅记录缺失范围，不得据此断言外界无披露。")
            continue
        src_raw, lbl = req.get("src"), str(req.get("label") or "")
        if doc_id:
            alias = docs[doc_id]["alias"]
        if not src_raw and req.get("study_dir") and alias:
            from ..frozen import sha as _l2_sha
            from ..locators import safe_resolve as _l2_safe_resolve
            sdir = Path(req["study_dir"]); check_no_symlink_target(sdir)
            d_ent = (read_json(safe_subpath(sdir, "intake.json")).get("documents") or {}).get(alias)
            if isinstance(d_ent, dict) and d_ent.get("file"):
                cand = _l2_safe_resolve(sdir / "evidence", str(d_ent["file"]))
                if cand.is_file() and (not d_ent.get("sha256") or _l2_sha(cand.read_bytes()) == d_ent["sha256"]):
                    src_raw, lbl = cand, lbl or alias
        if not src_raw:
            _reject(scope, "not_available", "材料不可获得，保留缺口并继续可完成判断。")
            continue
        src_p = Path(src_raw)
        try:
            _check_safe_evidence_source(src_p, lbl or src_p.name)
        except ValueError as exc:
            _reject(scope, f"blocked:{exc}", "不安全材料已隔离。")
            continue
        if doc_id and sha256_file(src_p) != docs[doc_id]["sha256"]:
            _reject(scope, "not_available", "补件与本版原件不一致，请核对研究版次。")
            continue
        prov = str(req.get("provenance") or "source_document")
        require(prov != "verified_fact" and prov in ALLOWED_PROVENANCE_TAGS, f"invalid provenance: {prov!r}")
        ev_id = f"EV-SUP-{sum(1 for k in ev_map if k.startswith('EV-SUP-')) + 1:03d}"
        rel_dst, ent, mode = _stage_evidence_artifact(src_p, dst_root=vdir, rel_dir="evidence/supplemental", ev_id=ev_id, anonymizer=anon, provenance=prov, vetted_excerpt=str(req.get("vetted_excerpt") or ""))
        if leaks := anon.find_leaks(safe_subpath(vdir, rel_dst).read_text(encoding="utf-8")):
            safe_subpath(vdir, rel_dst).unlink(missing_ok=True)
            raise ValueError(f"supplemental_leak_detected: {rel_dst}({leaks})")
        ent.update({"acquired_at": now, "request_id": request_id})
        vis[rel_dst] = ent
        ev_idx["items"].append({"evidence_id": ev_id, "rel": rel_dst, "sha256": ent["sha256"], "clean_mode": mode, "acquired_at": now, "request_id": request_id, "provenance": prov, "source_kind": "supplement"})
        if doc_id:
            ev_idx["items"][-1]["document_id"] = doc_id
        ev_map[ev_id] = {"original_alias": lbl or src_p.name, "original_file": src_p.name, "original_sha256": sha256_file(src_p), "staged_rel": rel_dst, "request_id": request_id, "acquired_at": now}
        added.append(ev_id)

    write_json(ev_idx_p, ev_idx)
    vis["evidence/evidence_index.json"] = _file_entry(ev_idx_p, "evidence/evidence_index.json", provenance="source_document")
    vman.update({"view_revision": int(vman.get("view_revision", 1)) + 1, "updated_at": now, "visible_files": sorted(vis.values(), key=lambda x: x["rel"]), "visible_files_count": len(vis), "unavailable_evidence_requests": unavail})
    write_json(vman_p, vman)
    mdoc.update({"evidence_id_map": ev_map, "derived_view_manifest_sha256": sha256_file(vman_p)})
    return {"view_revision": vman["view_revision"], "added_evidence_ids": added, "unavailable_requests": rejected, "manifest": vman}


def _scan_nested_ts(obj: Any, cutoff: datetime, label: str, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in _TS_KEYS and v is not None:
                require(isinstance(v, str) and bool(v.strip()), f"unparseable timestamp in {label} at {path}.{k}")
                require(parse_iso_utc(v) <= cutoff, f"post-cutoff timestamp in {label} at {path}.{k}: {v}")
            else:
                _scan_nested_ts(v, cutoff, label, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _scan_nested_ts(item, cutoff, label, f"{path}[{i}]")


def verify_view_files_on_disk(view_dir: Path, vman: Dict[str, Any]) -> List[str]:
    vdir, vis = Path(view_dir), vman.get("visible_files")
    if not isinstance(vis, list) or not vis:
        return ["view_manifest has empty or invalid visible_files"]
    errs: List[str] = []
    seen = {"view_manifest.json"}
    for entry in vis:
        if not isinstance(entry, dict) or not entry.get("rel") or not entry.get("sha256"):
            errs.append("invalid visible_files entry in view_manifest")
            continue
        rel = str(entry["rel"])
        try:
            fp = safe_subpath(vdir, rel)
            require(fp.relative_to(vdir).as_posix() == rel and rel not in seen, "duplicate/noncanonical path")
            require(not any(part.startswith(".") for part in Path(rel).parts), "hidden path")
            seen.add(rel)
        except ValueError as exc:
            errs.append(f"unsafe view file path {rel!r}: {exc}")
            continue
        if not fp.is_file():
            errs.append(f"missing view file on disk: {rel}")
        elif sha256_file(fp) != entry["sha256"]:
            errs.append(f"view file tampered after manifest generation: {rel}")
    if vman.get("visible_files_count") != len(vis):
        errs.append("view file count mismatch")
    for cur, dirs, files in os.walk(vdir, followlinks=False):
        folder = Path(cur)
        for name in dirs:
            if (folder / name).is_symlink() or name.startswith("."):
                errs.append("hidden or symlinked view directory")
        for name in files:
            if (folder / name).relative_to(vdir).as_posix() not in seen:
                errs.append("unregistered file in view")
    return errs


def build_blind_decision_view(
    out_dir: Path, *, case_id: str, run_id: str, decision_id: str, neutral_question: str,
    mode: str = "strict_ex_ante", decision_cutoff: Optional[str] = None,
    material_specs: Sequence[Dict[str, Any]] = (), info_boundary: Optional[Dict[str, Any]] = None, force: bool = False,
) -> Dict[str, Any]:
    require(mode in ("strict_ex_ante", "retrospective_snapshot"), f"invalid mode: {mode!r}")
    specs = list(material_specs)
    cutoff_dt = parse_iso_utc(str(decision_cutoff)) if (mode == "strict_ex_ante" or decision_cutoff is not None) else None
    if mode == "strict_ex_ante":
        require(len(specs) >= 1, "strict_ex_ante requires at least one time-verified pre-cutoff material; use mode='retrospective_snapshot' when no contemporary evidence exists")
    elig = "strict_ex_ante_eligible" if mode == "strict_ex_ante" else "retrospective_only_not_ex_ante"
    protected = [Path(s["src"]) for s in specs if isinstance(s, dict) and s.get("src") is not None]
    root = guard_output_dir(Path(out_dir), marker_file="view_manifest.json", force=force, protected_paths=protected)
    root.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=".l3-bd-", dir=str(root.parent)) as tmp:
        stage = Path(tmp) / "stage"; stage.mkdir(mode=0o700)
        card_p = safe_subpath(stage, "question_card.json")
        write_json(card_p, {"schema": "lca-bench-blind-question/1", "case_id": case_id, "run_id": run_id, "decision_id": decision_id, "mode": mode, "neutral_question": neutral_question, "decision_cutoff": decision_cutoff, "info_boundary": dict(info_boundary or {}), "ex_ante_eligibility": elig})
        if mode == "strict_ex_ante":
            _scan_nested_ts(read_json(card_p), cutoff_dt, "question_card.json")
        staged, contemporary = [_file_entry(card_p, "question_card.json", availability_class="question_card")], 0

        for idx, spec in enumerate(specs):
            rel, avail = str(spec.get("rel_dst") or "").strip(), str(spec.get("availability_class") or "unknown_time")
            tbasis, avail_at = str(spec.get("time_basis") or ""), spec.get("available_at")
            require(bool(rel) and avail in ALLOWED_MATERIAL_AVAILABILITY, f"invalid material_specs[{idx}]")
            if mode == "strict_ex_ante":
                assert cutoff_dt is not None
                require(avail in STRICT_EX_ANTE_AVAILABILITY, f"strict_ex_ante rejected {rel!r} (availability={avail!r})")
                require(bool(tbasis.strip()) and not _UNSAFE_TIME_RE.search(tbasis), f"unsafe/missing time_basis for {rel!r}")
                require(avail_at is not None and parse_iso_utc(str(avail_at)) <= cutoff_dt, f"post-cutoff/missing available_at for {rel!r}")
                contemporary += 1
            dst = safe_subpath(stage, rel)
            if spec.get("src") is not None:
                src_p = Path(spec["src"]); _check_safe_evidence_source(src_p, rel)
                dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src_p, dst)
                if mode == "strict_ex_ante" and cutoff_dt is not None:
                    if dst.suffix.lower() == ".json":
                        _scan_nested_ts(read_json(dst), cutoff_dt, rel)
                    elif dst.suffix.lower() == ".jsonl":
                        for ln, line in enumerate(dst.read_text(encoding="utf-8-sig").splitlines(), 1):
                            if line.strip():
                                _scan_nested_ts(json.loads(line), cutoff_dt, f"{rel}#L{ln}")
            elif "payload" in spec:
                require(not _FORBIDDEN_SRC_RE.search(rel), f"blocked payload path: {rel}")
                if mode == "strict_ex_ante" and cutoff_dt is not None:
                    _scan_nested_ts(spec["payload"], cutoff_dt, rel)
                write_json(dst, spec["payload"])
            else:
                raise ValueError(f"material_specs[{idx}] requires 'src' or 'payload'")
            staged.append(_file_entry(dst, rel, availability_class=avail, available_at=avail_at, time_basis=tbasis))

        manifest = {
            "schema": BLIND_DECISION_VIEW_SCHEMA, "stage": "blind_decision", "mode": mode, "ex_ante_eligibility": elig,
            "case_id": case_id, "run_id": run_id, "decision_id": decision_id, "decision_cutoff": decision_cutoff,
            "contemporary_materials_count": contemporary, "created_at": utc_now(),
            "visible_files_count": len(staged), "visible_files": sorted(staged, key=lambda x: x["rel"]),
        }
        write_json(stage / "view_manifest.json", manifest)
        require(not verify_view_files_on_disk(stage, manifest), "invalid blind material set")
        atomic_replace_dir(stage, root, marker_file="view_manifest.json", force=force, protected_paths=protected)
    return manifest


def lock_blind_decision_record(record_path: Path, *, view_manifest_path: Path, lock_path: Optional[Path] = None) -> Dict[str, Any]:
    rec_p, vman_p = Path(record_path), Path(view_manifest_path)
    check_no_symlink_target(rec_p); check_no_symlink_target(vman_p)
    vman, rec = read_json(vman_p), read_json(rec_p)
    require(vman.get("schema") == BLIND_DECISION_VIEW_SCHEMA and isinstance(rec, dict), "invalid blind decision view or record")
    require(not (ferrs := verify_view_files_on_disk(vman_p.parent, vman)), "blind decision view integrity check failed: " + "; ".join(ferrs[:4]))
    for k in ("case_id", "run_id", "decision_id"):
        require(rec.get(k) == vman.get(k), f"{k} mismatch with blind decision view")

    contemporary_rels = {f["rel"] for f in (vman.get("visible_files") or []) if isinstance(f, dict) and f.get("rel") and f.get("availability_class") in STRICT_EX_ANTE_AVAILABILITY}
    if vman.get("mode") == "strict_ex_ante":
        require(len(contemporary_rels) >= 1, "strict_ex_ante view lacks time-verified contemporary materials; cannot grant strict_ex_ante_eligible")
        require(rec.get("decision_cutoff") is not None and parse_iso_utc(str(rec["decision_cutoff"])) == parse_iso_utc(str(vman["decision_cutoff"])), "decision_cutoff mismatch")
    elif rec.get("claimed_strict_ex_ante") is True:
        raise ValueError("retrospective_snapshot view cannot declare claimed_strict_ex_ante=True")

    judgment, rationale = str(rec.get("judgment") or "").strip(), str(rec.get("rationale") or "").strip()
    require(bool(judgment), "blind decision record requires non-empty judgment")
    require(bool(rationale), "blind decision record requires non-empty rationale")
    visible_rels = {f["rel"] for f in (vman.get("visible_files") or []) if isinstance(f, dict) and f.get("rel")}
    refs = rec.get("refs")
    if judgment not in ("U", "N/A"):
        require(isinstance(refs, list) and len(refs) >= 1, "substantive blind decision judgment requires non-empty refs")
        _validate_refs_in_manifest(refs, visible_rels, "blind_decision.refs")
        if vman.get("mode") == "strict_ex_ante":
            ref_paths = {_extract_ref_path(str(r)) for r in refs}
            require(any(rp in contemporary_rels or any(cr.startswith(rp.rstrip("/") + "/") for cr in contemporary_rels) for rp in ref_paths), "strict_ex_ante judgment must cite at least one time-verified contemporary material")
    elif isinstance(refs, list) and refs:
        _validate_refs_in_manifest(refs, visible_rels, "blind_decision.refs")

    rec_sha = sha256_file(rec_p)
    os.chmod(rec_p, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    lpath = Path(lock_path) if lock_path is not None else rec_p.with_name("blind_decision.lock.json")
    lock_doc = {
        "schema": BLIND_DECISION_LOCK_SCHEMA, "case_id": vman["case_id"], "run_id": vman["run_id"], "decision_id": vman["decision_id"],
        "mode": vman["mode"], "ex_ante_eligibility": vman["ex_ante_eligibility"], "decision_cutoff": vman.get("decision_cutoff"),
        "contemporary_materials_count": len(contemporary_rels), "view_manifest_sha256": sha256_file(vman_p),
        "record_file": rec_p.name, "record_sha256": rec_sha, "canonical_sha256": canonical_json_sha256(rec), "locked_at": utc_now(),
    }
    write_json(lpath, lock_doc)
    os.chmod(lpath, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return lock_doc


def verify_blind_decision_lock(
    record_path: Path, *, lock_path: Path, expected_case_id: str, expected_run_id: str,
    expected_decision_id: str, expected_cutoff: Optional[str] = None, view_manifest_path: Optional[Path] = None,
) -> Dict[str, Any]:
    rec_p, lk, errs = Path(record_path), read_json(Path(lock_path)), []
    if lk.get("schema") != BLIND_DECISION_LOCK_SCHEMA:
        errs.append("invalid_lock_schema")
    for k, exp in (("case_id", expected_case_id), ("run_id", expected_run_id), ("decision_id", expected_decision_id)):
        if lk.get(k) != exp:
            errs.append(f"{k}_lock_reuse_rejected")
    if expected_cutoff is not None and (not lk.get("decision_cutoff") or parse_iso_utc(str(lk["decision_cutoff"])) != parse_iso_utc(expected_cutoff)):
        errs.append("decision_cutoff_lock_mismatch")
    if not rec_p.is_file() or sha256_file(rec_p) != lk.get("record_sha256"):
        errs.append("record_sha256_mismatch")
    if view_manifest_path is not None:
        vp = Path(view_manifest_path)
        if not vp.is_file() or sha256_file(vp) != lk.get("view_manifest_sha256"):
            errs.append("view_manifest_sha256_mismatch")
        else:
            errs.extend(verify_view_files_on_disk(vp.parent, read_json(vp)))
    return {"ok": not errs, "errors": errs, "ex_ante_eligibility": lk.get("ex_ante_eligibility")}


# Resolve historical SDK imports only on explicit access.
_V8_PUBLIC = (
    "ALLOWED_CLAIM_STATES", "ALLOWED_EX_ANTE_JUDGMENTS", "ALLOWED_RESOLUTION_MODES",
    "ALLOWED_SCOPES", "ALLOWED_TRACE_OBSERVABILITY", "EX_ANTE_LOCK_SCHEMA", "R11_POOLING_ONLY_STATES",
    "VIEW_MANIFEST_SCHEMA", "build_discovery_view", "build_ex_ante_view", "build_ex_post_view",
    "lock_ex_ante_record", "verify_ex_post_record",
)
_V8_EXPORTS = _V8_PUBLIC + (
    "ALLOWED_BASIS_SCOPES", "ALLOWED_CLAIM_KINDS", "ALLOWED_COLLATERAL_SHIFT", "ALLOWED_CONFLICT_HANDLING",
    "ALLOWED_CROSS_EDGE_BOOL", "ALLOWED_EP_GAIN", "ALLOWED_KNOWLEDGE_RETENTION", "ALLOWED_VERIFY_DISCRIMINABILITY",
)
__all__ = [k for k in globals() if not k.startswith("_")] + list(_V8_EXPORTS)


def __getattr__(name):
    if name in _V8_EXPORTS:
        from . import legacy_v8
        return getattr(legacy_v8, name)
    raise AttributeError(name)
