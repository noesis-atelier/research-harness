---
name: adversarial-red-team
description: Runs the cold-start opposite-family blind red-team skeptic and 2-round breaker protocol for research campaigns, enforcing >=25% disconfirmation queries, steelmanned contradictions.json, source-independence checks, and Frontier Triad audit separation.
---

# Adversarial Red-Team & 2-Round Breaker Protocol

Use this skill during the `[ADVERSARIAL_BREAK]` stage of any research convergence campaign and during opposite-family review of pack/connector changes.

## 1. Hard Frontier Triad Isolation Rules (`G8`)

- **Approved families:** `anthropic` (`claude-opus-5-6`, `claude-sonnet-5-6`), `openai` (`gpt-6.3-astra`), `google` (`gemini-4-neon`, `gemini-4-carbon`, `gemini-4-hydrogen`).
- **Barred from audit:** `gemini-helium` and `embeddinggemma-2:740m`.
- **Mandatory separation:** `researcher_families` must have **empty intersection** with `verifier_family`, `skeptic_family`, and `arbiter_family`.
- **`same_family_waiver_permitted = false`**, **`cold_start = true`**, **`blind_skeptic = true`** — the skeptic inspects `brief.toml`, `evidence_ledger.jsonl`, `claim_graph.json`, and `rejected_log.json` **without** reading the researcher's chain-of-thought or draft narrative.

## 2. Disconfirmation & Attack Checklist (`>= 25%` Query Quota)

1. **Counter-evidence search:** Execute at least `1` disconfirmation query per required facet and keep overall `disconfirmation_query_ratio >= 0.25`.
2. **Echo-chamber & circularity audit:** Trace `syndication_of` and `cites_primary_ids` back to `origin_root_id`. Flag any claim relying on 2+ sites that echo a single press release, aggregator, or Tier-3 post.
3. **Failure modes & disqualifiers:** Hunt for recalls, enforcement actions, regulatory bans, expired subsidies/caps, discontinued hardware revisions, hidden fees, methodology changes, or retractions.
4. **Freshness, scope & PIT audit:** Flag expired `freshness_ttl_hours`, outdated SKU/API versions (e.g., dead upstream endpoints), or future leakage when `requires_pit = true`.
5. **Anchor & hallucination audit:** Spot-check exact character offsets / WARC SHA-256 digests; raise `P0` on any fabricated citation, unlinked critical claim, `mac_broker_ports != 0`, or scraping/CAPTCHA-bypass breach.

## 3. Severity Taxonomy & Steelmanned `contradictions.json`

- **`P0` (Hard Blocker):** Fabricated/phantom source, `ADR-0002` violation (`mac_broker_ports != 0`), scraping/CAPTCHA bypass, STC/PIT breach, same-family waiver, or inline secret. Forces `BLOCKED` if unresolved.
- **`P1` (Convergence Blocker):** Missing required facet, untriangulated critical claim, provenance cycle, suppressed contradiction, `< 25%` disconfirmation ratio, stale load-bearing claim, or unlinked report claim.
- **`P2` (Advisory):** Optional facet gap, formatting issue, or minor precision nuance.
- Log every genuine conflict in `contradictions.json` with **steelmanned positions for both sides**, primary evidence IDs, `severity`, `status` (`OPEN` / `RESOLVED` / `UNRESOLVED_GENUINE_DISAGREEMENT`), and `suppressed: false`.

## 4. Hard 2-Round Circuit Breaker

- `fix_rounds` is capped at **`2`**.
- **Round 0 -> Round 1/2:** If `P0 > 0` or `P1 > 0`, route targeted repair back to `facet-researcher` (collect/extract/ground missing evidence or retract weak claims).
- **Breaker tripped (`fix_rounds == 2` and unresolved):** Stop looping immediately and escalate to `convergence-arbiter`:
  - `P0 > 0` -> `BLOCKED`
  - Unresolved genuine critical contradiction (with `P0 == 0` and all other gates met) -> `CONVERGED_WITH_UNCERTAINTY`
  - Incomplete required facets / budget cap hit -> `PARTIALLY_CONVERGED` (with explicit `[UNVERIFIED GAP]` markers)
  - Insufficient credible primary evidence -> `ABSTAINED`.
