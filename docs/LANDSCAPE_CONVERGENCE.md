# Landscape Convergence Practice

This guide defines the end-to-end **Landscape Convergence Practice** for `noesis-atelier/research-harness`: exhaustive, verifiable multi-domain landscape surveys executed inside isolated per-topic workspaces on a strictly upstream-aligned, permissive-OSI runtime stack, governed continuously by automated SOTA/SBOM/deprecation checks and fail-closed OPA policies. See [Architecture](ARCHITECTURE.md), [Convergence Protocol](CONVERGENCE_PROTOCOL.md), [Eval Baseline](EVAL_BASELINE.md), and [ADR-0005](adr/ADR-0005-per-topic-isolation-and-landscape-convergence.md).

All landscape workflows operate strictly inside **Ecosystem 2 (non-trading atelier)** under `noesis-atelier/.github` `ADR-0002`: **`MAC_BROKER_PORTS=0` unconditionally** across every built-in domain (`general-universal`, `nyc-local-consumer`, `tech-incentives`, `fda-biomed`, `macro-public-filings`) and any custom domain added declaratively via `topic-pack.toml`. Active trading practice, live brokerage ports (`4001`, `4002`, `7496`, `7497`, `8796`, `8798`, `9223`), and execution SDKs live strictly outside this repository.

---

## 1. Single-Question Lookup vs. Full Landscape Convergence

Ad-hoc deep-research prompts answer a single question by retrieving a handful of plausible links and synthesizing prose. **Full Landscape Convergence** treats the entire candidate space as a measurable, auditable corpus that must saturate before any shortlist or recommendation is emitted.

| Dimension | Single-Question Lookup | Full Landscape Convergence (`research-harness`) |
| :--- | :--- | :--- |
| **Coverage Structure** | Unstructured search queries; stops once prose reads smoothly | **MECE Entity-Space Mapping:** Required vs. optional facets declared upfront in `brief.toml` (`G1`: `1.00` required, `>= 0.85` optional) |
| **Excluded Options** | Silently dropped; impossible to tell whether missed or disqualified | **Mandatory `landscape/rejected_log.json`:** Every disqualified candidate recorded with primary-source URL, `evidence_id`, `rejection_class`, and UTC verification timestamp |
| **Decision Synthesis** | Narrative prose with implicit, fragile weighting | **Domain Decision Lenses + Pareto Frontier:** Multi-criteria dominance analysis + `±20%` weight-sensitivity flip tables (`pareto_mcda_v1`), eligibility/Net-NPV (`eligibility_roi_v1`), GRADE regulatory tree (`grade_reg_tree_v1`), or PIT falsification (`pit_falsification_v1`) |
| **Stopping Criterion** | Arbitrary turn limit or self-reported "confidence" | **Quantitative Saturation (`G2`):** Marginal novelty decay (`Delta_I <= 0.05` across `>= 2` consecutive rounds), Kendall's `tau >= 0.95` (ranking stability), Chao1 recall `R_est >= 0.90` + SAFE `>= 3` consecutive zero-yield queries (exhaustive sets) |
| **Adversarial Audit** | Same model self-critiques its own summary | **Opposite-Family Cold-Start Audit (`G8`):** Blind Red-Team Skeptic (`>= 25%` disconfirmation queries, `>= 1` per required facet), `origin_root_id` syndication collapse, hard 2-round repair circuit breaker, and fail-closed `opa eval` (`policy/convergence_gate.rego`) |

### 1.1 Mandatory Landscape Disqualification Ledger (`landscape/rejected_log.json`)

An exhaustive survey is only as trustworthy as its exclusion audit. Every topic workspace maintains `landscape/rejected_log.json` (`schema_version = "research.landscape-rejected-log.v1"`), validated during `just audit-topic` and indexed into the per-topic DuckDB `rejected_candidates` table:

```json
{
  "schema_version": "research.landscape-rejected-log.v1",
  "topic_slug": "nyc-winter-produce-2026",
  "rejected_candidates": [
    {
      "candidate_id": "R-0001",
      "name": "Example Vendor / Program / Device",
      "category": "vendor_or_candidate_class",
      "rejection_class": "safety_recall_or_ineligible_or_pareto_dominated",
      "primary_source_url": "https://data.cityofnewyork.us/...",
      "evidence_id": "E-0014",
      "reason": "Disqualified on T0 primary-source check (e.g., CPSC recall, DOHMH grade C, PFE disqualification, or retracted study).",
      "verified_at_utc": "2026-12-30T15:00:00Z"
    }
  ]
}
```

### 1.2 Quantitative Landscape Stopping Signals (`G2`)

Landscape runs select `query_shape` in `topic.toml` / `brief.toml` to activate the right stopping math in `src/research_harness/convergence.py`:

- **Marginal Novelty Decay (all shapes):** `Delta_I_r = |U_new_r| / max(1, |U_total_r|) <= 0.05` across at least 2 consecutive rounds after `origin_root_id` syndication collapse.
- **Pareto & Ranking Stability (`comparative_pareto`):** Pairwise rank correlation across consecutive rounds achieves **Kendall's `tau >= 0.95`**, paired with a **`±20%` weight-sensitivity flip table** documenting whether any candidate enters or exits the Pareto frontier under weight perturbations.
- **Exhaustive Set Recall (`set_exhaustive`):** Species-richness capture-recapture estimator **Chao1 recall `R_est = N_obs / (N_obs + f1^2 / (2 * max(1, f2))) >= 0.90`** combined with a **SAFE zero-yield streak of `>= 3` consecutive targeted gap queries** returning zero new unique entities.

### 1.3 Domain Lenses Across Multi-Domain Surveys

| Domain Pack (`topic_pack_id`) | Decision Lens | Typical Landscape Survey Scope | Non-Negotiable Boundary |
| :--- | :--- | :--- | :--- |
| **`nyc-local-consumer`** | `pareto_mcda_v1` | NYC seasonal produce/markets, restaurants, transit-accessible venues, consumer hardware repairability & safety | Zero consumer-site scraping; T0 CPSC/NHTSA/DOHMH/FCC-ban hard disqualifications; Pareto + `±20%` sensitivity |
| **`tech-incentives`** | `eligibility_roi_v1` | Federal/NY R&D grants, SBIR/STTR (P.L. 119-83), IRA/OBBB tax credits (P.L. 119-21 / Notice 2026-15), patent/scholarly white space | Binary eligibility + PFE foreign-risk screen; anti-double-dipping stacking audit; Net-NPV ranking |
| **`fda-biomed`** | `grade_reg_tree_v1` | FDA drug/device clearances, Orange/Purple Book & CRL reviews, ClinicalTrials.gov v2 landscape, PubMed/Europe PMC synthesis | Blocking PubMed/Crossref retraction gate; `PREPRINT_UNREFEREED` segregation; non-clinical-advice notice |
| **`macro-public-filings`** | `pit_falsification_v1` | Read-only public macroeconomic releases (FRED/ALFRED, BLS, BEA, BIS, IMF) & SEC EDGAR / CFTC COT / FINRA public filings | `requires_pit = true`, `mac_broker_ports = 0` unconditionally; strictly read-only, zero trading/broker coupling (`ADR-0002`) |
| **`general-universal` / `custom`** | `custom_rubric_v1` | Any new domain declared via `packs/_template/topic-pack.toml` with zero core Python changes | `mac_broker_ports = 0`, RFC 9309 `robots.txt`, permissive OSI only, fail-closed OPA gates |

---

## 2. Per-Topic Isolation Contract (`research.topic-workspace.v1`)

Landscape surveys accumulate sensitive queries, raw `.warc.gz` snapshots, LanceDB vector indices, DuckDB provenance databases, and local MCP credentials. Mixing multiple topics in one flat directory causes cross-topic corpus contamination, shared code-index bleed, and accidental public-hub git leaks.

Every landscape topic therefore runs inside a **self-contained, policy-verified workspace** governed by `RESEARCH_ECOSYSTEM_MANIFEST.toml` `[topic_isolation]` and `policy/topic_isolation.rego`.

```mermaid
flowchart LR
  T["topics/_template/\n(Tracked public blueprint)"] -->|"just init-topic / init-airgapped-topic"| W
  subgraph W["Isolated Per-Topic Workspace (research.topic-workspace.v1)"]
    direction TB
    CFG["topic.toml + brief.toml\n(topic_pack_sha256, mac_broker_ports=0)"]
    MCP[".mcp.local.json (gitignored)\nCBM_CACHE_DIR + unique XERJ_PREFIX\n${ENV_VAR} placeholders only"]
    EV["evidence/{warc,lancedb,duckdb/landscape.duckdb}\n+ .cache/cbm + runs/"]
    LS["landscape/{evidence_ledger.jsonl,claim_graph.json,\ncontradictions.json,rejected_log.json,\nprovenance.prov.json,convergence_report.md,convergence_verdict.json}"]
  end
  W -->|"just verify-topic"| OPA["policy/topic_isolation.rego\n(Fail-closed OPA Rego v1)"]
  W -->|"just audit-topic"| GATE["policy/convergence_gate.rego\n(G1-G10 Verdict Gate)"]
```

### 2.1 Three Isolation Modes & Public-Hub Leak Shield

| Mode (`isolation_mode`) | Storage Location | Git & Permissions Rules | When to Use |
| :--- | :--- | :--- | :--- |
| **`local_isolated`** | `<hub>/topics/<slug>/` (when no private vault is linked) | Strictly **gitignored** in public `research-harness` (`topics/*` ignored; ONLY `topics/README.md` and `topics/_template/**` are tracked); `tracked_in_public_hub == false` | Scratch local experiments or public-safe topic prototypes |
| **`vault_private`** | `noesis-atelier/research-vault/topics/<domain>/<slug>/` (auto-resolved when `.research-vault.local.toml` is present) | Tier-2 `PRIVATE` repo (`Actions=OFF`, `0` private CI burn); text dossiers (`topic.toml`, `brief.toml`, `landscape/*.{json,jsonl,md}`) committed privately while `.mcp.local.json`, `evidence/{warc,lancedb,duckdb}`, and `.cache/` remain gitignored; `rv-topic-<slug>` prefix | Personal, confidential, or long-lived multi-round research landscapes |
| **`airgapped_chmod_700`** | Local directory created with `--airgapped` (`just init-airgapped-topic` or vault `just new-airgapped-topic`) | Hard **`chmod 0700`** directory permissions (`mode_octal == "0700"`) and **`git_remotes_allowed = 0`** (`git_remotes_count == 0` enforced by OPA) | Sensitive legal, health, personal financial/tax-credit, or restricted dossiers that must never touch any git remote |

### 2.2 Canonical Per-Topic Directory Layout & Indexing Isolation

Every topic workspace pins relative-only paths in `topic.toml` (`[paths]` and `[index]`):

- **Core contracts:** `topic.toml` (with real 64-char SHA-256 of `packs/<domain>/topic-pack.toml`), `brief.toml` (validated against `research_harness.models.Brief`), `README.md`.
- **Isolated evidence & caches:** `evidence/warc/` (ISO 28500 `.warc.gz`), `evidence/lancedb/` (per-topic LanceDB `>=0.42.1`), `evidence/duckdb/landscape.duckdb` (per-topic DuckDB + DuckPGQ provenance graph), `.cache/cbm/` (per-topic `CBM_CACHE_DIR`), `runs/`.
- **Landscape outputs:** `landscape/evidence_ledger.jsonl`, `landscape/claim_graph.json`, `landscape/contradictions.json`, `landscape/rejected_log.json`, `landscape/provenance.prov.json`, `landscape/convergence_report.md`, `landscape/convergence_verdict.json`.
- **Dedicated `xerj` prefix:** `[index]` binds `xerj_url = "http://127.0.0.1:9200"` and a unique topic prefix (`rh-topic-<slug>` locally or `rv-topic-<slug>` in `research-vault`). The hub prefix `"research-harness"` is forbidden inside topics so search indices never bleed across projects.
- **Per-topic `.mcp.local.json` (`just render-mcp`):** Generated deterministically from `topic.toml` + `packs/<domain>/topic-pack.toml`. Enforces disjoint `owns_sources` across MCP servers, permissive OSI `spdx_license`, `uvx --isolated` whenever `isolated_uvx = true` (`mcp<2` servers), per-topic `CBM_CACHE_DIR` & `XERJ_PREFIX`, and `${ENV_VAR}` placeholders only (zero inline credentials, gitignored).

### 2.3 Fail-Closed OPA Policy Enforcement (`policy/topic_isolation.rego`)

`just verify-topic <topic_dir>` invokes `connectors/topic_workspace.py verify`, builds the canonical isolation payload, and executes `opa eval` against `policy/topic_isolation.rego` (`package research.topic_isolation`, `default allow := false`). It fails closed on any violation:

- Unknown or missing top-level keys, invalid `schema_version != "research.topic-workspace.v1"`, invalid `topic_slug` regex (`^[a-z0-9][a-z0-9-]{1,60}$`), or unknown `domain` / `decision_lens` / `isolation_mode`.
- Any `ADR-0002` or compliance drift (`ecosystem_boundary != "ecosystem2-non-trading"`, `mac_broker_ports != 0`, `zero_scraping_bypass != true`).
- Missing or malformed 64-char hex `topic_pack_sha256` (empty allowed ONLY when `is_template == true`).
- Non-relative or traversal paths in `[paths]` (leading `/`, `..` segments, absolute home or temp paths, or Windows drive prefixes).
- Cross-topic symlinks (`has_cross_topic_symlinks == true`), inline secret literals inside `.mcp.local.json` (`mcp_local_has_inline_secrets == true`), shared `"research-harness"` `xerj_prefix`, non-loopback `xerj_url`, or non-template workspaces tracked in the public hub (`tracked_in_public_hub == true`).
- Air-gapped workspaces missing `mode_octal == "0700"` or carrying `git_remotes_count > 0`.

---

## 3. True Upstream-Aligned Runtime Stack (Zero Self-Invention)

Rather than writing bespoke crawlers, PDF parsers, vector stores, or evaluation frameworks inside `src/research_harness/` (strictly capped at `<= 900` total LOC, `<= 250`/module), all operational landscape work runs through thin adapters in `connectors/` delegating directly to live-verified permissive-OSI upstream libraries (`UPSTREAM.md` & `upstream-map.toml`):

| Pipeline Stage | Adapter Module | Upstream Permissive-OSI Delegates | Mandatory Guardrails |
| :--- | :--- | :--- | :--- |
| **Workspace & MCP Isolation** | `connectors/topic_workspace.py` | `opa`, `uvx --isolated`, `codebase-memory-mcp`, `xerj :9200` | `policy/topic_isolation.rego`, `${ENV_VAR}`-only `.mcp.local.json`, `0700` air-gap |
| **Compliant Fetch & Archival** | `connectors/compliant_http.py` + `connectors/landscape_pipeline.py` | `protego` (`BSD-3-Clause`), `trafilatura` (`Apache-2.0`), `warcio` (`Apache-2.0`), `docling` (`MIT`) | RFC 9309 `robots.txt`; ISO 28500 `.warc.gz` + SHA-256; `untrusted_external_text = true`; zero stealth (`crawlee`/`impit`/`crawl4ai`/`scrapling` banned) |
| **Grounding & Provenance** | `connectors/landscape_pipeline.py` | `langextract` (`Apache-2.0`), `lettucedetect` (`MIT`), `sentence-transformers` (`Apache-2.0`), `prov` (`MIT`) | Character-offset & bbox grounding; span-hallucination localization; W3C PROV-JSON (`landscape/provenance.prov.json`) |
| **Evidence Lakehouse & Graph** | `connectors/landscape_pipeline.py` | `lancedb>=0.42.1` (`Apache-2.0`), `duckdb` + `duckpgq` (`MIT`), `polars` (`MIT`) | Per-topic `evidence/duckdb/landscape.duckdb` (`evidence_ledger`, `claims`, `provenance_edges`, `rejected_candidates`) + isolated `evidence/lancedb/` (`>=0.42.1` fixes `GHSA-x8v2-vj73-gfwm`) |
| **Offline Deterministic Evals** | `evals/inspect_convergence_eval.py` + `evals/promptfooconfig.yaml` | `inspect-ai`, `inspect-evals`, `pydantic-evals`, `promptfoo`, `vcrpy`, `respx` | Zero live keys or network calls; STC-clean replay; DRACO negative-weight penalties |

### 3.1 Operational Command Flow

```bash
# 1. Verify installed R1-R5 upstream packages (incl. lancedb>=0.42.1) & CLI tools
just doctor

# 2. Initialize an isolated per-topic workspace (auto-routes to private research-vault if linked)
just init-topic nyc-local-consumer winter-produce-2026 "Exhaustive NYC winter produce & farmers market landscape"

#    Or create a strict chmod 700 air-gapped workspace (0 git remotes allowed):
just init-airgapped-topic tech-incentives ny-rd-credits-2026 "Exhaustive NY & federal R&D credit eligibility"

# 3. Render per-topic .mcp.local.json (disjoint owns_sources, unique XERJ_PREFIX, ${ENV_VAR} only)
just render-mcp topics/winter-produce-2026

# 4. Enforce fail-closed OPA topic isolation gate
just verify-topic topics/winter-produce-2026

# 5. Index evidence into isolated DuckDB + LanceDB and emit W3C PROV-JSON
just index-topic topics/winter-produce-2026

# 6. Audit isolation + rejected_log.json + convergence metrics + OPA convergence_gate.rego
just audit-topic topics/winter-produce-2026
```

---

## 4. Continuous SOTA Governance & Dependabot-Safe Locking

Research APIs, upstream PyPI packages, and license terms drift continuously. `noesis-atelier/research-harness` replaces manual spot-checks with automated continuous SOTA governance:

1. **Automated SOTA/SBOM/Deprecation Radar (`connectors/sota_radar.py`, `just audit-sota`):**
   - Audits `uv.lock`, `mise.lock`, `upstream-map.toml`, `RESEARCH_ECOSYSTEM_MANIFEST.toml`, and CycloneDX SBOM JSON (`syft`) against the permissive-OSI allowlist (honoring only bounded `just` `CC0-1.0` and `xerj` exceptions), `banned_packages`, `banned_extras`, and hard security floors (`lancedb>=0.42.1`, `python-dotenv>=1.2.2`).
   - Verifies declared `upgrade_triggers` and tracks upcoming primary-source API deprecations (such as `ifixit_v2_keyless_sunset = "2027-01-01"`, asserting explicit `$IFIXIT_API_KEY` enforcement in `packs/nyc-local-consumer/topic-pack.toml` and surfacing warnings within 30 days of any cutoff).
2. **Weekly GitHub Actions SOTA Radar (`.github/workflows/sota-radar.yml`):**
   - Runs automatically every Monday at `06:00 UTC` (`cron: "0 6 * * 1"`), on `workflow_dispatch`, and on any pull request touching `upstream-map.toml`, `RESEARCH_ECOSYSTEM_MANIFEST.toml`, `pyproject.toml`, `uv.lock`, or `packs/**`.
   - Uses 40-char SHA-pinned actions (`actionlint` + `zizmor --offline --strict-collection --persona=pedantic` = `0` findings) to generate a fresh CycloneDX SBOM (`syft`), execute `connectors.sota_radar --root . --sbom research-harness-sbom.cdx.json`, and run `connectors.landscape_pipeline doctor --root .`.
3. **Dependabot-Safe Manifest Lock Verification ([ADR-0005](adr/ADR-0005-per-topic-isolation-and-landscape-convergence.md)):**
   - `RESEARCH_ECOSYSTEM_MANIFEST.lock.json` seals hub contracts, packs, policies, rules, ADRs, and `topics/_template/{topic.toml,brief.toml,landscape/rejected_log.json}`, while intentionally excluding `uv.lock` from static file-hash sealing.
   - Instead, `uv.lock` is validated dynamically on every `just check` and CI run by `audit_uv_lock()` (banned packages/extras + security floors), `uv lock --check`, `osv-scanner`, and `sota-radar.yml`. Cooled automated Dependabot bumps therefore merge cleanly without false-positive manifest seal breakage while maintaining zero security regression.

Back to [Convergence Protocol](CONVERGENCE_PROTOCOL.md) | Next: [Eval Baseline](EVAL_BASELINE.md) | [Domain Packs](DOMAIN_PACKS.md) | [ADR-0005](adr/ADR-0005-per-topic-isolation-and-landscape-convergence.md).
