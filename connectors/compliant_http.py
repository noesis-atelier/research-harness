"""Isolated compliant HTTP fetch, RFC 9309 robots.txt gate, and WARC provenance envelope.

Strictly zero stealth, zero browser impersonation, zero anti-bot bypass, and strict ADR-0002
forbidden broker-port & wildcard/metadata host guards.
"""

from __future__ import annotations

import hashlib
import importlib
import ipaddress
import urllib.request
import urllib.robotparser
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import ParseResult, urlparse

FORBIDDEN_BROKER_PORTS: frozenset[int] = frozenset({4001, 4002, 7496, 7497, 8796, 8798, 9223})
FORBIDDEN_BROKER_HOST_FRAGMENTS: tuple[str, ...] = ("alpaca.markets", "interactivebrokers.com")
DEFAULT_USER_AGENT = (
    "ResearchConvergenceHarness/0.1 "
    "(+https://github.com/noesis-atelier/research-harness; compliant-api-client)"
)


class ComplianceError(ValueError):
    """Raised when a fetch request violates compliance, robots.txt, or ADR-0002 guards."""


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    """Polite connector rate-limit metadata."""

    requests_per_sec: float = 1.0
    max_concurrent: int = 2
    retry_after_floor_s: float = 1.0

    @property
    def min_interval_s(self) -> float:
        return 1.0 / max(0.01, self.requests_per_sec)


@dataclass(frozen=True, slots=True)
class WarcProvenanceEnvelope:
    """ISO 28500 WARC-aligned provenance metadata for a compliant fetch."""

    warc_type: str
    target_uri: str
    warc_date_utc: str
    content_sha256: str
    content_length: int
    http_status: int
    content_type: str
    robots_allowed: bool
    robots_engine: str
    crawl_delay_s: float | None
    rate_limit_min_interval_s: float
    user_agent: str
    untrusted_external_text: bool = True


TransportFn = Callable[[str, Mapping[str, str]], tuple[int, Mapping[str, str], bytes]]


def validate_target_url(
    url: str,
    *,
    forbidden_ports: Iterable[int] = FORBIDDEN_BROKER_PORTS,
    allow_loopback: bool = False,
    allow_http: bool = False,
) -> ParseResult:
    """Validate URL scheme, host safety, and ADR-0002 forbidden broker ports."""
    parsed = urlparse(url)
    allowed_schemes = {"https", "http"} if (allow_http or allow_loopback) else {"https"}
    if parsed.scheme.lower() not in allowed_schemes:
        raise ComplianceError(f"disallowed URL scheme: {parsed.scheme!r}")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ComplianceError("URL missing hostname")
    if any(frag in host for frag in FORBIDDEN_BROKER_HOST_FRAGMENTS):
        raise ComplianceError(f"ADR-0002 forbidden broker host: {host!r}")
    port = parsed.port
    if port is not None and port in set(forbidden_ports):
        raise ComplianceError(f"ADR-0002 forbidden broker/CDP port: {port}")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if host == "localhost" and not allow_loopback:
            raise ComplianceError("loopback host disallowed unless allow_loopback=True") from None
    else:
        if ip.is_unspecified:
            raise ComplianceError(f"unspecified wildcard host forbidden: {host!r}")
        if ip.is_link_local:
            raise ComplianceError(f"link-local metadata host forbidden: {host!r}")
        if ip.is_loopback and not allow_loopback:
            raise ComplianceError(f"loopback host {host!r} disallowed unless allow_loopback=True")
    return parsed


def check_robots_allowed(
    url: str,
    robots_txt: str,
    user_agent: str = DEFAULT_USER_AGENT,
) -> tuple[bool, str, float | None]:
    """Check RFC 9309 robots.txt permission via protego (if installed) or stdlib robotparser."""
    try:
        protego = importlib.import_module("protego")
    except ModuleNotFoundError:
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(robots_txt.splitlines())
        allowed = rp.can_fetch(user_agent, url)
        raw_delay = rp.crawl_delay(user_agent)
        delay = float(raw_delay) if raw_delay is not None else None
        return allowed, "urllib.robotparser", delay
    parser = protego.Protego.parse(robots_txt)
    delay_val = parser.crawl_delay(user_agent)
    return (
        bool(parser.can_fetch(url, user_agent)),
        "protego",
        float(delay_val) if delay_val is not None else None,
    )


def _stdlib_transport(url: str, headers: Mapping[str, str]) -> tuple[int, Mapping[str, str], bytes]:
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ComplianceError(f"refusing non-HTTP(S) scheme: {parsed.scheme!r}")
    req = urllib.request.Request(url, headers=dict(headers), method="GET")  # noqa: S310
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
        body = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        return int(resp.status), resp_headers, body


def fetch_compliant(
    url: str,
    *,
    robots_txt: str,
    policy: RateLimitPolicy | None = None,
    user_agent: str = DEFAULT_USER_AGENT,
    extra_headers: Mapping[str, str] | None = None,
    forbidden_ports: Iterable[int] = FORBIDDEN_BROKER_PORTS,
    allow_loopback: bool = False,
    allow_http: bool = False,
    transport: TransportFn | None = None,
) -> tuple[bytes, WarcProvenanceEnvelope]:
    """Perform a single compliant, robots-checked fetch returning bytes and WARC metadata."""
    validate_target_url(
        url,
        forbidden_ports=forbidden_ports,
        allow_loopback=allow_loopback,
        allow_http=allow_http,
    )
    allowed, engine, delay = check_robots_allowed(url, robots_txt, user_agent)
    if not allowed:
        raise ComplianceError(f"robots.txt ({engine}) disallows {url} for {user_agent}")
    lim = policy or RateLimitPolicy()
    headers = {"User-Agent": user_agent, "Accept": "application/json, text/plain;q=0.9"}
    if extra_headers:
        headers.update(extra_headers)
    fn = transport or _stdlib_transport
    status, resp_headers, body = fn(url, headers)
    lower_hdrs = {k.lower(): v for k, v in resp_headers.items()}
    envelope = WarcProvenanceEnvelope(
        warc_type="response",
        target_uri=url,
        warc_date_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        content_sha256=hashlib.sha256(body).hexdigest(),
        content_length=len(body),
        http_status=status,
        content_type=lower_hdrs.get("content-type", "application/octet-stream"),
        robots_allowed=True,
        robots_engine=engine,
        crawl_delay_s=delay,
        rate_limit_min_interval_s=max(lim.min_interval_s, delay or 0.0),
        user_agent=user_agent,
        untrusted_external_text=True,
    )
    return body, envelope
