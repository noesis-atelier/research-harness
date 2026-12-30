"""Continuous SOTA, SPDX, security-floor, and API deprecation radar."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from research_harness.manifest import audit_uv_lock, load_manifest, load_upstream_map, normalize_pkg
from research_harness.packs import PERMISSIVE_OSI_LICENSES, load_topic_pack

DEPRECATION_WATCHLIST: tuple[dict[str, str], ...] = (
    {
        "id": "ifixit_v2_keyless_sunset",
        "deadline": "2027-01-01",
        "pack": "packs/nyc-local-consumer/topic-pack.toml",
        "connector_id": "ifixit_api_v2",
        "required_env_var": "IFIXIT_API_KEY",
    },
)


def _vtuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v)) or (0,)


def _is_exc(pkg: str, spdx: str) -> bool:
    n = normalize_pkg(pkg)
    return (n == "just" and spdx == "CC0-1.0") or (
        n == "xerj" and spdx in {"Apache-2.0", "XERJ-PREBUILT-EXCEPTION"}
    )


def _spdx_ok(pkg: str, spdx: str, osi: set[str], banned: set[str]) -> bool:
    s = spdx.strip()
    if not s or s in banned:
        return False
    if s in osi or _is_exc(pkg, s):
        return True
    if " OR " in s and " AND " not in s:
        return any(p.strip() in osi or _is_exc(pkg, p.strip()) for p in s.split(" OR "))
    if " AND " in s:
        return all(_spdx_ok(pkg, p.strip(), osi, banned) for p in s.split(" AND "))
    return False


def _audit_mise(root: Path) -> tuple[int, list[str]]:
    mt, ml = root / "mise.toml", root / "mise.lock"
    if not ml.is_file():
        return 0, ["missing mise.lock"]
    tools = tomllib.loads(ml.read_text("utf-8")).get("tools", {})
    errs: list[str] = []
    if mt.is_file():
        for t in sorted(tomllib.loads(mt.read_text("utf-8")).get("tools", {})):
            ent = tools.get(t)
            if not ent:
                errs.append(f"mise.lock missing tool: {t}")
            elif isinstance(ent, list) and not any(
                isinstance(e, dict) and e.get("version") for e in ent
            ):
                errs.append(f"mise.lock tool {t} missing version")
    return len(tools), errs


def _audit_triggers(
    mf_raw: dict[str, Any], osi: set[str], banned: set[str]
) -> tuple[int, list[str]]:
    trigs = mf_raw.get("upgrade_triggers", {})
    if not isinstance(trigs, dict) or not trigs:
        return 0, ["missing [upgrade_triggers] in RESEARCH_ECOSYSTEM_MANIFEST.toml"]
    errs: list[str] = []
    for name, spec in trigs.items():
        if not isinstance(spec, dict) or not str(spec.get("trigger", "")).strip():
            errs.append(f"upgrade_trigger {name} missing trigger")
        elif not _spdx_ok(name, str(spec.get("spdx", "")), osi, banned):
            errs.append(f"upgrade_trigger {name} non-permissive SPDX: {spec.get('spdx')!r}")
    return len(trigs), errs


def _audit_sbom(sbom_path: Path, pol: dict[str, Any]) -> tuple[int, list[str]]:
    comps = json.loads(sbom_path.read_text("utf-8")).get("components")
    if not isinstance(comps, list):
        return 0, ["SBOM missing components array"]
    osi = set(pol.get("osi_allowlist", PERMISSIVE_OSI_LICENSES))
    banned_lic = set(pol.get("banned_licenses", ()))
    banned_pkg = {normalize_pkg(p) for p in pol.get("banned_packages", ())}
    floors = {normalize_pkg(k): str(v) for k, v in pol.get("security_floors", {}).items()}
    errs: list[str] = []
    for c in comps:
        if not isinstance(c, dict):
            continue
        name, ver = str(c.get("name", "")), str(c.get("version", ""))
        norm = normalize_pkg(name)
        if norm in banned_pkg:
            errs.append(f"SBOM banned package: {name}=={ver}")
        spec = floors.get(norm, "")
        if spec.startswith(">=") and ver and _vtuple(ver) < _vtuple(spec[2:]):
            errs.append(f"SBOM security floor violated: {name}=={ver} < {spec}")
        for le in c.get("licenses", []):
            if not isinstance(le, dict):
                continue
            lic = le.get("license") if isinstance(le.get("license"), dict) else {}
            spdx = str(le.get("expression") or lic.get("id") or lic.get("name") or "").strip()
            if spdx and not _spdx_ok(name, spdx, osi, banned_lic):
                errs.append(f"SBOM non-allowlisted SPDX {spdx!r} on {name}")
    return len(comps), errs


def _audit_deprecations(
    root: Path, as_of: date
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    items, warns, errs = [], [], []
    for r in DEPRECATION_WATCHLIST:
        days = (date.fromisoformat(r["deadline"]) - as_of).days
        pf = root / r["pack"]
        ok = False
        if pf.is_file():
            for c in load_topic_pack(pf).connectors:
                if c.get("id") == r["connector_id"]:
                    ok = str(c.get("auth_mode", "none")) != "none" and (
                        str(c.get("env_var", "")) == r["required_env_var"]
                    )
        status = "mitigated_api_key_enforced" if ok else "unmitigated_keyless_risk"
        if days <= 30:
            warns.append(f"deprecation {r['id']} deadline {r['deadline']} in {days}d ({status})")
        if not ok:
            errs.append(
                f"deprecation {r['id']}: {r['connector_id']} missing {r['required_env_var']}"
            )
        items.append(
            {
                "id": r["id"],
                "deadline": r["deadline"],
                "days_remaining": days,
                "api_key_enforced": ok,
                "status": status,
            }
        )
    return items, warns, errs


def run_sota_radar(
    root: Path, *, sbom_path: Path | None = None, as_of: date | None = None
) -> dict[str, Any]:
    """Audit uv.lock, mise.lock, upstream-map, manifest triggers, deprecations & optional SBOM."""
    repo, today = Path(root).resolve(), as_of or datetime.now(UTC).date()
    mf, up = load_manifest(repo), load_upstream_map(repo)
    mf_raw = tomllib.loads((repo / "RESEARCH_ECOSYSTEM_MANIFEST.toml").read_text("utf-8"))
    pol = up.get("policy", {})
    osi = set(pol.get("osi_allowlist", PERMISSIVE_OSI_LICENSES))
    banned_lic = set(pol.get("banned_licenses", ()))
    errs: list[str] = []
    if mf.meta.get("mac_broker_ports") != 0:
        errs.append(f"ADR-0002 violation: mac_broker_ports={mf.meta.get('mac_broker_ports')}")
    if mf.meta.get("spdx_firewall") != "PERMISSIVE_OSI_ONLY":
        errs.append("spdx_firewall must be PERMISSIVE_OSI_ONLY")
    floors = {normalize_pkg(k): str(v) for k, v in pol.get("security_floors", {}).items()}
    errs.extend(
        f"missing security_floor: {f}" for f in ("lancedb", "python-dotenv") if f not in floors
    )
    uv_pkgs, uv_e = audit_uv_lock(repo, up)
    mise_n, mise_e = _audit_mise(repo)
    trig_n, trig_e = _audit_triggers(mf_raw, osi, banned_lic)
    deps, warns, dep_e = _audit_deprecations(repo, today)
    sbom_n, sbom_e = _audit_sbom(sbom_path, pol) if sbom_path else (0, [])
    errs.extend([*uv_e, *mise_e, *trig_e, *dep_e, *sbom_e])
    return {
        "ok": not errs,
        "as_of": today.isoformat(),
        "uv_lock_packages": len(uv_pkgs),
        "mise_lock_tools": mise_n,
        "upgrade_triggers_count": trig_n,
        "sbom_components_checked": sbom_n,
        "deprecations": deps,
        "warnings": warns,
        "errors": errs,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="connectors.sota_radar")
    p.add_argument("--root", default=".")
    p.add_argument("--sbom", default=None)
    p.add_argument("--as-of", default=None, dest="as_of")
    a = p.parse_args(argv)
    res = run_sota_radar(
        Path(a.root),
        sbom_path=Path(a.sbom) if a.sbom else None,
        as_of=date.fromisoformat(a.as_of) if a.as_of else None,
    )
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
