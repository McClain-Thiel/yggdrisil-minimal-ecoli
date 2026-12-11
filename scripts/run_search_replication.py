#!/usr/bin/env python3
"""Run one frozen replication job on its approved Linux worker."""

from __future__ import annotations

import argparse
import asyncio
import fcntl
import hashlib
import json
import math
import os
import resource
import socket
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from scripts.plan_search_replication import digest, read_bytes, verify_bundle


def worker_identity() -> str:
    request = Request(
        "http://169.254.169.254/latest/api/token",
        method="PUT",
        headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
    )
    with urlopen(request, timeout=5) as response:
        token = response.read().decode()
    request = Request(
        "http://169.254.169.254/latest/meta-data/instance-id",
        headers={"X-aws-ec2-metadata-token": token},
    )
    with urlopen(request, timeout=5) as response:
        return response.read().decode()


def validate_phase2_budget(spec: dict[str, Any], approval: dict[str, Any]) -> None:
    """Require a new all-in cap that covers both model ceilings and the worker window."""
    from scripts.plan_phase2 import build_plan

    _, jobs = build_plan(spec, spec["experiment_id"])
    indices = approved_job_indices(spec, jobs, approval)
    cap = approval.get(
        "per_agent_model_cap_usd", spec["budget_proposal"]["model_per_run_cap_usd"]
    )
    if (
        type(cap) not in (int, float)
        or not math.isfinite(cap)
        or not 1.25 < cap <= spec["budget_proposal"]["model_per_run_cap_usd"]
    ):
        raise ValueError("Invalid Phase 2 per-agent model cap")
    model = sum(cap for i in indices if jobs[i]["model_cap_usd"])
    values = [
        approval.get(k)
        for k in ("total_cap_usd", "nonmodel_cap_usd", "all_in_worker_hourly_usd")
    ]
    if not all(type(x) in (int, float) and math.isfinite(x) and x > 0 for x in values):
        raise ValueError("Phase 2 requires finite model and non-model cost approval")
    total, nonmodel, hourly = values
    start, stop = (
        approval.get("authorized_start_unix"),
        approval.get("stop_deadline_unix"),
    )
    if not all(type(x) in (int, float) and math.isfinite(x) for x in (start, stop)):
        raise ValueError("Phase 2 requires absolute worker deadlines")
    if (
        approval.get("maximum_model_spend_usd") != model
        or total < model + nonmodel
        or not 0 < stop - start <= 72 * 3600
        or hourly * (stop - start) / 3600 > nonmodel
    ):
        raise ValueError(
            "Phase 2 approval does not cover the frozen model/worker ceilings"
        )
    if (
        not approval.get("cost_estimate_evidence")
        or approval.get("model_calls_allowed") is not True
    ):
        raise ValueError(
            "Phase 2 requires explicit model authorization and cost evidence"
        )
    if any(
        approval.get(k)
        for k in (
            "operational_repair_sha256",
            "transport_recovery_sha256",
            "queue_timing_correction_sha256",
            "logging_recovery_sha256",
        )
    ):
        raise ValueError(
            "Historical recovery approvals cannot authorize a fresh Phase 2 study"
        )


def approved_job_indices(
    spec: dict[str, Any], jobs: list[dict[str, Any]], approval: dict[str, Any]
) -> list[int]:
    if spec.get("study_kind") != "prospective_depth_withheld_v1":
        return list(range(len(jobs)))
    indices = approval.get("job_indices", list(range(len(jobs))))
    if (
        not isinstance(indices, list)
        or not indices
        or any(type(i) is not int or not 0 <= i < len(jobs) for i in indices)
        or indices != sorted(set(indices))
    ):
        raise ValueError("Phase 2 requires ordered unique approved job indices")
    selected = {jobs[i]["run_id"] for i in indices}
    blocks = {jobs[i]["block"] for i in indices}
    if selected != {j["run_id"] for j in jobs if j["block"] in blocks}:
        raise ValueError("Phase 2 batches must include complete paired seed blocks")
    return indices


def approved_job(
    spec: dict[str, Any],
    jobs: list[dict[str, Any]],
    approval: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    if index not in approved_job_indices(spec, jobs, approval):
        raise ValueError("Job is outside this approved batch")
    job = dict(jobs[index])
    if (
        spec.get("study_kind") == "prospective_depth_withheld_v1"
        and job["model_cap_usd"]
    ):
        job["planned_model_cap_usd"] = job["model_cap_usd"]
        job["model_cap_usd"] = approval.get(
            "per_agent_model_cap_usd", job["model_cap_usd"]
        )
    return job


def validate_launch(
    bundle: Path, repo: Path, approval: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if sys.platform != "linux":
        raise RuntimeError(
            "Scientific execution is restricted to the approved remote Linux worker"
        )
    spec, jobs = verify_bundle(bundle)
    extension = spec.get("study_kind") == "baseline_depth_continuation_v1"
    phase2 = spec.get("study_kind") == "prospective_depth_withheld_v1"
    repair_study = spec.get("study_kind") == "agent_crash_repair_v1"
    bedrock_expansion = spec.get("study_kind") == "agent_bedrock_expansion_v1"
    if bedrock_expansion:
        from scripts.plan_bedrock_expansion import (
            validate_approval as validate_bedrock_expansion,
        )

        validate_bedrock_expansion(spec, jobs, approval)
    if repair_study:
        from scripts.repair_searches import validate_approval as validate_repair

        validate_repair(spec, jobs, approval)
    if phase2:
        validate_phase2_budget(spec, approval)
    if extension:
        from scripts.baseline_depth_extension import validate_approval

        validate_approval(approval)
        if any(
            approval.get(k)
            for k in (
                "operational_repair_sha256",
                "transport_recovery_sha256",
                "queue_timing_correction_sha256",
            )
        ):
            raise ValueError(
                "Historical repair approvals cannot authorize this continuation"
            )
    if (
        approval.get("paid_launch") is not True
        or approval.get("science_dispatch_ready") is not True
        or approval.get("experiment_id") != spec["experiment_id"]
        or (
            not extension
            and not phase2
            and not repair_study
            and not bedrock_expansion
            and approval.get("total_cap_usd") != 550
        )
        or approval.get("protocol_sha256")
        != digest(read_bytes(bundle / "protocol.json"))
        or approval.get("manifest_sha256")
        != digest(read_bytes(bundle / "manifest.json"))
        or approval.get("runtime_manifest_sha256")
        != digest(read_bytes(bundle / "runtime-manifest.json"))
        or not approval.get("user_authorization")
    ):
        raise ValueError("Missing or mismatched study-specific launch approval")
    if worker_identity() != approval.get("instance_id"):
        raise ValueError("This is not the approved dedicated worker")
    launch, science, stop = [
        approval.get(k)
        for k in (
            "authorized_start_unix",
            "science_deadline_unix",
            "stop_deadline_unix",
        )
    ]
    if not all(
        type(v) in (int, float) and math.isfinite(v) for v in (launch, science, stop)
    ):
        raise ValueError("Invalid absolute deadlines")
    if (
        not launch <= time.time() < science < stop
        or stop - launch > (24 if extension else 72) * 3600
        or stop - science < 2 * 3600
    ):
        raise ValueError("Expired or extended study window")
    if approval.get("logging_recovery_sha256"):
        if (
            digest(read_bytes(repo.parent / "logging-recovery.json"))
            != approval["logging_recovery_sha256"]
        ):
            raise ValueError("Logging recovery provenance changed")
    runtime = json.loads(read_bytes(bundle / "runtime-manifest.json"))
    if approval.get("operational_repair_sha256"):
        if (
            digest(read_bytes(repo.parent / "operational-repair.json"))
            != approval["operational_repair_sha256"]
        ):
            raise ValueError("Operational repair provenance changed")
    if approval.get("transport_recovery_sha256"):
        if (
            digest(read_bytes(repo.parent / "transport-recovery.json"))
            != approval["transport_recovery_sha256"]
        ):
            raise ValueError("Transport recovery provenance changed")
    if approval.get("queue_timing_correction_sha256"):
        if (
            digest(read_bytes(repo.parent / "queue-timing-correction.json"))
            != approval["queue_timing_correction_sha256"]
        ):
            raise ValueError("Queue timing provenance changed")
    for name, expected in runtime["files"].items():
        path = (repo.parent / name).resolve()
        if (
            not path.is_relative_to(repo.parent.resolve())
            or digest(read_bytes(path)) != expected
        ):
            raise ValueError(f"Changed deployed runtime: {name}")
    if extension:
        source_manifest = json.loads(read_bytes(bundle / "source-manifest.json"))
        for name, expected in source_manifest["frozen_scientific_sources"].items():
            path = (repo / name).resolve()
            if (
                not path.is_relative_to(repo.resolve())
                or digest(read_bytes(path)) != expected
            ):
                raise ValueError(f"Changed inherited scientific source: {name}")
    if phase2:
        from scripts.run_deletion_baseline import verify_sources

        verify_sources(bundle, repo)
    if (
        not extension
        and not phase2
        and not bedrock_expansion
        and (
            spec["agent"]["provider_route"] != spec["execution"]["provider_route"]
            or spec["agent"]["provider_fallback_allowed"]
        )
    ):
        raise ValueError("Unfrozen or fallback-enabled model route")
    return spec, jobs


def save(path: Path, value: Any) -> None:
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("wb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    tmp.replace(path)


def cpu_seconds() -> float:
    return sum(
        r.ru_utime + r.ru_stime
        for r in (
            resource.getrusage(resource.RUSAGE_SELF),
            resource.getrusage(resource.RUSAGE_CHILDREN),
        )
    )


def remaining_job_window(
    now: float, spent_seconds: float, study_deadline: float
) -> float:
    """Queue time consumes no execution allowance; prior attempts still count."""
    if (
        not all(math.isfinite(x) for x in (now, spent_seconds, study_deadline))
        or spent_seconds < 0
    ):
        raise ValueError("Invalid recorded execution time")
    return min(study_deadline, now + max(0.0, 21600 - spent_seconds))


def transient_transport_error(error: dict[str, Any]) -> bool:
    """Never retry biological, numerical, input, or budget failures."""
    msg = str(error.get("message", "")).lower()
    return (
        error.get("type")
        in {
            "RateLimitError",
            "Timeout",
            "APIConnectionError",
            "ServiceUnavailableError",
            "InternalServerError",
            "ClientError",
        }
        or (
            error.get("type") == "RuntimeError"
            and error.get("message", "").startswith(
                ("ADK TimeoutError:", "ADK RateLimitError:")
            )
        )
        or any(
            marker in msg
            for marker in (
                "throttlingexception",
                "toomanyrequestsexception",
                "serviceunavailableexception",
                "modeltimeoutexception",
                "internalserverexception",
            )
        )
    )


class CheckpointPolicy:
    def __init__(
        self,
        policy: Any,
        archive: Any,
        tracked: Any,
        bundle: Path,
        folder: Path,
        identities: dict[str, str],
        model_cap: int | str,
        checkpoint_interval: int = 10,
        bedrock: bool = False,
    ) -> None:
        self.policy, self.archive, self.tracked = policy, archive, tracked
        self.bundle, self.folder, self.identities, self.model_cap = (
            bundle,
            folder,
            identities,
            model_cap,
        )
        self.checkpoint_interval = checkpoint_interval
        self.bedrock = bedrock
        self.last_count, self.last_time = 0, time.monotonic()
        self.stopped_for_budget = False

    async def _read_spend(self) -> tuple[dict[str, Any], Any]:
        from decimal import Decimal

        if self.bedrock:
            from yggdrisil_ecoli.bedrock import read_bedrock_usage

            usage = read_bedrock_usage(self.folder / "bedrock-usage.jsonl")
            spent = Decimal(usage["usage_usd_exact"])
            if spent > Decimal(str(self.model_cap)):
                raise RuntimeError(
                    f"Bedrock run spend ${spent} exceeded cap ${self.model_cap}"
                )
            return usage, spent
        from scripts.run_literature_ablation import check_key_budget, key_usage

        usage = await asyncio.to_thread(key_usage)
        spent = check_key_budget(usage, Decimal(self.model_cap))
        return usage, spent

    def drain_interrupted_decisions(self) -> Any:
        drain = getattr(self.policy, "drain_interrupted_decisions", None)
        return drain() if drain is not None else []

    async def step(self, graph: Any, status: Any) -> Any:
        from decimal import Decimal

        from yggdrisil import Decision

        from scripts.run_deletion_baseline import curves

        rows = curves(graph, self.identities, 1030)
        progress = {
            "status": "running",
            "step": status.step,
            "attempted_candidates": max(0, len(graph) - 1),
            "completed_candidates": sum(x["evaluation_complete"] for x in rows[1:]),
            "best_additional_deletions": max(
                (x["best_additional_deletions"] for x in rows), default=0
            ),
            "updated_at_unix": time.time(),
        }
        if self.model_cap:
            usage, spent = await self._read_spend()
            save(self.folder / "model-usage.json", usage)
            with (self.folder / "provider-usage.jsonl").open("a") as handle:
                handle.write(
                    json.dumps({"time_unix": time.time(), "usage": usage}) + "\n"
                )
            progress["model_spend_usd"] = float(spent)
            if Decimal(str(self.model_cap)) - spent < Decimal("1.25"):
                self.stopped_for_budget = True
        if not self.model_cap:
            by_scale: dict[str, int] = {}
            by_length: dict[str, int] = {}
            for edge in graph.edges():
                scale = (
                    str(edge.metadata["block_size"])
                    if "block_size" in edge.metadata
                    else edge.metadata["stage"]
                )
                length = str(len(edge.action.genes))
                by_scale[scale] = by_scale.get(scale, 0) + 1
                by_length[length] = by_length.get(length, 0) + 1
            progress.update(block_settings=by_scale, actual_action_lengths=by_length)
        save(self.folder / "progress.json", progress)
        self.tracked.log(progress)
        if (
            len(graph) - self.last_count >= self.checkpoint_interval
            or time.monotonic() - self.last_time >= 120
        ):
            task = asyncio.create_task(
                asyncio.to_thread(self.archive.checkpoint, self.bundle, self.folder)
            )
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                await task
                raise
            self.last_count, self.last_time = len(graph), time.monotonic()
        if self.stopped_for_budget:
            return [
                Decision(role="budget", output={"reason": "model_budget", **progress})
            ]
        if not self.model_cap:
            return await self.policy.step(graph, status)
        return await self._step_with_transport_recovery(graph, status, progress)

    async def _step_with_transport_recovery(
        self, graph: Any, status: Any, progress: dict[str, Any]
    ) -> Any:
        from decimal import Decimal

        from yggdrisil import Decision

        from scripts.run_literature_ablation import check_key_budget, key_usage

        delays = (
            (60, 120, 300, 600, 1200, 1200)
            if os.environ.get("YGGDRISIL_RECOVER_TRANSIENT_STEPS") == "1"
            else ()
        )
        for attempt in range(len(delays) + 1):
            try:
                return await self.policy.step(graph, status)
            except Exception as exc:
                cause = getattr(exc, "cause", exc)
                error = {"type": type(cause).__name__, "message": str(cause)}
                if not transient_transport_error(error) or attempt == len(delays):
                    raise
                event = {
                    "time_unix": time.time(),
                    "event": "transient_step_retry",
                    "error": error,
                    "retry": attempt + 1,
                    "delay_seconds": delays[attempt],
                    "step": status.step,
                    "candidate_count": len(graph) - 1,
                    "same_graph_session_and_request": True,
                }
                with (self.folder / "transport-events.jsonl").open("a") as handle:
                    handle.write(json.dumps(event) + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                print(json.dumps(event), file=sys.stderr, flush=True)
                # The Runner's original wall-time context also bounds these waits.
                # Re-entering with the same graph/status reuses durable ADK output
                # and invocation budgets, including successful sibling responses.
                progress.update(
                    status="waiting_for_service",
                    transport_retry=event,
                    updated_at_unix=time.time(),
                )
                save(self.folder / "progress.json", progress)
                task = asyncio.create_task(
                    asyncio.to_thread(self.archive.checkpoint, self.bundle, self.folder)
                )
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    await task
                    raise
                await asyncio.sleep(delays[attempt])
                if self.model_cap:
                    _, spent = await self._read_spend()
                    if Decimal(str(self.model_cap)) - spent < Decimal("1.25"):
                        self.stopped_for_budget = True
                        return [
                            Decision(role="budget", output={"reason": "model_budget"})
                        ]
                progress.update(status="running", updated_at_unix=time.time())
                save(self.folder / "progress.json", progress)
        raise AssertionError("unreachable")


async def execute(
    bundle: Path,
    repo: Path,
    index: int,
    approval: dict[str, Any],
    spec: dict[str, Any],
    job: dict[str, Any],
    folder: Path,
) -> None:
    # Nothing above this point imports solvers, initializes model clients, or
    # touches a scientific input. The worker/approval/lock checks come first.
    from decimal import Decimal
    from importlib.metadata import distributions, version

    os.environ.pop("WANDB_SERVICE", None)
    import boto3
    import wandb
    from yggdrisil import EvaluatorSuite, RunLimits, Runner, SQLiteStateGraph

    from scripts.collect_search_replication import export_graph_report

    if job["model_cap_usd"]:
        from scripts.run_literature_ablation import (
            check_key_budget,
            key_usage,
            seed_memory,
        )
        from yggdrisil_ecoli.agent_policy import AgentSearchConfig, make_agent_policy
    from yggdrisil_ecoli.baseline_storage import (
        BaselineArchive,
        configured_secrets,
        screen,
    )
    from yggdrisil_ecoli.data.evidence import load_genes
    from yggdrisil_ecoli.policies import BlockDeletionPolicy
    from yggdrisil_ecoli.problem import EcoliProblem
    from yggdrisil_ecoli.scorers.base import active_evaluator_ids
    from yggdrisil_ecoli.scorers.essentiality import EssentialityScorer
    from yggdrisil_ecoli.scorers.fba import FBAScorer
    from yggdrisil_ecoli.scorers.modules import ModuleEvaluator
    from yggdrisil_ecoli.scorers.rba import RBAScorer
    from yggdrisil_ecoli.scorers.size import GenomeSizeScorer
    from yggdrisil_ecoli.state import GenomeState

    extension = spec.get("study_kind") == "baseline_depth_continuation_v1"
    phase2 = spec.get("study_kind") == "prospective_depth_withheld_v1"
    repair_study = spec.get("study_kind") == "agent_crash_repair_v1"
    bedrock_expansion = spec.get("study_kind") == "agent_bedrock_expansion_v1"
    bedrock_mode = bool(job.get("agent_config")) and str(
        job["agent_config"].get("model", "")
    ).startswith("bedrock:")
    key_cap = job.get("new_key_cap_usd", job["model_cap_usd"])
    transport = (
        json.loads(read_bytes(repo.parent / "transport-recovery.json"))
        if approval.get("transport_recovery_sha256")
        else None
    )
    continuation = transport["resumes"].get(job["run_id"]) if transport else None
    recovery = (
        json.loads(read_bytes(repo.parent / "logging-recovery.json"))["jobs"].get(
            job["run_id"]
        )
        if approval.get("logging_recovery_sha256")
        else None
    )
    if recovery:
        from scripts.baseline_depth_logging_recovery import verify_resume

        verify_resume(folder, recovery, job)
    if continuation:
        for name, expected in continuation["database_hashes"].items():
            if digest(read_bytes(folder / name)) != expected:
                raise ValueError("Saved graph/session changed before transport resume")
    elif not recovery and (
        (folder / "launch.json").exists() or (folder / "graph.sqlite").exists()
    ):
        raise RuntimeError(
            "Attempt already exists; no automatic scientific retry or budget reset"
        )
    credentials = repo.parent / "credentials"
    repair = (
        json.loads(read_bytes(repo.parent / "operational-repair.json"))
        if approval.get("operational_repair_sha256")
        else None
    )
    retry = repair["retries"].get(job["run_id"]) if repair else None
    tracking_id = job.get("execution_id", job["run_id"]) + (
        "-logging-resume1"
        if recovery
        else transport.get("tracking_suffix", "-transport-resume1")
        if continuation
        else "-dependency-retry1"
        if retry
        else ""
    )
    if transport:
        os.environ["YGGDRISIL_RATE_LIMIT_RETRIES"] = "6"
        os.environ["YGGDRISIL_TRANSPORT_JOURNAL"] = str(
            folder / "transport-events.jsonl"
        )
        if transport.get("recover_transient_steps"):
            os.environ["YGGDRISIL_RECOVER_TRANSIENT_STEPS"] = "1"
    tracking = json.loads(read_bytes(credentials / "tracking.json"))
    os.environ.update(tracking)
    os.environ.pop("OPENROUTER_API_KEY", None)
    os.environ.pop("EDISON_PLATFORM_API_KEY", None)
    if job["model_cap_usd"]:
        # LiteLLM imports this lazily on its first real completion. Check the
        # same path before creating a search graph or making a paid request.
        from litellm.responses.mcp.chat_completions_handler import acompletion_with_mcp

        assert callable(acompletion_with_mcp)
        if bedrock_mode:
            os.environ["YGGDRISIL_BEDROCK_USAGE_LOG"] = str(
                folder / "bedrock-usage.jsonl"
            )
            os.environ.setdefault("YGGDRISIL_RATE_LIMIT_RETRIES", "6")
            os.environ.setdefault("YGGDRISIL_RECOVER_TRANSIENT_STEPS", "1")
        else:
            credential_id = job.get(
                "credential_id", job.get("execution_id", job["run_id"])
            )
            scoped = json.loads(read_bytes(credentials / (credential_id + ".json")))
            os.environ["OPENROUTER_API_KEY"] = scoped["OPENROUTER_API_KEY"]
            usage = key_usage()
            expected_usage = Decimal(job.get("key_usage_at_resume_usd", "0"))
            if (
                check_key_budget(usage, Decimal(key_cap)) != expected_usage
                and not continuation
            ) or Decimal(str(usage["limit"])) != Decimal(key_cap):
                raise ValueError(
                    "Dedicated key must match its exact frozen cap and prior usage"
                )
    if job["live_literature"]:
        os.environ["YGGDRISIL_LITERATURE_CUTOFF"] = job["publication_cutoff"]
        os.environ["YGGDRISIL_LITERATURE_ARCHIVE"] = str(folder / "literature")
    else:
        os.environ.pop("YGGDRISIL_LITERATURE_CUTOFF", None)
        os.environ.pop("YGGDRISIL_LITERATURE_ARCHIVE", None)
    inputs = {k: repo / v["path"] for k, v in spec["inputs"].items()}
    for name, path in inputs.items():
        if digest(read_bytes(path)) != spec["inputs"][name]["sha256"]:
            raise ValueError("Changed scientific input: " + name)
    versions = {name: version(name) for name in spec["required_versions"]}
    if versions != spec["required_versions"]:
        raise ValueError("Scientific dependency versions changed")
    genes = load_genes(inputs["genes"])
    root = json.loads(read_bytes(bundle / "inputs/starting-genotype.json"))
    initial = GenomeState(frozenset(root["deleted_gene_ids"]))
    modules = ModuleEvaluator.from_json(inputs["modules"], genes)
    scorers = [
        GenomeSizeScorer(genes),
        EssentialityScorer(
            genes=genes, artifact_hash=digest(read_bytes(inputs["genes"]))
        ),
        modules,
        FBAScorer(genes=genes, model_path=inputs["fba_model"]),
        RBAScorer(genes=genes, artifact_dir=inputs["rba_manifest"].parent),
    ]
    identities = active_evaluator_ids(scorers)
    if identities != spec["evaluator_ids"]:
        raise ValueError("Scientific evaluator identity changed")
    dossier = None
    if job["dossier"]:
        dossier = json.loads(read_bytes(bundle / job["dossier"]))
        if (
            hashlib.sha256(dossier["content"].encode()).hexdigest()
            != spec["literature"]["dossier_answer_sha256"]
        ):
            raise ValueError("Immutable pre-search dossier changed")
    timing = (
        json.loads(read_bytes(repo.parent / "queue-timing-correction.json"))["jobs"][
            job["run_id"]
        ]
        if approval.get("queue_timing_correction_sha256")
        else None
    )
    started, cpu_started = time.time(), cpu_seconds()
    if continuation and not timing:
        started = continuation["started_at_unix"]
    if recovery:
        started = recovery["started_at_unix"]
    launch = {
        "started_at_unix": started,
        "deadline_unix": min(
            started
            + 21600
            - (job["parent"]["prior_wall_time_s"] if repair_study else 0),
            approval["science_deadline_unix"],
            retry["original_deadline_unix"] if retry else float("inf"),
            continuation["deadline_unix"] if continuation else float("inf"),
            recovery["deadline_unix"] if recovery else float("inf"),
            job.get("original_repair_deadline_unix", float("inf")),
        ),
        "wandb_id": hashlib.sha256(tracking_id.encode()).hexdigest()[:16],
    }
    if timing:
        launch.update(
            deadline_unix=remaining_job_window(
                started,
                timing["prior_active_wall_time_s"],
                approval["science_deadline_unix"],
            ),
            resumed_at_unix=started,
            prior_active_wall_time_s=timing["prior_active_wall_time_s"],
            timing_basis="Six hours of cumulative execution, including prior failed attempts; queue time excluded",
        )
    metadata = {
        "job": job,
        "evaluators": identities,
        "protocol_sha256": digest(read_bytes(bundle / "protocol.json")),
        "approval_sha256": digest(read_bytes(bundle / "approval.json")),
        "runtime_manifest_sha256": approval["runtime_manifest_sha256"],
        "versions": versions,
        "inputs": spec["inputs"],
        "initial_state_id": root["state_id"],
        "operational_retry": retry,
        "transport_continuation": continuation,
        "logging_recovery": recovery,
        "execution_time_accounting": timing,
        "repair_parent": job.get("parent") if repair_study else None,
        "execution_id": job.get("execution_id", job["run_id"]),
    }
    save(folder / "config.json", metadata)
    save(folder / "launch.json", launch)
    save(
        folder / "environment.json",
        {
            "python": sys.version,
            "packages": sorted(
                (d.metadata["Name"], d.version) for d in distributions()
            ),
            "threads": {
                k: os.environ.get(k)
                for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
            },
        },
    )
    save(
        folder / "process.json",
        {
            "pid": os.getpid(),
            "start_ticks": Path(f"/proc/{os.getpid()}/stat").read_text().split()[21],
            "host": socket.gethostname(),
            "remote_path": str(folder),
        },
    )
    secrets = configured_secrets(repo, credentials)
    screen(folder / "config.json", secrets)
    location = urlparse(spec["tracking"]["s3_prefix"])
    with wandb.init(
        project=spec["tracking"]["project"],
        entity=spec["tracking"]["entity"],
        name=tracking_id,
        id=launch["wandb_id"],
        resume="never",
        dir=str(folder),
        config=metadata,
        tags=[*spec["tracking"]["tags"], job["method"]],
        settings=wandb.Settings(disable_git=True, disable_code=True, save_code=False),
    ) as tracked:
        save(
            folder / "tracking.json", {"wandb_url": tracked.url, "wandb_id": tracked.id}
        )
        archive = BaselineArchive(
            s3=boto3.client("s3", region_name="us-east-1"),
            wandb=wandb,
            tracked=tracked,
            owner=boto3.client("sts").get_caller_identity()["Account"],
            bucket=location.netloc,
            prefix=location.path.lstrip("/"),
            run_id=tracking_id,
            secrets=secrets,
        )
        if extension:
            from scripts.baseline_depth_extension import restore_parent

            parent_proof = (
                json.loads(read_bytes(folder / "parent-checkpoint.json"))
                if recovery
                else restore_parent(folder, job, spec, archive, wandb)
            )
            metadata["parent_checkpoint"] = parent_proof
            save(folder / "config.json", metadata)
        if repair_study:
            from scripts.repair_searches import restore_parent

            proof = restore_parent(bundle, folder, job, archive.s3)
            save(folder / "parent-checkpoint.json", proof)
            metadata["repair_checkpoint"] = proof
            save(folder / "config.json", metadata)
        archive.checkpoint(bundle, folder)
        error, result, wrapped = None, None, None
        try:
            with SQLiteStateGraph(folder / "graph.sqlite") as graph:
                if job["agent_config"]:
                    config = AgentSearchConfig.model_validate(
                        {
                            **job["agent_config"],
                            "session_path": folder / "agents.sqlite",
                            "edison_cache_path": folder / "edison-disabled.sqlite",
                        }
                    )
                    await seed_memory(config.session_path, job["run_id"], dossier)
                    goal = (
                        f"Continue minimizing the fixed common-1030-deletion-root coding-gene projection on MG1655 (NC_000913.3), already lacking {len(initial.deleted_genes)} genes. "
                        "Keep all starting deletions and propose additional deletions. Aerobic M9 glucose at 37 C; positive FBA and feasible RBA at 0.1/h are required. "
                        "Seek useful additional targets; distinguish model-covered from unmodeled functions and do not claim laboratory viability or global novelty. "
                        "Use variable bundles of 1 to 100 genes. Increase bundle size when evaluated bundles succeed, and use smaller bundles to investigate failed combinations."
                    )
                    policy = make_agent_policy(
                        genes=genes,
                        modules=modules,
                        config=config,
                        evaluator_ids=identities,
                        graph=graph.readonly(),
                        run_id=job["run_id"],
                        goal=goal,
                    )
                else:
                    if phase2:
                        from scripts.run_deletion_baseline import make_policy

                        policy = make_policy(
                            {"policy": spec["baseline_policy"]},
                            {**job, "kind": job["baseline_kind"]},
                            genes,
                            identities,
                            initial,
                            modules,
                        )
                    else:
                        policy = BlockDeletionPolicy(
                            gene_ids=list(genes.index),
                            evaluator_ids=identities,
                            initial_state=initial,
                            kind=job["method"],
                            seed=job["seed"],
                            block_sizes=spec["baseline_policy"]["block_sizes"],
                            neighborhood_size=spec["baseline_policy"][
                                "greedy_neighborhood_size"
                            ],
                        )
                wrapped = CheckpointPolicy(
                    policy,
                    archive,
                    tracked,
                    bundle,
                    folder,
                    identities,
                    key_cap,
                    checkpoint_interval=50
                    if extension or (phase2 and not job["agent_config"])
                    else 10,
                    bedrock=bedrock_mode,
                )
                result = await Runner(
                    EcoliProblem(
                        genes, initial_state=initial, max_genes_per_action=100
                    ),
                    wrapped,
                    graph,
                    RunLimits(
                        max_states=job["max_states_including_root"]
                        if phase2
                        else 2001
                        if extension
                        else 101,
                        max_steps=spec["search"]["max_steps"]
                        if phase2
                        else 2000
                        if extension
                        else 750,
                        max_wall_time_s=max(0, launch["deadline_unix"] - time.time()),
                    ),
                    evaluators=EvaluatorSuite(scorers),
                    run_id=job["run_id"],
                    metadata=metadata,
                    resume=bool(recovery)
                    or (not extension and not phase2 and not bedrock_expansion),
                ).run()
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
            save(
                folder / "failure.json",
                {"phase": "search", "time_unix": time.time(), **error},
            )
            print(
                json.dumps({"search_failed": job["run_id"], **error}),
                file=sys.stderr,
                flush=True,
            )
        if job["model_cap_usd"] and bedrock_mode:
            from yggdrisil_ecoli.bedrock import read_bedrock_usage

            usage = read_bedrock_usage(folder / "bedrock-usage.jsonl")
        elif job["model_cap_usd"]:
            usage = key_usage()
            check_key_budget(usage, Decimal(key_cap))
        else:
            usage = {"usage": 0}
        save(folder / "model-usage.json", usage)
        reason = "exception" if error else result.stop_reason
        status = (
            "failed"
            if error
            else "model_budget"
            if wrapped.stopped_for_budget
            else "completed"
            if reason == "max_states"
            else "deadline"
            if reason == "max_wall_time_s"
            else "exhausted"
        )
        terminal = {
            "status": status,
            "stop_reason": reason,
            "error": error,
            "validation_started": False,
            "model_spend_usd": float(usage["usage"]),
            "wall_time_s": time.time()
            - started
            + (timing["prior_active_wall_time_s"] if timing else 0),
            "elapsed_since_first_attempt_s": time.time()
            - (timing["first_attempt_started_at_unix"] or started)
            if timing
            else time.time() - started,
            "cpu_hours": (cpu_seconds() - cpu_started) / 3600
            + (
                timing["prior_cpu_hours"]
                if timing
                else continuation["cpu_hours"]
                if continuation
                else recovery["prior_cpu_hours"]
                if recovery
                else 0
            ),
        }
        if extension:
            terminal.update(
                inherited_candidates=100,
                prior_wall_time_s=job["parent"]["prior_wall_time_s"],
                prior_cpu_hours=job["parent"]["prior_cpu_hours"],
                cumulative_wall_time_s=terminal["wall_time_s"]
                + job["parent"]["prior_wall_time_s"],
                cumulative_cpu_hours=terminal["cpu_hours"]
                + job["parent"]["prior_cpu_hours"],
            )
        if repair_study:
            terminal.update(
                execution_id=job["execution_id"],
                inherited_candidates=job["parent"]["completed_evaluations"],
                new_model_spend_usd=float(
                    Decimal(str(usage["usage"]))
                    - Decimal(job.get("key_usage_at_resume_usd", "0"))
                ),
                cumulative_repair_key_spend_usd=terminal["model_spend_usd"],
                prior_repair_key_spend_usd=job.get("key_usage_at_resume_usd", "0"),
                prior_model_spend_usd=job["parent"]["prior_model_spend_usd"],
                settled_prior_model_spend_usd=job["accounted_prior_model_spend_usd"],
                model_spend_usd=float(
                    Decimal(str(usage["usage"]))
                    + Decimal(job["accounted_prior_model_spend_usd"])
                ),
                repair_wall_time_s=terminal["wall_time_s"],
                wall_time_s=terminal["wall_time_s"]
                + job["parent"]["prior_wall_time_s"],
                repair_cpu_hours=terminal["cpu_hours"],
                cpu_hours=terminal["cpu_hours"] + job["parent"]["prior_cpu_hours"],
            )
        if recovery:
            from scripts.baseline_depth_logging_recovery import verify_preserved_rows

            verify_preserved_rows(folder / "graph.sqlite", recovery["preserved_rows"])
            terminal.update(
                logging_recovery=True,
                preserved_evaluations_unchanged=True,
                cpu_hours_is_upper_bound=recovery["cpu_hours_is_upper_bound"],
                original_execution_deadline_unix=recovery["deadline_unix"],
            )
        save(folder / "terminal.json", terminal)
        report = export_graph_report(bundle, index, folder / "graph.sqlite", terminal)
        if repair_study:
            from scripts.repair_searches import verify_preserved

            verify_preserved(folder, report, job)
        save(folder / "run-report.json", report)
        checkpoint = archive.checkpoint(bundle, folder)
        member = next(x for x in checkpoint["files"] if x["path"] == "run-report.json")
        if member["sha256"] != digest(read_bytes(folder / "run-report.json")):
            raise RuntimeError("Terminal report changed during verified backup")
        receipt = {
            "report_sha256": member["sha256"],
            "protocol_sha256": metadata["protocol_sha256"],
            "full_s3_get_verified": checkpoint["full_get_verified"],
            "wandb_download_verified": checkpoint["wandb_download_verified"],
            "wandb_state": "COMMITTED",
            "source_and_inputs_verified": True,
            "s3_uri": checkpoint["archive"]["uri"],
            "archive_member": "run-report.json",
            "wandb_artifact": checkpoint["wandb_artifact"],
            "checkpoint": checkpoint,
        }
        save(folder / "report-verification.json", receipt)
        save(
            folder / "completion.json",
            {
                "status": "terminal_verified",
                "scientific_status": status,
                "report_sha256": member["sha256"],
                "checkpoint": checkpoint,
            },
        )
        tracked.summary.update(
            {
                "status": status,
                "model_spend_usd": float(usage["usage"]),
                "attempted_candidates": len(report["candidates"]),
            }
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--job-index", type=int, required=True)
    args = parser.parse_args()
    bundle, repo = args.bundle.resolve(), args.repo_root.resolve()
    approval = json.loads(read_bytes(bundle / "approval.json"))
    spec, jobs = validate_launch(bundle, repo, approval)
    if not 0 <= args.job_index < len(jobs):
        raise ValueError("Invalid frozen job index")
    job = approved_job(spec, jobs, approval, args.job_index)
    folder = bundle / job["directory"]
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "run.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        asyncio.run(execute(bundle, repo, args.job_index, approval, spec, job, folder))


if __name__ == "__main__":
    main()
