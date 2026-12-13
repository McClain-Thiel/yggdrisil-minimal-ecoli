"""Synthetic checks for bounded recovery without resetting scientific exposure."""

import sqlite3
from copy import deepcopy
from decimal import Decimal

import pytest

from scripts.plan_search_replication import encoded
from scripts.repair_searches import (
    EXPERIMENT,
    KIND,
    make_jobs,
    restore_parent,
    validate_approval,
    verify_preserved,
)


def plan():
    jobs, parents = [], []
    for seed, count, spend in [
        (103, 49, "11.36652542"),
        (461, 2, "0.62787514"),
        (587, 21, "6.30147616"),
    ]:
        run = f"original-adaptive-{seed}"
        jobs.append(
            {
                "run_id": run,
                "method": "adaptive_literature",
                "seed": seed,
                "model_cap_usd": 30,
                "new_candidate_slots": 100,
                "agent_config": {"seed": seed},
            }
        )
        parents.append(
            {
                "run_id": run,
                "seed": seed,
                "status": "failed",
                "completed_evaluations": count,
                "prior_model_spend_usd": spend,
                "prior_wall_time_s": 3600,
            }
        )
    return {"study_kind": KIND, "experiment_id": EXPERIMENT, "parents": parents}, jobs


def test_repairs_only_three_technical_stops_without_budget_reset():
    spec, old = plan()
    jobs = make_jobs(spec, old)
    assert [j["new_key_cap_usd"] for j in jobs] == ["18.63", "29.37", "23.69"]
    assert sum(Decimal(j["new_key_cap_usd"]) for j in jobs) == Decimal("71.69")
    for prior, job in zip(old, jobs, strict=True):
        assert job["run_id"] == prior["run_id"]
        assert job["execution_id"] != prior["run_id"]
        assert job["new_candidate_slots"] == 100
        assert (
            Decimal(job["new_key_cap_usd"])
            + Decimal(job["parent"]["prior_model_spend_usd"])
            <= 30
        )
    assert all("parent" not in j for j in old)


@pytest.mark.parametrize(
    "change",
    [
        "budget_exhausted",
        "complete",
        "zero",
        "overspent",
        "nonfinite",
        "time_exhausted",
        "other_seed",
    ],
)
def test_invalid_recovery_fails(change):
    spec, original = plan()
    row = spec["parents"][0]
    if change == "budget_exhausted":
        row["status"] = "model_budget"
    if change == "complete":
        row["completed_evaluations"] = 100
    if change == "zero":
        row["completed_evaluations"] = 0
    if change == "overspent":
        row["prior_model_spend_usd"] = "30.01"
    if change == "nonfinite":
        row["prior_model_spend_usd"] = "NaN"
    if change == "time_exhausted":
        row["prior_wall_time_s"] = 21600
    if change == "other_seed":
        row["seed"] = 227
    with pytest.raises(ValueError):
        make_jobs(spec, original)


def test_repair_approval_is_bounded_and_excludes_validation():
    spec, original = plan()
    jobs = make_jobs(spec, original)
    approval = {
        "total_cap_usd": 85,
        "maximum_new_model_usd": "71.69",
        "whole_cell_validation_authorized": False,
        "model_calls_allowed": True,
        "authorized_start_unix": 10,
        "stop_deadline_unix": 43210,
    }
    validate_approval(spec, jobs, approval)
    for delta in [
        {"total_cap_usd": 200},
        {"maximum_new_model_usd": "90"},
        {"whole_cell_validation_authorized": True},
        {"stop_deadline_unix": 43211},
        {"transport_recovery_sha256": "old"},
    ]:
        with pytest.raises(ValueError):
            validate_approval(spec, jobs, {**approval, **delta})


def test_late_provider_billing_reduces_remaining_allowance():
    spec, original = plan()
    spec["parents"][0]["settled_model_spend_usd"] = "11.44355978"
    job = make_jobs(spec, original)[0]
    assert job["new_key_cap_usd"] == "18.55"
    assert job["accounted_prior_model_spend_usd"] == "11.44355978"
    assert job["parent"]["prior_model_spend_usd"] == "11.36652542"
    spec["parents"][0]["settled_model_spend_usd"] = "1"
    with pytest.raises(ValueError, match="erase prior spending"):
        make_jobs(spec, original)


def test_parent_restore_refuses_mac_before_reading_files(tmp_path, monkeypatch):
    import scripts.repair_searches as repair

    monkeypatch.setattr(repair.sys, "platform", "darwin")
    with pytest.raises(RuntimeError, match="remote Linux"):
        restore_parent(tmp_path, tmp_path, {}, None)


def second_attempt():
    spec, original = plan()
    first = make_jobs(spec, original)
    spec["repair_attempt"] = 2
    for parent, job in zip(spec["parents"], first, strict=True):
        previous = Decimal(parent["prior_model_spend_usd"])
        parent.update(
            prior_model_spend_usd=str(previous + Decimal("1.25")),
            settled_model_spend_usd=str(previous + Decimal("1.25")),
            key_accounted_prior_model_spend_usd=str(previous),
            key_usage_at_resume_usd="1.25",
            key_limit_usd=job["new_key_cap_usd"],
            original_repair_deadline_unix=20000,
        )
    return spec, original, first


def test_second_attempt_preserves_key_caps_and_counts_failed_attempt_cost():
    spec, original, first = second_attempt()
    second = make_jobs(spec, original)
    for old, new in zip(first, second, strict=True):
        assert new["credential_id"] == old["execution_id"]
        assert new["new_key_cap_usd"] == old["new_key_cap_usd"]
        assert new["key_usage_at_resume_usd"] == "1.25"
        assert (
            new["accounted_prior_model_spend_usd"]
            == old["accounted_prior_model_spend_usd"]
        )
        assert new["execution_id"] == old["execution_id"] + "-attempt-2"
        assert new["original_repair_deadline_unix"] == 20000


@pytest.mark.parametrize(
    "field,value",
    [
        ("key_limit_usd", "30"),
        ("key_usage_at_resume_usd", "0"),
        ("key_usage_at_resume_usd", "NaN"),
        ("key_accounted_prior_model_spend_usd", "0"),
        ("original_repair_deadline_unix", float("inf")),
    ],
)
def test_second_attempt_cannot_erase_spending_or_expand_keys(field, value):
    spec, original, _ = second_attempt()
    spec["parents"][0][field] = value
    with pytest.raises(ValueError, match="same capped key"):
        make_jobs(spec, original)


def test_final_attempt_only_resumes_the_selected_rate_limit_failures():
    spec, original, first = second_attempt()
    spec["repair_attempt"] = 3
    spec["parents"] = [spec["parents"][2]]
    spec["parents"][0]["original_error"] = {"type": "RateLimitError"}
    jobs = make_jobs(spec, original)
    assert len(jobs) == 1
    assert jobs[0]["seed"] == 587
    assert jobs[0]["credential_id"] == first[2]["execution_id"]
    assert jobs[0]["execution_id"] == first[2]["execution_id"] + "-attempt-3"
    assert jobs[0]["new_key_cap_usd"] == first[2]["new_key_cap_usd"]
    assert jobs[0]["original_repair_deadline_unix"] == 20000


def test_final_serial_attempt_prioritizes_the_earliest_unchanged_deadline():
    spec, original, _ = second_attempt()
    spec["repair_attempt"] = 3
    deadlines = {103: 18000, 461: 20000, 587: 19000}
    for parent in spec["parents"]:
        parent["original_error"] = {"type": "RateLimitError"}
        parent["original_repair_deadline_unix"] = deadlines[parent["seed"]]
    jobs = make_jobs(spec, original)
    assert [job["seed"] for job in jobs] == [103, 587, 461]
    assert {
        job["seed"]: job["original_repair_deadline_unix"] for job in jobs
    } == deadlines


@pytest.mark.parametrize(
    "change", ["other_error", "duplicate", "empty", "fifth_attempt"]
)
def test_final_attempt_refuses_unrelated_failures_or_unbounded_restarts(change):
    spec, original, _ = second_attempt()
    spec["repair_attempt"] = 3
    for parent in spec["parents"]:
        parent["original_error"] = {"type": "RateLimitError"}
    if change == "other_error":
        spec["parents"][0]["original_error"] = {"type": "ValueError"}
    elif change == "duplicate":
        spec["parents"] = [spec["parents"][0]] * 2
    elif change == "empty":
        spec["parents"] = []
    elif change == "fifth_attempt":
        spec["repair_attempt"] = 5
    with pytest.raises(ValueError):
        make_jobs(spec, original)


def test_wrapped_rate_limit_recovery_is_limited_to_seed461_and_existing_caps():
    spec, original, first = second_attempt()
    spec["repair_attempt"] = 4
    spec["parents"] = [spec["parents"][1]]
    spec["parents"][0]["original_error"] = {
        "type": "RuntimeError",
        "message": "ADK RateLimitError: upstream overloaded",
    }
    job = make_jobs(spec, original)[0]
    assert job["seed"] == 461
    assert job["new_key_cap_usd"] == first[1]["new_key_cap_usd"]
    assert job["key_usage_at_resume_usd"] == "1.25"
    assert job["original_repair_deadline_unix"] == 20000
    assert job["execution_id"].endswith("-attempt-4")
    for error in (
        {"type": "RuntimeError", "message": "ADK request_limit exhausted"},
        {"type": "RateLimitError", "message": "upstream overloaded"},
    ):
        spec["parents"][0]["original_error"] = error
        with pytest.raises(ValueError, match="wrapped rate-limit"):
            make_jobs(spec, original)


@pytest.mark.parametrize(
    "execution",
    [
        f"{EXPERIMENT}-seed-587",
        f"{EXPERIMENT}-seed-103-attempt-2",
    ],
)
def test_final_attempt_refuses_the_wrong_parent_archive(
    tmp_path, monkeypatch, execution
):
    import scripts.repair_searches as repair

    monkeypatch.setattr(repair.sys, "platform", "linux")
    job = {
        "credential_id": f"{EXPERIMENT}-seed-587",
        "repair_attempt": 3,
        "parent": {
            "checkpoint": {
                "archive": {
                    "uri": f"s3://phd-research-storage-1758274488/yggdrisil/experiments/{EXPERIMENT}/{execution}/archives/data.tar.gz"
                }
            }
        },
    }
    with pytest.raises(ValueError, match="parent location"):
        restore_parent(tmp_path, tmp_path, job, None)


def test_old_events_and_candidate_prefix_cannot_be_changed(tmp_path):
    parent = tmp_path / "parent"
    parent.mkdir()
    candidate = {"state_id": "old", "evaluations": {"fba": 1}}
    (parent / "run-report.json").write_bytes(encoded({"candidates": [candidate]}))
    for path in [parent / "agents.sqlite", tmp_path / "agents.sqlite"]:
        with sqlite3.connect(path) as db:
            db.execute(
                "CREATE TABLE events (app_name,user_id,session_id,id,event_data)"
            )
            db.execute(
                "INSERT INTO events VALUES (?,?,?,?,?)",
                ("app", "user", "nav", "id", "original failure evidence"),
            )
    report = {"candidates": [candidate, {"state_id": "new"}], "model_spend_usd": 25}
    job = {"model_cap_usd": 30}
    verify_preserved(tmp_path, report, job)
    changed = deepcopy(report)
    changed["candidates"][0]["evaluations"]["fba"] = 2
    with pytest.raises(ValueError, match="inherited"):
        verify_preserved(tmp_path, changed, job)
    with sqlite3.connect(tmp_path / "agents.sqlite") as db:
        db.execute("UPDATE events SET event_data='rewritten'")
    with pytest.raises(ValueError, match="existing ADK event"):
        verify_preserved(tmp_path, report, job)
