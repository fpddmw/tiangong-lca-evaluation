"""Versions written to artifacts. A schema identifies the file format, not the scoring protocol."""

EVALUATOR_VERSION = "7.2.0"
PRE_72_EVALUATORS = ("7.0.0", "7.1.0")
BENCHMARK_VERSION = "9.0.0"
LEGACY_BENCHMARK_VERSION = "8.0.0"
LEGACY_V8_TABLE_SCHEMA = "lca-bench-tables/2"

# Keep the original SDK name bound to /1, including when reading pre-/2 material.
BENCHMARK_PROTOCOL = BENCHMARK_PROTOCOL_V1 = "lca-bench-method/1"
RUBRIC_VERSION = "lca-method-rubric/1.0"
VERIFICATION_POLICY = "lca-bench-check/2"
CAPABILITY_ASPECTS = ("M1", "M2", "M3", "M4", "M5", "M6")
REQUIRED_ASPECTS = (*CAPABILITY_ASPECTS, "overall")

BENCHMARK_PROTOCOL_V2 = "lca-bench-method/2"
RUBRIC_VERSION_V2 = "lca-method-rubric/2.0"
VERIFICATION_POLICY_V2 = "lca-bench-check/3"
REQUIRED_ASPECTS_V2 = ("overall",)
CURRENT_PROTOCOL = BENCHMARK_PROTOCOL_V2

_PROTOCOLS = {
    BENCHMARK_PROTOCOL_V1: (RUBRIC_VERSION, VERIFICATION_POLICY, REQUIRED_ASPECTS),
    BENCHMARK_PROTOCOL_V2: (RUBRIC_VERSION_V2, VERIFICATION_POLICY_V2, REQUIRED_ASPECTS_V2),
}
ALLOWED_PROTOCOLS = tuple(_PROTOCOLS)


def protocol_spec(protocol: str) -> tuple[str, str, tuple[str, ...]]:
    try:
        return _PROTOCOLS[protocol]
    except KeyError:
        raise ValueError(f"unsupported protocol: {protocol!r}") from None
