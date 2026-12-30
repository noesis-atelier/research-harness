"""Tests for per-topic isolated workspaces, MCP rendering, and OPA topic_isolation.rego."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess  # noqa: S404
import tomllib
from pathlib import Path

import pytest
from connectors import topic_workspace as tw

from research_harness.models import Brief

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_template_topic_passes_python_and_opa_isolation() -> None:
    tpl = REPO_ROOT / "topics" / "_template"
    res = tw.verify_topic_isolation(tpl, REPO_ROOT)
    assert res["ok"] is True
    assert res["errors"] == []
    assert res["input"]["is_template"] is True
    assert res["input"]["mac_broker_ports"] == 0
    if shutil.which("opa"):
        assert res["opa_allow"] is True


@pytest.mark.parametrize(
    ("domain", "want_lens", "want_shape", "want_pit"),
    [
        ("general-universal", "custom_rubric_v1", "comparative_pareto", False),
        ("nyc-local-consumer", "pareto_mcda_v1", "comparative_pareto", False),
        ("tech-incentives", "eligibility_roi_v1", "set_exhaustive", False),
        ("fda-biomed", "grade_reg_tree_v1", "regulatory_causal", False),
        ("macro-public-filings", "pit_falsification_v1", "falsifiable_hypothesis", True),
    ],
)
def test_init_topic_scaffolds_all_domains_and_passes_opa(
    tmp_path: Path, domain: str, want_lens: str, want_shape: str, want_pit: bool
) -> None:
    tdir = tw.init_topic(
        REPO_ROOT,
        domain,
        f"audit-{domain[:8]}",
        f"Landscape question for {domain}",
        out_root=tmp_path,
    )
    assert (tdir / "topic.toml").is_file()
    assert (tdir / "brief.toml").is_file()
    assert (tdir / "landscape" / "rejected_log.json").is_file()
    for rel in ("evidence/warc", "evidence/lancedb", "evidence/duckdb", ".cache/cbm", "runs"):
        assert (tdir / rel).is_dir()
    tcfg = tomllib.loads((tdir / "topic.toml").read_text("utf-8"))
    assert tcfg["query_shape"] == want_shape
    braw = tomllib.loads((tdir / "brief.toml").read_text("utf-8"))
    assert braw["query_shape"] == want_shape
    brief = Brief.model_validate(braw)
    assert brief.decision_lens == want_lens
    assert brief.requires_pit is want_pit
    res = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res["ok"] is True
    assert res["errors"] == []
    if shutil.which("opa"):
        assert res["opa_allow"] is True


def test_init_topic_airgapped_enforces_0700_and_zero_remotes(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT,
        "nyc-local-consumer",
        "airgap-produce",
        "Airgapped winter produce survey",
        out_root=tmp_path,
        airgapped=True,
    )
    assert f"{stat.S_IMODE(tdir.stat().st_mode):04o}" == "0700"
    ok_res = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert ok_res["ok"] is True
    if shutil.which("opa"):
        assert ok_res["opa_allow"] is True

    os.chmod(tdir, 0o755)  # noqa: S103
    bad_mode = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert bad_mode["ok"] is False
    if shutil.which("opa"):
        assert bad_mode["opa_allow"] is False

    os.chmod(tdir, 0o700)
    git_bin = shutil.which("git")
    if git_bin:
        subprocess.run([git_bin, "init", "-q", str(tdir)], check=True)  # noqa: S603
        subprocess.run(  # noqa: S603
            [git_bin, "-C", str(tdir), "remote", "add", "origin", "https://example.invalid/r.git"],
            check=True,
        )
        bad_rem = tw.verify_topic_isolation(tdir, REPO_ROOT)
        assert bad_rem["ok"] is False
        assert bad_rem["input"]["git_remotes_count"] == 1
        if shutil.which("opa"):
            assert bad_rem["opa_allow"] is False


def test_init_topic_vault_link_routes_to_private_vault(tmp_path: Path) -> None:
    hub = tmp_path / "hub"
    vault = tmp_path / "vault"
    shutil.copytree(REPO_ROOT / "packs", hub / "packs")
    shutil.copytree(REPO_ROOT / "policy", hub / "policy")
    (hub / ".research-vault.local.toml").write_text('vault_root = "../vault"\n', "utf-8")
    tdir = tw.init_topic(hub, "nyc-local-consumer", "vault-apples", "Private NYC apple study")
    assert tdir == (vault / "topics" / "nyc-local-consumer" / "vault-apples").resolve()
    cfg = tomllib.loads((tdir / "topic.toml").read_text("utf-8"))
    assert cfg["isolation_mode"] == "vault_private"
    assert cfg["index"]["xerj_prefix"] == "rv-topic-vault-apples"
    res = tw.verify_topic_isolation(tdir, hub)
    assert res["ok"] is True


def test_init_topic_rejects_bad_slug_or_domain(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="invalid"):
        tw.init_topic(
            REPO_ROOT,
            "nyc-local-consumer",
            "../escape",
            "Test landscape question",
            out_root=tmp_path,
        )
    with pytest.raises(ValueError, match="invalid"):
        tw.init_topic(
            REPO_ROOT, "unknown-domain", "valid-slug", "Test landscape question", out_root=tmp_path
        )


def test_render_topic_mcp_isolates_cbm_xerj_uvx_and_placeholders(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "macro-public-filings", "edgar-pit-2026", "PIT SEC study", out_root=tmp_path
    )
    mcp_path = tw.render_topic_mcp(tdir, REPO_ROOT)
    assert mcp_path == tdir / ".mcp.local.json"
    data = json.loads(mcp_path.read_text("utf-8"))
    srvs = data["mcpServers"]
    assert srvs["codebase-memory"]["env"]["CBM_CACHE_DIR"] == str((tdir / ".cache/cbm").resolve())
    assert srvs["xerj"]["env"]["XERJ_PREFIX"] == "rh-topic-edgar-pit-2026"
    assert srvs["xerj"]["env"]["XERJ_URL"] == "http://127.0.0.1:9200"
    assert srvs["edgartools_mcp"]["args"][0] == "--isolated"
    assert srvs["edgartools_mcp"]["env"]["EDGAR_IDENTITY"] == "${EDGAR_IDENTITY}"
    assert tw.has_inline_secrets_in_mcp(mcp_path) is False
    res = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res["ok"] is True


def test_verify_denies_inline_secret_in_mcp_local(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "secret-leak", "Test landscape question", out_root=tmp_path
    )
    mcp_path = tw.render_topic_mcp(tdir, REPO_ROOT)
    data = json.loads(mcp_path.read_text("utf-8"))
    data["mcpServers"]["brave_local_search"]["env"]["BRAVE_API_KEY"] = "BSA_raw_secret_12345"
    mcp_path.write_text(json.dumps(data), "utf-8")
    res = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res["ok"] is False
    assert res["input"]["mcp_local_has_inline_secrets"] is True
    if shutil.which("opa"):
        assert res["opa_allow"] is False


def test_verify_denies_cross_topic_symlink(tmp_path: Path) -> None:
    t1 = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "topic-alpha", "Alpha question", out_root=tmp_path
    )
    t2 = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "topic-beta", "Beta question", out_root=tmp_path
    )
    os.symlink(t2 / "brief.toml", t1 / "evidence" / "leaked.toml")
    res = tw.verify_topic_isolation(t1, REPO_ROOT)
    assert res["ok"] is False
    assert res["input"]["has_cross_topic_symlinks"] is True
    if shutil.which("opa"):
        assert res["opa_allow"] is False


def test_verify_denies_path_traversal_and_absolute_paths(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "path-escape", "Test landscape question", out_root=tmp_path
    )
    tp = tdir / "topic.toml"
    tp.write_text(
        tp.read_text("utf-8").replace('runs_dir = "runs"', 'runs_dir = "../escape"'), "utf-8"
    )
    res = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res["ok"] is False
    if shutil.which("opa"):
        assert res["opa_allow"] is False


def test_verify_denies_broker_ports_and_shared_xerj_prefix(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "adr0002-bad", "Test landscape question", out_root=tmp_path
    )
    tp = tdir / "topic.toml"
    raw = tp.read_text("utf-8")
    tp.write_text(raw.replace("mac_broker_ports = 0", "mac_broker_ports = 1"), "utf-8")
    res_port = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res_port["ok"] is False
    if shutil.which("opa"):
        assert res_port["opa_allow"] is False

    tp.write_text(
        raw.replace('xerj_prefix = "rh-topic-adr0002-bad"', 'xerj_prefix = "research-harness"'),
        "utf-8",
    )
    res_pfx = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res_pfx["ok"] is False
    if shutil.which("opa"):
        assert res_pfx["opa_allow"] is False


def test_verify_denies_tampered_pack_sha256(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "tamper-sha", "Test landscape question", out_root=tmp_path
    )
    tp = tdir / "topic.toml"
    cfg = tomllib.loads(tp.read_text("utf-8"))
    tp.write_text(tp.read_text("utf-8").replace(cfg["topic_pack_sha256"], "0" * 64), "utf-8")
    res = tw.verify_topic_isolation(tdir, REPO_ROOT)
    assert res["ok"] is False
    assert any("topic_pack_sha256" in e for e in res["errors"])


def test_cli_init_render_mcp_and_verify_roundtrip(tmp_path: Path) -> None:
    rc_init = tw.main(
        [
            "init",
            "--root",
            str(REPO_ROOT),
            "--domain",
            "nyc-local-consumer",
            "--slug",
            "cli-smoke",
            "--question",
            "Best winter carrots?",
            "--out",
            str(tmp_path),
            "--airgapped",
        ]
    )
    assert rc_init == 0
    tdir = tmp_path / "nyc-local-consumer" / "cli-smoke"
    assert tw.main(["render-mcp", "--root", str(REPO_ROOT), str(tdir)]) == 0
    assert tw.main(["verify", "--root", str(REPO_ROOT), str(tdir)]) == 0
