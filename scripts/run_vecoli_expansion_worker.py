#!/usr/bin/env python3
"""Prepare, calibrate, and run parallel vEcoli validation waves on one seed worker."""

from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SIM_ARCHIVE_BUCKET = "phd-research-storage-1758274488"
SIM_ARCHIVE_KEY = (
    "yggdrisil/archives/20261105/vecoli-kimi-full-diagnostic-20261105-inputs-v0/"
    "9e01ed0650d2de9f9f9f7b80856c71d34d27b013e1f4046aff450e80b8dfdb4b.tar.gz"
)
SIM_ARCHIVE_SHA256 = "9e01ed0650d2de9f9f9f7b80856c71d34d27b013e1f4046aff450e80b8dfdb4b"
NATIVE_COMMIT = "b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc"
SOLVER_PATCH_SHA256 = "3a4a50fdc7b4d16277b7ce8d3cb76e2e2fd69132937a4d57cbb232b01a06592a"
SOLVER_AFTER_SHA256 = "5ad8cd9ca727381032bb852b2b786465424598fbba1c261ac36741377db01686"
GENES_SHA256 = "b2469b1112bb1f8ca5eab4ccc2952df3e67a61d1c683d4ac98ef16ac20f77d1b"
COMMON_ROOT_DEL_SHA256 = (
    "b664b262257e40b80d1b55e6a27d3962f528706580e9eb7e3f81d6dbcdcaec52"
)


def read_json(path: Path) -> Any:
    return json.loads(path.read_bytes())


def restore_native_inputs(root: Path) -> tuple[dict[str, Any], dict[str, Any], Path]:
    import boto3

    from yggdrisil_ecoli.data.io import file_sha256

    inputs = root / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    cache = root / "input-archives"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / f"{SIM_ARCHIVE_SHA256}.tar.gz"
    if not archive.exists():
        boto3.client("s3", region_name="us-east-1").download_file(
            SIM_ARCHIVE_BUCKET, SIM_ARCHIVE_KEY, str(archive)
        )
    if file_sha256(archive) != SIM_ARCHIVE_SHA256:
        raise RuntimeError("Frozen native input archive checksum mismatch")

    sim = inputs / "simData.cPickle"
    if not (inputs / "manifest.json").exists() or not sim.exists():
        with tarfile.open(archive) as tar:
            for name in ("manifest.json", "workflow.json", "inputs/simData.cPickle.gz"):
                member = tar.getmember(name)
                if not member.isfile():
                    raise RuntimeError(f"Expected regular frozen input: {name}")
                with (
                    tar.extractfile(member) as src,
                    (inputs / Path(name).name).open("wb") as dst,
                ):
                    shutil.copyfileobj(src, dst)
        with (
            gzip.open(inputs / "simData.cPickle.gz", "rb") as src,
            sim.open("wb") as dst,
        ):
            shutil.copyfileobj(src, dst)

    base = read_json(inputs / "manifest.json")
    workflow = read_json(inputs / "workflow.json")
    if (
        not workflow["single_daughters"]
        or workflow["n_init_sims"] != 1
        or not workflow["fail_at_max_duration"]
    ):
        raise RuntimeError("Native lineage policy changed")
    if file_sha256(sim) != base["workflow"]["sim_data_sha256"]:
        raise RuntimeError("Native simulation data checksum mismatch")
    return base, workflow, sim


def verify_native_runtime(root: Path) -> tuple[Path, Path]:
    from yggdrisil_ecoli.data.io import file_sha256
    from yggdrisil_ecoli.vecoli import install_vecoli_adapter

    native = root / "native-validated"
    commit = subprocess.check_output(
        ["git", "-C", str(native), "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != NATIVE_COMMIT:
        raise RuntimeError(f"Native commit mismatch: {commit} != {NATIVE_COMMIT}")
    nf_hash = file_sha256(native / "wholecell/utils/_netflow/nf_glpk.py")
    if nf_hash != SOLVER_AFTER_SHA256:
        raise RuntimeError(f"Strict numerical policy mismatch: {nf_hash}")
    adapter = install_vecoli_adapter(native)
    return native, adapter


def prepare_and_run_wave(
    *,
    root: Path,
    experiment_id: str,
    parent_experiment_id: str,
    seed: int,
    wave: str,
    nominations_path: Path | None,
    calibration: bool = False,
    include_controls: bool = True,
    max_parallel_cells: int = 24,
) -> int:
    import pandas as pd

    from yggdrisil_ecoli.data.evidence import load_genes
    from yggdrisil_ecoli.data.io import atomic_json, file_sha256
    from yggdrisil_ecoli.vecoli import map_finalists
    from yggdrisil_ecoli.vecoli_results import (
        _FinalistIdentity,
        _validate_manifest_provenance,
    )

    if sys.platform != "linux":
        raise RuntimeError("vEcoli validation must run on remote Linux")

    base, workflow, sim = restore_native_inputs(root)
    native, adapter = verify_native_runtime(root)
    genes_path = root / "inputs/genes.parquet"
    if file_sha256(genes_path) != GENES_SHA256:
        raise RuntimeError("Gene registry checksum mismatch")
    genes = load_genes(genes_path)

    label = f"calibration-seed-{seed}" if calibration else f"{wave}-seed-{seed}"
    folder = root / "runs" / label
    if (folder / "manifest.json").exists():
        raise RuntimeError(f"Wave directory already exists: {folder}")
    folder.mkdir(parents=True, exist_ok=False)

    finalists: list[dict[str, Any]] = []
    source_records: list[dict[str, Any]] = []
    if calibration:
        finalists = copy.deepcopy(base["finalists"][:1])
        assert finalists[0]["deletion_count"] == 0
    else:
        assert nominations_path is not None
        nom_data = read_json(nominations_path)
        if include_controls:
            controls = copy.deepcopy(base["finalists"][:2])
            for ctrl in controls:
                for k in ("search_data_artifact", "search_result"):
                    v = ctrl.get(k)
                    if isinstance(v, float):
                        ctrl[k] = None
            assert controls[0]["deletion_count"] == 0
            assert controls[1]["deletion_set_sha256"] == COMMON_ROOT_DEL_SHA256
            finalists.extend(controls)
            start_idx = 2
        else:
            # Always keep variant_index 0 as MG1655 baseline slot (skipped via skip_baseline=True)
            # or include MG1655 as variant 0 only when skip_baseline=False.
            # Note: vEcoli workflow always assigns variant indices starting at 1 for variants when skip_baseline=False,
            # or starting at 1 when skip_baseline=True (variant 0 is baseline). To keep manifest indexing
            # 100% consistent with summarize_vecoli_lineages, include MG1655 at index 0 and skip_baseline=False
            # OR include controls cleanly in Wave 1 and include MG1655 as index 0 in Wave 2 (costs 1 extra cell out of 24!).
            mg = copy.deepcopy(base["finalists"][:1])
            for k in ("search_data_artifact", "search_result"):
                if isinstance(mg[0].get(k), float):
                    mg[0][k] = None
            finalists.extend(mg)
            start_idx = 1

        for idx, nom in enumerate(nom_data["nominations"], start=start_idx):
            del_sha = (
                nom.get("deletion_set_sha256")
                or hashlib.sha256(
                    json.dumps(
                        sorted(nom["deleted_gene_ids"]), separators=(",", ":")
                    ).encode()
                ).hexdigest()
            )
            row = {
                "state_id": nom["state_id"],
                "deleted_gene_ids": nom["deleted_gene_ids"],
                "deletion_count": int(nom["genes_deleted"]),
                "deletion_set_sha256": del_sha,
                "fba_growth_rate": nom["fba_growth"],
            }
            frame = pd.DataFrame([row]).set_index("state_id")
            item = map_finalists(frame, genes).reset_index().to_dict("records")[0]
            item.update(
                name=nom["name"],
                variant_index=int(idx),
                deletion_count=int(nom["genes_deleted"]),
                deletion_set_sha256=del_sha,
                source_run_ids=nom["source_run_ids"],
            )
            _FinalistIdentity.model_validate(item)
            finalists.append(item)
            source_records.append(
                {
                    "name": nom["name"],
                    "state_id": nom["state_id"],
                    "source_run_ids": nom["source_run_ids"],
                    "report_sha256s": nom.get("report_sha256s", []),
                    "s3_uris": nom.get("s3_uris", []),
                }
            )

    # Audit exact knockouts using native vEcoli simData before launching workflow
    audit = folder / "knockout-audit"
    audit.mkdir(exist_ok=False)
    shutil.copyfile(root / "audit-knockouts.py", audit / "audit-knockouts.py")
    audit_manifest = copy.deepcopy(base)
    audit_manifest["finalists"] = finalists
    audit_manifest["workflow"]["sim_data_path"] = str(sim)
    atomic_json(audit / "manifest.json", audit_manifest)
    atomic_json(audit / "preflight.json", {"status": "preparing"})
    env = {
        **os.environ,
        "PYTHONPATH": str(native),
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
    }
    for key in ("OPENROUTER_API_KEY", "EDISON_PLATFORM_API_KEY", "WANDB_API_KEY"):
        env.pop(key, None)
    subprocess.run(
        [str(native / ".venv/bin/python"), str(audit / "audit-knockouts.py")],
        cwd=native,
        env=env,
        check=True,
    )
    finalists = read_json(audit / "manifest.json")["finalists"]

    for name in ("runscripts", "ecoli"):
        (folder / name).symlink_to(native / name, target_is_directory=True)

    exp = f"{experiment_id}-{label}"
    run_seed = 101 if calibration else seed
    config = copy.deepcopy(workflow)
    config.update(
        experiment_id=exp.replace("-", "_"),
        generations=2 if calibration else 20,
        lineage_seed=run_seed,
        SIM_CPUS=1,
        SIM_MEM=4,
        sim_data_path=str(sim),
        skip_baseline=False,
    )
    config["emitter_arg"]["out_dir"] = str(folder / "output")
    config["variants"] = (
        {}
        if calibration
        else {
            "yggdrisil_multi_gene_knockout": {
                "gene_ids": {"value": [x["vecoli_gene_ids"] for x in finalists[1:]]}
            }
        }
    )
    atomic_json(folder / "workflow.json", config)

    controller = root / "application/scripts/track_vecoli_experiment.py"
    manifest = copy.deepcopy(base)
    manifest.pop("application", None)
    manifest.pop("source_graphs", None)
    bench_path = nominations_path if nominations_path is not None else genes_path
    manifest.update(
        experiment_id=exp,
        created_at=datetime.now(timezone.utc).isoformat(),
        purpose=(
            f"Bedrock N=5->10 expansion vEcoli validation ({label}) with matched controls "
            "and strict v2 numerical policy."
        ),
        benchmark_inputs={
            "nominations": {
                "path": str(bench_path),
                "sha256": file_sha256(bench_path),
            }
        },
        wave_sources=source_records,
        finalists=finalists,
    )
    manifest["parent_experiment_ids"] = [parent_experiment_id]
    manifest["lineage"].update(seed=run_seed, max_generations=config["generations"])
    manifest["validation"].update(require_generations=config["generations"])
    manifest["controller_source"] = {
        "path": str(controller),
        "sha256": file_sha256(controller),
    }
    manifest["execution"] = {
        "backend": "Nextflow local executor on dedicated m7i.8xlarge EC2 worker",
        "vecoli_python": str(native / ".venv/bin/python"),
        "nextflow_executable": str(root / "bin/nextflow"),
        "workflow_working_directory": str(folder),
        "max_parallel_cells": 1 if calibration else max_parallel_cells,
        "paid_compute": True,
        "application_root": str(root / "application"),
        "credential_directory": str(root / "credentials"),
    }
    manifest["registry"] = {
        "path": str(genes_path),
        "sha256": file_sha256(genes_path),
    }
    manifest["vecoli"].update(
        checkout=str(native),
        adapter_path=str(adapter),
        adapter_sha256=file_sha256(adapter),
        variant_knockout_audit_path=str(audit / "variant-knockout-audit.json"),
        variant_knockout_audit_sha256=file_sha256(
            audit / "variant-knockout-audit.json"
        ),
        solver_patch_sha256=SOLVER_PATCH_SHA256,
        solver_after_sha256=file_sha256(native / "wholecell/utils/_netflow/nf_glpk.py"),
    )
    manifest["workflow"].update(
        config_path=str(folder / "workflow.json"),
        config_sha256=file_sha256(folder / "workflow.json"),
        experiment_id=config["experiment_id"],
        output_root=config["emitter_arg"]["out_dir"],
        sim_data_path=str(sim),
        sim_data_sha256=file_sha256(sim),
    )
    manifest["tracking"].update(
        run_id=hashlib.sha256(exp.encode()).hexdigest()[:12],
        run_name=exp,
        artifact_name=exp + "-data",
        s3_prefix=f"s3://phd-research-storage-1758274488/yggdrisil/experiments/{experiment_id}/{label}",
        tags=[
            experiment_id,
            "bedrock-expansion",
            "lineage20",
            "strict-solver-recovery",
            label,
        ],
    )
    manifest["solver_policy"] = (
        "Strict v2 numerical policy applied uniformly to all genotypes; "
        "unchanged LP/objective/constraints/tolerances; GLP_OPT and finite KKT <= 1e-7."
    )
    _validate_manifest_provenance(manifest)
    atomic_json(folder / "manifest.json", manifest)
    atomic_json(
        folder / "experiments.json",
        {"experiments": [{"id": exp, "status": "prepared", "data_backup": {}}]},
    )

    # Load W&B tracking credentials and launch track_vecoli_experiment.py
    run_env = {
        **os.environ,
        "PYTHONPATH": f"{root / 'application/src'}:{root / 'application'}:{root / 'framework/src'}",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "PYDANTIC_DISABLE_PLUGINS": "__all__",
    }
    tracking_creds = root / "credentials/tracking.json"
    if tracking_creds.exists():
        run_env.update(read_json(tracking_creds))
    run_env.pop("OPENROUTER_API_KEY", None)
    run_env.pop("EDISON_PLATFORM_API_KEY", None)
    run_env.pop("WANDB_SERVICE", None)

    proc = subprocess.run(
        [
            str(root / "env/bin/python"),
            "-u",
            str(controller),
            "--manifest",
            str(folder / "manifest.json"),
            "--catalog",
            str(folder / "experiments.json"),
        ],
        cwd=folder,
        env=run_env,
        check=False,
    )
    return int(proc.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--parent-experiment-id", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--wave", default="wave1")
    parser.add_argument("--nominations", type=Path)
    parser.add_argument("--calibration", action="store_true")
    parser.add_argument("--no-controls", action="store_true")
    parser.add_argument("--max-parallel-cells", type=int, default=24)
    args = parser.parse_args()
    code = prepare_and_run_wave(
        root=args.root.resolve(),
        experiment_id=args.experiment_id,
        parent_experiment_id=args.parent_experiment_id,
        seed=args.seed,
        wave=args.wave,
        nominations_path=args.nominations.resolve() if args.nominations else None,
        calibration=args.calibration,
        include_controls=not args.no_controls,
        max_parallel_cells=args.max_parallel_cells,
    )
    raise SystemExit(code)


if __name__ == "__main__":
    main()
