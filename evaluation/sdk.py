"""Minimal Python SDK for v7 LCA evaluation workbench.

Shared cleanly by human researchers, independent scripts, and AI agents.
"""

from .analysis import calculator, list_calculators
from .audit_check import check_evaluation
from .baseline import run_baseline
from .decisions import check_decisions, open_history
from .diff import compare_studies
from .locators import lookup
from .standards_eval import ASPECTS_META, ASPECTS_ORDER, ROOT_CAUSES, load_standards_registry
from .store import StudyStore, archive_view
from .versions import EVALUATOR_VERSION


class StudyWorkbench:
    """Read-only data & evidence access plus clean check/save/calc operations for one v7 study."""

    def __init__(self, study_id, *, base=None):
        self.store = StudyStore(study_id, base=base)
        self.id = self.store.id
        self._cache = {}

    def refresh(self):
        """Clear in-memory caches after external writes."""
        self._cache.clear()
        return self

    @property
    def scripts_dir(self):
        return self.store.scripts_dir

    @property
    def intake(self):
        if "intake" not in self._cache:
            self._cache["intake"] = self.store.load_intake()
        return self._cache["intake"]

    @property
    def baseline(self):
        if "baseline" not in self._cache:
            self._cache["baseline"] = self.store.load_baseline()
        return self._cache["baseline"]

    @property
    def products(self):
        return list(self.intake.get("products", []))

    @property
    def documents(self):
        return dict(self.intake.get("documents", {}))

    @property
    def models(self):
        return dict(self.baseline.get("models", {}))

    @property
    def branch(self):
        return self.intake.get("branch", "")

    @property
    def boundary(self):
        return self.intake.get("boundary", "")

    @property
    def indicators(self):
        return list(self.intake.get("indicators", []))

    @property
    def background_db(self):
        return dict(self.intake.get("background_db", {}))

    @property
    def declared_claims(self):
        return list(self.intake.get("declared_claims", []))

    @property
    def history(self):
        if "history" not in self._cache:
            self._cache["history"] = open_history(self.store, intake=self.intake)
        return self._cache["history"]

    def read(self, ref):
        """Read an authorized evidence, baseline/native, script, or history locator."""
        intake = self.intake
        ev_cache = self._cache.setdefault("ev_read", {})
        if isinstance(ref, str) and "#" in ref:
            prefix, _, pos = ref.partition("#")
            if prefix in intake["documents"]:
                return self.store.read_evidence(ref, cache=ev_cache, intake=intake)
            if prefix in ("baseline", "native"):
                base = self.baseline
                return lookup(base if prefix == "baseline" else base.get("models", {}), "#" + pos)
            if prefix.startswith("script:"):
                sid = prefix.split(":", 1)[1]
                scripts = self._cache.get("scripts")
                if scripts is None:
                    scripts = self.store.load_scripts()
                    self._cache["scripts"] = scripts
                if sid not in scripts:
                    raise ValueError(f"unknown script id {sid}")
                return lookup(scripts[sid]["outputs"], "#" + pos)
        hist = self.history
        if hist is not None and hist.has_ref(ref):
            return hist.recall(ref)
        return self.store.read_evidence(ref, cache=ev_cache, intake=intake)

    def run_baseline(self):
        self._cache.pop("baseline", None)
        res = run_baseline(self.store)
        self._cache["baseline"] = res
        return res

    def calc(self, tool, payload):
        """Run any pure LCA mathematical or authoritative standard calculator."""
        fn, _, _ = calculator(tool)
        return fn(payload)

    def register_script(self, spec):
        self._cache.pop("scripts", None)
        return self.store.register_script(spec)

    def save_evaluation(self, payload):
        return self.store.save_evaluation(payload)

    def save_decisions(self, payload):
        return self.store.save_decisions(payload)

    def check(self, *, evaluation=None, decisions=None):
        """Run lightweight scientific integrity checks without cross-leaking isolated drafts."""
        explicit_only = evaluation is not None or decisions is not None
        ev_doc = evaluation if evaluation is not None else (None if explicit_only else self.store.load_evaluation())
        dec_doc = decisions if decisions is not None else (None if explicit_only else self.store.load_decisions())
        out = dict(study_id=self.id)
        if ev_doc is not None:
            out["evaluation"] = check_evaluation(self.store, ev_doc)
        if dec_doc is not None:
            out["decisions"] = check_decisions(self.store, dec_doc)
        return out


def open_study(study_id, *, base=None):
    return StudyWorkbench(study_id, base=base)


__all__ = [
    "ASPECTS_META",
    "ASPECTS_ORDER",
    "EVALUATOR_VERSION",
    "ROOT_CAUSES",
    "StudyWorkbench",
    "open_study",
    "compare_studies",
    "archive_view",
    "load_standards_registry",
    "list_calculators",
]
