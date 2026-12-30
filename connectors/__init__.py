"""Isolated compliant primary-source HTTP/API connectors (ADR-0004)."""

from __future__ import annotations

from connectors.compliant_http import (
    DEFAULT_USER_AGENT,
    FORBIDDEN_BROKER_PORTS,
    ComplianceError,
    RateLimitPolicy,
    WarcProvenanceEnvelope,
    check_robots_allowed,
    fetch_compliant,
    validate_target_url,
)

__all__ = [
    "DEFAULT_USER_AGENT",
    "FORBIDDEN_BROKER_PORTS",
    "ComplianceError",
    "RateLimitPolicy",
    "WarcProvenanceEnvelope",
    "check_robots_allowed",
    "fetch_compliant",
    "validate_target_url",
]
