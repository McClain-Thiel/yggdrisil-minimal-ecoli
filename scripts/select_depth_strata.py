#!/usr/bin/env python3
"""Select fixed depth strata from audited reports without running any evaluations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from scripts.collect_search_replication import audit_report, collect
from scripts.plan_search_replication import (
    digest,
    encoded,
    relative_path,
    verify_bundle,
)

# Inclusive windows. The final label states the actual lower bound, not 2200.
STRATA = (
    ("1250", 1200, 1299),
    ("1500", 1450, 1549),
    ("1750", 1700, 1799),
    ("2000", 1950, 2049),
    ("2150+", 2150, None),
)
THRESHOLDS = (1250, 1500, 1750, 2000, 2150)


def select_run(
    spec: dict[str, Any],
    job: dict[str, Any],
    report: dict[str, Any],
    root_ids: list[str],
    protocol_sha256: str,
) -> dict[str, Any]:
    """Keep empty windows and early stops explicit; never use validation outcomes."""
    audit = audit_report(spec, job, report, root_ids, protocol_sha256)
    passing, progress = [], []
    best = len(root_ids)
    completed = 0
    for row in report["candidates"]:
        if row["evaluation_complete"]:
            completed += 1
            fba = row["evaluations"]["fba"]["metrics"]
            rba = row["evaluations"]["resource_allocation"]["metrics"]
            if (
                fba["feasible"]
                and fba["growth_rate"] is not None
                and fba["growth_rate"] > 0
                and rba["feasible_at_growth_floor"]
            ):
                candidate = {
                    "state_id": row["state_id"],
                    "deleted_gene_ids": row["deleted_gene_ids"],
                    "deletions": len(row["deleted_gene_ids"]),
                    "fba_growth": fba["growth_rate"],
                    "candidate_index": row["candidate_index"],
                }
                passing.append(candidate)
                best = max(best, candidate["deletions"])
        progress.append(
            {
                "attempted_candidates": row["candidate_index"],
                "completed_evaluations": completed,
                "best_feasible_deletions": best,
            }
        )
    selections = []
    for label, lower, upper in STRATA:
        eligible = [
            r
            for r in passing
            if r["deletions"] >= lower and (upper is None or r["deletions"] <= upper)
        ]
        nominee = min(
            eligible,
            key=lambda r: (-r["deletions"], -r["fba_growth"], r["state_id"]),
            default=None,
        )
        selections.append(
            {
                "stratum": label,
                "lower_inclusive": lower,
                "upper_inclusive": upper,
                "eligible_candidates": len(eligible),
                "nominee": nominee,
                "missing_reason": "no_evaluated_passing_candidate_in_window"
                if nominee is None
                else None,
            }
        )
    return {
        "run_id": job["run_id"],
        "method": job["method"],
        "seed": job["seed"],
        "candidate_budget": job["new_candidate_slots"],
        "status": audit["status"],
        "stop_reason": audit["stop_reason"],
        "error": audit["error"],
        "attempted_unique_candidates": audit["attempted_unique_candidates"],
        "completed_evaluations": audit["completed_evaluations"],
        "selections": selections,
        "progress": progress,
    }


def reachability(
    rows: list[dict[str, Any]], budgets: list[int]
) -> list[dict[str, Any]]:
    """Report observed attainment and unresolved early stops, using assigned runs."""
    result = []
    for method in sorted({r["method"] for r in rows}):
        cohort = [r for r in rows if r["method"] == method]
        for budget in budgets:
            if any(budget > r["candidate_budget"] for r in cohort):
                continue
            for threshold in THRESHOLDS:
                reached = unresolved = observed = 0
                for run in cohort:
                    prefix = run["progress"][:budget]
                    attained = (
                        bool(prefix)
                        and prefix[-1]["best_feasible_deletions"] >= threshold
                    )
                    exposed = (
                        len(prefix) == budget
                        and prefix[-1]["completed_evaluations"] == budget
                    )
                    reached += int(attained)
                    observed += int(exposed)
                    unresolved += int(not attained and not exposed)
                result.append(
                    {
                        "method": method,
                        "candidate_budget": budget,
                        "threshold": threshold,
                        "assigned_searches": len(cohort),
                        "reached": reached,
                        "fully_observed_at_budget": observed,
                        "unresolved_early_stops": unresolved,
                        "observed_attainment_fraction": reached / len(cohort),
                        "possible_attainment_fraction": (reached + unresolved)
                        / len(cohort),
                    }
                )
    return result


def selection_manifest(
    rows: list[dict[str, Any]], *, retrospective: bool
) -> dict[str, Any]:
    if len({r["run_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate search run in selection cohort")
    unique: dict[str, dict[str, Any]] = {}
    for run in rows:
        for selection in run["selections"]:
            nominee = selection["nominee"]
            if nominee is None:
                continue
            key = nominee["state_id"]
            item = unique.setdefault(
                key,
                {
                    "state_id": key,
                    "deleted_gene_ids": sorted(nominee["deleted_gene_ids"]),
                    "deletions": nominee["deletions"],
                    "source_selections": [],
                },
            )
            if item["deleted_gene_ids"] != sorted(nominee["deleted_gene_ids"]):
                raise ValueError("Conflicting genotype for a shared state identity")
            item["source_selections"].append(
                {"run_id": run["run_id"], "stratum": selection["stratum"]}
            )
    return {
        "schema_version": 1,
        "retrospective": retrospective,
        "selection_rule": "Depth descending, finite FBA growth descending, state_id ascending, within inclusive windows; fully evaluated FBA/RBA-passing states only.",
        "outcomes_used_by_selector": False,
        "paid_launch_authorized": False,
        "runs": rows,
        "unique_genotypes": sorted(unique.values(), key=lambda r: r["state_id"]),
        "maximum_candidate_lineages": 3 * len(unique),
        "simulation_seeds": [101, 211, 307],
        "max_generations": 20,
        "interpretation": "Retrospective selection is exploratory even though the selector does not read outcomes. Missing strata remain missing. Searches and strata share ancestry; repeated simulation seeds and shared genotypes are not independent searches. Model exceptions are unresolved outcomes, not observed biological failures.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--retrospective", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to replace a frozen stratum selection")
    spec, jobs = verify_bundle(args.bundle)
    collect(args.bundle)  # Check every report's S3/W&B receipt before selection.
    root = json.loads((args.bundle / "inputs/starting-genotype.json").read_bytes())
    protocol_hash = digest((args.bundle / "protocol.json").read_bytes())
    rows = [
        select_run(
            spec,
            job,
            json.loads(
                (
                    relative_path(args.bundle, job["directory"]) / "run-report.json"
                ).read_bytes()
            ),
            root["deleted_gene_ids"],
            protocol_hash,
        )
        for job in jobs
    ]
    result = selection_manifest(rows, retrospective=args.retrospective)
    result["protocol_sha256"] = protocol_hash
    result["reachability"] = reachability(rows, spec["search"]["checkpoints"])
    with args.output.open("xb") as handle:
        handle.write(encoded(result))
    print(
        f"Selected {len(result['unique_genotypes'])} unique genotypes; no validation launched"
    )


if __name__ == "__main__":
    main()
