"""A sync folder writer cannot swap, replay or forge manifest entries (review #4392).

Commits are signed with a MAC over the whole manifest, objects are sealed with
their entity in the associated data, and folders written in the old format
(unsigned commits, objects sealed with empty associated data) still sync.
"""

from __future__ import annotations

import json
from pathlib import Path

from quill.core.sync import crypto
from quill.core.sync.engine import SyncEngine
from quill.core.sync.protocol import Commit, ManifestEntry
from quill.core.sync.transports import FolderTransport

VAULT = crypto.derive_vault_key("phrase", salt=b"0123456789abcdef", n=2**10)


class _Store:
    def __init__(self) -> None:
        self.records: dict[str, dict] = {}

    def get_record(self, entity_id: str) -> dict | None:
        return self.records.get(entity_id)

    def put_record(self, entity_id: str, record: dict) -> None:
        self.records[entity_id] = dict(record)

    def delete_record(self, entity_id: str) -> None:
        self.records.pop(entity_id, None)


def _engine(tmp_path: Path, name: str) -> tuple[SyncEngine, _Store]:
    store = _Store()
    return SyncEngine(store, VAULT, device=name, data_dir=tmp_path / name), store


def _commit_file(remote: Path, commit_id: str) -> Path:
    return remote / "commits" / f"{commit_id}.json"


def _rewrite(remote: Path, commit_id: str, change) -> None:
    path = _commit_file(remote, commit_id)
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def _old_format_commit(remote: FolderTransport, entity_id: str, record: dict, parent=None) -> str:
    """A commit exactly as the code before #4392 wrote it: no MAC, empty AAD."""
    dek = crypto.new_dek()
    blob = crypto.encrypt_json(dek, record)  # empty associated data
    blob_hash = crypto.object_hash(blob)
    remote.write_object(blob_hash, blob)
    commit_id = f"cmt_{crypto.object_hash(json.dumps(record).encode())[:16]}"
    entry = {
        "entity_id": entity_id,
        "entity_type": "record",
        "tombstone": False,
        "blob_hash": blob_hash,
        "wrapped_dek": crypto._b64(crypto.wrap_dek(VAULT, dek)),
    }
    body = {
        "commit_id": commit_id,
        "parent": parent,
        "message": "old",
        "created": 1,
        "device": "old",
        "entries": [entry],
    }
    _commit_file(remote.root, commit_id).write_text(json.dumps(body), encoding="utf-8")
    return commit_id


def test_a_swapped_entry_is_refused_and_said(tmp_path: Path) -> None:
    remote_dir = tmp_path / "remote"
    remote = FolderTransport(remote_dir)
    one, store1 = _engine(tmp_path, "one")
    store1.put_record("a", {"v": "secret A"})
    store1.put_record("b", {"v": "secret B"})
    commit = one.commit("two", ["a", "b"])
    one.push(remote)

    def swap(data: dict) -> None:
        a, b = data["entries"]
        for key in ("blob_hash", "wrapped_dek"):
            a[key], b[key] = b[key], a[key]

    _rewrite(remote_dir, commit.commit_id, swap)
    two, store2 = _engine(tmp_path, "two")
    applied, _ = two.pull(remote)
    assert applied == 0 and store2.records == {}
    assert len(two.refused) == 1 and "could not be verified" in two.refused[0]


def test_a_swap_with_the_mac_stripped_still_cannot_move_a_blob(tmp_path: Path) -> None:
    """Even on a fresh device that cannot yet tell the folder was upgraded."""
    remote_dir = tmp_path / "remote"
    remote = FolderTransport(remote_dir)
    one, store1 = _engine(tmp_path, "one")
    store1.put_record("a", {"v": "A"})
    store1.put_record("b", {"v": "B"})
    commit = one.commit("two", ["a", "b"])
    one.push(remote)

    def strip_and_swap(data: dict) -> None:
        data.pop("mac")
        a, b = data["entries"]
        a["entity_id"], b["entity_id"] = b["entity_id"], a["entity_id"]

    _rewrite(remote_dir, commit.commit_id, strip_and_swap)
    two, store2 = _engine(tmp_path, "two")
    two.pull(remote)
    assert store2.records == {}
    assert two.refused


def test_a_replayed_older_entry_is_refused(tmp_path: Path) -> None:
    remote_dir = tmp_path / "remote"
    remote = FolderTransport(remote_dir)
    one, store1 = _engine(tmp_path, "one")
    store1.put_record("a", {"v": "old"})
    first = one.commit("first", ["a"])
    store1.put_record("a", {"v": "new"})
    second = one.commit("second", ["a"])
    one.push(remote)
    old_entry = first.entries[0].to_dict()

    def replay(data: dict) -> None:
        data["entries"][0] = old_entry

    _rewrite(remote_dir, second.commit_id, replay)
    # A genuine commit filed again under a new name is a replay too.
    copy = json.loads(_commit_file(remote_dir, first.commit_id).read_text(encoding="utf-8"))
    _commit_file(remote_dir, "cmt_0000000000000000").write_text(json.dumps(copy), "utf-8")
    two, store2 = _engine(tmp_path, "two")
    applied, _ = two.pull(remote)
    assert applied == 1  # only the untouched first commit
    assert store2.records == {"a": {"v": "old"}}
    assert two.refused and "2 changes" in two.refused[0]


def test_an_old_format_folder_still_syncs_and_upgrades(tmp_path: Path) -> None:
    remote_dir = tmp_path / "remote"
    remote = FolderTransport(remote_dir)
    old_id = _old_format_commit(remote, "a", {"v": "written by the old code"})

    # A device on this build pulls the old folder.
    one, store1 = _engine(tmp_path, "one")
    applied, _ = one.pull(remote)
    assert applied == 1 and store1.records["a"] == {"v": "written by the old code"}
    assert one.refused == []

    # It writes a signed commit on top; a brand-new device takes the whole
    # history, the old commit vouched for by the signed one after it.
    store1.put_record("b", {"v": "signed"})
    one.commit("new", ["b"])
    one.push(remote)
    two, store2 = _engine(tmp_path, "two")
    applied, _ = two.pull(remote)
    assert applied == 2 and two.refused == []
    assert store2.records == {"a": {"v": "written by the old code"}, "b": {"v": "signed"}}

    # Once upgraded, a new unsigned commit is never accepted: not by a device
    # that saw a signed commit, and not by a new one that finds one there.
    _old_format_commit(remote, "c", {"v": "forged"}, parent=old_id)
    one.pull(remote)
    two.pull(remote)
    three, store3 = _engine(tmp_path, "three")
    three.pull(remote)
    for store, engine in ((store1, one), (store2, two), (store3, three)):
        assert "c" not in store.records
        assert engine.refused


def test_a_commit_round_trips_its_mac_and_old_commits_parse() -> None:
    commit = Commit("cmt_1", None, "m", 5, "d", [ManifestEntry("a", "record", True, "", "")])
    assert "mac" not in commit.to_dict()
    commit.mac = "v1:abc"
    again = Commit.from_dict(json.loads(json.dumps(commit.to_dict())))
    assert again.mac == "v1:abc" and again.signed_payload() == commit.signed_payload()
    assert again.entries[0].fmt == 1
