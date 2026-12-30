package research.harness_test

import data.research.harness
import rego.v1

valid_input := {
	"dependencies": [
		"pydantic>=2.14.4",
		"pyyaml>=6.0.5",
		"duckdb>=2.0.1",
		"polars>=2.1.0",
		"pydantic-ai-slim>=2.85.0",
		"pydantic-ai-harness>=1.1.0",
		"docling-mcp>=3.5.1",
		"pyeuropepmc>=4.8.2",
		"lancedb>=0.42.1",
		"fastapi>=0.115.0",
		"starlette>=0.45.0",
	],
	"package_versions": {"lancedb": "0.42.1"},
	"licenses": [
		{"package": "pydantic", "spdx": "MIT"},
		{"package": "lancedb", "spdx": "Apache-2.0"},
		{"package": "protego", "spdx": "BSD-3-Clause"},
		{"package": "c2pa-python", "spdx": "MIT OR Apache-2.0"},
		{"package": "just", "spdx": "CC0-1.0"},
		{"package": "xerj", "spdx": "Apache-2.0"},
	],
	"bind_hosts": ["127.0.0.1", "::1"],
	"bound_ports": [8310, 5350, 7875, 3018, 9200],
	"mac_broker_ports": 0,
	"active_models": [
		"claude-opus-5-6",
		"gpt-6.3-astra",
		"gemini-4-neon",
		"gemini-helium",
		"embeddinggemma-2:740m",
	],
	"review_models": [
		"claude-opus-5-6",
		"claude-sonnet-5-6",
		"gpt-6.3-astra",
		"gemini-4-neon",
	],
	"src_loc": 820,
	"max_module_loc": 220,
	"adr_count": 4,
	"agents_md_lines": 24,
	"agents_md_chars": 1450,
	"non_test_script_files": [
		"src/research_harness/models.py",
		"connectors/compliant_http.py",
		"evals/inspect_convergence_eval.py",
	],
}

test_allow_valid_harness_invariants if {
	harness.allow with input as valid_input
}

test_deny_agpl_and_non_osi_licenses if {
	bad_licenses := [
		"AGPL-3.0",
		"BUSL-1.1",
		"Elastic-2.0",
		"SSPL-1.0",
		"CC-BY-NC-4.0",
		"LicenseRef-MITNC-1.0",
		"NOASSERTION",
	]
	every lic in bad_licenses {
		patched := object.union(valid_input, {"licenses": [{"package": "badpkg", "spdx": lic}]})
		not harness.allow with input as patched
	}
}

test_deny_cc0_for_non_just_package if {
	patched := object.union(valid_input, {"licenses": [{"package": "randompkg", "spdx": "CC0-1.0"}]})
	not harness.allow with input as patched
}

test_deny_banned_packages if {
	banned := ["langchain>=0.3.0", "litellm>=1.0", "yfinance", "crawlee>=1.11.9", "impit>=0.13.2", "ib_async"]
	every pkg in banned {
		patched := object.union(valid_input, {"dependencies": array.concat(valid_input.dependencies, [pkg])})
		not harness.allow with input as patched
	}
}

test_deny_banned_extras if {
	bad_specs := [
		"pydantic-ai-harness[prefect]>=1.1.0",
		"docling-mcp[smolagents]>=3.5.1",
		"pyeuropepmc[agentic]>=4.8.2",
		"pyeuropepmc[ui]",
		"pyeuropepmc[all]",
	]
	every spec in bad_specs {
		patched := object.union(valid_input, {"dependencies": array.concat(valid_input.dependencies, [spec])})
		not harness.allow with input as patched
	}
}

test_deny_lancedb_below_security_floor if {
	patched_dep := object.union(valid_input, {"dependencies": ["pydantic>=2.14.4", "lancedb==0.40.0"]})
	not harness.allow with input as patched_dep

	patched_ver := object.union(valid_input, {"package_versions": {"lancedb": "0.40.0"}})
	not harness.allow with input as patched_ver
}

test_deny_non_loopback_host if {
	patched := object.union(valid_input, {"bind_hosts": ["127.0.0.1", "0.0.0.0"]})
	not harness.allow with input as patched
}

test_deny_forbidden_broker_and_cdp_ports if {
	forbidden := [4001, 4002, 7496, 7497, 8796, 8798, 9223]
	every port in forbidden {
		patched := object.union(valid_input, {"bound_ports": [8310, port]})
		not harness.allow with input as patched
	}

	patched_mac := object.union(valid_input, {"mac_broker_ports": 1})
	not harness.allow with input as patched_mac
}

test_deny_gemini_helium_in_review_models if {
	patched := object.union(valid_input, {"review_models": ["gpt-6.3-astra", "gemini-helium"]})
	not harness.allow with input as patched
}

test_deny_budget_violations if {
	not harness.allow with input as object.union(valid_input, {"src_loc": 901})
	not harness.allow with input as object.union(valid_input, {"max_module_loc": 251})
	not harness.allow with input as object.union(valid_input, {"adr_count": 0})
	not harness.allow with input as object.union(valid_input, {"adr_count": 9})
	not harness.allow with input as object.union(valid_input, {"agents_md_lines": 46})
	not harness.allow with input as object.union(valid_input, {"agents_md_chars": 1601})
}

test_deny_unauthorized_script_path if {
	patched := object.union(valid_input, {"non_test_script_files": ["scripts/rogue.py"]})
	not harness.allow with input as patched
}

test_deny_unknown_top_level_key if {
	patched := object.union(valid_input, {"unexpected_extra_key": true})
	not harness.allow with input as patched
}
