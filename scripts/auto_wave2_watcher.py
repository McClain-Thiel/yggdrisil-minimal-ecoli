#!/usr/bin/env python3
"""Autonomous EC2 watcher: polls private S3 for finalized Bedrock expansion nominations,
freezes deterministic Wave 2 nominations, launches Wave 2 in parallel on this worker,
and halts the EC2 instance (stopping compute billing while preserving EBS) once BOTH
Wave 1 and Wave 2 are completed and S3+W&B verified.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import boto3

BUCKET = "phd-research-storage-1758274488"
NOMINATIONS_PREFIX = (
    "yggdrisil/experiments/search-expansion-bedrock-20261201-v4/"
    "search-expansion-bedrock-20261201-v4-study/nominations/"
)
VECOLI_S3_PREFIX = "yggdrisil/experiments/vecoli-bedrock-expansion-20261201"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(msg: str) -> None:
    print(f"[{utc_now()}] {msg}", flush=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_s3_uri(uri: str) -> tuple[str, str]:
    parsed = urlparse(uri)
    if parsed.scheme != "s3" or not parsed.netloc or not parsed.path:
        raise ValueError(f"Invalid S3 URI: {uri}")
    return parsed.netloc, parsed.path.lstrip("/")


def fetch_verified_nominations(s3: Any) -> tuple[dict[str, Any], dict[str, Any]] | None:
    resp = s3.list_objects_v2(Bucket=BUCKET, Prefix=NOMINATIONS_PREFIX)
    json_keys = sorted(
        obj["Key"] for obj in resp.get("Contents", []) if obj["Key"].endswith(".json")
    )
    for key in reversed(json_keys):
        raw_receipt = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()
        receipt = json.loads(raw_receipt)
        if receipt.get("category") != "nominations":
            continue
        archive_ref = receipt.get("archive") or {}
        arch_uri = archive_ref.get("uri")
        arch_sha = archive_ref.get("sha256")
        if not arch_uri or not arch_sha:
            continue
        arch_bucket, arch_key = parse_s3_uri(arch_uri)
        arch_bytes = s3.get_object(Bucket=arch_bucket, Key=arch_key)["Body"].read()
        if sha256_bytes(arch_bytes) != arch_sha:
            raise RuntimeError(f"Nominations archive SHA-256 mismatch for {arch_uri}")
        expected_nom_sha = next(
            (
                f["sha256"]
                for f in receipt.get("files", [])
                if f.get("path") == "nominations.json"
            ),
            None,
        )
        with tarfile.open(fileobj=io.BytesIO(arch_bytes), mode="r:gz") as tar:
            member = next(
                (
                    m
                    for m in tar.getmembers()
                    if m.isfile() and m.name.endswith("nominations.json")
                ),
                None,
            )
            if member is None:
                raise RuntimeError("nominations.json not found inside archive")
            nom_bytes = tar.extractfile(member).read()
        if expected_nom_sha and sha256_bytes(nom_bytes) != expected_nom_sha:
            raise RuntimeError("Extracted nominations.json SHA-256 mismatch")
        nom_data = json.loads(nom_bytes)
        if (
            not nom_data.get("finalist_selection_frozen")
            or len(nom_data.get("runs", [])) < 15
        ):
            log(
                f"Nominations found but not 15 frozen runs yet "
                f"(runs={len(nom_data.get('runs', []))}, frozen={nom_data.get('finalist_selection_frozen')})"
            )
            return None
        return nom_data, {
            "receipt_uri": f"s3://{BUCKET}/{key}",
            "receipt_sha256": sha256_bytes(raw_receipt),
            "archive_uri": arch_uri,
            "archive_sha256": arch_sha,
            "nominations_json_sha256": sha256_bytes(nom_bytes),
        }
    return None


def build_wave2_nominations(
    all_nom: dict[str, Any],
    wave1_path: Path,
    source_meta: dict[str, Any],
) -> dict[str, Any]:
    wave1 = json.loads(wave1_path.read_text())
    wave1_state_ids = {n["state_id"] for n in wave1["nominations"]}
    method_by_run = {r["run_id"]: r["method"] for r in all_nom.get("runs", [])}

    remaining = sorted(
        [
            n
            for n in all_nom.get("nominations", [])
            if n["state_id"] not in wave1_state_ids
        ],
        key=lambda n: n["state_id"],
    )
    wave2_list: list[dict[str, Any]] = []
    for i, item in enumerate(remaining, start=1):
        source_runs = sorted(item.get("source_run_ids", []))
        methods = sorted({method_by_run[r] for r in source_runs if r in method_by_run})
        deleted_ids = sorted(item["deleted_gene_ids"])
        del_sha = item.get("deletion_set_sha256") or sha256_bytes(
            json.dumps(deleted_ids, separators=(",", ":")).encode()
        )
        wave2_list.append(
            {
                "name": f"w2-finalist-{i:02d}",
                "state_id": item["state_id"],
                "deleted_gene_ids": deleted_ids,
                "deletion_set_sha256": del_sha,
                "genes_deleted": int(item["genes_deleted"]),
                "additional_deletions": int(item["additional_deletions"]),
                "fba_growth": float(item["fba_growth"]),
                "source_run_ids": source_runs,
                "methods": methods,
            }
        )
    return {
        "experiment_id": "vecoli-bedrock-expansion-20261201",
        "parent_experiment_id": all_nom.get(
            "experiment_id", "search-expansion-bedrock-20261201-v4"
        ),
        "wave": "wave2",
        "source_nominations": source_meta,
        "wave1_excluded_state_ids": sorted(wave1_state_ids),
        "total_parent_runs": len(all_nom.get("runs", [])),
        "total_parent_unique_finalists": len(all_nom.get("nominations", [])),
        "wave2_unique_finalists": len(wave2_list),
        "nominations": wave2_list,
    }


def check_wave_verified(s3: Any, wave_dir: Path) -> tuple[bool, dict[str, Any]]:
    cat_path = wave_dir / "experiments.json"
    if not cat_path.exists():
        return False, {"reason": "no_experiments_json"}
    exp = json.loads(cat_path.read_text())["experiments"][0]
    status = exp.get("status")
    err = exp.get("error")
    backup = exp.get("data_backup") or {}
    if status != "completed" or err is not None:
        return False, {"status": status, "error": err}
    if (
        backup.get("status") != "verified"
        or backup.get("all_changed_wandb_files_download_verified") is not True
    ):
        return False, {"status": status, "backup_status": backup.get("status")}
    s3_ckpt = backup.get("s3_checkpoint") or {}
    uri, expected_sha = s3_ckpt.get("uri"), s3_ckpt.get("sha256")
    if not uri or not expected_sha:
        return False, {"reason": "missing_s3_checkpoint"}
    bkt, key = parse_s3_uri(uri)
    raw = s3.get_object(Bucket=bkt, Key=key)["Body"].read()
    if sha256_bytes(raw) != expected_sha:
        return False, {"reason": "s3_checkpoint_sha_mismatch"}
    return True, {
        "id": exp.get("id"),
        "status": status,
        "finished_at": exp.get("finished_at"),
        "completed_cell_cycles": backup.get("completed_cell_cycles"),
        "wandb_artifact": backup.get("wandb_artifact"),
        "wandb_run_urls": exp.get("wandb_run_urls"),
        "s3_checkpoint": s3_ckpt,
        "full_get_verified": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--poll-seconds", type=int, default=30)
    parser.add_argument("--max-parallel-cells", type=int, default=24)
    parser.add_argument("--halt-when-verified", action="store_true", default=True)
    args = parser.parse_args()

    root = args.root.resolve()
    seed = args.seed
    s3 = boto3.client("s3", region_name="us-east-1")
    wave2_nom_path = root / "wave2-nominations.json"
    wave2_dir = root / f"runs/wave2-seed-{seed}"
    wave1_dir = root / f"runs/wave1-seed-{seed}"

    log(f"Auto Wave-2 watcher started for seed {seed} (poll={args.poll_seconds}s)")

    # Phase 1: Wait for verified final nominations from search-expansion-bedrock-20261201-v4
    wave2_proc: subprocess.Popen[bytes] | None = None
    if not wave2_dir.exists():
        while True:
            try:
                found = fetch_verified_nominations(s3)
            except Exception as exc:
                log(f"Transient error polling S3 nominations: {exc!r}")
                found = None
            if found is not None:
                all_nom, source_meta = found
                log(
                    f"Verified final nominations found in S3! "
                    f"runs={len(all_nom['runs'])}, unique_finalists={len(all_nom['nominations'])}"
                )
                wave2_payload = build_wave2_nominations(
                    all_nom, root / "wave1-nominations.json", source_meta
                )
                raw_wave2 = (
                    json.dumps(wave2_payload, indent=2, sort_keys=True) + "\n"
                ).encode()
                wave2_sha = sha256_bytes(raw_wave2)
                wave2_nom_path.write_bytes(raw_wave2)
                log(
                    f"Wrote {wave2_nom_path} (n={wave2_payload['wave2_unique_finalists']}, sha256={wave2_sha})"
                )

                # Seed 101 uploads canonical wave2-nominations.json to S3 and verifies full-GET
                if seed == 101:
                    s3_key = f"{VECOLI_S3_PREFIX}/inputs/wave2-nominations.json"
                    s3.put_object(Bucket=BUCKET, Key=s3_key, Body=raw_wave2)
                    got = s3.get_object(Bucket=BUCKET, Key=s3_key)["Body"].read()
                    if sha256_bytes(got) != wave2_sha:
                        raise RuntimeError(
                            "S3 full-GET mismatch for wave2-nominations.json"
                        )
                    log(f"Uploaded and full-GET verified s3://{BUCKET}/{s3_key}")

                if wave2_payload["wave2_unique_finalists"] == 0:
                    log(
                        "Zero remaining unique finalists for Wave 2; skipping Wave 2 run."
                    )
                    break

                # Launch Wave 2 immediately in parallel with Wave 1
                env = {
                    **os.environ,
                    "PYTHONPATH": f"{root / 'application/src'}:{root / 'application'}:{root / 'framework/src'}",
                    "PYDANTIC_DISABLE_PLUGINS": "__all__",
                }
                cmd = [
                    str(root / "env/bin/python"),
                    "-u",
                    str(root / "application/scripts/run_vecoli_expansion_worker.py"),
                    "--root",
                    str(root),
                    "--experiment-id",
                    "vecoli-bedrock-expansion-20261201",
                    "--parent-experiment-id",
                    "search-expansion-bedrock-20261201-v4",
                    "--seed",
                    str(seed),
                    "--wave",
                    "wave2",
                    "--nominations",
                    str(wave2_nom_path),
                    "--no-controls",
                    "--max-parallel-cells",
                    str(args.max_parallel_cells),
                ]
                log(f"Launching Wave 2: {' '.join(cmd)}")
                wave2_log = (root / "wave2-direct.log").open("ab")
                wave2_proc = subprocess.Popen(
                    cmd,
                    stdout=wave2_log,
                    stderr=subprocess.STDOUT,
                    env=env,
                    start_new_session=True,
                )
                log(f"Wave 2 launched with PID {wave2_proc.pid}")
                break
            time.sleep(args.poll_seconds)
    else:
        log(
            f"Wave 2 directory already exists ({wave2_dir}); skipping launch and monitoring completion."
        )

    # Phase 2: Wait for BOTH Wave 1 and Wave 2 to finish and S3+W&B verify, then halt cleanly
    while True:
        try:
            w1_ok, w1_info = check_wave_verified(s3, wave1_dir)
            if (
                wave2_nom_path.exists()
                and json.loads(wave2_nom_path.read_text()).get(
                    "wave2_unique_finalists", 1
                )
                == 0
            ):
                w2_ok, w2_info = True, {"skipped": True, "reason": "zero_new_finalists"}
            else:
                w2_ok, w2_info = check_wave_verified(s3, wave2_dir)
            if w1_ok and w2_ok:
                receipt = {
                    "experiment_id": "vecoli-bedrock-expansion-20261201",
                    "seed": seed,
                    "completed_at": utc_now(),
                    "wave1": w1_info,
                    "wave2": w2_info,
                    "wave2_nominations_sha256": sha256_bytes(
                        wave2_nom_path.read_bytes()
                    )
                    if wave2_nom_path.exists()
                    else None,
                    "action": "halting_ec2_instance_preserving_ebs",
                }
                raw_rec = (
                    json.dumps(receipt, indent=2, sort_keys=True) + "\n"
                ).encode()
                rec_key = f"{VECOLI_S3_PREFIX}/worker-done-seed-{seed}.json"
                s3.put_object(Bucket=BUCKET, Key=rec_key, Body=raw_rec)
                got = s3.get_object(Bucket=BUCKET, Key=rec_key)["Body"].read()
                assert sha256_bytes(got) == sha256_bytes(raw_rec)
                (root / f"worker-done-seed-{seed}.json").write_bytes(raw_rec)
                log(
                    f"BOTH Wave 1 and Wave 2 verified! Uploaded s3://{BUCKET}/{rec_key}"
                )
                if args.halt_when_verified:
                    log(
                        "Issuing sudo -n /usr/sbin/shutdown -h now to stop EC2 billing (EBS preserved)."
                    )
                    subprocess.run(
                        ["sudo", "-n", "/usr/sbin/shutdown", "-h", "now"], check=False
                    )
                return
            # Check if either wave explicitly failed so we don't spin silently forever
            if w1_info.get("status") == "failed" or w2_info.get("status") == "failed":
                log(
                    f"Detected wave failure — NOT halting so logs remain inspectable: w1={w1_info} w2={w2_info}"
                )
                return
        except Exception as exc:
            log(f"Transient error during completion check: {exc!r}")
        time.sleep(60)


if __name__ == "__main__":
    main()
