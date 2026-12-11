"""Archive verification rejects corruption, unsafe members and replacement."""

import hashlib
import io
import tarfile

import pytest

from scripts.audit_existing_runs import verify_archive


def archive(tmp_path, name="run-report.json"):
    raw = b'{"saved": true}\n'
    path = tmp_path / "source.tar.gz"
    with tarfile.open(path, "w:gz") as handle:
        member = tarfile.TarInfo(name)
        member.size = len(raw)
        handle.addfile(member, io.BytesIO(raw))
    payload = path.read_bytes()
    checkpoint = {
        "archive": {
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        },
        "files": [
            {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        ],
    }
    return path, checkpoint


def test_archive_hashes_and_no_overwrite(tmp_path):
    path, checkpoint = archive(tmp_path)
    output = tmp_path / "output"
    assert verify_archive(path, checkpoint, output) == 1
    assert (output / "run-report.json").read_bytes() == b'{"saved": true}\n'
    with pytest.raises(FileExistsError):
        verify_archive(path, checkpoint, output)
    path.write_bytes(path.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="Archive checksum"):
        verify_archive(path, checkpoint, tmp_path / "other")


@pytest.mark.parametrize("name", ["../escape.json", "/escape.json"])
def test_archive_cannot_escape_output(tmp_path, name):
    path, checkpoint = archive(tmp_path, name)
    with pytest.raises(ValueError, match="unsafe"):
        verify_archive(path, checkpoint, tmp_path / "output")


def test_member_corruption_is_not_silently_skipped(tmp_path):
    path, checkpoint = archive(tmp_path)
    checkpoint["files"][0]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Member checksum"):
        verify_archive(path, checkpoint, tmp_path / "output")
