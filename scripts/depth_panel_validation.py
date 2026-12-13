"""Verify frozen depth-panel nominees and bounded validation authorizations."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any


def passing(candidate: dict[str, Any]) -> bool:
    if not candidate["evaluation_complete"]:
        return False
    fba = candidate["evaluations"]["fba"]["metrics"]
    rba = candidate["evaluations"]["resource_allocation"]["metrics"]
    growth = fba["growth_rate"]
    return bool(
        fba["feasible"]
        and growth is not None
        and math.isfinite(growth)
        and growth > 0
        and rba["feasible_at_growth_floor"]
    )


def verify_nominee(report: dict[str, Any], nominee: dict[str, Any]) -> None:
    """Reproduce the depth-window winner, rather than requiring the final endpoint."""
    candidates = report["candidates"]
    matches = [row for row in candidates if row["state_id"] == nominee["state_id"]]
    if len(matches) != 1:
        raise ValueError("Nominee must occur exactly once in its source report")
    selected = matches[0]
    if (
        not passing(selected)
        or sorted(selected["deleted_gene_ids"]) != nominee["deleted_gene_ids"]
        or len(selected["deleted_gene_ids"]) != nominee["deletion_count"]
        or selected["candidate_index"] != nominee["candidate_index"]
        or selected["evaluations"]["fba"]["metrics"]["growth_rate"]
        != nominee["fba_growth_rate"]
    ):
        raise ValueError("Nominee differs from its completed growth-gate evaluation")
    origins = [
        row
        for row in nominee["source_selections"]
        if row["run_id"] == nominee["run_id"]
    ]
    if not origins:
        raise ValueError("Nominee lacks its canonical source selection")
    for origin in origins:
        lower, upper = origin["lower_inclusive"], origin["upper_inclusive"]
        eligible = [
            row
            for row in candidates
            if passing(row)
            and len(row["deleted_gene_ids"]) >= lower
            and (upper is None or len(row["deleted_gene_ids"]) <= upper)
        ]
        if not eligible:
            raise ValueError("Frozen depth window contains no eligible candidate")
        winner = min(
            eligible,
            key=lambda row: (
                -len(row["deleted_gene_ids"]),
                -row["evaluations"]["fba"]["metrics"]["growth_rate"],
                row["state_id"],
            ),
        )
        if winner["state_id"] != nominee["state_id"]:
            raise ValueError("Frozen nominee does not reproduce the depth selection")


def verify_approval(approval: dict[str, Any], nominations_sha256: str) -> None:
    if (
        approval["paid_launch"] is not True
        or approval["model_calls_allowed"] is not False
        or approval["total_session_cap_usd"] != 100
        or approval["maximum_workers"] != 3
        or approval["maximum_parallel_cells_per_worker"] != 24
        or approval["nominations_sha256"] != nominations_sha256
    ):
        raise ValueError("Missing or mismatched depth-panel authorization")
    start = approval["authorized_start_unix"]
    science = approval["science_deadline_unix"]
    stop = approval["stop_deadline_unix"]
    if not all(
        type(value) in (int, float) and math.isfinite(value)
        for value in (start, science, stop)
    ):
        raise ValueError("Invalid absolute deadlines")
    if (
        not 0 < science - start <= 12 * 3600
        or not 3600 <= stop - science
        or stop - start > 14 * 3600
    ):
        raise ValueError("Validation deadlines exceed approved bounds")
    compute = Decimal(str(approval["maximum_compute_usd"]))
    if not compute.is_finite() or not 0 < compute <= Decimal("67.7376"):
        raise ValueError("Compute allowance exceeds the cost proposal")
