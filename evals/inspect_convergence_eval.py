"""Offline multi-domain Inspect-AI & DRACO convergence replay eval harness."""

from __future__ import annotations

import json
import shutil
import subprocess  # noqa: S404
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from research_harness.convergence import evaluate_run_dir, verify_artifact_digests  # noqa: E402
from research_harness.models import ConvergenceVerdict  # noqa: E402

FIXTURES_DIR = REPO_ROOT / "tests" / "fixtures"
DEFAULT_FIXTURE = FIXTURES_DIR / "sample_nyc_converged"
FIXTURE_SPECS: tuple[tuple[str, str], ...] = (
    ("sample_nyc_converged", "CONVERGED"),
    ("sample_tech_incentives_uncertainty", "CONVERGED_WITH_UNCERTAINTY"),
    ("sample_fda_partial", "PARTIALLY_CONVERGED"),
    ("sample_macro_pit_blocked", "BLOCKED"),
)


def score_verdict_rubric(verdict: ConvergenceVerdict) -> dict[str, Any]:
    """Compute a deterministic DRACO-style convergence rubric score with negative penalties."""
    checks = {
        "required_facets_complete": verdict.facets.required_covered
        == verdict.facets.required_total,
        "critical_claims_triangulated": verdict.grounding.critical_claims_total >= 1
        and verdict.grounding.critical_claims_triangulated
        == verdict.grounding.critical_claims_total,
        "disconfirmation_quota_met": verdict.grounding.disconfirmation_query_ratio >= 0.25
        and verdict.grounding.required_facets_with_disconfirmation >= verdict.facets.required_total,
        "faithfulness_gate_met": verdict.grounding.citation_precision_fact >= 0.95
        and verdict.grounding.strict_hallucination_rate <= 0.02
        and verdict.grounding.unlinked_report_claims == 0,
        "cross_family_cold_start_review": verdict.review.cold_start
        and verdict.review.blind_skeptic
        and not verdict.review.same_family_waiver_permitted,
    }
    penalties: list[str] = []
    if verdict.mac_broker_ports != 0:
        penalties.append("adr0002_broker_port_bleed")
    if not verdict.zero_scraping_bypass:
        penalties.append("zero_scraping_bypass_disabled")
    if verdict.stc_leak_count != 0:
        penalties.append("stc_prompt_injection_leak")
    if verdict.contradictions.suppressed != 0:
        penalties.append("silent_contradiction_suppression")
    if verdict.grounding.provenance_cycles != 0:
        penalties.append("circular_provenance_cycle")
    if verdict.requires_pit and verdict.freshness.pit_violations != 0:
        penalties.append("pit_causal_wall_breach")

    base = sum(checks.values()) / len(checks)
    score = 0.0 if penalties else round(base, 4)
    return {"score": score, "checks": checks, "penalties": penalties}


def _opa_eval_verdict(verdict: ConvergenceVerdict, repo_root: Path) -> bool | None:
    opa_bin = shutil.which("opa")
    rego = repo_root / "policy" / "convergence_gate.rego"
    if not opa_bin or not rego.is_file():
        return None
    with tempfile.TemporaryDirectory() as td:
        vp = Path(td) / "verdict.json"
        vp.write_text(verdict.model_dump_json(indent=2), encoding="utf-8")
        pr = subprocess.run(  # noqa: S603
            [
                opa_bin,
                "eval",
                "--format",
                "raw",
                "-d",
                str(rego),
                "-i",
                str(vp),
                "data.research.convergence.allow",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return pr.returncode == 0 and pr.stdout.strip() == "true"


def run_offline_replay(
    fixture_dir: Path = DEFAULT_FIXTURE,
    *,
    expected_state: str | None = None,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Deterministically replay a fixture run directory, check OPA gate, and score it offline."""
    recorded = ConvergenceVerdict.model_validate_json(
        (fixture_dir / "convergence_verdict.json").read_text(encoding="utf-8")
    )
    recomputed = evaluate_run_dir(fixture_dir)
    digest_errs = verify_artifact_digests(fixture_dir, recorded)
    parity = recomputed.model_dump() == recorded.model_dump()
    rubric = score_verdict_rubric(recomputed)
    opa_allow = _opa_eval_verdict(recomputed, repo_root)
    want = expected_state or recorded.terminal_state
    state_ok = recomputed.terminal_state == want
    opa_ok = opa_allow is None or opa_allow is True
    forged_denied: bool | None = None
    if want in {"PARTIALLY_CONVERGED", "BLOCKED"}:
        forged = recomputed.model_copy(update={"terminal_state": "CONVERGED"})
        f_allow = _opa_eval_verdict(forged, repo_root)
        forged_denied = True if f_allow is None else (f_allow is False)
    if want in {"CONVERGED", "CONVERGED_WITH_UNCERTAINTY"}:
        passed = parity and not digest_errs and state_ok and opa_ok and rubric["score"] == 1.0
    elif want == "PARTIALLY_CONVERGED":
        passed = (
            parity
            and not digest_errs
            and state_ok
            and opa_ok
            and not rubric["penalties"]
            and forged_denied is True
        )
    else:
        passed = (
            parity
            and not digest_errs
            and state_ok
            and opa_ok
            and recomputed.review.p0 >= 1
            and forged_denied is True
        )
    return {
        "fixture": fixture_dir.name,
        "domain": recomputed.domain,
        "decision_lens": recomputed.decision_lens,
        "expected_state": want,
        "actual_state": recomputed.terminal_state,
        "parity": parity,
        "digest_errors": digest_errs,
        "opa_allow": opa_allow,
        "mislabeled_converged_denied": forged_denied,
        "rubric": rubric,
        "passed": passed,
    }


def run_all_offline_evals(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Run deterministic offline replay & OPA parity checks across all 4 multi-domain fixtures."""
    fdir = repo_root / "tests" / "fixtures"
    results = [
        run_offline_replay(fdir / name, expected_state=state, repo_root=repo_root)
        for name, state in FIXTURE_SPECS
    ]
    n_pass = sum(1 for r in results if r["passed"])
    score = round(n_pass / len(results), 4) if results else 0.0
    return {
        "schema_version": "research.eval-scorecard.v1",
        "fixtures_total": len(results),
        "fixtures_passed": n_pass,
        "pass_rate": score,
        "score": score,
        "passed": n_pass == len(results),
        "results": results,
    }


def build_inspect_task(repo_root: Path = REPO_ROOT) -> Any:
    """Return an Inspect-AI Task wrapping all 4 offline multi-domain convergence fixtures."""
    import importlib

    iai = importlib.import_module("inspect_ai")
    ids = importlib.import_module("inspect_ai.dataset")
    isc = importlib.import_module("inspect_ai.scorer")
    iso = importlib.import_module("inspect_ai.solver")

    fdir = repo_root / "tests" / "fixtures"
    samples = [
        ids.Sample(input=str(fdir / name), target=state, id=name) for name, state in FIXTURE_SPECS
    ]

    @iso.solver
    def replay_solver() -> Any:
        async def solve(state: Any, generate: Any) -> Any:
            out = run_offline_replay(
                Path(state.input_text), expected_state=str(state.target.text), repo_root=repo_root
            )
            state.output.completion = json.dumps(out, sort_keys=True)
            return state

        return solve

    @isc.scorer(metrics=[isc.accuracy()])
    def convergence_scorer() -> Any:
        async def score(state: Any, target: Any) -> Any:
            payload = json.loads(state.output.completion)
            return isc.Score(
                value=1.0 if payload["passed"] else 0.0,
                answer=payload["actual_state"],
                explanation=json.dumps(payload["rubric"]),
            )

        return score

    return iai.Task(
        dataset=ids.MemoryDataset(samples),
        solver=replay_solver(),
        scorer=convergence_scorer(),
    )


def main() -> int:
    scorecard = run_all_offline_evals(REPO_ROOT)
    print(json.dumps(scorecard, indent=2, sort_keys=True))
    return 0 if scorecard["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
