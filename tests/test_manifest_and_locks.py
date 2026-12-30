"""Tests for manifest loading, deterministic SHA-256 lock sealing, and uv.lock audits."""

from __future__ import annotations

import json
import os
from pathlib import Path

from research_harness import cli
from research_harness.manifest import (
    LOCK_FILENAME,
    audit_uv_lock,
    load_manifest,
    load_upstream_map,
    seal_manifest,
    verify_manifest,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_mini_repo(root: Path) -> None:
    (root / "src" / "research_harness").mkdir(parents=True)
    (root / "docs" / "adr").mkdir(parents=True)
    (root / "src" / "research_harness" / "__init__.py").write_text('"""pkg"""\n', encoding="utf-8")
    (root / "docs" / "adr" / "ADR-0001-init.md").write_text("# ADR 1\n", encoding="utf-8")
    (root / "AGENTS.md").write_text("# Agents\nShort guide.\n", encoding="utf-8")
    os.symlink("AGENTS.md", root / "GEMINI.md")
    (root / "RESEARCH_ECOSYSTEM_MANIFEST.toml").write_text(
        'schema_version = "research.ecosystem-manifest.v1"\n'
        "[meta]\nmac_broker_ports = 0\n"
        "[budget]\nmax_prod_loc = 900\nmax_module_loc = 250\nmax_adrs = 8\n"
        "agents_md_max_lines = 45\nagents_md_max_chars = 1600\n"
        "[frontier_models]\nallowed = ['claude-opus-5-6', 'gpt-6.3-astra', 'gemini-4-neon']\n"
        "[network]\nallowed_hosts = ['127.0.0.1', '::1']\n"
        "forbidden_ports = [4001, 4002, 7496, 7497, 8796, 8798, 9223]\n",
        encoding="utf-8",
    )
    (root / "upstream-map.toml").write_text(
        'schema_version = "studio.upstream-map.v1"\n'
        "[policy]\n"
        'banned_packages = ["litellm", "yfinance", "crawlee", "impit"]\n'
        'banned_extras = ["pydantic-ai-harness[prefect]", "pyeuropepmc[agentic]"]\n'
        'security_floors = { lancedb = ">=0.42.1" }\n',
        encoding="utf-8",
    )


def test_live_repo_manifests_and_budgets_pass() -> None:
    mf = load_manifest(REPO_ROOT)
    up = load_upstream_map(REPO_ROOT)
    assert mf.meta["mac_broker_ports"] == 0
    assert mf.meta["port_offset"] == 300
    assert up["policy"]["security_floors"]["lancedb"] == ">=0.42.1"
    report, errs = verify_manifest(REPO_ROOT, check_lock=False)
    assert errs == []
    assert report["ok"] is True
    assert report["src_loc"] <= 900
    assert report["max_module_loc"] <= 250
    assert 1 <= report["adr_count"] <= 8


def test_seal_and_verify_deterministic_lock_and_drift_detection(tmp_path: Path) -> None:
    _make_mini_repo(tmp_path)
    first = seal_manifest(tmp_path)
    first_bytes = (tmp_path / LOCK_FILENAME).read_bytes()
    second = seal_manifest(tmp_path)
    assert first == second
    assert (tmp_path / LOCK_FILENAME).read_bytes() == first_bytes
    assert list(first["file_hashes"]) == sorted(first["file_hashes"])

    report, errs = verify_manifest(tmp_path, check_lock=True)
    assert errs == []
    assert report["ok"] is True

    (tmp_path / "AGENTS.md").write_text("# Agents\nTampered.\n", encoding="utf-8")
    _, drift_errs = verify_manifest(tmp_path, check_lock=True)
    assert any("out of date" in e for e in drift_errs)


def test_audit_uv_lock_blocks_banned_packages_extras_and_lancedb_floor(tmp_path: Path) -> None:
    _make_mini_repo(tmp_path)
    up = load_upstream_map(tmp_path)
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "litellm"\nversion = "1.0.0"\n'
        '[[package]]\nname = "lancedb"\nversion = "0.40.0"\n',
        encoding="utf-8",
    )
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\nversion = "0.1.0"\n'
        'dependencies = ["pydantic-ai-harness[prefect]>=1.0.0"]\n',
        encoding="utf-8",
    )
    _, errs = audit_uv_lock(tmp_path, up)
    assert any("banned package" in e and "litellm" in e for e in errs)
    assert any("security floor violated" in e and "lancedb" in e for e in errs)
    assert any("banned extra" in e and "prefect" in e for e in errs)


def test_cli_init_campaign_and_sync_workers(tmp_path: Path) -> None:
    rc_workers = cli.main(["--root", str(REPO_ROOT), "sync-workers"])
    assert rc_workers == 0
    rc_init = cli.main(
        [
            "--root",
            str(REPO_ROOT),
            "init-campaign",
            "--domain",
            "nyc-local-consumer",
            "--slug",
            "smoke-winter",
            "--out",
            str(tmp_path),
            "--question",
            "Best winter apples in NYC?",
        ]
    )
    assert rc_init == 0
    brief_path = tmp_path / "nyc-local-consumer" / "smoke-winter" / "brief.toml"
    assert brief_path.is_file()
    text = brief_path.read_text(encoding="utf-8")
    assert "mac_broker_ports = 0" in text
    assert 'decision_lens = "pareto_mcda_v1"' in text


def test_cli_seal_and_verify_manifest_roundtrip(tmp_path: Path, capsys: object) -> None:
    _make_mini_repo(tmp_path)
    assert cli.main(["--root", str(tmp_path), "seal"]) == 0
    assert cli.main(["--root", str(tmp_path), "verify-manifest"]) == 0
    lock_obj = json.loads((tmp_path / LOCK_FILENAME).read_text(encoding="utf-8"))
    assert lock_obj["schema_version"] == "research.ecosystem-manifest-lock.v1"


def test_dependabot_safe_lock_excludes_uv_lock_and_tracks_topic_template(tmp_path: Path) -> None:
    _make_mini_repo(tmp_path)
    tpl = tmp_path / "topics" / "_template" / "landscape"
    tpl.mkdir(parents=True)
    (tmp_path / "topics" / "_template" / "topic.toml").write_text('topic_slug = "x"\n', "utf-8")
    (tmp_path / "topics" / "_template" / "brief.toml").write_text('schema_version = "1"\n', "utf-8")
    (tpl / "rejected_log.json").write_text('{"rejected_candidates": []}\n', "utf-8")
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "lancedb"\nversion = "0.42.1"\n', "utf-8"
    )
    lock_obj = seal_manifest(tmp_path)
    assert "uv.lock" not in lock_obj["file_hashes"]
    assert "topics/_template/topic.toml" in lock_obj["file_hashes"]
    assert "topics/_template/brief.toml" in lock_obj["file_hashes"]
    assert "topics/_template/landscape/rejected_log.json" in lock_obj["file_hashes"]
    # Dependabot bumps uv.lock to a newer safe version -> lockfile stays green!
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "lancedb"\nversion = "0.43.0"\n', "utf-8"
    )
    report, errs = verify_manifest(tmp_path, check_lock=True)
    assert errs == []
    assert report["ok"] is True
    # But a vulnerable or banned package in uv.lock is STILL caught by audit_uv_lock!
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "lancedb"\nversion = "0.41.0"\n', "utf-8"
    )
    _, vuln_errs = verify_manifest(tmp_path, check_lock=True)
    assert any("security floor violated" in e for e in vuln_errs)
