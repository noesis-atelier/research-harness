# Tech Landscape & Incentives Pack (`packs/tech-incentives/`)

Primary-source domain pack for federal/state/NYC R&D grants, tax credits, SBIR/STTR solicitations, patent landscape intelligence, and scholarly/open-source technology audits.

## Critical 2026 Upstream Adaptations Built In

- **USPTO ODP API v1 (`api.uspto.gov/api/v1/`):** Replaces shut-down PatentsView (`search.patentsview.org`, retired March 20, 2026). Enforces `max_concurrent = 1` per `USPTO_ODP_API_KEY` (USPTO.gov + MFA + ID.me + 4 profile fields; 90-day inactivity expiry).
- **DOE / NLR (`https://developer.nlr.gov`):** Replaces expired `developer.nrel.gov` (stopped resolving May 29, 2026 with no redirects).
- **SBIR/STTR Failover & P.L. 119-83:** Automatically fails over from degraded `api.www.sbir.gov` (HTTP 403) to **SBIR.gov Bulk CSV** + live agency APIs (`Grants.gov v1`, `USAspending v2`, `NSF research.gov`, `NIH RePORTER v2`), tracking P.L. 119-83 reauthorization caps (`$335,937` Phase I, `$2,239,578` Phase II, foreign-risk reviews, FY2027 agency caps).
- **IRA Overhaul (P.L. 119-21 OBBB + IRS Notice 2026-15):** Mandates live verification via GovInfo, Federal Register, and IRS IRB (`irs.gov/irb/`) for Prohibited Foreign Entity (PFE) disqualifications and 10-year recapture.
- **OpenAlex API Keys (Mandatory Feb 13, 2026):** Requires `OPENALEX_API_KEY` for cursor paging (`30 req/s`).
- **NY / NYC Incentives:** NY State Open Data Socrata ESD (`26ei-n4eb`), NYSERDA DAC (`2e6c-s6fp`), and NYCEDC / NYC QETC / Excelsior statutory guidelines.

## Verified OSI MCP Servers (Disjoint `owns_sources`)

- `Thel-Consulting/funding-finder-mcp` (`MIT`), `riemannzeta/patent_mcp_server` (`MIT`), `github/github-mcp-server` (`MIT`), `blazickjp/arxiv-mcp-server` (`Apache-2.0`), `cyanheads/openalex-mcp-server` (`Apache-2.0`), `zongmin-yu/semantic-scholar-fastmcp-mcp-server` (`MIT`; note if swapping to `smaniches/semantic-scholar-mcp`, set `isolated_uvx = true` due to `mcp<2`).

## Decision Lens (`eligibility_roi_v1`)

Produces a binary eligibility & PFE/foreign-risk gate, anti-double-dipping stacking matrix (IRC §41 vs SBIR vs NY ESD/NYC QETC), SAM.gov UEI / NSF Pitch lead-time feasibility check, and risk-adjusted Net-NPV ranking.
