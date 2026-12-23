"""Unified v8 Layer-3 benchmark support (thin deterministic hooks, view locks, and 0-1 paper tables).

Keeps Python strictly in the deterministic computation & engineering-isolation lane:
  - `io_compat`: portable cross-repo & migrated `.local/benchmarks/` path resolution + SHA-256 helpers.
  - `drivers`: claim-conditional driver attribution (`extract_drivers`) & modeling/sampling reflexivity probes.
  - `collateral`: cross-version all-axis collateral diff (`collateral_diff`) & ref-swap-no-value-change detection.
  - `views`: physical 3-view anti-hindsight isolation, UTC cutoff guards, R11 scope check, and Ex-Ante SHA-256 locks.
  - `tables`: transparent 0-1 LLM-as-a-Judge scoring matrix, root-issue deduplication, diagnostic & pairwise tables.
"""

BENCHMARK_VERSION = "8.0.0"

from .collateral import collateral_diff, detect_ref_swaps_without_value_change
from .drivers import ALLOWED_CLAIM_KINDS, extract_drivers, probe_modeling_reflexivity, solve_prepared
from .io_compat import (
    canonical_json_sha256,
    default_benchmarks_root,
    is_valid_sha256,
    read_json,
    resolve_portable_path,
    sha256_file,
    write_json,
)
from .tables import (
    CLAIM_STATE_SCORE,
    COLLATERAL_SAFETY_SCORE,
    EX_ANTE_SCORE,
    GAIN_SCORE,
    RETENTION_SCORE,
    aggregate_benchmark_tables,
    export_benchmark_tables,
    render_summary_markdown,
    score_data_quality,
    score_ex_ante,
    score_ex_post,
    score_sq_record,
)
from .views import (
    ALLOWED_CLAIM_STATES,
    ALLOWED_EX_ANTE_JUDGMENTS,
    ALLOWED_RESOLUTION_MODES,
    ALLOWED_SCOPES,
    ALLOWED_TRACE_OBSERVABILITY,
    EX_ANTE_LOCK_SCHEMA,
    R11_POOLING_ONLY_STATES,
    VIEW_MANIFEST_SCHEMA,
    build_discovery_view,
    build_ex_ante_view,
    build_ex_post_view,
    lock_ex_ante_record,
    parse_iso_utc,
    verify_ex_post_record,
)

__all__ = [
    "BENCHMARK_VERSION",
    "ALLOWED_CLAIM_KINDS",
    "ALLOWED_CLAIM_STATES",
    "ALLOWED_EX_ANTE_JUDGMENTS",
    "ALLOWED_RESOLUTION_MODES",
    "ALLOWED_SCOPES",
    "ALLOWED_TRACE_OBSERVABILITY",
    "CLAIM_STATE_SCORE",
    "COLLATERAL_SAFETY_SCORE",
    "EX_ANTE_LOCK_SCHEMA",
    "EX_ANTE_SCORE",
    "GAIN_SCORE",
    "R11_POOLING_ONLY_STATES",
    "RETENTION_SCORE",
    "VIEW_MANIFEST_SCHEMA",
    "aggregate_benchmark_tables",
    "build_discovery_view",
    "build_ex_ante_view",
    "build_ex_post_view",
    "canonical_json_sha256",
    "collateral_diff",
    "default_benchmarks_root",
    "detect_ref_swaps_without_value_change",
    "export_benchmark_tables",
    "extract_drivers",
    "is_valid_sha256",
    "lock_ex_ante_record",
    "parse_iso_utc",
    "probe_modeling_reflexivity",
    "read_json",
    "render_summary_markdown",
    "resolve_portable_path",
    "score_data_quality",
    "score_ex_ante",
    "score_ex_post",
    "score_sq_record",
    "sha256_file",
    "solve_prepared",
    "verify_ex_post_record",
    "write_json",
]
