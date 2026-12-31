"""Upstream-aligned landscape pipeline: doctor, WARC archival, DuckDB/LanceDB/PROV & audit."""

from __future__ import annotations

import argparse
import gzip
import importlib
import importlib.metadata as imeta
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import tomllib
import uuid
from pathlib import Path
from typing import Any, Literal

import duckdb

from connectors.compliant_http import TransportFn, fetch_compliant
from connectors.topic_workspace import REJECTED_LOG_SCHEMA_VERSION, _run, verify_topic_isolation
from research_harness import convergence as cv
from research_harness import manifest as mf
from research_harness import models as md

SOTA_PLANES = {
    "R1_orchestration": ("pydantic_ai", "pydantic_ai_harness", "pydantic_graph", "dbos"),
    "R2_search_extraction_archival": ("protego", "trafilatura", "warcio", "docling"),
    "R3_grounding_verification_provenance": (
        ("langextract", "lettucedetect", "sentence_transformers", "prov")
    ),
    "R4_evidence_store_graph": ("lancedb", "duckdb", "polars"),
    "R5_evals_deterministic_replay": (
        ("inspect_ai", "inspect_evals", "pydantic_evals", "vcrpy", "respx")
    ),
}
_CT = "opa,ast-grep,ruff,ty,gitleaks,zizmor,osv-scanner,syft,yq"
CLI_TOOLS = tuple(_CT.split(","))
_RK = "candidate_id,name,category,rejection_class,primary_source_url,evidence_id,reason"
REJ_KEYS = (*_RK.split(","), "verified_at_utc")
_EV_S = (
    "evidence_id,round,facet_id,query_id,query_polarity,connector_id,origin_root_id,"
    "syndication_of,source_tier,retrieved_at_utc,content_sha256,http_status,stc_clean"
)
_EV_C = tuple(_EV_S.split(","))
_CL_C = "claim_id,facet_id,criticality,statement,highest_source_tier,entailment_verdict"
_DDL = (
    "CREATE OR REPLACE TABLE evidence_ledger (evidence_id VARCHAR, round INT, facet_id VARCHAR, "
    "query_id VARCHAR, query_polarity VARCHAR, connector_id VARCHAR, origin_root_id VARCHAR, "
    "syndication_of VARCHAR, source_tier INT, retrieved_at_utc VARCHAR, content_sha256 VARCHAR, "
    "http_status INT, stc_clean BOOL)",
    "CREATE OR REPLACE TABLE claims (claim_id VARCHAR, facet_id VARCHAR, criticality VARCHAR, "
    "statement VARCHAR, highest_source_tier INT, entailment_verdict VARCHAR, support_count INT)",
    "CREATE OR REPLACE TABLE provenance_edges "
    "(src_evidence_id VARCHAR, dst_evidence_id VARCHAR, edge_type VARCHAR)",
    "CREATE OR REPLACE TABLE rejected_candidates (candidate_id VARCHAR, name VARCHAR, "
    "category VARCHAR, rejection_class VARCHAR, primary_source_url VARCHAR, "
    "evidence_id VARCHAR, reason VARCHAR, verified_at_utc VARCHAR)",
)


def _vt(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)) or (0,)


def _ver(dists: tuple[str, ...]) -> str | None:
    for d in dists:
        try:
            return imeta.version(d)
        except imeta.PackageNotFoundError:
            continue
    return None


def doctor_status(hub_root: Path) -> dict[str, Any]:
    lock = Path(hub_root).resolve() / "uv.lock"
    pkgs = tomllib.loads(lock.read_text("utf-8")).get("package", []) if lock.is_file() else []
    lck = {
        mf.normalize_pkg(str(p["name"])): str(p.get("version", ""))
        for p in pkgs
        if isinstance(p, dict) and "name" in p
    }
    planes: dict[str, dict[str, Any]] = {}
    errs: list[str] = []
    for pn, keys in SOTA_PLANES.items():
        planes[pn] = {}
        for k in keys:
            mod = "vcr" if k == "vcrpy" else k
            ds = (
                ("pydantic-ai-slim", "pydantic-ai")
                if k == "pydantic_ai"
                else (k.replace("_", "-"),)
            )
            ver, imp = _ver(ds), importlib.util.find_spec(mod) is not None
            lv = next((lck[mf.normalize_pkg(d)] for d in ds if mf.normalize_pkg(d) in lck), None)
            lo = (ver is not None and _vt(ver) < (0, 42, 1)) or (
                lv is not None and _vt(lv) < (0, 42, 1)
            )
            if k == "lancedb" and lo:
                errs.append(f"lancedb < 0.42.1 (inst={ver}, lock={lv})")
            inf = {"importable": imp, "version": ver, "locked_version": lv}
            inf["security_floor_ok"] = not (k == "lancedb" and lo)
            planes[pn][k] = inf
    r4 = planes["R4_evidence_store_graph"]
    errs += [f"missing core: {r}" for r in ("duckdb", "polars") if not r4[r]["importable"]]
    clis = {t: {"available": shutil.which(t) is not None} for t in CLI_TOOLS}
    req_c = ("opa", "ast-grep", "ruff", "ty")
    errs += [f"missing CLI: {t}" for t in req_c if not clis[t]["available"]]
    return {"ok": not errs, "planes": planes, "cli_tools": clis, "errors": errs}


def _write_warc(wp: Path, url: str, dt: str, st: int, ct: str, body: bytes, sha: str) -> str:
    wp.parent.mkdir(parents=True, exist_ok=True)
    try:
        ww = importlib.import_module("warcio.warcwriter")
        sh = importlib.import_module("warcio.statusandheaders")
        with wp.open("wb") as fh:
            hs = [("Content-Type", ct), ("Content-Length", str(len(body)))]
            h = sh.StatusAndHeaders(f"{st} OK", hs, protocol="HTTP/1.1")
            w = ww.WARCWriter(fh, gzip=True, warc_version="WARC/1.1")
            wh = {"WARC-Date": dt, "WARC-Payload-Digest": f"sha256:{sha}"}
            w.write_record(
                w.create_warc_record(
                    url,
                    "response",
                    io.BytesIO(body),
                    length=len(body),
                    http_headers=h,
                    warc_headers_dict=wh,
                )
            )
        return "warcio"
    except ModuleNotFoundError:
        hl = f"HTTP/1.1 {st} OK\r\nContent-Type: {ct}\r\nContent-Length: {len(body)}\r\n\r\n"
        pay = hl.encode() + body
        hdr = (
            f"WARC/1.1\r\nWARC-Type: response\r\nWARC-Record-ID: <urn:uuid:{uuid.uuid4()}>\r\n"
            f"WARC-Target-URI: {url}\r\nWARC-Date: {dt}\r\nWARC-Payload-Digest: sha256:{sha}\r\n"
            f"Content-Type: application/http;msgtype=response\r\nContent-Length: {len(pay)}\r\n\r\n"
        ).encode()
        with gzip.open(wp, "wb") as gz:
            gz.write(hdr + pay + b"\r\n\r\n")
        return "stdlib_warc11_gzip"


def archive_fetch_to_topic(
    topic_dir: Path,
    url: str,
    *,
    robots_txt: str,
    facet_id: str,
    query_id: str,
    query_polarity: Literal["baseline", "confirm", "disconfirm"],
    source_tier: int,
    origin_root_id: str,
    transport: TransportFn | None = None,
) -> tuple[md.EvidenceRecord, Path]:
    t = Path(topic_dir).resolve()
    body, e = fetch_compliant(url, robots_txt=robots_txt, transport=transport)
    lp = t / "landscape" / "evidence_ledger.jsonl"
    lp.parent.mkdir(parents=True, exist_ok=True)
    n = sum(1 for x in lp.read_text("utf-8").splitlines() if x.strip()) if lp.is_file() else 0
    eid = f"E-{n + 1:04d}"
    wp = t / "evidence" / "warc" / f"{eid.lower()}-{e.content_sha256[:12]}.warc.gz"
    dt, sha = e.warc_date_utc, e.content_sha256
    eng = _write_warc(wp, url, dt, e.http_status, e.content_type, body, sha)
    r: dict[str, Any] = {"schema_version": "1.0.0", "evidence_id": eid, "round": 1}
    r["facet_id"], r["query_id"], r["query_polarity"] = facet_id, query_id, query_polarity
    r["connector_id"], r["compliance_mode"] = "compliant_http", "official_api"
    r["canonical_uri"], r["origin_root_id"] = url, origin_root_id
    r["syndication_of"], r["cites_primary_ids"], r["source_tier"] = None, [], source_tier
    r["published_at_utc"], r["retrieved_at_utc"], r["content_sha256"] = dt, dt, sha
    r["http_status"], r["stc_clean"], r["untrusted_external_text"] = e.http_status, True, True
    r["warc_relpath"], r["warc_engine"], r["robots_engine"] = (
        wp.relative_to(t).as_posix(),
        eng,
        e.robots_engine,
    )
    rec = md.EvidenceRecord.model_validate(r)
    with lp.open("a", encoding="utf-8") as fh:
        fh.write(rec.model_dump_json() + "\n")
    return rec, wp


def _export_prov(pp: Path, recs: list[md.EvidenceRecord], claims: list[Any]) -> str:
    pp.parent.mkdir(parents=True, exist_ok=True)
    ns, g, u = (
        "https://noesis-atelier.org/research-harness/prov#",
        "prov:generatedEntity",
        "prov:usedEntity",
    )
    ent, agt, der, att = {}, {}, {}, {}
    for r in recs:
        eid, aid = f"rh:{r.evidence_id}", f"rh:conn_{r.connector_id}"
        ent[eid], agt[aid] = {"rh:origin": r.origin_root_id, "rh:sha": r.content_sha256}, {}
        att[f"_:att_{r.evidence_id}"] = {"prov:entity": eid, "prov:agent": aid}
        if r.syndication_of:
            der[f"_:syn_{r.evidence_id}"] = {g: eid, u: f"rh:{r.syndication_of}"}
    for c in claims:
        cid = f"rh:{c.claim_id}"
        ent[cid] = {"rh:facet": c.facet_id, "rh:verdict": c.entailment_verdict}
        for e in c.supporting_evidence_ids:
            der[f"_:sup_{c.claim_id}_{e}"] = {g: cid, u: f"rh:{e}"}
    d = {"prefix": {"rh": ns}, "entity": ent, "agent": agt, "wasDerivedFrom": der}
    d["wasAttributedTo"] = att
    raw = json.dumps(d, indent=2, sort_keys=True) + "\n"
    try:
        doc = importlib.import_module("prov.model").ProvDocument.deserialize(
            content=raw, format="json"
        )
        pp.write_text(doc.serialize(format="json"), "utf-8")
        return "prov"
    except ModuleNotFoundError:
        pp.write_text(raw, "utf-8")
        return "w3c_prov_json_fallback"


def index_topic_evidence(topic_dir: Path) -> dict[str, Any]:
    t = Path(topic_dir).resolve()
    ld = t / "landscape" if (t / "landscape").is_dir() else t
    lp, cp, rp = ld / "evidence_ledger.jsonl", ld / "claim_graph.json", ld / "rejected_log.json"
    lns = lp.read_text("utf-8").splitlines() if lp.is_file() else []
    recs = [md.EvidenceRecord.model_validate_json(x) for x in lns if x.strip()]
    claims = md.ClaimGraph.model_validate_json(cp.read_text("utf-8")).claims if cp.is_file() else []
    rejs = json.loads(rp.read_text("utf-8")).get("rejected_candidates", []) if rp.is_file() else []
    _, cycles = cv.analyze_provenance_dag(recs)
    ev_r = [tuple(getattr(r, k) for k in _EV_C) for r in recs]
    cl_r = [
        (*[getattr(c, k) for k in _CL_C.split(",")], len(c.supporting_evidence_ids)) for c in claims
    ]
    ed_r = [(r.evidence_id, r.syndication_of, "syndication_of") for r in recs if r.syndication_of]
    ed_r += [(r.evidence_id, cid, "cites") for r in recs for cid in r.cites_primary_ids]
    ed_r += [(c.claim_id, eid, "supported_by") for c in claims for eid in c.supporting_evidence_ids]
    rj_r = [tuple(str(rc.get(k, "")) for k in REJ_KEYS) for rc in rejs]
    dbp = t / "evidence" / "duckdb" / "landscape.duckdb"
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(dbp))
    try:
        for ddl in _DDL:
            con.execute(ddl)
        for sql, rows in (
            ("INSERT INTO evidence_ledger VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", ev_r),
            ("INSERT INTO claims VALUES (?,?,?,?,?,?,?)", cl_r),
            ("INSERT INTO provenance_edges VALUES (?,?,?)", ed_r),
            ("INSERT INTO rejected_candidates VALUES (?,?,?,?,?,?,?,?)", rj_r),
        ):
            if rows:
                con.executemany(sql, rows)
        q = "SELECT COUNT(*), COUNT(DISTINCT origin_root_id) FROM evidence_ledger"
        row = con.execute(q).fetchone()
        ev_n, roots_n = (int(row[0]), int(row[1])) if row else (0, 0)
    finally:
        con.close()
    ldb_ok, lver = False, _ver(("lancedb",))
    if lver and _vt(lver) >= (0, 42, 1):
        lpath = t / "evidence" / "lancedb"
        lpath.mkdir(parents=True, exist_ok=True)
        seed = [{"evidence_id": r.evidence_id, "origin_root_id": r.origin_root_id} for r in recs]
        seed = seed or [{"evidence_id": "_init", "origin_root_id": "_init"}]
        ldb = importlib.import_module("lancedb")
        ldb.connect(str(lpath)).create_table("evidence_ledger", data=seed, mode="overwrite")
        ldb_ok = True
    pp = ld / "provenance.prov.json"
    cnt = {"evidence": ev_n, "claims": len(claims), "rejected_candidates": len(rejs)}
    o: dict[str, Any] = {"ok": True, "duckdb_path": str(dbp), "lancedb_indexed": ldb_ok}
    o["prov_path"], o["prov_engine"] = str(pp), _export_prov(pp, recs, claims)
    o["counts"], o["distinct_origin_roots"], o["provenance_cycles"] = cnt, roots_n, cycles
    return o


def validate_rejected_log(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing rejected_log.json: {path}"]
    d = json.loads(path.read_text("utf-8"))
    errs: list[str] = []
    if d.get("schema_version") != REJECTED_LOG_SCHEMA_VERSION:
        errs.append("bad rejected_log schema_version")
    if not isinstance(d.get("topic_slug"), str) or not d["topic_slug"].strip():
        errs.append("missing topic_slug")
    cands, req = d.get("rejected_candidates"), set(REJ_KEYS)
    if not isinstance(cands, list):
        return [*errs, "rejected_candidates must be a list"]
    for i, c in enumerate(cands):
        bad = not isinstance(c, dict) or set(c) != req
        if bad or any(not isinstance(c[k], str) or not c[k].strip() for k in req):
            errs.append(f"invalid rejected_candidates[{i}]")
    return errs


def audit_landscape_convergence(topic_dir: Path, hub_root: Path) -> dict[str, Any]:
    t, hub = Path(topic_dir).resolve(), Path(hub_root).resolve()
    iso = (
        verify_topic_isolation(t, hub)
        if (t / "topic.toml").is_file()
        else {"ok": False, "errors": ["missing topic.toml"]}
    )
    errs = list(iso.get("errors", []))
    rp = t / "landscape" / "rejected_log.json"
    rerrs = validate_rejected_log(rp if rp.is_file() else t / "rejected_log.json")
    errs.extend(rerrs)
    vdict, opa_ok = None, None
    with tempfile.TemporaryDirectory() as tmp:
        stage, ld = Path(tmp), t / "landscape"
        for _, fn in cv.ARTIFACT_FILES:
            src = (ld / fn) if (ld / fn).is_file() else (t / fn)
            if src.is_file():
                shutil.copy2(src, stage / fn)
            else:
                errs.append(f"missing artifact: {fn}")
        if all((stage / fn).is_file() for _, fn in cv.ARTIFACT_FILES):
            v = cv.evaluate_run_dir(stage)
            vdict = v.model_dump()
            opa, rego = shutil.which("opa"), hub / "policy" / "convergence_gate.rego"
            if opa and rego.is_file():
                vp = stage / "convergence_verdict.json"
                vp.write_text(v.model_dump_json(indent=2), "utf-8")
                q = "data.research.convergence.allow"
                pr = _run([opa, "eval", "--format", "raw", "-d", str(rego), "-i", str(vp), q])
                opa_ok = pr.returncode == 0 and pr.stdout.strip() == "true"
                if not opa_ok:
                    errs.append(f"OPA denied: {pr.stderr.strip() or pr.stdout.strip()}")
    o: dict[str, Any] = {"ok": not errs, "isolation": iso, "rejected_log_ok": not rerrs}
    o["verdict"], o["opa_convergence_allow"], o["errors"] = vdict, opa_ok, errs
    return o


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="connectors.landscape_pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("doctor", "index", "audit"):
        sp = sub.add_parser(name)
        sp.add_argument("--root", default=".")
        if name != "doctor":
            sp.add_argument("topic_dir")
    a = p.parse_args(argv)
    hub = Path(a.root).resolve()
    res = (
        doctor_status(hub)
        if a.cmd == "doctor"
        else index_topic_evidence(Path(a.topic_dir))
        if a.cmd == "index"
        else audit_landscape_convergence(Path(a.topic_dir), hub)
    )
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
