"""Read-only v8 SDK. The current CLI loads it only for explicit legacy commands."""

from .tables import (  # noqa: F401 -- v8 SDK exports
    CLAIM_STATE_SCORE, COLLATERAL_SAFETY_SCORE, EX_ANTE_SCORE, GAIN_SCORE, LEGACY_V8_TABLE_SCHEMA,
    RETENTION_SCORE, aggregate_benchmark_tables, export_benchmark_tables, inspect_legacy_v8_table,
    render_summary_markdown, score_data_quality, score_ex_ante, score_ex_post, score_sq_record,
)
from .views import (  # noqa: F401 -- v8 SDK exports
    ALLOWED_BASIS_SCOPES, ALLOWED_CLAIM_KINDS, ALLOWED_CLAIM_STATES, ALLOWED_COLLATERAL_SHIFT,
    ALLOWED_CONFLICT_HANDLING, ALLOWED_CROSS_EDGE_BOOL, ALLOWED_EP_GAIN, ALLOWED_EX_ANTE_JUDGMENTS,
    ALLOWED_KNOWLEDGE_RETENTION, ALLOWED_RESOLUTION_MODES, ALLOWED_SCOPES, ALLOWED_TRACE_OBSERVABILITY,
    ALLOWED_VERIFY_DISCRIMINABILITY, EX_ANTE_LOCK_SCHEMA, R11_POOLING_ONLY_STATES, VIEW_MANIFEST_SCHEMA,
    build_discovery_view, build_ex_ante_view, build_ex_post_view, lock_ex_ante_record,
    verify_ex_post_record,
)
