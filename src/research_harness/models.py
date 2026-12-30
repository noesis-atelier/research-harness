"""Pydantic v2 contract models for the Research Convergence Harness."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

_DOM_RE = (
    r"^(general-universal|nyc-local-consumer|tech-incentives|"
    r"fda-biomed|macro-public-filings|custom)$"
)
_LENS_RE = (
    r"^(pareto_mcda_v1|eligibility_roi_v1|grade_reg_tree_v1|"
    r"pit_falsification_v1|custom_rubric_v1)$"
)
_ST_RE = r"^(CONVERGED|CONVERGED_WITH_UNCERTAINTY|PARTIALLY_CONVERGED|BLOCKED|ABSTAINED)$"

Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
NonEmpty = Annotated[str, Field(min_length=1)]
NonNeg = Annotated[int, Field(ge=0)]
UnitFloat = Annotated[float, Field(ge=0.0, le=1.0)]
Domain = Annotated[str, Field(pattern=_DOM_RE)]
DecisionLens = Annotated[str, Field(pattern=_LENS_RE)]
TerminalState = Annotated[str, Field(pattern=_ST_RE)]
ModelFamily = Literal["anthropic", "openai", "google"]
MODEL_FAMILIES: dict[str, ModelFamily] = {
    "claude-opus-5-6": "anthropic",
    "claude-sonnet-5-6": "anthropic",
    "gpt-6.3-astra": "openai",
    "gemini-4-neon": "google",
    "gemini-4-carbon": "google",
    "gemini-4-hydrogen": "google",
    "gemini-helium": "google",
}
BARRED_AUDIT_MODELS = frozenset({"gemini-helium", "embeddinggemma-2:740m"})


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Open(BaseModel):
    model_config = ConfigDict(extra="allow")


class Brief(_Open):
    run_id: NonEmpty
    topic_pack_id: NonEmpty
    domain: Domain
    decision_lens: DecisionLens
    as_of_utc: NonEmpty
    requires_pit: bool = False
    pit_cutoff_utc: str = ""
    question: str = Field(min_length=3)
    roles: dict[str, Any] = Field(default_factory=dict)
    budgets: dict[str, Any] = Field(default_factory=dict)
    compliance: dict[str, Any] = Field(default_factory=dict)
    facets: list[dict[str, Any]] = Field(default_factory=list)


class EvidenceRecord(_Open):
    evidence_id: str = Field(pattern=r"^E-[0-9]{4,}$")
    round: int = Field(ge=1)
    facet_id: NonEmpty
    query_id: str = Field(pattern=r"^Q-[0-9]{4,}$")
    query_polarity: Literal["baseline", "confirm", "disconfirm"]
    connector_id: NonEmpty
    compliance_mode: NonEmpty
    origin_root_id: str = Field(min_length=3)
    syndication_of: str | None = None
    cites_primary_ids: list[str] = Field(default_factory=list)
    source_tier: int = Field(ge=0, le=3)
    published_at_utc: str | None = None
    retrieved_at_utc: NonEmpty
    content_sha256: Sha256
    http_status: int = Field(ge=200, le=299)
    stc_clean: bool = True


class ClaimNode(_Open):
    claim_id: str = Field(pattern=r"^C-[0-9]{4,}$")
    facet_id: NonEmpty
    criticality: Literal["critical", "high", "medium", "low"]
    statement: str = Field(min_length=5)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    highest_source_tier: int = Field(ge=0, le=3)
    is_tier0_sole_authority: bool = False
    entailment_verdict: Literal["SUPPORTED", "PARTIALLY_SUPPORTED", "NOT_SUPPORTED", "CONTRADICTED"]


class ClaimGraph(_Open):
    run_id: NonEmpty
    brief_sha256: Sha256
    evidence_ledger_sha256: Sha256
    facet_status: list[dict[str, Any]] = Field(min_length=1)
    round_metrics: list[dict[str, Any]] = Field(min_length=1)
    claims: list[ClaimNode] = Field(default_factory=list)
    decision_lens: DecisionLens


class Contradiction(_Open):
    conflict_id: str = Field(pattern=r"^X-[0-9]{4,}$")
    claim_ids: list[str] = Field(min_length=1)
    severity: Literal["critical", "major", "minor"]
    status: Literal["RESOLVED", "UNRESOLVED_DISAGREEMENT", "BLOCKED_MISSING_PRIMARY"]
    suppressed: bool = False


class FacetsSummary(_Strict):
    required_total: NonNeg
    required_covered: NonNeg
    optional_total: NonNeg
    optional_covered: NonNeg


class StoppingSummary(_Strict):
    rounds_completed: int = Field(ge=1)
    max_rounds: int = Field(ge=1)
    delta_i_history: list[float]
    kendall_tau: float | None = Field(default=None, ge=-1.0, le=1.0)
    chao1_recall: UnitFloat | None = None
    safe_zero_yield_streak: NonNeg = 0
    budget_exhausted: bool = False


class GroundingSummary(_Strict):
    critical_claims_total: NonNeg
    critical_claims_triangulated: NonNeg
    tier3_only_critical_claims: NonNeg
    provenance_cycles: NonNeg
    disconfirmation_query_ratio: UnitFloat
    required_facets_with_disconfirmation: NonNeg
    citation_precision_fact: UnitFloat
    strict_hallucination_rate: UnitFloat
    necessary_fact_recall: UnitFloat
    unlinked_report_claims: NonNeg


class ContradictionsSummary(_Strict):
    suppressed: NonNeg
    unresolved_critical: NonNeg
    total: NonNeg


class FreshnessSummary(_Strict):
    ttl_violations: NonNeg
    pit_enforced: bool
    pit_violations: NonNeg


class ReviewSummary(_Strict):
    researcher_families: list[str] = Field(min_length=1)
    verifier_family: NonEmpty
    skeptic_family: NonEmpty
    arbiter_family: NonEmpty
    same_family_waiver_permitted: bool = False
    cold_start: bool = True
    blind_skeptic: bool = True
    fix_rounds: NonNeg
    p0: NonNeg
    p1: NonNeg


class ArtifactDigests(_Strict):
    brief: Sha256
    evidence_ledger: Sha256
    claim_graph: Sha256
    contradictions: Sha256
    convergence_report: Sha256


class ConvergenceVerdict(_Strict):
    schema_version: Literal["research.convergence-verdict.v1"] = "research.convergence-verdict.v1"
    run_id: NonEmpty
    topic_pack_id: NonEmpty
    domain: Domain
    decision_lens: DecisionLens
    terminal_state: TerminalState
    requires_pit: bool
    mac_broker_ports: NonNeg
    zero_scraping_bypass: bool
    stc_leak_count: NonNeg
    facets: FacetsSummary
    stopping: StoppingSummary
    grounding: GroundingSummary
    contradictions: ContradictionsSummary
    freshness: FreshnessSummary
    review: ReviewSummary
    artifact_sha256: ArtifactDigests


class TopicPack(_Open):
    schema_version: Literal["research-harness.topic-pack.v1"]
    pack: dict[str, Any]
    compliance: dict[str, Any]
    source_tiers: dict[str, Any] = Field(default_factory=dict)
    connectors: list[dict[str, Any]] = Field(default_factory=list)
    mcp_servers: list[dict[str, Any]] = Field(default_factory=list)
    rubric: dict[str, Any] = Field(default_factory=dict)


class EcosystemManifest(_Open):
    schema_version: Literal["research.ecosystem-manifest.v1"]
    meta: dict[str, Any]
    budget: dict[str, Any]
    frontier_models: dict[str, Any]
    network: dict[str, Any]
