"""Current artifact versions. Schema revisions and assessment protocols are independent."""

EVALUATOR_VERSION = "7.2.0"
BENCHMARK_VERSION = "9.0.0"
CURRENT_PROTOCOL = BENCHMARK_PROTOCOL_V2 = "lca-bench-method/2"
RUBRIC_VERSION_V2 = "lca-method-rubric/2.0"
VERIFICATION_POLICY_V2 = "lca-bench-check/3"
REQUIRED_ASPECTS_V2 = ("overall",)


def require_current_evaluator(record):
    version = record.get("evaluator_version")
    if version != EVALUATOR_VERSION:
        raise ValueError(f"evaluator_version {version!r} 与当前 {EVALUATOR_VERSION} 不符，请用原 Git 版本复现")
    return record
