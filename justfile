set shell := ["bash", "-euo", "pipefail", "-c"]

# Default: run all local lint, policy, security, manifest, docs, and test gates.
check: lint policy security manifest docs test

lint:
    uv run --no-sync ruff format --check src connectors evals tests
    uv run --no-sync ruff check src connectors evals tests
    uv run --no-sync ty check src connectors evals tests
    ast-grep scan --config sgconfig.yml
    ast-grep test --config sgconfig.yml --skip-snapshot-tests
    actionlint .github/workflows/*.yml

policy:
    opa test --fail-on-empty policy -v
    opa eval --fail --data policy/convergence_gate.rego --input tests/fixtures/sample_nyc_converged/convergence_verdict.json 'data.research.convergence.allow == true'
    uv run --no-sync python -m research_harness.cli eval-verdict tests/fixtures/sample_nyc_converged/convergence_verdict.json

security:
    uv lock --check
    MISE_LOCKFILE=1 mise lock --check --platform linux-x64,macos-arm64
    ZIZMOR_OFFLINE=true zizmor --offline --strict-collection --persona=pedantic .
    osv-scanner scan source --config .github/osv-scanner.toml --lockfile uv.lock
    gitleaks dir --redact --ignore-gitleaks-allow --config .gitleaks.toml --no-banner --no-color .
    uv run --no-sync python -m connectors.sota_radar --root .

manifest:
    uv run --no-sync python -m research_harness.cli verify-manifest
    uv run --no-sync python -m research_harness.cli validate-pack --all
    uv run --no-sync python -m research_harness.cli sync-workers
    uv run --no-sync python -m connectors.topic_workspace verify --root . topics/_template

docs:
    uv run --no-sync zensical build --clean --strict
    rm -rf site

test:
    uv run --no-sync pytest -n auto --dist worksteal -q

seal:
    uv run --no-sync python -m research_harness.cli seal

sync:
    uv sync --locked --all-groups --no-progress

# Arm all locked R1-R5 SOTA extras, auto-link sibling research-vault, and verify doctor.
arm:
    uv sync --locked --all-groups --extra agents --extra extraction --extra verification --extra evidence --extra evals --no-progress
    if [ -f ../research-vault/research-vault.local.toml.example ] && [ ! -f .research-vault.local.toml ]; then cp ../research-vault/research-vault.local.toml.example .research-vault.local.toml; fi
    just doctor

# One-command isolated topic bootstrap: init -> render-mcp -> verify OPA isolation -> index lakehouse.
start-topic domain slug question="Define landscape question":
    #!/usr/bin/env bash
    set -euo pipefail
    TOPIC_DIR="$(uv run --no-sync python -m connectors.topic_workspace init --root . --domain "{{domain}}" --slug "{{slug}}" --question "{{question}}" | uv run --no-sync python -c 'import json, sys; print(json.load(sys.stdin)["topic_dir"])')"
    just render-mcp "$TOPIC_DIR"
    just verify-topic "$TOPIC_DIR"
    just index-topic "$TOPIC_DIR"
    echo "READY: $TOPIC_DIR"

sync-workers:
    uv run --no-sync python -m research_harness.cli sync-workers

new-campaign domain slug:
    uv run --no-sync python -m research_harness.cli init-campaign --domain "{{domain}}" --slug "{{slug}}"

init-topic domain slug question="Define landscape question":
    uv run --no-sync python -m connectors.topic_workspace init --root . --domain "{{domain}}" --slug "{{slug}}" --question "{{question}}"

init-airgapped-topic domain slug question="Define landscape question":
    uv run --no-sync python -m connectors.topic_workspace init --root . --domain "{{domain}}" --slug "{{slug}}" --question "{{question}}" --airgapped

render-mcp topic_dir:
    uv run --no-sync python -m connectors.topic_workspace render-mcp --root . "{{topic_dir}}"

verify-topic topic_dir:
    uv run --no-sync python -m connectors.topic_workspace verify --root . "{{topic_dir}}"

index-topic topic_dir:
    uv run --no-sync python -m connectors.landscape_pipeline index "{{topic_dir}}"

audit-topic topic_dir:
    uv run --no-sync python -m connectors.landscape_pipeline audit --root . "{{topic_dir}}"

doctor:
    uv run --no-sync python -m connectors.landscape_pipeline doctor --root .

audit-sota:
    uv run --no-sync python -m connectors.sota_radar --root .

eval-verdict run_dir:
    uv run --no-sync python -m research_harness.cli eval-verdict "{{run_dir}}/convergence_verdict.json"

install-hooks:
    prek install

sbom:
    syft dir:. --exclude './.venv/**' -o cyclonedx-json=research-harness-sbom.cdx.json

eval-inspect:
    uv run --no-sync python evals/inspect_convergence_eval.py

eval-promptfoo:
    env -i PATH="$PATH" HOME="$HOME" TMPDIR="${TMPDIR:-/tmp}" DOTENV_PATH=/dev/null NO_PROXY=127.0.0.1 no_proxy=127.0.0.1 PROMPTFOO_DISABLE_TELEMETRY=true promptfoo eval --config evals/promptfooconfig.yaml --no-write --no-cache --no-share

review-codex:
    git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main
    codex review --base refs/remotes/origin/main

review-ultra:
    claude ultrareview --no-post
