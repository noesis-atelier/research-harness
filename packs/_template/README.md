# Universal Topic Pack Template (`packs/_template/`)

Drop-in zero-code plug-in template conforming to `research-harness.topic-pack.v1`.
Adding any new research domain requires **zero core Python changes** in `src/research_harness/` — copy this directory to `packs/<your-pack-id>/`, customize `topic-pack.toml`, and validate with `just manifest` (`validate-pack --all`).

## How to Create a New Domain Pack

1. Copy `packs/_template/` to `packs/<kebab-case-slug>/` (e.g., `packs/us-legal-regulatory/`).
2. Set `[pack].id` to your unique lowercase kebab-case slug (or keep `"custom"` for ad-hoc custom briefs).
3. Register only official APIs, open-data portals, or compliant search connectors in `[[connectors]]` (`execution_layer = "connectors_adapter"`, `enforce_protego_robots = true`, `archive_warc = true`).
4. Attach at most **one read-only permissive-OSI MCP server per upstream source** in `[[mcp_servers]]` with strictly disjoint `owns_sources`. Set `isolated_uvx = true` for any Python MCP server pinning `mcp<2`.
5. Never inline credentials — reference environment variable names (`^[A-Z][A-Z0-9_]*$`) via `env_var` / `env_vars`.
6. Keep built-in Hub packs `<= 200` LOC (promote heavier packs or `> 5 MB` replay fixtures to a Tier-1 spoke per Split Criteria C1–C5).

## Non-Negotiable Compliance Invariants

- `pack.ecosystem_boundary = "ecosystem2-non-trading"` and `pack.max_broker_ports = 0` (ADR-0002).
- `compliance.allow_html_scraping = false`, `compliance.allow_captcha_bypass = false`, `compliance.honor_robots_txt = true`.
- `source_tiers.allow_t3_as_sole_support = false`.
- `rubric.decision_lens` in `{pareto_mcda_v1, eligibility_roi_v1, grade_reg_tree_v1, pit_falsification_v1, custom_rubric_v1}`.
