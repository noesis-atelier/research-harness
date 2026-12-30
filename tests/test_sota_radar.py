"""Tests for continuous SOTA, SPDX, security-floor, SBOM, and deprecation radar."""

from __future__ import annotations

import json
import shutil
import subprocess  # noqa: S404
from datetime import date
from pathlib import Path

from connectors import sota_radar as sr

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_live_repo_sota_radar_passes_and_notes_ifixit_mitigation() -> None:
    res = sr.run_sota_radar(REPO_ROOT, as_of=date(2026, 12, 30))
    assert res["ok"] is True
    assert res["errors"] == []
    assert res["uv_lock_packages"] > 0
    assert res["mise_lock_tools"] == 17
    assert res["upgrade_triggers_count"] >= 5
    dep = next(d for d in res["deprecations"] if d["id"] == "ifixit_v2_keyless_sunset")
    assert dep["days_remaining"] == 2
    assert dep["api_key_enforced"] is True
    assert dep["status"] == "mitigated_api_key_enforced"
    assert any("ifixit_v2_keyless_sunset" in w for w in res["warnings"])


def test_sota_radar_accepts_permissive_sbom_with_bounded_exceptions(tmp_path: Path) -> None:
    sbom = tmp_path / "good.cdx.json"
    sbom.write_text(
        json.dumps(
            {
                "bomFormat": "CycloneDX",
                "components": [
                    {
                        "name": "duckdb",
                        "version": "2.0.1",
                        "licenses": [{"license": {"id": "MIT"}}],
                    },
                    {
                        "name": "lancedb",
                        "version": "0.42.1",
                        "licenses": [{"expression": "Apache-2.0"}],
                    },
                    {
                        "name": "just",
                        "version": "1.60.0",
                        "licenses": [{"license": {"id": "CC0-1.0"}}],
                    },
                    {
                        "name": "xerj",
                        "version": "0.1.0",
                        "licenses": [{"license": {"id": "Apache-2.0"}}],
                    },
                    {
                        "name": "dual-lib",
                        "version": "1.0.0",
                        "licenses": [{"expression": "MIT OR GPL-3.0-only"}],
                    },
                ],
            }
        ),
        "utf-8",
    )
    res = sr.run_sota_radar(REPO_ROOT, sbom_path=sbom, as_of=date(2026, 12, 30))
    assert res["ok"] is True
    assert res["sbom_components_checked"] == 5


def test_sota_radar_blocks_agpl_license_in_sbom(tmp_path: Path) -> None:
    sbom = tmp_path / "agpl.cdx.json"
    sbom.write_text(
        json.dumps(
            {
                "components": [
                    {
                        "name": "bad-pdf",
                        "version": "1.2.3",
                        "licenses": [{"license": {"id": "AGPL-3.0-only"}}],
                    }
                ]
            }
        ),
        "utf-8",
    )
    res = sr.run_sota_radar(REPO_ROOT, sbom_path=sbom, as_of=date(2026, 12, 30))
    assert res["ok"] is False
    assert any("AGPL-3.0-only" in e for e in res["errors"])


def test_sota_radar_blocks_banned_package_and_lancedb_floor_in_sbom(tmp_path: Path) -> None:
    sbom = tmp_path / "bad_pkg.cdx.json"
    sbom.write_text(
        json.dumps(
            {
                "components": [
                    {
                        "name": "langchain",
                        "version": "1.0.0",
                        "licenses": [{"license": {"id": "MIT"}}],
                    },
                    {
                        "name": "lancedb",
                        "version": "0.41.0",
                        "licenses": [{"license": {"id": "Apache-2.0"}}],
                    },
                ]
            }
        ),
        "utf-8",
    )
    res = sr.run_sota_radar(REPO_ROOT, sbom_path=sbom, as_of=date(2026, 12, 30))
    assert res["ok"] is False
    assert any("langchain" in e for e in res["errors"])
    assert any("lancedb" in e for e in res["errors"])


def test_sota_radar_fails_if_ifixit_reverts_to_keyless(tmp_path: Path) -> None:
    for fn in (
        "RESEARCH_ECOSYSTEM_MANIFEST.toml",
        "upstream-map.toml",
        "mise.toml",
        "mise.lock",
        "uv.lock",
        "pyproject.toml",
    ):
        shutil.copy2(REPO_ROOT / fn, tmp_path / fn)
    shutil.copytree(REPO_ROOT / "packs", tmp_path / "packs")
    nyc = tmp_path / "packs" / "nyc-local-consumer" / "topic-pack.toml"
    nyc.write_text(
        nyc.read_text("utf-8").replace('env_var = "IFIXIT_API_KEY"', 'env_var = ""'), "utf-8"
    )
    res = sr.run_sota_radar(tmp_path, as_of=date(2026, 12, 30))
    assert res["ok"] is False
    assert any("ifixit_v2_keyless_sunset" in e for e in res["errors"])


def test_sota_radar_fails_on_missing_mise_lock_tool(tmp_path: Path) -> None:
    for fn in (
        "RESEARCH_ECOSYSTEM_MANIFEST.toml",
        "upstream-map.toml",
        "mise.toml",
        "uv.lock",
        "pyproject.toml",
    ):
        shutil.copy2(REPO_ROOT / fn, tmp_path / fn)
    shutil.copytree(REPO_ROOT / "packs", tmp_path / "packs")
    (tmp_path / "mise.lock").write_text("lockfile_version = 5\n[tools]\n", "utf-8")
    res = sr.run_sota_radar(tmp_path, as_of=date(2026, 12, 30))
    assert res["ok"] is False
    assert any("mise.lock missing tool" in e for e in res["errors"])


def test_sota_radar_with_live_syft_sbom_when_available(tmp_path: Path) -> None:
    syft_bin = shutil.which("syft")
    if not syft_bin:
        return
    sbom = tmp_path / "live.cdx.json"
    subprocess.run(  # noqa: S603
        [
            syft_bin,
            f"dir:{REPO_ROOT}",
            "--exclude",
            "./.venv/**",
            "-o",
            f"cyclonedx-json={sbom}",
            "-q",
        ],
        check=True,
    )
    res = sr.run_sota_radar(REPO_ROOT, sbom_path=sbom, as_of=date(2026, 12, 30))
    assert res["ok"] is True
    assert res["sbom_components_checked"] > 0


def test_sota_radar_cli_exit_zero() -> None:
    assert sr.main(["--root", str(REPO_ROOT), "--as-of", "2026-12-30"]) == 0
