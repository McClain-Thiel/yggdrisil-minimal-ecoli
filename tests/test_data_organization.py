import base64
import hashlib
import io
import json

import pytest
from botocore.exceptions import ClientError

from scripts.organize_experiment_data import (
    Organizer,
    check_bytes,
    check_members,
    safe_path,
    source_refs,
    variant_files,
)


def test_variant_members_do_not_cross_variants_or_seeds():
    paths = [
        "runs/seed-101/output/experiment/history/variant=1/generation=1/0.pq",
        "runs/seed-101/output/experiment/history/variant=10/generation=1/0.pq",
        "runs/seed-211/output/experiment/history/variant=1/generation=1/0.pq",
        "runs/seed-101/output/experiment/variant_sim_data/1.cPickle",
        "runs/seed-101/output/experiment/variant_sim_data/10.cPickle",
    ]
    assert [x["path"] for x in variant_files([{"path": p} for p in paths], 101, 1)] == [
        paths[0],
        paths[3],
    ]
    with pytest.raises(ValueError, match="No raw output"):
        variant_files([{"path": p} for p in paths], 307, 1)


@pytest.mark.parametrize("path", ["../x", "/root/x", "a/../x", "a//x", "a\\x", ""])
def test_unsafe_paths_fail(path):
    with pytest.raises(ValueError):
        safe_path(path)


def test_receipt_checks_both_size_and_hash():
    ref = {"bytes": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    check_bytes(b"abc", ref)
    with pytest.raises(ValueError, match="Checksum/size"):
        check_bytes(b"abd", ref)
    with pytest.raises(ValueError, match="Checksum/size"):
        check_bytes(b"abc", {**ref, "bytes": 4})


def test_reference_conflicts_fail_instead_of_picking_one():
    uri = "s3://bucket/archive"
    with pytest.raises(ValueError, match="Conflicting bytes"):
        source_refs([{"uri": uri, "bytes": 1}, {"uri": uri, "bytes": 2}])
    refs = source_refs({"failed_attempt": {"uri": uri, "bytes": 1}, "latest": uri})
    assert refs[uri]["bytes"] == 1
    assert refs[uri]["record_paths"] == ["/failed_attempt/uri", "/latest"]


def test_bundle_member_collisions_and_source_code_fail():
    for members in (
        [{"path": "graph.sqlite"}] * 2,
        [{"path": "source/run.py"}],
        [{"path": ".env"}],
    ):
        with pytest.raises(ValueError):
            check_members(members)


def test_reapplying_metadata_preserves_checksum_file_and_refuses_changed_content(
    tmp_path,
):
    class Storage:
        def __init__(self):
            self.objects = {}

        def get_public_access_block(self, **kwargs):
            return {"PublicAccessBlockConfiguration": {"BlockPublicAcls": True}}

        def head_object(self, **kwargs):
            key = kwargs["Key"]
            if key not in self.objects:
                raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
            raw = self.objects[key]
            return {
                "ContentLength": len(raw),
                "ChecksumSHA256": base64.b64encode(
                    hashlib.sha256(raw).digest()
                ).decode(),
            }

        def put_object(self, **kwargs):
            assert kwargs["Key"] not in self.objects
            self.objects[kwargs["Key"]] = kwargs["Body"]

        def get_object(self, **kwargs):
            return {"Body": io.BytesIO(self.objects[kwargs["Key"]])}

    organizer = Organizer.__new__(Organizer)
    organizer.root = organizer.work = tmp_path
    organizer.stage = tmp_path / "staged"
    organizer.client = Storage()
    (tmp_path / "copy-plan.json").write_text("[]\n")
    organizer.write("_audit/20261113/audit.json", {"source_ledger_sha256": "f" * 64})
    organizer.write("catalog.json", {"experiments": []})
    organizer.apply()
    first = (organizer.stage / "checksums.sha256").read_bytes()
    organizer.apply()
    assert (organizer.stage / "checksums.sha256").read_bytes() == first
    organizer.write("catalog.json", {"experiments": ["changed"]})
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        organizer.apply()
    assert json.loads(organizer.client.objects["yggdrisil/organized/catalog.json"]) == {
        "experiments": []
    }
