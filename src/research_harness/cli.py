"""Thin argparse CLI for the Research Convergence Harness."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # noqa: S404
import sys
from datetime import UTC, datetime
from pathlib import Path

from research_harness import convergence as cv
from research_harness import manifest as mf
from research_harness import models as md
from research_harness import packs as pk

WORKERS = ("facet-researcher", "adversarial-skeptic", "convergence-arbiter")


def _init_campaign(a: argparse.Namespace, root: Path) -> int:
    pp = root / "packs" / a.domain / "topic-pack.toml"
    pack = pk.load_topic_pack(pp)
    out = Path(a.out).resolve() / a.domain / a.slug
    out.mkdir(parents=True, exist_ok=True)
    now, lens = datetime.now(UTC), str(pack.rubric.get("decision_lens", "custom_rubric_v1"))
    pit = str(bool(pack.pack.get("requires_pit", False))).lower()
    brief = (
        f'schema_version = "1.0.0"\nrun_id = "{now:%Y-%m-%dT%H%MZ}-{a.slug}"\n'
        f'topic_pack_id = "{pack.pack["id"]}"\ntopic_pack_sha256 = "{mf.sha256_file(pp)}"\n'
        f'domain = "{a.domain}"\nquery_shape = "comparative_pareto"\ndecision_lens = "{lens}"\n'
        f'as_of_utc = "{now:%Y-%m-%dT%H:%M:%SZ}"\nrequires_pit = {pit}\npit_cutoff_utc = ""\n'
        f"question = {json.dumps(a.question)}\n\n"
        "[compliance]\nzero_scraping_bypass = true\nmac_broker_ports = 0\n"
    )
    (out / "brief.toml").write_text(brief, "utf-8")
    print(out / "brief.toml")
    return 0


def _eval_verdict(target: Path, root: Path, write: bool) -> int:
    if target.is_dir():
        out = cv.evaluate_run_dir(target).model_dump_json(indent=2) + "\n"
        if write:
            (target / "convergence_verdict.json").write_text(out, "utf-8")
        print(out, end="")
        return 0
    v = md.ConvergenceVerdict.model_validate_json(target.read_text("utf-8"))
    errs = cv.verify_artifact_digests(target.parent, v)
    opa, rego, opa_ok = shutil.which("opa"), root / "policy" / "convergence_gate.rego", None
    if opa and rego.is_file():
        cmd = [opa, "eval", "--format", "raw", "-d", str(rego), "-i", str(target)]
        cmd.append("data.research.convergence.allow")
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603
        opa_ok = proc.returncode == 0 and proc.stdout.strip() == "true"
        if not opa_ok:
            errs.append(f"OPA denied: {proc.stderr.strip() or proc.stdout.strip()}")
    print(json.dumps({"ok": not errs, "opa_allow": opa_ok, "errors": errs}, indent=2))
    return int(bool(errs))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="research-harness")
    p.add_argument("--root", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seal")
    sub.add_parser("sync-workers")
    sub.add_parser("verify-manifest").add_argument("--no-lock", action="store_true")
    vp = sub.add_parser("validate-pack")
    vp.add_argument("path", nargs="?")
    vp.add_argument("--all", action="store_true")
    ic = sub.add_parser("init-campaign")
    ic.add_argument("--domain", required=True)
    ic.add_argument("--slug", required=True)
    ic.add_argument("--out", default="runs")
    ic.add_argument("--question", default="Define question")
    ev = sub.add_parser("eval-verdict")
    ev.add_argument("target")
    ev.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    root = Path(a.root).resolve()
    if a.cmd == "seal":
        print(json.dumps({"sealed_files": mf.seal_manifest(root)["file_count"]}))
        return 0
    if a.cmd == "verify-manifest":
        rep, errs = mf.verify_manifest(root, check_lock=not a.no_lock)
        print(json.dumps(rep, indent=2, sort_keys=True))
        return int(bool(errs))
    if a.cmd == "validate-pack":
        res = pk.validate_all_packs(root, None if a.all else a.path)
        print(json.dumps(res, indent=2, sort_keys=True))
        return int(any(res.values()))
    if a.cmd == "init-campaign":
        return _init_campaign(a, root)
    if a.cmd == "sync-workers":
        wfiles = [f".claude/agents/{n}.md" for n in WORKERS] + [
            f".codex/agents/{n}.toml" for n in WORKERS
        ]
        miss = [f for f in (*wfiles, "opencode.json") if not (root / f).is_file()]
        print(json.dumps({"workers": list(WORKERS), "missing": miss}, indent=2))
        return int(bool(miss))
    return _eval_verdict(Path(a.target).resolve(), root, bool(a.write))


if __name__ == "__main__":
    sys.exit(main())
