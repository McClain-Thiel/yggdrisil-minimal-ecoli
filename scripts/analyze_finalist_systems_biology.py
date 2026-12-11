#!/usr/bin/env python3
"""Freeze the depth-matched cohort, then analyse it on remote Linux.

Preparation (metadata only; allowed locally)::

    uv run python scripts/analyze_finalist_systems_biology.py freeze \
        --output runs/finalist-systems-biology-20261112/cohort.json

On an approved Linux worker with the original reference inputs restored::

    uv sync --extra fba --extra tracking --extra systems-biology
    uv run python scripts/analyze_finalist_systems_biology.py preflight \
        --cohort runs/finalist-systems-biology-20261112/cohort.json \
        --uniprot-go /data/uniprot-mg1655-go.tsv --biogrid /data/ecoli.tab3.txt

Use the same arguments with `run`, plus --experiment-id and --output-root.
All scientific inputs are copied, hashed and archived; no automatic downloads,
gene repair, new search, or whole-cell simulation is performed. Existing output
directories are never overwritten. See --help for reference-input overrides.

UniProt export fields: accession,organism_id,gene_names,gene_oln,go_p,go_f,go_c;
query: proteome:UP000000625 (UniProt taxonomy 83333). BioGRID input is an unpacked
TAB3 export. Keep release identifiers in filenames; hashes pin the actual bytes.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import platform
import re
import shutil
import socket
import tempfile
import traceback
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pandas as pd

from yggdrisil_ecoli.data.evidence import load_genes
from yggdrisil_ecoli.data.io import atomic_json, file_sha256
from yggdrisil_ecoli.state import GenomeState, genome_state_key
from yggdrisil_ecoli.systems_biology import (
    checked_deletions,
    freeze_cohort,
    go_enrichment,
    pair_metrics,
    pairwise_distances,
    read_biogrid,
    read_uniprot_go,
)

REPO = Path(__file__).resolve().parents[1]
DEFAULT_COMPARISON = REPO / "experiments/comparisons/depth-matched-20261111.json"
DEFAULT_NOMINATIONS = [
    REPO / "runs/vecoli-depth-matched-20261111/reference-nominations.json",
    REPO
    / "runs/vecoli-depth-matched-20261111/primary-bundle--matched-nominations.json",
]
S3_BUCKET = "phd-research-storage-1758274488"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def reference(path: Path) -> dict[str, Any]:
    return {
        "path": str(path.resolve()),
        "bytes": path.stat().st_size,
        "sha256": file_sha256(path),
    }


def freeze(args: argparse.Namespace) -> None:
    if args.output.exists():
        raise FileExistsError(f"Refusing to replace frozen cohort: {args.output}")
    nominations = args.nominations or DEFAULT_NOMINATIONS
    cohort = freeze_cohort(
        read_json(args.comparison),
        [read_json(p) for p in nominations],
        read_json(args.root_genotype),
    )
    cohort["frozen_at"] = now()
    cohort["sources"] = [
        reference(p)
        for p in [args.comparison, *nominations, args.root_genotype, args.protocol]
    ]
    protocol = read_json(args.protocol)
    cohort["reference_inputs"] = {
        k: protocol["inputs"][k] for k in ("genes", "fba_model", "modules")
    }
    cohort["interpretation"] = [
        "25 search finalists; identical genotypes are analysed once and retain their run labels.",
        "Exploratory post hoc analysis; FBA and module metrics reuse search evidence.",
        "Whole-cell model exceptions remain inconclusive, not biological failures.",
        "No repair or essential-gene add-back is applied to frozen genotypes.",
    ]
    atomic_json(args.output, cohort)
    print(
        json.dumps(
            {
                "cohort": str(args.output),
                "sha256": file_sha256(args.output),
                "finalists": cohort["finalist_count"],
                "unique_genotypes": cohort["unique_genotype_count"],
                "methods": cohort["method_counts"],
            },
            indent=2,
        )
    )


def inputs(
    args: argparse.Namespace,
) -> tuple[
    dict[str, Any], pd.DataFrame, dict[str, Any], set[tuple[str, str]], dict[str, Any]
]:
    cohort = read_json(args.cohort)
    if cohort["schema_version"] != 1 or len(cohort["finalists"]) != 25:
        raise ValueError("Expected a frozen schema-1 cohort of 25 finalists")
    paths = {
        name: getattr(args, name)
        for name in ("cohort", "genes", "fba_model", "modules", "uniprot_go", "biogrid")
    }
    refs = {name: reference(path) for name, path in paths.items()}
    for name, ref in cohort["reference_inputs"].items():
        if refs[name]["sha256"] != ref["sha256"]:
            raise ValueError(f"Reference input differs from original search: {name}")
    genes = load_genes(args.genes)
    universe = set(genes.index)
    root = checked_deletions(cohort["root"])
    for state_id, deleted in cohort["genotypes"].items():
        checked_deletions({"state_id": state_id, "deleted_gene_ids": deleted})
        if not set(deleted) <= universe or not root <= set(deleted):
            raise ValueError(f"Genotype outside registry/common root: {state_id}")
    if not root <= universe:
        raise ValueError("Common root contains genes absent from registry")
    if len({r["source_run_id"] for r in cohort["finalists"]}) != 25:
        raise ValueError("Repeated run IDs in cohort")
    for row in cohort["finalists"]:
        if len(cohort["genotypes"][row["state_id"]]) != row["deletions"]:
            raise ValueError("Frozen cohort deletion count changed")
    if set(cohort["genotypes"]) != {r["state_id"] for r in cohort["finalists"]}:
        raise ValueError("Orphaned or missing genotype in cohort")
    terms, go_coverage = read_uniprot_go(args.uniprot_go, genes)
    pairs, biogrid_coverage = read_biogrid(args.biogrid, genes, set(args.biogrid_taxon))
    config = {
        "inputs": refs,
        "go_coverage": go_coverage,
        "biogrid_coverage": biogrid_coverage,
        "registry_genes": len(genes),
        "finalists": len(cohort["finalists"]),
        "unique_genotypes": len(cohort["genotypes"]),
        "min_go_term_size": args.min_go_term_size,
        "go_background": "MG1655 registry genes with at least one supplied GO annotation",
        "incremental_go_background": "Annotated MG1655 genes retained in common1030 root",
        "go_correction": "BH across all eligible BP/MF/CC terms per genotype and deletion scope, including zero-overlap terms",
        "go_ancestor_propagation": False,
        "gene_repair": False,
        "fba_growth_threshold_h_inverse": 1e-9,
        "biogrid_taxon_ids": args.biogrid_taxon,
        "biogrid_mapping": "Exact registry loci, primary symbols, and NCBI gene IDs; ambiguous mappings fail; unmatched records are enumerated",
        "biogrid_interpretation": "Negative Genetic pairs are condition-dependent interaction-risk evidence; taxa other than MG1655 are cross-strain proxies",
        "references": [
            "https://github.com/ucl-cssb/genome-minimizer-2",
            "https://wiki.thebiogrid.org/doku.php/biogrid_tab_version_3.0",
            "https://www.uniprot.org/help/gene_name",
        ],
    }
    return cohort, genes, terms, pairs, config


def write_table(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows for required output: {path.name}")
    # Lists stay machine-readable and do not become Python reprs in CSV.
    pd.DataFrame(
        [
            {
                k: json.dumps(v) if isinstance(v, (list, dict, tuple)) else v
                for k, v in row.items()
            }
            for row in rows
        ]
    ).to_csv(path, index=False)


def analyse_genotype(
    state_id: str,
    deleted: frozenset[str],
    root: frozenset[str],
    genes: pd.DataFrame,
    terms: dict[str, Any],
    pairs: set[tuple[str, str]],
    fba: Any,
    modules: Any,
    wt_growth: float,
    min_term_size: int,
) -> dict[str, Any]:
    import math

    model = fba.model_for(deleted)
    solution = model.optimize()
    if solution.status not in {"optimal", "infeasible"}:
        raise RuntimeError(
            f"FBA did not establish feasibility: {state_id}: {solution.status}"
        )
    growth = float(solution.objective_value) if solution.status == "optimal" else None
    if growth is not None and (not math.isfinite(growth) or growth < -1e-9):
        raise RuntimeError(f"Invalid biomass flux for {state_id}: {growth}")
    if growth is not None and abs(growth) < 1e-9:
        growth = 0.0
    broken = modules.score_deleted(deleted)
    root_broken = set(modules.score_deleted(root))
    coverage = genes.loc[sorted(deleted), "iml1515_gene_id"]
    interactions = pair_metrics(deleted, root & deleted, pairs)
    metrics = {
        "state_id": state_id,
        "genes_deleted": len(deleted),
        "genes_retained": len(genes) - len(deleted),
        "additional_deletions": len(deleted - root),
        "fba_solver_status": solution.status,
        "fba_growth_h_inverse": growth,
        "fba_growth_fraction_wt": growth / wt_growth if growth is not None else None,
        "fba_supports_growth": solution.status == "optimal" and growth > 1e-9,
        "deleted_genes_in_fba": int(coverage.notna().sum()),
        "deleted_genes_outside_fba": int(coverage.isna().sum()),
        "gpr_disabled_reactions": sum(
            bool(r.gene_reaction_rule) and not r.functional for r in model.reactions
        ),
        "wt_complete_kegg_modules": len(modules.wt_complete_module_ids),
        "kegg_modules_retained": len(modules.wt_complete_module_ids) - len(broken),
        "kegg_modules_broken": len(broken),
        "kegg_modules_newly_broken": len(set(broken) - root_broken),
        **{k: v for k, v in interactions.items() if k != "codeleted_pairs"},
    }
    for category in (
        "essential",
        "conditionally_essential",
        "nonessential",
        "ambiguous",
        "unknown",
    ):
        members = set(genes.index[genes.classification == category])
        metrics[f"{category}_deleted"] = len(deleted & members)
        metrics[f"{category}_retained"] = len(members - deleted)
    go_rows = []
    annotated = set().union(*(t["genes"] for t in terms.values()))
    metrics["deleted_genes_go_annotated"] = len(deleted & annotated)
    metrics["deleted_genes_without_go"] = len(deleted - annotated)
    for scope, sample, background in (
        ("total", deleted, set(genes.index)),
        ("additional_to_root", deleted - root, set(genes.index) - root),
    ):
        rows = go_enrichment(sample, terms, background, min_term_size)
        if not rows:
            raise ValueError(
                f"No eligible GO terms in {scope}; check annotations/minimum size"
            )
        go_rows.extend({"state_id": state_id, "scope": scope, **row} for row in rows)
        metrics[f"go_terms_enriched_{scope}"] = sum(r["q_value"] <= 0.05 for r in rows)
    return {
        "metrics": metrics,
        "go_enrichment": go_rows,
        "broken_kegg_modules": list(broken),
        "codeleted_negative_pairs": interactions["codeleted_pairs"],
    }


def record_experiment(ledger_path: Path, record: dict[str, Any]) -> None:
    """Serialize ledger writers without replacing the locked inode."""
    with ledger_path.open("r+") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        ledger = json.load(stream)
        matches = [e for e in ledger["experiments"] if e["id"] == record["id"]]
        if len(matches) > 1:
            raise ValueError(f"Duplicate experiment ID in ledger: {record['id']}")
        if matches:
            previous_output = matches[0].get("output_root")
            if previous_output is not None and previous_output != record["output_root"]:
                raise ValueError("Experiment ID belongs to another output directory")
            matches[0].update(record)
        else:
            ledger["experiments"].append(record)
        ledger["updated_at"] = now()
        stream.seek(0)
        json.dump(ledger, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.truncate()
        stream.flush()
        os.fsync(stream.fileno())


def run(args: argparse.Namespace) -> None:
    if platform.system() != "Linux":
        raise RuntimeError(
            "Scientific analysis runs only on remote Linux; use freeze/preflight locally"
        )
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]+", args.experiment_id):
        raise ValueError(
            "Experiment ID must contain only letters, digits, hyphens or underscores"
        )
    import boto3
    import wandb

    from yggdrisil_ecoli.baseline_storage import BaselineArchive, verify_wandb_files
    from yggdrisil_ecoli.scorers.fba import M9_GLUCOSE_AEROBIC_MEDIUM, FBAScorer
    from yggdrisil_ecoli.scorers.modules import ModuleEvaluator

    cohort, genes, terms, pairs, config = inputs(args)
    output = args.output_root.resolve()
    output.mkdir(parents=True, exist_ok=False)
    config.update(
        experiment_id=args.experiment_id,
        started_at=now(),
        medium=dict(M9_GLUCOSE_AEROBIC_MEDIUM),
    )
    config["package_versions"] = {
        name: version(name)
        for name in ("cobra", "optlang", "swiglpk", "scipy", "pandas", "wandb")
    }
    config["analysis_source_sha256"] = {
        "runner": file_sha256(Path(__file__)),
        "metrics": file_sha256(REPO / "src/yggdrisil_ecoli/systems_biology.py"),
        "fba": file_sha256(REPO / "src/yggdrisil_ecoli/scorers/fba.py"),
        "modules": file_sha256(REPO / "src/yggdrisil_ecoli/scorers/modules.py"),
    }
    record = {
        "id": args.experiment_id,
        "kind": "finalist_systems_biology",
        "status": "running",
        "started_at": now(),
        "output_root": str(output),
        "remote_execution_location": {
            "hostname": socket.gethostname(),
            "platform": platform.platform(),
            "cwd": str(Path.cwd()),
        },
        "inputs": config["inputs"],
        "pending_inputs": {},
        "verification_status": "pending",
        "s3_prefix": f"s3://{S3_BUCKET}/yggdrisil/experiments/{args.experiment_id}/",
    }
    atomic_json(output / "config.json", config)
    atomic_json(output / "experiment-record.json", record)
    record_experiment(args.ledger, record)
    try:
        with wandb.init(
            project=args.wandb_project,
            entity=args.wandb_entity,
            name=args.experiment_id,
            job_type="systems-biology",
            tags=["yggdrisil", "posthoc", "systems-biology", "depth-matched"],
            config=config,
            mode="online",
            settings=wandb.Settings(
                disable_git=True, disable_code=True, save_code=False
            ),
        ) as tracked:
            record["wandb_url"] = tracked.url
            s3 = boto3.client("s3")
            owner = boto3.client("sts").get_caller_identity()["Account"]
            archive = BaselineArchive(
                s3=s3,
                wandb=wandb,
                tracked=tracked,
                owner=owner,
                bucket=S3_BUCKET,
                prefix="yggdrisil/experiments/",
                run_id=args.experiment_id,
                secrets=[],
            )
            receipts = {}
            record["s3_files"] = receipts
            input_dir = output / "inputs"
            input_dir.mkdir()
            for name, ref in config["inputs"].items():
                target = input_dir / (name + Path(ref["path"]).suffix)
                shutil.copyfile(ref["path"], target)
                if file_sha256(target) != ref["sha256"]:
                    raise RuntimeError(f"Input changed during snapshot: {name}")
                receipts[str(target.relative_to(output))] = archive.upload(
                    target, "inputs"
                )
                atomic_json(output / "s3-receipts.json", receipts)
            fba = FBAScorer(model_path=input_dir / "fba_model.json", genes=genes)
            modules = ModuleEvaluator.from_json(input_dir / "modules.json", genes)
            wt = fba.model.optimize()
            import math

            if (
                wt.status != "optimal"
                or not math.isfinite(wt.objective_value)
                or wt.objective_value <= 1e-9
            ):
                raise RuntimeError(
                    "Wild-type control did not produce finite positive biomass flux"
                )
            root = checked_deletions(cohort["root"])
            genotypes = {
                key: frozenset(value) for key, value in cohort["genotypes"].items()
            }
            controls = {
                genome_state_key(GenomeState(frozenset())): frozenset(),
                cohort["root"]["state_id"]: root,
            }
            results, go_rows = {}, []
            result_dir = output / "genotypes"
            result_dir.mkdir()
            for state_id, deleted in sorted({**controls, **genotypes}.items()):
                result = analyse_genotype(
                    state_id,
                    deleted,
                    root,
                    genes,
                    terms,
                    pairs,
                    fba,
                    modules,
                    float(wt.objective_value),
                    args.min_go_term_size,
                )
                results[state_id] = result["metrics"]
                go_rows.extend(result["go_enrichment"])
                target = result_dir / f"{state_id}.json"
                atomic_json(target, result)
                receipts[str(target.relative_to(output))] = archive.upload(
                    target, "genotypes"
                )
                tracked.log(
                    {
                        f"genotype/{k}": v
                        for k, v in result["metrics"].items()
                        if isinstance(v, (float, int))
                    }
                )
                atomic_json(output / "s3-receipts.json", receipts)
                print(
                    f"Analysed {len(results)}/{len(controls | genotypes)}: {state_id}",
                    flush=True,
                )
            rows, lineages = [], []
            for finalist in cohort["finalists"]:
                metadata = {
                    k: finalist[k]
                    for k in (
                        "source_run_id",
                        "method",
                        "search_seed",
                        "study",
                        "all_three_reached20",
                    )
                }
                rows.append({**metadata, **results[finalist["state_id"]]})
                lineages.extend(
                    {**metadata, "state_id": finalist["state_id"], **outcome}
                    for outcome in finalist["outcomes"]
                )
            write_table(output / "finalist-metrics.csv", rows)
            write_table(output / "unique-genotype-metrics.csv", list(results.values()))
            write_table(output / "go-enrichment.csv", go_rows)
            write_table(
                output / "pairwise-distances.csv",
                pairwise_distances(genotypes, set(genes.index), root),
            )
            write_table(output / "whole-cell-outcomes.csv", lineages)
            atomic_json(
                output / "control-identities.json",
                {
                    "wild_type": genome_state_key(GenomeState(frozenset())),
                    "common_root": cohort["root"]["state_id"],
                },
            )
            tracked.log({"finalist_metrics": wandb.Table(dataframe=pd.DataFrame(rows))})
            # Only explicit data outputs and frozen scientific inputs enter the artifact.
            data_files = sorted(
                [
                    *input_dir.iterdir(),
                    *result_dir.iterdir(),
                    *output.glob("*.csv"),
                    output / "config.json",
                    output / "control-identities.json",
                ]
            )
            artifact = wandb.Artifact(args.experiment_id + "-metrics", type="analysis")
            expected = {}
            for path in data_files:
                name = str(path.relative_to(output))
                if name not in receipts:
                    receipts[name] = archive.upload(path, "results")
                artifact.add_file(str(path), name=name)
                expected[name] = reference(path)
            committed = tracked.log_artifact(artifact)
            committed.wait()
            with tempfile.TemporaryDirectory(
                prefix="verify-systems-biology-"
            ) as scratch:
                verify_wandb_files(committed, expected, Path(scratch))
            record.update(
                status="completed",
                finished_at=now(),
                verification_status="s3_full_get_and_wandb_download_verified",
                s3_files=receipts,
                wandb_artifact=committed.qualified_name,
            )
            atomic_json(output / "experiment-record.json", record)
            record["record_s3"] = archive.upload(
                output / "experiment-record.json", "metadata"
            )
            tracked.summary.update(
                {
                    "finalists": len(rows),
                    "unique_finalist_genotypes": len(genotypes),
                    "controls": len(controls),
                    "verification_status": record["verification_status"],
                }
            )
        atomic_json(output / "s3-receipts.json", receipts)
        atomic_json(output / "experiment-record.json", record)
        record_experiment(args.ledger, record)
    except Exception:
        record.update(status="failed", failed_at=now(), error=traceback.format_exc())
        atomic_json(output / "experiment-record.json", record)
        record_experiment(args.ledger, record)
        raise


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = result.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser(
        "freeze", help="Freeze exact finalist gene sets; no scientific execution"
    )
    prepare.add_argument("--comparison", type=Path, default=DEFAULT_COMPARISON)
    prepare.add_argument("--nominations", type=Path, action="append")
    prepare.add_argument(
        "--root-genotype",
        type=Path,
        default=REPO / "runs/search-replication-20261109/inputs/starting-genotype.json",
    )
    prepare.add_argument(
        "--protocol",
        type=Path,
        default=REPO / "runs/search-replication-20261109/protocol.json",
    )
    prepare.add_argument("--output", type=Path, required=True)
    for command in ("preflight", "run"):
        item = sub.add_parser(
            command,
            help="Validate input snapshots"
            if command == "preflight"
            else "Run on approved remote Linux compute",
        )
        item.add_argument("--cohort", type=Path, required=True)
        item.add_argument(
            "--genes", type=Path, default=REPO / "data/processed/genes.parquet"
        )
        item.add_argument(
            "--fba-model", type=Path, default=REPO / "data/external/iML1515.json"
        )
        item.add_argument(
            "--modules", type=Path, default=REPO / "data/processed/kegg_modules.json"
        )
        item.add_argument("--uniprot-go", type=Path, required=True)
        item.add_argument("--biogrid", type=Path, required=True)
        item.add_argument(
            "--biogrid-taxon",
            nargs="+",
            default=["511145", "83333", "562"],
            help="Included evidence taxa: MG1655, K-12, E. coli species records",
        )
        item.add_argument("--min-go-term-size", type=int, default=5)
        if command == "run":
            item.add_argument("--experiment-id", required=True)
            item.add_argument("--output-root", type=Path, required=True)
            item.add_argument("--ledger", type=Path, default=REPO / "experiments.json")
            item.add_argument("--wandb-project", default="yggdrisil")
            item.add_argument("--wandb-entity", default="mcclain")
    return result


def main() -> None:
    args = parser().parse_args()
    if getattr(args, "min_go_term_size", 1) < 1:
        raise ValueError("--min-go-term-size must be positive")
    if args.command == "freeze":
        freeze(args)
    elif args.command == "preflight":
        print(json.dumps(inputs(args)[-1], indent=2))
    else:
        run(args)


if __name__ == "__main__":
    main()
