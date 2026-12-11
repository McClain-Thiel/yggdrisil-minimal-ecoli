#!/usr/bin/env python3
"""Reconcile preserved search archives, graphs and nominations without executing science."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import tarfile
from collections import Counter
from contextlib import closing
from pathlib import Path, PurePosixPath
from typing import Any

from scripts.collect_search_replication import audit_report, decode_graph_value
from scripts.plan_search_replication import digest, encoded, gene_ids, state_id
from scripts.select_depth_strata import reachability, select_run, selection_manifest

EXTRACT = {
    "graph.sqlite",
    "run-report.json",
    "protocol.json",
    "jobs.json",
    "inputs/starting-genotype.json",
    "inputs/dossier.json",
}


def verify_archive(
    archive: Path,
    checkpoint: dict[str, Any],
    output: Path,
    *,
    extract: set[str] | None = None,
) -> int:
    """Hash every regular member; extract only fixed data names into a new folder."""
    ref = checkpoint["archive"]
    with archive.open("rb") as handle:
        actual = hashlib.file_digest(handle, "sha256").hexdigest()
    if archive.stat().st_size != ref["bytes"] or actual != ref["sha256"]:
        raise ValueError(f"Archive checksum mismatch: {archive}")
    files = checkpoint.get("files")
    if files is None:
        index_ref = checkpoint["index"]
        index_raw = (archive.parent / f"{index_ref['sha256']}.json").read_bytes()
        if (
            digest(index_raw) != index_ref["sha256"]
            or len(index_raw) != index_ref["bytes"]
        ):
            raise ValueError("Closed-attempt index checksum mismatch")
        files = json.loads(index_raw)["files"]
    expected = {f["path"]: f for f in files}
    if len(expected) != len(files):
        raise ValueError("Duplicate indexed archive member")
    if output.exists():
        raise FileExistsError(f"Audit extraction directory already exists: {output}")
    output.mkdir(parents=True)
    seen = set()
    with tarfile.open(archive, "r|gz") as bundle:
        for member in bundle:
            name = member.name
            path = PurePosixPath(name)
            if (
                not member.isfile()
                or path.is_absolute()
                or ".." in path.parts
                or name != str(path)
                or name in seen
                or name not in expected
            ):
                raise ValueError(f"Unexpected or unsafe archive member: {name}")
            seen.add(name)
            reference = expected[name]
            if member.size != reference["bytes"]:
                raise ValueError(f"Member size mismatch: {name}")
            source = bundle.extractfile(member)
            if source is None:
                raise ValueError(f"Unreadable member: {name}")
            checksum = hashlib.sha256()
            target = output / name
            if name in (EXTRACT if extract is None else extract):
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as destination:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        checksum.update(chunk)
                        destination.write(chunk)
            else:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    checksum.update(chunk)
            if checksum.hexdigest() != reference["sha256"]:
                raise ValueError(f"Member checksum mismatch: {name}")
    if seen != set(expected):
        raise ValueError(f"Missing archive members: {sorted(set(expected) - seen)}")
    return len(seen)


def reconcile_graph(path: Path, report: dict[str, Any], root: dict[str, Any]) -> None:
    """Check genotype identity and every exported metric against read-only SQLite."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("Graph failed SQLite quick_check")
        nodes = db.execute(
            "SELECT state_id, state_json FROM states ORDER BY rowid"
        ).fetchall()
        if len(nodes) != len(report["candidates"]) + 1:
            raise ValueError("Graph/report candidate counts differ")
        if nodes[0][0] != state_id(root["deleted_gene_ids"]):
            raise ValueError("Graph root differs from the frozen input")
        stored_root = decode_graph_value(json.loads(nodes[0][1]))["deleted_genes"]
        if gene_ids(stored_root) != gene_ids(root["deleted_gene_ids"]):
            raise ValueError("Stored root genotype does not match its identity")
        records: dict[str, dict[str, Any]] = {}
        for key, evaluator, raw in db.execute(
            "SELECT state_id, evaluator_id, metrics_json FROM evaluations"
        ):
            if evaluator in records.setdefault(key, {}):
                raise ValueError("Duplicate evaluator identity for state")
            records[key][evaluator] = decode_graph_value(json.loads(raw))
        for (key, raw), candidate in zip(nodes[1:], report["candidates"], strict=True):
            ids = gene_ids(decode_graph_value(json.loads(raw))["deleted_genes"])
            if (
                key != candidate["state_id"]
                or key != state_id(ids)
                or ids != gene_ids(candidate["deleted_gene_ids"])
            ):
                raise ValueError("Graph/report genotype mismatch")
            exported = {
                v["evaluator_id"]: v["metrics"]
                for v in candidate["evaluations"].values()
            }
            if records.get(key, {}) != exported:
                raise ValueError("Graph/report evaluation mismatch")


def audit_study(nominations_path: Path, archives: Path, output: Path) -> dict[str, Any]:
    raw = nominations_path.read_bytes()
    nominations = json.loads(raw)
    rows, verified = [], []
    seen = set()
    canonical_context: Path | None = None
    for saved in nominations["runs"]:
        if saved["run_id"] in seen:
            raise ValueError("Duplicate assigned run")
        seen.add(saved["run_id"])
        checkpoint = saved["verification"]["checkpoint"]
        archive = archives / f"{checkpoint['archive']['sha256']}.tar.gz"
        folder = output / "extracted" / saved["run_id"]
        count = verify_archive(archive, checkpoint, folder)
        if (folder / "protocol.json").exists():
            canonical_context = folder
        if canonical_context is None:
            raise ValueError("Closure archive needs a verified context from this study")
        # Authorized early-stop archives store only changed closure files. Bind
        # their reports to the same hashed protocol/root as the full checkpoints.
        protocol_raw = (canonical_context / "protocol.json").read_bytes()
        protocol_hash = digest(protocol_raw)
        report_raw = (folder / "run-report.json").read_bytes()
        if (
            protocol_hash != nominations["protocol_sha256"]
            or digest(report_raw) != saved["report_sha256"]
        ):
            raise ValueError("Nomination/report/protocol checksum mismatch")
        spec = json.loads(protocol_raw)
        jobs = json.loads((canonical_context / "jobs.json").read_bytes())
        matches = [j for j in jobs if j["run_id"] == saved["run_id"]]
        if len(matches) != 1:
            raise ValueError("Missing or duplicate assigned job")
        job = matches[0]
        root = json.loads(
            (canonical_context / "inputs/starting-genotype.json").read_bytes()
        )
        report = json.loads(report_raw)
        checked = audit_report(
            spec,
            job,
            report,
            root["deleted_gene_ids"],
            protocol_hash,
            maximum_deletions=nominations.get("maximum_total_deletions"),
        )
        for key, value in checked.items():
            # The continuation collector adds this one explanatory finalist field.
            expected = saved[key]
            if key == "finalist" and expected is not None:
                expected = {
                    k: v
                    for k, v in expected.items()
                    if k != "unchanged_parent_finalist"
                }
            if expected != value:
                raise ValueError(
                    f"Nomination reconciliation failed: {saved['run_id']} / {key}"
                )
        reconcile_graph(folder / "graph.sqlite", report, root)
        row = select_run(spec, job, report, root["deleted_gene_ids"], protocol_hash)
        row["source_report_sha256"] = digest(report_raw)
        row["source_archive"] = checkpoint["archive"]
        rows.append(row)
        verified.append(
            {
                "run_id": saved["run_id"],
                "archive": checkpoint["archive"],
                "members_verified": count,
                "report_sha256": digest(report_raw),
                "graph_report_reconciled": True,
                "nomination_reconciled": True,
                "historical_status": saved["status"],
                "historical_error": saved["error"],
            }
        )
        print(f"Reconciled {saved['run_id']}", flush=True)
    if {(r["method"], r["seed"]) for r in rows} != {
        (j["method"], j["seed"]) for j in jobs
    } or len(rows) != len(jobs):
        raise ValueError("Assigned-search denominator does not match the protocol")
    result = selection_manifest(rows, retrospective=True)
    result.update(
        experiment_id=nominations["experiment_id"],
        source_nominations_sha256=digest(raw),
        protocol_sha256=protocol_hash,
        verification=verified,
        reachability=reachability(
            rows, sorted(set([25, 50, 100] + spec["search"]["checkpoints"]))
        ),
    )
    return result


def audit_outcomes(
    original: dict[str, Any], followup: dict[str, Any]
) -> dict[str, Any]:
    """Recount physical lineages and search-level endpoints without pooling stages."""
    allowed = {"reached_max_generations", "nondivision_max_duration", "model_exception"}

    def endpoint(row: dict[str, Any]) -> tuple[int, str]:
        n, reason = row["generations_completed"], row["terminal_reason"]
        if type(n) is not int or not 0 <= n <= 20 or reason not in allowed:
            raise ValueError("Unexpected saved validation endpoint")
        if (n == 20) != (reason == "reached_max_generations"):
            raise ValueError("Validation count disagrees with terminal reason")
        return n, reason

    original_physical: dict[tuple[str, int], tuple[int, str]] = {}
    by_run = {}
    original_methods: dict[str, dict[str, Any]] = {}
    for genotype in original["genotypes"]:
        outcomes = genotype["lineages"]
        if sorted(r["seed"] for r in outcomes) != [101, 211, 307]:
            raise ValueError("Missing or duplicate original simulation seed")
        passed = all(
            endpoint(r)[0] == 20
            and all(
                r[k] is True
                for k in (
                    "exact_knockouts",
                    "finite_emitted_mass_and_noninitial_time",
                    "numerical_policy_passed",
                )
            )
            for r in outcomes
        )
        if passed != genotype["all_three_seeds_passed"]:
            raise ValueError("Original genotype success disagrees with its checks")
        for outcome in outcomes:
            key = (genotype["state_id"], outcome["seed"])
            if key in original_physical:
                raise ValueError("Duplicate physical original lineage")
            original_physical[key] = endpoint(outcome)
        for link in genotype["search_runs"]:
            if link["run_id"] in by_run:
                raise ValueError("Original search maps to multiple nominees")
            by_run[link["run_id"]] = genotype["state_id"]
            method = original_methods.setdefault(
                link["method"],
                {
                    "assigned_searches": 0,
                    "all_three_at20": 0,
                    "terminal_counts": Counter(),
                },
            )
            method["assigned_searches"] += 1
            method["all_three_at20"] += int(passed)
            method["terminal_counts"].update(r["terminal_reason"] for r in outcomes)
    for name, row in original_methods.items():
        saved = original["methods"][name]
        if (
            row["assigned_searches"] != saved["assigned_searches"]
            or row["all_three_at20"] != saved["all_three_seed_primary_successes"]
        ):
            raise ValueError("Original method summary mismatch")
    if (
        len(original_physical) != original["lineages"]
        or sum(n for n, _ in original_physical.values()) != original["division_count"]
    ):
        raise ValueError("Original physical totals mismatch")
    followup_physical: dict[tuple[str, int], tuple[int, str]] = {}
    followup_methods: dict[str, dict[str, Any]] = {}
    reused_agents = 0
    for nominee in followup["comparison_rows"]:
        if sorted(r["simulation_seed"] for r in nominee["outcomes"]) != [101, 211, 307]:
            raise ValueError("Missing or duplicate follow-up simulation seed")
        passed = all(endpoint(r)[0] == 20 for r in nominee["outcomes"])
        if passed != nominee["all_three_reached20"]:
            raise ValueError("Follow-up nominee endpoint mismatch")
        row = followup_methods.setdefault(
            nominee["method"],
            {"assigned_searches": 0, "all_three_at20": 0, "terminal_counts": Counter()},
        )
        row["assigned_searches"] += 1
        row["all_three_at20"] += int(passed)
        row["terminal_counts"].update(r["terminal_reason"] for r in nominee["outcomes"])
        for outcome in nominee["outcomes"]:
            key = (nominee["state_id"], outcome["simulation_seed"])
            value = endpoint(outcome)
            if nominee["source_run_id"] in by_run:
                if (
                    by_run[nominee["source_run_id"]] != key[0]
                    or original_physical[key] != value
                ):
                    raise ValueError("Reused agent validation differs from original")
                reused_agents += 1
            else:
                if key in followup_physical and followup_physical[key] != value:
                    raise ValueError(
                        "Shared baseline genotype has conflicting outcomes"
                    )
                followup_physical[key] = value
    for name, row in followup_methods.items():
        saved = followup["method_summary"][name]
        if (
            row["assigned_searches"] != saved["assigned_searches"]
            or row["all_three_at20"] != saved["all_three_reached20"]
            or row["terminal_counts"] != saved["terminal_counts"]
        ):
            raise ValueError("Follow-up method summary mismatch")
    for control in followup["controls"]:
        key = (control["state_id"], control["simulation_seed"])
        if key in followup_physical:
            raise ValueError("Duplicated follow-up control")
        followup_physical[key] = endpoint(control)
    if (
        sum(n for n, _ in followup_physical.values())
        != followup["totals"]["completed_divisions"]
    ):
        raise ValueError("Follow-up physical totals mismatch")
    return {
        "original_methods": original_methods,
        "followup_display_methods": followup_methods,
        "original_physical_lineages": len(original_physical),
        "new_followup_physical_lineages": len(followup_physical),
        "reused_agent_lineage_links": reused_agents,
        "combined_physical_lineages": len(original_physical) + len(followup_physical),
        "combined_completed_divisions": sum(n for n, _ in original_physical.values())
        + sum(n for n, _ in followup_physical.values()),
        "verification_scope": "Reconciliation of preserved compact outcome tables; no regeneration or fresh download of full whole-cell trajectories.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nominations", type=Path, required=True)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to overwrite an earlier audit attempt")
    args.output.mkdir(parents=True)
    result = audit_study(args.nominations, args.archives, args.output)
    with (args.output / "audit.json").open("xb") as handle:
        handle.write(encoded(result))
    print(
        f"Audited {len(result['runs'])} searches; selected {len(result['unique_genotypes'])} unique stratum genotypes"
    )


if __name__ == "__main__":
    main()
