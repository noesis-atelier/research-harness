# Architecture

This document defines the multi-repo topology, disjoint `R1`–`R5` technical planes, loopback port allocation, and strict `ADR-0002` isolation boundary for `noesis-atelier/research-harness`. See [ADR-0001](adr/ADR-0001-epistemic-convergence-hub-and-spoke-topology.md) and [ADR-0002](adr/ADR-0002-deterministic-manifest-and-spdx-osi-firewall.md) for the underlying decision records.

## 1. Three-Way Orthogonal Positioning

| Repository | Layer / Ecosystem | Primary Ownership | Non-Overlap Boundary |
| :--- | :--- | :--- | :--- |
| `seathatflowsinourveins/sota-harness` | Layer-A (`L0`–`L10`) | Pure domain-neutral toolchain (`mise`, `uv`, `just`, `prek`), MCP/worker parity, OPA/security CI, Frontier Triad | `0` prod LOC, `10/10` ADRs; consumed read-only via pinned SHA `ba5e7e9c` |
| `noesis-atelier/compounding-research` | Ecosystem 2 (`P1`–`P7`) | Executable objective-function optimization and evolutionary code research | Saturated `1,200` LOC budget; `paper-qa` (`litellm`) stays quarantined there |
| `noesis-atelier/research-harness` | Ecosystem 2 (`R1`–`R5`) | Multi-source epistemic research convergence hub, compliant API adapters, claim-graph verification, OPA verdict gates | `<= 900` prod LOC (`<= 250`/mod), `1..8` ADRs, strictly non-trading |

## 2. Disjoint SOTA Research Planes (`R1`–`R5`)

Each plane fills a verified capability gap left open by `L0`–`L10` and `P1`–`P7`, using strictly permissive OSI dependencies recorded in `upstream-map.toml` and `UPSTREAM.md`:

```mermaid
flowchart LR
  U["brief.toml + topic-pack.toml"] --> R1["R1: Orchestration\npydantic-ai-harness + pydantic-graph + dbos"]
  R1 --> R2["R2: Discovery, Fetch & Docs\nBrave/Exa/Tavily/Parallel MCPs\nprotego + trafilatura + warcio + docling"]
  R2 --> R4["R4: Evidence & Citation Graph\nlancedb >= 0.42.1 + duckdb + duckpgq + polars"]
  R2 --> R3["R3: Grounding & Provenance\nlangextract + lettucedetect + ModernBERT-NLI + prov"]
  R3 --> R4
  R4 --> OPA["Fail-Closed Policy Oracle\npolicy/convergence_gate.rego (opa 1.23.3)"]
  R5["R5: Offline Evals & Replay\ninspect-evals + BrowseComp-Plus + vcrpy + respx"] -.-> R1
  OPA --> V["convergence_verdict.json\n(SHA-256 chain)"]
```

- **Plane `R1` (Typed Orchestration & Durability):** `pydantic-ai-slim>=2.84.0`, bare `pydantic-ai-harness>=1.0.0` (`[prefect]` extra banned), `pydantic-graph>=2.84.0`, and `dbos>=3.9.0`.
- **Plane `R2` (Compliant Discovery, Fetch, Archival & Deep PDF):** MIT search MCPs (`brave-search-mcp-server`, `exa-mcp-server`, `tavily-mcp`, `parallel-web/search-mcp`), `protego>=0.7.0` (RFC 9309 `robots.txt`), `trafilatura>=2.4.0` (clean HTML extraction), `warcio>=1.8.2` (ISO 28500 `.warc.gz`), and `docling>=2.159.1` + bare `docling-mcp>=3.5.1` (`[smolagents]` extra banned) with Apache-2.0 Granite Docling V2 weights. `searxng` (`AGPL-3.0`) is strictly excluded from core.
- **Plane `R3` (Grounding, Hallucination Localization & Provenance):** `langextract>=1.7.3` (character offsets), `lettucedetect>=0.2.3` (span-level hallucination detection with Apache-2.0/MIT v2 weights), `sentence-transformers>=6.3.0` (local ungated `ModernBERT-large-nli` & `HHEM-2.1-Open`), and `prov>=3.3.1` (W3C PROV-DM lineage).
- **Plane `R4` (Multimodal Evidence Lakehouse & Citation Graph):** `lancedb>=0.42.1` (mandatory security floor patching `GHSA-x8v2-vj73-gfwm`, strictly scoped to per-campaign research corpora and disjoint from `L6` `xerj` code indexing) + `duckdb>=2.0.1` with `cwida/duckpgq-extension` (`v0.10.1`) for ISO SQL/PGQ provenance-root cycle checks + `polars>=2.1.0`.
- **Plane `R5` (Research Benchmarks & Deterministic Replay):** `inspect-evals>=0.30.0`, `pydantic-evals>=2.84.0`, `vcrpy>=10.0.0`, `respx>=0.23.1`, and OSI-clean benchmark floors (`BrowseComp-Plus`, `deep_research_bench`, `LiveResearchBench`, `DRACO`, `DeepSearchQA`).

## 3. Hub + Private Vault + Split-Ready Spoke Topology

| Wave | Repository | Visibility & CI Policy | Role |
| :--- | :--- | :--- | :--- |
| **Wave 1 (Hub)** | `noesis-atelier/research-harness` | Tier-1 `PUBLIC` (free unlimited CI, `protect-main`, `_tier0-security-gate.yml`) | Core engine (`<= 900` LOC), `connectors/`, `policy/*.rego`, `rules/`, `evals/`, all 5 built-in packs, deterministic `RESEARCH_ECOSYSTEM_MANIFEST.toml` + `.lock.json`. |
| **Wave 1 (Vault)** | `noesis-atelier/research-vault` | Tier-2 `PRIVATE` (**GitHub Actions DISABLED** -> `0` private CI burn; local `prek` + `gitleaks` + `just check`) | Personal & confidential campaigns (`campaigns/<domain>/<slug>/` 6-artifact bundles), NYC shortlists, private incentive/tax models. Linked locally via `.gitignore`'d `.research-vault.local.toml`. |
| **Wave 2 (Spoke Target)** | `noesis-atelier/research-pack-biomed` | Tier-1 `PUBLIC` (split-ready on Criteria `C2` + `C3`) | Pre-declared promotion target for `fda-biomed` once fixture volume (`> 5 MB`) or FDA API churn warrants an independent spoke pinned by 40-char `commit_sha` + `pack_manifest_sha256`. |
| **Wave 2 (Spoke Target)** | `noesis-atelier/research-pack-macro-filings` | Tier-1 `PUBLIC` (split-ready on Criteria `C3` + `C4`) | Pre-declared promotion target for `macro-public-filings` (strictly read-only public economic & SEC/agency filings, `ADR-0002` non-trading). |

## 4. Loopback Network & Port Allocation (`OFFSET=300`)

All local services bind strictly to `127.0.0.1` or `::1` with zero wildcard (`0.0.0.0`) binds and non-colliding `OFFSET=300` ports relative to `sota-harness` (`0`) and `compounding-research` (`50`):

| Service | Host Bind | Port | Notes |
| :--- | :--- | :--- | :--- |
| **Zensical Docs Preview** | `127.0.0.1` | `8310` | Local docs preview (`font = false`, strict offline) |
| **MLflow Tracking UI** | `127.0.0.1` | `5350` | Campaign metrics, judge version pins, artifact lineage |
| **Inspect AI Viewer** | `127.0.0.1` | `7875` | Offline replay & benchmark trajectory inspection |
| **Marimo Workbench** | `127.0.0.1` | `3018` | Reactive analysis of DuckDB / LanceDB evidence |
| **Shared `xerj` Code Index** | `127.0.0.1` | `9200` | Shared daemon scoped via `--prefix research-harness` |
| **Ollama Local Embeddings** | `127.0.0.1` | `11434` | `embeddinggemma-2:740m` local embedding endpoint only |

## 5. `ADR-0002` Non-Trading Isolation & Code Boundaries

1. **Unconditional `MAC_BROKER_PORTS=0`:** Enforced across every domain, pack, test, and OPA verdict (`policy/convergence_gate.rego`, `policy/harness_invariants.rego`). Broker and debug ports (`4001`, `4002`, `7496`, `7497`, `8796`, `8798`, `9223`) are globally forbidden.
2. **Strictly Outside Active Trading Practice:** Active trading workflows, order routing, brokerage SDKs (`ib_async`, `ccxt`, Alpaca, `yfinance`, `backtrader`, `vectorbt`, `ta-lib`), and trading execution repositories live strictly outside `noesis-atelier/research-harness`.
3. **Zero Self-Invention (`ZSI`) Adapter Split:** Direct HTTP/REST/SODA/SDMX calls execute strictly inside isolated `connectors/` adapters or disjoint MCP servers — NEVER inside core `src/research_harness/` orchestration modules (`ast-grep` rule `no-raw-http-in-core`). Direct imports of web servers (`fastapi`, `flask`, `starlette`, `uvicorn`, `http.server`) are forbidden everywhere in repo Python files (`no-custom-dashboard-server`), while leaving legitimate transitive dependencies of `mcp`/`mlflow-skinny`/`inspect-ai` unobstructed in `uv.lock`.

Next: [Convergence Protocol](CONVERGENCE_PROTOCOL.md) | [Domain Packs](DOMAIN_PACKS.md) | [ADR Catalog](adr/CATALOG.md).
