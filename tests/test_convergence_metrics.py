"""Unit and Hypothesis property tests for G1-G10 convergence metrics and OPA fixture parity."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.configuration import set_hypothesis_home_dir

from research_harness import cli
from research_harness.convergence import (
    analyze_provenance_dag,
    check_cross_family_isolation,
    check_freshness_and_pit,
    compute_chao1_recall,
    compute_disconfirmation_metrics,
    compute_kendall_tau,
    compute_marginal_novelty,
    compute_mece_coverage,
    effective_independent_origins,
    evaluate_run_dir,
    verify_artifact_digests,
)
from research_harness.models import ConvergenceVerdict, EvidenceRecord

set_hypothesis_home_dir(Path(tempfile.gettempdir()) / "research-harness-hypothesis")
settings.register_profile("ci_clean", database=None)
settings.load_profile("ci_clean")

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "sample_nyc_converged"
SHA_ZERO = "0" * 64


def _rec(
    eid: str,
    origin: str,
    *,
    facet: str = "F1",
    qid: str = "Q-0001",
    polarity: str = "baseline",
    syndication_of: str | None = None,
    cites: list[str] | None = None,
    pub: str | None = "2026-12-29T12:00:00Z",
    ret: str = "2026-12-30T11:00:00Z",
) -> EvidenceRecord:
    return EvidenceRecord.model_validate(
        {
            "evidence_id": eid,
            "round": 1,
            "facet_id": facet,
            "query_id": qid,
            "query_polarity": polarity,
            "connector_id": "official_api",
            "compliance_mode": "official_api",
            "origin_root_id": origin,
            "syndication_of": syndication_of,
            "cites_primary_ids": cites or [],
            "source_tier": 0,
            "published_at_utc": pub,
            "retrieved_at_utc": ret,
            "content_sha256": SHA_ZERO,
            "http_status": 200,
            "stc_clean": True,
        }
    )


@given(st.integers(min_value=0, max_value=1000), st.integers(min_value=0, max_value=1000))
def test_prop_marginal_novelty_bounds(new_claims: int, total_claims: int) -> None:
    val = compute_marginal_novelty(new_claims, total_claims)
    assert 0.0 <= val <= 1.0
    if new_claims == 0:
        assert val == 0.0


@given(
    st.lists(st.text(min_size=1, max_size=6), min_size=2, max_size=10, unique=True).flatmap(
        lambda items: st.tuples(st.just(items), st.permutations(items))
    )
)
def test_prop_kendall_tau_bounds_and_extremes(pair: tuple[list[str], list[str]]) -> None:
    a, b = pair
    assert compute_kendall_tau(a, a) == 1.0
    assert compute_kendall_tau(a, list(reversed(a))) == -1.0
    tau = compute_kendall_tau(a, b)
    assert -1.0 <= tau <= 1.0


@given(
    st.dictionaries(
        st.text(min_size=1, max_size=6),
        st.integers(min_value=1, max_value=8),
        min_size=1,
        max_size=25,
    )
)
def test_prop_chao1_recall_bounds_and_singleton_behavior(counts: dict[str, int]) -> None:
    recall = compute_chao1_recall(counts)
    assert 0.0 < recall <= 1.0
    if all(v >= 2 for v in counts.values()):
        assert recall == 1.0


@given(st.integers(min_value=1, max_value=12))
def test_prop_syndication_chain_never_inflates_independent_origins(n_mirrors: int) -> None:
    records = [_rec("E-0001", "wire:reuters:story-42")]
    for idx in range(2, n_mirrors + 2):
        records.append(
            _rec(
                f"E-{idx:04d}",
                f"mirror:outlet-{idx}",
                syndication_of=f"E-{idx - 1:04d}",
            )
        )
    roots, cycles = analyze_provenance_dag(records)
    assert cycles == 0
    by_id = {r.evidence_id: r for r in records}
    origins = effective_independent_origins([r.evidence_id for r in records], by_id, roots)
    assert origins == {"wire:reuters:story-42"}
    assert len(origins) == 1


def test_provenance_dag_detects_circular_citations() -> None:
    records = [
        _rec("E-0001", "root:a", cites=["E-0002"]),
        _rec("E-0002", "root:b", cites=["E-0001"]),
    ]
    _, cycles = analyze_provenance_dag(records)
    assert cycles >= 1


def test_mece_disconfirmation_freshness_pit_and_cross_family_isolation() -> None:
    fac = compute_mece_coverage(
        [
            {"priority": "required", "covered": True},
            {"priority": "required", "covered": False},
            {"priority": "optional", "covered": True},
        ]
    )
    assert (fac.required_total, fac.required_covered, fac.optional_covered) == (2, 1, 1)

    recs = [
        _rec(
            "E-0001",
            "root:1",
            facet="F1",
            qid="Q-0001",
            polarity="baseline",
            pub="2026-12-20T00:00:00Z",
        ),
        _rec(
            "E-0002",
            "root:2",
            facet="F1",
            qid="Q-0002",
            polarity="disconfirm",
            pub="2026-12-30T14:00:00Z",
            ret="2026-12-30T15:00:00Z",
        ),
    ]
    ratio, req_dis = compute_disconfirmation_metrics(recs, {"F1"})
    assert ratio == 0.5
    assert req_dis == 1

    ttl_bad, pit_bad = check_freshness_and_pit(
        recs,
        {"F1": 48},
        "2026-12-30T12:00:00Z",
        requires_pit=True,
        pit_cutoff_utc="2026-12-30T12:00:00Z",
    )
    assert ttl_bad == 1
    assert pit_bad >= 2

    assert (
        check_cross_family_isolation(
            ["claude-opus-5-6"], "gpt-6.3-astra", "gemini-4-neon", "gpt-6.3-astra"
        )
        == []
    )
    assert check_cross_family_isolation(
        ["claude-opus-5-6"], "claude-sonnet-5-6", "gemini-4-neon", "gpt-6.3-astra"
    )
    assert check_cross_family_isolation(
        ["claude-opus-5-6"], "gpt-6.3-astra", "gemini-helium", "gpt-6.3-astra"
    )
    assert check_cross_family_isolation(
        ["claude-opus-5-6"],
        "gpt-6.3-astra",
        "gemini-4-neon",
        "gpt-6.3-astra",
        same_family_waiver_permitted=True,
    )


def test_sample_nyc_converged_fixture_digests_and_opa_eval(tmp_path: Path) -> None:
    recorded = ConvergenceVerdict.model_validate_json(
        (FIXTURE_DIR / "convergence_verdict.json").read_text(encoding="utf-8")
    )
    recomputed = evaluate_run_dir(FIXTURE_DIR)
    assert recomputed.model_dump() == recorded.model_dump()
    assert verify_artifact_digests(FIXTURE_DIR, recorded) == []
    assert (
        cli.main(
            [
                "--root",
                str(REPO_ROOT),
                "eval-verdict",
                str(FIXTURE_DIR / "convergence_verdict.json"),
            ]
        )
        == 0
    )

    tampered = tmp_path / "run"
    shutil.copytree(FIXTURE_DIR, tampered)
    (tampered / "convergence_report.md").write_text("# Tampered\n", encoding="utf-8")
    assert verify_artifact_digests(tampered, recorded) != []
