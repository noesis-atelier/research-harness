# Research Convergence Harness (`noesis-atelier/research-harness`)

`noesis-atelier/research-harness` is a manifest-driven, fail-closed **Epistemic Research Convergence Hub** built on `seathatflowsinourveins/sota-harness` (`L0`–`L10`) and governed by `noesis-atelier/.github` (`ADR-0002` Ecosystem 2 non-trading).

It turns open-ended, multi-source investigation into an auditable, deterministic convergence pipeline across **everyday local & consumer decisions**, **tech landscape & public incentives**, **FDA & biomedical regulatory reviews**, **read-only macro & public agency filings**, and **any future domain** dropped in declaratively via `packs/<pack-id>/topic-pack.toml`.

## Why This Harness Exists

Standard deep-research agents fail in four recurring ways: premature stopping with uneven coverage, unverified narrative claims with broken or circular citations, same-family sycophantic debate, and unreproducible web-drifting evaluations. This hub closes all four gaps without framework bloat:

1. **Lean Pure-Upstream Core:** `src/research_harness/` is capped at `<= 900` total production LOC (`<= 250` LOC/module), composing permissive-OSI SOTA planes (`R1`–`R5`) rather than wrapping banned agent frameworks.
2. **Artifact-First Convergence FSM:** Every campaign runs through a DBOS-checkpointed state machine emitting 6 SHA-256-chained artifacts validated fail-closed by `opa eval` (`policy/convergence_gate.rego`).
3. **Cross-Family Cold-Start Blind Audit:** Researcher, Citation-Verifier, Red-Team Skeptic, and Arbiter roles enforce `same_family_waiver_permitted = false`, bar `gemini-helium` from review/audit roles, and cap repair loops at a hard 2-round circuit breaker (`max_fix_rounds = 2`).
4. **Zero-Scraping & `ADR-0002` Isolation:** Every connector obeys RFC 9309 `robots.txt` (`protego`), archives raw responses in ISO 28500 `.warc.gz` (`warcio`), enforces `MAC_BROKER_PORTS=0` unconditionally across every domain, and keeps personal campaigns isolated inside the Tier-2 private companion vault (`noesis-atelier/research-vault`, `Actions=OFF`).

## Core Budgets & Invariants

| Invariant | Enforced Ceiling / Rule | Authoritative Gate |
| :--- | :--- | :--- |
| **Core Engine LOC** | `<= 900` total LOC, `<= 250` LOC/module (`src/research_harness/`) | `manifest.py`, `policy/harness_invariants.rego` |
| **AAIF Root Instructions** | `AGENTS.md <= 45` lines, `<= 1,600` chars, `0` HTML comments | `manifest.py`, `policy/harness_invariants.rego` |
| **Bounded ADRs** | `1..8` MADR 4.0 ADRs (`ADR-0001`..`ADR-0004` active) | `docs/adr/CATALOG.md`, `policy/harness_invariants.rego` |
| **Built-In Packs** | `5` packs, each `<= 200` LOC (`research-harness.topic-pack.v1`) | `packs.py`, `validate-pack --all` |
| **Trading Isolation (`ADR-0002`)** | `MAC_BROKER_PORTS=0` unconditionally; zero broker ports/SDKs | `policy/convergence_gate.rego`, `ast-grep` |
| **SPDX Firewall** | Permissive OSI only (`searxng` AGPL-3.0 excluded from core) | `upstream-map.toml`, `policy/harness_invariants.rego` |
| **Security Floor** | `lancedb>=0.42.1` (remediates `GHSA-x8v2-vj73-gfwm`) | `upstream-map.toml`, `manifest.py` |

## Documentation Guide

- **[Architecture](ARCHITECTURE.md):** Orthogonal 3-way positioning, disjoint `R1`–`R5` stack planes, Hub + Private Vault + Wave-2 Spoke topology, loopback `OFFSET=300` port map, and `ADR-0002` isolation.
- **[Convergence Protocol](CONVERGENCE_PROTOCOL.md):** DBOS-checkpointed FSM, stopping gates `G1`–`G10`, 5 explicit terminal states, 6 immutable SHA-256 artifacts, Frontier Triad blind review, and `R5` offline deterministic replay.
- **[Domain Packs](DOMAIN_PACKS.md):** The 5 built-in packs, 7 live 2026 upstream API transitions, `research-harness.topic-pack.v1` drop-in contract, and Split Criteria `C1`–`C5`.
- **[ADR Catalog](adr/CATALOG.md):** Bounded MADR 4.0 architectural decision records (`ADR-0001` through `ADR-0004`).
