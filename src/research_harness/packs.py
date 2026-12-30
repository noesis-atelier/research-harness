"""Declarative topic-pack loader and compliance firewall validator."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from research_harness import PACK_SCHEMA_VERSION
from research_harness.manifest import load_manifest, load_upstream_map
from research_harness.models import TopicPack

PERMISSIVE_OSI_LICENSES = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD"}
) | {"MPL-2.0", "PostgreSQL", "NCSA"}
DECISION_LENSES = frozenset({"pareto_mcda_v1", "eligibility_roi_v1", "grade_reg_tree_v1"}) | {
    "pit_falsification_v1",
    "custom_rubric_v1",
}
VISIBILITIES = frozenset({"tier1-public", "tier2-private", "airgapped-local"})
KEBAB_RE, ENV_VAR_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$"), re.compile(r"^[A-Z][A-Z0-9_]*$")
SECRET_KEYS = frozenset({"api_key", "apikey", "secret", "password", "passwd"}) | {
    "access_token",
    "bearer_token",
    "private_key",
}
SECRET_VAL_RE = re.compile(
    r"(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{20,}"
    r"|xox[baprs]-[0-9A-Za-z\-]{10,}|AKIA[0-9A-Z]{16})"
)


def load_topic_pack(path: Path) -> TopicPack:
    return TopicPack.model_validate(tomllib.loads(path.read_text("utf-8")))


def _scan_secrets(obj: Any, prefix: str, errs: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            loc = f"{prefix}.{k}" if prefix else str(k)
            is_env = isinstance(v, str) and v.startswith("${") and v.endswith("}")
            if str(k).lower() in SECRET_KEYS and isinstance(v, str) and v.strip() and not is_env:
                errs.append(f"inline secret at {loc}")
            _scan_secrets(v, loc, errs)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _scan_secrets(item, f"{prefix}[{i}]", errs)
    elif isinstance(obj, str) and SECRET_VAL_RE.search(obj):
        errs.append(f"credential pattern at {prefix}")


def validate_topic_pack(
    path: Path,
    *,
    osi_allowlist: Iterable[str] | None = None,
    banned_packages: Iterable[str] | None = None,
    banned_extras: Iterable[str] | None = None,
    forbidden_ports: Iterable[int] | None = None,
    max_loc: int = 200,
) -> list[str]:
    txt = path.read_text("utf-8")
    n_loc = len(txt.splitlines())
    errs = [f"{path.name}: {n_loc} LOC > {max_loc}"] if max_loc > 0 and n_loc > max_loc else []
    try:
        raw = tomllib.loads(txt)
        tp = TopicPack.model_validate(raw)
    except Exception as exc:
        return [*errs, f"schema failed: {exc}"]

    spdx_ok = set(osi_allowlist) if osi_allowlist is not None else set(PERMISSIVE_OSI_LICENSES)
    b_pkgs = {p.lower() for p in (banned_packages or ())}
    b_ex, b_ports = [e.lower() for e in (banned_extras or ())], set(forbidden_ports or ())
    pk, cp, pid = tp.pack, tp.compliance, str(tp.pack.get("id", ""))
    checks = (
        (tp.schema_version == PACK_SCHEMA_VERSION, f"bad schema_version: {tp.schema_version}"),
        (bool(KEBAB_RE.match(pid)) or pid == "_template", f"pack.id not kebab-case: {pid!r}"),
        (pk.get("visibility") in VISIBILITIES, f"bad visibility: {pk.get('visibility')!r}"),
        (pk.get("ecosystem_boundary") == "ecosystem2-non-trading", "bad ecosystem_boundary"),
        (pk.get("max_broker_ports") == 0, "pack.max_broker_ports must be 0"),
        (cp.get("allow_html_scraping") is False, "allow_html_scraping must be false"),
        (cp.get("allow_captcha_bypass") is False, "allow_captcha_bypass must be false"),
        (cp.get("honor_robots_txt") is True, "honor_robots_txt must be true"),
        (cp.get("prompt_injection_untrusted_text") is not False, "untrusted_text cannot be false"),
        (tp.source_tiers.get("allow_t3_as_sole_support") is not True, "t3 sole support forbidden"),
        (
            tp.rubric.get("decision_lens") in DECISION_LENSES,
            f"bad lens: {tp.rubric.get('decision_lens')!r}",
        ),
    )
    errs.extend(msg for ok, msg in checks if not ok)
    errs.extend(
        f"non-permissive SPDX: {s}" for s in cp.get("allowed_spdx_licenses", []) if s not in spdx_ok
    )
    _scan_secrets(raw, "", errs)
    for c in tp.connectors:
        cid, ev = c.get("id", "<unnamed>"), c.get("env_var")
        if c.get("execution_layer") == "core_orchestrator":
            errs.append(f"connector {cid}: core_orchestrator forbidden")
        if c.get("enforce_protego_robots") is False:
            errs.append(f"connector {cid}: robots check cannot be false")
        if isinstance(ev, str) and ev and not ENV_VAR_RE.match(ev):
            errs.append(f"connector {cid}: invalid env_var {ev!r}")
        port = urlparse(str(c.get("base_url", ""))).port if c.get("base_url") else None
        if port is not None and port in b_ports:
            errs.append(f"connector {cid}: forbidden port {port}")
    seen: dict[str, str] = {}
    for s in tp.mcp_servers:
        sid = str(s.get("id", "<unnamed>"))
        if s.get("read_only") is not True:
            errs.append(f"mcp {sid}: read_only must be true")
        if str(s.get("spdx_license", "")) not in spdx_ok:
            errs.append(f"mcp {sid}: bad spdx_license {s.get('spdx_license')!r}")
        for src in s.get("owns_sources", []):
            if src in seen:
                errs.append(f"duplicate owns_sources {src!r}: {seen[src]} vs {sid}")
            seen[src] = sid
        cmd = " ".join(str(x) for x in [s.get("command", ""), *s.get("args", [])]).lower()
        errs.extend(f"mcp {sid}: banned extra {ex!r}" for ex in b_ex if ex in cmd)
        errs.extend(
            f"mcp {sid}: banned pkg {p!r}"
            for p in b_pkgs
            if re.search(rf"(?<![a-z0-9_-]){re.escape(p)}(?![a-z0-9_-])", cmd)
        )
    return errs


def validate_all_packs(root: Path, path: str | None = None, **kwargs: Any) -> dict[str, list[str]]:
    if not kwargs:
        up = load_upstream_map(root)["policy"] if (root / "upstream-map.toml").is_file() else {}
        em = load_manifest(root) if (root / "RESEARCH_ECOSYSTEM_MANIFEST.toml").is_file() else None
        ports = set(em.network.get("forbidden_ports", [])) if em else set()
        kwargs = {
            "osi_allowlist": up.get("osi_allowlist"),
            "banned_packages": up.get("banned_packages"),
            "banned_extras": up.get("banned_extras"),
            "forbidden_ports": ports,
        }
    if path:
        return {path: validate_topic_pack(Path(path), **kwargs)}
    pdir = root / "packs"
    if not pdir.is_dir():
        return {"packs": ["missing packs/ directory"]}
    return {
        p.relative_to(root).as_posix(): validate_topic_pack(p, **kwargs)
        for p in sorted(pdir.glob("*/topic-pack.toml"))
    }
