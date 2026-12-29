"""Pinned, explicitly mapped interchange with frozen release snapshots and TIDAS processes."""

import json
import re
from pathlib import Path, PurePosixPath

from .analysis.measure import unique
from .diagnostics import text
from .frozen import Snapshot, checked, require, sha
from .locators import encode

COMPARISON_FIELDS = ("comparison_scope", "unit", "relation", "scenario_ids")


def ident(k):
    require(isinstance(k, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,89}", k), f"invalid id {k}")
    return k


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


def _slug(text, fallback="item", limit=45):
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(text or "")).strip("-._")
    if not cleaned or not re.match(r"[A-Za-z0-9]", cleaned):
        cleaned = fallback + ("-" + cleaned if cleaned else "")
    return cleaned[:limit]


def _check_safe_rel_path(rel, label="path"):
    require(
        isinstance(rel, str)
        and rel.strip()
        and not PurePosixPath(rel).is_absolute()
        and not any(p.startswith(".") for p in PurePosixPath(rel).parts),
        f"unsafe {label} {rel!r}",
    )


def digest(data):
    return sha(encode(data))


class Mapped:
    """Expose only the three native calculation inputs for one declared model."""

    def __init__(self, snap, directory, layout="native"):
        self.snap = snap
        require(layout in ("native", "flat"), "unknown layout")
        canonical = ("output/prepared.json", "output/result.json", "calc_lcia.json")
        actual = canonical if layout == "native" else ("prepared.json", "result.json", "lcia_25.json")
        self.names = {directory + "/" + k: directory + "/" + v for k, v in zip(canonical, actual)}
        self.files = {k: snap.files[v] for k, v in self.names.items()}
        self.archive = {v: snap.files[v] for v in self.names.values()}

    def get(self, name):
        require(name in self.files, "not in calculation packet")
        obj = self.snap.get(self.names[name])
        if name.endswith("/calc_lcia.json") and isinstance(obj, list):
            return {"items": obj, "count": len(obj)}
        return obj


def evidence_blob(snap, path):
    p = PurePosixPath(path)
    parts = p.parts
    require(
        len(parts) >= 3
        and not p.is_absolute()
        and str(p) == path
        and all(not k.startswith(".") for k in parts)
        and not set(parts).intersection({"trajectory", "evaluation", "distillation"})
        and (
            (parts[:2] == ("enterprise", "sources"))
            or (parts[0] == "runs" and parts[2] in ("work", "sources", "refs"))
        )
        and p.suffix.lower() in {".md", ".json", ".txt", ".csv", ".pdf", ".png", ".jpg", ".xlsx"},
        "invalid evidence path",
    )
    key = snap.files[path]
    return checked(snap.base / "_files" / key, key)


def read_process(data):
    p = data["processDataSet"]
    info = p["processInformation"]
    head = info["dataSetInformation"]
    uid = head["common:UUID"]
    version = p["administrativeInformation"]["publicationAndOwnership"]["common:dataSetVersion"]
    pid = uid + "@" + version
    rows = []
    entries = p["exchanges"]["exchange"]
    for i, e in enumerate(entries if isinstance(entries, list) else [entries]):
        f = e["referenceToFlowDataSet"]
        raw = e.get("meanAmount")
        adopted = e.get("resultingAmount")
        rows.append(
            dict(
                process=pid,
                id=str(e["@dataSetInternalID"]),
                flow=f["@refObjectId"] + "@" + f["@version"],
                direction=e.get("exchangeDirection") or "",
                value=adopted if adopted is not None else raw,
                mean=raw,
                resulting=adopted,
                pointer="/processDataSet/exchanges/exchange" + (f"/{i}" if isinstance(entries, list) else ""),
                unit=e.get("unit") or e.get("referenceUnit"),
                name=text(f.get("common:shortDescription", [])),
            )
        )
    return dict(
        id=pid,
        uuid=uid,
        version=version,
        name=text(head["name"]["baseName"]),
        rows=unique(rows),
        year=info.get("time", {}).get("common:referenceYear"),
        geography=info.get("geography", {}).get("locationOfOperationSupplyOrProduction", {}).get("@location"),
    )


def timeline(cfg):
    events = {}
    statements = {}
    coverage = {}
    seen = {}
    for name in cfg.get("timeline", cfg["lock"]):
        snap = Snapshot(cfg, name, timeline=True)
        index = snap.timeline_index()
        coverage[name] = dict(
            type=snap._m.get("coverage", "unspecified"), digest=index["event_sha256"], tasks=snap._m["tasks"]
        )
        windows = cfg.get("timeline_windows", {})
        require(set(windows) <= set(cfg.get("timeline", cfg["lock"])), "windows for unselected checkpoint")
        window = windows.get(name)
        if name in windows:
            require(
                window
                and all(
                    type(a) is int and type(b) is int and 1 <= a <= b <= len(index["events"])
                    for a, b in window
                ),
                "out-of-range or empty timeline window",
            )
        prev = snap._m.get("related_to")
        if (
            not window
            and prev
            and prev in coverage
            and prev not in windows
            and snap._m.get("predecessor_sha256") == cfg["lock"].get(prev)
        ):
            before = Snapshot(cfg, prev, timeline=True)
            coverage[name]["predecessor"] = prev
            coverage[name]["changes"] = []
            for change in snap._m.get("changes", []):
                p = change["path"]
                require(
                    change["before"] == before.files.get(p) and change["after"] == snap.files.get(p),
                    "invalid version link",
                )
                if p.startswith("enterprise/sources/") or (p.startswith("runs/") and "/work/" in p):
                    coverage[name]["changes"].append(change)
        occurrence = {}
        for r in index["events"]:
            if window and not any(int(a) <= r["row"] <= int(b) for a, b in window):
                continue
            key = digest({k: v for k, v in r.items() if k not in ("row", "tasks")})
            ref = f"{name}.e{r['row']}"
            occurrence[key] = occurrence.get(key, 0) + 1
            key = (key, occurrence[key])
            if (r["source_line"] is not None or r["call"]) and key in seen:
                old = events[seen[key]]
                old["duplicates"].append(ref)
                old["tasks"] = sorted(set(old["tasks"]) | set(r["tasks"]))
            else:
                seen[key] = ref
                events[ref] = dict(r, duplicates=[])
        visible = [r for r in index["events"] if not window or any(a <= r["row"] <= b for a, b in window)]
        tools = [r for r in visible if r["tool"] or r["call"] or r["evidence"]]
        coverage[name]["visible_events"] = len(visible)
        coverage[name]["recorded_events"] = len(index["events"])
        coverage[name]["tool_records"] = dict(
            total=len(tools),
            parameters=sum(bool(r["evidence"].get("parameters")) for r in tools),
            output_summary=sum(bool(r["evidence"].get("output")) for r in tools),
            pointer_only=sum(not r["evidence"] for r in tools),
        )
        if cfg.get("timeline_windows", {}).get(name):
            continue
        for j, h in enumerate(index["handoffs"], 1):
            statements[f"{name}.h{j}"] = h
    from .decisions import extend_timeline

    return extend_timeline(cfg, coverage, events, statements)
