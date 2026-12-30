---
run_id: "2026-12-30T1200Z-nyc-produce-winter"
terminal_state: "CONVERGED"
as_of_utc: "2026-12-30T12:00:00Z"
domain: "nyc-local-consumer"
decision_lens: "pareto_mcda_v1"
---

# Research Convergence Report: NYC Winter Produce Sources (Dec 2026)

> **Verdict Banner:** `CONVERGED` | Rounds: `3` | Fix Rounds: `0/2` | Required Facets: `3/3 (100%)` | FACT Precision: `1.00` | Strict Hallucination: `0.00`

## 1. Executive Decision Summary
- Union Square Greenmarket (Manhattan) and Grand Army Plaza Greenmarket (Brooklyn) anchor the farm-direct winter produce Pareto frontier [C-0001 | E-0001, E-0002], while Chinatown Hunts Point-supplied markets anchor the lowest unit-cost frontier [C-0003 | E-0006, E-0007].
- All shortlisted venues pass NYC DOHMH Grade A checks and carry zero ongoing FDA/USDA produce recalls as of 2026-12-30 [C-0002 | E-0004, E-0005].

## 2. Structured Decision Artifact (`pareto_mcda_v1`)
| Candidate | Provenance | Unit Value | Sanitation/Recalls | MTA Access | Pareto Status |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Union Square Greenmarket | 95 | 72 | 98 | 98 | Non-dominated (Provenance & Transit) |
| Chinatown Hunts Point Markets | 74 | 96 | 92 | 90 | Non-dominated (Unit Cost) |
| Grand Army Plaza Greenmarket | 93 | 74 | 98 | 88 | Non-dominated (Brooklyn Farm-Direct) |

## 3. Verified Evidence Synthesis by MECE Facet
- **F1 Supply Provenance:** Year-round Greenmarket operation and NY Hudson Valley winter crop availability are corroborated by NYC Open Data `8vwk-6iz2` and USDA AMS Hunts Point `2314` [C-0001 | E-0001, E-0002, E-0003].
- **F2 Sanitation & Recalls:** DOHMH `43nn-pn8j` records and FDA ongoing food enforcement data confirm zero active produce recalls or Grade C closures across shortlisted sites [C-0002 | E-0004, E-0005].
- **F3 Price/Quality Pareto & Transit:** USDA AMS `2315` wholesale pricing and MTA GTFS-RT headway confirm stable winter pricing and normal transit accessibility [C-0003 | E-0006, E-0007].

## 4. Contradictions & Weight Sensitivity
- **X-0001 (Resolved, Minor):** Provenance-first vs budget-first ranking flips cleanly at +20% weight shift without altering the non-dominated Pareto set [C-0003 | E-0001, E-0006].
