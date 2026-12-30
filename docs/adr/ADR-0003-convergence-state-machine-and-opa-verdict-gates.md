---
status: accepted
date: 2026-12-30
scope: convergence-fsm-and-opa-gates
---

# ADR-0003: DBOS-Checkpointed Convergence State Machine and Fail-Closed OPA Verdict Gates

## Context and Problem Statement

Recent 2025–2026 empirical studies identify four systematic failure modes in deep-research agents: premature stopping before required facets close (*Don't Stop Early*, ACL 2026; *DeepSearchQA*, 2026), 20–60% unsupported narrative citations (*DeepTRACE*, ICLR 2026; *ClaimProbe/ClaimWriter*, 2026), homogeneous-family sycophantic debate and circular syndication amplification (*Is Deep Research Reliable?*, 2026), and web-drift / search-time contamination in benchmarks (*BrowseComp-Plus*, ACL 2026; *Search-Time Contamination*, EMNLP 2026).

Prompt-only "be thorough and cite sources" instructions cannot prevent silent overclaiming, infinite repair loops, or same-family rubber-stamping.

## Considered Options

- **Option 1 (Chosen): Artifact-First DBOS-Checkpointed FSM + Quantitative Gates `G1`–`G10` + Fail-Closed OPA Rego v1 (`policy/convergence_gate.rego`)** — Materialize 6 SHA-256-chained artifacts per campaign, compute deterministic stopping metrics in `src/research_harness/convergence.py`, enforce cold-start opposite-family blind verification with a hard 2-round breaker, compile prose strictly from verified claims (`ClaimWriter`), and require `opa eval` (`default allow := false`) to sign one of 5 explicit terminal states.
- **Option 2: Free-Form Multi-Agent Chat Loop with LLM-Only Judge** — Rejected: non-deterministic, vulnerable to same-family sycophancy, lacks reproducible SHA-256 provenance, and risks unbounded token loops.

## Decision Outcome

Adopt the convergence architecture specified in [Convergence Protocol](../CONVERGENCE_PROTOCOL.md):

1. **DBOS-Checkpointed FSM (`pydantic-graph` + `dbos`):**
   - Executes `INIT -> DECOMPOSE -> COLLECT -> EXTRACT_CLAIM_GRAPH -> ADVERSARIAL_BREAK -> [REPAIR <= 2] -> DRAFT_CLAIMWRITER -> ADJUDICATE -> TERMINAL STATE`.
   - Durable checkpointing preserves search/LLM spend across restarts and rate-limit pauses while keeping `src/research_harness/` strictly `<= 900` total LOC (`<= 250`/module).
2. **Ten Quantitative Stopping Gates (`G1`–`G10`):**
   - `G1_MECE_COVERAGE` (`1.00` required facets, `>= 0.85` optional), `G2_NOVELTY_DECAY` (`Delta_I <= 0.05` over 2 consecutive rounds, Kendall `tau >= 0.95` for Pareto rankings, Chao1 `R_est >= 0.90` + SAFE `>= 3` empty gap queries for exhaustive sets), `G3_TRIANGULATION` (`>= 2` unique `origin_root_id` roots or `>= 1` Tier-0 statutory primary, `0` Tier-3-only critical claims, `0` DuckPGQ provenance cycles), `G4_DISCONFIRM_QUOTA` (`>= 25%` disconfirmation queries & `>= 1` per required facet), `G5_FAITHFULNESS` (FACT precision `>= 0.95`, strict hallucination `<= 0.02`, necessary-fact recall `>= 0.90`, `0` unlinked claims), `G6_CONTRADICTIONS` (`0` suppressed conflicts), `G7_FRESHNESS_PIT` (`0` TTL violations; PIT wall enforced whenever `domain == "macro-public-filings"` or `requires_pit == true`), `G8_CROSS_FAMILY_BREAKER`, `G9_COMPLIANCE_STC` (`zero_scraping_bypass == true`, unconditional `mac_broker_ports == 0`, `stc_leak_count == 0`), and `G10_BUDGET_CAP`.
3. **Cross-Family Isolation & Hard 2-Round Circuit Breaker:**
   - Enforces `researcher_families ∩ {verifier, skeptic, arbiter} == ∅`, `same_family_waiver_permitted == false`, `cold_start == true`, `blind_skeptic == true` (Red-Team Skeptic never sees Researcher chain-of-thought), bars `gemini-helium` and `embeddinggemma-2:740m` from audit/review roles, and halts hard after `fix_rounds == 2`.
4. **Three Fail-Closed OPA Rego v1 Policies (`opa 1.23.3`, `default allow := false`):**
   - `policy/convergence_gate.rego` enforces `G1`–`G9`, unconditional `mac_broker_ports == 0`, `requires_pit`, and the 5 uppercase terminal states (`CONVERGED`, `CONVERGED_WITH_UNCERTAINTY`, `PARTIALLY_CONVERGED`, `BLOCKED`, `ABSTAINED`).
   - `policy/harness_invariants.rego` enforces repo-level SPDX, LOC, ADR, Frontier Triad, host, and forbidden-port invariants.
   - `policy/review_receipt.rego` enforces PR opposite-family blind review receipts (`P0=0 & P1=0`, `max_fix_rounds=2`).
5. **Plane `R5` Offline Deterministic Replay:**
   - Pairs `inspect-ai` + `inspect-evals` + `pydantic-evals` + `promptfoo` + `mlflow` with `vcrpy`/`respx`/`warcio` and MIT `BrowseComp-Plus` (`network_mode: none`, STC host denylist, pinned judge prompt SHA-256).

## Consequences

- **Positive:** Prevents silent hallucination, circular citation laundering, infinite repair loops, and mislabeled confidence; every verdict is independently reproducible and machine-auditable via `opa eval`.
- **Trade-offs:** Campaigns with genuinely conflicting primary sources or exhausted budgets intentionally terminate in `CONVERGED_WITH_UNCERTAINTY`, `PARTIALLY_CONVERGED`, `BLOCKED`, or `ABSTAINED` rather than forcing a clean narrative summary.

## Primary-Source Evidence

- Grounded in ACL/ICLR/EMNLP 2025–2026 research benchmarks and stopping literature (`BrowseComp-Plus` MIT, `deep_research_bench` Apache-2.0, `LiveResearchBench` Apache-2.0, `DRACO` MIT, `DeepSearchQA` Apache-2.0, `Claimify`, `ClaimProbe`/`ClaimWriter`, `SAFE`/Chao1 stopping rules) and aligned with `seathatflowsinourveins/sota-harness` `REVIEW.md` and `opa 1.23.3`.
- Verified end-to-end by `opa test --fail-on-empty policy -v`, live `opa eval` against `tests/fixtures/sample_nyc_converged/convergence_verdict.json`, and Hypothesis property tests.
- Related decisions: [ADR-0001](ADR-0001-epistemic-convergence-hub-and-spoke-topology.md), [ADR-0004](ADR-0004-compliant-primary-source-connectors-and-adr0002-isolation.md).
