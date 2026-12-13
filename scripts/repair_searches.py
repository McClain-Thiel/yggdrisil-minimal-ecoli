"""Bounded recovery of the three preserved technical stops, with no new cohort."""

from __future__ import annotations

import json
import math
import sqlite3
import sys
from contextlib import closing
from copy import deepcopy
from decimal import ROUND_DOWN, Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from scripts.plan_search_replication import digest, encoded, read_bytes, relative_path

KIND = "agent_crash_repair_v1"
EXPERIMENT = "search-crash-repair-20261116"
SEEDS = (103, 461, 587)
MEMBERS = {
    "graph.sqlite",
    "agents.sqlite",
    "run-report.json",
    "terminal.json",
    "model-usage.json",
    "config.json",
    "protocol.json",
    "jobs.json",
    "inputs/starting-genotype.json",
    "inputs/dossier.json",
}


def make_jobs(
    spec: dict[str, Any], original_jobs: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    if spec["study_kind"] != KIND or spec["experiment_id"] != EXPERIMENT:
        raise ValueError("Unexpected repair experiment identity")
    attempt = spec.get("repair_attempt", 1)
    if type(attempt) is not int or attempt not in (1, 2, 3, 4):
        raise ValueError("Only the four bounded repair attempts are allowed")
    seeds = [parent["seed"] for parent in spec["parents"]]
    expected = (
        [seed for seed in SEEDS if seed in seeds] if attempt >= 3 else list(SEEDS)
    )
    if not seeds or seeds != expected:
        raise ValueError("Repair is limited to the three technical stops")
    result = []
    for parent in spec["parents"]:
        original = next(j for j in original_jobs if j["run_id"] == parent["run_id"])
        if (
            original["method"] != "adaptive_literature"
            or original["seed"] != parent["seed"]
            or original["model_cap_usd"] != 30
            or original["new_candidate_slots"] != 100
        ):
            raise ValueError("Changed original repair condition")
        if (
            parent["status"] != "failed"
            or not 0 < parent["completed_evaluations"] < 100
        ):
            raise ValueError("Only partially evaluated technical failures may resume")
        if (
            attempt == 3
            and parent.get("original_error", {}).get("type") != "RateLimitError"
        ):
            raise ValueError(
                "The final recovery is limited to recorded rate-limit failures"
            )
        if attempt == 4 and (
            parent["seed"] != 461
            or parent.get("original_error", {}).get("type") != "RuntimeError"
            or not parent.get("original_error", {})
            .get("message", "")
            .startswith("ADK RateLimitError:")
        ):
            raise ValueError(
                "The fourth recovery is limited to seed 461's wrapped rate-limit failure"
            )
        prior = Decimal(str(parent["prior_model_spend_usd"]))
        if not prior.is_finite() or not 0 <= prior < 30:
            raise ValueError("Invalid prior model spending")
        settled = Decimal(str(parent.get("settled_model_spend_usd", prior)))
        if not settled.is_finite() or not prior <= settled < 30:
            raise ValueError("Settled provider usage cannot erase prior spending")
        wall = parent["prior_wall_time_s"]
        if (
            type(wall) not in (int, float)
            or not math.isfinite(wall)
            or not 0 <= wall < 21600
        ):
            raise ValueError("No valid original execution allowance remains")
        new_cap = str(
            (Decimal(30) - settled).quantize(Decimal(".01"), rounding=ROUND_DOWN)
        )
        execution = f"{EXPERIMENT}-seed-{parent['seed']}"
        credential_id = execution
        resume_fields: dict[str, Any] = {}
        if attempt >= 2:
            key_prior = Decimal(str(parent["key_accounted_prior_model_spend_usd"]))
            key_used = Decimal(str(parent["key_usage_at_resume_usd"]))
            key_cap = Decimal(str(parent["key_limit_usd"]))
            deadline = parent["original_repair_deadline_unix"]
            if (
                not all(value.is_finite() for value in (key_prior, key_used, key_cap))
                or not 0 <= key_prior < 30
                or not 0 <= key_used < key_cap
                or key_prior + key_used != settled
                or key_cap
                != (Decimal(30) - key_prior).quantize(
                    Decimal(".01"), rounding=ROUND_DOWN
                )
                or type(deadline) not in (int, float)
                or not math.isfinite(deadline)
            ):
                raise ValueError(
                    "Continuation must reuse the same capped key and cumulative spending"
                )
            new_cap = str(key_cap)
            settled = key_prior
            execution += f"-attempt-{attempt}"
            resume_fields = {
                "credential_id": credential_id,
                "key_usage_at_resume_usd": str(key_used),
                "original_repair_deadline_unix": deadline,
                "repair_attempt": attempt,
            }
        result.append(
            {
                **deepcopy(original),
                "execution_id": execution,
                "directory": f"search/{execution}",
                "graph_path": f"search/{execution}/graph.sqlite",
                "new_key_cap_usd": new_cap,
                "accounted_prior_model_spend_usd": str(settled),
                "parent": deepcopy(parent),
                **resume_fields,
            }
        )
    if attempt >= 3:
        result.sort(key=lambda job: (job["original_repair_deadline_unix"], job["seed"]))
    return result


def prepare(
    original_bundle: Path,
    nominations: Path,
    output: Path,
) -> dict[str, Any]:
    if output.exists():
        raise FileExistsError("Refusing to replace a repair bundle")
    protocol_raw = read_bytes(original_bundle / "protocol.json")
    original = json.loads(protocol_raw)
    original_jobs_raw = read_bytes(original_bundle / "jobs.json")
    catalog_raw = read_bytes(nominations)
    catalog = json.loads(catalog_raw)
    if catalog["protocol_sha256"] != digest(protocol_raw):
        raise ValueError("Parent nominations and protocol disagree")
    parents = []
    for seed in SEEDS:
        row = next(
            r
            for r in catalog["runs"]
            if r["method"] == "adaptive_literature" and r["seed"] == seed
        )
        proof = row["verification"]
        if (
            not proof["full_s3_get_verified"]
            or not proof["wandb_download_verified"]
            or proof["wandb_state"] != "COMMITTED"
        ):
            raise ValueError("Parent checkpoint is not durably verified")
        parents.append(
            {
                "run_id": row["run_id"],
                "seed": seed,
                "status": row["status"],
                "completed_evaluations": row["completed_evaluations"],
                "prior_model_spend_usd": str(row["model_spend_usd"]),
                "prior_wall_time_s": row["wall_time_s"],
                "prior_cpu_hours": row["cpu_hours"],
                "report_sha256": row["report_sha256"],
                "checkpoint": proof["checkpoint"],
                "original_error": row["error"],
            }
        )
    spec = deepcopy(original)
    spec.update(
        study_kind=KIND,
        experiment_id=EXPERIMENT,
        status="prepared_pending_cost_approval",
        parents=parents,
        parent_protocol_sha256=digest(protocol_raw),
        authorization={"paid_launch": False, "preparation": True},
        methods=["adaptive_literature"],
        search_seeds=list(SEEDS),
        question="Complete the three technically interrupted historical searches within their original cumulative budgets.",
        replication="Three continuations of existing searches, not three new independent replicates. Preserve the original comparison separately.",
        repair={
            "cumulative_candidate_limit": 100,
            "cumulative_model_cap_usd": 30,
            "cumulative_active_seconds": 21600,
            "fresh_searches": False,
            "historical_model_and_provider_settings_unchanged": True,
            "budget_exhausted_seed_227_remains_stopped": True,
            "independent_new_executions": True,
            "immutable_parent_archives": True,
            "auto_validation": False,
            "interpretation": "Report repaired trajectories separately alongside the original comparison. Equal cumulative caps do not guarantee equal realized evaluations. Newly selected finalists require separate whole-cell validation; old outcomes cannot be reassigned to changed genotypes.",
        },
    )
    spec["search"]["fresh_sessions"] = False
    spec["execution"].update(
        maximum_worker_hours=12,
        auto_validation=False,
        instance_type_proposal="m7i.2xlarge",
        max_parallel_searches=3,
    )
    spec["tracking"]["s3_prefix"] = (
        f"s3://phd-research-storage-1758274488/yggdrisil/experiments/{EXPERIMENT}/"
    )
    jobs = make_jobs(spec, json.loads(original_jobs_raw))
    model_cap = sum(Decimal(j["new_key_cap_usd"]) for j in jobs)
    spec["repair_budget"] = {
        "estimated_model_usd": [50, 65],
        "maximum_new_model_usd": str(model_cap),
        "nonmodel_cap_usd": 13.31,
        "total_cap_usd": 85,
        "instance_type": "m7i.2xlarge",
        "maximum_worker_hours": 12,
        "maximum_compute_usd_at_checked_rate": 4.8384,
        "historical_cost_basis": "228 remaining candidates at approximately $0.25 per candidate from the one completed adaptive run; not a guaranteed price.",
    }
    spec["budget_proposal"] = {
        "currency": "USD",
        "expected_total_range_usd": [55, 70],
        "total_cap_usd": 85,
        "total_model_cap_usd": str(model_cap),
        "infrastructure_reserve_usd": 13.31,
        "scope": "Only the remaining allowance of the three interrupted searches; excludes whole-cell validation.",
    }
    payloads = {
        "protocol.json": encoded(spec),
        "jobs.json": encoded(jobs),
        "parent-protocol.json": protocol_raw,
        "parent-jobs.json": original_jobs_raw,
        "original-nominations.json": catalog_raw,
        "inputs/starting-genotype.json": read_bytes(
            original_bundle / "inputs/starting-genotype.json"
        ),
        "inputs/dossier.json": read_bytes(original_bundle / "inputs/dossier.json"),
        "source-manifest.json": encoded(
            {
                "status": "runtime_source_freeze_required_before_launch",
                "scientific_changes_allowed": [
                    "application/src/yggdrisil_ecoli/research.py",
                    "framework/src/yggdrisil/agents/adk.py",
                ],
            }
        ),
    }
    manifest = {
        "study_kind": KIND,
        "experiment_id": EXPERIMENT,
        "files": {n: digest(b) for n, b in payloads.items()},
        "paid_launch_authorized": False,
    }
    output.mkdir(parents=True)
    for name, raw in {**payloads, "manifest.json": encoded(manifest)}.items():
        p = output / name
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as handle:
            handle.write(raw)
    verify_bundle(output)
    return manifest


def verify_bundle(bundle: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = json.loads(read_bytes(bundle / "manifest.json"))
    required = {
        "protocol.json",
        "jobs.json",
        "parent-protocol.json",
        "parent-jobs.json",
        "original-nominations.json",
        "inputs/starting-genotype.json",
        "inputs/dossier.json",
        "source-manifest.json",
    }
    if set(manifest["files"]) != required:
        raise ValueError("Incomplete repair manifest")
    for name, expected in manifest["files"].items():
        if digest(read_bytes(relative_path(bundle, name))) != expected:
            raise ValueError(f"Changed repair input: {name}")
    spec = json.loads(read_bytes(bundle / "protocol.json"))
    original = json.loads(read_bytes(bundle / "parent-protocol.json"))
    for name in (
        "starting_genotype",
        "inputs",
        "evaluator_ids",
        "required_versions",
        "growth_gates",
        "agent",
        "literature",
    ):
        if spec[name] != original[name]:
            raise ValueError(
                f"Repair changed the original scientific condition: {name}"
            )
    if spec["search"] != {**original["search"], "fresh_sessions": False}:
        raise ValueError("Repair changed search limits or requested fresh sessions")
    if spec["parent_protocol_sha256"] != digest(
        read_bytes(bundle / "parent-protocol.json")
    ):
        raise ValueError("Repair parent protocol mismatch")
    jobs = make_jobs(spec, json.loads(read_bytes(bundle / "parent-jobs.json")))
    if jobs != json.loads(read_bytes(bundle / "jobs.json")):
        raise ValueError("Changed repair schedule or budget")
    return spec, jobs


def validate_approval(
    spec: dict[str, Any], jobs: list[dict[str, Any]], approval: dict[str, Any]
) -> None:
    if any(
        approval.get(k)
        for k in (
            "operational_repair_sha256",
            "transport_recovery_sha256",
            "queue_timing_correction_sha256",
            "logging_recovery_sha256",
        )
    ):
        raise ValueError("Historical recovery approvals cannot authorize this repair")
    model = sum(Decimal(j["new_key_cap_usd"]) for j in jobs)
    if (
        approval.get("total_cap_usd") != 85
        or Decimal(str(approval.get("maximum_new_model_usd", -1))) != model
        or approval.get("whole_cell_validation_authorized") is not False
        or approval.get("model_calls_allowed") is not True
    ):
        raise ValueError("Missing repair-only spending approval")
    start, stop = (
        approval.get("authorized_start_unix"),
        approval.get("stop_deadline_unix"),
    )
    if (
        not all(type(t) in (int, float) and math.isfinite(t) for t in (start, stop))
        or not 0 < stop - start <= 12 * 3600
    ):
        raise ValueError("Repair worker exceeds the approved 12-hour window")


def restore_parent(
    bundle: Path, folder: Path, job: dict[str, Any], s3: Any
) -> dict[str, Any]:
    from scripts.audit_existing_runs import reconcile_graph, verify_archive
    from yggdrisil_ecoli.baseline_storage import sqlite_snapshot

    if sys.platform != "linux":
        raise RuntimeError("Repair graph restoration is restricted to remote Linux")
    if (folder / "graph.sqlite").exists() or (folder / "parent").exists():
        raise FileExistsError(
            "Repair already exists; no automatic retry or budget reset"
        )
    checkpoint = job["parent"]["checkpoint"]
    ref = checkpoint["archive"]
    uri = urlparse(ref["uri"])
    parent_prefix = "/yggdrisil/experiments/search-replication-20261109/"
    if job.get("repair_attempt", 1) >= 2:
        parent_execution = job["credential_id"]
        if job["repair_attempt"] > 2:
            parent_execution += f"-attempt-{job['repair_attempt'] - 1}"
        parent_prefix = (
            f"/yggdrisil/experiments/{EXPERIMENT}/{parent_execution}/archives/"
        )
    if (
        uri.scheme != "s3"
        or uri.netloc != "phd-research-storage-1758274488"
        or not uri.path.startswith(parent_prefix)
    ):
        raise ValueError("Unexpected repair parent location")
    archive = folder / "parent-archive.tar.gz"
    s3.download_file(uri.netloc, uri.path.lstrip("/"), str(archive))
    parent = folder / "parent"
    verify_archive(archive, checkpoint, parent, extract=MEMBERS)
    raw = read_bytes(parent / "run-report.json")
    if digest(raw) != job["parent"]["report_sha256"]:
        raise ValueError("Repair parent report identity changed")
    report = json.loads(raw)
    if (
        report["run_id"] != job["run_id"]
        or len(report["candidates"]) != job["parent"]["completed_evaluations"]
    ):
        raise ValueError("Repair parent candidate accounting changed")
    reconcile_graph(
        parent / "graph.sqlite",
        report,
        json.loads(read_bytes(bundle / "inputs/starting-genotype.json")),
    )
    for name in ("graph.sqlite", "agents.sqlite"):
        sqlite_snapshot(parent / name, folder / name)
    return {
        "checkpoint": checkpoint,
        "candidate_prefix_sha256": digest(encoded(report["candidates"])),
        "inherited_candidates": len(report["candidates"]),
        "original_session_sha256": digest(read_bytes(parent / "agents.sqlite")),
        "scientific_run_id": job["run_id"],
        "execution_id": job["execution_id"],
    }


def verify_preserved(folder: Path, report: dict[str, Any], job: dict[str, Any]) -> None:
    original = json.loads(read_bytes(folder / "parent/run-report.json"))
    if report["candidates"][: len(original["candidates"])] != original["candidates"]:
        raise ValueError("Repair changed inherited genotype or evaluator records")
    with closing(
        sqlite3.connect(
            (folder / "parent/agents.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as before:
        with closing(
            sqlite3.connect(
                (folder / "agents.sqlite").resolve().as_uri() + "?mode=ro", uri=True
            )
        ) as after:
            old = {
                tuple(row[:4]): row[4]
                for row in before.execute(
                    "SELECT app_name, user_id, session_id, id, event_data FROM events"
                )
            }
            new = {
                tuple(row[:4]): row[4]
                for row in after.execute(
                    "SELECT app_name, user_id, session_id, id, event_data FROM events"
                )
            }
    if any(new.get(key) != value for key, value in old.items()):
        raise ValueError("Repair changed or removed an existing ADK event")
    if Decimal(str(report["model_spend_usd"])) > Decimal(job["model_cap_usd"]):
        raise ValueError("Repair exceeded the original cumulative model cap")
