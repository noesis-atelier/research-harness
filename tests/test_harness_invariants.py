"""Tests for AAIF invariants, core LOC/import budgets, offline eval harnesses, and OPA gate."""

from __future__ import annotations

import ast
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from research_harness.manifest import audit_adrs, audit_agents_md, audit_src_budget, load_manifest
from research_harness.models import ConvergenceVerdict

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evals.inspect_convergence_eval import (  # noqa: E402
    DEFAULT_FIXTURE,
    run_offline_replay,
    score_verdict_rubric,
)

BANNED_DIRECT_SERVER_IMPORTS = {"fastapi", "flask", "starlette", "uvicorn", "http.server"}
BANNED_CORE_HTTP_IMPORTS = {"requests", "httpx", "aiohttp", "urllib3", "urllib.request"}


def test_aaif_root_files_and_symlink() -> None:
    stats, errs = audit_agents_md(REPO_ROOT)
    assert errs == []
    assert 1 <= stats["lines"] <= 45
    assert 1 <= stats["chars"] <= 1600
    assert stats["html_comments"] == 0
    assert (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n"
    gemini = REPO_ROOT / "GEMINI.md"
    assert gemini.is_symlink()
    assert str(gemini.readlink()) == "AGENTS.md"


def test_src_loc_budget_and_ast_import_hygiene() -> None:
    counts, errs = audit_src_budget(REPO_ROOT, max_total=900, max_module=250)
    assert errs == []
    assert sum(counts.values()) <= 900
    assert max(counts.values()) <= 250
    for py_file in sorted((REPO_ROOT / "src" / "research_harness").glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name)
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
                imported.add(node.module.split(".")[0])
        assert imported.isdisjoint(BANNED_DIRECT_SERVER_IMPORTS), f"server import in {py_file.name}"
        assert imported.isdisjoint(BANNED_CORE_HTTP_IMPORTS), f"raw http import in {py_file.name}"


def test_promptfoo_config_valid_offline_yaml() -> None:
    cfg = yaml.safe_load((REPO_ROOT / "evals" / "promptfooconfig.yaml").read_text(encoding="utf-8"))
    assert isinstance(cfg, dict)
    assert len(cfg["tests"]) >= 5
    joined = json.dumps(cfg).lower()
    assert "disconfirmation" in joined
    assert "abstained" in joined
    assert "prompt_injection" in joined or "prompt injection" in joined
    assert "mac_broker_ports=0" in joined


def test_offline_inspect_replay_and_draco_penalties() -> None:
    result = run_offline_replay(DEFAULT_FIXTURE)
    assert result["passed"] is True
    assert result["parity"] is True
    assert result["digest_errors"] == []
    assert result["rubric"]["score"] == 1.0
    assert result["rubric"]["penalties"] == []

    base = ConvergenceVerdict.model_validate_json(
        (DEFAULT_FIXTURE / "convergence_verdict.json").read_text(encoding="utf-8")
    )
    bleed = base.model_copy(update={"mac_broker_ports": 1})
    scored = score_verdict_rubric(bleed)
    assert "adr0002_broker_port_bleed" in scored["penalties"]
    assert scored["score"] == 0.0

    suppressed = base.model_copy(
        update={
            "contradictions": base.contradictions.model_copy(update={"suppressed": 1}),
            "grounding": base.grounding.model_copy(update={"provenance_cycles": 1}),
        }
    )
    scored_sup = score_verdict_rubric(suppressed)
    assert "silent_contradiction_suppression" in scored_sup["penalties"]
    assert "circular_provenance_cycle" in scored_sup["penalties"]
    assert scored_sup["score"] == 0.0


def test_live_opa_harness_invariants_gate(tmp_path: Path) -> None:
    opa_bin = shutil.which("opa")
    rego = REPO_ROOT / "policy" / "harness_invariants.rego"
    if not opa_bin or not rego.is_file():
        return
    mf = load_manifest(REPO_ROOT)
    counts, _ = audit_src_budget(REPO_ROOT)
    adr_count, _ = audit_adrs(REPO_ROOT)
    ag, _ = audit_agents_md(REPO_ROOT)
    payload = {
        "dependencies": ["duckdb>=2.0.1", "polars>=2.1.0", "pydantic>=2.14.4", "lancedb>=0.42.1"],
        "package_versions": {"lancedb": "0.42.1"},
        "licenses": [
            {"package": "duckdb", "spdx": "MIT"},
            {"package": "pydantic", "spdx": "MIT"},
            {"package": "lancedb", "spdx": "Apache-2.0"},
            {"package": "just", "spdx": "CC0-1.0"},
        ],
        "bind_hosts": mf.network["allowed_hosts"],
        "bound_ports": list(mf.network["ports"].values()),
        "mac_broker_ports": mf.meta["mac_broker_ports"],
        "active_models": mf.frontier_models["allowed"],
        "review_models": [
            m
            for m in mf.frontier_models["allowed"]
            if m not in set(mf.frontier_models["reviewer_ineligible"])
        ],
        "src_loc": sum(counts.values()),
        "max_module_loc": max(counts.values()),
        "adr_count": adr_count,
        "agents_md_lines": ag["lines"],
        "agents_md_chars": ag["chars"],
    }
    inp = tmp_path / "harness_input.json"
    inp.write_text(json.dumps(payload), encoding="utf-8")
    proc = subprocess.run(
        [
            opa_bin,
            "eval",
            "--format",
            "raw",
            "-d",
            str(rego),
            "-i",
            str(inp),
            "data.research.harness.allow",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stdout.strip() == "true"
