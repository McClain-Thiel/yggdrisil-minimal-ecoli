#!/usr/bin/env python3
"""Split the working ledger into small, lossless Git records; restore offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

MAX_RECORD_BYTES = 200_000


def encoded(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def export_ledger(
    source: Path,
    output: Path,
    backup: dict[str, Any],
    *,
    external_records: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if backup["sha256"] != digest or backup["bytes"] != len(raw):
        raise ValueError("S3 receipt does not match the current working ledger")
    ledger = json.loads(raw)
    records = []
    pending = {}
    explicit_external_records = external_records is not None
    if external_records is None and (output / "index.json").exists():
        previous = json.loads((output / "index.json").read_bytes())
        external_records = {
            ref["id"]: ref["external_record"]
            for ref in previous["experiments"]
            if "external_record" in ref
        }
    external_records = external_records or {}
    external_ids = set()
    for entry in ledger["experiments"]:
        identifier = entry["id"]
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", identifier):
            raise ValueError(f"Unsafe experiment ID: {identifier!r}")
        name = f"records/{identifier}.json"
        if name in pending:
            raise ValueError(f"Duplicate experiment ID: {identifier}")
        data = encoded(entry)
        external = None
        if len(data) > MAX_RECORD_BYTES:
            external = external_records.get(identifier)
            if external is None:
                raise ValueError(f"Ledger record exceeds Git size limit: {identifier}")
            if (
                not str(external.get("uri", "")).startswith("s3://")
                or external.get("bytes") != len(data)
                or external.get("sha256") != hashlib.sha256(data).hexdigest()
            ):
                raise ValueError(f"External record receipt mismatch: {identifier}")
            external_ids.add(identifier)
            data = encoded(
                {
                    "id": identifier,
                    "status": entry["status"],
                    "external_record": external,
                }
            )
            if len(data) > MAX_RECORD_BYTES:
                raise ValueError(
                    f"External record pointer exceeds Git size limit: {identifier}"
                )
        pending[name] = data
        records.append(
            {
                "id": identifier,
                "path": name,
                "status": entry["status"],
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
                **({"external_record": external} if external is not None else {}),
            }
        )
    index = {
        "export_schema_version": 2 if external_ids else 1,
        "full_ledger": backup,
        "ledger_metadata": {k: v for k, v in ledger.items() if k != "experiments"},
        "experiments": records,
    }
    if explicit_external_records and set(external_records) != external_ids:
        raise ValueError(
            "External receipts must identify exactly the oversized records"
        )
    expected = {Path(name).name for name in pending}
    if (output / "records").exists():
        extra = {p.name for p in (output / "records").glob("*.json")} - expected
        if extra:
            raise ValueError(f"Unmapped records would be left behind: {sorted(extra)}")
    for name, data in pending.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (output / "index.json").write_bytes(encoded(index))
    if restore_ledger(output, source_ledger=source if external_ids else None) != ledger:
        raise RuntimeError("Export does not reconstruct the original ledger")
    return index


def restore_ledger(
    folder: Path, *, source_ledger: Path | None = None
) -> dict[str, Any]:
    index = json.loads((folder / "index.json").read_bytes())
    if index["export_schema_version"] not in (1, 2):
        raise ValueError("Unsupported ledger export schema")
    external = any("external_record" in ref for ref in index["experiments"])
    source_entries = {}
    if external:
        if index["export_schema_version"] != 2 or source_ledger is None:
            raise ValueError(
                "External records require the verified full ledger via --source-ledger"
            )
        raw = source_ledger.read_bytes()
        backup = index["full_ledger"]
        if (
            len(raw) != backup["bytes"]
            or hashlib.sha256(raw).hexdigest() != backup["sha256"]
        ):
            raise ValueError("Full ledger backup checksum mismatch")
        original = json.loads(raw)
        source_entries = {entry["id"]: entry for entry in original["experiments"]}
        if len(source_entries) != len(original["experiments"]):
            raise ValueError("Duplicate experiment ID in full ledger backup")
    ledger = dict(index["ledger_metadata"])
    entries = []
    seen = set()
    for ref in index["experiments"]:
        path = Path(ref["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Unsafe ledger record path")
        raw = (folder / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != ref["sha256"] or len(raw) != ref["bytes"]:
            raise ValueError(f"Ledger record checksum mismatch: {path}")
        entry = json.loads(raw)
        if entry["id"] != ref["id"] or entry["id"] in seen:
            raise ValueError("Duplicate or mismatched ledger record ID")
        if "external_record" in ref:
            receipt = ref["external_record"]
            if entry != {
                "id": ref["id"],
                "status": ref["status"],
                "external_record": receipt,
            }:
                raise ValueError("External record pointer disagrees with the index")
            if ref["id"] not in source_entries:
                raise ValueError("External record missing from full ledger backup")
            entry = source_entries[ref["id"]]
            content = encoded(entry)
            if (
                len(content) != receipt["bytes"]
                or hashlib.sha256(content).hexdigest() != receipt["sha256"]
                or entry["status"] != ref["status"]
            ):
                raise ValueError("External record checksum or status mismatch")
        seen.add(entry["id"])
        entries.append(entry)
    ledger["experiments"] = entries
    if external and ledger != original:
        raise ValueError("Export does not match the verified full ledger backup")
    return ledger


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export")
    export.add_argument("--source", type=Path, default=Path("experiments.json"))
    export.add_argument("--output", type=Path, default=Path("experiments"))
    export.add_argument("--receipt", type=Path, required=True)
    export.add_argument("--external-records", type=Path)
    restore = sub.add_parser("restore")
    restore.add_argument("--folder", type=Path, default=Path("experiments"))
    restore.add_argument("--output", type=Path, required=True)
    restore.add_argument("--source-ledger", type=Path)
    args = parser.parse_args()
    if args.command == "export":
        result = export_ledger(
            args.source,
            args.output,
            json.loads(args.receipt.read_bytes()),
            external_records=json.loads(args.external_records.read_bytes())
            if args.external_records
            else None,
        )
        print(f"Exported and verified {len(result['experiments'])} ledger records")
    else:
        data = encoded(restore_ledger(args.folder, source_ledger=args.source_ledger))
        # Never replace a potentially newer working ledger implicitly.
        with args.output.open("xb") as handle:
            handle.write(data)
        print(f"Restored ledger to {args.output}")


if __name__ == "__main__":
    main()
