"""Current artifact versions. Schema revisions and assessment protocols are independent."""

EVALUATOR_VERSION = "7.3.0"
BENCHMARK_COMPATIBLE_L2_VERSIONS = ("7.1.0", "7.2.0", EVALUATOR_VERSION)
BENCHMARK_VERSION = "10.0.0"
CURRENT_PROTOCOL = BENCHMARK_PROTOCOL = "lca-bench-method/3"
RUBRIC_VERSION = "lca-method-rubric/3.0"
VERIFICATION_POLICY = "lca-bench-check/4"
REQUIRED_ASPECTS = ("overall",)


def require_current_evaluator(record):
    version = record.get("evaluator_version")
    if version != EVALUATOR_VERSION:
        raise ValueError(f"evaluator_version {version!r} 与当前 {EVALUATOR_VERSION} 不符，请用原 Git 版本复现")
    return record


def require_benchmark_compatible_l2(record):
    """Allow sealed L3 views built from compatible L2 v7.1/v7.2/v7.3 editions."""
    version = record.get("evaluator_version")
    if version not in BENCHMARK_COMPATIBLE_L2_VERSIONS:
        raise ValueError(
            f"evaluator_version {version!r} 不在现行 L3 兼容范围 {BENCHMARK_COMPATIBLE_L2_VERSIONS} 内，请用原 Git 版本复现"
        )
    return record
