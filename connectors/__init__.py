"""Isolated compliant primary-source HTTP/API connectors & landscape runtime adapters (ADR-0004)."""

from __future__ import annotations

import importlib
from types import ModuleType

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

_LAZY_SUBMODULES = frozenset(
    {"compliant_http", "landscape_pipeline", "sota_radar", "topic_workspace"}
)


def __getattr__(name: str) -> ModuleType:
    if name in _LAZY_SUBMODULES:
        return importlib.import_module(f"connectors.{name}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "DEFAULT_USER_AGENT",
    "FORBIDDEN_BROKER_PORTS",
    "ComplianceError",
    "RateLimitPolicy",
    "WarcProvenanceEnvelope",
    "check_robots_allowed",
    "compliant_http",
    "fetch_compliant",
    "landscape_pipeline",
    "sota_radar",
    "topic_workspace",
    "validate_target_url",
]
