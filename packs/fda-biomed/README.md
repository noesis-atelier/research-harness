# FDA & Biomedical Regulatory Pack (`packs/fda-biomed/`)

Primary-source biomedical evidence and FDA regulatory intelligence pack (`grade_reg_tree_v1`). **Wave-2 Spoke Split-Ready:** designed for clean promotion to `noesis-atelier/research-pack-biomed` once offline replay fixtures or normalizers trigger Split Criteria `C2`/`C3` (`> 400` LOC or `> 5 MB` fixtures).

## Verified Primary-Source APIs (`T0`/`T1`)

- **FDA openFDA (`api.fda.gov`, CC0, optional `OPENFDA_API_KEY`):** `/drug/{event,label,drugsfda,ndc,enforcement,orangebook,shortages}.json`, `/device/{510k,pma,event,recall,enforcement,udi}.json`, `/food/enforcement.json`, and **`/transparency/crl.json`** (Complete Response Letters). Note: FAERS cannot establish causality/incidence; `/device/recall.json` omits Class I/II/III hazard ratings (use `/device/enforcement.json`).
- **ClinicalTrials.gov REST API v2 (`v2.0.5`, keyless):** Poll `/api/v2/version` before incremental scans; preserve retrieval timestamp because ~80.9% of registrations mutate pre-publication.
- **NCBI E-utilities (`eutils.ncbi.nlm.nih.gov`, optional `NCBI_API_KEY`):** 9,999-ID ESearch cap (split by `[dp]` date range); always audit `query_as_run` because mistyped field tags silently fall back to `[All Fields]`. Fastest retraction flagging.
- **EMBL-EBI Europe PMC (keyless):** `cursorMark` pagination, honest HTTP 404 on non-OA `fullTextXML`, bioRxiv/medRxiv preprint search (`SRC:"PPR"`). **HARD GUARDRAIL:** Bare `pyeuropepmc` ONLY — **NEVER** `[agentic]`, `[ui]`, or `[all]` (pull banned `langchain`/`langgraph`/`flask`).
- **NLM DailyMed v2 (keyless):** Structured SPL version diffs for boxed warnings and contraindication changes.
- **NLM RxNav (keyless):** Strictly RxCUI/ingredient normalization ONLY (DDI API retired Jan 2, 2024).
- **Federal Register v1 + Regulations.gov v4 (`DATA_GOV_API_KEY`) + FDA Orange/Purple Book Files.**

## Verified OSI MCP Servers (1-MCP-Per-Source)

- **Default All-in-One:** `genomoncology/biomcp` (`MIT`, native Rust binary — zero Python venv conflicts) + `navisbio/AACT_clinicaltrials_MCP` (`MIT`, AACT relational SQL analytics).
- **Modular Swap Alternative (never co-attach with `biomcp`):** `cyanheads/openfda-mcp-server`, `cyanheads/clinicaltrialsgov-mcp-server`, and `cyanheads/pubmed-mcp-server` (all `Apache-2.0`).

## Decision Lens (`grade_reg_tree_v1`) & Blocking Gates

- **Blocking Retraction Gate:** Cross-check every PMID/DOI against PubMed `Retracted Publication` & Crossref Crossmark.
- **Preprint Segregation:** Label `SRC:"PPR"` strictly `PREPRINT_UNREFEREED`; never merge into RCT GRADE totals.
- **Publication-Bias Gate:** Audit completed `ClinicalTrials.gov v2` studies with `hasResults=false`.
- **Non-Clinical-Advice Metadata:** Informational regulatory/literature synthesis only; never clinical advice.
