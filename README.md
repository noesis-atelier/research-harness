# Research Convergence Harness (`noesis-atelier/research-harness`)

A lean, manifest-driven, fail-closed **Epistemic & Landscape Research Convergence Hub** for exhaustive, verifiable multi-source surveys across everyday local/consumer decisions, tech landscape & incentives, FDA & biomedical regulatory reviews, read-only macro & public agency filings, and any custom domain added declaratively via `topic-pack.toml`.

Built on `seathatflowsinourveins/sota-harness` (`L0`–`L10`) and governed by `noesis-atelier/.github`, this repository introduces the missing permissive-OSI research planes (**`R1`–`R5`**) with a strictly bounded Python core (`<= 900` total LOC, `<= 250` LOC/module), isolated per-topic workspaces (`topics/_template/`, `research.topic-workspace.v1`), four fail-closed OPA Rego v1 gates (`G1`–`G10` + `topic_isolation.rego`), opposite-family cold-start blind verification, weekly SOTA/SBOM radar (`sota-radar.yml`), and zero scraping or CAPTCHA bypass.

---

## 1. Three-Way Orthogonal Positioning

| Repository | Layer / Ecosystem | Role & Scope | Budget & Boundary |
| :--- | :--- | :--- | :--- |
| **`seathatflowsinourveins/sota-harness`** | Layer-A (`L0`–`L10`) | Pure domain-neutral workstation, toolchain, MCP parity, security & CI SSOT | `0` prod LOC, `10/10` ADRs; consumed read-only via upstream pin |
| **`noesis-atelier/compounding-research`** | Ecosystem 2 (`P1`–`P7`) | Executable objective-function & evolutionary research lab | `1,200` prod LOC cap, `11/12` ADRs; orthogonal to epistemic convergence |
| **`noesis-atelier/research-harness`** *(this repo)* | Ecosystem 2 (`R1`–`R5`) | Multi-source epistemic & landscape convergence hub, isolated per-topic workspaces, compliant connectors, OPA gates | `<= 900` prod LOC (`<= 250`/mod), `1..8` ADRs (`5/8` active), `OFFSET=300` loopback |

---

## 2. Strict `ADR-0002` Non-Trading Atelier Boundary

This repository operates strictly inside **Ecosystem 2 (non-trading atelier)** under `noesis-atelier/.github` `ADR-0002`:

- **`MAC_BROKER_PORTS=0` unconditionally** across every domain, pack, topic workspace, test, and OPA verdict (`policy/convergence_gate.rego`, `policy/harness_invariants.rego`, `policy/topic_isolation.rego`).
- **Zero broker ports or SDKs:** Ports `4001`, `4002`, `7496`, `7497`, `8796`, `8798`, `9223` and trading/broker libraries (`yfinance`, `backtrader`, `vectorbt`, `ta-lib`, `ccxt`, `ib_async`, etc.) are structurally banned.
- **Strictly outside active trading practice:** Active trading execution, portfolio routing, and brokerage workflows live strictly outside `noesis-atelier/research-harness`. The 5th built-in pack (`macro-public-filings`) is strictly **read-only public economic & SEC/agency filings research** with Point-in-Time (PIT) revision discipline.

---

## 3. Landscape Convergence Practice & Per-Topic Isolation (`ADR-0005`)

Full landscape surveys require more than single-question search: MECE entity-space mapping, mandatory candidate disqualification auditing (`landscape/rejected_log.json`), Pareto frontier + `±20%` weight-sensitivity flip analysis, and quantitative saturation (`Delta_I <= 0.05`, Kendall's `tau >= 0.95`, Chao1 recall `>= 0.90`, SAFE `>= 3` zero-yield queries). See [Landscape Convergence Practice](docs/LANDSCAPE_CONVERGENCE.md).

- **Isolated Per-Topic Blueprint (`topics/_template/`):** Every survey runs inside a `research.topic-workspace.v1` workspace with isolated `evidence/{warc,lancedb,duckdb/landscape.duckdb}`, `.cache/cbm`, unique loopback `XERJ_PREFIX` (`rh-topic-<slug>` / `rv-topic-<slug>` on `127.0.0.1:9200`), and gitignored `.mcp.local.json` (`${ENV_VAR}` placeholders only, `uvx --isolated` for `mcp<2` servers).
- **Three Isolation Tiers:** Gitignored local topics in the public hub (`topics/*` excluded; only `topics/README.md` & `topics/_template/**` tracked), private `research-vault/topics/<domain>/<slug>/` (`Actions=OFF`), and `--airgapped` `chmod 0700` workspaces (`git_remotes_allowed = 0`) enforced fail-closed by `policy/topic_isolation.rego`.
- **Continuous SOTA Governance (`.github/workflows/sota-radar.yml`):** Weekly (`0 6 * * 1`) + PR workflow generating a CycloneDX SBOM (`syft`) and running `connectors/sota_radar.py` + `connectors/landscape_pipeline.py doctor` for SPDX OSI allowlist, CVE/security floors (`lancedb>=0.42.1`, `python-dotenv>=1.2.2`), and upstream API deprecation deadlines. `uv.lock` stays Dependabot-friendly (excluded from static manifest hash seal while dynamically audited by `audit_uv_lock()`, `uv lock --check`, and `osv-scanner`).

---

## 4. Missing SOTA Research Stack (`R1`–`R5`, Permissive OSI Only)

Every core dependency is live-verified permissive OSI (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `BSD-2-Clause`, `ISC`, `0BSD`, `MPL-2.0`, `PostgreSQL`, `NCSA`) with zero banned agent/stealth frameworks (`langchain`, `langgraph`, `litellm`, `crawlee`, `impit`, `crawl4ai`, `scrapling`). `searxng` (`AGPL-3.0`) is **strictly excluded** from this repository (documented only as an unlinked, disabled-by-default opt-in trigger). Full provenance ledger: [UPSTREAM.md](UPSTREAM.md).

| Plane | Disjoint Role | Verified OSI Winners | Guardrails |
| :--- | :--- | :--- | :--- |
| **R1** | Typed Convergence FSM & Sub-Agent Orchestration | `pydantic-ai-slim>=2.84.0`, `pydantic-ai-harness>=1.0.0`, `pydantic-graph>=2.84.0`, `dbos>=3.9.0` | Ban `[prefect]` extra |
| **R2** | Federated Search MCPs, Compliant Fetch, WARC & Deep PDF | `brave`/`exa`/`tavily`/`parallel` MCPs, `protego`, `trafilatura`, `warcio`, `docling`, `docling-mcp` | RFC 9309 `robots.txt`; ban `[smolagents]`; zero stealth |
| **R3** | Offset Grounding, Span Hallucination, Local NLI & W3C PROV | `langextract`, `lettucedetect`, `sentence-transformers` (`ModernBERT-large-nli`, `HHEM-2.1-Open`), `prov` | Ungated OSI weights only |
| **R4** | Multimodal Evidence Lakehouse & Citation Property Graph | `lancedb>=0.42.1`, `duckdb` + `duckpgq`, `polars` | `lancedb>=0.42.1` floor (`GHSA-x8v2-vj73-gfwm`); disjoint from `xerj` |
| **R5** | Research Benchmarks & Offline Deterministic Replay | `inspect-evals`, `pydantic-evals`, `vcrpy`, `respx`, `BrowseComp-Plus`, `deep_research_bench`, `LiveResearchBench`, `DRACO`, `DeepSearchQA` | Zero NC/non-OSI datasets; 4-state offline replay baseline ([Eval Baseline](docs/EVAL_BASELINE.md)) |

---

## 5. Five Built-In Domain Packs + Universal `topic-pack.toml`

Adding any new domain requires **zero core Python code changes** — drop a declarative `packs/<pack-id>/topic-pack.toml` conforming to `research-harness.topic-pack.v1` (template in `packs/_template/`).

| Built-In Pack (`topic_pack_id`) | Decision Lens | Verified Primary Sources (Zero Scraping) | Wave-2 Split Target (C1–C5) |
| :--- | :--- | :--- | :--- |
| **`general-universal`** | `custom_rubric_v1` | MIT Search MCPs (Brave, Exa, Tavily, Parallel) + `protego`/`trafilatura`/`warcio`/`docling` | Hub core |
| **`nyc-local-consumer`** | `pareto_mcda_v1` | NYC Open Data Socrata (`43nn-pn8j`, `8vwk-6iz2`, `erm2-nwe9`, `u35m-9t32`, `fudw-fgrp`, `rbx6-tga4`), MTA GTFS-RT, USDA AMS Hunts Point MARS (`2314`/`2315`) & FDC, CPSC, NHTSA, ENERGY STAR, EPEAT 2.0, FCC Covered List, iFixit v2.0 | Hub core |
| **`tech-incentives`** | `eligibility_roi_v1` | Grants.gov v1, USAspending v2, SAM.gov v2, SBIR Bulk CSV + NSF/NIH (P.L. 119-83), DOE/NLR (`developer.nlr.gov`), GovInfo/FedReg/IRS IRB (P.L. 119-21 / Notice 2026-15), NY ESD/NYSERDA/NYCEDC, USPTO ODP v1, OpenAlex, Semantic Scholar, Crossref, arXiv, GitHub | Hub core |
| **`fda-biomed`** | `grade_reg_tree_v1` | openFDA (incl. Orange Book, Shortages, CRLs), ClinicalTrials.gov v2, NCBI E-utilities, Europe PMC, DailyMed v2, RxNav (RxCUI-only), FedReg v1, Regulations.gov v4, Orange/Purple Book files | `noesis-atelier/research-pack-biomed` (C2 + C3) |
| **`macro-public-filings`** | `pit_falsification_v1` | Read-only public filings & macro data ONLY: SEC EDGAR (`acceptanceDateTime`), FRED/ALFRED (`realtime_end`), BLS v2, BEA, US Treasury Fiscal Data, NY Fed Markets, CFTC COT Socrata (Fri 15:30 ET), BIS SDMX v2, IMF SDMX 3.0, World Bank v2, FINRA public reports (`requires_pit = true`, `mac_broker_ports = 0`) | `noesis-atelier/research-pack-macro-filings` (C3 + C4) |

---

## 6. Hub + Vault + Spoke Topology (Wave 1 & Wave 2)

- **Wave 1 — Core Hub (`noesis-atelier/research-harness`, Tier-1 `PUBLIC`):** Core engine (`<= 900` LOC), thin `connectors/` adapters (`12/12` ZSI allowlist), 4 fail-closed OPA policies (`convergence_gate`, `harness_invariants`, `review_receipt`, `topic_isolation`), `ast-grep` rules, 5 built-in packs, `topics/_template/`, deterministic `RESEARCH_ECOSYSTEM_MANIFEST.toml` + `.lock.json`, `6/6` stdio MCP parity, `3/3` workers, and unlimited free public GitHub Actions CI + weekly `sota-radar.yml`.
- **Wave 1 — Private Companion Vault (`noesis-atelier/research-vault`, Tier-2 `PRIVATE`, `Actions=OFF`):** Houses personal/confidential `topics/<domain>/<slug>/` and `campaigns/` (`0` private CI burn; local `prek` + `gitleaks` + `just check`), attached locally via `.gitignore`'d `.research-vault.local.toml`.
- **Wave 2 — Split-Ready Public Spokes (On-Demand via Criteria C1–C5):** `noesis-atelier/research-pack-biomed` and `noesis-atelier/research-pack-macro-filings` are pre-declared promotion targets in `RESEARCH_ECOSYSTEM_MANIFEST.toml`.
- **Loopback Port Allocation (`OFFSET=300`, `127.0.0.1` only):** Zensical `:8310`, MLflow `:5350`, Inspect `:7875`, Marimo `:3018`, shared `xerj :9200` (`--prefix research-harness` for hub; unique `rh-topic-*` / `rv-topic-*` per topic).

---

## 7. Quickstart

```bash
# 1. Bootstrap locked CLI toolchain (7d cooldown) & Python 3.13 environment
mise trust && mise install
uv sync --locked --all-groups

# 2. Verify R1-R5 upstream runtime stack, SOTA/SPDX radar, and full fail-closed gate
just doctor
just audit-sota
just check

# 3. Scaffold, wire MCPs, verify isolation, and index a per-topic landscape workspace
just init-topic nyc-local-consumer winter-produce-2026 "NYC winter produce & farmers market landscape"
just render-mcp topics/winter-produce-2026
just verify-topic topics/winter-produce-2026
just index-topic topics/winter-produce-2026
just audit-topic topics/winter-produce-2026

# 4. Run 4-state offline deterministic replay eval & seal manifest lock after contract edits
just eval-inspect
just seal
just docs
```

---

## 8. Governance & Documentation Map

- **Agent Instructions:** [AGENTS.md](AGENTS.md) (`CLAUDE.md` -> `@AGENTS.md`, `GEMINI.md` -> symlink to `AGENTS.md`)
- **Blind Review Contract:** [REVIEW.md](REVIEW.md) (`same_family_waiver_permitted = false`, `P0=0 & P1=0`, `max_fix_rounds = 2`)
- **Security Policy:** [SECURITY.md](SECURITY.md)
- **Manifests & Provenance:** [RESEARCH_ECOSYSTEM_MANIFEST.toml](RESEARCH_ECOSYSTEM_MANIFEST.toml), [upstream-map.toml](upstream-map.toml), [UPSTREAM.md](UPSTREAM.md), [UPSTREAM_SKILLS_LOCK.json](UPSTREAM_SKILLS_LOCK.json)
- **Documentation Site (`docs/`):** [Overview](docs/index.md) | [Architecture](docs/ARCHITECTURE.md) | [Convergence Protocol](docs/CONVERGENCE_PROTOCOL.md) | [Landscape Convergence](docs/LANDSCAPE_CONVERGENCE.md) | [Eval Baseline](docs/EVAL_BASELINE.md) | [Domain Packs](docs/DOMAIN_PACKS.md) | [ADR Catalog (`ADR-0001`..`ADR-0005`)](docs/adr/CATALOG.md)
