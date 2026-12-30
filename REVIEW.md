# REVIEW.md — Independent Opposite-Family Blind Review Contract

Every pull request merging into `main` must pass:

1. **Hosted CI:** `100%` green checks across `ci.yml` and `tier0-security.yml` (including ZSI guard, OPA tests, live OPA invariant evaluation, `ast-grep`, `gitleaks`, `zizmor`, `actionlint`, `osv-scanner`, `zensical build --clean --strict`, `verify-manifest`, `validate-pack --all`, and `pytest`).
2. **Opposite-Family Cold-Start Blind Review:**
   - `author_family != reviewer_family` across the December 2026 Frontier Triad (`RESEARCH_ECOSYSTEM_MANIFEST.toml`):
     - Anthropic (`claude-opus-5-6`, `claude-sonnet-5-6`)
     - OpenAI (`gpt-6.3-astra`)
     - Google (`gemini-4-neon`, `gemini-4-carbon`, `gemini-4-hydrogen`)
   - `gemini-helium` is approved for focused executor tasks only and is **ineligible** as a PR reviewer, Citation-Verifier, Red-Team Skeptic, or Convergence Arbiter; its verdict does not count. `embeddinggemma-2:740m` is local-embedding-only and ineligible for all review roles.
   - `same_family_waiver_permitted = false`.
   - `cold_start_required = true`: the reviewer operates in a fresh cold-start session without the author's chain-of-thought or scratchpad.
   - If more than one model family authored the PR, the reviewer's family must differ from every authoring family.
   - Exact final head SHA reviewed read-only against a freshly fetched `refs/remotes/origin/main` (never a stale local `main` or ambiguous short `origin/main`). Before any review, `git rev-parse HEAD` must match the PR's final head SHA.
   - The verdict is posted as a PR comment before merge and MUST start with:
     `Reviewer: <family> <model slug> <effort> | Author: <every author family and model slug> | Head: <full SHA> | P0=<n> P1=<n>`
     (verified by `policy/review_receipt.rego`). A review without this exact header does not count.
   - Exit criterion: `P0 = 0 AND P1 = 0`.
3. **Hard 2-Round Fix Circuit Breaker:**
   - `max_fix_rounds = 2` for the entire PR (and for any epistemic campaign repair loop), regardless of whether blockers change across rounds.
   - The initial review is Round 0 (not a fix round). Each push responding to failed review or CI consumes 1 fix round.
   - If review or CI still fails after Fix Round 2, STOP immediately, record the exact blocker honestly, and escalate to the repository owner rather than looping.
   - A PR replacing a closed PR MUST declare `Replaces #<N>` and inherits its open `P0`/`P1` findings and fix-round count unless the replacement removes the contested design (verified by the first reviewer).
4. **Merge Mode:**
   - `--squash --delete-branch` only (never `--admin`, never `--no-verify`, never force-push to `main`).

## Adversarial Focus Checklist

- **Small-Core & Pure-Upstream Discipline:** Integrate verified permissive-OSI upstream frameworks (`R1`–`R5`, `L0`–`L10`) directly rather than wrapping or reimplementing them. Keep `src/research_harness/ <= 900` total LOC (`<= 250` LOC/module), `AGENTS.md <= 45` lines and `<= 1,600` chars (`0` HTML comments), `docs/adr/ADR-*.md` bounded to `1..8` MADR 4.0 ADRs, and every built-in `packs/*/topic-pack.toml <= 200` LOC.
- **Permissive OSI SPDX Firewall (`upstream-map.toml`):** Reject `AGPL-3.0`, `BUSL-1.1`, `BSL-1.0`/`1.1`, `Elastic-2.0`, `SSPL-1.0`, `CC-BY-NC-*`, `LicenseRef-MITNC-1.0`, `NOASSERTION`, and `NONE` in core linked dependencies. The ONLY allowed exceptions are the two inherited Layer-A exceptions (`just` `CC0-1.0`, `xerj` prebuilt binary fallback). `searxng` (`AGPL-3.0`) remains strictly excluded from this repository.
- **Zero Banned Packages, Extras & Security Regressions:** Enforce `banned_packages` against `uv.lock`, `banned_direct_imports` (`fastapi`, `flask`, `starlette`, `uvicorn`, `http.server`) via `ast-grep`, `banned_extras` (`pydantic-ai-harness[prefect]`, `docling-mcp[smolagents]`, `pyeuropepmc[agentic|ui|all]`), and mandatory security floor `lancedb>=0.42.1` (`GHSA-x8v2-vj73-gfwm`).
- **Strict `ADR-0002` Ecosystem 2 Non-Trading Isolation:** Assert `MAC_BROKER_PORTS=0` unconditionally across all domains, packs, tests, and verdicts. Zero broker ports (`4001`, `4002`, `7496`, `7497`, `8796`, `8798`, `9223`), zero broker SDKs, zero active trading execution or direct coupling to trading repositories.
- **Loopback & Credential Hygiene:** Loopback binds (`127.0.0.1`, `::1`) only (`OFFSET=300`); zero `0.0.0.0` wildcard binds, zero inline secrets, tokens, emails, or host-specific home-path literals. Every credential MUST use `$ENV_VAR` indirection.
- **Lockstep Integrity:** Any pin, port, pack ID, enum, model slug, or gate threshold changed in one file MUST stay synchronized across `RESEARCH_ECOSYSTEM_MANIFEST.toml`, `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` (`just seal`), `upstream-map.toml`, `mise.toml`, `pyproject.toml`, `policy/*.rego`, `rules/`, `docs/`, and `.github/workflows/`.

## Epistemic Pack & Connector Audit Checklist

Review every PR touching `packs/`, `connectors/`, `policy/`, or `evals/` against these mandatory checks:

1. **Live Primary-Source Endpoint Verification:** Verify every official API URL, Socrata 4x4 dataset ID, rate limit, auth mode, and pagination rule against live primary documentation; reject dead 2026 endpoints (`search.patentsview.org`, `developer.nrel.gov`, degraded `api.www.sbir.gov` JSON).
2. **Zero Scraping / Zero Impersonation / Zero CAPTCHA Bypass:** Verify `allow_html_scraping = false`, `allow_captcha_bypass = false`, `honor_robots_txt = true` (`protego`), and `archive_warc = true` (`warcio`). Reject `crawlee`, `impit`, `browserforge`, `crawl4ai`, `patchright`, `playwright-stealth`, `scrapling`, `curl_cffi`, `undetected_chromedriver`, and CAPTCHA solvers.
3. **Connector Layer Separation:** Verify direct HTTP/REST/SODA/SDMX calls live strictly inside `connectors/` or isolated MCP servers — never inside core `src/research_harness/` orchestration modules.
4. **MCP Disjointness & `mcp<2` Process Isolation:** Verify every `[[mcp_servers]]` entry carries a verified permissive OSI SPDX license, `read_only = true`, disjoint `owns_sources` (no duplicate source ownership), and `isolated_uvx = true` for any server pinning `mcp<2` (e.g., `edgartools[ai]`, `smaniches/semantic-scholar-mcp`).
5. **PIT & Freshness Integrity:** Verify `freshness_ttl_hours` is explicit and realistic (sub-day where needed), and when `domain == "macro-public-filings"` or `requires_pit == true`, verify strict Point-in-Time timestamps (`acceptanceDateTime`, ALFRED `realtime_end`, CFTC Friday 15:30 ET release) with zero lookahead leakage.
6. **Public/Private Vault Separation:** Verify ZERO personal research dossiers, watchlists, private tax models, `.research-vault.local.toml` files, or PII from Tier-2 `noesis-atelier/research-vault` leak into this Tier-1 `PUBLIC` repository.
7. **Deterministic Sealing & Strict Docs:** Verify `just seal` produces a clean `RESEARCH_ECOSYSTEM_MANIFEST.lock.json`, `zensical build --clean --strict` passes with zero broken links, and `opa test --fail-on-empty policy -v` passes with zero warnings.

## Severity

Report every finding with severity (`P0`, `P1`, `P2`), `file:line`, and a reproducible failure mode. Choose the higher severity when in doubt.

- **`P0` (Hard Blocker):** Leaked secret/token/PII, private-vault data leak into Tier-1 public repo, `MAC_BROKER_PORTS != 0` or broker/trading bleed, scraping/CAPTCHA/impersonation bypass, PIT lookahead violation in `macro-public-filings` / `requires_pit` flows, fabricated citation or broken SHA-256 chain in golden fixtures, or non-OSI/AGPL dependency in core `uv.lock`.
- **`P1` (Convergence / Merge Blocker):** Any violation of the Adversarial Focus Checklist or Epistemic Pack & Connector Audit Checklist; a weakened or bypassed CI/OPA/`ast-grep` gate; a banned extra or `lancedb<0.42.1`; a lockstep mismatch across manifests/packs/policies/docs; a broken config, dead 2026 API URL, or reproducible bug; or a false claim a maintainer could act on.
- **`P2` (Advisory / Non-Blocking):** Minor wording precision, non-behavioral clarity improvements, or optional enrichment suggestions.

## Skip / Low-Value Noise

Never hides a `P0` or `P1`, and never overrides the checklists above:
- Routine formatting or lint issues already enforced by CI (`ruff`, `ty`, `actionlint`).
- Routine `uv.lock` / `mise.lock` resolution updates (STILL flag hand edits, unexpected URL/digest changes on unchanged versions, or new banned/non-OSI packages).
- Intentional negative test fixtures inside `tests/`, `policy/*_test.rego`, and `tests/ast-grep/`.
- Existing use of the two recorded Layer-A `license_exceptions` (`just`, `xerj`).
