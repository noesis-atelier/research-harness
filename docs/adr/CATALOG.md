# ADR Catalog — `noesis-atelier/research-harness` (Bounded `1..8` MADR 4.0)

This repository enforces a hard bounded ADR cap of `1..8` MADR 4.0 records (`RESEARCH_ECOSYSTEM_MANIFEST.toml` `[budget].max_adrs = 8`, verified by `policy/harness_invariants.rego` and `src/research_harness/manifest.py`). Currently **`5 / 8`** records are active.

`Date` is the MADR 4.0 `date` field (the UTC day the decision was last updated).

| ID | Scope | Status | Title | Date |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-0001](ADR-0001-epistemic-convergence-hub-and-spoke-topology.md) | Topology & Planes | accepted | Epistemic Convergence Hub, Private Vault, and Split-Ready Spoke Topology | `2026-12-30` |
| [ADR-0002](ADR-0002-deterministic-manifest-and-spdx-osi-firewall.md) | Provenance & Licensing | accepted | Deterministic Ecosystem Manifest and Permissive OSI SPDX Firewall | `2026-12-30` |
| [ADR-0003](ADR-0003-convergence-state-machine-and-opa-verdict-gates.md) | Convergence & Policy | accepted | DBOS-Checkpointed Convergence State Machine and Fail-Closed OPA Verdict Gates | `2026-12-30` |
| [ADR-0004](ADR-0004-compliant-primary-source-connectors-and-adr0002-isolation.md) | Connectors & Isolation | accepted | Compliant Primary-Source Connectors, Universal Topic Packs, and Unconditional `ADR-0002` Isolation | `2026-12-30` |
| [ADR-0005](ADR-0005-per-topic-isolation-and-landscape-convergence.md) | Topic Isolation & SOTA | accepted | Per-Topic Isolation, Landscape Convergence, and Continuous SOTA Governance | `2026-12-30` |

See also: [Overview](../index.md) | [Architecture](../ARCHITECTURE.md) | [Convergence Protocol](../CONVERGENCE_PROTOCOL.md) | [Landscape Convergence](../LANDSCAPE_CONVERGENCE.md) | [Eval Baseline](../EVAL_BASELINE.md) | [Domain Packs](../DOMAIN_PACKS.md).
