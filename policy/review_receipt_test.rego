package research.review_test

import data.research.review
import rego.v1

head_sha := "1111111111111111111111111111111111111111"
base_sha := "2222222222222222222222222222222222222222"

valid_receipt := {
	"head": head_sha,
	"reviewed_head": head_sha,
	"base": base_sha,
	"reviewed_base": base_sha,
	"authors": ["claude-opus-5-6"],
	"reviewer": "gpt-6.3-astra",
	"reviewer_effort": "xhigh",
	"read_only": true,
	"cold_start": true,
	"blind": true,
	"ci_passed": true,
	"local_sensors_passed": true,
	"same_family_waiver_permitted": false,
	"fix_rounds": 1,
	"p0": 0,
	"p1": 0,
	"verdict_comment": "Reviewer: OpenAI gpt-6.3-astra xhigh | Author: Anthropic claude-opus-5-6 | Head: 1111111111111111111111111111111111111111 | P0=0 P1=0\n\nAll gates verified.",
}

test_allow_valid_cross_family_review_receipt if {
	review.allow with input as valid_receipt
}

test_deny_same_family_reviewer if {
	patched := object.union(valid_receipt, {
		"reviewer": "claude-sonnet-5-6",
		"verdict_comment": "Reviewer: Anthropic claude-sonnet-5-6 xhigh | Author: Anthropic claude-opus-5-6 | Head: 1111111111111111111111111111111111111111 | P0=0 P1=0",
	})
	not review.allow with input as patched
}

test_deny_barred_gemini_helium_reviewer if {
	patched := object.union(valid_receipt, {
		"reviewer": "gemini-helium",
		"verdict_comment": "Reviewer: Google gemini-helium high | Author: Anthropic claude-opus-5-6 | Head: 1111111111111111111111111111111111111111 | P0=0 P1=0",
		"reviewer_effort": "high",
	})
	not review.allow with input as patched
}

test_deny_nonzero_p0_or_p1 if {
	patched_p0 := object.union(valid_receipt, {
		"p0": 1,
		"verdict_comment": "Reviewer: OpenAI gpt-6.3-astra xhigh | Author: Anthropic claude-opus-5-6 | Head: 1111111111111111111111111111111111111111 | P0=1 P1=0",
	})
	not review.allow with input as patched_p0

	patched_p1 := object.union(valid_receipt, {
		"p1": 1,
		"verdict_comment": "Reviewer: OpenAI gpt-6.3-astra xhigh | Author: Anthropic claude-opus-5-6 | Head: 1111111111111111111111111111111111111111 | P0=0 P1=1",
	})
	not review.allow with input as patched_p1
}

test_deny_fix_rounds_exceeds_two if {
	patched := object.union(valid_receipt, {"fix_rounds": 3})
	not review.allow with input as patched
}

test_deny_stale_reviewed_head if {
	patched := object.union(valid_receipt, {"reviewed_head": "3333333333333333333333333333333333333333"})
	not review.allow with input as patched
}

test_deny_waiver_or_non_blind_review if {
	not review.allow with input as object.union(valid_receipt, {"same_family_waiver_permitted": true})
	not review.allow with input as object.union(valid_receipt, {"blind": false})
	not review.allow with input as object.union(valid_receipt, {"cold_start": false})
}

test_deny_header_mismatch if {
	patched := object.union(valid_receipt, {
		"verdict_comment": "Reviewer: OpenAI gpt-6.3-astra xhigh | Author: Anthropic claude-opus-5-6 | Head: 4444444444444444444444444444444444444444 | P0=0 P1=0",
	})
	not review.allow with input as patched
}

test_deny_replacement_pr_inherited_budget_exceeded if {
	patched := object.union(valid_receipt, {
		"replaces_pr": 12,
		"inherited_fix_rounds": 2,
		"inherited_open_p0": 0,
		"inherited_open_p1": 0,
		"fix_rounds": 1,
	})
	not review.allow with input as patched
}

test_allow_replacement_pr_after_design_removed_reset if {
	patched := object.union(valid_receipt, {
		"replaces_pr": 12,
		"inherited_fix_rounds": 2,
		"inherited_open_p0": 0,
		"inherited_open_p1": 1,
		"design_removed_verified_by_first_reviewer": true,
		"fix_rounds": 1,
	})
	review.allow with input as patched
}

test_deny_unknown_key if {
	not review.allow with input as object.union(valid_receipt, {"extra_key": 1})
}
