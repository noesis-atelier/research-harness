# Macroeconomic & Public Agency Filings Pack (`packs/macro-public-filings/`)

Strictly **read-only public economic data and statutory agency filings** research pack (`ADR-0002` Ecosystem 2 non-trading boundary: `max_broker_ports = 0`, `requires_pit = true`, zero broker/order-routing/execution/strategy coupling). **Wave-2 Spoke Split-Ready:** designed for clean promotion to `noesis-atelier/research-pack-macro-filings` under Split Criteria `C3`/`C4`.

## Strict Non-Trading & Point-in-Time (PIT) Invariants

- **Ecosystem 2 Read-Only Boundary (`ADR-0002`):** Zero broker ports (`4001/4002/7496/7497/8796/8798/9223`), zero broker SDKs, zero execution/strategy/portfolio coupling, and zero banned packages (`yfinance`, `backtrader`, `vectorbt`, `ta-lib`, `ccxt`, `ib_async`).
- **Mandatory Causal PIT Discipline (`requires_pit = true`):** Every observation MUST carry an official agency acceptance or publication timestamp (`available_at_ns <= as_of_ns`):
  - **SEC EDGAR:** Stamp by exact `acceptanceDateTime` — never `filingDate` or `reportDate`.
  - **FRED / ALFRED:** Always pass `realtime_start` and `realtime_end` equal to `as_of_date` so macro revisions never leak backward.
  - **CFTC COT (Socrata):** Reports reflect Tuesday open interest but release **Friday 15:30 ET** (`pit_release_lag_hours = 72`) — stamp availability to Friday 15:30 ET!
  - **FINRA Public Reports:** Enforce official `T+1` (Reg SHO daily) or weekly (OTC/ATS summary) publication timestamps.

## Verified Primary-Source APIs (`T0`)

- **SEC EDGAR (`data.sec.gov`):** Keyless with mandatory `User-Agent` (`EDGAR_IDENTITY`), 10 req/s max.
- **FRED / ALFRED (`api.stlouisfed.org/fred`, `FRED_API_KEY`)**, **BLS v2 (`BLS_API_KEY`)**, **BEA (`BEA_API_KEY`)**.
- **U.S. Treasury Fiscal Data (`api.fiscaldata.treasury.gov`, keyless)** & **NY Fed Markets (`markets.newyorkfed.org/api`, keyless)**.
- **CFTC COT Socrata (`publicreporting.cftc.gov`, keyless):** All 7 datasets (`6dca-aqww`, `jun7-fc8e`, `72hh-3qpy`, `kh3c-gbw2`, `gpe5-46if`, `yw9f-hn96`, `4zgm-a668`).
- **BIS SDMX v2 (`stats.bis.org`), IMF SDMX 3.0 (`api.imf.org`), World Bank v2 (`api.worldbank.org`)** (all keyless) + **FINRA Public Reports (`api.finra.org`, `FINRA_CLIENT_ID`)**.

## Verified OSI MCP Servers (Disjoint `owns_sources`)

- **`dgunning/edgartools` (`MIT`):** Runs with **`isolated_uvx = true`** (`uvx --from edgartools[ai] edgartools-mcp`) to isolate `mcp<2` from `mcp==2.4.1`. (Alternative: `cyanheads/secedgar-mcp-server` `Apache-2.0` — pick ONE per session.)
- `cyanheads/socrata-mcp-server` (`Apache-2.0`, CFTC COT) & `lzinga/us-gov-open-data-mcp` (`MIT`, Treasury Fiscal Data). Optional first-party `https://mcp.stlouisfed.org` for ALFRED vintages (never co-attach duplicate FRED servers).

## Decision Lens (`pit_falsification_v1`)

Produces a pre-registered PIT falsification dossier with first-release vs revised vintage audits, SEC Form 8-K Item 4.01/4.02 and cash-flow/accruals accounting checks, and steelmanned competing interpretations.
