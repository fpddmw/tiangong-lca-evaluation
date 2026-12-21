"""Read only pinned files. Production opinions and task logs stay out of first review."""

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

HUMAN_KIND_SET = frozenset(
    {
        "user",
        "human",
        "user_message",
        "user_prompt",
        "user_input",
        "human_input",
        "human_message",
        "human_feedback",
        "human_intervention",
        "operator",
        "feedback",
        "prompt",
        "reviewer",
        "expert",
        "engineer",
    }
)
ASSISTANT_KIND_SET = frozenset({"assistant", "agent", "model", "assistant_message", "modeler"})
TOOL_KIND_SET = frozenset({"tool", "tool_call", "tool_result", "command", "exec"})
_NON_HUMAN_ACTOR_RE = re.compile(
    r"(?i)(^|[^a-z])(assistant|agent|modeler?|ai|tool|system|bot|erp|mes|script)([^a-z]|$)|助手|系统|机器人|脚本"
)
_HUMAN_ACTOR_RE = re.compile(
    r"(?i)(^|[^a-z])(human|user|reviewer|expert|engineer|owner|client|stakeholder|operator)([^a-z]|$)"
)
HUMAN_ZH_TOKENS = ("用户", "人工", "专家", "工程师", "负责人", "审稿", "评审人", "企业代表", "甲方", "客户")


def infer_actor(ev):
    """Identify the event actor cleanly across human-team logs and AI-assisted session logs."""
    if not isinstance(ev, dict):
        return "unknown"
    for key in ("actor", "role", "speaker"):
        val = ev.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    kind = str(ev.get("kind") or ev.get("event") or "").strip().casefold()
    if kind in HUMAN_KIND_SET:
        return "human"
    if kind in ASSISTANT_KIND_SET:
        return "assistant"
    if kind in TOOL_KIND_SET or ev.get("tool") or ev.get("call"):
        return "tool"
    if kind == "system":
        return "system"
    return kind or "note"


def is_human_event(ev):
    """True when an event represents a Human-in-the-Loop prompt, correction, handover, or review."""
    if not isinstance(ev, dict):
        return False
    if ev.get("human_in_the_loop") is True:
        return True
    if ev.get("human_in_the_loop") is False:
        return False
    actor_raw = ""
    for key in ("actor", "role", "speaker"):
        val = ev.get(key)
        if isinstance(val, str) and val.strip():
            actor_raw = val.strip()
            break
    if actor_raw:
        if _NON_HUMAN_ACTOR_RE.search(actor_raw):
            return False
        if _HUMAN_ACTOR_RE.search(actor_raw) or any(tok in actor_raw for tok in HUMAN_ZH_TOKENS):
            return True
    kind_low = str(ev.get("kind") or ev.get("event") or "").strip().casefold()
    return kind_low in HUMAN_KIND_SET


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, digest):
    require(re.fullmatch(r"[0-9a-f]{64}", digest) and not path.is_symlink(), f"untrusted {path}")
    raw = path.read_bytes()
    require(sha(raw) == digest, f"digest mismatch {path}")
    return raw


def tool_summary(obj):
    """A delivery cannot inject arbitrary tool arguments or raw output as a summary."""
    if not isinstance(obj, dict):
        return {}
    result = {}
    for field in ("input", "output"):
        block = obj.get(field)
        if not isinstance(block, dict):
            continue
        digest = block.get("sha256")
        counts = {
            k: v
            for k, v in block.items()
            if k in {"bytes", "lines", "items", "matches", "results", "rows"} and type(v) is int and v >= 0
        }
        if isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest):
            counts["sha256"] = digest
        if counts:
            result[field] = counts
    if obj.get("status") in ("success", "completed", "failed", "error", "cancelled", "ok", "done"):
        result["status"] = obj["status"]
    if type(obj.get("exit_code")) is int:
        result["exit_code"] = obj["exit_code"]
    # Only a typed action and an explicit executable version can establish identity.
    # An input/output digest is not a script identity.
    if obj.get("action") in ("execute", "read", "write", "copy", "search", "solve"):
        result["action"] = obj["action"]
    if isinstance(obj.get("script_sha256"), str) and re.fullmatch(r"[a-f0-9]{64}", obj["script_sha256"]):
        result["script_sha256"] = obj["script_sha256"]
    for key in ("cost", "human_seconds", "tokens_in", "tokens_out", "rework_seconds"):
        val = obj.get(key)
        if type(val) in (int, float) and 0 <= val < float("inf"):
            result[key] = val
    if "cost" in result and re.fullmatch("[A-Z]{3}", str(obj.get("currency", ""))):
        result["currency"] = obj["currency"]
    params = obj.get("parameters")
    if isinstance(params, dict):
        safe = {}
        for k, v in params.items():
            if k in ("startline", "endline", "limit", "offset", "maxresults") and type(v) is int:
                safe[k] = v
            if not isinstance(v, str) or re.search(
                r"(?i)password|passwd|token|key\b|secret|auth|credential|cookie|bearer|session|private|sk-|gh[pousr]_|[a-zA-Z0-9_-]{32,}",
                v,
            ):
                continue
            if k == "program" and re.fullmatch(r"[\w.-]{1,32}", v):
                safe[k] = v
            if k in (
                "path",
                "file",
                "targetfile",
                "filepath",
                "absolutepath",
                "inputfile",
                "outputfile",
            ) and re.fullmatch(r"[\w-][\w.-]{0,80}\.(?:json|csv|xlsx|pdf|md|txt|py)", v):
                safe[k] = v
            if (
                k == "query"
                and re.fullmatch(r"[\w .()，。-]{1,150}", v)
                and not re.search(r"[a-zA-Z0-9_-]{22,}|\d{8,}", v)
            ):
                safe[k] = v
        if safe:
            result["parameters"] = safe
    return result


class Snapshot:
    def __init__(self, config, label, *, timeline=False):
        require(isinstance(label, str), "invalid label")
        self.timeline = timeline
        require(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", label), "invalid label")
        self.base = Path(config["project"]).resolve() / "trajectory"
        self.dir = self.base / label
        require(
            not any(x.is_symlink() for x in (self.base, self.dir, self.base / "_files")), "linked archive"
        )
        digest = config["lock"][label]
        self._m = json.loads(checked(self.dir / "manifest.json", digest))
        require(self._m["label"] == label, label)
        self.files = self._m["files"]
        self.audit = {"manifest": digest, "inputs": {}}

    def blob(self, name):
        parts = PurePosixPath(name).parts
        require(len(parts) >= 3 and ".." not in parts, name)
        if self.timeline:
            allowed = parts[0] == "runs" and len(parts) == 3 and parts[2] == "handoff.json"
        else:
            allowed = (parts[:2] == ("enterprise", "sources") and name.endswith(".pdf")) or (
                parts[0] == "runs"
                and name.endswith(".json")
                and (parts[2] == "work" or parts[-1] in {"gate-report.json", "evidence-anchors.json"})
            )
        require(allowed and not set(parts).intersection(("evaluation", "distillation", "trajectory")), name)
        key = self.files[name]
        data = checked(self.base / "_files" / key, key)
        self.audit["inputs"][name] = key
        return data

    def get(self, name):
        return json.loads(self.blob(name))

    def evidence(self):
        require(not self.timeline, "separate access")
        rows = []
        for path in self.files:
            if not re.fullmatch(r"runs/[^/]+/(work/)?evidence-anchors.json", path):
                continue
            base = "/".join(path.split("/")[:2]) + "/"
            gate = self.get(base + "gate-report.json")
            entries = self.get(path)["anchors"]
            bad = [
                n
                for n, e in enumerate(entries)
                if not e.get("source_sha256")
                or self.files.get(base + e["source_relpath"]) != e["source_sha256"]
            ]
            rows.append(
                dict(
                    group=base,
                    strict=gate["ok"] and gate["checks"]["strict"],
                    anchors=len(entries),
                    source_hash_mismatches=bad,
                    file=path,
                )
            )
        return rows

    def timeline_index(self):
        require(self.timeline, "timeline only")
        m = self._m
        raw = checked(self.dir / "events.jsonl", m["events_sha256"])
        rows = raw.splitlines()
        require(len(rows) == m["count"], "count")
        tasks = {}
        for child in m["children"]:
            tasks.setdefault(child["session"], []).append(child["task"])
        events = []
        for n, line in enumerate(rows, 1):
            e = json.loads(line)
            actor = infer_actor(e)
            events.append(
                {
                    "row": n,
                    "at": e.get("at"),
                    "kind": e["event"],
                    "actor": actor,
                    "human_in_the_loop": is_human_event(e),
                    "version": e.get("version"),
                    "stage": e.get("stage"),
                    "session": e.get("session", m.get("session")),
                    "tasks": tasks.get(e.get("session", m.get("session")), []),
                    "text": e.get("text"),
                    "tool": e.get("name"),
                    "call": e.get("call", e.get("id")),
                    "turn": e.get("turn"),
                    "source_line": e.get("line"),
                    "source_id": sha(str(e.get("source", "")).encode()),
                    "step": e.get("step", e.get("index")),
                    "status": e.get("status"),
                    "tool_kind": e.get("kind"),
                    "evidence": tool_summary(e.get("evidence")),
                }
            )
        decisions = []
        for task in m["tasks"]:
            path = f"runs/{task}/handoff.json"
            if path not in self.files:
                continue
            for j, item in enumerate(self.get(path).get("decisions", [])):
                decisions.append(
                    dict(
                        task=task,
                        pointer=f"{path}#/decisions/{j}",
                        topic=(
                            item.get("topic") or item.get("category") or item.get("id")
                            if isinstance(item, dict)
                            else None
                        ),
                        claimed_by_author=True,
                        statement=item,
                    )
                )
        return dict(events=events, handoffs=decisions, audit=self.audit, event_sha256=m["events_sha256"])
