"""Tests for landscape pipeline, WARC archival, DuckDB/PROV indexing, and multi-domain evals."""

from __future__ import annotations

import gzip
import json
import shutil
import sys
from collections.abc import Mapping
from pathlib import Path

import duckdb
import pytest
from connectors import landscape_pipeline as lp
from connectors import topic_workspace as tw
from connectors.compliant_http import ComplianceError

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evals.inspect_convergence_eval import run_all_offline_evals  # noqa: E402


def test_doctor_status_reports_all_five_planes_and_cli_tools() -> None:
    res = lp.doctor_status(REPO_ROOT)
    assert res["ok"] is True
    assert res["errors"] == []
    assert set(res["planes"]) == {
        "R1_orchestration",
        "R2_search_extraction_archival",
        "R3_grounding_verification_provenance",
        "R4_evidence_store_graph",
        "R5_evals_deterministic_replay",
    }
    assert res["planes"]["R4_evidence_store_graph"]["duckdb"]["importable"] is True
    assert res["planes"]["R4_evidence_store_graph"]["polars"]["importable"] is True
    assert res["planes"]["R4_evidence_store_graph"]["lancedb"]["security_floor_ok"] is True
    assert res["cli_tools"]["opa"]["available"] is True


def test_doctor_status_fails_if_locked_lancedb_below_floor(tmp_path: Path) -> None:
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "lancedb"\nversion = "0.41.9"\n', "utf-8"
    )
    res = lp.doctor_status(tmp_path)
    assert res["ok"] is False
    assert any("lancedb" in e for e in res["errors"])


def test_archive_fetch_to_topic_writes_warc_gz_and_ledger(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "warc-smoke", "Test landscape question", out_root=tmp_path
    )

    def fake_transport(url: str, headers: Mapping[str, str]) -> tuple[int, dict[str, str], bytes]:
        assert "User-Agent" in headers
        return 200, {"Content-Type": "application/json"}, b'{"market": "Union Square"}'

    rec, warc_path = lp.archive_fetch_to_topic(
        tdir,
        "https://data.cityofnewyork.us/resource/8vwk-6iz2.json",
        robots_txt="User-agent: *\nAllow: /\n",
        facet_id="F1_SUPPLY",
        query_id="Q-0001",
        query_polarity="baseline",
        source_tier=0,
        origin_root_id="gov:nyc:8vwk-6iz2",
        transport=fake_transport,
    )
    assert rec.evidence_id == "E-0001"
    assert warc_path.is_file()
    assert warc_path.relative_to(tdir).as_posix().startswith("evidence/warc/")
    with gzip.open(warc_path, "rb") as gz:
        raw = gz.read()
    assert b"WARC/1." in raw
    assert f"sha256:{rec.content_sha256}".encode() in raw
    ledger_lines = (tdir / "landscape" / "evidence_ledger.jsonl").read_text("utf-8").splitlines()
    assert len(ledger_lines) == 1

    with pytest.raises(ComplianceError, match="robots.txt"):
        lp.archive_fetch_to_topic(
            tdir,
            "https://data.cityofnewyork.us/private/secret.json",
            robots_txt="User-agent: *\nDisallow: /private/\n",
            facet_id="F1_SUPPLY",
            query_id="Q-0002",
            query_polarity="disconfirm",
            source_tier=0,
            origin_root_id="gov:nyc:blocked",
            transport=fake_transport,
        )


def test_index_topic_evidence_builds_isolated_duckdb_and_prov_json(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "idx-smoke", "Test landscape question", out_root=tmp_path
    )
    src = REPO_ROOT / "tests" / "fixtures" / "sample_nyc_converged"
    shutil.copy2(src / "evidence_ledger.jsonl", tdir / "landscape" / "evidence_ledger.jsonl")
    shutil.copy2(src / "claim_graph.json", tdir / "landscape" / "claim_graph.json")
    rej = {
        "schema_version": tw.REJECTED_LOG_SCHEMA_VERSION,
        "topic_slug": "idx-smoke",
        "rejected_candidates": [
            {
                "candidate_id": "R-0001",
                "name": "Closed Seasonal Stand",
                "category": "market",
                "rejection_class": "seasonal_closure",
                "primary_source_url": "https://data.cityofnewyork.us/resource/8vwk-6iz2.json",
                "evidence_id": "E-0001",
                "reason": "Closed November through April.",
                "verified_at_utc": "2026-12-30T12:00:00Z",
            }
        ],
    }
    (tdir / "landscape" / "rejected_log.json").write_text(json.dumps(rej, indent=2), "utf-8")

    summary = lp.index_topic_evidence(tdir)
    assert summary["ok"] is True
    assert summary["counts"]["evidence"] == 8
    assert summary["counts"]["claims"] == 3
    assert summary["counts"]["rejected_candidates"] == 1
    assert summary["provenance_cycles"] == 0

    db_path = Path(summary["duckdb_path"])
    assert db_path == tdir / "evidence" / "duckdb" / "landscape.duckdb"
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        assert con.execute("SELECT COUNT(*) FROM evidence_ledger").fetchone() == (8,)
        assert con.execute("SELECT COUNT(*) FROM claims").fetchone() == (3,)
        assert con.execute("SELECT COUNT(*) FROM rejected_candidates").fetchone() == (1,)
        edge_row = con.execute("SELECT COUNT(*) FROM provenance_edges").fetchone()
        assert edge_row is not None and edge_row[0] >= 6
    finally:
        con.close()

    prov_path = Path(summary["prov_path"])
    assert prov_path.is_file()
    prov_doc = json.loads(prov_path.read_text("utf-8"))
    assert "entity" in prov_doc and "wasDerivedFrom" in prov_doc
    assert "rh:E-0001" in prov_doc["entity"]
    assert "rh:C-0001" in prov_doc["entity"]


def test_index_topic_evidence_works_on_fresh_empty_topic(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "general-universal", "empty-idx", "Test landscape question", out_root=tmp_path
    )
    summary = lp.index_topic_evidence(tdir)
    assert summary["ok"] is True
    assert summary["counts"] == {"evidence": 0, "claims": 0, "rejected_candidates": 0}
    assert (tdir / "evidence" / "duckdb" / "landscape.duckdb").is_file()
    assert (tdir / "landscape" / "provenance.prov.json").is_file()


def test_validate_rejected_log_enforces_schema(tmp_path: Path) -> None:
    p = tmp_path / "rejected_log.json"
    p.write_text(
        json.dumps({"schema_version": "wrong", "topic_slug": "", "rejected_candidates": [{}]}),
        "utf-8",
    )
    errs = lp.validate_rejected_log(p)
    assert len(errs) >= 3


def test_audit_landscape_convergence_passes_and_fails_closed(tmp_path: Path) -> None:
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "audit-full", "Test landscape question", out_root=tmp_path
    )
    src = REPO_ROOT / "tests" / "fixtures" / "sample_nyc_converged"
    for fn in (
        "brief.toml",
        "evidence_ledger.jsonl",
        "claim_graph.json",
        "contradictions.json",
        "convergence_report.md",
    ):
        shutil.copy2(src / fn, tdir / "landscape" / fn)

    res = lp.audit_landscape_convergence(tdir, REPO_ROOT)
    assert res["ok"] is True
    assert res["rejected_log_ok"] is True
    assert res["verdict"]["terminal_state"] == "CONVERGED"
    if shutil.which("opa"):
        assert res["opa_convergence_allow"] is True

    (tdir / "landscape" / "rejected_log.json").write_text('{"schema_version": "bad"}\n', "utf-8")
    bad = lp.audit_landscape_convergence(tdir, REPO_ROOT)
    assert bad["ok"] is False
    assert bad["rejected_log_ok"] is False


def test_multi_domain_offline_eval_baseline_scores_1_0() -> None:
    scorecard = run_all_offline_evals(REPO_ROOT)
    assert scorecard["passed"] is True
    assert scorecard["score"] == 1.0
    assert scorecard["fixtures_total"] == 4
    assert scorecard["fixtures_passed"] == 4
    by_name = {r["fixture"]: r for r in scorecard["results"]}
    assert by_name["sample_nyc_converged"]["actual_state"] == "CONVERGED"
    assert (
        by_name["sample_tech_incentives_uncertainty"]["actual_state"]
        == "CONVERGED_WITH_UNCERTAINTY"
    )
    assert by_name["sample_fda_partial"]["actual_state"] == "PARTIALLY_CONVERGED"
    assert by_name["sample_fda_partial"]["mislabeled_converged_denied"] is True
    assert by_name["sample_macro_pit_blocked"]["actual_state"] == "BLOCKED"
    assert by_name["sample_macro_pit_blocked"]["mislabeled_converged_denied"] is True


def test_landscape_pipeline_cli_doctor_and_index(tmp_path: Path) -> None:
    assert lp.main(["doctor", "--root", str(REPO_ROOT)]) == 0
    tdir = tw.init_topic(
        REPO_ROOT, "nyc-local-consumer", "cli-idx", "CLI index question", out_root=tmp_path
    )
    assert lp.main(["index", "--root", str(REPO_ROOT), str(tdir)]) == 0
