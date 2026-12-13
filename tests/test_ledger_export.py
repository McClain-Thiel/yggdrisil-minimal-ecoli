import hashlib
import json

import pytest

from scripts.export_experiment_ledger import (
    MAX_RECORD_BYTES,
    encoded,
    export_ledger,
    restore_ledger,
)


def fixture_ledger(tmp_path, entries=None):
    value = {
        "schema_version": 1,
        "storage_migration": {"status": "completed_verified"},
        "experiments": entries
        if entries is not None
        else [
            {
                "id": "agent-1",
                "status": "completed_with_exceptions",
                "failed_attempts": [{"sha256": "preserved"}],
            },
            {"id": "baseline-1", "status": "completed_verified"},
        ],
    }
    source = tmp_path / "working.json"
    raw = json.dumps(value).encode()
    source.write_bytes(raw)
    receipt = {
        "uri": "s3://test/ledger.json",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
    }
    return source, receipt, value


def test_round_trip_preserves_all_entries_and_failures(tmp_path):
    source, receipt, value = fixture_ledger(tmp_path)
    export_ledger(source, tmp_path / "export", receipt)
    assert restore_ledger(tmp_path / "export") == value


def test_mismatched_backup_rejected_before_writing(tmp_path):
    source, receipt, _ = fixture_ledger(tmp_path)
    receipt["sha256"] = "incorrect"
    with pytest.raises(ValueError, match="receipt"):
        export_ledger(source, tmp_path / "export", receipt)
    assert not (tmp_path / "export").exists()


def test_tampered_result_fails_restore(tmp_path):
    source, receipt, _ = fixture_ledger(tmp_path)
    output = tmp_path / "export"
    export_ledger(source, output, receipt)
    (output / "records/agent-1.json").write_text("{}")
    with pytest.raises(ValueError, match="checksum"):
        restore_ledger(output)


@pytest.mark.parametrize("ids", [["../escape"], ["duplicate", "duplicate"]])
def test_bad_identifiers_rejected_before_writing(tmp_path, ids):
    source, receipt, _ = fixture_ledger(
        tmp_path, [{"id": identifier, "status": "complete"} for identifier in ids]
    )
    with pytest.raises(ValueError):
        export_ledger(source, tmp_path / "export", receipt)
    assert not (tmp_path / "export").exists()


def large_ledger(tmp_path):
    entry = {
        "id": "large",
        "status": "failed_preserved",
        "history": "x" * MAX_RECORD_BYTES,
    }
    source, backup, value = fixture_ledger(
        tmp_path, [entry, {"id": "small", "status": "complete"}]
    )
    raw = encoded(entry)
    receipt = {
        "uri": "s3://test/large.json",
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    return source, backup, value, {"large": receipt}


def test_large_records_round_trip_without_putting_data_in_git(tmp_path):
    source, backup, value, refs = large_ledger(tmp_path)
    folder = tmp_path / "export"
    index = export_ledger(source, folder, backup, external_records=refs)
    assert index["export_schema_version"] == 2
    assert all(p.stat().st_size <= MAX_RECORD_BYTES for p in folder.rglob("*.json"))
    assert "history" not in json.loads((folder / "records/large.json").read_bytes())
    with pytest.raises(ValueError, match="verified full ledger"):
        restore_ledger(folder)
    assert restore_ledger(folder, source_ledger=source) == value
    # Other studies may refresh the catalog without republishing unchanged records.
    assert export_ledger(source, folder, backup) == index


@pytest.mark.parametrize(
    "field,value", [("sha256", "wrong"), ("bytes", 1), ("uri", "/local/data")]
)
def test_wrong_external_receipts_fail_before_writing(tmp_path, field, value):
    source, backup, _, refs = large_ledger(tmp_path)
    refs["large"][field] = value
    with pytest.raises(ValueError, match="External record receipt"):
        export_ledger(source, tmp_path / "export", backup, external_records=refs)
    assert not (tmp_path / "export").exists()


def test_missing_external_receipt_preserves_existing_export(tmp_path):
    source, backup, _ = fixture_ledger(tmp_path)
    folder = tmp_path / "export"
    export_ledger(source, folder, backup)
    previous = (folder / "index.json").read_bytes()
    source, backup, _, _ = large_ledger(tmp_path)
    with pytest.raises(ValueError, match="Git size limit"):
        export_ledger(source, folder, backup)
    assert (folder / "index.json").read_bytes() == previous


def test_external_restore_rejects_changed_backup_and_missing_index_rows(tmp_path):
    source, backup, value, refs = large_ledger(tmp_path)
    folder = tmp_path / "export"
    export_ledger(source, folder, backup, external_records=refs)
    changed = tmp_path / "changed.json"
    changed.write_bytes(encoded({**value, "changed": True}))
    with pytest.raises(ValueError, match="backup checksum"):
        restore_ledger(folder, source_ledger=changed)
    path = folder / "index.json"
    index = json.loads(path.read_bytes())
    index["experiments"] = index["experiments"][:1]
    path.write_bytes(encoded(index))
    with pytest.raises(ValueError, match="does not match"):
        restore_ledger(folder, source_ledger=source)
