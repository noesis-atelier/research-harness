---
name: nyc-service-tech-research
description: Playbook for exhaustive 2026 NYC service tech, local service/repair provider, consumer hardware, and NY/NYC incentive landscape research using verified official Socrata/federal APIs, zero-scraping lab citations, and 5-axis Pareto MCDA scoring.
---

# NYC Service Tech & Local Consumer Research Playbook

Use this skill for the `nyc-local-consumer` pack (and `service-tech-research-nyc` topic workspaces). Pair strictly with `landscape-convergence`, `primary-source-verification`, and `adversarial-red-team`.

## 1. Verified Primary-Source Stack (Zero Scraping)

| Facet | Official T0/T1 Sources & Verified Identifiers | Bound OSI MCP / Access |
| :--- | :--- | :--- |
| **NYC Open Data (Socrata)** | `data.cityofnewyork.us`: `43nn-pn8j` (DOHMH inspections), `8vwk-6iz2` (Farmers Markets), `erm2-nwe9` (311 complaints), `u35m-9t32` (DCLA cultural), `fudw-fgrp` (Parks), `rbx6-tga4` (DOB NOW) | `cyanheads/socrata-mcp-server` (`Apache-2.0`), env `$NYC_OPEN_DATA_APP_TOKEN` |
| **NYC Municipal Records** | NYC City Record contracts, procurement, licenses & DCWP notices | `BetaNYC/nyc-record-mcp` (`MIT`) |
| **Transit Access & Coverage** | Keyless MTA GTFS-RT (`api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fgtfs*`) | `MobilityData/gtfs-realtime-bindings` (`Apache-2.0`) |
| **Food / Produce Supply** | USDA AMS Hunts Point MARS (`reports/2314`, `reports/2315`, `$USDA_MARS_API_KEY`), USDA FDC + Local Food Portal (`$DATA_GOV_API_KEY`) | `connectors/compliant_http.py` |
| **Safety, Recalls & Compliance** | CPSC `saferproducts.gov`, NHTSA vPIC/recalls, ENERGY STAR Socrata (`data.energystar.gov`), EPEAT 2.0, FCC Covered List (`opendata.fcc.gov`) | `socrata_mcp` + `compliant_http.py` |
| **Repairability & Lab Data** | iFixit API v2.0 (`Bearer $IFIXIT_API_KEY` **mandatory from Jan 1, 2027**; CC BY-NC-SA on-demand only, `<= 30m` cache, zero bulk download); lab benchmarks (RTINGS/Notebookcheck/Consumer Reports) via compliant search/RSS citation of test-bench version ONLY | `Dthen/ifixit-mcp` (`0BSD`) + `brave/brave-search-mcp-server` (`MIT`, `$BRAVE_API_KEY`) |
| **NYC / NY / Federal Incentives** | NY ESD (`data.ny.gov/resource/26ei-n4eb.json`), NYSERDA (`2e6c-s6fp`), NYCEDC, Grants.gov v1, USAspending v2, SAM.gov v2, SBIR Bulk CSV + NSF/NIH (`P.L. 119-83`), `developer.nlr.gov` (NOT dead `developer.nrel.gov`), USPTO ODP v1 (`api.uspto.gov/api/v1/`, NOT dead PatentsView), OpenAlex (`$OPENALEX_API_KEY`) | Optional cross-reference to `packs/tech-incentives/topic-pack.toml` |

## 2. Blocking Disconfirmation Gates

1. **`safety_recall_fcc_gate` (blocking):** Cross-check CPSC, NHTSA recalls, and FCC Covered List bans; active unresolved hazards disqualify the candidate (log in `landscape/rejected_log.json`).
2. **`nyc_dohmh_311_sanitation_gate` (blocking):** Verify DOHMH `43nn-pn8j` grades (flag Grade C or critical codes `02G`/`04L`/`04M`), DOB NOW `rbx6-tga4` compliance, and 311 `erm2-nwe9` complaint clusters per borough.
3. **`seasonality_and_discontinued_check` (warning):** Check USDA `2314`/`2315` seasonality, discontinued SKUs, hardware revision changes, and test-bench version parity.
4. **Hard compliance guard:** Never scrape consumer review sites, never bulk-cache iFixit CC BY-NC-SA payloads, and never emit inline API keys into `.mcp.local.json`.

## 3. Decision Output (`pareto_mcda_v1`)

Score non-dominated candidates across the 5 canonical axes (weights sum to `1.00`):
- `measured_performance` (`0.25`) — SLA/throughput/lab-measured output (`0..100`)
- `reliability_repairability` (`0.20`) — failure rate, warranty, parts access, iFixit score (`0..100`)
- `total_cost_of_ownership` (`0.20`) — upfront + subscription/maintenance + NYC labor/fees (`0..100`)
- `safety_regulatory_cleanliness` (`0.20`) — DOHMH/DOB/DCWP/CPSC/FCC standing (`0..100`)
- `locality_seasonality_access` (`0.15`) — 5-borough coverage, MTA reach, turnaround/availability (`0..100`)

Always include:
- A **Pareto frontier table** (strictly non-dominated leaders vs. dominated alternatives logged in `rejected_log.json`),
- A **±20% weight-sensitivity flip table** showing which rank #1 recommendation changes under shifted priorities,
- Convergence target `Kendall tau >= 0.95` across the final two rounds.
