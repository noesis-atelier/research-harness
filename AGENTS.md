# Research Convergence Harness (`noesis-atelier/research-harness`)

Canonical AAIF SSOT across 7 runtimes (Antigravity, Codex, Claude Code via `CLAUDE.md`, Gemini CLI via `GEMINI.md`, OpenCode, Orca `1.4.319`, `pi`).

## Core Rules
- **Isolation (`ADR-0002`):** Ecosystem 2 non-trading ONLY (`MAC_BROKER_PORTS=0`, forbidden ports `4001/4002/7496/7497/8796/8798/9223`). Active trading lives strictly outside this repo. Private campaigns live in Tier-2 `research-vault` (`Actions=OFF`), never here.
- **Compliance & SPDX Firewall:** Official APIs, open data, and OSI MCPs only (zero scraping/impersonation/CAPTCHA bypass). Permissive OSI allowlist in `upstream-map.toml` (bounded exceptions: `just`, `xerj`; `searxng` excluded from core).
- **Budgets & Packs:** Keep `AGENTS.md <= 45L / <= 1,600c`, `src/research_harness/ <= 900` LOC (`<= 250`/mod), `1..8` MADR 4.0 ADRs, 5 built-in packs (`<= 200` LOC each). Seal with `just seal`; pass `just check`.
- **Review & Breaker (`REVIEW.md`):** Opposite-family cold-start blind review (`P0=0 & P1=0`, `max_fix_rounds=2`, `gemini-helium` barred) and blind skeptic on every run.
- **Parity:** `6/6` stdio MCP (`codebase-memory`, `xerj :9200`), `3/3` workers (`just sync-workers`), loopback `127.0.0.1` (`OFFSET=300`).

## Commands
```bash
just arm                       # R1-R5 + vault + doctor
just start-topic <d> <s> "<q>" # init+MCP+OPA+index
just check                     # all gates + pytest
just seal                      # seal manifest lock
prek run --all-files           # pre-commit parity
```
