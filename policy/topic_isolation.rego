package research.topic_isolation

import rego.v1

allowed_domains := {
	"general-universal",
	"nyc-local-consumer",
	"tech-incentives",
	"fda-biomed",
	"macro-public-filings",
	"custom",
}

allowed_decision_lenses := {
	"pareto_mcda_v1",
	"eligibility_roi_v1",
	"grade_reg_tree_v1",
	"pit_falsification_v1",
	"custom_rubric_v1",
}

allowed_isolation_modes := {
	"local_isolated",
	"vault_private",
	"airgapped_chmod_700",
}

# Closed top-level schema (100% parity with connectors.topic_workspace.build_isolation_input).
allowed_input_keys := {
	"schema_version",
	"topic_slug",
	"domain",
	"topic_pack_id",
	"topic_pack_sha256",
	"decision_lens",
	"isolation_mode",
	"is_template",
	"ecosystem_boundary",
	"mac_broker_ports",
	"zero_scraping_bypass",
	"paths",
	"xerj_url",
	"xerj_prefix",
	"has_cross_topic_symlinks",
	"mcp_local_has_inline_secrets",
	"tracked_in_public_hub",
	"mode_octal",
	"git_remotes_count",
}

boolean_fields := {
	"is_template",
	"zero_scraping_bypass",
	"has_cross_topic_symlinks",
	"mcp_local_has_inline_secrets",
	"tracked_in_public_hub",
}

topic_slug_re := `^[a-z0-9][a-z0-9-]{1,60}$`
sha256_re := `^[0-9a-f]{64}$`
mode_octal_re := `^[0-7]{4}$`
windows_drive_re := `^[A-Za-z]:`
xerj_prefix_re := `^(?:rh|rv)-topic-[a-z0-9][a-z0-9-]{0,60}$`

default allow := false

allow if {
	is_object(input)
	count(deny) == 0
}

strict_nonneg_int_in(obj, field) if {
	is_object(obj)
	field in object.keys(obj)
	val := obj[field]
	is_number(val)
	regex.match(`^(0|[1-9][0-9]*)$`, json.marshal(val))
	val >= 0
	val == floor(val)
}

valid_sha256(s) if {
	is_string(s)
	regex.match(sha256_re, s)
}

has_dotdot_segment(p) if {
	norm := replace(p, "\\", "/")
	some seg in split(norm, "/")
	seg == ".."
}

has_forbidden_host_path(p) if {
	low := lower(replace(p, "\\", "/"))
	contains(low, "/home/")
}

has_forbidden_host_path(p) if {
	low := lower(replace(p, "\\", "/"))
	contains(low, "/tmp/")
}

has_forbidden_host_path(p) if {
	low := lower(replace(p, "\\", "/"))
	contains(low, "/users/")
}

valid_relative_path(p) if {
	is_string(p)
	count(trim_space(p)) > 0
	p == trim_space(p)
	not startswith(p, "/")
	not startswith(p, "\\")
	not startswith(p, "~")
	not regex.match(windows_drive_re, p)
	not contains(p, "\u0000")
	not contains(p, "\n")
	not contains(p, "\r")
	not has_dotdot_segment(p)
	not has_forbidden_host_path(p)
}

# --- 1. Closed Top-Level Schema & Types ---

deny contains msg if {
	not is_object(input)
	msg := "topic_isolation input must be a JSON object"
}

deny contains msg if {
	is_object(input)
	some k in object.keys(input)
	not k in allowed_input_keys
	msg := sprintf("unknown top-level key in topic_isolation: %q", [k])
}

deny contains msg if {
	is_object(input)
	some k in allowed_input_keys
	not k in object.keys(input)
	msg := sprintf("missing required top-level key in topic_isolation: %q", [k])
}

deny contains msg if {
	is_object(input)
	object.get(input, "schema_version", null) != "research.topic-workspace.v1"
	msg := sprintf("schema_version must be \"research.topic-workspace.v1\", got %s", [json.marshal(object.get(input, "schema_version", null))])
}

deny contains msg if {
	is_object(input)
	some bf in boolean_fields
	not is_boolean(object.get(input, bf, null))
	msg := sprintf("field %s must be a boolean", [bf])
}

deny contains msg if {
	is_object(input)
	some nf in ["mac_broker_ports", "git_remotes_count"]
	not strict_nonneg_int_in(input, nf)
	msg := sprintf("field %s must be a strict non-negative integer", [nf])
}

# --- 2. Topic Identity, Pack Binding & Decision Lens ---

deny contains msg if {
	is_object(input)
	slug := object.get(input, "topic_slug", null)
	not is_string(slug)
	msg := "topic_slug must be a string"
}

deny contains msg if {
	is_object(input)
	slug := object.get(input, "topic_slug", null)
	is_string(slug)
	not regex.match(topic_slug_re, slug)
	msg := sprintf("topic_slug %q must match %s", [slug, topic_slug_re])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "domain", null) in allowed_domains
	msg := sprintf("invalid domain: %s", [json.marshal(object.get(input, "domain", null))])
}

deny contains msg if {
	is_object(input)
	pack_id := object.get(input, "topic_pack_id", null)
	not is_string(pack_id)
	msg := "topic_pack_id must be a string"
}

deny contains msg if {
	is_object(input)
	pack_id := object.get(input, "topic_pack_id", null)
	is_string(pack_id)
	not regex.match(topic_slug_re, pack_id)
	msg := sprintf("topic_pack_id %q must match %s", [pack_id, topic_slug_re])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "decision_lens", null) in allowed_decision_lenses
	msg := sprintf("invalid decision_lens: %s", [json.marshal(object.get(input, "decision_lens", null))])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "isolation_mode", null) in allowed_isolation_modes
	msg := sprintf("invalid isolation_mode: %s", [json.marshal(object.get(input, "isolation_mode", null))])
}

deny contains msg if {
	is_object(input)
	not is_string(object.get(input, "topic_pack_sha256", null))
	msg := "topic_pack_sha256 must be a string"
}

deny contains msg if {
	is_object(input)
	sha := object.get(input, "topic_pack_sha256", null)
	is_string(sha)
	object.get(input, "is_template", null) == false
	not valid_sha256(sha)
	msg := sprintf("non-template topic requires 64-char lowercase hex topic_pack_sha256, got %q", [sha])
}

deny contains msg if {
	is_object(input)
	sha := object.get(input, "topic_pack_sha256", null)
	is_string(sha)
	object.get(input, "is_template", null) == true
	sha != ""
	not valid_sha256(sha)
	msg := sprintf("template topic_pack_sha256 must be empty or 64-char lowercase hex, got %q", [sha])
}

# --- 3. ADR-0002 Non-Trading Boundary & Zero-Scraping Compliance ---

deny contains msg if {
	is_object(input)
	object.get(input, "ecosystem_boundary", null) != "ecosystem2-non-trading"
	msg := sprintf("ADR-0002 violation: ecosystem_boundary must be \"ecosystem2-non-trading\", got %s", [json.marshal(object.get(input, "ecosystem_boundary", null))])
}

deny contains msg if {
	strict_nonneg_int_in(input, "mac_broker_ports")
	input.mac_broker_ports != 0
	msg := sprintf("ADR-0002 violation: mac_broker_ports must be unconditionally 0, got %d", [input.mac_broker_ports])
}

deny contains msg if {
	is_object(input)
	object.get(input, "zero_scraping_bypass", null) != true
	msg := "G9 compliance violation: zero_scraping_bypass must be strictly true"
}

# --- 4. Relative-Only Isolated Workspace Paths ---

deny contains msg if {
	is_object(input)
	not is_object(object.get(input, "paths", null))
	msg := "paths must be a non-empty JSON object of relative path strings"
}

deny contains msg if {
	paths := object.get(input, "paths", null)
	is_object(paths)
	count(paths) == 0
	msg := "paths must be non-empty"
}

deny contains msg if {
	paths := object.get(input, "paths", null)
	is_object(paths)
	some k, p in paths
	not valid_relative_path(p)
	msg := sprintf("unsafe or non-relative path in paths.%s: %s", [k, json.marshal(p)])
}

# --- 5. Dedicated Loopback Index Namespace ---

deny contains msg if {
	is_object(input)
	object.get(input, "xerj_url", null) != "http://127.0.0.1:9200"
	msg := sprintf("xerj_url must be loopback \"http://127.0.0.1:9200\", got %s", [json.marshal(object.get(input, "xerj_url", null))])
}

deny contains msg if {
	is_object(input)
	not is_string(object.get(input, "xerj_prefix", null))
	msg := "xerj_prefix must be a string"
}

deny contains msg if {
	is_object(input)
	prefix := object.get(input, "xerj_prefix", null)
	is_string(prefix)
	prefix == "research-harness"
	msg := "xerj_prefix must never equal shared hub prefix \"research-harness\""
}

deny contains msg if {
	is_object(input)
	prefix := object.get(input, "xerj_prefix", null)
	is_string(prefix)
	prefix != "research-harness"
	not regex.match(xerj_prefix_re, prefix)
	msg := sprintf("xerj_prefix %q must start with \"rh-topic-\" or \"rv-topic-\" followed by a valid slug", [prefix])
}

# --- 6. Symlink, Secret, Public-Hub Leak & Air-Gapped Isolation ---

deny contains msg if {
	is_object(input)
	object.get(input, "has_cross_topic_symlinks", null) != false
	msg := "cross-topic or escaping symlinks are forbidden (has_cross_topic_symlinks must be false)"
}

deny contains msg if {
	is_object(input)
	object.get(input, "mcp_local_has_inline_secrets", null) != false
	msg := "inline secrets in .mcp.local.json are forbidden (use ${ENV_VAR} placeholders only)"
}

deny contains msg if {
	is_object(input)
	object.get(input, "is_template", null) == false
	object.get(input, "tracked_in_public_hub", null) != false
	msg := "public-hub leak violation: non-template working topics must never be tracked in Tier-1 public hub"
}

deny contains msg if {
	is_object(input)
	mode := object.get(input, "mode_octal", null)
	not is_string(mode)
	msg := "mode_octal must be a 4-digit octal string"
}

deny contains msg if {
	is_object(input)
	mode := object.get(input, "mode_octal", null)
	is_string(mode)
	not regex.match(mode_octal_re, mode)
	msg := sprintf("mode_octal %q must be a 4-digit octal permission string (e.g. \"0700\")", [mode])
}

deny contains msg if {
	is_object(input)
	object.get(input, "isolation_mode", null) == "airgapped_chmod_700"
	object.get(input, "mode_octal", null) != "0700"
	msg := sprintf("airgapped_chmod_700 requires mode_octal == \"0700\", got %s", [json.marshal(object.get(input, "mode_octal", null))])
}

deny contains msg if {
	is_object(input)
	object.get(input, "isolation_mode", null) == "airgapped_chmod_700"
	strict_nonneg_int_in(input, "git_remotes_count")
	input.git_remotes_count != 0
	msg := sprintf("airgapped_chmod_700 requires git_remotes_count == 0, got %d", [input.git_remotes_count])
}
