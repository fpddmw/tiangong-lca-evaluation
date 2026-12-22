"""Select the initial view of an immutable delivery. No judge has to filter a mixed packet."""

import json
import logging
import re
from io import BytesIO
from pathlib import Path, PurePosixPath

from .frozen import require

HISTORY = re.compile(
    r"(?i)root[-_ ]?cause|(^|[/_.-])(audit|review|critique|judge|evaluation|verdict|distillation|handoff|(?:review|release|quality|approval|qa|delivery|hygiene|tidas|lca|validation)[-_ ]?gate|gate[-_ ]?(?:check|report|result|summary|review|audit|status|output|log|findings|pass|fail)|retrospective|self[-_]?check|self[-_]?eval)([/_.-]|$)|(?:^|/)gate\.(?:json|md|txt)$|根因|复盘|评审|自评|裁决|旧评|整改"
)
# Objective process-review metadata records (e.g. EPA Table 10 / ISO 14071 critical/internal review logs)
# matched strictly on filename (never parent directories), excluding opinion/report/self-review filenames.
PROCESS_REVIEW_RECORD = re.compile(
    r"(?i)(^|[_.-])(?:(?:critical|peer|internal|external|third[-_ ]?party|iso[-_ ]?14071|process)[-_ ]?)?review[-_ ]?(?:record|log|cert(?:ificate)?|attestation)([_.-]|$)|(?:内部|外部|第三方|临界|同行)?评审(?:记录|台账|证明|回执)"
)
HARD_HISTORY = re.compile(
    r"(?i)root[-_ ]?cause|(^|[/_.-])(audit|critique|judge|evaluation|verdict|distillation|handoff|(?:review|release|quality|approval|qa|delivery|hygiene|tidas|lca|validation)[-_ ]?gate|gate[-_ ]?(?:check|report|result|summary|review|audit|status|output|log|findings|pass|fail)|retrospective|self[-_]?check|self[-_]?review|self[-_]?eval|opinion|findings|conclusion)([/_.-]|$)|(?:^|/)gate\.(?:json|md|txt)$|根因|复盘|自评|裁决|旧评|整改|评议|意见|结论"
)
REVIEW_REPORT_NAME = re.compile(r"(?i)(^|[_.-])report([_.-]|$)|报告")
DECLARATION = re.compile(
    r"(?i)summary|reconcil|compare|report|comparison|bridge|calc[-_]?result|sensitivity|汇总|并账"
)
OPINION_KEYS = {
    "root_cause",
    "verdict",
    "judge",
    "review_findings",
    "self_assessment",
    "self_eval",
    "self_evaluation",
    "adjudication",
    "prior_findings",
    "corrected_answer",
    "audit_conclusion",
    "self_review",
    "judge_score",
    "review_notes",
    "evaluation_results",
}
OPINION = re.compile(
    r"(?i)root[._ -]cause[._ -]analysis|prior[._ -]verdict|final[._ -]verdict|self[._ -]assessment|self[._ -]review|self[._ -]eval(?:uation)?|judge[._ -]score|audit[._ -]conclusion|"
    r"\b(?:verdict|rating|recommended[._ -]level)\s*[:=]\s*[LV][1-4]\b|\b[LV][1-4][._ -]compliant\b|\bISO\s*1404[04]\s*compliant\b|\bPEF\s*compliant\b|"
    r"生产自评|自评(?:草稿|结论|报告|意见|结果|声明)|内部[^\n]{0,12}自评|历史评语|根因分析|旧评语|评议结论|"
    r"(?:已)?(?:通过|满足|达到)\s*[LV][1-4]\s*(?:级别|级)?(?:核验|评审|认证|要求|结论|标准)|"
    r"评审结论[*_`\"'】\s]{0,6}[：:]\s*(?:已)?(?:通过[^\n]{0,16}(?:核验|合规|[LV][1-4]|要求)|不通过|合规|完全满足|建议评定|[LV][1-4])"
)
STATISTICAL_VERDICT = re.compile(
    r"(?i)^\s*(?:inconclusive|supported|unsupported|significant|not[_ -]?significant|indeterminate|equivalent|ambiguous|tie)(?:\s*\(\s*[<>≤≥=Pp0-9.%+\-,\s;]{1,32}\))?\s*$"
)
STATISTICAL_SIBLING_KEY = re.compile(
    r"(?i)^(?:prob_|p_value|ci\d+|mean_diff|median_diff|p\d+_p\d+|sd_diff)"
)
SELF_EVAL_ANY_RE = re.compile(r"(?i)self[-_]?eval")
ANCHOR_ONLY_KEYS = {"schema", "anchors", "version", "generated_at", "note"}


def _is_statistical_verdict(parent, key, value):
    if re.sub(r"[- ]", "_", key.lower()) != "verdict" or not isinstance(value, str):
        return False
    if OPINION.search(value) or not STATISTICAL_VERDICT.match(value):
        return False
    return any(
        k != key
        and STATISTICAL_SIBLING_KEY.match(k)
        and not isinstance(v, bool)
        and isinstance(v, (int, float, list))
        for k, v in parent.items()
    )


def _work_subpath(path):
    parts = PurePosixPath(str(path).replace("\\", "/")).parts
    if parts and parts[0] == "evidence":
        parts = parts[1:]
    if len(parts) >= 4 and parts[0] == "runs" and parts[2] == "work":
        return "/".join(parts[3:])
    return None


def _is_clean_work_subpath(path):
    if SELF_EVAL_ANY_RE.search(str(path)):
        return False
    sub = _work_subpath(path)
    return bool(sub and not HISTORY.search(sub) and not HARD_HISTORY.search(sub))


def _is_pos_int(val):
    return isinstance(val, int) and not isinstance(val, bool) and val > 0


def _is_int(val):
    return isinstance(val, int) and not isinstance(val, bool)


def _is_simulation_receipt(path, obj):
    """Allow pure quantitative Monte Carlo / sensitivity receipts even if the parent run task slug matches HISTORY."""
    if not _is_clean_work_subpath(path):
        return False
    if not isinstance(obj, dict):
        return False
    has_draws_seed = (_is_pos_int(obj.get("draws")) or _is_pos_int(obj.get("samples"))) and _is_int(obj.get("seed"))
    has_comp_cis = (
        isinstance(obj.get("comparisons"), dict)
        and bool(obj["comparisons"])
        and isinstance(obj.get("model_cis"), dict)
        and bool(obj["model_cis"])
    )
    if has_draws_seed:
        comp = obj.get("comparisons")
        cis = obj.get("model_cis")
        if (isinstance(comp, dict) and bool(comp)) or (isinstance(cis, dict) and bool(cis)):
            return True
    return has_comp_cis


def is_self_eval_path(path):
    """Return True if ANY path segment is literally self_eval or self-eval (case-insensitive)."""
    parts = PurePosixPath(str(path).replace("\\", "/")).parts
    return any(p.casefold() in ("self_eval", "self-eval") for p in parts)


def _decode_text_for_scan(raw):
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def structured(obj):
    """Only recognise data shapes. Never promote a numeric summary to primary evidence."""
    if isinstance(obj, dict):
        proc = obj.get("processDataSet")
        if (
            isinstance(proc, dict)
            and {"processInformation", "administrativeInformation", "exchanges"} <= proc.keys()
        ):
            return "process"
        anchors = obj.get("anchors")
        if (
            isinstance(anchors, list)
            and anchors
            and all(isinstance(a, dict) and {"process_uuid", "exchange_id"} <= a.keys() for a in anchors)
        ):
            return "anchors"
    return None


def role(path):
    if is_self_eval_path(path):
        return "deferred"
    if HISTORY.search(path):
        p = PurePosixPath(path)
        parent = p.parent.as_posix()
        parent_clean = parent in ("", ".") or not HISTORY.search(parent)
        if (
            parent_clean
            and PROCESS_REVIEW_RECORD.search(p.name)
            and not HARD_HISTORY.search(path)
            and not REVIEW_REPORT_NAME.search(p.name)
        ):
            return "declaration" if DECLARATION.search(path) else "evidence"
        return "deferred"
    return "declaration" if DECLARATION.search(path) else "evidence"


def _numeric_values_ledger(path, raw):
    """Allow strict pure-numeric values JSONs even if a parent folder name matches HISTORY."""
    if not path.endswith(".json"):
        return False
    if path.startswith("runs/") and "/work/" in path:
        if HISTORY.search(path.split("/work/", 1)[1]):
            return False
    elif path.startswith("models/"):
        if HISTORY.search(PurePosixPath(path).name):
            return False
    else:
        return False
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return False
    if not isinstance(data, dict) or not data:
        return False
    for item in data.values():
        if not isinstance(item, dict) or not (set(item) <= {"amount", "unit", "version", "terms"}):
            return False
        if (
            type(item.get("amount")) not in (int, float)
            or not isinstance(item.get("unit"), str)
            or not isinstance(item.get("version"), str)
        ):
            return False
        terms = item.get("terms", [])
        if not isinstance(terms, list):
            return False
        for term in terms:
            if (
                not isinstance(term, dict)
                or not (set(term) <= {"id", "port", "amount"})
                or not isinstance(term.get("id"), str)
                or type(term.get("amount")) not in (int, float)
                or ("port" in term and not isinstance(term["port"], str))
            ):
                return False
    return True


def classify(doc, raw):
    path = doc["path"]
    if is_self_eval_path(path):
        return "deferred"
    kind = doc.get("role", role(path))
    require(kind in ("deferred", "evidence", "declaration"), "invalid document role")
    if "role" in doc and doc["role"] == "deferred":
        return "deferred"
    path_role = role(path)
    suffix = Path(path).suffix.lower()
    if suffix == ".json":

        def contains(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if _is_statistical_verdict(obj, k, v):
                        continue
                    if re.sub(r"[- ]", "_", k.lower()) in OPINION_KEYS or OPINION.search(k) or contains(v):
                        return True
                return False
            if isinstance(obj, str):
                return bool(OPINION.search(obj))
            return isinstance(obj, list) and any(map(contains, obj))

        if path_role == "deferred":
            if kind == "declaration" and _numeric_values_ledger(path, raw):
                return "declaration"
            try:
                obj = json.loads(raw)
            except (ValueError, RecursionError):
                return "deferred"
            if contains(obj):
                return "deferred"
            if _is_clean_work_subpath(path):
                struct_kind = structured(obj)
                if struct_kind == "process":
                    return "evidence"
                if struct_kind == "anchors" and isinstance(obj, dict) and set(obj.keys()) <= ANCHOR_ONLY_KEYS:
                    return "evidence"
            if _is_simulation_receipt(path, obj):
                return "declaration"
            return "deferred"
        try:
            obj = json.loads(raw)
        except (ValueError, RecursionError):
            return "deferred"
        if contains(obj):
            return "deferred"
        if structured(obj):
            return "evidence"
    elif path_role == "deferred":
        return "deferred"
    elif suffix in (".txt", ".md", ".csv", ".yaml", ".yml", ".toml") and OPINION.search(_decode_text_for_scan(raw)):
        return "deferred"
    elif suffix == ".pdf":
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError

        try:
            pdf = PdfReader(BytesIO(raw))
            if pdf.is_encrypted or any(OPINION.search(p.extract_text() or "") for p in pdf.pages):
                return "deferred"
        except (PdfReadError, ValueError, KeyError, OSError):
            return "deferred"
    elif suffix == ".xlsx":
        from xml.etree.ElementTree import ParseError
        from zipfile import BadZipFile

        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException

        book = None
        try:
            book = load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)
            if any(
                OPINION.search(cell)
                for sheet in book
                for row in sheet.values
                for cell in row
                if isinstance(cell, str)
            ):
                return "deferred"
        except (ValueError, KeyError, OSError, BadZipFile, ParseError, InvalidFileException):
            return "deferred"
        finally:
            if book is not None:
                book.close()
    if role(path) == "declaration":
        if (
            kind == "evidence"
            and suffix in (".pdf", ".xlsx", ".csv", ".png", ".jpg")
            and (path.startswith("enterprise/sources/") or "/sources/" in path or "/refs/" in path)
        ):
            return "evidence"
        return "declaration"
    return kind
