"""Synthetic regression checks for selection and incomplete-search denominators."""

from copy import deepcopy

import pytest

from scripts.plan_search_replication import gene_set_sha256, state_id
from scripts.select_depth_strata import reachability, select_run, selection_manifest


def fixture(depths):
    root = [f"b{i:04d}" for i in range(1030)]
    identities = {
        n: n
        for n in (
            "fba",
            "resource_allocation",
            "genome_size",
            "essentiality",
            "module_retention",
        )
    }
    spec = {
        "evaluator_ids": identities,
        "starting_genotype": {"registry_genes": 4290},
        "growth_gates": {"rba_growth_floor_per_hour": 0.1},
        "search": {"checkpoints": [25, 50, 100]},
    }
    job = {
        "run_id": "fixture",
        "method": "test",
        "seed": 1,
        "model_cap_usd": 30,
        "new_candidate_slots": 100,
    }
    candidates = []
    for index, depth in enumerate(depths, 1):
        ids = [f"b{i:04d}" for i in range(depth)]
        metrics = {
            "fba": {"feasible": True, "growth_rate": 1.0},
            "resource_allocation": {
                "feasible_at_growth_floor": True,
                "growth_rate_floor_h": 0.1,
            },
            "genome_size": {"genes_deleted": depth},
            "essentiality": {},
            "module_retention": {},
        }
        candidates.append(
            {
                "candidate_index": index,
                "state_id": state_id(ids),
                "deleted_gene_ids": ids,
                "evaluation_complete": True,
                "evaluations": {
                    n: {"evaluator_id": n, "metrics": m} for n, m in metrics.items()
                },
            }
        )
    report = {
        **{k: job[k] for k in ("run_id", "method", "seed")},
        "protocol_sha256": "f" * 64,
        "starting_deletion_set_sha256": gene_set_sha256(root),
        "evaluator_ids": identities,
        "status": "failed",
        "stop_reason": "exception",
        "error": {"type": "fixture"},
        "validation_started": False,
        "model_spend_usd": 0,
        "wall_time_s": 1,
        "cpu_hours": 0,
        "candidates": candidates,
    }
    return spec, job, report, root


def select(data):
    spec, job, report, root = data
    return select_run(spec, job, report, root, "f" * 64)


def test_inclusive_windows_missing_strata_and_failed_growth_gates():
    data = fixture(
        [1199, 1200, 1299, 1300, 1450, 1549, 1550, 1700, 1799, 1950, 2049, 2149, 2150]
    )
    data[2]["candidates"][8]["evaluations"]["fba"]["metrics"]["growth_rate"] = 0
    data[2]["candidates"][9]["evaluations"]["resource_allocation"]["metrics"][
        "feasible_at_growth_floor"
    ] = False
    data[2]["candidates"][10]["evaluation_complete"] = False
    data[2]["candidates"][10]["incomplete_reason"] = "Interrupted evaluation"
    data[2]["candidates"][10]["evaluations"].pop("fba")
    row = select(data)
    assert [
        s["nominee"]["deletions"] if s["nominee"] else None for s in row["selections"]
    ] == [1299, 1549, 1700, None, 2150]
    assert row["selections"][3]["missing_reason"]
    assert row["completed_evaluations"] == 12


def test_same_depth_ties_use_growth_then_state_id():
    data = fixture([1250, 1251, 1252])
    for index, row in enumerate(data[2]["candidates"]):
        ids = data[3] + [
            f"b{i:04d}" for i in range(2000 + index * 250, 2220 + index * 250)
        ]
        row.update(deleted_gene_ids=ids, state_id=state_id(ids))
        row["evaluations"]["genome_size"]["metrics"]["genes_deleted"] = 1250
    data[2]["candidates"][0]["evaluations"]["fba"]["metrics"]["growth_rate"] = 0.5
    assert select(data)["selections"][0]["nominee"]["state_id"] == min(
        r["state_id"] for r in data[2]["candidates"][1:]
    )


@pytest.mark.parametrize("mutation", ["identity", "nonfinite", "floor"])
def test_bad_provenance_or_metrics_fail_loudly(mutation):
    data = fixture([1250])
    row = data[2]["candidates"][0]
    if mutation == "identity":
        row["state_id"] = "wrong"
    elif mutation == "nonfinite":
        row["evaluations"]["fba"]["metrics"]["growth_rate"] = float("nan")
    else:
        row["evaluations"]["resource_allocation"]["metrics"]["growth_rate_floor_h"] = (
            0.01
        )
    with pytest.raises(ValueError):
        select(data)


def test_shared_genotypes_deduplicate_but_preserve_every_run_link():
    row = select(fixture([1250]))
    other = deepcopy(row)
    other["run_id"] = "other"
    manifest = selection_manifest([row, other], retrospective=True)
    assert len(manifest["unique_genotypes"]) == 1
    assert len(manifest["unique_genotypes"][0]["source_selections"]) == 2
    assert len(manifest["runs"]) == 2
    with pytest.raises(ValueError, match="Duplicate"):
        selection_manifest([row, row], retrospective=True)


def test_budget_curve_has_no_lookahead_or_early_stop_imputation():
    row = select(fixture([1200, 1300]))
    missing = select(fixture([1200]))
    missing["run_id"] = "early-stop"
    result = reachability([row, missing], [1, 2, 3, 101])
    points = {r["candidate_budget"]: r for r in result if r["threshold"] == 1250}
    assert points[1]["reached"] == 0
    assert points[1]["unresolved_early_stops"] == 0
    assert points[2]["reached"] == 1
    assert points[2]["assigned_searches"] == 2
    assert points[2]["unresolved_early_stops"] == 1
    assert points[3]["fully_observed_at_budget"] == 0
    assert points[3]["observed_attainment_fraction"] == 0.5
    assert 101 not in points
