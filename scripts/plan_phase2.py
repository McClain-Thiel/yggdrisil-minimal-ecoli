#!/usr/bin/env python3
"""Prepare the prospective depth/withheld-annotation study; never dispatch jobs."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from scripts.plan_search_replication import (
    digest,
    encoded,
    gene_set_sha256,
    read_bytes,
    relative_path,
    state_id,
)
from scripts.select_depth_strata import STRATA

AGENTS = ("no_retrieval", "frozen_dossier", "adaptive_literature")
METHODS = (
    *AGENTS,
    *(f"masked_{m}" for m in AGENTS),
    "greedy_block",
    "greedy_block_annotated_safe",
    "minesweeper_blind",
    "minesweeper_m9_nonessential",
)
SEEDS = (103, 227, 349, 461, 587, 701, 809, 911, 1013, 1117)


def build_plan(
    reference: dict[str, Any], experiment_id: str
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not experiment_id.startswith("phase2-") or any(
        c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in experiment_id
    ):
        raise ValueError("Use a new phase2- experiment ID")
    spec = {
        k: deepcopy(reference[k])
        for k in (
            "starting_genotype",
            "inputs",
            "input_restore_index",
            "evaluator_ids",
            "required_versions",
            "growth_gates",
            "agent",
            "validation",
            "literature",
        )
    }
    spec.update(
        schema_version=1,
        experiment_id=experiment_id,
        study_kind="prospective_depth_withheld_v1",
        status="prepared_not_authorized",
        methods=list(METHODS),
        search_seeds=list(SEEDS),
        schedule_seed=20261116,
        execution={"platform": "remote_linux_only"},
        authorization={
            "preparation": True,
            "paid_launch": False,
            "approved_total_usd": None,
        },
        search={
            "agent_candidate_slots": 100,
            "baseline_candidate_slots": 2000,
            "checkpoints": [25, 50, 100, 250, 500, 1000, 2000],
            "fresh_sessions": True,
            "validation_feedback": False,
            "max_steps": 4000,
            "max_wall_time_s": 21600,
        },
        baseline_policy={
            "block_sizes": [100, 50, 25, 10, 5, 1],
            "greedy_neighborhood_size": 8,
            "root_retained_modules": 99,
            "minesweeper": {
                "algorithm_version": "minesweeper-adapted-v1",
                "segment_size": 100,
                "min_split_size": 10,
                "top_m": 3,
                "endgame_block_sizes": [25, 10, 5, 1],
            },
            "interpretation": "Minesweeper adaptation uses the FBA/RBA oracle, not the published whole-cell oracle. Annotated-safe excludes M9-essential/conditional annotations and preserves modules retained by the root. Unknown annotations remain eligible.",
        },
        selection={
            "strata": [
                {"label": label, "lower_inclusive": low, "upper_inclusive": high}
                for label, low, high in STRATA
            ],
            "order": ["deletions_desc", "fba_growth_desc", "state_id_asc"],
            "freeze_all_before_validation": True,
            "replacement_after_validation": False,
            "deduplicate_by": "state_id",
            "keep_missing_search_strata": True,
        },
        masking={
            "scope": "local_annotations_only",
            "live_choe_retrieval_allowed": True,
            "dossier_shared_across_masked_and_unmasked_literature_arms": True,
            "hidden": [
                "classification",
                "coverage",
                "condition_disagreement",
                "evidence_conflict",
                "lb_call_raw",
                "lb_ecipkm",
                "m9_call_raw",
                "m9_ecipkm",
                "essentiality evaluator feedback",
            ],
            "surfaces": [
                "gene inspection and previews",
                "bundle analysis",
                "get_state",
                "explorer prompts",
                "navigator recent states",
                "navigator worker reports",
                "open-set priority and sibling feedback",
            ],
            "retain_ground_truth_in_graph": True,
            "interpretation": "Withhold direct access to the local Choe table. Literature, the unchanged dossier and pretrained knowledge may reveal the same evidence. This is not exclusion of the Choe study or a faithful non-model-organism simulation; the fixed root and models were already chosen with prior evidence.",
        },
        analysis={
            "unit": "Independent search, paired by assigned seed block; simulation seeds are repeated validation of a genotype.",
            "primary": "Within each local-annotation condition, contrast adaptive literature with no retrieval for additional M9-essential deletions among growth-gate-passing candidates, at the 100-candidate budget; report incomplete exposure explicitly.",
            "essentiality": "Count M9 E calls directly (including conditionally essential classification); report inherited root counts separately from added counts, both candidate exposure and frozen selections. Do not count inherited root hits as new mistakes.",
            "depth_reachability": "For every assigned search, record first attainment of each threshold by attempted-candidate budget, with completed-evaluation counts. Early-stop nonattainment is unresolved, never fabricated continuation.",
            "whole_cell": "At each stratum report observed completed divisions, 20-division completion, nondivision-at-cap and model/infrastructure exceptions separately. Report both assigned-search yield and conditional outcome among selected genotypes; keep missing windows visible.",
            "statistics": "Show all searches; account for paired seed blocks, repeated strata and shared genotype outcomes. No treating simulation seeds or genes as independent samples. The two primary adaptive-versus-no-retrieval contrasts form one multiplicity family (Holm). Remaining comparisons descriptive/exploratory; no seed additions based on results.",
            "claim_limits": "No unmeasured survival curves, causal retrieval claim from historical unequal-budget runs, biological death inference from exceptions, or claim of laboratory viability.",
        },
        budget_proposal={
            "currency": "USD",
            "model_per_run_cap_usd": 30,
            "agent_runs": 60,
            "total_model_cap_usd": 1800,
            "compute_storage_transfer_estimate_usd": None,
            "approved_total_usd": None,
            "maximum_search_candidates": 86000,
            "maximum_candidate_lineages": 1500,
            "minimum_control_lineages_per_batch": 6,
            "maximum_candidate_cell_cycles": 30000,
            "note": "Ceilings, not a price estimate. Price and approve search and stratum validation separately; deduplication/missing strata reduce actual validation count.",
        },
        tracking={
            "entity": "mcclain",
            "project": "yggdrisil",
            "s3_prefix": f"s3://phd-research-storage-1758274488/yggdrisil/experiments/{experiment_id}/",
            "tags": [
                "yggdrisil",
                "phase2",
                "ablation",
                "baseline",
                "withheld-local-annotations",
            ],
        },
        launch_requirements=[
            "Approve current model, compute, storage and transfer costs with absolute deadlines; no historical approval is reusable.",
            "Freeze deployed source and dependencies on remote Linux, verify scientific inputs and root-retained-module count, and complete synthetic smoke/backup tests there.",
            "Use run_search_replication with the Phase 2 protocol and a new study-specific approval. Enforce per-job candidate limits, fresh memories, shared invocation budgets, model-key caps, and provider routing.",
            "Hash and verify the identical frozen dossier for every literature arm; allow Choe retrieval as explicitly requested and archive actual retrieved evidence.",
            "Freeze all terminal stratum selections before new whole-cell validation. Cost the actual deduplicated panel and obtain validation approval.",
        ],
    )
    spec["agent"].update(provider_route=None, provider_fallback_allowed=True)
    spec["literature"]["publication_cutoff"] = "2026-11-15"
    spec["literature"]["information_boundary"] = spec["masking"]["interpretation"]
    spec["validation"]["primary_endpoint"] = (
        "Report 20-division completion per stratum and per search, with three seeds, exact-knockout and numerical-policy checks; exceptions remain unresolved."
    )
    jobs = []
    for block, seed in enumerate(SEEDS):
        order = sorted(METHODS, key=lambda m: digest(f"20261116:{block}:{m}".encode()))
        for position, method in enumerate(order):
            base = method.removeprefix("masked_")
            agent = base in AGENTS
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
                    "new_candidate_slots": 100 if agent else 2000,
                    "max_states_including_root": 101 if agent else 2001,
                    "model_cap_usd": 30 if agent else 0,
                    "agent_config": {
                        **deepcopy(spec["agent"]),
                        "seed": seed,
                        "mask_essentiality": method.startswith("masked_"),
                        "mode": "research"
                        if base == "adaptive_literature"
                        else "tool-rich",
                        "require_initial_research": base == "adaptive_literature",
                        "session_path": f"{folder}/agents.sqlite",
                        "edison_cache_path": f"{folder}/edison-disabled.sqlite",
                    }
                    if agent
                    else None,
                    "baseline_kind": method if not agent else None,
                    "dossier": "inputs/dossier.json" if base in AGENTS[1:] else None,
                    "live_literature": base == "adaptive_literature",
                    "publication_cutoff": spec["literature"]["publication_cutoff"]
                    if base == "adaptive_literature"
                    else None,
                    "status": "not_launched",
                }
            )
    return spec, jobs


def prepare(
    reference: Path,
    starting_genotype: Path,
    output: Path,
    experiment_id: str,
    *,
    dossier: Path,
    framework: Path,
) -> dict[str, Any]:
    if output.exists():
        raise FileExistsError("Refusing to overwrite a prepared experiment")
    raw = read_bytes(reference)
    spec, jobs = build_plan(json.loads(raw), experiment_id)
    root = json.loads(read_bytes(starting_genotype))
    if (
        len(root["deleted_gene_ids"]) != spec["starting_genotype"]["deletion_count"]
        or gene_set_sha256(root["deleted_gene_ids"])
        != spec["starting_genotype"]["deletion_set_sha256"]
        or root.get("state_id", state_id(root["deleted_gene_ids"]))
        != state_id(root["deleted_gene_ids"])
    ):
        raise ValueError("Starting genotype does not match the frozen root")
    dossier_raw = read_bytes(dossier)
    if (
        digest(json.loads(dossier_raw)["content"].encode())
        != spec["literature"]["dossier_answer_sha256"]
    ):
        raise ValueError("Dossier differs from the frozen common evidence")
    application = Path(__file__).resolve().parents[1]
    sources = {}
    for label, base, folders in (
        ("application", application, ("src", "scripts")),
        ("framework", framework, ("src",)),
    ):
        for folder in folders:
            for path in sorted((base / folder).rglob("*.py")):
                if path.stem.isidentifier() and "__pycache__" not in path.parts:
                    sources[f"{label}/{path.relative_to(base)}"] = digest(
                        read_bytes(path)
                    )
    if not any(name.startswith("framework/") for name in sources):
        raise ValueError("Framework source directory is missing")
    payloads = {
        "protocol.json": encoded(spec),
        "jobs.json": encoded(jobs),
        "inputs/starting-genotype.json": encoded(root),
        "inputs/dossier.json": dossier_raw,
        "source-manifest.json": encoded(
            {
                "files": sources,
                "runtime_snapshot_status": "must_be_verified_on_remote_linux_before_launch",
            }
        ),
    }
    manifest = {
        "experiment_id": experiment_id,
        "study_kind": spec["study_kind"],
        "status": "prepared_not_authorized",
        "launch_ready": False,
        "search_runs": len(jobs),
        "agent_runs": 60,
        "baseline_runs": 40,
        "reference_protocol_sha256": digest(raw),
        "files": {name: digest(data) for name, data in payloads.items()},
        "launch_blockers": spec["launch_requirements"],
    }
    output.mkdir(parents=True)
    for name, data in {**payloads, "manifest.json": encoded(manifest)}.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(data)
    return manifest


def verify_bundle(bundle: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = json.loads(read_bytes(bundle / "manifest.json"))
    required = {
        "protocol.json",
        "jobs.json",
        "inputs/starting-genotype.json",
        "inputs/dossier.json",
        "source-manifest.json",
    }
    if set(manifest["files"]) != required:
        raise ValueError("Incomplete Phase 2 bundle")
    for name, checksum in manifest["files"].items():
        if digest(read_bytes(relative_path(bundle, name))) != checksum:
            raise ValueError(f"Changed Phase 2 input: {name}")
    spec = json.loads(read_bytes(bundle / "protocol.json"))
    jobs = json.loads(read_bytes(bundle / "jobs.json"))
    expected_spec, expected_jobs = build_plan(spec, spec["experiment_id"])
    if spec != expected_spec or jobs != expected_jobs:
        raise ValueError("Phase 2 protocol or jobs differ from the fixed design")
    if (
        manifest["experiment_id"] != spec["experiment_id"]
        or manifest["study_kind"] != spec["study_kind"]
    ):
        raise ValueError("Phase 2 manifest identity mismatch")
    root = json.loads(read_bytes(bundle / "inputs/starting-genotype.json"))
    ids = root["deleted_gene_ids"]
    if (
        len(ids) != spec["starting_genotype"]["deletion_count"]
        or gene_set_sha256(ids) != spec["starting_genotype"]["deletion_set_sha256"]
        or root["state_id"] != state_id(ids)
    ):
        raise ValueError("Phase 2 root changed")
    dossier = json.loads(read_bytes(bundle / "inputs/dossier.json"))
    if (
        digest(dossier["content"].encode())
        != spec["literature"]["dossier_answer_sha256"]
    ):
        raise ValueError("Phase 2 dossier changed")
    return spec, jobs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--starting-genotype", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dossier", type=Path, required=True)
    parser.add_argument("--framework", type=Path, required=True)
    parser.add_argument("--experiment-id", default="phase2-depth-withheld-20261116")
    args = parser.parse_args()
    result = prepare(
        args.reference,
        args.starting_genotype,
        args.output,
        args.experiment_id,
        dossier=args.dossier,
        framework=args.framework,
    )
    print(
        f"Prepared {result['search_runs']} planned searches; launch remains unauthorized"
    )


if __name__ == "__main__":
    main()
