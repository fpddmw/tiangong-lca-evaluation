"""Publication-grade v7 3-book unified 6-aspect × authoritative standards report builder & independent verifier."""

from .build import render_report
from .verify import verify_report

__all__ = ["render_report", "verify_report"]
