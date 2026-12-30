package research.convergence_test

import data.research.convergence
import rego.v1

sha_a := "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
sha_b := "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
sha_c := "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
sha_d := "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
sha_e := "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"

valid_converged_pareto := {
	"schema_version": "research.convergence-verdict.v1",
	"run_id": "2026-12-30T0700Z-nyc-produce-winter",
	"topic_pack_id": "nyc-local-consumer",
	"domain": "nyc-local-consumer",
	"decision_lens": "pareto_mcda_v1",
	"terminal_state": "CONVERGED",
	"requires_pit": false,
	"mac_broker_ports": 0,
	"zero_scraping_bypass": true,
	"stc_leak_count": 0,
	"facets": {
		"required_total": 3,
		"required_covered": 3,
		"optional_total": 2,
		"optional_covered": 2,
	},
	"stopping": {
		"rounds_completed": 3,
		"max_rounds": 6,
		"delta_i_history": [0.42, 0.04, 0.01],
		"kendall_tau": 0.97,
		"chao1_recall": null,
		"safe_zero_yield_streak": 0,
		"budget_exhausted": false,
	},
	"grounding": {
		"critical_claims_total": 6,
		"critical_claims_triangulated": 6,
		"tier3_only_critical_claims": 0,
		"provenance_cycles": 0,
		"disconfirmation_query_ratio": 0.30,
		"required_facets_with_disconfirmation": 3,
		"citation_precision_fact": 0.98,
		"strict_hallucination_rate": 0.01,
		"necessary_fact_recall": 0.94,
		"unlinked_report_claims": 0,
	},
	"contradictions": {
		"suppressed": 0,
		"unresolved_critical": 0,
		"total": 1,
	},
	"freshness": {
		"ttl_violations": 0,
		"pit_enforced": false,
		"pit_violations": 0,
	},
	"review": {
		"researcher_families": ["anthropic"],
		"verifier_family": "openai",
		"skeptic_family": "google",
		"arbiter_family": "openai",
		"same_family_waiver_permitted": false,
		"cold_start": true,
		"blind_skeptic": true,
		"fix_rounds": 1,
		"p0": 0,
		"p1": 0,
	},
	"artifact_sha256": {
		"brief": sha_a,
		"evidence_ledger": sha_b,
		"claim_graph": sha_c,
		"contradictions": sha_d,
		"convergence_report": sha_e,
	},
}

# 1. Valid CONVERGED Pareto verdict passes.
test_allow_valid_converged_pareto if {
	convergence.allow with input as valid_converged_pareto
}

# 2. Valid CONVERGED_WITH_UNCERTAINTY passes when unresolved_critical >= 1 and suppressed == 0.
test_allow_converged_with_uncertainty if {
	verdict := object.union(valid_converged_pareto, {
		"terminal_state": "CONVERGED_WITH_UNCERTAINTY",
		"contradictions": {"suppressed": 0, "unresolved_critical": 1, "total": 2},
	})
	convergence.allow with input as verdict
}

# 3. Valid macro-public-filings verdict with PIT enforced and zero broker ports passes.
test_allow_valid_macro_public_filings_pit if {
	verdict := object.union(valid_converged_pareto, {
		"topic_pack_id": "macro-public-filings",
		"domain": "macro-public-filings",
		"decision_lens": "pit_falsification_v1",
		"requires_pit": true,
		"stopping": object.union(valid_converged_pareto.stopping, {"kendall_tau": null}),
		"freshness": {"ttl_violations": 0, "pit_enforced": true, "pit_violations": 0},
	})
	convergence.allow with input as verdict
}

# 4. Valid PARTIALLY_CONVERGED, ABSTAINED, and BLOCKED terminal states pass fail-closed schema.
test_allow_non_converged_terminal_states if {
	partial := object.union(valid_converged_pareto, {
		"terminal_state": "PARTIALLY_CONVERGED",
		"facets": {"required_total": 3, "required_covered": 2, "optional_total": 2, "optional_covered": 1},
		"stopping": object.union(valid_converged_pareto.stopping, {"budget_exhausted": true}),
		"review": object.union(valid_converged_pareto.review, {"p1": 1}),
	})
	convergence.allow with input as partial

	abstained := object.union(valid_converged_pareto, {
		"terminal_state": "ABSTAINED",
		"grounding": object.union(valid_converged_pareto.grounding, {
			"critical_claims_total": 0,
			"critical_claims_triangulated": 0,
		}),
	})
	convergence.allow with input as abstained

	blocked := object.union(valid_converged_pareto, {
		"terminal_state": "BLOCKED",
		"mac_broker_ports": 1,
		"zero_scraping_bypass": false,
		"stc_leak_count": 1,
		"review": object.union(valid_converged_pareto.review, {"p0": 1}),
	})
	convergence.allow with input as blocked
}

# 5. Same-family verifier overlaps researcher_families -> DENIED.
test_deny_same_family_verifier if {
	verdict := object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"verifier_family": "anthropic"}),
	})
	not convergence.allow with input as verdict
}

# 6. Same-family waiver flag or missing cold_start/blind_skeptic -> DENIED.
test_deny_waiver_or_unblinded_review if {
	not convergence.allow with input as object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"same_family_waiver_permitted": true}),
	})
	not convergence.allow with input as object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"cold_start": false}),
	})
	not convergence.allow with input as object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"blind_skeptic": false}),
	})
}

# 7. Barred gemini-helium in skeptic_family or optional skeptic_model -> DENIED.
test_deny_barred_gemini_helium_skeptic if {
	verdict_fam := object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"skeptic_family": "gemini-helium"}),
	})
	not convergence.allow with input as verdict_fam

	verdict_mod := object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"skeptic_model": "gemini-helium"}),
	})
	not convergence.allow with input as verdict_mod
}

# 8. fix_rounds > 2 trips hard circuit breaker -> DENIED.
test_deny_fix_rounds_exceeds_breaker if {
	verdict := object.union(valid_converged_pareto, {
		"review": object.union(valid_converged_pareto.review, {"fix_rounds": 3}),
	})
	not convergence.allow with input as verdict
}

# 9. Tier-3-only critical claim -> DENIED.
test_deny_tier3_only_critical_claim if {
	verdict := object.union(valid_converged_pareto, {
		"grounding": object.union(valid_converged_pareto.grounding, {"tier3_only_critical_claims": 1}),
	})
	not convergence.allow with input as verdict
}

# 10. Provenance cycle detected -> DENIED.
test_deny_provenance_cycle if {
	verdict := object.union(valid_converged_pareto, {
		"grounding": object.union(valid_converged_pareto.grounding, {"provenance_cycles": 1}),
	})
	not convergence.allow with input as verdict
}

# 11. Disconfirmation query ratio below 0.25 -> DENIED.
test_deny_missing_disconfirmation_quota if {
	verdict := object.union(valid_converged_pareto, {
		"grounding": object.union(valid_converged_pareto.grounding, {"disconfirmation_query_ratio": 0.15}),
	})
	not convergence.allow with input as verdict
}

# 12. Silent contradiction suppression -> DENIED.
test_deny_suppressed_contradiction if {
	verdict := object.union(valid_converged_pareto, {
		"contradictions": {"suppressed": 1, "unresolved_critical": 0, "total": 2},
	})
	not convergence.allow with input as verdict
}

# 13. Unresolved critical contradiction claimed as CONVERGED (or 0 claimed as CONVERGED_WITH_UNCERTAINTY) -> DENIED.
test_deny_unresolved_conflict_claimed_converged if {
	verdict := object.union(valid_converged_pareto, {
		"terminal_state": "CONVERGED",
		"contradictions": {"suppressed": 0, "unresolved_critical": 1, "total": 2},
	})
	not convergence.allow with input as verdict

	verdict_inv := object.union(valid_converged_pareto, {
		"terminal_state": "CONVERGED_WITH_UNCERTAINTY",
		"contradictions": {"suppressed": 0, "unresolved_critical": 0, "total": 1},
	})
	not convergence.allow with input as verdict_inv
}

# 14. macro-public-filings broker port bleed -> DENIED.
test_deny_macro_public_filings_broker_port_bleed if {
	verdict := object.union(valid_converged_pareto, {
		"topic_pack_id": "macro-public-filings",
		"domain": "macro-public-filings",
		"decision_lens": "pit_falsification_v1",
		"requires_pit": true,
		"mac_broker_ports": 1,
		"freshness": {"ttl_violations": 0, "pit_enforced": true, "pit_violations": 0},
	})
	not convergence.allow with input as verdict
}

# 15. Custom domain broker port bleed (proves unconditional ADR-0002 with zero domain bypass!) -> DENIED.
test_deny_custom_domain_broker_port_bleed if {
	verdict := object.union(valid_converged_pareto, {
		"topic_pack_id": "custom",
		"domain": "custom",
		"decision_lens": "custom_rubric_v1",
		"mac_broker_ports": 1,
	})
	not convergence.allow with input as verdict
}

# 16. PIT violation on macro-public-filings OR requires_pit==true custom domain -> DENIED.
test_deny_pit_enforcement_and_violations if {
	macro_no_pit := object.union(valid_converged_pareto, {
		"topic_pack_id": "macro-public-filings",
		"domain": "macro-public-filings",
		"decision_lens": "pit_falsification_v1",
		"requires_pit": false,
		"freshness": {"ttl_violations": 0, "pit_enforced": false, "pit_violations": 0},
	})
	not convergence.allow with input as macro_no_pit

	custom_pit_breach := object.union(valid_converged_pareto, {
		"topic_pack_id": "custom",
		"domain": "custom",
		"decision_lens": "custom_rubric_v1",
		"requires_pit": true,
		"freshness": {"ttl_violations": 0, "pit_enforced": true, "pit_violations": 1},
	})
	not convergence.allow with input as custom_pit_breach
}

# 17. Search-Time Contamination leak on non-BLOCKED verdict -> DENIED.
test_deny_stc_leak_non_blocked if {
	verdict := object.union(valid_converged_pareto, {
		"terminal_state": "PARTIALLY_CONVERGED",
		"stc_leak_count": 1,
	})
	not convergence.allow with input as verdict
}

# 18. Unknown top-level key rejected by closed schema -> DENIED.
test_deny_unknown_top_level_key if {
	verdict := object.union(valid_converged_pareto, {"undocumented_bypass": true})
	not convergence.allow with input as verdict
}

# 19. Novelty not decayed or unlinked ClaimWriter claims -> DENIED.
test_deny_novelty_not_decayed_or_unlinked_claims if {
	bad_novelty := object.union(valid_converged_pareto, {
		"stopping": object.union(valid_converged_pareto.stopping, {"delta_i_history": [0.35, 0.08, 0.03]}),
	})
	not convergence.allow with input as bad_novelty

	bad_claims := object.union(valid_converged_pareto, {
		"grounding": object.union(valid_converged_pareto.grounding, {"unlinked_report_claims": 1}),
	})
	not convergence.allow with input as bad_claims
}

# 20. Budget ceiling rounds_completed > max_rounds or Chao1 < 0.90 -> DENIED.
test_deny_budget_overflow_and_chao1_recall if {
	over_budget := object.union(valid_converged_pareto, {
		"stopping": object.union(valid_converged_pareto.stopping, {"rounds_completed": 7, "max_rounds": 6}),
	})
	not convergence.allow with input as over_budget

	low_chao1 := object.union(valid_converged_pareto, {
		"stopping": object.union(valid_converged_pareto.stopping, {"chao1_recall": 0.82}),
	})
	not convergence.allow with input as low_chao1
}
