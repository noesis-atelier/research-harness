"""Tests for declarative research-harness.topic-pack.v1 contracts and compliance firewall."""

from __future__ import annotations

from pathlib import Path

from research_harness.packs import validate_all_packs, validate_topic_pack

REPO_ROOT = Path(__file__).resolve().parents[1]

VALID_MINIMAL_PACK = """schema_version = "research-harness.topic-pack.v1"

[pack]
id = "us-legal-regulatory"
name = "US Legal Regulatory"
version = "1.0.0"
visibility = "tier1-public"
ecosystem_boundary = "ecosystem2-non-trading"
max_broker_ports = 0
requires_pit = false

[compliance]
allow_html_scraping = false
allow_captcha_bypass = false
honor_robots_txt = true
prompt_injection_untrusted_text = true
allowed_spdx_licenses = ["MIT", "Apache-2.0"]

[source_tiers]
allow_t3_as_sole_support = false

[[connectors]]
id = "govinfo_v2"
execution_layer = "connectors_adapter"
base_url = "https://api.govinfo.gov"
env_var = "DATA_GOV_API_KEY"
enforce_protego_robots = true

[[mcp_servers]]
id = "gov_mcp_a"
spdx_license = "MIT"
command = "uvx"
args = ["gov-mcp"]
read_only = true
owns_sources = ["govinfo_v2"]

[rubric]
decision_lens = "custom_rubric_v1"
"""


def test_all_builtin_packs_validate_cleanly() -> None:
    results = validate_all_packs(REPO_ROOT)
    expected = {
        "packs/_template/topic-pack.toml",
        "packs/fda-biomed/topic-pack.toml",
        "packs/general-universal/topic-pack.toml",
        "packs/macro-public-filings/topic-pack.toml",
        "packs/nyc-local-consumer/topic-pack.toml",
        "packs/tech-incentives/topic-pack.toml",
    }
    assert expected.issubset(results.keys())
    for pack_rel, errs in results.items():
        assert errs == [], f"{pack_rel} failed validation: {errs}"


def test_valid_drop_in_pack_passes_with_zero_core_code(tmp_path: Path) -> None:
    p = tmp_path / "topic-pack.toml"
    p.write_text(VALID_MINIMAL_PACK, encoding="utf-8")
    assert validate_topic_pack(p) == []


def test_pack_firewall_rejects_scraping_captcha_robots_and_broker_ports(tmp_path: Path) -> None:
    bad = (
        VALID_MINIMAL_PACK.replace("allow_html_scraping = false", "allow_html_scraping = true")
        .replace("allow_captcha_bypass = false", "allow_captcha_bypass = true")
        .replace("honor_robots_txt = true", "honor_robots_txt = false")
        .replace("max_broker_ports = 0", "max_broker_ports = 1")
    )
    p = tmp_path / "topic-pack.toml"
    p.write_text(bad, encoding="utf-8")
    errs = validate_topic_pack(p)
    assert any("allow_html_scraping" in e for e in errs)
    assert any("allow_captcha_bypass" in e for e in errs)
    assert any("honor_robots_txt" in e for e in errs)
    assert any("max_broker_ports" in e for e in errs)


def test_pack_firewall_rejects_agpl_duplicate_sources_inline_secrets_and_banned_extras(
    tmp_path: Path,
) -> None:
    fake_tok = "sk-" + "TestValue" * 3
    bad = (
        VALID_MINIMAL_PACK.replace('spdx_license = "MIT"', 'spdx_license = "AGPL-3.0"')
        .replace('env_var = "DATA_GOV_API_KEY"', f'api_key = "{fake_tok}"')
        .replace(
            'args = ["gov-mcp"]',
            'args = ["--from", "pyeuropepmc[agentic]", "pyeuropepmc"]',
        )
        + '\n[[mcp_servers]]\nid = "gov_mcp_b"\nspdx_license = "MIT"\n'
        + 'command = "uvx"\nargs = ["other"]\nread_only = true\nowns_sources = ["govinfo_v2"]\n'
    )
    p = tmp_path / "topic-pack.toml"
    p.write_text(bad, encoding="utf-8")
    errs = validate_topic_pack(p, banned_extras=["pyeuropepmc[agentic]"])
    assert any("spdx_license" in e for e in errs)
    assert any("inline secret" in e or "credential pattern" in e for e in errs)
    assert any("duplicate owns_sources" in e for e in errs)
    assert any("banned extra" in e for e in errs)


def test_pack_firewall_rejects_core_orchestrator_and_forbidden_connector_port(
    tmp_path: Path,
) -> None:
    bad = VALID_MINIMAL_PACK.replace(
        'execution_layer = "connectors_adapter"', 'execution_layer = "core_orchestrator"'
    ).replace('base_url = "https://api.govinfo.gov"', 'base_url = "https://api.govinfo.gov:7496"')
    p = tmp_path / "topic-pack.toml"
    p.write_text(bad, encoding="utf-8")
    errs = validate_topic_pack(p, forbidden_ports={4001, 4002, 7496, 7497, 8796, 8798, 9223})
    assert any("core_orchestrator" in e for e in errs)
    assert any("forbidden port 7496" in e for e in errs)
