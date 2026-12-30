# Isolated Per-Topic Workspaces (`topics/`)

Every exhaustive landscape survey executes inside its own isolated per-topic workspace conforming to `research.topic-workspace.v1` and enforced fail-closed by [`policy/topic_isolation.rego`](../policy/topic_isolation.rego).

## Public-Hub Leak Shield

Only `topics/README.md` and `topics/_template/` are tracked in the Tier-1 public hub (`noesis-atelier/research-harness`). All working topic directories under `topics/*` and all `.mcp.local.json` files are ignored via `.gitignore` so working briefs, WARC archives, LanceDB/DuckDB indices, and rejected-candidate ledgers never leak into the public repository.

## Isolation Modes

| Mode | Location | Permissions & Remotes | Use Case |
| :--- | :--- | :--- | :--- |
| `local_isolated` | `topics/<slug>/` (gitignored in hub) | Standard local perms, `git_remotes_allowed = 0` | Ephemeral local landscape research |
| `vault_private` | `research-vault/topics/<domain>/<slug>/` (auto-resolved via `.research-vault.local.toml`) | Private Tier-2 vault, `git_remotes_allowed = 1` | Durable private dossiers & evidence ledgers |
| `airgapped_chmod_700` | `--airgapped` topic directory | Mandatory `mode_octal = "0700"` and `git_remotes_count = 0` | Maximum-privacy local-only research |

## Per-Topic Isolation Guarantees

- **Dedicated index namespace**: Loopback-only `xerj_url = "http://127.0.0.1:9200"` with a unique `rh-topic-<slug>` or `rv-topic-<slug>` prefix (never the shared `"research-harness"` hub namespace).
- **Isolated local stores**: Dedicated `evidence/{warc,lancedb,duckdb}`, `.cache/cbm`, `runs/`, and `landscape/rejected_log.json` using relative-only paths with zero cross-topic symlinks.
- **Zero inline secrets**: `just render-mcp <topic_dir>` renders `<topic_dir>/.mcp.local.json` with `${ENV_VAR}` placeholders only.
- **ADR-0002 non-trading boundary**: `ecosystem_boundary = "ecosystem2-non-trading"`, `mac_broker_ports = 0`, and `zero_scraping_bypass = true` unconditionally.

## Commands

```bash
just init-topic nyc-local-consumer nyc-winter-produce "Best winter produce in NYC?"
just init-airgapped-topic fda-biomed glp1-safety "Exhaustive safety landscape for GLP-1 agonists?"
just render-mcp topics/nyc-winter-produce
just verify-topic topics/nyc-winter-produce
just index-topic topics/nyc-winter-produce
just audit-topic topics/nyc-winter-produce
```
