"""The new design is isolated, reproducible, and cannot authorize a launch."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.plan_phase2 import AGENTS, METHODS, build_plan
from scripts.plan_search_replication import (
    digest,
    encoded,
    gene_set_sha256,
    state_id,
    verify_bundle,
)
from scripts.run_search_replication import (
    approved_job,
    approved_job_indices,
    validate_launch,
    validate_phase2_budget,
)
from yggdrisil_ecoli.agent_policy import AgentSearchConfig


def test_phase2_matrix_budgets_isolation_and_masking():
    reference = json.loads(
        (Path(__file__).parents[1] / "benchmarks/search_replication.json").read_bytes()
    )
    spec, jobs = build_plan(reference, "phase2-test")
    assert (spec, jobs) == build_plan(reference, "phase2-test")
    assert len(jobs) == 100 and len({j["run_id"] for j in jobs}) == 100
    agents = [j for j in jobs if j["agent_config"]]
    assert len(agents) == 60
    assert len({j["agent_config"]["session_path"] for j in agents}) == 60
    assert sum(j["new_candidate_slots"] for j in jobs) == 86000
    assert sum(j["model_cap_usd"] for j in jobs) == 1800
    assert spec["authorization"]["paid_launch"] is False
    assert spec["masking"]["live_choe_retrieval_allowed"] is True
    for block in range(10):
        assert {j["method"] for j in jobs if j["block"] == block} == set(METHODS)
    for job in agents:
        config = AgentSearchConfig.model_validate(job["agent_config"])
        base = job["method"].removeprefix("masked_")
        assert base in AGENTS
        assert config.mask_essentiality == job["method"].startswith("masked_")
        assert job["live_literature"] == (base == "adaptive_literature")
        assert job["publication_cutoff"] == (
            "2026-11-15" if job["live_literature"] else None
        )
        assert bool(job["dossier"]) == (base in AGENTS[1:])
        assert config.settings["extra_body"]["provider"]["allow_fallbacks"] is True
    agents[0]["agent_config"]["open_set"]["active_width"] = 1
    assert agents[1]["agent_config"]["open_set"]["active_width"] == 12


@pytest.fixture
def bundle(tmp_path):
    reference = json.loads(
        (Path(__file__).parents[1] / "benchmarks/search_replication.json").read_bytes()
    )
    ids = ["b0001", "b0002"]
    reference["starting_genotype"].update(
        deletion_count=2, deletion_set_sha256=gene_set_sha256(ids)
    )
    reference["literature"]["dossier_answer_sha256"] = digest(
        b"Frozen synthetic evidence"
    )
    spec, jobs = build_plan(reference, "phase2-test")
    payloads = {
        "protocol.json": encoded(spec),
        "jobs.json": encoded(jobs),
        "inputs/starting-genotype.json": encoded(
            {
                "deleted_gene_ids": ids,
                "state_id": state_id(ids),
                "deletion_set_sha256": gene_set_sha256(ids),
            }
        ),
        "inputs/dossier.json": encoded({"content": "Frozen synthetic evidence"}),
        "source-manifest.json": encoded({"files": {}}),
    }
    payloads["manifest.json"] = encoded(
        {
            "study_kind": spec["study_kind"],
            "experiment_id": spec["experiment_id"],
            "files": {n: digest(b) for n, b in payloads.items()},
        }
    )
    for name, raw in payloads.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (tmp_path / "runtime-manifest.json").write_bytes(encoded({"files": {}}))
    return tmp_path


def test_phase2_dispatch_and_tampering(bundle):
    spec, jobs = verify_bundle(bundle)
    assert len(jobs) == 100
    assert spec["study_kind"] == "prospective_depth_withheld_v1"
    jobs[0]["directory"] = "../other-run"
    raw = encoded(jobs)
    (bundle / "jobs.json").write_bytes(raw)
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    manifest["files"]["jobs.json"] = digest(raw)
    (bundle / "manifest.json").write_bytes(encoded(manifest))
    with pytest.raises(ValueError, match="fixed design"):
        verify_bundle(bundle)


def phase2_approval():
    return {
        "experiment_id": "phase2-test",
        "paid_launch": True,
        "science_dispatch_ready": True,
        "model_calls_allowed": True,
        "maximum_model_spend_usd": 1800,
        "nonmodel_cap_usd": 200,
        "total_cap_usd": 2000,
        "all_in_worker_hourly_usd": 2,
        "cost_estimate_evidence": "Synthetic fixture; not a launch authorization",
        "authorized_start_unix": 10,
        "science_deadline_unix": 86400,
        "stop_deadline_unix": 93600,
        "user_authorization": "Synthetic fixture",
        "instance_id": "fixture-worker",
    }


@pytest.mark.parametrize(
    "mutation",
    [
        {"maximum_model_spend_usd": 1799},
        {"total_cap_usd": 1999},
        {"nonmodel_cap_usd": float("nan")},
        {"all_in_worker_hourly_usd": 20},
        {"model_calls_allowed": False},
        {"transport_recovery_sha256": "old"},
        {"stop_deadline_unix": 1000000},
        {"cost_estimate_evidence": ""},
    ],
)
def test_phase2_rejects_insufficient_or_reused_approval(bundle, mutation):
    spec, _ = verify_bundle(bundle)
    approval = phase2_approval()
    validate_phase2_budget(spec, approval)
    with pytest.raises(ValueError):
        validate_phase2_budget(spec, {**approval, **mutation})


def test_phase2_launch_checks_worker_hashes_sources_and_platform(bundle, monkeypatch):
    import scripts.run_deletion_baseline as baseline
    import scripts.run_search_replication as runner

    monkeypatch.setattr(runner.sys, "platform", "darwin")
    with pytest.raises(RuntimeError, match="remote Linux"):
        validate_launch(bundle / "nonexistent", bundle, {})
    monkeypatch.setattr(runner.sys, "platform", "linux")
    monkeypatch.setattr(runner.time, "time", lambda: 100)
    monkeypatch.setattr(runner, "worker_identity", lambda: "fixture-worker")
    verified = []
    monkeypatch.setattr(
        baseline, "verify_sources", lambda b, r: verified.append((b, r))
    )
    approval = phase2_approval()
    for key, name in (
        ("protocol_sha256", "protocol.json"),
        ("manifest_sha256", "manifest.json"),
        ("runtime_manifest_sha256", "runtime-manifest.json"),
    ):
        approval[key] = digest((bundle / name).read_bytes())
    _, jobs = validate_launch(bundle, bundle, approval)
    assert len(jobs) == 100 and verified == [(bundle, bundle)]
    for mutation in (
        {"instance_id": "wrong-worker"},
        {"paid_launch": False},
        {"protocol_sha256": "wrong"},
        {"science_deadline_unix": 50},
    ):
        with pytest.raises(ValueError):
            validate_launch(bundle, bundle, {**deepcopy(approval), **mutation})


def test_staged_budget_cannot_dispatch_later_seed_blocks(bundle):
    spec, jobs = verify_bundle(bundle)
    approval = {
        **phase2_approval(),
        "job_indices": list(range(10)),
        "maximum_model_spend_usd": 180,
        "total_cap_usd": 200,
        "nonmodel_cap_usd": 20,
        "all_in_worker_hourly_usd": 0.5,
    }
    validate_phase2_budget(spec, approval)
    assert approved_job_indices(spec, jobs, approval) == list(range(10))
    assert approved_job(spec, jobs, approval, 0)["run_id"] == jobs[0]["run_id"]
    with pytest.raises(ValueError, match="outside this approved batch"):
        approved_job(spec, jobs, approval, 10)
    for indices in ([0], list(range(9)), [True], [0, 0], [-1], [100], []):
        with pytest.raises(ValueError):
            validate_phase2_budget(spec, {**approval, "job_indices": indices})
    with pytest.raises(ValueError, match="ceilings"):
        validate_phase2_budget(spec, {**approval, "job_indices": list(range(20))})
    lower = {
        **approval,
        "maximum_model_spend_usd": 90,
        "total_cap_usd": 110,
        "per_agent_model_cap_usd": 15,
    }
    validate_phase2_budget(spec, lower)
    i = next(i for i in range(10) if jobs[i]["agent_config"])
    job = approved_job(spec, jobs, lower, i)
    assert job["model_cap_usd"] == 15 and job["planned_model_cap_usd"] == 30
    assert jobs[i]["model_cap_usd"] == 30
