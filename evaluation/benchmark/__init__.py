"""Unified Layer-3 Benchmark support package (tiangong-lca-evaluation v8).

Strictly adheres to the anti-overengineering boundary:
- Python enforces physical isolation, SHA-256 tamper locks, portable path resolution,
  discrete score-grid hygiene, and deterministic aggregations.
- Scientific judgment remains with the autonomous blind Judge Agent guided by
  first-principles rubrics and verifiable primary evidence.
"""

from .io_compat import (
    default_benchmarks_root,
    default_workspace_root,
    resolve_portable_path,
    run_enterprise_scripts_compat,
    validate_bae_compat,
    verify_runs_compat,
)
from .views import (
    ALLOWED_ALIGNMENT_STATES,
    ALLOWED_C1_C6_SCORES,
    ALLOWED_C7_SCORES,
    ALLOWED_EPISTEMIC_DELTAS,
    ALLOWED_GROUNDING_SCORES,
    ALLOWED_OPPORTUNITY_STATUSES,
    build_discovery_view,
    build_ex_ante_view,
    build_ex_post_view,
    lock_ex_ante_record,
    verify_ex_post_record,
)

__all__ = [
    "ALLOWED_ALIGNMENT_STATES",
    "ALLOWED_C1_C6_SCORES",
    "ALLOWED_C7_SCORES",
    "ALLOWED_EPISTEMIC_DELTAS",
    "ALLOWED_GROUNDING_SCORES",
    "ALLOWED_OPPORTUNITY_STATUSES",
    "build_discovery_view",
    "build_ex_ante_view",
    "build_ex_post_view",
    "default_benchmarks_root",
    "default_workspace_root",
    "lock_ex_ante_record",
    "resolve_portable_path",
    "run_enterprise_scripts_compat",
    "validate_bae_compat",
    "verify_ex_post_record",
    "verify_runs_compat",
]
