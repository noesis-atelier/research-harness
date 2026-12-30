---
status: accepted
date: 2026-12-30
scope: topic-isolation-landscape-and-sota-governance
---

# ADR-0005: Per-Topic Isolation, Landscape Convergence, and Continuous SOTA Governance

## Context and Problem Statement

Moving `noesis-atelier/research-harness` from single-run verification to continuous multi-domain **Landscape Convergence** across everyday local/consumer decisions, tech & incentives, FDA/biomed reviews, read-only public macro filings, and arbitrary custom topics exposes five operational gaps:

1. **Cross-Topic State Contamination & Public-Hub Leak Risk:** Running multiple investigations in shared directories mixes `.warc.gz` archives, LanceDB vector indices, DuckDB tables, `codebase-memory` caches, and `xerj` prefixes, while risking accidental commits of personal queries or local `.mcp.local.json` files into the public `research-harness` hub.
2. **Silent Exclusion Bias in Landscape Surveys:** Standard claim graphs track accepted claims (`claim_graph.json`) and conflicts (`contradictions.json`), but do not enforce a machine-readable audit ledger of disqualified alternatives (recalled products, ineligible grants, retracted trials, or Pareto-dominated options).
3. **Core Budget vs. True Upstream Runtime Delegation:** `src/research_harness/` is capped strictly at `<= 900` total LOC (`<= 250`/module) with `no-raw-http-in-core`, yet operators need real, non-toy workflows delegating to installed permissive-OSI R1–R5 libraries (`protego`, `trafilatura`, `warcio`, `docling`, `langextract`, `lettucedetect`, `lancedb>=0.42.1`, `duckdb`, `prov`, `inspect-ai`, `promptfoo`) plus a single-command `just doctor` runtime audit.
4. **Upstream Dependency, SPDX & API Sunset Drift:** Static one-time audits decay rapidly as PyPI packages publish CVEs, transitive licenses change, or agency APIs sunset (e.g., iFixit v2.0 keyless cutoff on `2027-01-01`).
5. **Dependabot Lockfile Friction:** Hashing `uv.lock` directly inside `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` causes every routine cooled Dependabot PR (such as `docling 2.159.1 -> 2.159.2`) to fail CI with `RESEARCH_ECOSYSTEM_MANIFEST.lock.json is out of date`, even when `uv.lock` passes `audit_uv_lock()`, `uv lock --check`, and `osv-scanner`.

## Considered Options

- **Option 1 (Chosen): Per-Topic Isolated Workspaces + OPA `topic_isolation.rego` + Mandatory `rejected_log.json` + Thin `connectors/` Adapters + Weekly `sota-radar.yml` + Dependabot-Safe Lock Policy** — Standardize `research.topic-workspace.v1` across the public hub blueprint (`topics/_template/`), gitignored local workspaces, Tier-2 private `research-vault/topics/<domain>/<slug>/`, and `chmod 0700` air-gapped topics; enforce isolation fail-closed via OPA; formalize `landscape/rejected_log.json`; place thin upstream adapters in `connectors/` (keeping `src/research_harness/ <= 900` LOC); automate weekly CycloneDX SBOM/SPDX/deprecation checks in `.github/workflows/sota-radar.yml`; and exclude `uv.lock` from static file-hash sealing while keeping mandatory live `audit_uv_lock()` + `uv lock --check` + `osv-scanner`.
- **Option 2: Shared Hub Workspace Directory + Expanding `src/research_harness/` + Static `uv.lock` Hash Seal** — Rejected: risks cross-topic corpus bleed and public git leaks, violates the `<= 900` core LOC cap and `no-raw-http-in-core` boundary, omits auditable candidate disqualifications, and permanently breaks automated Dependabot dependency hygiene PRs.

## Decision Outcome

Adopt the five-part architecture documented in [Landscape Convergence Practice](../LANDSCAPE_CONVERGENCE.md) and [Eval Baseline](../EVAL_BASELINE.md):

1. **Per-Project Isolated `topics/` Workspaces & OPA `policy/topic_isolation.rego`:**
   - Standardize `topic.toml` (`schema_version = "research.topic-workspace.v1"`), declared in `RESEARCH_ECOSYSTEM_MANIFEST.toml` `[topic_isolation]`, with three explicit isolation modes: `local_isolated` (gitignored in the public hub; ONLY `topics/README.md` and `topics/_template/**` are tracked), `vault_private` (auto-routed to Tier-2 private `noesis-atelier/research-vault/topics/<domain>/<slug>/`, `Actions=OFF`), and `airgapped_chmod_700` (`chmod 0700`, `git_remotes_allowed = 0`).
   - Isolate every storage surface per topic: relative-only `[paths]` (`evidence/{warc,lancedb,duckdb/landscape.duckdb}`, `.cache/cbm`, `runs/`, `landscape/`), unique loopback `XERJ_PREFIX` (`rh-topic-<slug>` / `rv-topic-<slug>` on `http://127.0.0.1:9200`, never `"research-harness"`), and gitignored per-topic `.mcp.local.json` (`${ENV_VAR}` placeholders only, `uvx --isolated` for `mcp<2` servers).
   - Enforce all invariants fail-closed via `policy/topic_isolation.rego` (`package research.topic_isolation`, `default allow := false`), including unconditional `ecosystem_boundary == "ecosystem2-non-trading"`, `mac_broker_ports == 0`, `zero_scraping_bypass == true`, zero traversal/symlinks/inline secrets, `tracked_in_public_hub == false` for non-templates, and `mode_octal == "0700"` + `git_remotes_count == 0` for air-gapped topics.
2. **Mandatory `landscape/rejected_log.json` Disqualification Ledger:**
   - Require `landscape/rejected_log.json` (`schema_version = "research.landscape-rejected-log.v1"`) in every topic workspace (`topics/_template/landscape/rejected_log.json` sealed in the manifest lock) recording `candidate_id`, `name`, `category`, `rejection_class`, `primary_source_url`, `evidence_id`, `reason`, and `verified_at_utc`, indexed into each topic's DuckDB `rejected_candidates` table and audited by `just audit-topic`.
3. **Thin Upstream-Aligned `connectors/` Adapters (Preserving `src/research_harness/ <= 900` LOC):**
   - Add three bounded adapter modules under `connectors/` (registered explicitly in `.github/workflows/tier0-security.yml` `zsi-allowed-scripts` for exact `12/12` non-test `.py` parity):
     - `connectors/topic_workspace.py` (`init`, `render-mcp`, `verify` against `policy/topic_isolation.rego`).
     - `connectors/landscape_pipeline.py` (`doctor`, compliant `.warc.gz` archival via `warcio`, isolated DuckDB + LanceDB `>=0.42.1` + W3C `prov` indexing, and full convergence/OPA auditing).
     - `connectors/sota_radar.py` (SBOM/SPDX/CVE/security-floor/API-deprecation auditor).
   - Core `src/research_harness/` remains strictly `<= 900` total LOC (`<= 250`/module) with zero direct HTTP or banned-server imports.
4. **Weekly `sota-radar.yml` CycloneDX SBOM, SPDX & Deprecation Proof:**
   - Add `.github/workflows/sota-radar.yml` scheduled weekly (`cron: "0 6 * * 1"`), manually dispatchable (`workflow_dispatch`), and triggered on PRs touching `upstream-map.toml`, `RESEARCH_ECOSYSTEM_MANIFEST.toml`, `pyproject.toml`, `uv.lock`, or `packs/**`.
   - Generates a CycloneDX SBOM via `syft`, runs `connectors.sota_radar --root . --sbom research-harness-sbom.cdx.json` and `connectors.landscape_pipeline doctor --root .`, and uses 40-char SHA-pinned actions verified clean by `actionlint` and `zizmor --offline --strict-collection --persona=pedantic`.
5. **Dependabot-Safe Manifest Lock Policy:**
   - Remove `"uv.lock"` from `TRACKED_PATTERNS` in `src/research_harness/manifest.py` so automated cooled Dependabot updates do not trigger false-positive `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` drift, while adding `topics/_template/{topic.toml,brief.toml,landscape/rejected_log.json}` to `TRACKED_PATTERNS` so blueprint drift fails closed.
   - Keep `audit_uv_lock()` mandatory on every `verify_manifest()` call alongside `uv lock --check`, `osv-scanner`, and `sota-radar.yml` so banned packages, banned extras, SPDX regressions, and security-floor violations (`lancedb>=0.42.1`, `python-dotenv>=1.2.2`) still fail CI immediately.

## Consequences

- **Positive:** Complete per-project epistemic and storage isolation across local, private vault, and `0700` air-gapped topics; transparent disqualification provenance via `rejected_log.json`; real upstream-library execution without breaching the `<= 900` core LOC cap; continuous automated SBOM/SPDX/API-sunset governance; and green, zero-friction Dependabot security/dependency updates.
- **Trade-offs:** Every new landscape topic runs an explicit `just init-topic` -> `just render-mcp` -> `just verify-topic` setup sequence, and `tier0-security.yml` `zsi-allowed-scripts` expands cleanly from `9` to `12` audited non-test Python files.

## Primary-Source Evidence

- Enforced across `policy/topic_isolation.rego`, `policy/topic_isolation_test.rego`, `src/research_harness/manifest.py`, `connectors/{topic_workspace,landscape_pipeline,sota_radar}.py`, `.github/workflows/{sota-radar,ci,tier0-security}.yml`, `RESEARCH_ECOSYSTEM_MANIFEST.toml`, and `evals/inspect_convergence_eval.py` (4-state offline deterministic replay baseline).
- Companion vault parity maintained in Tier-2 private `noesis-atelier/research-vault` (`topics/_template/`, `VAULT_MANIFEST.toml`, `just check-topics`, `0` `.github/workflows/`).
- Related decisions: [ADR-0001](ADR-0001-epistemic-convergence-hub-and-spoke-topology.md), [ADR-0002](ADR-0002-deterministic-manifest-and-spdx-osi-firewall.md), [ADR-0003](ADR-0003-convergence-state-machine-and-opa-verdict-gates.md), [ADR-0004](ADR-0004-compliant-primary-source-connectors-and-adr0002-isolation.md).
