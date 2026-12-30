"""Per-topic isolated workspace scaffolder, MCP renderer, and OPA isolation verifier."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess  # noqa: S404
import sys
import tempfile
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from research_harness import manifest as mf
from research_harness import models as md
from research_harness import packs as pk

TOPIC_SCHEMA_VERSION = "research.topic-workspace.v1"
REJECTED_LOG_SCHEMA_VERSION = "research.landscape-rejected-log.v1"
XERJ_URL_LOOPBACK = "http://127.0.0.1:9200"
_D = "general-universal,nyc-local-consumer,tech-incentives,fda-biomed,macro-public-filings,custom"
VALID_DOMAINS = frozenset(_D.split(","))
SLUG_RE, SHA256_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$"), re.compile(r"^[0-9a-f]{64}$")
ENV_PH_RE, WIN_DRV_RE = re.compile(r"^\$\{[A-Z][A-Z0-9_]*\}$"), re.compile(r"^[A-Za-z]:")
SEC_FRAGS = ("key", "token", "secret", "password", "passwd", "credential", "auth")
_PS = (
    "brief=brief.toml,evidence_dir=evidence,warc_dir=evidence/warc,lancedb_dir=evidence/lancedb,"
    "duckdb_path=evidence/duckdb/landscape.duckdb,cbm_cache_dir=.cache/cbm,runs_dir=runs,"
    "landscape_dir=landscape,rejected_log=landscape/rejected_log.json,mcp_local_file=.mcp.local.json"
)
DEFAULT_PATHS = {k: v for kv in _PS.split(",") for k, v in [kv.split("=", 1)]}
_FIDS = {
    "nyc-local-consumer": "F1_SUPPLY,F2_SANITATION,F3_PARETO,F4_COMMUNITY",
    "tech-incentives": "F1_ELIGIBILITY,F2_STACKING,F3_DEADLINES_ROI,F4_BENCHMARKS",
    "fda-biomed": "F1_CLINICAL,F2_REGULATORY,F3_SAFETY,F4_EXCLUSIVITY",
    "macro-public-filings": "F1_FILINGS_PIT,F2_MACRO_PIT,F3_REVISIONS,F4_INTL",
}


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603


def _pack(hub: Path, dom: str) -> Path:
    c = hub / "packs" / ("_template" if dom == "custom" else dom) / "topic-pack.toml"
    if not c.is_file():
        raise FileNotFoundError(f"missing pack for {dom!r}: {c}")
    return c


def _safe_rel(val: str, root: Path) -> bool:
    if not val or val.startswith(("/", "\\")) or WIN_DRV_RE.match(val):
        return False
    return ".." not in re.split(r"[/\\]", val) and (root / val).resolve().is_relative_to(root)


def init_topic(
    hub_root: Path,
    domain: str,
    slug: str,
    question: str,
    *,
    out_root: Path | None = None,
    airgapped: bool = False,
) -> Path:
    if not SLUG_RE.match(slug) or domain not in VALID_DOMAINS:
        raise ValueError(f"invalid slug {slug!r} or domain {domain!r}")
    hub = Path(hub_root).resolve()
    pp = _pack(hub, domain)
    pack, psha, vl = pk.load_topic_pack(pp), mf.sha256_file(pp), hub / ".research-vault.local.toml"
    t, mode, pfx, rem = hub / "topics" / slug, "local_isolated", "rh", 0
    if out_root is not None:
        t = Path(out_root).resolve() / domain / slug
    elif vl.is_file():
        vr = str(tomllib.loads(vl.read_text("utf-8")).get("vault_root", "../research-vault"))
        t, mode, pfx, rem = (
            (hub / vr).resolve() / "topics" / domain / slug,
            "vault_private",
            "rv",
            1,
        )
    mode, rem = ("airgapped_chmod_700", 0) if airgapped else (mode, rem)
    dirs = "evidence/warc,evidence/lancedb,evidence/duckdb,.cache/cbm,runs,landscape"
    for d in dirs.split(","):
        (t / d).mkdir(parents=True, exist_ok=True)
    now, lens = datetime.now(UTC), str(pack.rubric.get("decision_lens", "custom_rubric_v1"))
    pit = bool(pack.pack.get("requires_pit", False) or domain == "macro-public-filings")
    qm = {"tech-incentives": "set_exhaustive", "fda-biomed": "regulatory_causal"}
    qs = "falsifiable_hypothesis" if pit else qm.get(domain, "comparative_pareto")
    pcut, xp = (now.strftime("%Y-%m-%dT%H:%M:%SZ") if pit else ""), f"{pfx}-topic-{slug}"
    ptxt = "\n".join(f"{k} = {json.dumps(v)}" for k, v in DEFAULT_PATHS.items())
    pid = pack.pack["id"]
    ttxt = (
        f'schema_version = "{TOPIC_SCHEMA_VERSION}"\ntopic_slug = "{slug}"\ndomain = "{domain}"\n'
        f'topic_pack_id = "{pid}"\ntopic_pack_sha256 = "{psha}"\ndecision_lens = "{lens}"\n'
        f'query_shape = "{qs}"\nisolation_mode = "{mode}"\n'
        'ecosystem_boundary = "ecosystem2-non-trading"\nmac_broker_ports = 0\n'
        f"zero_scraping_bypass = true\ngit_remotes_allowed = {rem}\n\n"
        f'[paths]\n{ptxt}\n\n[index]\nxerj_url = "{XERJ_URL_LOOPBACK}"\nxerj_prefix = "{xp}"\n'
    )
    (t / "topic.toml").write_text(ttxt, "utf-8")
    fids = _FIDS.get(domain, "F1_LANDSCAPE,F2_PROVENANCE,F3_RISKS,F4_CONTEXT").split(",")
    fblk = "".join(
        f'[[facets]]\nfacet_id = "{f}"\ntitle = "{f}"\npriority = "{p}"\n'
        f"freshness_ttl_hours = {24 if pit else (168 if i < 3 else 720)}\n"
        f"min_source_tier = {i > 1:d}\n"
        for i, f in enumerate(fids)
        for p in ("optional" if i == 3 else "required",)
    )
    btxt = (
        f'schema_version = "1.0.0"\nrun_id = "{now:%Y-%m-%dT%H%MZ}-{slug}"\n'
        f'topic_pack_id = "{pid}"\ntopic_pack_sha256 = "{psha}"\ndomain = "{domain}"\n'
        f'query_shape = "{qs}"\ndecision_lens = "{lens}"\nas_of_utc = "{now:%Y-%m-%dT%H:%M:%SZ}"\n'
        f'requires_pit = {str(pit).lower()}\npit_cutoff_utc = "{pcut}"\n'
        f"question = {json.dumps(question)}\n\n[roles]\n"
        'researcher_models = ["claude-opus-5-6"]\nverifier_model = "gpt-6.3-astra"\n'
        'skeptic_model = "gemini-4-neon"\narbiter_model = "gpt-6.3-astra"\n'
        "same_family_waiver_permitted = false\ncold_start_required = true\nblind_skeptic = true\n"
        "\n[budgets]\nmax_rounds = 6\nmax_fix_rounds = 2\nmax_cost_usd = 5.0\n\n[compliance]\n"
        f"zero_scraping_bypass = true\nrequire_stc_clean = true\nmac_broker_ports = 0\n\n{fblk}"
    )
    md.Brief.model_validate(tomllib.loads(btxt))
    (t / "brief.toml").write_text(btxt, "utf-8")
    rj: dict[str, Any] = {"schema_version": REJECTED_LOG_SCHEMA_VERSION, "topic_slug": slug}
    rj["rejected_candidates"] = []
    (t / "landscape" / "rejected_log.json").write_text(json.dumps(rj, indent=2) + "\n", "utf-8")
    (t / "README.md").write_text(f"# Topic `{slug}` ({domain} | {lens} | {mode})\n", "utf-8")
    if airgapped:
        os.chmod(t, 0o700)
    return t


def has_inline_secrets_in_mcp(mcp_path: Path) -> bool:
    if not mcp_path.is_file():
        return False
    try:
        data = json.loads(mcp_path.read_text("utf-8"))
    except Exception:
        return True
    errs: list[str] = []
    pk._scan_secrets(data, "", errs)
    if errs or not isinstance(data, dict):
        return True
    for s in (data.get("mcpServers") or {}).values():
        for k, v in (s.get("env") or {}).items() if isinstance(s, dict) else ():
            lk = str(k).lower()
            is_s = lk in pk.SECRET_KEYS or any(f in lk for f in SEC_FRAGS)
            if is_s and isinstance(v, str) and v.strip() and not ENV_PH_RE.match(v.strip()):
                return True
    return False


def render_topic_mcp(topic_dir: Path, hub_root: Path) -> Path:
    t, hub = Path(topic_dir).resolve(), Path(hub_root).resolve()
    cfg = tomllib.loads((t / "topic.toml").read_text("utf-8"))
    pp, upf = _pack(hub, str(cfg["domain"])), hub / "upstream-map.toml"
    osi = mf.load_upstream_map(hub)["policy"]["osi_allowlist"] if upf.is_file() else None
    if perrs := pk.validate_topic_pack(pp, osi_allowlist=osi):
        raise ValueError(f"pack compliance failed: {'; '.join(perrs)}")
    pack, ps, ix = pk.load_topic_pack(pp), dict(cfg.get("paths", {})), dict(cfg.get("index", {}))
    cbm_r = str(ps.get("cbm_cache_dir", ".cache/cbm"))
    mcp_r = str(ps.get("mcp_local_file", ".mcp.local.json"))
    if not _safe_rel(cbm_r, t) or not _safe_rel(mcp_r, t):
        raise ValueError("unsafe path traversal in topic.toml [paths]")
    cbm, cm = str((t / cbm_r).resolve()), "codebase-memory"
    xe = {"XERJ_URL": str(ix.get("xerj_url", XERJ_URL_LOOPBACK)), "XERJ_DISABLE_FEEDBACK": "true"}
    xe["XERJ_PREFIX"] = str(ix.get("xerj_prefix", ""))
    ce = {"CBM_CACHE_DIR": cbm, "CBM_RUNTIME_DIR": cbm}
    xa = ["mcp", "--no-autostart", "--disable-feedback"]
    srvs: dict[str, Any] = {cm: {"type": "stdio", "command": f"{cm}-mcp", "args": [], "env": ce}}
    srvs["xerj"] = {"type": "stdio", "command": "xerj", "args": xa, "env": xe}
    for s in pack.mcp_servers:
        sid, cmd, args = str(s["id"]), str(s["command"]), [str(x) for x in s.get("args", [])]
        if s.get("isolated_uvx") is True and cmd == "uvx" and "--isolated" not in args:
            args = ["--isolated", *args]
        env = {str(v): f"${{{v}}}" for v in s.get("env_vars", [])}
        if s.get("transport") == "streamable_http":
            srvs[sid] = {"type": "streamable_http", "url": cmd, "env": env}
        else:
            srvs[sid] = {"type": "stdio", "command": cmd, "args": args, "env": env}
    out = t / mcp_r
    out.write_text(json.dumps({"mcpServers": srvs}, indent=2, sort_keys=True) + "\n", "utf-8")
    if has_inline_secrets_in_mcp(out):
        raise ValueError("rendered .mcp.local.json failed inline secret check")
    return out


def build_isolation_input(topic_dir: Path, hub_root: Path) -> dict[str, Any]:
    t, hub = Path(topic_dir).resolve(), Path(hub_root).resolve()
    cfg = tomllib.loads((t / "topic.toml").read_text("utf-8"))
    ps, ix = {str(k): str(v) for k, v in cfg.get("paths", {}).items()}, cfg.get("index", {})
    mr = ps.get("mcp_local_file", ".mcp.local.json")
    mp = (t / mr) if _safe_rel(mr, t) else (t / ".mcp.local.json")
    cross = t.is_symlink() or any(
        (Path(dp) / n).is_symlink() and not (Path(dp) / n).resolve().is_relative_to(t)
        for dp, dns, fns in os.walk(t, followlinks=False)
        for n in (*dns, *fns)
    )
    git, tracked, rem_n = shutil.which("git"), False, 0
    if git:
        if t.is_relative_to(hub):
            r = _run([git, "-C", str(hub), "ls-files", "--", t.relative_to(hub).as_posix()])
            tracked = r.returncode == 0 and bool(r.stdout.strip())
        wt = _run([git, "-C", str(t), "rev-parse", "--is-inside-work-tree"]).stdout.strip()
        ign = _run([git, "-C", str(t), "check-ignore", "-q", str(t)]).returncode
        if (t / ".git").exists() or (wt == "true" and ign != 0):
            rm = _run([git, "-C", str(t), "remote"])
            rem_n = sum(1 for x in rm.stdout.splitlines() if x.strip()) if rm.returncode == 0 else 0
    sk = "schema_version,topic_slug,domain,topic_pack_id,topic_pack_sha256,decision_lens"
    o: dict[str, Any] = {k: str(cfg.get(k, "")) for k in (*sk.split(","), "isolation_mode")}
    o["ecosystem_boundary"] = str(cfg.get("ecosystem_boundary", ""))
    o["is_template"], o["mac_broker_ports"] = t.name == "_template", cfg.get("mac_broker_ports", -1)
    o["zero_scraping_bypass"], o["paths"] = bool(cfg.get("zero_scraping_bypass", False)), ps
    o["xerj_url"], o["xerj_prefix"] = str(ix.get("xerj_url", "")), str(ix.get("xerj_prefix", ""))
    o["has_cross_topic_symlinks"], o["tracked_in_public_hub"] = cross, tracked
    o["mcp_local_has_inline_secrets"] = has_inline_secrets_in_mcp(mp)
    o["mode_octal"], o["git_remotes_count"] = f"{stat.S_IMODE(t.stat().st_mode):04o}", rem_n
    return o


def verify_topic_isolation(topic_dir: Path, hub_root: Path) -> dict[str, Any]:
    t, hub = Path(topic_dir).resolve(), Path(hub_root).resolve()
    p = build_isolation_input(t, hub)
    ex = {"schema_version": TOPIC_SCHEMA_VERSION, "ecosystem_boundary": "ecosystem2-non-trading"}
    ex.update({"mac_broker_ports": 0, "zero_scraping_bypass": True, "xerj_url": XERJ_URL_LOOPBACK})
    xp, sha = p["xerj_prefix"], p["topic_pack_sha256"]
    air = p["isolation_mode"] == "airgapped_chmod_700"
    errs = [f"bad {k}" for k, v in ex.items() if p[k] != v]
    errs += [f"unsafe [paths].{k}" for k, v in p["paths"].items() if not _safe_rel(v, t)]
    sha_ok = (p["is_template"] and sha == "") or (
        bool(SHA256_RE.match(sha))
        and (p["domain"] not in VALID_DOMAINS or sha == mf.sha256_file(_pack(hub, p["domain"])))
    )
    bads = (
        (not SLUG_RE.match(p["topic_slug"]) or p["domain"] not in VALID_DOMAINS, "bad slug/domain"),
        (xp == "research-harness" or not xp.startswith(("rh-topic-", "rv-topic-")), "bad prefix"),
        (p["has_cross_topic_symlinks"] or p["mcp_local_has_inline_secrets"], "sec/symlink breach"),
        (not p["is_template"] and p["tracked_in_public_hub"], "non-template tracked in hub"),
        (air and (p["mode_octal"] != "0700" or p["git_remotes_count"] != 0), "airgapped err"),
        (not sha_ok, "topic_pack_sha256 invalid or mismatch"),
    )
    errs.extend(msg for bad, msg in bads if bad)
    opa_ok, opa_bin, rego = None, shutil.which("opa"), hub / "policy" / "topic_isolation.rego"
    if opa_bin and rego.is_file():
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "in.json"
            inp.write_text(json.dumps(p), "utf-8")
            q = "[data.research.topic_isolation.allow, data.research.topic_isolation.deny]"
            pr = _run([opa_bin, "eval", "--format", "raw", "-d", str(rego), "-i", str(inp), q])
            av, dns = json.loads(pr.stdout) if pr.returncode == 0 else (False, [pr.stderr.strip()])
            opa_ok = bool(av)
            errs.extend([] if opa_ok else [f"OPA: {d}" for d in sorted(dns or ["denied"])])
    return {"ok": not errs, "opa_allow": opa_ok, "input": p, "errors": errs}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="connectors.topic_workspace")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("init", "render-mcp", "verify"):
        sp = sub.add_parser(name)
        sp.add_argument("--root", default=".")
        if name == "init":
            sp.add_argument("--domain", required=True)
            sp.add_argument("--slug", required=True)
            sp.add_argument("--question", default="Define landscape question")
            sp.add_argument("--out", default=None)
            sp.add_argument("--airgapped", action="store_true")
        else:
            sp.add_argument("topic_dir")
    a = p.parse_args(argv)
    hub = Path(a.root).resolve()
    if a.cmd == "init":
        o = Path(a.out) if a.out else None
        td = init_topic(hub, a.domain, a.slug, a.question, out_root=o, airgapped=a.airgapped)
        res: dict[str, Any] = {"ok": True, "topic_dir": str(td)}
    elif a.cmd == "render-mcp":
        res = {"ok": True, "mcp_local_file": str(render_topic_mcp(Path(a.topic_dir), hub))}
    else:
        res = verify_topic_isolation(Path(a.topic_dir), hub)
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
