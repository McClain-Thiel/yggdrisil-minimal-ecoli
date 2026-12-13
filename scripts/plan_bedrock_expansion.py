#!/usr/bin/env python3
"""Prepare and verify the N=5->10 Bedrock agent expansion study; never dispatch jobs."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Any

from scripts.plan_search_replication import (
    digest,
    encoded,
    gene_ids,
    gene_set_sha256,
    read_bytes,
    relative_path,
    state_id,
)

STUDY_KIND = "agent_bedrock_expansion_v1"
AGENT_METHODS = ("no_retrieval", "frozen_dossier", "adaptive_literature")
EXPANSION_SEEDS = (701, 809, 911, 1013, 1117)
DEFAULT_MODEL = "bedrock:global.moonshotai.kimi-k3.1"
DEFAULT_REGION = "us-east-1"
DEFAULT_SERVICE_TIER = "flex"
DEFAULT_PER_RUN_CAP_USD = 30.0
DEFAULT_INFRASTRUCTURE_RESERVE_USD = 50.0


def build_plan(
    reference: dict[str, Any],
    experiment_id: str,
    *,
    model: str = DEFAULT_MODEL,
    aws_region: str = DEFAULT_REGION,
    service_tier: str = DEFAULT_SERVICE_TIER,
    seeds: tuple[int, ...] = EXPANSION_SEEDS,
    per_run_cap_usd: float = DEFAULT_PER_RUN_CAP_USD,
    schedule_seed: int = 20261201,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not experiment_id.startswith("search-expansion-bedrock-") or any(
        c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in experiment_id
    ):
        raise ValueError("Use a new search-expansion-bedrock- experiment ID")
    if not model.startswith("bedrock:"):
        raise ValueError("Bedrock expansion requires a bedrock:<id> model identifier")
    if (
        len(seeds) < 1
        or len(set(seeds)) != len(seeds)
        or any(type(s) is not int or s < 0 for s in seeds)
    ):
        raise ValueError("Expansion requires distinct nonnegative integer seeds")

    agent_cfg = {
        **deepcopy(reference["agent"]),
        "model": model,
        "aws_region": aws_region,
        "bedrock_service_tier": service_tier,
        "send_model_seed": False,
        "temperature": None,
        "provider_route": None,
        "provider_fallback_allowed": False,
        "provider_max_price": None,
    }
    total_model_cap = round(len(AGENT_METHODS) * len(seeds) * per_run_cap_usd, 2)
    spec: dict[str, Any] = {
        k: deepcopy(reference[k])
        for k in (
            "starting_genotype",
            "inputs",
            "input_restore_index",
            "evaluator_ids",
            "required_versions",
            "growth_gates",
            "validation",
            "literature",
            "selection",
            "search",
        )
    }
    spec.update(
        schema_version=1,
        experiment_id=experiment_id,
        study_kind=STUDY_KIND,
        status="prepared_not_authorized",
        parent_study_id=reference["experiment_id"],
        methods=list(AGENT_METHODS),
        search_seeds=list(seeds),
        schedule_seed=schedule_seed,
        agent=agent_cfg,
        execution={
            "platform": "remote_linux_only",
            "shared_compute": "Leave pre-existing shared instances running (shutdown_on_exit=false).",
            "provider": "bedrock",
            "aws_region": aws_region,
            "bedrock_service_tier": service_tier,
            "max_parallel_searches": 4,
            "maximum_worker_hours": 72,
            "shutdown_reserve_hours": 2,
        },
        authorization={
            "preparation": True,
            "paid_launch": False,
            "approved_total_usd": None,
        },
        budget_proposal={
            "currency": "USD",
            "billing_source": "AWS Activate credits (Amazon Bedrock)",
            "model_per_run_cap_usd": per_run_cap_usd,
            "total_model_cap_usd": total_model_cap,
            "infrastructure_reserve_usd": DEFAULT_INFRASTRUCTURE_RESERVE_USD,
            "total_cap_usd": round(
                total_model_cap + DEFAULT_INFRASTRUCTURE_RESERVE_USD, 2
            ),
            "expected_total_range_usd": [200, 450],
        },
        tracking={
            "entity": "mcclain",
            "project": "yggdrisil",
            "s3_prefix": f"s3://phd-research-storage-1758274488/yggdrisil/experiments/{experiment_id}/",
            "tags": [
                experiment_id,
                "bedrock",
                "kimi-k3.1",
                "n5-to-n10-expansion",
                "flex-tier",
            ],
        },
        question=(
            "Expand the three agentic search policies from N=5 to N=10 using five new "
            "independent unseeded Bedrock (Kimi K3.1 Flex) replicates under the frozen "
            "100-candidate budget and common-1030-deletion root."
        ),
    )

    jobs: list[dict[str, Any]] = []
    for block, seed in enumerate(seeds):
        order = sorted(
            AGENT_METHODS,
            key=lambda method: digest(f"{schedule_seed}:{block}:{method}".encode()),
        )
        for position, method in enumerate(order):
            run_id = f"{experiment_id}-{method.replace('_', '-')}-seed-{seed}"
            folder = f"search/{run_id}"
            jobs.append(
                {
                    "run_id": run_id,
                    "method": method,
                    "seed": seed,
                    "block": block,
                    "position_in_block": position,
                    "directory": folder,
                    "graph_path": f"{folder}/graph.sqlite",
                    "starting_deletion_set_sha256": spec["starting_genotype"][
                        "deletion_set_sha256"
                    ],
                    "new_candidate_slots": spec["search"]["new_candidate_slots"],
                    "max_states_including_root": spec["search"]["new_candidate_slots"]
                    + 1,
                    "model_cap_usd": per_run_cap_usd,
                    "agent_config": {
                        **deepcopy(agent_cfg),
                        "seed": seed,
                        "mode": "research"
                        if method == "adaptive_literature"
                        else "tool-rich",
                        "require_initial_research": method == "adaptive_literature",
                        "session_path": f"{folder}/agents.sqlite",
                        "edison_cache_path": f"{folder}/edison-disabled.sqlite",
                    },
                    "dossier": "inputs/dossier.json"
                    if method in ("frozen_dossier", "adaptive_literature")
                    else None,
                    "live_literature": method == "adaptive_literature",
                    "publication_cutoff": spec["literature"]["publication_cutoff"]
                    if method == "adaptive_literature"
                    else None,
                    "status": "not_launched",
                }
            )
    return spec, jobs


def validate_approval(
    spec: dict[str, Any], jobs: list[dict[str, Any]], approval: dict[str, Any]
) -> None:
    if spec.get("study_kind") != STUDY_KIND:
        raise ValueError("Unexpected study_kind for Bedrock expansion approval")
    cap = approval.get(
        "per_agent_model_cap_usd", spec["budget_proposal"]["model_per_run_cap_usd"]
    )
    if (
        type(cap) not in (int, float)
        or not math.isfinite(cap)
        or not 1.25 < cap <= spec["budget_proposal"]["model_per_run_cap_usd"]
    ):
        raise ValueError("Invalid Bedrock expansion per-agent model cap")
    expected_model = round(sum(cap for j in jobs if j["model_cap_usd"]), 2)
    total = approval.get("total_cap_usd")
    if (
        type(total) not in (int, float)
        or not math.isfinite(total)
        or total < expected_model
    ):
        raise ValueError("Total cap does not cover approved per-agent ceilings")
    if (
        approval.get("maximum_model_spend_usd") != expected_model
        or approval.get("model_calls_allowed") is not True
    ):
        raise ValueError("Missing explicit Bedrock model authorization or spend cap")


def verify_bundle(bundle: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = json.loads(read_bytes(bundle / "manifest.json"))
    if manifest.get("study_kind") != STUDY_KIND:
        raise ValueError("Not a Bedrock expansion bundle")
    required = {
        "protocol.json",
        "jobs.json",
        "inputs/starting-genotype.json",
        "inputs/dossier.json",
        "source-manifest.json",
    }
    if set(manifest["files"]) != required:
        raise ValueError("Incomplete Bedrock expansion bundle")
    for name, checksum in manifest["files"].items():
        if digest(read_bytes(relative_path(bundle, name))) != checksum:
            raise ValueError(f"Changed Bedrock expansion file: {name}")
    spec = json.loads(read_bytes(bundle / "protocol.json"))
    jobs = json.loads(read_bytes(bundle / "jobs.json"))
    start = json.loads(read_bytes(bundle / "inputs/starting-genotype.json"))
    if (
        gene_set_sha256(start["deleted_gene_ids"])
        != spec["starting_genotype"]["deletion_set_sha256"]
    ):
        raise ValueError("Changed starting genotype")
    dossier = json.loads(read_bytes(bundle / "inputs/dossier.json"))
    if (
        hashlib.sha256(dossier["content"].encode()).hexdigest()
        != spec["literature"]["dossier_answer_sha256"]
    ):
        raise ValueError("Changed immutable pre-search dossier")
    if manifest["experiment_id"] != spec["experiment_id"]:
        raise ValueError("Manifest experiment_id mismatch")
    if len(jobs) != len(spec["methods"]) * len(spec["search_seeds"]):
        raise ValueError("Unexpected job count in Bedrock expansion bundle")
    return spec, jobs


def prepare(
    *,
    reference_protocol: Path,
    dossier_path: Path,
    starting_genotype_path: Path,
    experiment_id: str,
    repo_root: Path,
    output: Path,
    model: str = DEFAULT_MODEL,
    aws_region: str = DEFAULT_REGION,
    service_tier: str = DEFAULT_SERVICE_TIER,
) -> dict[str, Any]:
    if output.exists():
        raise FileExistsError(f"Refusing to replace existing bundle: {output}")
    reference = json.loads(read_bytes(reference_protocol))
    spec, jobs = build_plan(
        reference,
        experiment_id,
        model=model,
        aws_region=aws_region,
        service_tier=service_tier,
    )
    start_raw = read_bytes(starting_genotype_path)
    start = json.loads(start_raw)
    ids = gene_ids(start["deleted_gene_ids"])
    if gene_set_sha256(ids) != spec["starting_genotype"]["deletion_set_sha256"]:
        raise ValueError("Starting genotype checksum mismatch")
    dossier_raw = read_bytes(dossier_path)
    dossier = json.loads(dossier_raw)
    if (
        hashlib.sha256(dossier["content"].encode()).hexdigest()
        != spec["literature"]["dossier_answer_sha256"]
    ):
        raise ValueError("Dossier answer checksum mismatch")

    tracked_sources = [
        "src/yggdrisil_ecoli/bedrock.py",
        "src/yggdrisil_ecoli/agent_policy.py",
        "src/yggdrisil_ecoli/research.py",
        "src/yggdrisil_ecoli/baseline_storage.py",
        "scripts/plan_bedrock_expansion.py",
        "scripts/plan_search_replication.py",
        "scripts/run_search_replication.py",
        "scripts/supervise_search_replication.py",
        "scripts/collect_search_replication.py",
    ]
    source_manifest = {
        "study_kind": STUDY_KIND,
        "frozen_sources": {
            rel: digest(read_bytes(repo_root / rel)) for rel in tracked_sources
        },
    }
    payloads = {
        "protocol.json": encoded(spec),
        "jobs.json": encoded(jobs),
        "inputs/starting-genotype.json": encoded(
            {
                "name": spec["starting_genotype"]["name"],
                "deleted_gene_ids": ids,
                "deletion_set_sha256": gene_set_sha256(ids),
                "state_id": state_id(ids),
            }
        ),
        "inputs/dossier.json": dossier_raw,
        "source-manifest.json": encoded(source_manifest),
    }
    manifest = {
        "schema_version": 1,
        "experiment_id": experiment_id,
        "study_kind": STUDY_KIND,
        "status": "prepared_not_authorized",
        "search_runs": len(jobs),
        "agent_runs": len(jobs),
        "maximum_new_candidates": len(jobs) * spec["search"]["new_candidate_slots"],
        "files": {name: digest(raw) for name, raw in payloads.items()},
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in {**payloads, "manifest.json": encoded(manifest)}.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(raw)
    verify_bundle(output)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reference-protocol",
        type=Path,
        default=Path("methods/20261109/protocol.json"),
    )
    parser.add_argument(
        "--dossier",
        type=Path,
        default=Path("runs/phase2-depth-withheld-20261116-v2/inputs/dossier.json"),
    )
    parser.add_argument(
        "--starting-genotype",
        type=Path,
        default=Path(
            "runs/phase2-depth-withheld-20261116-v2/inputs/starting-genotype.json"
        ),
    )
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--aws-region", default=DEFAULT_REGION)
    parser.add_argument("--service-tier", default=DEFAULT_SERVICE_TIER)
    args = parser.parse_args()
    manifest = prepare(
        reference_protocol=args.reference_protocol,
        dossier_path=args.dossier,
        starting_genotype_path=args.starting_genotype,
        experiment_id=args.experiment_id,
        repo_root=args.repo_root,
        output=args.output,
        model=args.model,
        aws_region=args.aws_region,
        service_tier=args.service_tier,
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
