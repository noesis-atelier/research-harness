# NYC Local, Produce & Consumer Tech Pack (`packs/nyc-local-consumer/`)

Zero-scraping primary-source domain pack for NYC dining/markets/produce, neighborhood venues, and consumer hardware evaluation using official NYC Open Data, MTA, USDA, CPSC, NHTSA, EPA, EPEAT, FCC, and iFixit APIs.

## Verified Primary-Source APIs (`T0`/`T1`)

- **NYC Open Data Socrata (`data.cityofnewyork.us`, optional `NYC_OPEN_DATA_APP_TOKEN`):**
  - `43nn-pn8j` — DOHMH Restaurant Inspections (24h; group by `(camis, inspection_date, inspection_type)`).
  - `8vwk-6iz2` — NYC Farmers Markets / GrowNYC Greenmarkets (7d; plus DOHMH filtered `tztc-nb6e`).
  - `erm2-nwe9` — NYC 311 Service Requests (6h; neighborhood sanitation/noise/rodent disconfirmation).
  - `u35m-9t32` — DCLA Cultural Organizations (30d; plus CIG `ka27-qx5k`, Capital `7hgn-sgmk`).
  - `fudw-fgrp` — NYC Parks Events (24h; join with `cpcm-i88g` locations & `jk6k-yab4` organizers).
  - `rbx6-tga4` — DOB NOW Approved Permits (24h; renovations/build-outs/construction disruption).
- **MTA Subway GTFS-RT:** Keyless (`api-endpoint.mta.info`), 30s refresh, decoded with `MobilityData/gtfs-realtime-bindings` (`Apache-2.0`).
- **USDA:** AMS Hunts Point NY Terminal Market MARS v1.2 (`/reports/2314` Fruit `NX_FV010`, `/reports/2315` Vegetables `NX_FV020`, `USDA_MARS_API_KEY`), Local Food Directories (`USDA_LOCAL_FOOD_API_KEY`), and FoodData Central v1 (`DATA_GOV_API_KEY`).
- **Safety, Efficiency & Repairability:** CPSC SaferProducts (keyless; query BOTH `ProductName` and `RecallTitle`), NHTSA vPIC/Recalls (keyless), EPA ENERGY STAR Socrata (`t2v6-g4nf`, `put7-uu67`, `e4mh-a2u3`, `wati-2tfp`), EPEAT 2.0 Registry, FCC Open Data / Covered List (July 2026 Order), and iFixit REST API v2.0 (**mandatory `Bearer $IFIXIT_API_KEY`** from Jan 1, 2027; CC BY-NC-SA non-bulk on-demand lookup `<= 30m` cache only).

## Verified OSI MCP Servers (1-MCP-Per-Source)

- `cyanheads/socrata-mcp-server` (`Apache-2.0`, alternative: `npstorey/civic-ai-tools` `MIT` — never co-attach both).
- `BetaNYC/nyc-record-mcp` (`MIT`), `Dthen/ifixit-mcp` (`0BSD`), `brave/brave-search-mcp-server` (`MIT`).

## Decision Lens (`pareto_mcda_v1`)

Hard disqualification gate for active CPSC/NHTSA recalls, FCC Covered List bans, or DOHMH Grade C/critical pest violations; 5-axis non-dominated Pareto frontier + `±20%` weight-sensitivity rank-flip table. Zero scraping of RTINGS, Notebookcheck, or Consumer Reports.
