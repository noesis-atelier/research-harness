package research.topic_isolation_test

import data.research.topic_isolation
import rego.v1

valid_sha := "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

valid_paths := {
	"brief": "brief.toml",
	"evidence_dir": "evidence",
	"warc_dir": "evidence/warc",
	"lancedb_dir": "evidence/lancedb",
	"duckdb_path": "evidence/duckdb/landscape.duckdb",
	"cbm_cache_dir": ".cache/cbm",
	"runs_dir": "runs",
	"landscape_dir": "landscape",
	"rejected_log": "landscape/rejected_log.json",
	"mcp_local_file": ".mcp.local.json",
}

valid_local_topic := {
	"schema_version": "research.topic-workspace.v1",
	"topic_slug": "nyc-winter-produce",
	"domain": "nyc-local-consumer",
	"topic_pack_id": "nyc-local-consumer",
	"topic_pack_sha256": valid_sha,
	"decision_lens": "pareto_mcda_v1",
	"isolation_mode": "local_isolated",
	"is_template": false,
	"ecosystem_boundary": "ecosystem2-non-trading",
	"mac_broker_ports": 0,
	"zero_scraping_bypass": true,
	"paths": valid_paths,
	"xerj_url": "http://127.0.0.1:9200",
	"xerj_prefix": "rh-topic-nyc-winter-produce",
	"has_cross_topic_symlinks": false,
	"mcp_local_has_inline_secrets": false,
	"tracked_in_public_hub": false,
	"mode_octal": "0755",
	"git_remotes_count": 0,
}

# --- Positive Tests ---

test_allow_valid_local_isolated_topic if {
	topic_isolation.allow with input as valid_local_topic
}

test_allow_valid_template_with_empty_sha_and_tracked_true if {
	tpl := object.union(valid_local_topic, {
		"topic_slug": "replace-with-topic-slug",
		"domain": "general-universal",
		"topic_pack_id": "general-universal",
		"topic_pack_sha256": "",
		"decision_lens": "custom_rubric_v1",
		"is_template": true,
		"xerj_prefix": "rh-topic-replace-with-topic-slug",
		"tracked_in_public_hub": true,
	})
	topic_isolation.allow with input as tpl
}

test_allow_valid_vault_private_topic if {
	vault := object.union(valid_local_topic, {
		"domain": "macro-public-filings",
		"topic_pack_id": "macro-public-filings",
		"decision_lens": "pit_falsification_v1",
		"isolation_mode": "vault_private",
		"xerj_prefix": "rv-topic-nyc-winter-produce",
		"git_remotes_count": 1,
	})
	topic_isolation.allow with input as vault
}

test_allow_valid_airgapped_chmod_700_topic if {
	airgapped := object.union(valid_local_topic, {
		"isolation_mode": "airgapped_chmod_700",
		"mode_octal": "0700",
		"git_remotes_count": 0,
	})
	topic_isolation.allow with input as airgapped
}

# --- Negative Tests ---

test_deny_wrong_schema_version if {
	patched := object.union(valid_local_topic, {"schema_version": "research.topic-workspace.v2"})
	not topic_isolation.allow with input as patched
}

test_deny_unknown_or_missing_top_level_key if {
	extra := object.union(valid_local_topic, {"rogue_field": true})
	not topic_isolation.allow with input as extra

	missing := object.remove(valid_local_topic, ["xerj_prefix"])
	not topic_isolation.allow with input as missing
}

test_deny_invalid_topic_slug if {
	bad_slugs := [
		"a",
		"-leading-dash",
		"UpperCase",
		"has_underscore",
		"../escape",
		"slug with space",
		"",
	]
	every s in bad_slugs {
		patched := object.union(valid_local_topic, {"topic_slug": s})
		not topic_isolation.allow with input as patched
	}
}

test_deny_invalid_domain_and_decision_lens if {
	bad_dom := object.union(valid_local_topic, {"domain": "equities-trading"})
	not topic_isolation.allow with input as bad_dom

	bad_lens := object.union(valid_local_topic, {"decision_lens": "alpha_execution_v1"})
	not topic_isolation.allow with input as bad_lens
}

test_deny_invalid_isolation_mode if {
	patched := object.union(valid_local_topic, {"isolation_mode": "shared_global"})
	not topic_isolation.allow with input as patched
}

test_deny_wrong_ecosystem_boundary if {
	patched := object.union(valid_local_topic, {"ecosystem_boundary": "ecosystem1-trading"})
	not topic_isolation.allow with input as patched
}

test_deny_nonzero_or_invalid_mac_broker_ports if {
	bad_vals := [1, 4001, -1, 0.5, "0", false]
	every v in bad_vals {
		patched := object.union(valid_local_topic, {"mac_broker_ports": v})
		not topic_isolation.allow with input as patched
	}
}

test_deny_scraping_bypass_disabled if {
	patched := object.union(valid_local_topic, {"zero_scraping_bypass": false})
	not topic_isolation.allow with input as patched
}

test_deny_empty_or_malformed_pack_sha256 if {
	empty_non_tpl := object.union(valid_local_topic, {"topic_pack_sha256": ""})
	not topic_isolation.allow with input as empty_non_tpl

	short_non_tpl := object.union(valid_local_topic, {"topic_pack_sha256": "deadbeef"})
	not topic_isolation.allow with input as short_non_tpl

	upper_non_tpl := object.union(valid_local_topic, {"topic_pack_sha256": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"})
	not topic_isolation.allow with input as upper_non_tpl

	malformed_tpl := object.union(valid_local_topic, {
		"is_template": true,
		"topic_pack_sha256": "not-a-valid-sha",
	})
	not topic_isolation.allow with input as malformed_tpl
}

test_deny_unsafe_workspace_paths if {
	bad_paths := [
		"/etc/passwd",
		"/home/alice/topic",
		"evidence/home/leak",
		"/tmp/scratch",
		"evidence/tmp/scratch",
		"../other-topic/evidence",
		"evidence/../../escape",
		"..",
		"evidence\\..\\escape",
		"C:\\Users\\alice\\topic",
		"D:/topic/evidence",
		"~/private-topic",
		"",
		"   ",
	]
	every p in bad_paths {
		patched := object.union(valid_local_topic, {"paths": object.union(valid_paths, {"evidence_dir": p})})
		not topic_isolation.allow with input as patched
	}
}

test_deny_non_loopback_or_wrong_xerj_url if {
	bad_urls := [
		"http://0.0.0.0:9200",
		"http://127.0.0.1:9201",
		"https://xerj.example.com",
		"http://localhost:9200",
	]
	every u in bad_urls {
		patched := object.union(valid_local_topic, {"xerj_url": u})
		not topic_isolation.allow with input as patched
	}
}

test_deny_invalid_or_shared_xerj_prefix if {
	bad_prefixes := [
		"research-harness",
		"shared-global",
		"rh-topic-",
		"rv-topic-",
		"rh-topic-UPPER",
		"rh-topic-../escape",
	]
	every p in bad_prefixes {
		patched := object.union(valid_local_topic, {"xerj_prefix": p})
		not topic_isolation.allow with input as patched
	}
}

test_deny_cross_topic_symlinks if {
	patched := object.union(valid_local_topic, {"has_cross_topic_symlinks": true})
	not topic_isolation.allow with input as patched
}

test_deny_mcp_local_inline_secrets if {
	patched := object.union(valid_local_topic, {"mcp_local_has_inline_secrets": true})
	not topic_isolation.allow with input as patched
}

test_deny_non_template_tracked_in_public_hub if {
	patched := object.union(valid_local_topic, {"tracked_in_public_hub": true})
	not topic_isolation.allow with input as patched
}

test_deny_airgapped_mode_violations if {
	loose_mode := object.union(valid_local_topic, {
		"isolation_mode": "airgapped_chmod_700",
		"mode_octal": "0755",
		"git_remotes_count": 0,
	})
	not topic_isolation.allow with input as loose_mode

	with_remote := object.union(valid_local_topic, {
		"isolation_mode": "airgapped_chmod_700",
		"mode_octal": "0700",
		"git_remotes_count": 1,
	})
	not topic_isolation.allow with input as with_remote
}
