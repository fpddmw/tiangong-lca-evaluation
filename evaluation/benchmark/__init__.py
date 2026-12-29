"""Layer 3 method evaluation and comparison."""

from types import ModuleType as _ModuleType

from ..versions import BENCHMARK_VERSION, CURRENT_PROTOCOL  # noqa: F401
from .collateral import collateral_diff, detect_ref_swaps_without_value_change  # noqa: F401
from .drivers import ALLOWED_CLAIM_KINDS, extract_drivers, probe_modeling_reflexivity, solve_prepared  # noqa: F401
from .io import (  # noqa: F401
    canonical_json_sha256,
    guard_output_dir,
    guard_output_file,
    is_valid_sha256,
    parse_iso_utc,
    read_json,
    sha256_file,
    write_json,
)
from .review import (  # noqa: F401
    ALLOWED_BAE_CANDIDATE_STATUSES,
    ALLOWED_BAE_ORIGINS,
    ALLOWED_COMPARISON_CONCLUSIONS,
    ALLOWED_CONFIDENCES,
    ALLOWED_COVERAGE_DISPOSITIONS,
    ALLOWED_DIAGNOSTIC_STATES,
    ALLOWED_INDEPENDENCE_MODES,
    ALLOWED_INDEPENDENCE_STATUSES,
    ALLOWED_OBSERVATION_RELATIONS,
    ALLOWED_PAIRWISE_OUTCOMES,
    ALLOWED_QUESTION_PROVENANCES,
    ALLOWED_R11_DISCOVERY_TYPES,
    ALLOWED_RATING_STATUSES,
    ALLOWED_RECORD_KINDS,
    BAE_CANDIDATE_SCHEMA,
    BASIS_LOCK_SCHEMA,
    BENCHMARK_PROTOCOL,
    CALIBRATION_SCHEMA,
    CAPABILITY_DIAGNOSTIC_KEYS,
    COMPARISON_MANIFEST_SCHEMA,
    COMPARISON_SCHEMA,
    JUDGE_HANDOFF_SCHEMA,
    METHOD_MANIFEST_SCHEMA,
    REQUIRED_ASPECTS,
    RUBRIC_VERSION,
    SCORES_SCHEMA,
    SYNTHESIS_SCHEMA,
    VALID_ANCHORS,
    VALID_SCORES,
    VERIFICATION_POLICY,
    check_method_evaluation,
    expected_anchor_for_score,
    is_valid_5pt_score,
    lock_assessment_basis,
    parse_markdown_sections,
    seal_comparison_bundle,
    seal_method_evaluation,
    verify_bae_candidate,
    verify_comparison_bundle,
    verify_method_bundle,
    verify_synthesis_bundle,
)
from .table_utils import compute_exploratory_bradley_terry  # noqa: F401
from .tables import (  # noqa: F401
    TABULATE_SCHEMA,
    compute_inter_rater_summary,
    tabulate_method_evaluations,
)
from .views import (  # noqa: F401
    ALLOWED_MATERIAL_AVAILABILITY,
    ALLOWED_PROVENANCE_TAGS,
    ALLOWED_SCOPE_STATUSES,
    BLIND_DECISION_LOCK_SCHEMA,
    BLIND_DECISION_VIEW_SCHEMA,
    METHOD_VIEW_SCHEMA,
    PRIVILEGED_MAPPING_SCHEMA,
    assemble_method_view,
    audit_directory_for_identity_leaks,
    build_blind_decision_view,
    derive_redacted_view,
    lock_blind_decision_record,
    revoke_anonymized_view,
    supplement_method_view,
    verify_blind_decision_lock,
    verify_view_files_on_disk,
)

__all__ = sorted(k for k, v in globals().items() if not k.startswith("_") and not isinstance(v, _ModuleType))
