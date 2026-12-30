package research.harness

import rego.v1

# Permissive OSI SPDX allowlist (core linked dependencies).
osi_allowlist := {
	"MIT",
	"Apache-2.0",
	"BSD-3-Clause",
	"BSD-2-Clause",
	"ISC",
	"0BSD",
	"MPL-2.0",
	"PostgreSQL",
	"NCSA",
}

# Explicitly prohibited licenses across core linked dependencies and eval data.
banned_licenses := {
	"AGPL-3.0",
	"AGPL-3.0-only",
	"AGPL-3.0-or-later",
	"BUSL-1.1",
	"BSL-1.0",
	"BSL-1.1",
	"Elastic-2.0",
	"SSPL-1.0",
	"CC-BY-NC-4.0",
	"LicenseRef-MITNC-1.0",
	"NOASSERTION",
	"NONE",
}

# Canonical banned packages (PEP 503 normalized). Intentionally excludes
# fastapi/flask/starlette because adopted core winners transitively depend on
# them; direct imports are blocked via ast-grep instead.
banned_packages := {
	"langchain",
	"langchain-core",
	"langgraph",
	"crewai",
	"autogen",
	"autogen-agentchat",
	"autogen-core",
	"autogen-ext",
	"pyautogen",
	"semantic-kernel",
	"litellm",
	"restate",
	"lakefs",
	"arize-phoenix",
	"phoenix",
	"semgrep-rules",
	"yfinance",
	"backtrader",
	"vectorbt",
	"ta-lib",
	"talib",
	"streamlit",
	"dash",
	"gradio",
	"ccxt",
	"mkdocs",
	"mkdocs-material",
	"deepeval",
	"wandb",
	"prefect",
	"poetry",
	"pipenv",
	"ib-async",
	"quantstats",
	"mlfinlab",
	"crawlee",
	"impit",
	"browserforge",
	"apify-fingerprint-datapoints",
	"crawl4ai",
	"patchright",
	"playwright-stealth",
	"scrapling",
	"undetected-chromedriver",
	"cloudscraper",
	"curl-cffi",
	"2captcha",
	"capsolver",
	"pymupdf",
	"firecrawl",
	"searxng",
}

# Optional package extras that transitively pull banned packages.
banned_pkg_extras := {
	"pydantic-ai-harness": {"prefect"},
	"docling-mcp": {"smolagents"},
	"pyeuropepmc": {"agentic", "ui", "all"},
}

allowed_hosts := {"127.0.0.1", "::1"}

forbidden_ports := {4001, 4002, 7496, 7497, 8796, 8798, 9223}

# Approved December 2026 Frontier Triad (lockstep with sota-harness).
allowed_active_models := {
	"claude-opus-5-6",
	"claude-sonnet-5-6",
	"gpt-6.3-astra",
	"gemini-4-neon",
	"gemini-4-carbon",
	"gemini-4-hydrogen",
	"gemini-helium",
	"embeddinggemma-2:740m",
}

barred_review_models := {"gemini-helium", "embeddinggemma-2:740m"}

allowed_review_models := {m |
	some m in allowed_active_models
	not m in barred_review_models
}

max_src_loc := 900
max_module_loc_cap := 250
min_adr_count := 1
max_adr_count := 8
max_agents_md_lines := 45
max_agents_md_chars := 1600

required_input_keys := {
	"dependencies",
	"licenses",
	"bind_hosts",
	"bound_ports",
	"mac_broker_ports",
	"active_models",
	"review_models",
	"src_loc",
	"max_module_loc",
	"adr_count",
	"agents_md_lines",
	"agents_md_chars",
}

allowed_input_keys := required_input_keys | {
	"extras",
	"package_versions",
	"non_test_script_files",
}

allowed_script_prefixes := {
	"src/research_harness/",
	"connectors/",
	"evals/",
}

default allow := false

allow if {
	is_object(input)
	count(deny) == 0
}

normalize_pkg(name) := regex.replace(regex.replace(lower(trim_space(name)), `[\s\[(<>=!~;@].*$`, ""), `[-_.]+`, "-")

strict_nonneg_int_in(obj, field) if {
	is_object(obj)
	field in object.keys(obj)
	val := obj[field]
	is_number(val)
	regex.match(`^(0|[1-9][0-9]*)$`, json.marshal(val))
	val >= 0
	val == floor(val)
}

valid_port(port) if {
	is_number(port)
	regex.match(`^(0|[1-9][0-9]*)$`, json.marshal(port))
	port == floor(port)
	port >= 1
	port <= 65535
}

is_bounded_license_exception(pkg, spdx) if {
	normalize_pkg(pkg) == "just"
	spdx == "CC0-1.0"
}

is_bounded_license_exception(pkg, spdx) if {
	normalize_pkg(pkg) == "xerj"
	spdx in {"Apache-2.0", "XERJ-PREBUILT-EXCEPTION"}
}

valid_license_entry(_, spdx) if {
	spdx in osi_allowlist
}

valid_license_entry(pkg, spdx) if {
	is_bounded_license_exception(pkg, spdx)
}

valid_license_entry(_, spdx) if {
	contains(spdx, " OR ")
	not contains(spdx, " AND ")
	parts := split(spdx, " OR ")
	some p in parts
	trim_space(p) in osi_allowlist
}

spec_extras(spec) := {lower(trim_space(e)) |
	matches := regex.find_all_string_submatch_n(`\[([^\]]+)\]`, spec, 1)
	count(matches) == 1
	some e in split(matches[0][1], ",")
	count(trim_space(e)) > 0
}

semver_at_least(ver, min_maj, min_min, min_patch) if {
	is_string(ver)
	m := regex.find_all_string_submatch_n(`^([0-9]+)\.([0-9]+)(?:\.([0-9]+))?`, trim_space(ver), 1)
	count(m) == 1
	maj := to_number(m[0][1])
	min := to_number(m[0][2])
	patch := semver_patch(m[0][3])
	semver_gte(maj, min, patch, min_maj, min_min, min_patch)
}

semver_patch(s) := to_number(s) if {
	count(s) > 0
} else := 0

semver_gte(maj, _, _, min_maj, _, _) if {
	maj > min_maj
}

semver_gte(maj, min, _, min_maj, min_min, _) if {
	maj == min_maj
	min > min_min
}

semver_gte(maj, min, patch, min_maj, min_min, min_patch) if {
	maj == min_maj
	min == min_min
	patch >= min_patch
}

lancedb_spec_ok(spec) if {
	m := regex.find_all_string_submatch_n(`(?:>=|==|~=)\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?)`, spec, 1)
	count(m) == 1
	not regex.match(`<=\s*0\.(?:[0-3]?[0-9]|4[01])(?:\.[0-9]+)?|<0\.42\.1`, spec)
	semver_at_least(m[0][1], 0, 42, 1)
}

allowed_script_path(path) if {
	some prefix in allowed_script_prefixes
	startswith(path, prefix)
}

# --- 1. Closed Top-Level Schema ---

deny contains msg if {
	not is_object(input)
	msg := "harness_invariants input must be a JSON object"
}

deny contains msg if {
	is_object(input)
	some k in object.keys(input)
	not k in allowed_input_keys
	msg := sprintf("unknown top-level key in harness_invariants: %q", [k])
}

deny contains msg if {
	is_object(input)
	some k in required_input_keys
	not k in object.keys(input)
	msg := sprintf("missing required top-level key in harness_invariants: %q", [k])
}

# --- 2. Dependencies, Banned Packages, Banned Extras & lancedb>=0.42.1 Floor ---

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "dependencies", null))
	msg := "dependencies must be a non-empty array of PEP 508 strings"
}

deny contains msg if {
	is_array(object.get(input, "dependencies", null))
	count(input.dependencies) == 0
	msg := "dependencies array must be non-empty"
}

deny contains msg if {
	is_array(object.get(input, "dependencies", null))
	some dep in input.dependencies
	not is_string(dep)
	msg := sprintf("dependency entry must be a string, got %v", [dep])
}

deny contains msg if {
	is_array(object.get(input, "dependencies", null))
	some dep in input.dependencies
	is_string(dep)
	count(trim_space(dep)) == 0
	msg := "dependency entries must be non-empty strings"
}

deny contains msg if {
	is_array(object.get(input, "dependencies", null))
	some dep in input.dependencies
	is_string(dep)
	normalize_pkg(dep) in banned_packages
	msg := sprintf("banned package in dependencies: %q", [dep])
}

deny contains msg if {
	is_array(object.get(input, "dependencies", null))
	some dep in input.dependencies
	is_string(dep)
	pkg := normalize_pkg(dep)
	pkg in object.keys(banned_pkg_extras)
	some ex in spec_extras(dep)
	ex in banned_pkg_extras[pkg]
	msg := sprintf("banned optional extra %s[%s] in dependencies: %q", [pkg, ex, dep])
}

deny contains msg if {
	is_object(input)
	"extras" in object.keys(input)
	not is_array(input.extras)
	msg := "extras must be an array of strings when provided"
}

deny contains msg if {
	is_array(object.get(input, "extras", null))
	some spec in input.extras
	not is_string(spec)
	msg := sprintf("extras entry must be a string, got %v", [spec])
}

deny contains msg if {
	is_array(object.get(input, "extras", null))
	some spec in input.extras
	is_string(spec)
	pkg := normalize_pkg(spec)
	pkg in object.keys(banned_pkg_extras)
	some ex in spec_extras(spec)
	ex in banned_pkg_extras[pkg]
	msg := sprintf("banned optional extra %s[%s] in extras: %q", [pkg, ex, spec])
}

deny contains msg if {
	is_array(object.get(input, "dependencies", null))
	some dep in input.dependencies
	is_string(dep)
	normalize_pkg(dep) == "lancedb"
	not lancedb_spec_ok(dep)
	msg := sprintf("lancedb security floor violation (GHSA-x8v2-vj73-gfwm): require lancedb>=0.42.1, got %q", [dep])
}

deny contains msg if {
	is_object(input)
	"package_versions" in object.keys(input)
	not is_object(input.package_versions)
	msg := "package_versions must be an object mapping package names to version strings"
}

deny contains msg if {
	is_object(object.get(input, "package_versions", null))
	some pkg, ver in input.package_versions
	normalize_pkg(pkg) == "lancedb"
	not semver_at_least(ver, 0, 42, 1)
	msg := sprintf("lancedb resolved version %v violates mandatory >=0.42.1 security floor", [ver])
}

# --- 3. Permissive OSI SPDX License Firewall ---

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "licenses", null))
	msg := "licenses must be a non-empty array of {package, spdx} objects"
}

deny contains msg if {
	is_array(object.get(input, "licenses", null))
	count(input.licenses) == 0
	msg := "licenses array must be non-empty"
}

deny contains msg if {
	is_array(object.get(input, "licenses", null))
	some entry in input.licenses
	not is_object(entry)
	msg := sprintf("license entry must be an object, got %v", [entry])
}

deny contains msg if {
	is_array(object.get(input, "licenses", null))
	some entry in input.licenses
	is_object(entry)
	not is_string(object.get(entry, "package", null))
	msg := sprintf("license entry missing string field 'package': %v", [entry])
}

deny contains msg if {
	is_array(object.get(input, "licenses", null))
	some entry in input.licenses
	is_object(entry)
	not is_string(object.get(entry, "spdx", null))
	msg := sprintf("license entry missing string field 'spdx': %v", [entry])
}

deny contains msg if {
	is_array(object.get(input, "licenses", null))
	some entry in input.licenses
	is_object(entry)
	is_string(object.get(entry, "package", null))
	is_string(object.get(entry, "spdx", null))
	spdx := trim_space(entry.spdx)
	spdx in banned_licenses
	msg := sprintf("banned SPDX license %q for package %q", [spdx, entry.package])
}

deny contains msg if {
	is_array(object.get(input, "licenses", null))
	some entry in input.licenses
	is_object(entry)
	is_string(object.get(entry, "package", null))
	is_string(object.get(entry, "spdx", null))
	spdx := trim_space(entry.spdx)
	not spdx in banned_licenses
	not valid_license_entry(entry.package, spdx)
	msg := sprintf("non-allowlisted SPDX license %q for package %q (permissive OSI only)", [spdx, entry.package])
}

# --- 4. Network Loopback, ADR-0002 Broker Ports & Isolation ---

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "bind_hosts", null))
	msg := "bind_hosts must be a non-empty array of loopback hosts"
}

deny contains msg if {
	is_array(object.get(input, "bind_hosts", null))
	count(input.bind_hosts) == 0
	msg := "bind_hosts array must be non-empty"
}

deny contains msg if {
	is_array(object.get(input, "bind_hosts", null))
	some host in input.bind_hosts
	not host in allowed_hosts
	msg := sprintf("non-loopback bind host %v is forbidden (allowed: 127.0.0.1, ::1)", [host])
}

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "bound_ports", null))
	msg := "bound_ports must be a non-empty array of valid ports"
}

deny contains msg if {
	is_array(object.get(input, "bound_ports", null))
	count(input.bound_ports) == 0
	msg := "bound_ports array must be non-empty"
}

deny contains msg if {
	is_array(object.get(input, "bound_ports", null))
	some port in input.bound_ports
	not valid_port(port)
	msg := sprintf("bound_ports entry must be an integer in 1..65535, got %v", [port])
}

deny contains msg if {
	is_array(object.get(input, "bound_ports", null))
	some port in input.bound_ports
	valid_port(port)
	port in forbidden_ports
	msg := sprintf("ADR-0002 violation: forbidden broker/CDP port %d is bound", [port])
}

deny contains msg if {
	is_object(input)
	not strict_nonneg_int_in(input, "mac_broker_ports")
	msg := "mac_broker_ports must be a strict non-negative integer"
}

deny contains msg if {
	strict_nonneg_int_in(input, "mac_broker_ports")
	input.mac_broker_ports != 0
	msg := sprintf("ADR-0002 violation: mac_broker_ports must be 0, got %d", [input.mac_broker_ports])
}

# --- 5. Frontier Triad & Reviewer Eligibility ---

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "active_models", null))
	msg := "active_models must be a non-empty array of approved Frontier Triad slugs"
}

deny contains msg if {
	is_array(object.get(input, "active_models", null))
	count(input.active_models) == 0
	msg := "active_models array must be non-empty"
}

deny contains msg if {
	is_array(object.get(input, "active_models", null))
	some m in input.active_models
	not m in allowed_active_models
	msg := sprintf("unapproved model in active_models: %v", [m])
}

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "review_models", null))
	msg := "review_models must be a non-empty array of review-eligible Frontier Triad slugs"
}

deny contains msg if {
	is_array(object.get(input, "review_models", null))
	count(input.review_models) == 0
	msg := "review_models array must be non-empty"
}

deny contains msg if {
	is_array(object.get(input, "review_models", null))
	some m in input.review_models
	m in barred_review_models
	msg := sprintf("model %q is barred from review/audit roles", [m])
}

deny contains msg if {
	is_array(object.get(input, "review_models", null))
	some m in input.review_models
	not m in allowed_review_models
	not m in barred_review_models
	msg := sprintf("unapproved model in review_models: %v", [m])
}

# --- 6. LOC, ADR, AAIF AGENTS.md & Script Budgets ---

deny contains msg if {
	is_object(input)
	not strict_nonneg_int_in(input, "src_loc")
	msg := "src_loc must be a strict non-negative integer"
}

deny contains msg if {
	strict_nonneg_int_in(input, "src_loc")
	input.src_loc > max_src_loc
	msg := sprintf("src_loc (%d) exceeds hub budget (%d)", [input.src_loc, max_src_loc])
}

deny contains msg if {
	is_object(input)
	not strict_nonneg_int_in(input, "max_module_loc")
	msg := "max_module_loc must be a strict non-negative integer"
}

deny contains msg if {
	strict_nonneg_int_in(input, "max_module_loc")
	input.max_module_loc > max_module_loc_cap
	msg := sprintf("max_module_loc (%d) exceeds per-module budget (%d)", [input.max_module_loc, max_module_loc_cap])
}

deny contains msg if {
	is_object(input)
	not strict_nonneg_int_in(input, "adr_count")
	msg := "adr_count must be a strict non-negative integer"
}

deny contains msg if {
	strict_nonneg_int_in(input, "adr_count")
	input.adr_count < min_adr_count
	msg := sprintf("adr_count (%d) must be >= %d", [input.adr_count, min_adr_count])
}

deny contains msg if {
	strict_nonneg_int_in(input, "adr_count")
	input.adr_count > max_adr_count
	msg := sprintf("adr_count (%d) exceeds max_adrs (%d)", [input.adr_count, max_adr_count])
}

deny contains msg if {
	is_object(input)
	not strict_nonneg_int_in(input, "agents_md_lines")
	msg := "agents_md_lines must be a strict non-negative integer"
}

deny contains msg if {
	strict_nonneg_int_in(input, "agents_md_lines")
	input.agents_md_lines == 0
	msg := "agents_md_lines must be >= 1"
}

deny contains msg if {
	strict_nonneg_int_in(input, "agents_md_lines")
	input.agents_md_lines > max_agents_md_lines
	msg := sprintf("agents_md_lines (%d) exceeds AAIF cap (%d)", [input.agents_md_lines, max_agents_md_lines])
}

deny contains msg if {
	is_object(input)
	not strict_nonneg_int_in(input, "agents_md_chars")
	msg := "agents_md_chars must be a strict non-negative integer"
}

deny contains msg if {
	strict_nonneg_int_in(input, "agents_md_chars")
	input.agents_md_chars == 0
	msg := "agents_md_chars must be >= 1"
}

deny contains msg if {
	strict_nonneg_int_in(input, "agents_md_chars")
	input.agents_md_chars > max_agents_md_chars
	msg := sprintf("agents_md_chars (%d) exceeds AAIF cap (%d)", [input.agents_md_chars, max_agents_md_chars])
}

deny contains msg if {
	is_object(input)
	"non_test_script_files" in object.keys(input)
	not is_array(input.non_test_script_files)
	msg := "non_test_script_files must be an array of strings when provided"
}

deny contains msg if {
	is_array(object.get(input, "non_test_script_files", null))
	some p in input.non_test_script_files
	not is_string(p)
	msg := sprintf("non_test_script_files entry must be a string, got %v", [p])
}

deny contains msg if {
	is_array(object.get(input, "non_test_script_files", null))
	some p in input.non_test_script_files
	is_string(p)
	not allowed_script_path(p)
	msg := sprintf("unauthorized non-test script file %q outside allowlisted prefixes", [p])
}
