---
status: accepted
date: 2026-12-30
scope: manifests-and-spdx-firewall
---

# ADR-0002: Deterministic Ecosystem Manifest and Permissive OSI SPDX Firewall

## Context and Problem Statement

Live December 2026 audits across 65+ deep-research repositories, 38+ PyPI packages, and 7 Hugging Face model cards exposed pervasive hidden supply-chain traps:

1. Headline deep-research frameworks (`deer-flow`, `gpt-researcher`, `storm`, `enterprise-deep-research`, `ragas`, `cognee`, `HippoRAG`, `paper-qa`) hard-require banned orchestrators/wrappers (`langchain`, `langgraph`, `litellm`).
2. Popular Python crawlers pull stealth or browser-impersonation libraries into core dependencies (`crawl4ai` -> `unclecode-litellm` + `patchright` + `playwright-stealth`; `crawlee-python` -> core `impit` Rust browser-impersonation + `browserforge`/`curl-cffi`; `Scrapling` -> anti-bot/CAPTCHA evasion).
3. Several widely cited PDF parsers, graph stores, and evaluation benchmarks carry AGPL-commercial, source-available, or non-commercial (`NC`) taint (`PyMuPDF`, `Firecrawl`, `DRBench`, `Marker`/`Surya` Modified OpenRAIL-M, `MinerU` custom license, `DeepResearch-Bench-II` `CC-BY-NC-4.0`, `DeepResearchGym` `LicenseRef-MITNC-1.0`, `MiniCheck-7B` commercial weights).
4. Even clean permissive libraries can hide poisoned optional extras (`pydantic-ai-harness[prefect]`, `docling-mcp[smolagents]`, `pyeuropepmc[agentic|ui|all]`) or vulnerable floors (`lancedb<=0.40.0` `GHSA-x8v2-vj73-gfwm`).
5. Conversely, banning `fastapi`, `flask`, or `starlette` inside `uv.lock` deadlocks CI because clean core winners (`mcp==2.4.1`, `mlflow-skinny==3.19.0`, `inspect-ai>=0.3.298`) transitively depend on them.

## Considered Options

- **Option 1 (Chosen): Deterministic Manifest Sealing + Permissive OSI SPDX Firewall + Separate Direct-Import Guard** — Pin every invariant in `RESEARCH_ECOSYSTEM_MANIFEST.toml` + `upstream-map.toml`, seal tracked contract digests into `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` (`just seal`), restrict core dependencies to permissive OSI licenses (`AGPL-3.0` excluded from core), enforce `banned_packages`/`banned_extras`/`security_floors` against `uv.lock`, and enforce `banned_direct_imports` (`fastapi`/`flask`/`starlette`/`uvicorn`/`http.server`) strictly via `ast-grep`.
- **Option 2: Broad `uv.lock` Ban Including `fastapi`/`starlette` or Allowing `AGPL-3.0` in Core** — Rejected: banning transitive ASGI deps breaks `mcp` and `inspect-ai`, while allowing `AGPL-3.0` core dependencies weakens the permissive OSI boundary across public hub and downstream packages.

## Decision Outcome

1. **Two-File Canonical Specification + Deterministic Lock:**
   - `RESEARCH_ECOSYSTEM_MANIFEST.toml` (`research.ecosystem-manifest.v1`) declares hub metadata, upstream pins, LOC/ADR/`AGENTS.md` caps, Frontier Triad eligibility, loopback `OFFSET=300` ports, Wave-1 `research-vault` link conventions, all 5 built-in packs, and Wave-2 split-ready spoke targets.
   - `upstream-map.toml` (`studio.upstream-map.v1`) declares `osi_allowlist` (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `BSD-2-Clause`, `ISC`, `0BSD`, `MPL-2.0`, `PostgreSQL`, `NCSA`), `banned_licenses`, `banned_packages`, `banned_direct_imports`, `banned_extras`, `security_floors = { lancedb = ">=0.42.1" }`, locked `[toolchain]` versions (matching `mise.toml` `7d` cooldown), and disjoint `R1`–`R5` + domain pack clients.
   - `just seal` generates deterministic, key-sorted `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` hashing tracked contracts, packs, policies, rules, and docs; `just check` fails closed on any drift.
2. **Bounded License Exceptions & Explicit Sidecar Exclusion:**
   - Only the two inherited Layer-A exceptions are allowed (`just` `CC0-1.0` per `sota-harness` ADR-0001; `xerj` prebuilt binary source-build fallback per `sota-harness` ADR-0006).
   - `searxng` (`AGPL-3.0`) is **strictly excluded** from this repository (never in `pyproject.toml`, `uv.lock`, or `osi_allowlist`) and documented solely as an unlinked, disabled-by-default opt-in local trigger.
3. **Separated Transitive vs. Direct Web-Server Enforcement:**
   - `banned_packages` (checked against `uv.lock` by `manifest.py` and `policy/harness_invariants.rego`) omits `fastapi`, `flask`, and `starlette` so `mcp`, `mlflow-skinny`, and `inspect-ai` resolve cleanly.
   - `banned_direct_imports` (`fastapi`, `flask`, `starlette`, `uvicorn`, `http.server`) is enforced strictly on repository Python files via `ast-grep` (`no-custom-dashboard-server`), preventing self-invented web servers without false-positive lockfile deadlocks.
4. **Extra Hygiene & Security Floors:**
   - `banned_extras` blocks `pydantic-ai-harness[prefect]`, `docling-mcp[smolagents]`, and `pyeuropepmc[agentic|ui|all]`.
   - `lancedb>=0.42.1` is enforced as a hard minimum version to remediate `GHSA-x8v2-vj73-gfwm`.

## Consequences

- **Positive:** 100% deterministic supply-chain and SPDX enforcement verified offline by `manifest.py`, `opa`, `ast-grep`, `osv-scanner`, and `syft`; zero CI lockfile deadlocks; full human-readable provenance ledger in `UPSTREAM.md`.
- **Trade-offs:** Any contract, pack, policy, or doc edit requires re-running `just seal` before merge so `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` stays bit-exact.

## Primary-Source Evidence

- Live PyPI, GitHub `/license`, `pyproject.toml`, and Hugging Face audits performed `2026-12-30` UTC (recorded with exact versions and rejection reasons in `UPSTREAM.md` and `upstream-map.toml`).
- `GHSA-x8v2-vj73-gfwm` (`lancedb<=0.40.0` arbitrary code execution floor `>=0.42.1`) aligned with `seathatflowsinourveins/sota-harness` ADR-0006.
- Related decisions: [ADR-0001](ADR-0001-epistemic-convergence-hub-and-spoke-topology.md), [ADR-0004](ADR-0004-compliant-primary-source-connectors-and-adr0002-isolation.md).
