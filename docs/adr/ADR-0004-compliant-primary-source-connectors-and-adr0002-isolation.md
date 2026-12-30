---
status: accepted
date: 2026-12-30
scope: connectors-packs-and-adr0002-isolation
---

# ADR-0004: Compliant Primary-Source Connectors, Universal Topic Packs, and Unconditional `ADR-0002` Isolation

## Context and Problem Statement

Real-world multi-domain investigation spans NYC municipal open data, consumer product safety/repairability, federal/state R&D incentives, FDA/clinical regulatory filings, and public macroeconomic/SEC filings. Three operational risks arise if connectors are ad-hoc:

1. **Compliance & Reliability Drift:** Scraping consumer sites or bypassing CAPTCHAs violates legal/ethical boundaries and breaks unpredictably; 2026 upstream shutdowns (`search.patentsview.org`, `developer.nrel.gov`, degraded `api.www.sbir.gov` JSON) and key cutovers (OpenAlex Feb 13, 2026; iFixit Jan 1, 2027) silently break stale connectors.
2. **Ecosystem 2 Non-Trading Boundary Erosion (`noesis-atelier/.github` `ADR-0002`):** Macro and SEC filings research must remain strictly read-only and structurally isolated from active trading practice, brokerage ports, and live execution.
3. **Core Bloat & Dependency Collisions:** Adding domain-specific Python code into `src/research_harness/` violates the `<= 900` LOC hub cap, and co-installing `mcp<2` servers (`edgartools[ai]`, `smaniches/semantic-scholar-mcp`) collides with core `mcp==2.4.1`.

## Considered Options

- **Option 1 (Chosen): Declarative `research-harness.topic-pack.v1` + Isolated `connectors/` Adapter + Unconditional `MAC_BROKER_PORTS=0`** — Keep all 5 built-in packs and any future $N$th domain as declarative TOML (`<= 200` LOC each), isolate HTTP adapters inside `connectors/` or disjoint read-only MCPs (`isolated_uvx = true` for `mcp<2`), enforce `protego` + `warcio` compliance, scope the 5th pack strictly to read-only `macro-public-filings`, and assert `mac_broker_ports == 0` unconditionally across every domain.
- **Option 2: Domain-Specific Core Modules + Shared Trading/Broker Bridge** — Rejected: breaks core LOC caps, violates `ast-grep` Zero Self-Invention (`ZSI`) boundaries, and introduces unacceptable trading-practice blast radius inside `noesis-atelier/research-harness`.

## Decision Outcome

1. **Declarative Zero-Code Extensibility (`research-harness.topic-pack.v1`):**
   - Five canonical built-in packs ship in `packs/`: `general-universal`, `nyc-local-consumer`, `tech-incentives`, `fda-biomed`, and `macro-public-filings`, plus `packs/_template/topic-pack.toml` for adding any future domain with `0` edits to `src/research_harness/`.
   - Every pack is validated by `src/research_harness/packs.py` (`validate-pack --all`) for `allow_html_scraping == false`, `allow_captcha_bypass == false`, `honor_robots_txt == true`, `max_broker_ports == 0`, permissive OSI SPDX licenses, disjoint `owns_sources` across MCP servers (1 MCP per upstream source), and `$ENV_VAR`-only secret indirection.
2. **Isolated Compliant Adapter Layer & `mcp<2` Process Isolation:**
   - Direct HTTP/REST/SODA/SDMX adapters execute strictly inside `connectors/` (e.g., `connectors/compliant_http.py`) or isolated read-only MCP servers — never inside `src/research_harness/` (`ast-grep` rule `no-raw-http-in-core`).
   - Every HTTP fetch passes RFC 9309 `robots.txt` verification (`protego`), forbidden host/port checks, rate-limit metadata enforcement, and SHA-256 / ISO 28500 `.warc.gz` archival (`warcio`), tagging all external payloads as untrusted data (`prompt_injection_untrusted_text = true`).
   - Servers pinning `mcp<2` (`edgartools[ai]`, `smaniches/semantic-scholar-mcp`) MUST declare `isolated_uvx = true`; native non-Python binaries (`genomoncology/biomcp` in Rust) run natively without venv conflicts.
3. **Unconditional `ADR-0002` Non-Trading Isolation & `macro-public-filings` Scope:**
   - `policy/convergence_gate.rego` and `policy/harness_invariants.rego` enforce `mac_broker_ports == 0` **unconditionally across every domain** (never guarded by a single domain name, preventing `domain="custom"` bypass).
   - Active trading practice, brokerage ports (`4001`, `4002`, `7496`, `7497`, `8796`, `8798`, `9223`), broker SDKs (`ib_async`, `ccxt`, Alpaca, `yfinance`, `backtrader`, `vectorbt`, `ta-lib`), and execution workflows live strictly outside `noesis-atelier/research-harness`.
   - `macro-public-filings` is strictly read-only public economic & SEC/agency filings analysis with mandatory Point-in-Time (PIT) discipline (`requires_pit = true`, SEC `acceptanceDateTime`, ALFRED `realtime_end`, CFTC Friday 15:30 ET release timestamp, FINRA `T+1` publication).
4. **2026 Verified Upstream Endpoints Baked In:**
   - Routes patents to USPTO ODP API v1 (`api.uspto.gov/api/v1/`), DOE/NLR to `developer.nlr.gov`, SBIR to Bulk CSV + live NSF/NIH/Grants.gov/USAspending APIs (incorporating P.L. 119-83), IRA checks to live GovInfo/FedReg/IRS IRB (P.L. 119-21 & Notice 2026-15), OpenAlex via `$OPENALEX_API_KEY`, iFixit v2.0 via `$IFIXIT_API_KEY` (CC BY-NC-SA non-bulk `<= 30m` cache), and openFDA Orange Book/Shortages/CRLs directly (restricting RxNav to RxCUI normalization).

## Consequences

- **Positive:** Legal, ethical, reproducible primary-source retrieval across all 5 built-in domains and any future custom domain; airtight non-trading isolation; zero stealth/impersonation dependencies; zero dependency conflicts with `mcp==2.4.1`.
- **Trade-offs:** Several official agencies require free user-supplied API keys via environment variables (`USPTO`, `SAM.gov`, `OPENALEX_API_KEY`, `IFIXIT_API_KEY`, `FRED_API_KEY`, `BEA`, `BLS`, `FINRA`) and conservative serial pacing (e.g., USPTO ODP 1 in-flight/key, arXiv 1 req/3s, SEC EDGAR `User-Agent` identity & `<= 10 req/s`).

## Primary-Source Evidence

- All 7 late-2026 API transitions, Socrata 4x4 dataset IDs, rate limits, PIT timestamp semantics, and permissive-OSI MCP/SDK licenses were live-verified on `2026-12-30` UTC and documented in [Domain Packs](../DOMAIN_PACKS.md) and `UPSTREAM.md`.
- Enforced continuously by `packs.py`, `connectors/compliant_http.py`, `policy/convergence_gate.rego`, `policy/harness_invariants.rego`, `rules/zero_legacy_and_self_invention.yml`, and `tests/test_adr0002_isolation.py`.
- Related decisions: [ADR-0001](ADR-0001-epistemic-convergence-hub-and-spoke-topology.md), [ADR-0002](ADR-0002-deterministic-manifest-and-spdx-osi-firewall.md), [ADR-0003](ADR-0003-convergence-state-machine-and-opa-verdict-gates.md).
