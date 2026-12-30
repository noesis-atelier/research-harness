# Epistemic Convergence Protocol

`noesis-atelier/research-harness` treats narrative prose as a compiled output, never as the source of truth. Every campaign executes an artifact-first, DBOS-checkpointed finite state machine (FSM) governed by 10 quantitative stopping gates (`G1`–`G10`), opposite-family cold-start blind auditing, a hard 2-round repair circuit breaker, and fail-closed OPA Rego v1 adjudication (`policy/convergence_gate.rego`). See [ADR-0003](adr/ADR-0003-convergence-state-machine-and-opa-verdict-gates.md).

## 1. DBOS-Checkpointed Convergence FSM

```mermaid
flowchart TD
  INIT["INIT\nValidate brief.toml + topic-pack.toml SHA-256\nCompliance & ADR-0002 preflight"] --> DECOMPOSE
  DECOMPOSE["DECOMPOSE\nMECE Facet DAG (required vs optional)\n>=25% disconfirmation query plan"] --> COLLECT
  COLLECT["COLLECT (Round r = 1..max_rounds)\nCompliant R2a/R2b/Pack connectors -> protego -> warcio\nAppend evidence_ledger.jsonl; collapse origin_root_id"] --> EXTRACT
  EXTRACT["EXTRACT_CLAIM_GRAPH\nClaimify 4-stage + LangExtract offsets + Docling bbox + PROV-DM\nLettuceDetect + ModernBERT-NLI + TTL/PIT/STC checks\nCompute C_MECE, Delta_I_r, Kendall tau, Chao1 R_est"] --> GAP{"Gap Check\n(C_MECE < 1.0 OR Delta_I_r > 0.05\nOR disconfirm < 0.25)\nAND budget remaining?"}
  GAP -->|Yes| COLLECT
  GAP -->|No| ADV
  ADV["ADVERSARIAL_BREAK\nCold-start Opposite-Family Audit\nCitation-Verifier (FACT + DuckPGQ cycles)\nBlind Red-Team Skeptic (no CoT -> contradictions.json)"] --> BREAKER{"Breaker Check"}
  BREAKER -->|"P0 == 0 AND P1 == 0"| DRAFT
  BREAKER -->|"(P0 > 0 OR P1 > 0) AND fix_rounds < 2"| REPAIR["REPAIR\nfix_rounds += 1"]
  REPAIR --> COLLECT
  BREAKER -->|"(P0 > 0 OR P1 > 0) AND fix_rounds == 2\n(HARD 2-ROUND BREAKER TRIPPED)"| ADJ
  DRAFT["DRAFT_CLAIMWRITER\nCompile convergence_report.md STRICTLY from\nclaim_graph.json + contradictions.json\nVerify 0 unlinked claims"] --> ADJ
  ADJ["ADJUDICATE\nArbiter seals SHA-256 digest chain -> convergence_verdict.json\nFail-closed opa eval policy/convergence_gate.rego"] --> TERM
  TERM["TERMINAL STATE\nCONVERGED | CONVERGED_WITH_UNCERTAINTY\nPARTIALLY_CONVERGED | BLOCKED | ABSTAINED"]
```

## 2. Ten Measurable Stopping & Verification Gates (`G1`–`G10`)

Default thresholds below may be tightened (never weakened below hard policy floors) by an active `topic-pack.toml`:

| Gate ID | Metric / Formula | Default Pass Threshold | Fail-Closed Consequence |
| :--- | :--- | :--- | :--- |
| **`G1_MECE_COVERAGE`** | `required_covered / required_total`; `optional_covered / optional_total` | `1.00` required; `>= 0.85` optional | Loop to `COLLECT` or cap at `PARTIALLY_CONVERGED` |
| **`G2_NOVELTY_DECAY`** | Marginal novelty `Delta_I_r = \|U_new_r\| / max(1, \|U_total_r\|)`; Kendall `tau`; Chao1 `R_est = N_obs / (N_obs + f1^2 / (2 * max(1, f2)))` | `Delta_I <= 0.05` for `>= 2` consecutive rounds; Kendall `tau >= 0.95` (`comparative_pareto`); Chao1 `R_est >= 0.90` + SAFE `>= 3` zero-yield queries (`set_exhaustive`) | Continue targeted `COLLECT` until saturated or `G10` ceiling |
| **`G3_TRIANGULATION`** | Distinct provenance roots (`origin_root_id`) per `critical`/`high` claim; DuckPGQ cycle check | `>= 2` independent `origin_root_id` (or `>= 1` Tier-0 official/statutory primary); `0` Tier-3-only critical claims; `0` provenance cycles | `P1` repair, downgrade, or retraction |
| **`G4_DISCONFIRM_QUOTA`** | `disconfirm_queries / total_queries` & per-required-facet coverage | `>= 0.25` overall AND `>= 1` disconfirmation query per required facet | Block sign-off; execute disconfirmation pass |
| **`G5_FAITHFULNESS`** | ClaimProbe / FACT precision, strict hallucination rate, necessary-fact recall, unlinked claims | `citation_precision_fact >= 0.95`, `strict_hallucination_rate <= 0.02`, `necessary_fact_recall >= 0.90`, `unlinked_report_claims == 0` | `P0` on fabricated citation; `P1` on drift -> ClaimWriter repair |
| **`G6_CONTRADICTIONS`** | Contradiction accounting (`suppressed == 0`) | `suppressed == 0`; `CONVERGED` requires `unresolved_critical == 0` (else `CONVERGED_WITH_UNCERTAINTY` with steelmanned `contradictions.json`) | `P1` on silent suppression; OPA denies mislabeled state |
| **`G7_FRESHNESS_PIT`** | `freshness_ttl_hours` compliance & Point-in-Time (PIT) causal wall | `ttl_violations == 0`; when `domain == "macro-public-filings"` or `requires_pit == true`: `pit_enforced == true` & `pit_violations == 0` | `P0` on PIT breach (`BLOCKED`); `P1` on stale TTL |
| **`G8_CROSS_FAMILY_BREAKER`** | Cross-family Frontier Triad isolation & 2-round breaker | `researcher_families ∩ {verifier, skeptic, arbiter} == ∅`; `same_family_waiver_permitted == false`; `cold_start == true`; `blind_skeptic == true`; `gemini-helium` barred; `fix_rounds <= 2`; `p0 == 0 && p1 == 0` | Hard OPA `deny`; escalate after Fix Round 2 |
| **`G9_COMPLIANCE_STC`** | Zero scraping, unconditional `ADR-0002`, and Search-Time Contamination (STC) | `zero_scraping_bypass == true`; **`mac_broker_ports == 0` unconditionally across ALL non-`BLOCKED` verdicts**; `stc_leak_count == 0` | Immediate `BLOCKED` (`P0`) |
| **`G10_BUDGET_CAP`** | Hard resource ceilings (`rounds`, `wall_s`, `cost_usd`, `tool_calls`) | `rounds <= max_rounds`, `wall_s <= max_wall_s`, `cost_usd <= max_cost_usd`, `tool_calls <= max_tool_calls` | Graceful halt -> `PARTIALLY_CONVERGED` with `[UNVERIFIED GAP]` |

## 3. Five Explicit Terminal States

Every run terminates in exactly one uppercase enum in `convergence_verdict.json` (`policy/convergence_gate.rego` rejects any mislabeled state):

1. **`CONVERGED`:** `G1`–`G9` all pass, `p0 == 0`, `p1 == 0`, `contradictions.suppressed == 0`, and `contradictions.unresolved_critical == 0`. Output is decision-ready.
2. **`CONVERGED_WITH_UNCERTAINTY`:** `G1`–`G5` and `G7`–`G9` pass (`p0 == 0`, `p1 == 0`), search space is exhausted, and `>= 1` genuine irreconcilable conflict remains across primary sources (steelmanned in `contradictions.json` with a decision sensitivity matrix).
3. **`PARTIALLY_CONVERGED`:** `G10` budget ceiling or `fix_rounds == 2` tripped before `G1`/`G2`/`G3` closed, while `G9` passed and `p0 == 0`. Uncovered facets are quarantined as `[UNVERIFIED GAP]` with exact next queries needed.
4. **`BLOCKED`:** Hard compliance or prerequisite failure (`MAC_BROKER_PORTS != 0`, PIT lookahead violation, scraping/bypass attempt, STC leak, missing mandatory primary source, or unresolved `P0` after 2 fix rounds). Emits zero recommendation.
5. **`ABSTAINED`:** Evidence collapses under audit (no verifiable primary sources exist, all URLs collapse into circular syndication below triangulation floor, or source poisoning invalidates retrieval).

## 4. Six Immutable SHA-256-Chained Run Artifacts

Every campaign writes a self-contained directory (`runs/<run_id>/` locally, or `campaigns/<domain>/<slug>/` in private `research-vault`) containing six contract files:

1. `brief.toml` — Question, `domain` / `topic_pack_id`, `query_shape`, `decision_lens`, `as_of_utc`, `requires_pit`, `pit_cutoff_utc`, role families, thresholds, budgets, and MECE `[[facets]]`.
2. `evidence_ledger.jsonl` — Append-only rows recording `evidence_id` (`E-xxxx`), `query_polarity` (`baseline | confirm | disconfirm`), `connector_id`, `compliance_mode`, `origin_root_id`, `source_tier` (`0..3`), `content_sha256`, `quote_span`, `locator`, `stc_clean`, and `poisoning_flags`.
3. `claim_graph.json` — Atomic Claimify nodes (`C-xxxx`), `independent_origin_ids`, `entailment_verdict`, `freshness_valid`, `pit_valid`, and typed `decision_payload` matching `decision_lens`.
4. `contradictions.json` — Blind Red-Team Skeptic conflict ledger (`X-xxxx`) with steelmanned opposing positions, disconfirmation query IDs, status, and sensitivity impact (`suppressed: false`).
5. `convergence_report.md` — Compiled strictly by ClaimWriter from `claim_graph.json` + `contradictions.json` using `[C-xxxx|E-yyyy]` anchors with `0` unlinked factual claims.
6. `convergence_verdict.json` (`schema_version = "research.convergence-verdict.v1"`) — Summary metrics across `facets`, `stopping`, `grounding`, `contradictions`, `freshness`, `review`, `terminal_state`, and `artifact_sha256` digests of all 5 sibling files, evaluated directly by `opa eval --data policy/convergence_gate.rego`.

## 5. Cross-Family Frontier Triad & Hard 2-Round Breaker

To eliminate homogeneous-family sycophancy and circular confirmation, every campaign separates four roles across the Frontier Triad (`anthropic`: `claude-opus-5-6` / `claude-sonnet-5-6`; `openai`: `gpt-6.3-astra`; `google`: `gemini-4-neon` / `gemini-4-carbon` / `gemini-4-hydrogen`):

- **Researcher** (`.claude/agents/facet-researcher.md`): Executes MECE decomposition, compliant retrieval, and ClaimWriter compilation.
- **Citation-Verifier** (opposite family, cold start): Verifies quote spans, numeric units, TTL/PIT bounds, entailment, and DuckPGQ provenance-root independence (`origin_root_id` collapse prevents 8 syndicated rewrites of 1 press release from counting as 8 sources).
- **Red-Team Skeptic** (`.claude/agents/adversarial-skeptic.md`, opposite family, cold start, blind to Researcher CoT): Executes independent disconfirmation searches, steelmans rival hypotheses, flags poisoning/SEO spam, and writes `contradictions.json` + `P0`/`P1`/`P2` findings.
- **Arbiter** (`.claude/agents/convergence-arbiter.md`, non-Researcher family + deterministic OPA): Enforces `same_family_waiver_permitted = false`, bars `gemini-helium` and `embeddinggemma-2:740m` from audit roles, stops loops hard at `fix_rounds == 2`, seals artifact SHA-256 digests, and runs `opa eval`.

## 6. Plane `R5` Offline Deterministic Replay & Anti-Contamination

- **Frozen Corpus & Cassette Replay:** Offline evaluations pair `inspect-ai` + `inspect-evals` + `pydantic-evals` with `vcrpy`/`respx` HTTP cassettes, `warcio` `.warc.gz` snapshots, and `BrowseComp-Plus` (`MIT`, 100K fixed documents) inside DuckDB/`lancedb` under `network_mode: none`.
- **Search-Time Contamination (STC) Firewall:** Offline replay blocks benchmark hosts (`huggingface.co/datasets/*`, benchmark GitHub repos, `lastexam.ai`) and asserts `stc_leak_count == 0`.
- **Judge Pinning:** Every MLflow eval run pins `judge_model_slug`, `judge_family`, `judge_prompt_sha256`, and `corpus_sha256` so upstream model retirements never silently invalidate trend comparisons.
- **Negative-Weight & Adversarial Promptfoo Checks:** `evals/promptfooconfig.yaml` and `evals/inspect_convergence_eval.py` enforce abstention on insufficient evidence, indirect prompt-injection resilience, and DRACO-style negative penalties for overclaiming.

Back to [Architecture](ARCHITECTURE.md) | Next: [Domain Packs](DOMAIN_PACKS.md).
