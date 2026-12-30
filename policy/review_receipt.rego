package research.review

import rego.v1

# Approved December 2026 Frontier Triad models (lockstep with sota-harness).
model_families := {
	"claude-opus-5-6": "anthropic",
	"claude-sonnet-5-6": "anthropic",
	"gpt-6.3-astra": "openai",
	"gemini-4-neon": "google",
	"gemini-4-carbon": "google",
	"gemini-4-hydrogen": "google",
	"gemini-helium": "google",
}

family_header_labels := {
	"anthropic": {"anthropic", "Anthropic"},
	"openai": {"openai", "OpenAI"},
	"google": {"google", "Google"},
}

# Focused executor only: gemini-helium verdict never counts toward review sign-off.
barred_reviewer_models := {"gemini-helium"}

allowed_reviewer_models := {model |
	some model, _ in model_families
	not model in barred_reviewer_models
}

allowed_reviewer_efforts := {"high", "xhigh"}

max_fix_rounds := 2

required_sha_fields := {"head", "reviewed_head", "base", "reviewed_base"}

required_true_booleans := {
	"read_only",
	"cold_start",
	"blind",
	"ci_passed",
	"local_sensors_passed",
}

required_nonneg_int_fields := {"p0", "p1", "fix_rounds"}

replacement_required_int_fields := {
	"inherited_fix_rounds",
	"inherited_open_p0",
	"inherited_open_p1",
}

replacement_only_fields := {
	"inherited_fix_rounds",
	"inherited_open_p0",
	"inherited_open_p1",
	"design_removed_verified_by_first_reviewer",
}

allowed_input_keys := {
	"head",
	"reviewed_head",
	"base",
	"reviewed_base",
	"authors",
	"reviewer",
	"reviewer_effort",
	"read_only",
	"cold_start",
	"blind",
	"ci_passed",
	"local_sensors_passed",
	"same_family_waiver_permitted",
	"fix_rounds",
	"p0",
	"p1",
	"verdict_comment",
	"replaces_pr",
	"inherited_fix_rounds",
	"inherited_open_p0",
	"inherited_open_p1",
	"design_removed_verified_by_first_reviewer",
}

sha40_re := `^[0-9a-f]{40}$`

verdict_header_re := `^Reviewer: ([A-Za-z]+) ([a-z0-9][a-z0-9._-]*) ([a-z]+) \| Author: ([^|]+) \| Head: ([0-9a-f]{40}) \| P0=(0|[1-9][0-9]*) P1=(0|[1-9][0-9]*)$`

verdict_author_entry_re := `^([A-Za-z]+) ([a-z0-9][a-z0-9._-]*)$`

default allow := false

allow if {
	is_object(input)
	count(deny) == 0
}

valid_sha_field(field) if {
	is_object(input)
	val := input[field]
	is_string(val)
	regex.match(sha40_re, val)
}

strict_nonneg_int_field(field) if {
	is_object(input)
	field in object.keys(input)
	val := input[field]
	is_number(val)
	regex.match(`^(0|[1-9][0-9]*)$`, json.marshal(val))
	val >= 0
	val == floor(val)
}

strict_pos_int_field(field) if {
	strict_nonneg_int_field(field)
	input[field] >= 1
}

is_replacement_pr if {
	is_object(input)
	"replaces_pr" in object.keys(input)
}

design_removed_verified if {
	is_replacement_pr
	object.get(input, "design_removed_verified_by_first_reviewer", false) == true
}

author_families := {model_families[a] |
	is_array(object.get(input, "authors", null))
	some a in input.authors
	a in object.keys(model_families)
}

first_verdict_line := split(replace(input.verdict_comment, "\r\n", "\n"), "\n")[0] if {
	is_object(input)
	is_string(object.get(input, "verdict_comment", null))
}

verdict_header_match := matches[0] if {
	matches := regex.find_all_string_submatch_n(verdict_header_re, first_verdict_line, 1)
	count(matches) == 1
}

verdict_author_entries := split(verdict_header_match[4], ", ")

valid_verdict_author_entry(entry) if {
	m := regex.find_all_string_submatch_n(verdict_author_entry_re, entry, 1)
	count(m) == 1
	label := m[0][1]
	model := m[0][2]
	model in object.keys(model_families)
	label in family_header_labels[model_families[model]]
}

verdict_header_author_models := {m[0][2] |
	some entry in verdict_author_entries
	m := regex.find_all_string_submatch_n(verdict_author_entry_re, entry, 1)
	count(m) == 1
}

# --- 1. Closed Schema & Commit Binding ---

deny contains msg if {
	not is_object(input)
	msg := "review_receipt input must be a JSON object"
}

deny contains msg if {
	is_object(input)
	some k in object.keys(input)
	not k in allowed_input_keys
	msg := sprintf("unknown top-level key in review_receipt: %q", [k])
}

deny contains msg if {
	is_object(input)
	some field in required_sha_fields
	not valid_sha_field(field)
	msg := sprintf("field %s must be a 40-char lowercase hex git SHA", [field])
}

deny contains msg if {
	valid_sha_field("head")
	valid_sha_field("reviewed_head")
	input.reviewed_head != input.head
	msg := sprintf("stale review: reviewed_head %s does not match head %s", [input.reviewed_head, input.head])
}

deny contains msg if {
	valid_sha_field("base")
	valid_sha_field("reviewed_base")
	input.reviewed_base != input.base
	msg := sprintf("base drift: reviewed_base %s does not match base %s", [input.reviewed_base, input.base])
}

# --- 2. Cross-Family Frontier Triad Isolation & Blinding ---

deny contains msg if {
	is_object(input)
	object.get(input, "same_family_waiver_permitted", null) != false
	msg := "same_family_waiver_permitted must be strictly false"
}

deny contains msg if {
	is_object(input)
	some field in required_true_booleans
	object.get(input, field, null) != true
	msg := sprintf("field %s must be strictly true", [field])
}

deny contains msg if {
	is_object(input)
	not is_array(object.get(input, "authors", null))
	msg := "authors must be a non-empty array of approved model slugs"
}

deny contains msg if {
	is_array(object.get(input, "authors", null))
	count(input.authors) == 0
	msg := "authors must contain at least one model slug"
}

deny contains msg if {
	is_array(object.get(input, "authors", null))
	some a in input.authors
	not a in object.keys(model_families)
	msg := sprintf("unapproved author model slug: %v", [a])
}

deny contains msg if {
	is_object(input)
	rev := object.get(input, "reviewer", null)
	rev in barred_reviewer_models
	msg := sprintf("reviewer model %q is barred from review sign-off", [rev])
}

deny contains msg if {
	is_object(input)
	rev := object.get(input, "reviewer", null)
	not rev in barred_reviewer_models
	not rev in allowed_reviewer_models
	msg := sprintf("unapproved reviewer model slug: %s", [json.marshal(rev)])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "reviewer_effort", null) in allowed_reviewer_efforts
	msg := sprintf("reviewer_effort must be high or xhigh, got %s", [json.marshal(object.get(input, "reviewer_effort", null))])
}

deny contains msg if {
	is_object(input)
	rev := object.get(input, "reviewer", null)
	rev in allowed_reviewer_models
	model_families[rev] in author_families
	msg := sprintf("same-family review forbidden: reviewer %s (%s) overlaps author families %v", [rev, model_families[rev], author_families])
}

# --- 3. P0/P1 Zero Gate & Hard 2-Round Circuit Breaker ---

deny contains msg if {
	is_object(input)
	some field in required_nonneg_int_fields
	not strict_nonneg_int_field(field)
	msg := sprintf("field %s must be a strict non-negative JSON integer", [field])
}

deny contains msg if {
	strict_nonneg_int_field("p0")
	input.p0 != 0
	msg := sprintf("blocking P0 findings must be 0, got %d", [input.p0])
}

deny contains msg if {
	strict_nonneg_int_field("p1")
	input.p1 != 0
	msg := sprintf("blocking P1 findings must be 0, got %d", [input.p1])
}

deny contains msg if {
	strict_nonneg_int_field("fix_rounds")
	not is_replacement_pr
	input.fix_rounds > max_fix_rounds
	msg := sprintf("fix_rounds (%d) exceeds max_fix_rounds (%d) circuit breaker", [input.fix_rounds, max_fix_rounds])
}

deny contains msg if {
	is_object(input)
	not is_replacement_pr
	some field in replacement_only_fields
	field in object.keys(input)
	msg := sprintf("replacement-PR field %q is forbidden unless replaces_pr is set", [field])
}

deny contains msg if {
	is_replacement_pr
	not strict_pos_int_field("replaces_pr")
	msg := "replaces_pr must be a strict positive integer PR number"
}

deny contains msg if {
	is_replacement_pr
	some field in replacement_required_int_fields
	not strict_nonneg_int_field(field)
	msg := sprintf("replacement PR requires strict non-negative integer field: %s", [field])
}

deny contains msg if {
	is_replacement_pr
	"design_removed_verified_by_first_reviewer" in object.keys(input)
	not is_boolean(input.design_removed_verified_by_first_reviewer)
	msg := "design_removed_verified_by_first_reviewer must be a boolean"
}

deny contains msg if {
	is_replacement_pr
	strict_nonneg_int_field("inherited_open_p0")
	not design_removed_verified
	input.inherited_open_p0 != 0
	msg := sprintf("replacement PR inherits %d unresolved P0 finding(s)", [input.inherited_open_p0])
}

deny contains msg if {
	is_replacement_pr
	strict_nonneg_int_field("inherited_open_p1")
	not design_removed_verified
	input.inherited_open_p1 != 0
	msg := sprintf("replacement PR inherits %d unresolved P1 finding(s)", [input.inherited_open_p1])
}

deny contains msg if {
	is_replacement_pr
	strict_nonneg_int_field("inherited_fix_rounds")
	strict_nonneg_int_field("fix_rounds")
	not design_removed_verified
	(input.inherited_fix_rounds + input.fix_rounds) > max_fix_rounds
	msg := sprintf("effective fix_rounds (%d inherited + %d current) exceeds max_fix_rounds (%d)", [input.inherited_fix_rounds, input.fix_rounds, max_fix_rounds])
}

deny contains msg if {
	is_replacement_pr
	design_removed_verified
	strict_nonneg_int_field("fix_rounds")
	input.fix_rounds > max_fix_rounds
	msg := sprintf("fix_rounds (%d) after design-removal reset exceeds max_fix_rounds (%d)", [input.fix_rounds, max_fix_rounds])
}

# --- 4. Exact REVIEW.md Verdict Header Verification ---

deny contains msg if {
	is_object(input)
	not is_string(object.get(input, "verdict_comment", null))
	msg := "missing required string field: verdict_comment"
}

deny contains msg if {
	is_string(object.get(input, "verdict_comment", null))
	count(trim_space(input.verdict_comment)) == 0
	msg := "verdict_comment must be non-empty"
}

deny contains msg if {
	is_string(object.get(input, "verdict_comment", null))
	count(trim_space(input.verdict_comment)) > 0
	not verdict_header_match
	msg := "verdict_comment must start with REVIEW.md header: Reviewer: <family> <model slug> <effort> | Author: <family> <model slug> | Head: <40-char SHA> | P0=<n> P1=<n>"
}

deny contains msg if {
	is_string(object.get(input, "reviewer", null))
	verdict_header_match[2] != input.reviewer
	msg := sprintf("verdict_comment header reviewer %q does not match receipt reviewer %q", [verdict_header_match[2], input.reviewer])
}

deny contains msg if {
	rev := object.get(input, "reviewer", null)
	rev in object.keys(model_families)
	not verdict_header_match[1] in family_header_labels[model_families[rev]]
	msg := sprintf("verdict_comment header reviewer family %q mismatches canonical family %q", [verdict_header_match[1], model_families[rev]])
}

deny contains msg if {
	is_string(object.get(input, "reviewer_effort", null))
	verdict_header_match[3] != input.reviewer_effort
	msg := sprintf("verdict_comment header effort %q mismatches receipt reviewer_effort %q", [verdict_header_match[3], input.reviewer_effort])
}

deny contains msg if {
	some entry in verdict_author_entries
	not valid_verdict_author_entry(entry)
	msg := sprintf("verdict_comment header contains invalid author entry: %q", [entry])
}

deny contains msg if {
	is_array(object.get(input, "authors", null))
	count(input.authors) > 0
	every a in input.authors {
		a in object.keys(model_families)
	}
	every entry in verdict_author_entries {
		valid_verdict_author_entry(entry)
	}
	verdict_header_author_models != {a | some a in input.authors}
	msg := sprintf("verdict_comment header authors %v mismatch receipt authors %v", [verdict_header_author_models, input.authors])
}

deny contains msg if {
	valid_sha_field("head")
	verdict_header_match[5] != input.head
	msg := sprintf("verdict_comment header Head SHA %s mismatches receipt head %s", [verdict_header_match[5], input.head])
}

deny contains msg if {
	strict_nonneg_int_field("p0")
	verdict_header_match[6] != json.marshal(input.p0)
	msg := sprintf("verdict_comment header P0=%s mismatches receipt p0=%d", [verdict_header_match[6], input.p0])
}

deny contains msg if {
	strict_nonneg_int_field("p1")
	verdict_header_match[7] != json.marshal(input.p1)
	msg := sprintf("verdict_comment header P1=%s mismatches receipt p1=%d", [verdict_header_match[7], input.p1])
}
