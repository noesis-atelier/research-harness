"""Strict ADR-0002 non-trading isolation and compliant connector firewall tests."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

from research_harness.convergence import evaluate_run_dir
from research_harness.manifest import audit_uv_lock, load_manifest, load_upstream_map
from research_harness.packs import load_topic_pack

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from connectors.compliant_http import (  # noqa: E402
    FORBIDDEN_BROKER_PORTS,
    ComplianceError,
    RateLimitPolicy,
    check_robots_allowed,
    fetch_compliant,
    validate_target_url,
)

FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "sample_nyc_converged"


def test_adr0002_manifest_and_all_packs_enforce_zero_broker_ports() -> None:
    mf = load_manifest(REPO_ROOT)
    assert mf.meta["mac_broker_ports"] == 0
    assert mf.meta["ecosystem"] == "ecosystem_2_non_trading"
    assert set(mf.network["forbidden_ports"]) == set(FORBIDDEN_BROKER_PORTS)

    for pack_path in sorted((REPO_ROOT / "packs").glob("*/topic-pack.toml")):
        pack = load_topic_pack(pack_path)
        assert pack.pack["max_broker_ports"] == 0
        assert pack.pack["ecosystem_boundary"] == "ecosystem2-non-trading"

    macro_pack = load_topic_pack(REPO_ROOT / "packs" / "macro-public-filings" / "topic-pack.toml")
    assert macro_pack.pack["requires_pit"] is True


def test_uv_lock_has_zero_trading_or_stealth_packages() -> None:
    up = load_upstream_map(REPO_ROOT)
    pkgs, errs = audit_uv_lock(REPO_ROOT, up)
    assert errs == []
    forbidden_sample = {
        "yfinance",
        "backtrader",
        "vectorbt",
        "ta-lib",
        "ccxt",
        "ib-async",
        "crawlee",
        "impit",
        "crawl4ai",
        "scrapling",
        "litellm",
        "langchain",
        "searxng",
    }
    assert forbidden_sample.isdisjoint(pkgs.keys())


@pytest.mark.parametrize("port", sorted(FORBIDDEN_BROKER_PORTS))
def test_compliant_http_blocks_every_forbidden_broker_port(port: int) -> None:
    with pytest.raises(ComplianceError, match="forbidden broker/CDP port"):
        validate_target_url(f"https://example.org:{port}/status")
    with pytest.raises(ComplianceError, match="forbidden broker/CDP port"):
        validate_target_url(f"http://127.0.0.1:{port}/status", allow_loopback=True)


def test_compliant_http_blocks_broker_hosts_wildcard_metadata_and_bad_schemes() -> None:
    for bad_url in (
        "https://api.alpaca.markets/v2/orders",
        "https://169.254.169.254/latest/meta-data/",
        "file:///etc/passwd",
        "ftp://example.org/data.csv",
        "https://[::]/status",
    ):
        with pytest.raises(ComplianceError):
            validate_target_url(bad_url)
    with pytest.raises(ComplianceError, match="loopback"):
        validate_target_url("https://127.0.0.1:8310/")
    assert validate_target_url("https://api.fda.gov/drug/label.json").hostname == "api.fda.gov"


def test_compliant_http_robots_gate_and_warc_provenance_offline() -> None:
    robots = "User-agent: *\nDisallow: /private/\nCrawl-delay: 2\n"
    allowed_pub, _, delay = check_robots_allowed("https://api.fda.gov/drug/label.json", robots)
    allowed_priv, _, _ = check_robots_allowed("https://api.fda.gov/private/secret", robots)
    assert allowed_pub is True
    assert allowed_priv is False
    assert delay == 2.0

    def fake_transport(
        url: str, headers: Mapping[str, str]
    ) -> tuple[int, Mapping[str, str], bytes]:
        assert "ResearchConvergenceHarness" in headers["User-Agent"]
        return 200, {"Content-Type": "application/json"}, b'{"ok":true}'

    body, env = fetch_compliant(
        "https://api.fda.gov/drug/label.json",
        robots_txt=robots,
        policy=RateLimitPolicy(requests_per_sec=1.0),
        transport=fake_transport,
    )
    assert body == b'{"ok":true}'
    assert env.content_sha256 == hashlib.sha256(body).hexdigest()
    assert env.untrusted_external_text is True
    assert env.robots_allowed is True
    assert env.rate_limit_min_interval_s == 2.0

    with pytest.raises(ComplianceError, match="robots.txt"):
        fetch_compliant(
            "https://api.fda.gov/private/secret",
            robots_txt=robots,
            transport=fake_transport,
        )


def test_adr0002_custom_domain_broker_bleed_blocks_verdict_and_fails_opa(tmp_path: Path) -> None:
    run_copy = tmp_path / "bleed_run"
    shutil.copytree(FIXTURE_DIR, run_copy)
    brief_path = run_copy / "brief.toml"
    brief_txt = brief_path.read_text(encoding="utf-8")
    brief_txt = brief_txt.replace('domain = "nyc-local-consumer"', 'domain = "custom"').replace(
        "mac_broker_ports = 0", "mac_broker_ports = 1"
    )
    brief_path.write_text(brief_txt, encoding="utf-8")
    verdict = evaluate_run_dir(run_copy)
    assert verdict.terminal_state == "BLOCKED"
    assert verdict.review.p0 >= 1

    opa_bin = shutil.which("opa")
    rego = REPO_ROOT / "policy" / "convergence_gate.rego"
    if opa_bin and rego.is_file():
        forged = verdict.model_copy(
            update={
                "terminal_state": "CONVERGED",
                "review": verdict.review.model_copy(update={"p0": 0}),
            }
        )
        forged_path = tmp_path / "forged.json"
        forged_path.write_text(forged.model_dump_json(indent=2), encoding="utf-8")
        proc = subprocess.run(
            [
                opa_bin,
                "eval",
                "--format",
                "raw",
                "-d",
                str(rego),
                "-i",
                str(forged_path),
                "data.research.convergence.allow",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0
        assert proc.stdout.strip() == "false"
        assert json.loads(forged_path.read_text(encoding="utf-8"))["domain"] == "custom"
