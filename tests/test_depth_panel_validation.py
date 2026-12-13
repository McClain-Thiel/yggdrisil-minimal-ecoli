from copy import deepcopy

import pytest

from scripts.depth_panel_validation import verify_approval, verify_nominee


def candidate(name, ids, growth=1.0, complete=True):
    return {
        "state_id": name,
        "candidate_index": len(ids),
        "deleted_gene_ids": ids,
        "evaluation_complete": complete,
        "evaluations": {
            "fba": {"metrics": {"feasible": True, "growth_rate": growth}},
            "resource_allocation": {"metrics": {"feasible_at_growth_floor": True}},
        },
    }


def fixture():
    report = {
        "candidates": [
            candidate("shallow", ["a"]),
            candidate("chosen", ["a", "b"]),
            candidate("endpoint", ["a", "b", "c"]),
        ]
    }
    nominee = {
        "state_id": "chosen",
        "deleted_gene_ids": ["a", "b"],
        "deletion_count": 2,
        "candidate_index": 2,
        "fba_growth_rate": 1.0,
        "run_id": "source",
        "source_selections": [
            {"run_id": "source", "lower_inclusive": 1, "upper_inclusive": 2}
        ],
    }
    return report, nominee


def test_intermediate_depth_winner_is_valid_without_being_final_endpoint():
    verify_nominee(*fixture())


@pytest.mark.parametrize(
    "change",
    ["incomplete", "rba", "nonfinite", "genes", "deeper", "growth", "duplicate"],
)
def test_invalid_or_nonwinning_nominees_are_rejected(change):
    report, nominee = fixture()
    selected = report["candidates"][1]
    if change == "incomplete":
        selected["evaluation_complete"] = False
    elif change == "rba":
        selected["evaluations"]["resource_allocation"]["metrics"][
            "feasible_at_growth_floor"
        ] = False
    elif change == "nonfinite":
        selected["evaluations"]["fba"]["metrics"]["growth_rate"] = float("nan")
    elif change == "genes":
        nominee["deleted_gene_ids"] = ["a", "z"]
    elif change == "deeper":
        nominee["source_selections"][0]["upper_inclusive"] = 3
    elif change == "growth":
        report["candidates"].append(candidate("better", ["a", "c"], growth=2.0))
    else:
        report["candidates"].append(deepcopy(selected))
    with pytest.raises(ValueError):
        verify_nominee(report, nominee)


def approval():
    return {
        "paid_launch": True,
        "model_calls_allowed": False,
        "total_session_cap_usd": 100,
        "maximum_workers": 3,
        "maximum_parallel_cells_per_worker": 24,
        "nominations_sha256": "frozen",
        "authorized_start_unix": 1000,
        "science_deadline_unix": 44200,
        "stop_deadline_unix": 51400,
        "maximum_compute_usd": "67.7376",
    }


def test_exact_scoped_authorization_passes():
    verify_approval(approval(), "frozen")


@pytest.mark.parametrize(
    "field,value",
    [
        ("paid_launch", False),
        ("model_calls_allowed", True),
        ("maximum_workers", 4),
        ("total_session_cap_usd", 101),
        ("nominations_sha256", "changed"),
        ("science_deadline_unix", 44201),
        ("stop_deadline_unix", 51401),
        ("maximum_compute_usd", "68"),
        ("authorized_start_unix", float("nan")),
        ("maximum_compute_usd", "NaN"),
        ("maximum_compute_usd", "-1"),
    ],
)
def test_expanded_or_unapproved_execution_rejected(field, value):
    record = approval()
    record[field] = value
    with pytest.raises(ValueError):
        verify_approval(record, "frozen")
