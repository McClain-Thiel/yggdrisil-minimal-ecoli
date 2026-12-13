#!/usr/bin/env python3
"""Build and verify a private, archive-backed experiment catalog. No simulations."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError

BUCKET = "phd-research-storage-1758274488"
PREFIX = "yggdrisil/organized/"
ORIGINAL = "search-replication-20261109"
EXTENSION = "baseline-depth-extension-20261110"
VALIDATION = "vecoli-depth-matched-20261111"
SYSTEMS = "finalist-systems-biology-20261112"
SEEDS = (101, 211, 307)


def encoded(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def safe_path(value: str) -> str:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError(f"Unsafe data path: {value!r}")
    if str(path) != value:
        raise ValueError(f"Noncanonical data path: {value!r}")
    return value


def s3_parts(uri: str) -> tuple[str, str]:
    parsed = urlparse(uri)
    if (
        parsed.scheme != "s3"
        or parsed.netloc != BUCKET
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(f"Unexpected storage URI: {uri}")
    return parsed.netloc, safe_path(parsed.path.lstrip("/"))


def check_bytes(raw: bytes, ref: dict[str, Any]) -> None:
    if len(raw) != ref["bytes"] or sha256(raw) != ref["sha256"]:
        raise ValueError(f"Checksum/size mismatch: {ref.get('uri', ref.get('path'))}")


def source_refs(value: Any) -> dict[str, dict[str, Any]]:
    """Retain every exact S3 URI, including pointers inside failed attempts."""
    found: dict[str, dict[str, Any]] = {}

    def visit(item: Any, path: str) -> None:
        if isinstance(item, dict):
            uri = item.get("uri") or item.get("s3_uri")
            if isinstance(uri, str) and uri.startswith("s3://"):
                ref = found.setdefault(uri, {"uri": uri, "record_paths": []})
                for key in ("bytes", "sha256"):
                    if key in item:
                        if key in ref and ref[key] != item[key]:
                            raise ValueError(f"Conflicting {key} for {uri}")
                        ref[key] = item[key]
            for key, child in item.items():
                visit(child, f"{path}/{key}")
        elif isinstance(item, list):
            for index, child in enumerate(item):
                visit(child, f"{path}/{index}")
        elif isinstance(item, str) and item.startswith("s3://"):
            found.setdefault(item, {"uri": item, "record_paths": []})[
                "record_paths"
            ].append(path)

    visit(value, "")
    return found


def variant_files(
    files: list[dict[str, Any]], seed: int, variant: int
) -> list[dict[str, Any]]:
    """Match full path segments; variant 1 must never collect variant 10."""
    prefix = f"runs/seed-{seed}/output/"
    result = []
    for entry in files:
        path = safe_path(entry["path"])
        parts = PurePosixPath(path).parts
        if path.startswith(prefix) and (
            f"variant={variant}" in parts
            or path.endswith(f"/variant_sim_data/{variant}.cPickle")
            or path.endswith(f"/variant_sim_data/{variant}.cPickle.gz")
        ):
            result.append(entry)
    if not result:
        raise ValueError(f"No raw output indexed for seed {seed}, variant {variant}")
    return result


def check_members(files: list[dict[str, Any]]) -> None:
    seen = set()
    for entry in files:
        path = safe_path(entry["path"])
        if path in seen:
            raise ValueError(f"Duplicate archive member: {path}")
        seen.add(path)
        # Code is referenced by commit/source manifest; it does not belong in data bundles.
        if PurePosixPath(path).suffix in {".py", ".sh", ".nf", ".ipynb"}:
            raise ValueError(f"Source-code member in data bundle: {path}")
        if PurePosixPath(path).name in {".env", "credentials", ".netrc"}:
            raise ValueError(f"Credential filename in data bundle: {path}")


class Organizer:
    def __init__(self, root: Path, work: Path) -> None:
        self.root, self.work = root, work
        self.stage = work / "staged"
        self.stage.mkdir(parents=True, exist_ok=True)
        self.client = boto3.client("s3", region_name="us-east-1")
        self.copies: dict[str, dict[str, Any]] = {}
        self.sources: dict[str, dict[str, Any]] = {}

    def read(self, path: str) -> Any:
        return json.loads((self.root / path).read_bytes())

    def write(self, path: str, value: Any) -> None:
        target = self.stage / safe_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(encoded(value))

    def fetch(self, ref: dict[str, Any]) -> Any:
        target = self.work / "verified-indexes" / f"{ref['sha256']}.json"
        if target.exists():
            raw = target.read_bytes()
        else:
            bucket, key = s3_parts(ref["uri"])
            raw = self.client.get_object(Bucket=bucket, Key=key)["Body"].read()
        check_bytes(raw, ref)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        self.sources[ref["uri"]] = ref
        return json.loads(raw)

    def bundle(
        self, destination: str, receipt: dict[str, Any]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        index = self.fetch(receipt["index"])
        check_members(index["files"])
        source = receipt["archive"]
        if "archive" in index and index["archive"] != source:
            raise ValueError(f"Archive/index disagreement: {destination}")
        destination = safe_path(destination)
        target = {
            **source,
            "uri": f"s3://{BUCKET}/{PREFIX}{destination}",
            "source_uri": source["uri"],
        }
        task = {"destination": destination, "source": source}
        if destination in self.copies and self.copies[destination] != task:
            raise ValueError(f"Conflicting destination: {destination}")
        self.copies[destination] = task
        self.write(destination.removesuffix(".tar.gz") + ".index.json", index)
        return target, index

    def prepare(self) -> dict[str, Any]:
        ledger_raw = (self.root / "experiments.json").read_bytes()
        ledger = json.loads(ledger_raw)
        inventory = json.loads(
            gzip.decompress((self.work / "s3-inventory-before.json.gz").read_bytes())
        )
        objects = {f"s3://{BUCKET}/{o['key']}": o for o in inventory["objects"]}
        all_refs = source_refs(ledger)
        missing, mismatched = [], []
        for uri, ref in all_refs.items():
            if uri in objects:
                ref["audit_status"] = "object_present"
                ref["observed_bytes"] = objects[uri]["bytes"]
                if "bytes" in ref and ref["bytes"] != ref["observed_bytes"]:
                    mismatched.append(ref)
            elif any(k.startswith(uri.rstrip("/") + "/") for k in objects):
                ref["audit_status"] = "prefix_present"
            else:
                ref["audit_status"] = "unresolved"
                missing.append(ref)
        if missing or mismatched:
            self.write(
                "_audit/20261113/reference-errors.json",
                {"missing": missing, "mismatched": mismatched},
            )
            raise ValueError(
                "Ledger references failed inventory checks; see reference-errors.json"
            )

        records = {e["id"]: e for e in ledger["experiments"]}
        if len(records) != len(ledger["experiments"]):
            raise ValueError("Duplicate experiment IDs")
        catalog = []
        for identifier, entry in records.items():
            safe_path(identifier)
            refs = [all_refs[uri] for uri in sorted(source_refs(entry))]
            prefix = f"yggdrisil/experiments/{identifier}/"
            stored = [o for o in inventory["objects"] if o["key"].startswith(prefix)]
            base = f"{identifier}/v1"
            self.write(f"{base}/provenance/ledger-record.json", entry)
            self.write(
                f"{base}/source-locations.json",
                {"sources": refs, "current_objects": stored},
            )
            manifest = {
                "schema_version": 1,
                "experiment_id": identifier,
                "version": "v1",
                "status": entry["status"],
                "private": True,
                "organization_status": "source_locations_indexed",
                "source_ledger_sha256": sha256(ledger_raw),
                "inventory_at": inventory["at"],
                "source_reference_count": len(refs),
                "verification": "Current S3 presence and declared sizes checked; historical payloads not reread.",
                "source_locations": "source-locations.json",
                "provenance": "provenance/ledger-record.json",
            }
            self.write(f"{base}/manifest.json", manifest)
            catalog.append(manifest)

        original = self.read(
            f"runs/{ORIGINAL}/parallel-validation/finalization/catalog/nominations.json"
        )
        depth = self.read(f"runs/{VALIDATION}/matched-nominations.json")
        comparison = self.read(
            "experiments/comparisons/depth-matched-data-index-20261111.json"
        )
        by_run: dict[str, dict[str, Any]] = {}
        for identifier, nominations in ((ORIGINAL, original), (EXTENSION, depth)):
            base = f"{identifier}/v1"
            self.write(f"{base}/inputs/frozen-nominations.json", nominations)
            for run in nominations["runs"]:
                run_base = f"{base}/methods/{run['method']}/search-seed-{run['seed']}"
                archive, index = self.bundle(
                    f"{run_base}/search/trace.tar.gz", run["verification"]["checkpoint"]
                )
                reduced = {
                    k: v
                    for k, v in run.items()
                    if k not in {"verification", "finalist"}
                }
                reduced.update(
                    {
                        "trace_archive": archive,
                        "search_seed": run["seed"],
                        "experiment_id": identifier,
                        "source_verification": run["verification"],
                        "validation_seeds": list(SEEDS),
                    }
                )
                self.write(f"{run_base}/run.json", reduced)
                self.write(f"{run_base}/genotype.json", run["finalist"])
                self.write(
                    f"{run_base}/search/files.json",
                    {"archive": archive, "files": index["files"]},
                )
                by_run[run["run_id"]] = {"base": run_base, "genotype": run["finalist"]}
            manifest = next(x for x in catalog if x["experiment_id"] == identifier)
            manifest.update(
                {
                    "organization_status": "runs_and_validation_indexed",
                    "search_runs": len(nominations["runs"]),
                    "layout": "methods/<method>/search-seed-<seed>/{search,vecoli}",
                    "archive_layout": "Compressed data bundles retain original member paths; files.json maps each lineage.",
                }
            )

        original_data = self.read(
            "experiments/comparisons/search-replication-data-index-20261109.json"
        )
        archives: dict[tuple[str, int], tuple[dict[str, Any], dict[str, Any]]] = {}
        for seed in SEEDS:
            archives[(ORIGINAL, seed)] = self.bundle(
                f"{ORIGINAL}/v1/archives/vecoli-seed-{seed}.tar.gz",
                original_data["final_archives"][str(seed)]["receipt"],
            )
        for role, seeds in (("primary", (101, 211)), ("secondary", (307,))):
            archive_pair = self.bundle(
                f"{VALIDATION}/v1/archives/{role}-final.tar.gz",
                comparison["final_archives"][role]["receipt"],
            )
            for seed in seeds:
                archives[(EXTENSION, seed)] = archive_pair
        self.write(
            f"{EXTENSION}/v1/attempts/index.json",
            comparison["original_search_attempts"],
        )
        self.write(
            f"{EXTENSION}/v1/inputs/selection-amendment.json",
            comparison["selection_amendment"],
        )

        lineage_count, division_count = 0, 0
        linked_runs: dict[str, set[int]] = {key: set() for key in by_run}
        for identifier, nominations in ((ORIGINAL, original), (EXTENSION, depth)):
            nominee_by_hash = {
                n["deletion_set_sha256"]: n for n in nominations["nominations"]
            }
            if len(nominee_by_hash) != len(nominations["nominations"]):
                raise ValueError("Duplicate nominated genotype")
            for seed in SEEDS:
                if identifier == ORIGINAL:
                    checkpoint = self.read(
                        f"runs/{ORIGINAL}/parallel-validation/finalization/checkpoint-index-{seed}.json"
                    )
                else:
                    checkpoint = self.fetch(
                        comparison["validation_checkpoints"][f"seed-{seed}"]["index"]
                    )
                refs = checkpoint["files"]
                result_ref = refs.get("results.json", refs.get("progress.json"))
                if result_ref is None:
                    raise ValueError(
                        f"Missing terminal result reference: {identifier} {seed}"
                    )
                results = self.fetch(result_ref)
                archive, index = archives[(identifier, seed)]
                if len(results["finalists"]) != len(nominee_by_hash) + 2:
                    raise ValueError("Validation cohort size mismatch")
                direct_by_hash = {v["sha256"]: v for v in refs.values()}
                shared_base = f"{identifier}/v1/validation/seed-{seed}"
                self.write(f"{shared_base}/results.json", results)
                self.write(f"{shared_base}/checkpoint-files.json", checkpoint)
                self.write(
                    f"{shared_base}/shared-files.json",
                    {
                        "archive": archive,
                        "note": "Full archive index retains shared workflow logs, inputs, calibration and failed attempts.",
                        "index_uri": archive["uri"].removesuffix(".tar.gz")
                        + ".index.json",
                    },
                )
                for finalist in results["finalists"]:
                    lineage_count += 1
                    division_count += finalist["generations_completed"]
                    selected = variant_files(
                        index["files"], seed, finalist["variant_index"]
                    )
                    files = [
                        {
                            **entry,
                            **(
                                {"direct_object": direct_by_hash[entry["sha256"]]}
                                if entry["sha256"] in direct_by_hash
                                else {}
                            ),
                        }
                        for entry in selected
                    ]
                    nominee = nominee_by_hash.get(finalist["deletion_set_sha256"])
                    if nominee is None:
                        if finalist["variant_index"] not in (0, 1):
                            raise ValueError("Unmatched non-control validation")
                        destinations = [
                            f"{identifier}/v1/controls/{finalist['name']}/vecoli/seed-{seed}"
                        ]
                        run_ids: list[str] = []
                    else:
                        run_ids = nominee["source_run_ids"]
                        destinations = [
                            f"{by_run[r]['base']}/vecoli/seed-{seed}" for r in run_ids
                        ]
                        for run_id in run_ids:
                            if (
                                by_run[run_id]["genotype"]["deletion_set_sha256"]
                                != finalist["deletion_set_sha256"]
                            ):
                                raise ValueError(
                                    f"Run/validation genotype mismatch: {run_id}"
                                )
                            linked_runs[run_id].add(seed)
                    record = {
                        "validation_id": f"{results['experiment_id']}/variant-{finalist['variant_index']}",
                        "simulation_seed": seed,
                        "source_run_ids": run_ids,
                        "shared_validation": len(run_ids) > 1,
                        "result": finalist,
                        "archive": archive,
                        "result_source": result_ref,
                        "shared_workflow_metadata_uri": f"s3://{BUCKET}/{PREFIX}{shared_base}/shared-files.json",
                    }
                    for dest in destinations:
                        self.write(f"{dest}/result.json", record)
                        self.write(
                            f"{dest}/files.json",
                            {
                                "validation_id": record["validation_id"],
                                "archive": archive,
                                "files": files,
                            },
                        )
        if any(seeds != set(SEEDS) for seeds in linked_runs.values()):
            raise ValueError("At least one search run lacks its three validation links")

        system_archive, system_index = self.bundle(
            f"{SYSTEMS}/v1/analyses/systems-biology/data.tar.gz",
            records[SYSTEMS]["final_backup"],
        )
        self.write(
            f"{SYSTEMS}/v1/analyses/systems-biology/files.json",
            {"archive": system_archive, "files": system_index["files"]},
        )
        # Small analysis tables can be browsed without downloading the full bundle.
        results_root = self.root / f"runs/{SYSTEMS}/remote-final"
        for entry in system_index["files"]:
            if (
                entry["path"].startswith("results/")
                and Path(entry["path"]).suffix == ".csv"
            ):
                raw = (results_root / entry["path"]).read_bytes()
                check_bytes(raw, entry)
                target = (
                    self.stage
                    / f"{SYSTEMS}/v1/analyses/systems-biology/{Path(entry['path']).name}"
                )
                target.write_bytes(raw)
        for identifier in (ORIGINAL, EXTENSION, VALIDATION):
            self.write(
                f"{identifier}/v1/analyses/depth-matched/cohort.json", comparison
            )
            self.write(
                f"{identifier}/v1/analyses/systems-biology/reference.json",
                {
                    "experiment_id": SYSTEMS,
                    "archive": system_archive,
                    "note": "One shared analysis of the combined cohort; this is not an independent analysis run.",
                },
            )
        for manifest in catalog:
            if manifest["experiment_id"] == VALIDATION:
                manifest.update(
                    {
                        "organization_status": "validation_bundles_and_lineage_links_indexed",
                        "search_experiment_id": EXTENSION,
                        "lineage_location": f"{EXTENSION}/v1/methods/",
                    }
                )
            if manifest["experiment_id"] == SYSTEMS:
                manifest["organization_status"] = "analysis_bundle_and_tables_indexed"
            self.write(f"{manifest['experiment_id']}/v1/manifest.json", manifest)
        audit = {
            "source_inventory_at": inventory["at"],
            "source_ledger_sha256": sha256(ledger_raw),
            "experiments": len(records),
            "s3_current_objects": len(objects),
            "s3_current_bytes": sum(x["bytes"] for x in objects.values()),
            "ledger_object_references": sum(
                x["audit_status"] == "object_present" for x in all_refs.values()
            ),
            "ledger_prefix_references": sum(
                x["audit_status"] == "prefix_present" for x in all_refs.values()
            ),
            "missing_ledger_references": missing,
            "size_mismatches": mismatched,
            "organized_search_runs": len(by_run),
            "physical_validation_lineages": lineage_count,
            "completed_divisions": division_count,
            "validation_links": sum(len(x) for x in linked_runs.values()),
            "bundles_to_copy": len(self.copies),
            "bundle_bytes": sum(x["source"]["bytes"] for x in self.copies.values()),
            "verification_scope": [
                "All ledger S3 references checked for current presence and declared size.",
                "Fetched indexes and terminal results checked by full SHA-256 and byte count.",
                "Copied bundles will be checked using full-object S3 SHA-256.",
                "Historical unselected payloads and W&B copies are not re-downloaded.",
                "No scientific executions, public-access changes, deletion or code migration.",
            ],
        }
        self.write("_audit/20261113/audit.json", audit)
        self.write(
            "catalog.json",
            {
                "schema_version": 1,
                "private": True,
                "experiments": catalog,
                "audit": "_audit/20261113/audit.json",
            },
        )
        self.write("_audit/20261113/source-ledger.json", ledger)
        self.write(
            "_audit/20261113/verified-source-indexes.json", list(self.sources.values())
        )
        (self.work / "copy-plan.json").write_bytes(encoded(list(self.copies.values())))
        return audit

    def remote_matches(self, key: str, ref: dict[str, Any]) -> bool:
        try:
            head = self.client.head_object(
                Bucket=BUCKET, Key=key, ChecksumMode="ENABLED"
            )
        except ClientError as error:
            if error.response["Error"]["Code"] in {"404", "NoSuchKey"}:
                return False
            raise
        expected = base64.b64encode(bytes.fromhex(ref["sha256"])).decode()
        if (
            head["ContentLength"] != ref["bytes"]
            or head.get("ChecksumSHA256") != expected
        ):
            raise ValueError(
                f"Refusing to overwrite existing object with different/unverified content: {key}"
            )
        return True

    def apply(self) -> dict[str, Any]:
        blocks = self.client.get_public_access_block(Bucket=BUCKET)[
            "PublicAccessBlockConfiguration"
        ]
        if not all(blocks.values()):
            raise ValueError(
                "Private bucket public-access protection is not fully enabled"
            )
        plan = json.loads((self.work / "copy-plan.json").read_bytes())

        def copy(task: dict[str, Any]) -> dict[str, Any]:
            source = task["source"]
            bucket, key = s3_parts(source["uri"])
            destination = PREFIX + safe_path(task["destination"])
            if not self.remote_matches(destination, source):
                head = self.client.head_object(
                    Bucket=bucket, Key=key, ChecksumMode="ENABLED"
                )
                expected = base64.b64encode(bytes.fromhex(source["sha256"])).decode()
                if (
                    head["ContentLength"] != source["bytes"]
                    or head.get("ChecksumSHA256") != expected
                ):
                    raise ValueError(
                        f"Source bundle does not match recorded full-object checksum: {key}"
                    )
                self.client.copy_object(
                    Bucket=BUCKET,
                    Key=destination,
                    CopySource={"Bucket": bucket, "Key": key},
                    CopySourceIfMatch=head["ETag"],
                    ServerSideEncryption="AES256",
                    ChecksumAlgorithm="SHA256",
                )
                if not self.remote_matches(destination, source):
                    raise ValueError(f"Copied object absent: {destination}")
            print(f"Verified bundle {task['destination']}", flush=True)
            return {
                "uri": f"s3://{BUCKET}/{destination}",
                "source_uri": source["uri"],
                "sha256": source["sha256"],
                "bytes": source["bytes"],
                "verification": "Source and destination full-object SHA-256 and size checked through S3",
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            copied = list(pool.map(copy, plan))
        self.write("_audit/20261113/bundle-verification.json", copied)
        files = sorted(
            p
            for p in self.stage.rglob("*")
            if p.is_file() and p != self.stage / "checksums.sha256"
        )
        checksums = "".join(
            f"{sha256(p.read_bytes())}  {p.relative_to(self.stage).as_posix()}\n"
            for p in files
        )
        checksums += "".join(
            f"{x['sha256']}  {x['uri'].split(PREFIX, 1)[1]}\n" for x in copied
        )
        (self.stage / "checksums.sha256").write_text(checksums)
        files.append(self.stage / "checksums.sha256")

        def upload(path: Path) -> dict[str, Any]:
            raw = path.read_bytes()
            ref = {"sha256": sha256(raw), "bytes": len(raw)}
            key = PREFIX + path.relative_to(self.stage).as_posix()
            if not self.remote_matches(key, ref):
                self.client.put_object(
                    Bucket=BUCKET,
                    Key=key,
                    Body=raw,
                    ServerSideEncryption="AES256",
                    ChecksumSHA256=base64.b64encode(
                        bytes.fromhex(ref["sha256"])
                    ).decode(),
                )
            response = self.client.get_object(Bucket=BUCKET, Key=key)
            check_bytes(response["Body"].read(), ref)
            return {
                "uri": f"s3://{BUCKET}/{key}",
                **ref,
                "verification": "full_get_sha256",
            }

        with ThreadPoolExecutor(max_workers=12) as pool:
            uploaded = list(pool.map(upload, files))
        receipt = {
            "status": "verified",
            "organized_prefix": f"s3://{BUCKET}/{PREFIX}",
            "source_ledger_sha256": json.loads(
                (self.stage / "_audit/20261113/audit.json").read_bytes()
            )["source_ledger_sha256"],
            "bundles": copied,
            "metadata": uploaded,
            "local_execution": "Archival I/O only; no scientific workload executed",
        }
        (self.work / "organization-receipt.json").write_bytes(encoded(receipt))
        return {
            "bundles": len(copied),
            "metadata_files": len(uploaded),
            "status": "verified",
        }

    def finalize(self) -> dict[str, Any]:
        """Record the verified copy without replacing a concurrently edited ledger."""
        from export_experiment_ledger import export_ledger

        receipt = json.loads((self.work / "organization-receipt.json").read_bytes())
        ledger_path = self.root / "experiments.json"
        ledger_raw = ledger_path.read_bytes()
        if sha256(ledger_raw) != receipt["source_ledger_sha256"]:
            raise ValueError(
                "Working ledger changed since preparation; reconcile before finalizing"
            )
        before = json.loads(
            gzip.decompress((self.work / "s3-inventory-before.json.gz").read_bytes())
        )
        observed = []
        for page in self.client.get_paginator("list_objects_v2").paginate(
            Bucket=BUCKET, Prefix="yggdrisil/"
        ):
            for item in page.get("Contents", []):
                observed.append(
                    {
                        "key": item["Key"],
                        "bytes": item["Size"],
                        "etag": item["ETag"],
                        "last_modified": item["LastModified"].isoformat(),
                    }
                )
        by_key = {item["key"]: item for item in observed}
        for item in before["objects"]:
            current = by_key.get(item["key"])
            if current is None or (item["bytes"], item["etag"]) != (
                current["bytes"],
                current["etag"],
            ):
                raise ValueError(
                    f"Original object changed or disappeared: {item['key']}"
                )
        for ref in receipt["bundles"] + receipt["metadata"]:
            _, key = s3_parts(ref["uri"])
            if key not in by_key or by_key[key]["bytes"] != ref["bytes"]:
                raise ValueError(f"Organized object absent or different size: {key}")
        inventory = {
            "at": datetime.now(timezone.utc).isoformat(),
            "bucket": BUCKET,
            "original_objects_unchanged": len(before["objects"]),
            "objects": observed,
        }
        after_path = self.work / "s3-inventory-after.json.gz"
        after_path.write_bytes(gzip.compress(encoded(inventory), mtime=0))

        def preserve(raw: bytes, suffix: str) -> dict[str, Any]:
            digest = sha256(raw)
            key = f"{PREFIX}_audit/20261113/completion/{digest}{suffix}"
            ref = {
                "uri": f"s3://{BUCKET}/{key}",
                "bytes": len(raw),
                "sha256": digest,
                "verification": "full_get_sha256",
            }
            if not self.remote_matches(key, ref):
                self.client.put_object(
                    Bucket=BUCKET,
                    Key=key,
                    Body=raw,
                    ServerSideEncryption="AES256",
                    ChecksumSHA256=base64.b64encode(bytes.fromhex(digest)).decode(),
                )
            check_bytes(
                self.client.get_object(Bucket=BUCKET, Key=key)["Body"].read(), ref
            )
            return ref

        preserved = {}
        for name in (
            "organization-receipt.json",
            "s3-inventory-before.json.gz",
            "s3-inventory-after.json.gz",
            "local-data-inventory.json.gz",
            "local-inventory-summary.json",
        ):
            path = self.work / name
            preserved[name] = preserve(path.read_bytes(), "".join(path.suffixes))
        original_backup = preserve(ledger_raw, ".json")
        manifests = {
            ref["uri"].split(PREFIX, 1)[1].split("/", 1)[0]: ref
            for ref in receipt["metadata"]
            if ref["uri"].endswith("/v1/manifest.json")
        }
        audit = json.loads((self.stage / "_audit/20261113/audit.json").read_bytes())
        catalog = json.loads((self.stage / "catalog.json").read_bytes())
        states = {
            e["experiment_id"]: e["organization_status"] for e in catalog["experiments"]
        }
        ledger = json.loads(ledger_raw)
        for entry in ledger["experiments"]:
            entry["organized_data"] = {
                "manifest": manifests[entry["id"]],
                "version": "v1",
                "organization_status": states[entry["id"]],
                "access": "private",
            }
        catalog_ref = next(
            ref for ref in receipt["metadata"] if ref["uri"].endswith("/catalog.json")
        )
        organization = {
            "status": "verified",
            "at": inventory["at"],
            "prefix": receipt["organized_prefix"],
            "catalog": catalog_ref,
            "audit": audit,
            "receipts": preserved,
            "pre_organization_ledger": original_backup,
            "original_objects_unchanged": len(before["objects"]),
            "organizer_source_sha256": sha256(Path(__file__).read_bytes()),
            "execution_location": "Local archival I/O only; scientific remote locations retained in original records",
        }
        ledger["data_organization"] = organization
        ledger["updated_at"] = inventory["at"]
        new_raw = encoded(ledger)
        backup = preserve(new_raw, ".json")
        # Upload and verify both ledger versions before replacing the working copy.
        if ledger_path.read_bytes() != ledger_raw:
            raise ValueError(
                "Working ledger changed while finalizing; verified backup saved, local ledger untouched"
            )
        temporary = self.work / "updated-ledger.json"
        temporary.write_bytes(new_raw)
        export_ledger(temporary, self.root / "experiments", backup)
        ledger_path.write_bytes(new_raw)
        compact = {
            **organization,
            "full_ledger": backup,
            "bundle_bytes": sum(x["bytes"] for x in receipt["bundles"]),
            "metadata_bytes": sum(x["bytes"] for x in receipt["metadata"]),
            "metadata_files": len(receipt["metadata"]),
            "post_copy_current_bytes": sum(x["bytes"] for x in observed),
        }
        target = self.root / "experiments/verification/data-organization-20261113.json"
        target.write_bytes(encoded(compact))
        (self.work / "finalization-receipt.json").write_bytes(encoded(compact))
        return {
            "status": "verified",
            "experiments_exported": len(ledger["experiments"]),
            "original_objects_unchanged": len(before["objects"]),
            "post_copy_current_bytes": compact["post_copy_current_bytes"],
            "catalog": catalog_ref["uri"],
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "apply", "finalize"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--work", type=Path, default=Path("runs/data-organization-20261113")
    )
    args = parser.parse_args()
    organizer = Organizer(args.root.resolve(), args.work.resolve())
    print(json.dumps(getattr(organizer, args.command)(), indent=2))


if __name__ == "__main__":
    main()
