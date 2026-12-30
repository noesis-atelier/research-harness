# Topic Workspace Template (`topics/_template/`)

Canonical isolated per-topic blueprint conforming to `research.topic-workspace.v1`.

## Files

- `topic.toml`: Workspace isolation contract (`schema_version = "research.topic-workspace.v1"`), relative-only `[paths]`, loopback `[index]` namespace, and `ADR-0002` non-trading guardrails (`mac_broker_ports = 0`, `zero_scraping_bypass = true`).
- `brief.toml`: Canonical research brief validated by `research_harness.models.Brief` with Frontier Triad cross-family review roles, convergence thresholds, budgets, and MECE facets.
- `landscape/rejected_log.json`: Mandatory landscape disqualification ledger (`research.landscape-rejected-log.v1`) recording every evaluated-and-excluded candidate with primary-source justification.

## Instantiation

Do not edit `_template/` for an active topic. Scaffold an isolated working copy instead:

```bash
just init-topic <domain> <slug> "<landscape question>"
# Or maximum-privacy chmod 0700 air-gapped workspace:
just init-airgapped-topic <domain> <slug> "<landscape question>"
```

During instantiation, `topic_pack_sha256` is pinned to the live SHA-256 digest of `packs/<domain>/topic-pack.toml` (an empty `topic_pack_sha256` is permitted by `policy/topic_isolation.rego` only for `_template/`). Verify template compliance continuously with:

```bash
just verify-topic topics/_template
```
