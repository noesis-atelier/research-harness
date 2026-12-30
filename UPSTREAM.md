# Upstream Provenance & Verified SPDX Firewall Ledger (`noesis-atelier/research-harness`)

- **Verification Date (UTC):** `2026-12-30`
- **SPDX Policy:** `PERMISSIVE_OSI_ONLY` (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `BSD-2-Clause`, `ISC`, `0BSD`, `MPL-2.0`, `PostgreSQL`, `NCSA`)
- **Machine-Readable Companion:** `upstream-map.toml` & `RESEARCH_ECOSYSTEM_MANIFEST.toml`

Every adopted repository, PyPI package, npm MCP server, DuckDB extension, and Hugging Face model weight below was independently verified live on `2026-12-30` against GitHub REST API (`/license`, `/releases/latest`, `pyproject.toml`), PyPI JSON metadata, and Hugging Face model cards.

---

## 1. Inherited Foundations & Bounded Exceptions

### 1.1 Upstream Repository Pins

| Upstream Repo | Verified Commit SHA | Role |
| :--- | :--- | :--- |
| `seathatflowsinourveins/sota-harness` | `ba5e7e9cfc0f1d0eba76bb9c295fdeec2a5534e9` | Layer-A foundation (`L0`–`L10`: `mise`, `uv`, `just`, `orca`, `dbos`, `mcp`, `agentgateway`, `codebase-memory-mcp`, `xerj`, `opa`, `ast-grep`, `ruff`, `ty`, `gitleaks`, `zizmor`, `actionlint`, `osv-scanner`, `trivy`, `syft`, `inspect-ai`, `promptfoo`, `mlflow`, `zensical`) |
| `noesis-atelier/.github` | `bdc10fc4a8dd3709dfd0ada380cb64e7b2ca760e` | Organization control plane, `ADR-0002` Ecosystem 2 non-trading isolation, and `_tier0-security-gate.yml` (`ZSI` guard) |
| `noesis-atelier/compounding-research` | `7088ef4af866e774fc4a6fe7adc717acb7aade86` | Orthogonal Ecosystem 2 sibling reference (`P1`–`P7`); `paper-qa` stays quarantined there (`litellm` core dep) and is NEVER imported here |

### 1.2 Bounded License Exceptions & Explicit Sidecar Exclusions

- **`just` (`1.60.0`, `CC0-1.0`):** Inherited Layer-A public-domain dedication exception aligned with `sota-harness` `ADR-0001`.
- **`xerj` (`v1.0.0-rc.107`, source `Apache-2.0`):** Inherited Layer-A code/docs index binary exception (source-build fallback documented in `sota-harness` `ADR-0006`).
- **`searxng/searxng` (`AGPL-3.0`) — STRICTLY EXCLUDED FROM CORE REPO:** Never imported, linked, or added to `pyproject.toml`, `uv.lock`, or `osi_allowlist`. Documented solely as an unlinked, disabled-by-default opt-in local sidecar trigger reachable only out-of-process over loopback HTTP via `ihor-sokoliuk/mcp-searxng` (`MIT`, `v2.15.1`).

---

## 2. Disjoint Missing SOTA Research Planes (`R1`–`R5`)

| Plane | GitHub Slug (`owner/repo`) | Package (PyPI / npm / Ext) | Verified SPDX | Verified Version | Disjoint Role & Mandatory Guardrails |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **R1** | `pydantic/pydantic-ai` | `pydantic-ai-slim`, `pydantic-ai-harness`, `pydantic-graph`, `pydantic-evals` | `MIT` | `2.85.0` / Harness `1.1.0` | Typed convergence FSM (`pydantic-graph`), composable sub-agent & Peer capabilities (`pydantic-ai-harness`), trajectory evals (`pydantic-evals`), durable `dbos` integration. **BAN `pydantic-ai-harness[prefect]`.** |
| **R2a** | `brave/brave-search-mcp-server` | `@brave/brave-search-mcp-server` (npm) | `MIT` | `v2.2.0` | Independent non-Google web, news, and NYC local/POI search MCP behind `agentgateway`. |
| **R2a** | `exa-labs/exa-mcp-server` | `exa-mcp-server` (npm) | `MIT` | `v3.7.0` | Neural/semantic web, technical docs, and regulatory notice discovery MCP. |
| **R2a** | `tavily-ai/tavily-mcp` | `tavily-mcp` (npm) | `MIT` | `v0.2.23` | Research-tuned search, clean extract, and domain-map MCP. |
| **R2a** | `parallel-web/search-mcp` | Hosted MCP config | `MIT` | `v0.1.3` | Optional zero-key starter web search & long-excerpt fetch MCP. |
| **R2b** | `scrapy/protego` | `protego` (PyPI) | `BSD-3-Clause` | `0.7.0` | Mandatory pre-fetch RFC 9309 `robots.txt` & `Crawl-delay` compliance gate. |
| **R2b** | `adbar/trafilatura` | `trafilatura` (PyPI) | `Apache-2.0` | `2.4.0` | Primary compliant HTML-to-Markdown/text + publication-date/author extractor (zero stealth deps). |
| **R2c** | `webrecorder/warcio` | `warcio` (PyPI) | `Apache-2.0` | `1.8.2` | Byte-exact ISO 28500 `.warc.gz` archival + SHA-256 digests eliminating link-rot and powering R5 offline replay. |
| **R2d** | `docling-project/docling` + `docling-mcp` | `docling`, `docling-mcp` (PyPI) | `MIT` (Granite V2 `Apache-2.0`) | `2.159.2` / `3.5.1` | Deep-layout PDF/Office/table parsing with page/bounding-box provenance + Apache-2.0 Granite Docling V2 (`500M`/`2B`). **BAN `docling-mcp[smolagents]`.** |
| **R3a** | `google/langextract` | `langextract` (PyPI) | `Apache-2.0` | `1.7.3` | Schema-typed structured fact/metric extraction bound to exact source character offsets (`char_interval`). |
| **R3b** | `KRLabsOrg/LettuceDetect` | `lettucedetect` (PyPI; dep `rag-fact-checker` `0.1.5` `MIT`) | `MIT` (v2 models `Apache-2.0`) | `0.2.3` | Span-level hallucination localization (`contradiction`, `fabricated_reference`, `unsupported_addition`). |
| **R3c** | `huggingface/sentence-transformers` | `sentence-transformers` (PyPI) | `Apache-2.0` | `6.3.0` | Local zero-API-cost CrossEncoder NLI & faithfulness scoring runtime. |
| **R3d** | `trungdong/prov` | `prov` (PyPI) | `MIT` | `3.3.1` | W3C PROV-DM (`PROV-JSON`/`JSON-LD`) lineage tying claims -> `WARC` SHA-256 -> `Docling` bbox -> `LangExtract` char interval. |
| **R4a** | `lancedb/lancedb` | `lancedb` (PyPI) | `Apache-2.0` | **`>=0.42.1`** *(mandatory floor)* | Embedded multimodal vector + Tantivy BM25 + versioned evidence lakehouse with zero-copy Arrow to DuckDB/Polars. Disjoint from L6 `xerj` (code index only). **`>=0.42.1` mandatory for `GHSA-x8v2-vj73-gfwm`.** |
| **R4b** | `cwida/duckpgq-extension` | DuckDB extension (`duckpgq`) | `MIT` | `v0.10.1` | ISO SQL/PGQ property-graph & citation-cycle / `origin_root_id` queries inside existing DuckDB (zero new DB daemon). |
| **R5a** | `UKGovernmentBEIS/inspect_evals` | `inspect-evals` (PyPI) | `MIT` | `0.30.0` | Native `inspect-ai` research suite (`browse_comp`, `simpleqa_verified`, `hle_verified_gold`, `paperbench`, `healthbench`, `pubmedqa`, `sec_qa`). |
| **R5b** | `Ayanami0730/deep_research_bench`, `texttron/BrowseComp-Plus`, `SalesforceAIResearch/LiveResearchBench`, HF `perplexity-ai/draco`, HF `google/deepsearchqa` | Eval harnesses & datasets | `Apache-2.0` / `MIT` | Active 2026 | Long-form RACE+FACT (`deep_research_bench`), sole offline 100K-doc fixed-corpus replay floor (`BrowseComp-Plus` `MIT`), live user tasks (`LiveResearchBench`), negative-weight penalty rubrics (`DRACO`), set-completeness (`DeepSearchQA`). |
| **R5c** | `kevin1024/vcrpy` + `lundberg/respx` | `vcrpy`, `respx` (PyPI) | `MIT` / `BSD-3-Clause` | `10.0.0` / `0.23.1` | Deterministic HTTP / `httpx` / Streamable-HTTP MCP offline CI cassette replay paired with `warcio`. |

---

## 3. Verified Ungated OSI Verification Model Weights

| Model ID (Hugging Face) | Verified SPDX | Plane & Role |
| :--- | :--- | :--- |
| `ibm-granite/granite-docling-v2-500m` / `granite-docling-v2-2b` | `Apache-2.0` | R2d default VLM for layout/table-preserving PDF conversion in `docling`. |
| `KRLabsOrg/lettucedect-v2-mmbert-base` & `lettucedect-v2-qwen-2b` | `Apache-2.0` | R3b fast encoder & structured 3-category/13-subtype span hallucination verifier. |
| `KRLabsOrg/lettucedect-base-modernbert-en-v1` | `MIT` | R3b lightweight English span verification model. |
| `tasksource/ModernBERT-large-nli` | `Apache-2.0` | R3c 8,192-token long-context CrossEncoder for citation entailment & contradiction detection. |
| `vectara/hallucination_evaluation_model` (`HHEM-2.1-Open`) | `Apache-2.0` | R3c fast CPU CI faithfulness scorer (`<600 MB` RAM). |
| `MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli` | `MIT` | R3c high-precision short-span NLI fallback. |

---

## 4. Verified Domain Pack Connectors, OSI MCP Servers & SDKs

All HTTP adapters run strictly inside isolated `connectors/` or disjoint read-only MCP servers (never inside core `src/research_harness/`).

| Domain Pack | GitHub Slug / Endpoint | Verified SPDX | Role & Isolation Rules |
| :--- | :--- | :--- | :--- |
| **`nyc-local-consumer`** | `cyanheads/socrata-mcp-server` OR `npstorey/civic-ai-tools` | `Apache-2.0` / `MIT` | Socrata SODA MCP for NYC Open Data (`43nn-pn8j`, `8vwk-6iz2`, `erm2-nwe9`, `u35m-9t32`, `fudw-fgrp`, `rbx6-tga4`) & ENERGY STAR (pick 1 per session). |
| **`nyc-local-consumer`** | `BetaNYC/nyc-record-mcp` | `MIT` | NYC City Record official notices & hearings MCP. |
| **`nyc-local-consumer`** | `Dthen/ifixit-mcp` | `0BSD` | Non-bulk on-demand iFixit API v2.0 lookup (`IFIXIT_API_KEY` mandatory Jan 1, 2027; CC BY-NC-SA `<=30m` cache). |
| **`nyc-local-consumer`** | `afeld/sodapy`, `MobilityData/gtfs-realtime-bindings` | `MIT`, `Apache-2.0` | Socrata Python SDK and MTA Subway GTFS-RT protobuf decoder. |
| **`tech-incentives`** | `Thel-Consulting/funding-finder-mcp` | `MIT` | Read-only Grants.gov `search2`, NIH RePORTER v2, and NSF Research.gov MCP (avoids broken SBIR 403 endpoint). |
| **`tech-incentives`** | `riemannzeta/patent_mcp_server` | `MIT` | USPTO ODP API v1 patent & office-action MCP (replaces shut-down PatentsView). |
| **`tech-incentives`** | `github/github-mcp-server`, `blazickjp/arxiv-mcp-server` | `MIT`, `Apache-2.0` | Official GitHub MCP and local `uvx` arXiv MCP. |
| **`tech-incentives`** | `cyanheads/openalex-mcp-server` OR `https://mcp.openalex.org/mcp` | `Apache-2.0` / Official | OpenAlex scholarly graph MCP (`OPENALEX_API_KEY` required since Feb 13, 2026). |
| **`tech-incentives`** | `zongmin-yu/semantic-scholar-fastmcp-mcp-server` OR Ai2 Asta (`smaniches/semantic-scholar-mcp` w/ `isolated_uvx=true`) | `MIT` / Official | Semantic Scholar MCP (`isolated_uvx=true` mandatory for `smaniches` due to `mcp<2` conflict). |
| **`tech-incentives`** | `lzinga/us-gov-open-data-mcp`, `J535D165/pyalex`, `lukasschwab/arxiv.py` | `MIT`, `MIT`, `MIT` | Federal open-data MCP and clean Python bibliometric SDKs. |
| **`fda-biomed`** | `genomoncology/biomcp` | `MIT` | Native **Rust** binary MCP spanning openFDA, ClinicalTrials.gov v2, PubMed, Europe PMC (zero Python venv conflicts). |
| **`fda-biomed`** | `cyanheads/{openfda,clinicaltrialsgov,pubmed}-mcp-server`, `navisbio/AACT_clinicaltrials_MCP` | `Apache-2.0`, `MIT` | Modular per-source biomedical MCPs (do not co-attach with BioMCP for overlapping sources). |
| **`fda-biomed`** | `JonasHeinickeBio/pyEuropePMC` (`pyeuropepmc==4.8.2`, **BARE ONLY**) | `MIT` | Europe PMC search & OA full-text XML SDK. **BAN `[agentic]`, `[ui]`, `[all]` extras.** |
| **`macro-public-filings`** | `dgunning/edgartools` (`6.8.0`) OR `cyanheads/secedgar-mcp-server` | `MIT` / `Apache-2.0` | Read-only SEC EDGAR filings (`acceptanceDateTime` PIT). **`edgartools[ai]` MCP MUST run with `isolated_uvx=true` (`mcp<2`).** |
| **`macro-public-filings`** | Official `https://mcp.stlouisfed.org`, `mortada/fredapi`, `nikhilxsunder/fedfred` | Official / `Apache-2.0` / `MIT` | FRED & ALFRED vintage macro series (`realtime_start`/`realtime_end` mandatory for PIT). |
| **`macro-public-filings`** | `khaeru/sdmx` (`sdmx1`), `tgherzog/wbgapi`, `afeld/sodapy` | `Apache-2.0`, `MIT`, `MIT` | BIS SDMX v2, IMF SDMX 3.0, World Bank v2, and CFTC COT Socrata (Fri 15:30 ET release PIT stamp) clients. |

---

## 5. Non-Default Upgrade Triggers (Declared Only — Not Installed by Default)

| Trigger Plane | GitHub Slug | Verified SPDX | Version | Explicit Activation Condition |
| :--- | :--- | :--- | :--- | :--- |
| **R2b†** | `microsoft/playwright-python` | `Apache-2.0` | `1.66.1` | Vanilla zero-impersonation DOM renderer ONLY for JS-only official agency portals (`protego` mandatory; zero stealth plugins). |
| **R2d†** | `xberg-io/xberg` | `MIT` | `1.5.5` | Zero-PyTorch Rust/ONNX bulk extractor (`>500` docs/run or recursive `.zip`/`.tar` regulatory archives) + `xberg mcp`. |
| **R3d†** | `contentauth/c2pa-python` | `MIT OR Apache-2.0` | `0.39.2` | C2PA Content Credentials verification on visual/PDF artifacts. |
| **R4†** | `LadybugDB/ladybug` | `MIT` | `0.24.1` | Embedded Cypher graph successor to archived `kuzudb/kuzu` if DuckPGQ hits scale/Cypher limits. |
| **R4†** | `oxigraph/oxigraph` (`pyoxigraph`) | `MIT OR Apache-2.0` | `0.5.14` | Embedded RDF-star/SPARQL 1.2 store for W3C PROV-O or biomedical ontologies. |
| **R4†** | `pgvector/pgvector` + `apache/age` | `PostgreSQL` / `Apache-2.0` | `1.0.0` / `1.8.0-rc0` | Multi-user scaling inside existing Postgres without adding a new DB server. |
| **R5c†** | `mitmproxy/mitmproxy` | `MIT` | `12.3.2` | Local TLS capture/replay proxy for TypeScript/Go MCP servers during frozen-web evals. |

---

## 6. Consolidated Rejected Candidates Firewall Audit Log

Every item below was audited live on `2026-12-30` and is **explicitly rejected** from `noesis-atelier/research-harness`:

| Rejection Class | Explicitly Rejected Tools / Repos / Benchmarks | Live-Verified Disqualification Reason |
| :--- | :--- | :--- |
| **Banned Core Deps (`langchain` / `langgraph` / `litellm` / `wandb`)** | `bytedance/deer-flow`, `assafelovic/gpt-researcher`, `stanford-oval/storm` (also stale), `SalesforceAIResearch/enterprise-deep-research`, `LearningCircuit/local-deep-research`, `Alibaba-NLP/DeepResearch`, `OpenBMB/UltraRAG`, `Future-House/aviary`, `Future-House/ldp`, `Future-House/paper-qa` (core hub), `vibrantlabsai/ragas`, `BharathxD/ClaimeAI`, `OSU-NLP-Group/HippoRAG`, `topoteretes/cognee`, `scaleapi/researchrubrics` (upstream Python reqs; MIT JSONL data usable standalone) | Pull banned packages in core `pyproject.toml`/`requirements.txt`. |
| **Banned Stealth / Anti-Bot / Scraping** | `unclecode/crawl4ai` (`unclecode-litellm`, `patchright`, `playwright-stealth`), `apify/crawlee-python` (core `impit` Rust browser-impersonation dep + `browserforge`/`apify-fingerprint-datapoints`/`curl-cffi` extras), `D4Vinci/Scrapling`, `JackKuo666/Google-Scholar-MCP-Server`, `openags/paper-search-mcp` (Scholar scraper + Sci-Hub path), `playwright-stealth`, `undetected_chromedriver`, `cloudscraper`, `curl_cffi`, `2captcha`/`capsolver` | Violate zero-scraping, zero-impersonation, and zero-CAPTCHA-bypass compliance invariant. |
| **Non-OSI / AGPL-Commercial / NC-Tainted Licenses** | `firecrawl/firecrawl` (`AGPL-3.0` commercial), `pymupdf/PyMuPDF` (`AGPL-3.0` commercial), `ServiceNow/drbench` (pulls AGPL `pymupdf`), `stefanoamorelli/{sec-edgar-mcp,fred-mcp-server}` (`AGPL-3.0`), `daniel3303/Equibles`, `hanlulong/openecon-data`, `paradedb/paradedb` (`AGPL-3.0`), `openfactcheck` (`AGPL-3.0`), `FalkorDB` (`SSPL-1.0`/`AGPL`), `memgraph` (`BSL-1.1`), `datalab-to/marker`+`surya` (Modified OpenRAIL-M `$5M`/non-compete weights), `opendatalab/MinerU` (non-OSI commercial thresholds), `Liyan06/MiniCheck`/`Bespoke-MiniCheck-7B` (commercial weights), `PatronusAI/lynx` (Llama-3 non-OSI), `imlrz/DeepResearch-Bench-II` (`CC-BY-NC-4.0` `DATA_LICENSE`), `cxcscmu/large-scale-embeddings`/DeepResearchGym (`LicenseRef-MITNC-1.0` "MIT + NO CLAUDE"), `camel-ai/owl`, `HKUDS/Auto-Deep-Research`, `shawndrake2/mcp-bea`, `JackKuo666/ClinicalTrials-MCP-Server`, `Thomas-TyTech/Socrata-MCP` (`license=null`), `PyGithub/PyGithub` (`LGPL-3.0` when MIT official MCP + `gh` exist) | Fail strict permissive OSI SPDX license firewall. |
| **Archived / Dead / `ADR-0002` Trading Bleed** | `langchain-ai/open_deep_research` (archived `2026-08-10`), `kuzudb/kuzu` (archived `2025-10-10`), `jasonwu001t/marketlens-mcp` (embeds Alpaca paper/live broker trading config), `yfinance`, `backtrader`, `vectorbt`, `ta-lib`, `ccxt`, `ib_async`, `quantstats`, `mlfinlab`, `search.patentsview.org` (shut down Mar 20, 2026), `developer.nrel.gov` (expired May 29, 2026), `api.www.sbir.gov` (HTTP 403 Oct–Dec 2026) | Archived/dead upstreams or `ADR-0002` non-trading isolation violations. |
| **Banned Optional Extras** | `pydantic-ai-harness[prefect]`, `docling-mcp[smolagents]`, `pyeuropepmc[agentic]`, `pyeuropepmc[ui]`, `pyeuropepmc[all]` | Transitively pull banned `prefect`, `litellm`, `langchain`, `langgraph`, or `flask` if enabled. |
