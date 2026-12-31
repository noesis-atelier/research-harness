---
name: landscape-convergence
description: Runs fail-closed full-landscape research convergence across isolated per-topic workspaces using MECE facet decomposition, G1-G10 stopping gates, mandatory rejected_log.json disqualification ledgers, ClaimWriter anchored reporting, and OPA convergence/isolation sign-off.
---

# Landscape Convergence Protocol

Use this skill for exhaustive, reproducible landscape surveys inside isolated per-topic workspaces (`topics/<slug>/` gitignored in the hub or `research-vault/topics/<domain>/<slug>/`). Keep Ecosystem 2 strictly non-trading (`ADR-0002`, `mac_broker_ports = 0`).

## 1. Initialize & Isolate the Topic Workspace

1. Always scaffold a dedicated topic folder (never mix corpora, indexes, or caches across topics):
   ```bash
   just init-topic <domain> <slug> "<question>"
   # Or strictly air-gapped (chmod 700, 0 git remotes):
   just init-airgapped-topic <domain> <slug> "<question>"
   ```
2. Render the topic's gitignored `.mcp.local.json` and verify OPA isolation before collecting evidence:
   ```bash
   just render-mcp <topic_dir>
   just verify-topic <topic_dir>   # must return "ok": true, "opa_allow": true
   ```
3. Confirm each topic owns a unique `xerj_prefix` (`rh-topic-<slug>` or `rv-topic-<slug>`), isolated `evidence/{warc,lancedb,duckdb}`, `.cache/cbm`, and zero inline secrets.

## 2. Decompose into MECE Facets (`brief.toml`)

- Cover the entire decision space with mutually exclusive, collectively exhaustive `[[facets]]`:
  - Mark core decision dimensions `priority = "required"` with explicit `freshness_ttl_hours` and `min_source_tier` (`0` = official/statutory, `1` = peer-reviewed/measured lab).
  - Mark secondary context `priority = "optional"`.
- Select the canonical `decision_lens` (`pareto_mcda_v1`, `eligibility_roi_v1`, `grade_reg_tree_v1`, `pit_falsification_v1`, or `custom_rubric_v1`) and `query_shape` (`comparative_pareto`, `set_exhaustive`, `regulatory_causal`, or `falsifiable_hypothesis`).
- Enforce `roles.same_family_waiver_permitted = false`, `roles.cold_start_required = true`, `roles.blind_skeptic = true`, and `budgets.max_fix_rounds <= 2`.

## 3. Maintain the Mandatory Disqualification Ledger (`landscape/rejected_log.json`)

Every ruled-out entity, candidate, platform, vendor, or source must be logged (`schema_version = "research.landscape-rejected-log.v1"`):
- Fields per entry: `candidate_id`, `name`, `category`, `rejection_class`, `primary_source_url`, `evidence_id`, `reason`, `verified_at_utc`.
- Never silently drop disqualified candidates — explicit rejection records prevent circular re-evaluation and prove landscape coverage.

## 4. Satisfy All 10 Measurable Convergence Gates (`G1`–`G10`)

- **`G1` MECE Coverage:** `100%` of required facets covered (`>= 85%` optional).
- **`G2` Exhaustion / Novelty Decay:** 2 consecutive rounds with marginal novelty `Delta_I_r <= 0.05`; Kendall's `tau >= 0.95` for `comparative_pareto`; Chao1 recall `>= 0.90` + SAFE zero-yield streak `>= 3` for `set_exhaustive`.
- **`G3` Triangulation:** `>= 2` independent `origin_root_id` sources per critical/high claim (or `>= 1` Tier-0 statutory primary); `0` Tier-3-only critical claims; `0` provenance cycles.
- **`G4` Disconfirmation Quota:** `>= 25%` of all queries are disconfirmation queries, with `>= 1` per required facet.
- **`G5` Faithfulness:** ClaimProbe/FACT citation precision `>= 0.95`, strict hallucination rate `<= 0.02`, necessary-fact recall `>= 0.90`, `0` unlinked report claims.
- **`G6` Contradictions:** `0` suppressed contradictions; unresolved critical conflicts force `CONVERGED_WITH_UNCERTAINTY` (never silent `CONVERGED`).
- **`G7` Freshness & PIT:** `0` TTL violations on load-bearing claims; enforce `pit_cutoff_utc` whenever `requires_pit = true` or `domain = "macro-public-filings"`.
- **`G8` Cross-Family Breaker:** `researcher_families` disjoint from `{verifier, skeptic, arbiter}`; `gemini-helium` barred from audit; `fix_rounds <= 2`.
- **`G9` Compliance & Isolation:** `zero_scraping_bypass = true`, `mac_broker_ports = 0` unconditionally, `stc_leak_count = 0`.
- **`G10` Budget Caps:** Hard ceilings on `max_rounds`, wall time, cost, and tool calls; halt gracefully to `PARTIALLY_CONVERGED` with explicit `[UNVERIFIED GAP]` markers when exhausted.

## 5. Compile & Seal Fail-Closed Sign-Off

1. Compile `convergence_report.md` strictly from verified `[C-xxxx|E-yyyy]` anchors in `claim_graph.json` and `contradictions.json`.
2. Index the isolated topic lakehouse and run full fail-closed verification:
   ```bash
   just index-topic <topic_dir>
   just audit-topic <topic_dir>   # checks isolation + rejected_log + OPA convergence_gate.rego
   ```
3. Only report one of the 5 canonical terminal states: `CONVERGED`, `CONVERGED_WITH_UNCERTAINTY`, `PARTIALLY_CONVERGED`, `BLOCKED`, or `ABSTAINED`.
