# Security Policy (`noesis-atelier/research-harness`)

`noesis-atelier/research-harness` is a **Tier-1 `PUBLIC`**, Ecosystem 2 non-trading research convergence hub. Security is enforced fail-closed through policy, static analysis, and strict repository boundaries.

## 1. Secrets, PII & Private-Vault Isolation

1. **Zero Committed Secrets:** Never commit `.env*`, API keys, OAuth tokens, contact emails, private keys, or host-specific home paths. All connector credentials MUST be passed via `$ENV_VAR` indirection or encrypted out-of-band via `fnox` + `age`.
2. **Tier-1 Public vs. Tier-2 Private Vault Boundary:** Personal research campaigns, shortlists, private tax/incentive calculations, and confidential dossiers belong exclusively in the companion Tier-2 `PRIVATE` repository `noesis-atelier/research-vault` (GitHub Actions disabled -> `0` private CI burn), attached locally via a `.gitignore`'d `.research-vault.local.toml` file. Never commit private campaign artifacts to this public repository.
3. **Prompt-Injection Untrusted-Data Boundary:** All externally fetched text (web extracts, PDFs, SEC/FDA/agency filings, abstracts, regulatory comments) is treated strictly as untrusted data (`prompt_injection_untrusted_text = true`) and never executed as instructions or host code.

## 2. Network & `ADR-0002` Non-Trading Isolation

1. **Unconditional `MAC_BROKER_PORTS=0`:** Enforced across every domain, pack, test, and OPA verdict (`policy/convergence_gate.rego`, `policy/harness_invariants.rego`, `rules/zero_legacy_and_self_invention.yml`). Active trading practice, brokerage, and live execution live strictly outside `noesis-atelier/research-harness`.
2. **Forbidden Broker & Debug Ports:** Ports `4001`, `4002`, `7496`, `7497`, `8796`, `8798`, and `9223` are unconditionally forbidden.
3. **Loopback-Only Binds:** Local dashboards, MCPs, and services bind strictly to `127.0.0.1` or `::1` (`OFFSET=300`: Zensical `:8310`, MLflow `:5350`, Inspect `:7875`, Marimo `:3018`, shared `xerj :9200`). Wildcard `0.0.0.0` binds are forbidden.

## 3. Supply-Chain & Compliance Controls

1. **CI Hardening:** All `.github/workflows/*.yml` files pin third-party actions to 40-char commit SHAs, declare top-level `permissions: {}`, run `step-security/harden-runner` (`egress-policy: audit`), and invoke `noesis-atelier/.github/.github/workflows/_tier0-security-gate.yml` with the Zero Self-Invention (`ZSI`) guard enabled (`zsi-allowed-symlinks: "GEMINI.md"`).
2. **7-Day Release Cooldown & Dual-OS Lockfiles:** `mise.toml` (`minimum_release_age = "7d"`) and `pyproject.toml` (`[tool.uv] exclude-newer = "7 days"`) lock deterministic `linux-x64` and `macos-arm64` artifacts.
3. **Permissive OSI SPDX Firewall & Security Floors:** Core dependencies MUST satisfy `upstream-map.toml` `osi_allowlist`, contain zero `banned_packages` or `banned_extras`, exclude `AGPL-3.0` (including `searxng`), and enforce `lancedb>=0.42.1` (remediating `GHSA-x8v2-vj73-gfwm` in `<=0.40.0`).
4. **Zero Scraping / Zero Anti-Bot Evasion:** Every HTTP connector enforces RFC 9309 `robots.txt` via `protego`, immutable ISO 28500 archival via `warcio`, and zero stealth/fingerprint-impersonation or CAPTCHA-bypass libraries.
5. **Automated Scanners:** Every PR and local `just check` runs `gitleaks`, `zizmor`, `actionlint`, `osv-scanner`, `ast-grep`, `opa test` + `opa eval`, and manifest/pack contract verification (with `trivy` and `syft` CycloneDX SBOM support).

## 4. Reporting a Vulnerability

Report security issues, suspected credential leaks, or policy bypasses privately via **GitHub Security Advisories** under `noesis-atelier/research-harness` (or the organization control plane `noesis-atelier/.github`). Do not open public issues for unpatched vulnerabilities.
