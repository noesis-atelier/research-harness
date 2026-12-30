# Domain Packs & Universal `topic-pack.toml` Contract

Every domain in `noesis-atelier/research-harness` is declared as data in `packs/<pack-id>/topic-pack.toml` (`schema_version = "research-harness.topic-pack.v1"`, strictly `<= 200` LOC per built-in pack) and validated by `src/research_harness/packs.py` plus OPA Rego v1 policies. Adding any new topic requires **zero core Python code changes**. See [ADR-0004](adr/ADR-0004-compliant-primary-source-connectors-and-adr0002-isolation.md).

## 1. Five Built-In Packs Matrix

All five packs live in `packs/` in Wave 1 and are registered in `RESEARCH_ECOSYSTEM_MANIFEST.toml`:

| Pack ID (`topic_pack_id`) | Decision Lens | `requires_pit` | Verified Primary-Source APIs (Zero Scraping) | Verified Permissive-OSI MCPs & SDKs | Mandatory Domain Gates |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`general-universal`** | `custom_rubric_v1` | `false` | Federated MIT search MCPs (Brave, Exa, Tavily, Parallel) + `protego` + `trafilatura` + `warcio` + `docling` | `brave-search-mcp-server`, `exa-mcp-server`, `tavily-mcp`, `parallel-web/search-mcp`, bare `docling-mcp` | RFC 9309 `robots.txt`; `>= 25%` disconfirmation quota; `origin_root_id` deduplication; zero Tier-3 sole support |
| **`nyc-local-consumer`** | `pareto_mcda_v1` | `false` | NYC Open Data Socrata (`43nn-pn8j` DOHMH, `8vwk-6iz2` Farmers Markets, `erm2-nwe9` 311, `u35m-9t32` DCLA, `fudw-fgrp` Parks, `rbx6-tga4` DOB NOW), MTA GTFS-RT (keyless), USDA AMS Hunts Point MARS (`2314`/`2315`), Local Food, FDC, CPSC, NHTSA vPIC/Recalls, EPA ENERGY STAR Socrata, EPEAT 2.0, FCC Covered List, iFixit v2.0 | `cyanheads/socrata-mcp-server` OR `npstorey/civic-ai-tools`, `BetaNYC/nyc-record-mcp`, `Dthen/ifixit-mcp`, `afeld/sodapy`, `MobilityData/gtfs-realtime-bindings` | Zero scraping of consumer review sites (test-bench version citation only); hard CPSC/NHTSA/DOHMH/FCC-ban disqualification; seasonality + 5-axis Pareto frontier + `±20%` weight-sensitivity flip table |
| **`tech-incentives`** | `eligibility_roi_v1` | `false` | Grants.gov v1 (`search2`/`fetchOpportunity`), USAspending v2, SAM.gov v2, SBIR Bulk CSV + NSF `research.gov` + NIH RePORTER v2, DOE/NLR (`developer.nlr.gov`), GovInfo + FedReg + IRS IRB + NIST CHIPS, NY ESD (`26ei-n4eb`), NYSERDA (`2e6c-s6fp`), NYCEDC, USPTO ODP v1, OpenAlex, Semantic Scholar, Crossref, arXiv, GitHub API | `Thel-Consulting/funding-finder-mcp`, `riemannzeta/patent_mcp_server`, `github/github-mcp-server`, `blazickjp/arxiv-mcp-server`, `cyanheads/openalex-mcp-server` OR `mcp.openalex.org`, `zongmin-yu/semantic-scholar-fastmcp-mcp-server` OR Ai2 Asta (`smaniches` needs `isolated_uvx=true`), `lzinga/us-gov-open-data-mcp`, `pyalex`, `arxiv.py` | Binary eligibility & foreign-risk/PFE screen (P.L. 119-83, P.L. 119-21, IRS Notice 2026-15); anti-double-dipping stacking audit (`§41` vs SBIR vs NY ESD/NYC QETC); SAM UEI / NSF pitch lead-time check; risk-adjusted Net-NPV ranking |
| **`fda-biomed`** | `grade_reg_tree_v1` | `false` | openFDA (`/drug/{event,label,drugsfda,enforcement,orangebook,shortages}`, `/device/{510k,pma,event,recall,enforcement}`, `/food/enforcement`, `/transparency/crl`), ClinicalTrials.gov v2 (`v2.0.5`), NCBI E-utilities (`query_as_run`), Europe PMC (`cursorMark`, `SRC:"PPR"`), DailyMed v2 SPL diffs, RxNav (RxCUI-only), FedReg v1, Regulations.gov v4, Orange/Purple Book files | `genomoncology/biomcp` (native Rust binary) OR modular `cyanheads/{openfda,clinicaltrialsgov,pubmed}-mcp-server`, `navisbio/AACT_clinicaltrials_MCP`, bare `pyeuropepmc` (`[agentic\|ui\|all]` banned) | Blocking PubMed + Crossref retraction gate; `PREPRINT_UNREFEREED` segregation; completed-but-unreported trial publication-bias check; GRADE certainty table + 4-branch regulatory catalyst/CRL/IP risk tree; non-clinical-advice provenance notice |
| **`macro-public-filings`** | `pit_falsification_v1` | `true` | **Read-only public economic & agency filings ONLY:** SEC EDGAR (`acceptanceDateTime`), FRED/ALFRED (`realtime_start`/`realtime_end`), BLS v2, BEA, US Treasury Fiscal Data, NY Fed Markets, CFTC COT Socrata (7 datasets; Fri 15:30 ET PIT stamp), BIS SDMX v2, IMF SDMX 3.0, World Bank v2, FINRA public reports | `dgunning/edgartools` (`6.8.0`; `[ai]` MCP requires `isolated_uvx=true`) OR `cyanheads/secedgar-mcp-server`, official `mcp.stlouisfed.org`, `fredapi`/`fedfred`, `sdmx1`, `wbgapi`, `sodapy` | Strict `ADR-0002` non-trading boundary (`mac_broker_ports = 0`, zero broker SDKs/execution/noesis coupling); strict PIT causality (`available_at_ns <= as_of_ns`) with ALFRED vintage & accounting forensics checks (8-K 4.01/4.02, cash-flow vs accruals, S-3 dilution) |

## 2. Seven Critical 2026 Upstream API Transitions Factored In

Verified live on `2026-12-30` and baked into every connector declaration:

1. **PatentsView Shutdown (March 20, 2026):** `search.patentsview.org` is dead; all US patent queries route to **USPTO ODP API v1** (`https://api.uspto.gov/api/v1/`, burst = 1 in-flight request/key, ID.me `X-API-KEY` + 4 mandatory profile fields enforced Oct 8, 2026, 90-day inactivity expiry).
2. **NREL -> NLR Domain Cutover (May 29, 2026):** `developer.nrel.gov` expired with zero redirects; all DOE energy/incentive calls pin strictly to **`https://developer.nlr.gov`** (National Laboratory of the Rockies).
3. **SBIR.gov API 403 Degradation & P.L. 119-83 Reauthorization:** `api.www.sbir.gov` returned HTTP 403 across Oct–Dec 2026; connectors automatically fail over to **SBIR.gov Bulk CSV** plus live agency APIs (NSF `research.gov`, NIH RePORTER v2, Grants.gov `search2`, USAspending v2) and encode **P.L. 119-83** (Apr 13, 2026 reauthorization through 2031: Phase I `$335,937`, Phase II `$2,239,578`, foreign-risk & FY2027 agency caps).
4. **IRA Tax Credit Overhaul (P.L. 119-21 OBBB + IRS Notice 2026-15):** Live verification against GovInfo, Federal Register, and IRS IRB is mandatory to capture Prohibited Foreign Entity (PFE) material-assistance disqualifications, 10-year recapture, and Form 7220 rules.
5. **OpenAlex Mandatory API Keys (February 13, 2026):** `$OPENALEX_API_KEY` is required for search/cursor pagination (`$1/day` free allowance, 30 req/s); single-DOI lookups and CC0 bulk snapshots remain free.
6. **iFixit API v2.0 Keyless Cutoff (January 1, 2027):** `Authorization: Bearer $IFIXIT_API_KEY` is mandated from Day 1, paired with strict CC BY-NC-SA non-bulk on-demand lookup (`<= 30m` cache, zero persistent corpus mirroring).
7. **openFDA Expansions vs. RxNav DDI Retirement:** Ingest `/drug/orangebook.json`, `/drug/shortages.json`, and `/transparency/crl.json` directly via openFDA; restrict NLM RxNav strictly to RxCUI normalization (drug-drug interactions retired Jan 2024).

## 3. Universal `research-harness.topic-pack.v1` Contract ("& Beyond")

To add any 6th or $N$th topic pack (e.g., `us-legal-regulatory` via CourtListener + GovInfo, `nyc-real-estate-housing` via ACRIS/HPD/DOB/Census, `climate-energy-env` via NLR/EPA/NOAA, or `arts-culture-nyc` via DCLA/Parks/MTA), copy `packs/_template/topic-pack.toml` into `packs/<pack-id>/topic-pack.toml` and populate these nine declarative sections:

| Section | Required Invariants Enforced by `packs.py` & OPA |
| :--- | :--- |
| `[pack]` | Kebab-case `id`, `version`, `visibility` (`tier1-public \| tier2-private \| airgapped-local`), `ecosystem_boundary = "ecosystem2-non-trading"`, `max_broker_ports = 0`, `requires_pit` |
| `[compliance]` | `allow_html_scraping = false`, `allow_captcha_bypass = false`, `honor_robots_txt = true`, `archive_warc = true`, `prompt_injection_untrusted_text = true`, permissive `allowed_spdx_licenses`, `banned_packages`, `banned_extras` |
| `[source_tiers]` | `T0`–`T3` authority weights, `min_independent_t0_sources`, `allow_t3_as_sole_support = false` |
| `[freshness]` | Integer hour ceilings (`default_ttl_hours`, `breaking_ttl_hours`, `regulatory_ttl_hours`, `structural_ttl_hours`) |
| `[[connectors]]` | `execution_layer = "connectors_adapter"` (never core `src/research_harness/`), `protocol`, `base_url`, `auth_mode`, `env_var` indirection (zero inline secrets), `rate_limit`, `pagination`, `freshness_ttl_hours` |
| `[[mcp_servers]]` | `github_slug`, permissive `spdx_license`, `transport`, `isolated_uvx` (`true` for any `mcp<2` server), `read_only = true`, disjoint `owns_sources` (zero duplicate source ownership across active servers) |
| `[[disconfirmation_checks]]` | Explicit `blocking` or `warning` adversarial queries run before convergence |
| `[rubric]` | Canonical `decision_lens` (`pareto_mcda_v1 \| eligibility_roi_v1 \| grade_reg_tree_v1 \| pit_falsification_v1 \| custom_rubric_v1`) |
| `[convergence_overrides]` | Optional stricter-only threshold overrides (cannot relax hard OPA floors) |

Validate any new pack with zero core code changes:

```bash
uv run --no-sync python -m research_harness.cli validate-pack --all
```

## 4. Split Criteria (`C1`–`C5`) & Wave-2 Spoke Promotion Targets

Domain packs remain declarative inside the Core Hub until they trip `>= 1` objective Split Criterion:

- **`C1` (Visibility / Confidentiality Boundary):** Private or regulated datasets requiring Tier-2 private storage (`research-vault`, `Actions=OFF`) or air-gapped local vaults (`0` remotes, `chmod 700`).
- **`C2` (Weight & Fixture Volume):** Pack fixtures or domain-specific helpers exceed `> 400` LOC or `> 5 MB` of offline replay cassettes/WARCs.
- **`C3` (Independent Upstream Churn Cadence):** Frequent agency API schema/regulatory updates that would create noisy PR churn on the Core Hub.
- **`C4` (Blast-Radius Isolation):** Additional isolation boundary for high-sensitivity public filing/PIT workflows (`ADR-0002` strict non-trading posture).
- **`C5` (Standalone Publishing Surface):** Independent docs/release cadence for external consumers.

Two built-in packs are pre-declared as Wave-2 split-ready promotion targets in `RESEARCH_ECOSYSTEM_MANIFEST.toml`:

1. **`fda-biomed` -> `noesis-atelier/research-pack-biomed`** (Criteria `C2` + `C3`, Tier-1 `PUBLIC`, `Tier-Standard`).
2. **`macro-public-filings` -> `noesis-atelier/research-pack-macro-filings`** (Criteria `C3` + `C4`, Tier-1 `PUBLIC`, `Tier-Standard`, strictly read-only non-trading PIT filings).

Back to [Convergence Protocol](CONVERGENCE_PROTOCOL.md) | Next: [ADR Catalog](adr/CATALOG.md).
