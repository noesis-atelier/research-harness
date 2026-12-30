---
status: accepted
date: 2026-12-30
scope: topology-and-planes
---

# ADR-0001: Epistemic Convergence Hub, Private Vault, and Split-Ready Spoke Topology

## Context and Problem Statement

`seathatflowsinourveins/sota-harness` (`L0`–`L10`, `0` prod LOC, `10/10` exact ADRs) owns domain-neutral workstation and CI infrastructure, while `noesis-atelier/compounding-research` (`P1`–`P7`, `1,200/1,200` LOC saturated, `11/12` ADRs) owns executable objective-function evolution. Neither repository can absorb multi-source epistemic investigation (federated compliant discovery, PDF/table layout parsing, character-offset grounding, span hallucination localization, citation-graph cycle detection, and multi-domain primary API packs) without breaching LOC/ADR caps or mixing private personal campaigns into public CI.

We need a dedicated, lean repository topology under `noesis-atelier` that avoids duplicating `L0`–`L10` or `P1`–`P7`, eliminates private GitHub Actions minute burn, and scales cleanly to arbitrary research domains.

## Considered Options

- **Option 1 (Chosen): Wave-1 Lean Hub + Tier-2 Private Vault + Split-Ready Wave-2 Spokes** — Create `noesis-atelier/research-harness` (Tier-1 `PUBLIC`, `<= 900` prod LOC, `<= 250`/module, `1..8` ADRs, `OFFSET=300`) housing all 5 built-in declarative packs, paired with `noesis-atelier/research-vault` (Tier-2 `PRIVATE`, GitHub Actions disabled -> `0` private CI burn), while pre-declaring Wave-2 public spoke promotion targets (`research-pack-biomed`, `research-pack-macro-filings`) gated by objective Split Criteria `C1`–`C5`.
- **Option 2: Expand `compounding-research` or `sota-harness`** — Rejected: breaches `sota-harness`'s `0` prod LOC / `10/10` ADR contract and `compounding-research`'s `1,200` LOC cap, and conflates executable optimization with general epistemic research.
- **Option 3: Upfront 4-Repo or Per-Domain Monorepo Sprawl** — Rejected: creates premature multi-repo sync tax before fixture size (`> 5 MB`) or API churn justifies splitting, whereas a single public monorepo cannot safely house personal shortlists, watchlists, or private tax/incentive campaigns.

## Decision Outcome

Adopt the **Hub + Private Vault + Split-Ready Spoke** topology documented in [Architecture](../ARCHITECTURE.md):

1. **Wave-1 Core Hub (`noesis-atelier/research-harness`, Tier-1 `PUBLIC`, `Tier-Advanced`):**
   - Consumes `seathatflowsinourveins/sota-harness@ba5e7e9cfc0f1d0eba76bb9c295fdeec2a5534e9` (`L0`–`L10`) and `noesis-atelier/.github@bdc10fc4a8dd3709dfd0ada380cb64e7b2ca760e` read-only via upstream pins.
   - Adds strictly disjoint planes **`R1`–`R5`** (`pydantic-ai-harness`/`pydantic-graph`, compliant search/fetch/WARC/Docling, `langextract`/`lettucedetect`/`ModernBERT-NLI`/`prov`, `lancedb>=0.42.1`/`duckpgq`, `inspect-evals`/`BrowseComp-Plus`/`vcrpy`/`respx`).
   - Enforces `src/research_harness/ <= 900` total LOC (`<= 250` LOC/module), `AGENTS.md <= 45` lines / `<= 1,600` chars (`0` HTML comments), `1..8` MADR 4.0 ADRs, and non-colliding loopback `OFFSET=300` ports (`127.0.0.1`: Zensical `:8310`, MLflow `:5350`, Inspect `:7875`, Marimo `:3018`, shared `xerj :9200 --prefix research-harness`).
   - Houses all 5 built-in declarative packs (`general-universal`, `nyc-local-consumer`, `tech-incentives`, `fda-biomed`, `macro-public-filings`) plus `packs/_template/`.
2. **Wave-1 Private Companion Vault (`noesis-atelier/research-vault`, Tier-2 `PRIVATE`, `Tier-Standard`):**
   - Disables GitHub Actions immediately (`0` private CI burn; zero `.github/workflows/*.yml` files) and relies on local `prek` + `gitleaks` + `just check`.
   - Attached locally via `.gitignore`'d `.research-vault.local.toml` — never read or fetched by public CI.
3. **Wave-2 Split-Ready Promotion Targets (Criteria `C1`–`C5`):**
   - `noesis-atelier/research-pack-biomed` (`fda-biomed`, Criteria `C2` + `C3`) and `noesis-atelier/research-pack-macro-filings` (`macro-public-filings`, Criteria `C3` + `C4`) remain cleanly declared in `RESEARCH_ECOSYSTEM_MANIFEST.toml` under `[spokes.promotion_targets.*]` until triggered.

## Consequences

- **Positive:** Zero overlap with `sota-harness` or `compounding-research`; free unlimited public GitHub Actions CI on the Core Hub; `$0` private Actions burn on `research-vault`; zero port collisions across local services; zero core code edits required to add new domains or promote Wave-2 spokes.
- **Trade-offs:** Personal campaigns require local `prek` discipline in `research-vault` since remote Actions are disabled; promoting a Wave-2 spoke later requires pinning its 40-char `commit_sha` and `pack_manifest_sha256` in `RESEARCH_ECOSYSTEM_MANIFEST.toml` and re-sealing via `just seal`.

## Primary-Source Evidence

- Verified `2026-12-30` UTC against live `noesis-atelier` org repository inventory (`0 / 17` name collisions with existing repos), `seathatflowsinourveins/sota-harness@ba5e7e9cfc0f1d0eba76bb9c295fdeec2a5534e9`, `noesis-atelier/.github@bdc10fc4a8dd3709dfd0ada380cb64e7b2ca760e`, and `noesis-atelier/compounding-research@7088ef4af866e774fc4a6fe7adc717acb7aade86`.
- Companion decisions: [ADR-0002](ADR-0002-deterministic-manifest-and-spdx-osi-firewall.md), [ADR-0003](ADR-0003-convergence-state-machine-and-opa-verdict-gates.md), [ADR-0004](ADR-0004-compliant-primary-source-connectors-and-adr0002-isolation.md).
