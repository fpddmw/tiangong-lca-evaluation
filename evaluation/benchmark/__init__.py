"""Layer-3 Method Evaluation Workbench (`lca-bench-method/1` & `lca-bench-method/2`, v9.0.0) with isolated v8 read-only compat."""

BENCHMARK_VERSION = "9.0.0"
LEGACY_BENCHMARK_VERSION = "8.0.0"

from .collateral import collateral_diff, detect_ref_swaps_without_value_change
from .drivers import ALLOWED_CLAIM_KINDS, extract_drivers, probe_modeling_reflexivity, solve_prepared
from .io_compat import (
    canonical_json_sha256, default_benchmarks_root, guard_output_dir, guard_output_file,
    is_valid_sha256, parse_iso_utc, read_json, resolve_portable_path, sha256_file, write_json,
)
from .review import (
    ALLOWED_BAE_CANDIDATE_STATUSES, ALLOWED_BAE_ORIGINS, ALLOWED_COMPARISON_CONCLUSIONS,
    ALLOWED_CONFIDENCES, ALLOWED_COVERAGE_DISPOSITIONS, ALLOWED_DIAGNOSTIC_STATES,
    ALLOWED_INDEPENDENCE_MODES, ALLOWED_INDEPENDENCE_STATUSES, ALLOWED_OBSERVATION_RELATIONS,
    ALLOWED_PROTOCOLS, ALLOWED_QUESTION_PROVENANCES, ALLOWED_RATING_STATUSES, ALLOWED_RECORD_KINDS,
    BAE_CANDIDATE_SCHEMA, BASIS_LOCK_SCHEMA, BENCHMARK_PROTOCOL, BENCHMARK_PROTOCOL_V2,
    CALIBRATION_SCHEMA, CAPABILITY_ASPECTS, CAPABILITY_DIAGNOSTIC_KEYS, COMPARISON_MANIFEST_SCHEMA,
    COMPARISON_SCHEMA, JUDGE_HANDOFF_SCHEMA, METHOD_MANIFEST_SCHEMA, REQUIRED_ASPECTS,
    REQUIRED_ASPECTS_V2, RUBRIC_VERSION, RUBRIC_VERSION_V2, SCORES_SCHEMA, SYNTHESIS_SCHEMA,
    VALID_ANCHORS, VALID_SCORES, VERIFICATION_POLICY, VERIFICATION_POLICY_V2,
    check_method_evaluation, expected_adjacent_scores, expected_anchor_for_score,
    is_valid_13pt_score, lock_assessment_basis,
    parse_markdown_sections, seal_comparison_bundle, seal_method_evaluation,
    verify_bae_candidate, verify_comparison_bundle, verify_method_bundle, verify_synthesis_bundle,
)
from .tables import (
    CLAIM_STATE_SCORE, COLLATERAL_SAFETY_SCORE, EX_ANTE_SCORE, GAIN_SCORE, LEGACY_V8_TABLE_SCHEMA,
    RETENTION_SCORE, TABULATE_SCHEMA,
    aggregate_benchmark_tables, compute_inter_rater_summary, export_benchmark_tables,
    inspect_legacy_v8_table, render_summary_markdown,
    score_data_quality, score_ex_ante, score_ex_post, score_sq_record, tabulate_method_evaluations,
)
from .views import (
    ALLOWED_CLAIM_STATES, ALLOWED_EX_ANTE_JUDGMENTS, ALLOWED_MATERIAL_AVAILABILITY,
    ALLOWED_PROVENANCE_TAGS, ALLOWED_RESOLUTION_MODES, ALLOWED_SCOPES, ALLOWED_SCOPE_STATUSES,
    ALLOWED_TRACE_OBSERVABILITY,
    BLIND_DECISION_LOCK_SCHEMA, BLIND_DECISION_VIEW_SCHEMA, EX_ANTE_LOCK_SCHEMA, METHOD_VIEW_SCHEMA,
    PRIVILEGED_MAPPING_SCHEMA, R11_POOLING_ONLY_STATES, VIEW_MANIFEST_SCHEMA,
    assemble_method_view, audit_directory_for_identity_leaks, build_blind_decision_view,
    build_discovery_view, build_ex_ante_view, build_ex_post_view, derive_redacted_view,
    lock_blind_decision_record,
    lock_ex_ante_record, revoke_anonymized_view, supplement_method_view,
    verify_blind_decision_lock, verify_ex_post_record, verify_view_files_on_disk,
)

__all__ = sorted(k for k in globals() if not k.startswith("_") and k not in {"collateral", "drivers", "io_compat", "legacy_v8", "review", "tables", "views"})
