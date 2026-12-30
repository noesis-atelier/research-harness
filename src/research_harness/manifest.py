"""Manifest loader, deterministic lock sealer, and harness invariant auditor."""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Any

from research_harness import UPSTREAM_MAP_SCHEMA_VERSION
from research_harness.models import EcosystemManifest

LOCK_FILENAME = "RESEARCH_ECOSYSTEM_MANIFEST.lock.json"
MANIFEST_FILENAME = "RESEARCH_ECOSYSTEM_MANIFEST.toml"
UPSTREAM_MAP_FILENAME = "upstream-map.toml"
_TPL = "topics/_template"
TRACKED_PATTERNS = (
    (MANIFEST_FILENAME, UPSTREAM_MAP_FILENAME, "AGENTS.md", "CLAUDE.md", "REVIEW.md")
    + ("UPSTREAM_SKILLS_LOCK.json", "pyproject.toml", "mise.toml")
    + ("src/research_harness/*.py", "connectors/*.py", "packs/*/topic-pack.toml")
    + ("policy/*.rego", "rules/*.yml", "docs/adr/ADR-*.md", "docs/adr/CATALOG.md")
    + (f"{_TPL}/topic.toml", f"{_TPL}/brief.toml", f"{_TPL}/landscape/rejected_log.json")
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_pkg(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).strip().lower()


def load_manifest(root: Path) -> EcosystemManifest:
    return EcosystemManifest.model_validate(tomllib.loads((root / MANIFEST_FILENAME).read_text()))


def load_upstream_map(root: Path) -> dict[str, Any]:
    data = tomllib.loads((root / UPSTREAM_MAP_FILENAME).read_text("utf-8"))
    if data.get("schema_version") != UPSTREAM_MAP_SCHEMA_VERSION:
        raise ValueError(f"Invalid upstream-map schema_version: {data.get('schema_version')!r}")
    return data


def collect_tracked_relpaths(root: Path) -> list[str]:
    rels = {
        p.relative_to(root).as_posix()
        for pat in TRACKED_PATTERNS
        for p in root.glob(pat)
        if p.is_file() and not p.is_symlink()
    }
    return sorted(rels)


def seal_manifest(root: Path, *, write: bool = True) -> dict[str, Any]:
    mf, up, rels = load_manifest(root), load_upstream_map(root), collect_tracked_relpaths(root)
    payload: dict[str, Any] = {
        "schema_version": "research.ecosystem-manifest-lock.v1",
        "manifest_schema_version": mf.schema_version,
        "upstream_map_schema_version": up["schema_version"],
        "file_count": len(rels),
        "file_hashes": {rel: sha256_file(root / rel) for rel in rels},
    }
    if write:
        (root / LOCK_FILENAME).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload


def audit_src_budget(
    root: Path, max_total: int = 900, max_module: int = 250
) -> tuple[dict[str, int], list[str]]:
    src = root / "src" / "research_harness"
    if not src.is_dir():
        return {}, ["missing src/research_harness"]
    counts = {p.name: len(p.read_text("utf-8").splitlines()) for p in sorted(src.glob("*.py"))}
    errs = [f"{n}: {c} LOC > {max_module}" for n, c in counts.items() if c > max_module]
    if sum(counts.values()) > max_total:
        errs.append(f"src total {sum(counts.values())} LOC > {max_total}")
    return counts, errs


def audit_adrs(root: Path, max_adrs: int = 8) -> tuple[int, list[str]]:
    adr = root / "docs" / "adr"
    files = sorted(adr.glob("ADR-*.md")) if adr.is_dir() else []
    errs = [] if 1 <= len(files) <= max_adrs else [f"ADR count {len(files)} outside 1..{max_adrs}"]
    for i, p in enumerate(files, 1):
        if not p.name.startswith(f"ADR-{i:04d}-"):
            errs.append(f"ADR mismatch: {p.name}")
    return len(files), errs


def audit_agents_md(
    root: Path, max_lines: int = 45, max_chars: int = 1600
) -> tuple[dict[str, int], list[str]]:
    path = root / "AGENTS.md"
    if not path.is_file():
        return {"lines": 0, "chars": 0, "html_comments": 0}, ["missing AGENTS.md"]
    txt = path.read_text("utf-8")
    ln, ch, cm = len(txt.splitlines()), len(txt), len(re.findall(r"<!--|-->", txt))
    checks = (
        (ln <= max_lines, f"lines {ln}>{max_lines}"),
        (ch <= max_chars, f"chars {ch}>{max_chars}"),
        (cm == 0, f"{cm} HTML comments"),
    )
    errs = [f"AGENTS.md {msg}" for ok, msg in checks if not ok]
    gem = root / "GEMINI.md"
    if (gem.exists() or gem.is_symlink()) and (
        not gem.is_symlink() or str(gem.readlink()) != "AGENTS.md"
    ):
        errs.append("GEMINI.md must symlink to AGENTS.md")
    return {"lines": ln, "chars": ch, "html_comments": cm}, errs


def audit_uv_lock(root: Path, upstream: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    pol = upstream.get("policy", {})
    banned = {normalize_pkg(p) for p in pol.get("banned_packages", [])}
    ban_ex = [str(e).lower() for e in pol.get("banned_extras", [])]
    errs, pkgs = [], {}
    if (root / "uv.lock").is_file():
        for e in tomllib.loads((root / "uv.lock").read_text("utf-8")).get("package", []):
            if isinstance(e, dict) and "name" in e:
                n, v = normalize_pkg(str(e["name"])), str(e.get("version", ""))
                pkgs[n] = v
                if n in banned:
                    errs.append(f"banned package in uv.lock: {n}=={v}")
        for fp, spec in pol.get("security_floors", {}).items():
            norm = normalize_pkg(fp)
            if norm in pkgs and str(spec).startswith(">="):
                v_have = tuple(int(x) for x in re.findall(r"\d+", pkgs[norm])) or (0,)
                v_need = tuple(int(x) for x in re.findall(r"\d+", str(spec)[2:])) or (0,)
                if v_have < v_need:
                    errs.append(f"security floor violated: {norm}=={pkgs[norm]} < {spec}")
    if (root / "pyproject.toml").is_file():
        d = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))
        opt = d.get("project", {}).get("optional-dependencies", {}).values()
        grps = d.get("dependency-groups", {}).values()
        deps = [*d.get("project", {}).get("dependencies", []), *(x for g in opt for x in g)]
        deps.extend(x for g in grps for x in g if isinstance(x, str))
        for dep in deps:
            low = str(dep).lower().replace("_", "-")
            errs.extend(f"banned extra in pyproject.toml: {ex}" for ex in ban_ex if ex in low)
    return pkgs, errs


def verify_manifest(root: Path, check_lock: bool = True) -> tuple[dict[str, Any], list[str]]:
    mf, up = load_manifest(root), load_upstream_map(root)
    b = mf.budget
    ml, mm = int(b.get("max_prod_loc", 900)), int(b.get("max_module_loc", 250))
    al, ac = int(b.get("agents_md_max_lines", 45)), int(b.get("agents_md_max_chars", 1600))
    locs, e1 = audit_src_budget(root, ml, mm)
    adrs, e2 = audit_adrs(root, int(b.get("max_adrs", 8)))
    ag, e3 = audit_agents_md(root, al, ac)
    pkgs, e4 = audit_uv_lock(root, up)
    errs = [*e1, *e2, *e3, *e4]
    if check_lock:
        lp = root / LOCK_FILENAME
        if not lp.is_file():
            errs.append(f"missing {LOCK_FILENAME}")
        elif json.loads(lp.read_text("utf-8")) != seal_manifest(root, write=False):
            errs.append(f"{LOCK_FILENAME} is out of date")
    rep: dict[str, Any] = {
        "src_loc": sum(locs.values()),
        "max_module_loc": max(locs.values(), default=0),
        "module_locs": locs,
        "adr_count": adrs,
        "agents_md_lines": ag["lines"],
        "agents_md_chars": ag["chars"],
        "agents_md_html_comments": ag["html_comments"],
        "mac_broker_ports": mf.meta.get("mac_broker_ports", -1),
        "locked_packages": sorted(pkgs),
        "ok": not errs,
        "errors": errs,
    }
    return rep, errs
