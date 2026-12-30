"""Deterministic G1-G10 convergence metrics, provenance DAG, and OPA verdict builder."""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from research_harness import VERDICT_SCHEMA_VERSION
from research_harness import models as m
from research_harness.manifest import sha256_file
from research_harness.models import BARRED_AUDIT_MODELS, MODEL_FAMILIES

ARTIFACT_FILES = (
    ("brief", "brief.toml"),
    ("evidence_ledger", "evidence_ledger.jsonl"),
    ("claim_graph", "claim_graph.json"),
    ("contradictions", "contradictions.json"),
    ("convergence_report", "convergence_report.md"),
)


def _make[T: BaseModel](cls: type[T], *vals: Any) -> T:
    return cls.model_validate(dict(zip(cls.model_fields, vals, strict=True)))


def parse_utc(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def compute_mece_coverage(facets: Sequence[Mapping[str, Any]]) -> m.FacetsSummary:
    req = [f for f in facets if f.get("priority") == "required"]
    opt = [f for f in facets if f.get("priority") == "optional"]
    rc, oc = sum(bool(f.get("covered")) for f in req), sum(bool(f.get("covered")) for f in opt)
    return _make(m.FacetsSummary, len(req), rc, len(opt), oc)


def compute_marginal_novelty(new_claims: int, total_claims: int) -> float:
    return max(0.0, min(1.0, new_claims / max(1, total_claims)))


def compute_kendall_tau(rank_a: Sequence[str], rank_b: Sequence[str]) -> float:
    pos = {item: idx for idx, item in enumerate(rank_b)}
    sh = [x for x in rank_a if x in pos]
    n = len(sh)
    if n <= 1:
        return 1.0
    conc = sum(pos[sh[i]] < pos[sh[j]] for i in range(n) for j in range(i + 1, n))
    return (2 * conc - n * (n - 1) // 2) / (n * (n - 1) // 2)


def compute_chao1_recall(entity_counts: Mapping[str, int]) -> float:
    obs = [c for c in entity_counts.values() if c >= 1]
    if not obs:
        return 0.0
    n_obs, f1 = len(obs), sum(c == 1 for c in obs)
    return 1.0 if f1 == 0 else n_obs / (n_obs + f1 * f1 / (2.0 * max(1, sum(c == 2 for c in obs))))


def analyze_provenance_dag(records: Sequence[m.EvidenceRecord]) -> tuple[dict[str, str], int]:
    by_id = {r.evidence_id: r for r in records}
    adj = {
        r.evidence_id: [c for c in r.cites_primary_ids if c in by_id]
        + ([r.syndication_of] if r.syndication_of in by_id else [])
        for r in records
    }
    st, cycles = {eid: 0 for eid in by_id}, 0

    def _dfs(node: str) -> None:
        nonlocal cycles
        st[node] = 1
        for nxt in adj[node]:
            if st[nxt] == 1:
                cycles += 1
            elif st[nxt] == 0:
                _dfs(nxt)
        st[node] = 2

    for eid in by_id:
        if st[eid] == 0:
            _dfs(eid)
    roots: dict[str, str] = {}
    for eid, cur in by_id.items():
        seen = {eid}
        while cur.syndication_of in by_id and cur.syndication_of not in seen:
            seen.add(cur.syndication_of)
            cur = by_id[cur.syndication_of]
        roots[eid] = cur.origin_root_id
    return roots, cycles


def effective_independent_origins(
    ids: Sequence[str], by_id: Mapping[str, m.EvidenceRecord], roots: Mapping[str, str]
) -> set[str]:
    return {roots.get(eid, by_id[eid].origin_root_id) for eid in ids if eid in by_id}


def compute_disconfirmation_metrics(
    records: Sequence[m.EvidenceRecord], req_facets: set[str]
) -> tuple[float, int]:
    qpol: dict[str, str] = {}
    for r in records:
        if qpol.get(r.query_id) != "disconfirm":
            qpol[r.query_id] = r.query_polarity
    req_d = {
        r.facet_id for r in records if r.query_polarity == "disconfirm" and r.facet_id in req_facets
    }
    return sum(p == "disconfirm" for p in qpol.values()) / max(1, len(qpol)), len(req_d)


def check_freshness_and_pit(
    records: Sequence[m.EvidenceRecord],
    ttls: Mapping[str, int],
    as_of_utc: str,
    requires_pit: bool,
    pit_cutoff_utc: str = "",
) -> tuple[int, int]:
    as_of = parse_utc(as_of_utc)
    cut = parse_utc(pit_cutoff_utc) if (requires_pit and pit_cutoff_utc) else None
    ttl_b = pit_b = 0
    for r in records:
        pub = parse_utc(r.published_at_utc) if r.published_at_utc else None
        ttl_b += int(
            pub is not None and (as_of - pub).total_seconds() / 3600 > ttls.get(r.facet_id, 2160)
        )
        if requires_pit:
            pit_b += int(cut is None or pub is None or pub > cut)
            pit_b += int(cut is None or parse_utc(r.retrieved_at_utc) > cut)
    return ttl_b, pit_b


def check_cross_family_isolation(
    researcher_models: Sequence[str],
    verifier_model: str,
    skeptic_model: str,
    arbiter_model: str,
    *,
    same_family_waiver_permitted: bool = False,
    cold_start: bool = True,
    blind_skeptic: bool = True,
) -> list[str]:
    errs = ["same_family_waiver_permitted must be false"] if same_family_waiver_permitted else []
    if not cold_start or not blind_skeptic:
        errs.append("cold_start and blind_skeptic must both be true")
    rf = {MODEL_FAMILIES[x] for x in researcher_models if x in MODEL_FAMILIES}
    errs.extend(f"unapproved researcher: {x}" for x in researcher_models if x not in MODEL_FAMILIES)
    for role, mod in (
        ("verifier", verifier_model),
        ("skeptic", skeptic_model),
        ("arbiter", arbiter_model),
    ):
        if mod in BARRED_AUDIT_MODELS or mod not in MODEL_FAMILIES:
            errs.append(f"barred/unapproved {role}: {mod}")
        elif MODEL_FAMILIES[mod] in rf:
            errs.append(f"cross-family violation: {role} {mod} overlaps researcher")
    return errs


def verify_artifact_digests(run_dir: Path, verdict: m.ConvergenceVerdict) -> list[str]:
    d = verdict.artifact_sha256.model_dump()
    return [
        f"sha256 mismatch: {fn}"
        for k, fn in ARTIFACT_FILES
        if not (run_dir / fn).is_file() or sha256_file(run_dir / fn) != d[k]
    ]


def evaluate_run_dir(run_dir: Path) -> m.ConvergenceVerdict:
    b = m.Brief.model_validate(tomllib.loads((run_dir / "brief.toml").read_text("utf-8")))
    ln_txt = (run_dir / "evidence_ledger.jsonl").read_text("utf-8").splitlines()
    recs = [m.EvidenceRecord.model_validate_json(x) for x in ln_txt if x.strip()]
    cg = m.ClaimGraph.model_validate_json((run_dir / "claim_graph.json").read_text("utf-8"))
    cs_raw = json.loads((run_dir / "contradictions.json").read_text("utf-8"))
    cs = [m.Contradiction.model_validate(x) for x in cs_raw.get("contradictions", [])]
    anc = set(re.findall(r"C-[0-9]{4,}", (run_dir / "convergence_report.md").read_text("utf-8")))
    by_id, (roots, cyc) = {r.evidence_id: r for r in recs}, analyze_provenance_dag(recs)
    fac = compute_mece_coverage(cg.facet_status)
    req_ids = {str(f["facet_id"]) for f in b.facets if f.get("priority") == "required"}
    ttls = {str(f["facet_id"]): int(f.get("freshness_ttl_hours", 2160)) for f in b.facets}
    dis_r, req_dis = compute_disconfirmation_metrics(recs, req_ids)
    req_pit = b.requires_pit or b.domain == "macro-public-filings"
    ttl_b, pit_b = check_freshness_and_pit(recs, ttls, b.as_of_utc, req_pit, b.pit_cutoff_utc)
    crit = [c for c in cg.claims if c.criticality in ("critical", "high")]
    tri = sum(
        len(effective_independent_origins(c.supporting_evidence_ids, by_id, roots)) >= 2
        or (c.is_tier0_sole_authority and c.highest_source_tier == 0)
        for c in crit
    )
    t3, unl = (
        sum(c.highest_source_tier >= 3 for c in crit),
        sum(c.claim_id not in anc for c in crit),
    )
    rl = b.roles
    r_m = list(rl.get("researcher_models", ["claude-opus-5-6"]))
    vm, sm = (
        str(rl.get("verifier_model", "gpt-6.3-astra")),
        str(rl.get("skeptic_model", "gemini-4-neon")),
    )
    am = str(rl.get("arbiter_model", "gpt-6.3-astra"))
    w, cold, blind = (
        bool(rl.get("same_family_waiver_permitted", False)),
        bool(rl.get("cold_start_required", True)),
        bool(rl.get("blind_skeptic", True)),
    )
    iso = check_cross_family_isolation(
        r_m, vm, sm, am, same_family_waiver_permitted=w, cold_start=cold, blind_skeptic=blind
    )
    ports, zscr = (
        int(b.compliance.get("mac_broker_ports", 0)),
        bool(b.compliance.get("zero_scraping_bypass", True)),
    )
    stc, sup = sum(not r.stc_clean for r in recs), sum(x.suppressed for x in cs)
    unres = sum(x.severity == "critical" and x.status != "RESOLVED" for x in cs)
    p0 = int(ports != 0 or not zscr or stc > 0 or pit_b > 0 or bool(iso))
    p1 = int(fac.required_covered < fac.required_total or tri < len(crit) or t3 > 0 or cyc > 0)
    p1 |= int(dis_r < 0.25 or req_dis < fac.required_total or sup > 0 or ttl_b > 0 or unl > 0)
    st = "CONVERGED_WITH_UNCERTAINTY" if unres else "CONVERGED"
    st = "BLOCKED" if p0 else ("ABSTAINED" if not crit else ("PARTIALLY_CONVERGED" if p1 else st))
    rm, nc = cg.round_metrics[-1], max(1, len(cg.claims))
    hist = [float(x.get("marginal_novelty", 1.0)) for x in cg.round_metrics]
    prec = round(sum(c.entailment_verdict == "SUPPORTED" for c in cg.claims) / nc, 4)
    hall = round(sum(c.entailment_verdict == "CONTRADICTED" for c in cg.claims) / nc, 4)
    dr, rec_r = round(dis_r, 4), (1.0 if cg.claims else 0.0)
    max_r, strk = int(b.budgets.get("max_rounds", 6)), int(rm.get("safe_zero_yield_streak", 0))
    tau, chao = rm.get("rank_kendall_tau"), rm.get("chao1_estimated_recall")
    rf = sorted({MODEL_FAMILIES.get(x, "unknown") for x in r_m})
    vf, sf, af = (MODEL_FAMILIES.get(x, "unknown") for x in (vm, sm, am))
    pit_ok = (not req_pit) or bool(b.pit_cutoff_utc)
    stop = _make(m.StoppingSummary, len(hist), max_r, hist, tau, chao, strk, False)
    grd = _make(m.GroundingSummary, len(crit), tri, t3, cyc, dr, req_dis, prec, hall, rec_r, unl)
    con = _make(m.ContradictionsSummary, sup, unres, len(cs))
    frs = _make(m.FreshnessSummary, ttl_b, pit_ok, pit_b)
    rev = _make(m.ReviewSummary, rf, vf, sf, af, w, cold, blind, 0, p0, p1)
    dig = m.ArtifactDigests(**{k: sha256_file(run_dir / fn) for k, fn in ARTIFACT_FILES})
    hdr = (VERDICT_SCHEMA_VERSION, b.run_id, b.topic_pack_id, b.domain, b.decision_lens, st)
    inv = (req_pit, ports, zscr, stc, fac, stop, grd, con, frs, rev, dig)
    return _make(m.ConvergenceVerdict, *hdr, *inv)
