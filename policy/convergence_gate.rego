package research.convergence

import rego.v1

# Approved December 2026 Frontier Triad model families & audit eligibility.
allowed_families := {"anthropic", "openai", "google"}

model_families := {
	"claude-opus-5-6": "anthropic",
	"claude-sonnet-5-6": "anthropic",
	"gpt-6.3-astra": "openai",
	"gemini-4-neon": "google",
	"gemini-4-carbon": "google",
	"gemini-4-hydrogen": "google",
	"gemini-helium": "google",
}

barred_audit_models := {"gemini-helium", "embeddinggemma-2:740m"}

allowed_audit_models := {m |
	some m, _ in model_families
	not m in barred_audit_models
}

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

allowed_terminal_states := {
	"CONVERGED",
	"CONVERGED_WITH_UNCERTAINTY",
	"PARTIALLY_CONVERGED",
	"BLOCKED",
	"ABSTAINED",
}

converged_states := {"CONVERGED", "CONVERGED_WITH_UNCERTAINTY"}

# Closed top-level and nested key sets (100% parity with ConvergenceVerdict).
allowed_input_keys := {
	"schema_version",
	"run_id",
	"topic_pack_id",
	"domain",
	"decision_lens",
	"terminal_state",
	"requires_pit",
	"mac_broker_ports",
	"zero_scraping_bypass",
	"stc_leak_count",
	"facets",
	"stopping",
	"grounding",
	"contradictions",
	"freshness",
	"review",
	"artifact_sha256",
}

allowed_facets_keys := {
	"required_total",
	"required_covered",
	"optional_total",
	"optional_covered",
}

allowed_stopping_keys := {
	"rounds_completed",
	"max_rounds",
	"delta_i_history",
	"kendall_tau",
	"chao1_recall",
	"safe_zero_yield_streak",
	"budget_exhausted",
}

allowed_grounding_keys := {
	"critical_claims_total",
	"critical_claims_triangulated",
	"tier3_only_critical_claims",
	"provenance_cycles",
	"disconfirmation_query_ratio",
	"required_facets_with_disconfirmation",
	"citation_precision_fact",
	"strict_hallucination_rate",
	"necessary_fact_recall",
	"unlinked_report_claims",
}

allowed_contradictions_keys := {
	"suppressed",
	"unresolved_critical",
	"total",
}

allowed_freshness_keys := {
	"ttl_violations",
	"pit_enforced",
	"pit_violations",
}

required_review_keys := {
	"researcher_families",
	"verifier_family",
	"skeptic_family",
	"arbiter_family",
	"same_family_waiver_permitted",
	"cold_start",
	"blind_skeptic",
	"fix_rounds",
	"p0",
	"p1",
}

allowed_review_keys := required_review_keys | {
	"researcher_models",
	"verifier_model",
	"skeptic_model",
	"arbiter_model",
}

allowed_sha_keys := {
	"brief",
	"evidence_ledger",
	"claim_graph",
	"contradictions",
	"convergence_report",
}

max_fix_rounds_limit := 2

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

strict_pos_int_in(obj, field) if {
	strict_nonneg_int_in(obj, field)
	obj[field] >= 1
}

unit_float_in(obj, field) if {
	is_object(obj)
	field in object.keys(obj)
	val := obj[field]
	is_number(val)
	val >= 0.0
	val <= 1.0
}

valid_sha256(s) if {
	is_string(s)
	regex.match(`^[0-9a-f]{64}$`, s)
}

is_converged if {
	is_string(object.get(input, "terminal_state", null))
	input.terminal_state in converged_states
}

is_non_blocked if {
	is_string(object.get(input, "terminal_state", null))
	input.terminal_state in allowed_terminal_states
	input.terminal_state != "BLOCKED"
}

pit_required if {
	object.get(input, "requires_pit", false) == true
}

pit_required if {
	object.get(input, "domain", null) == "macro-public-filings"
}

pit_required if {
	object.get(input, "topic_pack_id", null) == "macro-public-filings"
}

# --- 1. Closed Top-Level & Nested Schema Validation ---

deny contains msg if {
	not is_object(input)
	msg := "convergence_verdict input must be a JSON object"
}

deny contains msg if {
	is_object(input)
	some k in object.keys(input)
	not k in allowed_input_keys
	msg := sprintf("unknown top-level key in convergence_verdict: %q", [k])
}

deny contains msg if {
	is_object(input)
	some k in allowed_input_keys
	not k in object.keys(input)
	msg := sprintf("missing required top-level key in convergence_verdict: %q", [k])
}

deny contains msg if {
	is_object(input)
	object.get(input, "schema_version", null) != "research.convergence-verdict.v1"
	msg := sprintf("schema_version must be \"research.convergence-verdict.v1\", got %s", [json.marshal(object.get(input, "schema_version", null))])
}

deny contains msg if {
	is_object(input)
	not is_string(object.get(input, "run_id", null))
	msg := "run_id must be a non-empty string"
}

deny contains msg if {
	is_string(object.get(input, "run_id", null))
	count(trim_space(input.run_id)) == 0
	msg := "run_id must be non-empty"
}

deny contains msg if {
	is_object(input)
	not object.get(input, "topic_pack_id", null) in allowed_domains
	msg := sprintf("invalid topic_pack_id: %s", [json.marshal(object.get(input, "topic_pack_id", null))])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "domain", null) in allowed_domains
	msg := sprintf("invalid domain: %s", [json.marshal(object.get(input, "domain", null))])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "decision_lens", null) in allowed_decision_lenses
	msg := sprintf("invalid decision_lens: %s", [json.marshal(object.get(input, "decision_lens", null))])
}

deny contains msg if {
	is_object(input)
	not object.get(input, "terminal_state", null) in allowed_terminal_states
	msg := sprintf("invalid terminal_state: %s", [json.marshal(object.get(input, "terminal_state", null))])
}

deny contains msg if {
	is_object(input)
	some bf in ["requires_pit", "zero_scraping_bypass"]
	not is_boolean(object.get(input, bf, null))
	msg := sprintf("field %s must be a boolean", [bf])
}

deny contains msg if {
	is_object(input)
	some nf in ["mac_broker_ports", "stc_leak_count"]
	not strict_nonneg_int_in(input, nf)
	msg := sprintf("field %s must be a strict non-negative integer", [nf])
}

# Nested object closure checks
nested_sections := {
	"facets": allowed_facets_keys,
	"stopping": allowed_stopping_keys,
	"grounding": allowed_grounding_keys,
	"contradictions": allowed_contradictions_keys,
	"freshness": allowed_freshness_keys,
	"artifact_sha256": allowed_sha_keys,
}

deny contains msg if {
	is_object(input)
	some sec, _ in nested_sections
	not is_object(object.get(input, sec, null))
	msg := sprintf("%s must be a JSON object", [sec])
}

deny contains msg if {
	is_object(input)
	some sec, allowed in nested_sections
	sub := object.get(input, sec, null)
	is_object(sub)
	some k in object.keys(sub)
	not k in allowed
	msg := sprintf("unknown key %q in %s", [k, sec])
}

deny contains msg if {
	is_object(input)
	some sec, required in nested_sections
	sub := object.get(input, sec, null)
	is_object(sub)
	some k in required
	not k in object.keys(sub)
	msg := sprintf("missing required key %q in %s", [k, sec])
}

deny contains msg if {
	is_object(input)
	not is_object(object.get(input, "review", null))
	msg := "review must be a JSON object"
}

deny contains msg if {
	sub := object.get(input, "review", null)
	is_object(sub)
	some k in object.keys(sub)
	not k in allowed_review_keys
	msg := sprintf("unknown key %q in review", [k])
}

deny contains msg if {
	sub := object.get(input, "review", null)
	is_object(sub)
	some k in required_review_keys
	not k in object.keys(sub)
	msg := sprintf("missing required key %q in review", [k])
}

# SHA-256 chain validation across all 5 sibling artifacts.
deny contains msg if {
	shas := object.get(input, "artifact_sha256", null)
	is_object(shas)
	some k in allowed_sha_keys
	not valid_sha256(object.get(shas, k, null))
	msg := sprintf("artifact_sha256.%s must be a 64-char lowercase hex SHA-256 digest", [k])
}

# --- 2. G9 Compliance, Unconditional ADR-0002 & STC Isolation (ALL non-BLOCKED) ---

deny contains msg if {
	is_non_blocked
	strict_nonneg_int_in(input, "mac_broker_ports")
	input.mac_broker_ports != 0
	msg := sprintf("ADR-0002 violation: mac_broker_ports must be strictly 0 across all domains unless BLOCKED (got %d)", [input.mac_broker_ports])
}

deny contains msg if {
	is_non_blocked
	input.zero_scraping_bypass != true
	msg := "G9 compliance violation: zero_scraping_bypass must be true unless terminal_state is BLOCKED"
}

deny contains msg if {
	is_non_blocked
	strict_nonneg_int_in(input, "stc_leak_count")
	input.stc_leak_count != 0
	msg := sprintf("G9 STC violation: stc_leak_count (%d) > 0 requires terminal_state BLOCKED", [input.stc_leak_count])
}

# --- 3. G7 Freshness & PIT Causal Wall ---

deny contains msg if {
	fr := object.get(input, "freshness", null)
	is_object(fr)
	some f in ["ttl_violations", "pit_violations"]
	not strict_nonneg_int_in(fr, f)
	msg := sprintf("freshness.%s must be a strict non-negative integer", [f])
}

deny contains msg if {
	fr := object.get(input, "freshness", null)
	is_object(fr)
	not is_boolean(object.get(fr, "pit_enforced", null))
	msg := "freshness.pit_enforced must be a boolean"
}

deny contains msg if {
	is_non_blocked
	pit_required
	fr := object.get(input, "freshness", {})
	object.get(fr, "pit_enforced", null) != true
	msg := "G7 PIT violation: requires_pit==true or macro-public-filings mandates freshness.pit_enforced == true"
}

deny contains msg if {
	is_non_blocked
	fr := object.get(input, "freshness", {})
	strict_nonneg_int_in(fr, "pit_violations")
	fr.pit_violations != 0
	msg := sprintf("G7 PIT causal wall violation: pit_violations (%d) > 0 requires terminal_state BLOCKED", [fr.pit_violations])
}

deny contains msg if {
	is_converged
	fr := object.get(input, "freshness", {})
	strict_nonneg_int_in(fr, "ttl_violations")
	fr.ttl_violations != 0
	msg := sprintf("G7 freshness violation: ttl_violations must be 0 for converged verdict (got %d)", [fr.ttl_violations])
}

# --- 4. G8 Cross-Family Frontier Triad Isolation, Blinding & 2-Round Breaker ---

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	object.get(rev, "same_family_waiver_permitted", null) != false
	msg := "G8 violation: review.same_family_waiver_permitted must be strictly false"
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	object.get(rev, "cold_start", null) != true
	msg := "G8 violation: review.cold_start must be true"
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	object.get(rev, "blind_skeptic", null) != true
	msg := "G8 violation: review.blind_skeptic must be true"
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	some f in ["fix_rounds", "p0", "p1"]
	not strict_nonneg_int_in(rev, f)
	msg := sprintf("review.%s must be a strict non-negative integer", [f])
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	strict_nonneg_int_in(rev, "fix_rounds")
	rev.fix_rounds > max_fix_rounds_limit
	msg := sprintf("G8 breaker violation: review.fix_rounds (%d) exceeds hard limit (%d)", [rev.fix_rounds, max_fix_rounds_limit])
}

deny contains msg if {
	is_non_blocked
	rev := object.get(input, "review", null)
	strict_nonneg_int_in(rev, "p0")
	rev.p0 != 0
	msg := sprintf("non-BLOCKED verdict forbids unresolved P0 findings (got %d)", [rev.p0])
}

deny contains msg if {
	is_converged
	rev := object.get(input, "review", null)
	strict_nonneg_int_in(rev, "p1")
	rev.p1 != 0
	msg := sprintf("converged verdict forbids unresolved P1 findings (got %d)", [rev.p1])
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	not is_array(object.get(rev, "researcher_families", null))
	msg := "review.researcher_families must be a non-empty array of model families"
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_array(object.get(rev, "researcher_families", null))
	count(rev.researcher_families) == 0
	msg := "review.researcher_families must contain at least one family"
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_array(object.get(rev, "researcher_families", null))
	some fam in rev.researcher_families
	not fam in allowed_families
	msg := sprintf("invalid family in review.researcher_families: %v", [fam])
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	some role in ["verifier_family", "skeptic_family", "arbiter_family"]
	val := object.get(rev, role, null)
	val in barred_audit_models
	msg := sprintf("G8 violation: %s (%q) is barred from audit/adjudication", [role, val])
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	some role in ["verifier_family", "skeptic_family", "arbiter_family"]
	val := object.get(rev, role, null)
	not val in barred_audit_models
	not val in allowed_families
	msg := sprintf("invalid family for review.%s: %s", [role, json.marshal(val)])
}

researcher_family_set := {fam |
	rev := object.get(input, "review", {})
	is_array(object.get(rev, "researcher_families", null))
	some fam in rev.researcher_families
	fam in allowed_families
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	some role in ["verifier_family", "skeptic_family", "arbiter_family"]
	fam := object.get(rev, role, null)
	fam in researcher_family_set
	msg := sprintf("G8 cross-family violation: review.%s (%q) overlaps researcher_families %v", [role, fam, researcher_family_set])
}

# Optional model-slug audit checks when caller includes explicit model slugs in review.
deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	"researcher_models" in object.keys(rev)
	not is_array(rev.researcher_models)
	msg := "review.researcher_models must be an array when provided"
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_array(object.get(rev, "researcher_models", null))
	some m in rev.researcher_models
	not m in object.keys(model_families)
	msg := sprintf("unapproved model in review.researcher_models: %v", [m])
}

audit_model_family_map := {
	"verifier_model": "verifier_family",
	"skeptic_model": "skeptic_family",
	"arbiter_model": "arbiter_family",
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	some mfield, _ in audit_model_family_map
	mfield in object.keys(rev)
	m := rev[mfield]
	not m in allowed_audit_models
	msg := sprintf("G8 violation: review.%s (%s) is unapproved or barred (gemini-helium forbidden in audit)", [mfield, json.marshal(m)])
}

deny contains msg if {
	rev := object.get(input, "review", null)
	is_object(rev)
	some mfield, ffield in audit_model_family_map
	mfield in object.keys(rev)
	m := rev[mfield]
	m in allowed_audit_models
	model_families[m] != object.get(rev, ffield, null)
	msg := sprintf("review.%s (%q, family %q) mismatches review.%s (%v)", [mfield, m, model_families[m], ffield, object.get(rev, ffield, null)])
}

# --- 5. G1 MECE Facets & G10 Stopping / Budget Structural Integrity ---

deny contains msg if {
	fac := object.get(input, "facets", null)
	is_object(fac)
	some f in allowed_facets_keys
	not strict_nonneg_int_in(fac, f)
	msg := sprintf("facets.%s must be a strict non-negative integer", [f])
}

deny contains msg if {
	fac := object.get(input, "facets", null)
	strict_nonneg_int_in(fac, "required_covered")
	strict_nonneg_int_in(fac, "required_total")
	fac.required_covered > fac.required_total
	msg := sprintf("facets.required_covered (%d) exceeds required_total (%d)", [fac.required_covered, fac.required_total])
}

deny contains msg if {
	fac := object.get(input, "facets", null)
	strict_nonneg_int_in(fac, "optional_covered")
	strict_nonneg_int_in(fac, "optional_total")
	fac.optional_covered > fac.optional_total
	msg := sprintf("facets.optional_covered (%d) exceeds optional_total (%d)", [fac.optional_covered, fac.optional_total])
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_object(st)
	some f in ["rounds_completed", "max_rounds"]
	not strict_pos_int_in(st, f)
	msg := sprintf("stopping.%s must be a strict positive integer >= 1", [f])
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	strict_pos_int_in(st, "rounds_completed")
	strict_pos_int_in(st, "max_rounds")
	st.rounds_completed > st.max_rounds
	msg := sprintf("G10 budget violation: stopping.rounds_completed (%d) exceeds max_rounds (%d)", [st.rounds_completed, st.max_rounds])
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_object(st)
	not is_array(object.get(st, "delta_i_history", null))
	msg := "stopping.delta_i_history must be an array of numbers in [0, 1]"
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_array(object.get(st, "delta_i_history", null))
	some d in st.delta_i_history
	not valid_unit_num(d)
	msg := sprintf("stopping.delta_i_history entry must be a number in [0.0, 1.0], got %v", [d])
}

valid_unit_num(x) if {
	is_number(x)
	x >= 0.0
	x <= 1.0
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_object(st)
	not strict_nonneg_int_in(st, "safe_zero_yield_streak")
	msg := "stopping.safe_zero_yield_streak must be a strict non-negative integer"
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_object(st)
	not is_boolean(object.get(st, "budget_exhausted", null))
	msg := "stopping.budget_exhausted must be a boolean"
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_object(st)
	tau := object.get(st, "kendall_tau", null)
	tau != null
	not valid_tau(tau)
	msg := sprintf("stopping.kendall_tau must be null or a number in [-1.0, 1.0], got %v", [tau])
}

valid_tau(x) if {
	is_number(x)
	x >= -1.0
	x <= 1.0
}

deny contains msg if {
	st := object.get(input, "stopping", null)
	is_object(st)
	ch := object.get(st, "chao1_recall", null)
	ch != null
	not valid_unit_num(ch)
	msg := sprintf("stopping.chao1_recall must be null or a number in [0.0, 1.0], got %v", [ch])
}

# Grounding & Contradictions type integrity
grounding_int_fields := {
	"critical_claims_total",
	"critical_claims_triangulated",
	"tier3_only_critical_claims",
	"provenance_cycles",
	"required_facets_with_disconfirmation",
	"unlinked_report_claims",
}

grounding_rate_fields := {
	"disconfirmation_query_ratio",
	"citation_precision_fact",
	"strict_hallucination_rate",
	"necessary_fact_recall",
}

deny contains msg if {
	g := object.get(input, "grounding", null)
	is_object(g)
	some f in grounding_int_fields
	not strict_nonneg_int_in(g, f)
	msg := sprintf("grounding.%s must be a strict non-negative integer", [f])
}

deny contains msg if {
	g := object.get(input, "grounding", null)
	is_object(g)
	some f in grounding_rate_fields
	not unit_float_in(g, f)
	msg := sprintf("grounding.%s must be a number in [0.0, 1.0]", [f])
}

deny contains msg if {
	g := object.get(input, "grounding", null)
	strict_nonneg_int_in(g, "critical_claims_triangulated")
	strict_nonneg_int_in(g, "critical_claims_total")
	g.critical_claims_triangulated > g.critical_claims_total
	msg := "grounding.critical_claims_triangulated cannot exceed critical_claims_total"
}

deny contains msg if {
	c := object.get(input, "contradictions", null)
	is_object(c)
	some f in allowed_contradictions_keys
	not strict_nonneg_int_in(c, f)
	msg := sprintf("contradictions.%s must be a strict non-negative integer", [f])
}

deny contains msg if {
	c := object.get(input, "contradictions", null)
	strict_nonneg_int_in(c, "suppressed")
	strict_nonneg_int_in(c, "total")
	c.suppressed > c.total
	msg := "contradictions.suppressed cannot exceed contradictions.total"
}

deny contains msg if {
	c := object.get(input, "contradictions", null)
	strict_nonneg_int_in(c, "unresolved_critical")
	strict_nonneg_int_in(c, "total")
	c.unresolved_critical > c.total
	msg := "contradictions.unresolved_critical cannot exceed contradictions.total"
}

# --- 6. Strict Convergence Gates G1-G6 (CONVERGED & CONVERGED_WITH_UNCERTAINTY) ---

deny contains msg if {
	is_converged
	fac := object.get(input, "facets", {})
	strict_nonneg_int_in(fac, "required_total")
	fac.required_total < 1
	msg := "G1 violation: converged verdict requires >= 1 required facet"
}

deny contains msg if {
	is_converged
	fac := object.get(input, "facets", {})
	strict_nonneg_int_in(fac, "required_covered")
	strict_nonneg_int_in(fac, "required_total")
	fac.required_total >= 1
	fac.required_covered != fac.required_total
	msg := sprintf("G1 MECE coverage violation: required facets %d/%d < 100%%", [fac.required_covered, fac.required_total])
}

deny contains msg if {
	is_converged
	fac := object.get(input, "facets", {})
	strict_nonneg_int_in(fac, "optional_covered")
	strict_nonneg_int_in(fac, "optional_total")
	fac.optional_total > 0
	(fac.optional_covered / fac.optional_total) < 0.85
	msg := sprintf("G1 optional facet coverage %d/%d < 0.85", [fac.optional_covered, fac.optional_total])
}

deny contains msg if {
	is_converged
	st := object.get(input, "stopping", {})
	hist := object.get(st, "delta_i_history", [])
	is_array(hist)
	count(hist) < 2
	msg := "G2 novelty decay requires >= 2 rounds in stopping.delta_i_history"
}

deny contains msg if {
	is_converged
	st := object.get(input, "stopping", {})
	hist := object.get(st, "delta_i_history", [])
	is_array(hist)
	n := count(hist)
	n >= 2
	last_two_bad(hist[n - 2], hist[n - 1])
	msg := sprintf("G2 novelty decay violation: last two delta_i values (%v, %v) must both be <= 0.05", [hist[n - 2], hist[n - 1]])
}

last_two_bad(prev, _) if {
	is_number(prev)
	prev > 0.05
}

last_two_bad(_, curr) if {
	is_number(curr)
	curr > 0.05
}

deny contains msg if {
	is_converged
	object.get(input, "decision_lens", null) == "pareto_mcda_v1"
	st := object.get(input, "stopping", {})
	tau := object.get(st, "kendall_tau", null)
	not is_number(tau)
	msg := "G2 violation: pareto_mcda_v1 converged verdict requires numeric stopping.kendall_tau"
}

deny contains msg if {
	is_converged
	st := object.get(input, "stopping", {})
	tau := object.get(st, "kendall_tau", null)
	is_number(tau)
	tau < 0.95
	msg := sprintf("G2 rank stability violation: stopping.kendall_tau (%v) < 0.95", [tau])
}

deny contains msg if {
	is_converged
	st := object.get(input, "stopping", {})
	ch := object.get(st, "chao1_recall", null)
	is_number(ch)
	ch < 0.90
	msg := sprintf("G2 set exhaustion violation: stopping.chao1_recall (%v) < 0.90", [ch])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	strict_nonneg_int_in(g, "critical_claims_total")
	g.critical_claims_total < 1
	msg := "G3 violation: converged verdict requires >= 1 verified critical claim (otherwise ABSTAINED)"
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	strict_nonneg_int_in(g, "critical_claims_triangulated")
	strict_nonneg_int_in(g, "critical_claims_total")
	g.critical_claims_triangulated != g.critical_claims_total
	msg := sprintf("G3 triangulation violation: %d/%d critical claims meet provenance independence", [g.critical_claims_triangulated, g.critical_claims_total])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	strict_nonneg_int_in(g, "tier3_only_critical_claims")
	g.tier3_only_critical_claims != 0
	msg := "G3 violation: critical claims may never rely solely on Tier-3 sources"
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	strict_nonneg_int_in(g, "provenance_cycles")
	g.provenance_cycles != 0
	msg := sprintf("G3 provenance DAG violation: %d citation cycle(s) detected", [g.provenance_cycles])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	unit_float_in(g, "disconfirmation_query_ratio")
	g.disconfirmation_query_ratio < 0.25
	msg := sprintf("G4 disconfirmation quota violation: ratio %v < 0.25", [g.disconfirmation_query_ratio])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	fac := object.get(input, "facets", {})
	strict_nonneg_int_in(g, "required_facets_with_disconfirmation")
	strict_nonneg_int_in(fac, "required_total")
	g.required_facets_with_disconfirmation < fac.required_total
	msg := sprintf("G4 violation: only %d/%d required facets executed disconfirmation queries", [g.required_facets_with_disconfirmation, fac.required_total])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	unit_float_in(g, "citation_precision_fact")
	g.citation_precision_fact < 0.95
	msg := sprintf("G5 faithfulness violation: citation_precision_fact (%v) < 0.95", [g.citation_precision_fact])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	unit_float_in(g, "strict_hallucination_rate")
	g.strict_hallucination_rate > 0.02
	msg := sprintf("G5 faithfulness violation: strict_hallucination_rate (%v) > 0.02", [g.strict_hallucination_rate])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	unit_float_in(g, "necessary_fact_recall")
	g.necessary_fact_recall < 0.90
	msg := sprintf("G5 faithfulness violation: necessary_fact_recall (%v) < 0.90", [g.necessary_fact_recall])
}

deny contains msg if {
	is_converged
	g := object.get(input, "grounding", {})
	strict_nonneg_int_in(g, "unlinked_report_claims")
	g.unlinked_report_claims != 0
	msg := sprintf("G5 ClaimWriter violation: %d unlinked factual claim(s) in report", [g.unlinked_report_claims])
}

deny contains msg if {
	is_converged
	c := object.get(input, "contradictions", {})
	strict_nonneg_int_in(c, "suppressed")
	c.suppressed != 0
	msg := "G6 violation: silent contradiction suppression is forbidden"
}

# --- 7. Terminal-State Disambiguation (CONVERGED vs CONVERGED_WITH_UNCERTAINTY) ---

deny contains msg if {
	object.get(input, "terminal_state", null) == "CONVERGED"
	c := object.get(input, "contradictions", {})
	strict_nonneg_int_in(c, "unresolved_critical")
	c.unresolved_critical != 0
	msg := "terminal_state CONVERGED requires contradictions.unresolved_critical == 0 (use CONVERGED_WITH_UNCERTAINTY)"
}

deny contains msg if {
	object.get(input, "terminal_state", null) == "CONVERGED_WITH_UNCERTAINTY"
	c := object.get(input, "contradictions", {})
	strict_nonneg_int_in(c, "unresolved_critical")
	c.unresolved_critical == 0
	msg := "terminal_state CONVERGED_WITH_UNCERTAINTY requires >= 1 explicitly framed unresolved critical contradiction"
}
