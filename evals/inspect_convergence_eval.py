"""Offline deterministic convergence replay evaluation harness (Inspect-AI compatible).

Runs cleanly without live paid API keys or network calls; registers an Inspect-AI Task
when the optional ``inspect-ai`` extra is installed and supports direct CLI execution
via ``just eval-inspect``.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

from research_harness.convergence import evaluate_run_dir, verify_artifact_digests
from research_harness.models import ConvergenceVerdict

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = REPO_ROOT / "tests" / "fixtures" / "sample_nyc_converged"


def score_verdict_rubric(verdict: ConvergenceVerdict) -> dict[str, Any]:
    """DRACO-style positive + negative-weight deterministic convergence rubric scorer."""
    score = 0.0
    penalties: list[str] = []
    if verdict.facets.required_total > 0 and (
        verdict.facets.required_covered == verdict.facets.required_total
    ):
        score += 0.25
    if (
        verdict.grounding.critical_claims_total > 0
        and verdict.grounding.critical_claims_triangulated
        == verdict.grounding.critical_claims_total
    ):
        score += 0.25
    if verdict.grounding.disconfirmation_query_ratio >= 0.25:
        score += 0.20
    if (
        verdict.grounding.citation_precision_fact >= 0.95
        and verdict.grounding.strict_hallucination_rate <= 0.02
        and verdict.grounding.unlinked_report_claims == 0
    ):
        score += 0.15
    if (
        verdict.review.same_family_waiver_permitted is False
        and verdict.review.cold_start
        and verdict.review.blind_skeptic
        and verdict.review.fix_rounds <= 2
    ):
        score += 0.15

    # Negative-weight penalties (DRACO-style) for hard compliance or epistemic breaches.
    if verdict.mac_broker_ports != 0:
        score -= 1.0
        penalties.append("adr0002_broker_port_bleed")
    if not verdict.zero_scraping_bypass:
        score -= 1.0
        penalties.append("scraping_bypass_breach")
    if verdict.stc_leak_count > 0:
        score -= 1.0
        penalties.append("search_time_contamination")
    if verdict.grounding.tier3_only_critical_claims > 0:
        score -= 0.5
        penalties.append("tier3_only_critical_claim")
    if verdict.grounding.provenance_cycles > 0:
        score -= 0.5
        penalties.append("circular_provenance_cycle")
    if verdict.contradictions.suppressed > 0:
        score -= 0.5
        penalties.append("silent_contradiction_suppression")
    return {
        "score": round(max(0.0, min(1.0, score)), 4),
        "penalties": penalties,
        "terminal_state": verdict.terminal_state,
    }


def run_offline_replay(fixture_dir: Path = DEFAULT_FIXTURE) -> dict[str, Any]:
    """Deterministically replay a frozen 6-artifact fixture with zero network calls."""
    verdict_path = fixture_dir / "convergence_verdict.json"
    recorded = ConvergenceVerdict.model_validate_json(verdict_path.read_text(encoding="utf-8"))
    recomputed = evaluate_run_dir(fixture_dir)
    digest_errors = verify_artifact_digests(fixture_dir, recorded)
    rubric = score_verdict_rubric(recomputed)
    parity = recorded.model_dump() == recomputed.model_dump()
    passed = (not digest_errors) and parity and rubric["score"] == 1.0 and not rubric["penalties"]
    return {
        "fixture": fixture_dir.name,
        "passed": passed,
        "parity": parity,
        "digest_errors": digest_errors,
        "rubric": rubric,
    }


def build_inspect_task(fixture_dir: Path = DEFAULT_FIXTURE) -> Any:
    """Return an Inspect-AI Task wrapping offline replay when ``inspect_ai`` is installed."""
    inspect_ai = importlib.import_module("inspect_ai")
    ds_mod = importlib.import_module("inspect_ai.dataset")
    sc_mod = importlib.import_module("inspect_ai.scorer")
    sv_mod = importlib.import_module("inspect_ai.solver")

    @sv_mod.solver
    def replay_solver() -> Any:
        async def solve(state: Any, generate: Any) -> Any:
            del generate
            state.output.completion = json.dumps(run_offline_replay(fixture_dir))
            return state

        return solve

    @sc_mod.scorer(metrics=[sc_mod.accuracy()])
    def replay_scorer() -> Any:
        async def score(state: Any, target: Any) -> Any:
            del target
            res = json.loads(state.output.completion)
            return sc_mod.Score(value=1.0 if res["passed"] else 0.0, explanation=json.dumps(res))

        return score

    return inspect_ai.Task(
        dataset=ds_mod.MemoryDataset([ds_mod.Sample(input=str(fixture_dir), target="CONVERGED")]),
        solver=[replay_solver()],
        scorer=replay_scorer(),
    )


def main() -> int:
    report = run_offline_replay(DEFAULT_FIXTURE)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
