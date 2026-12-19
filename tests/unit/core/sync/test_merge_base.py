"""Note merge has a real common ancestor and never stores markers (review #2488)."""

from __future__ import annotations

from pathlib import Path

from quill.core.sync import crypto
from quill.core.sync.engine import SyncEngine
from quill.core.sync.merge import three_way_note
from quill.core.sync.transports import FolderTransport

MARK = "<<<<<<"


def test_a_one_sided_edit_is_taken_when_the_base_is_known() -> None:
    base = "milk\neggs"
    assert three_way_note(base, "milk\nbread", entity_id="b", base=base) == ("milk\nbread", None)
    assert three_way_note("milk\nbread", base, entity_id="b", base=base) == ("milk\nbread", None)


def test_edits_to_different_lines_combine() -> None:
    merged, conflict = three_way_note(
        "Milk\neggs\nflour", "milk\neggs\nFlour", entity_id="b", base="milk\neggs\nflour"
    )
    assert (merged, conflict) == ("Milk\neggs\nFlour", None)


def test_a_true_conflict_keeps_the_local_note_and_offers_the_marked_merge() -> None:
    merged, conflict = three_way_note("a\nX\nc", "a\nY\nc", entity_id="b", base="a\nb\nc")
    assert merged == "a\nX\nc"
    assert MARK not in merged
    assert conflict is not None and MARK in conflict.merged


def test_markers_never_stack_across_repeated_merges() -> None:
    local, remote = "the quick brown fox", "the quick brown cat"
    for _ in range(3):
        local, conflict = three_way_note(local, remote, entity_id="n")
        assert conflict is not None
    assert local == "the quick brown fox"


class _Store:
    def __init__(self) -> None:
        self.records: dict[str, dict] = {}

    def get_record(self, entity_id: str) -> dict | None:
        return self.records.get(entity_id)

    def put_record(self, entity_id: str, record: dict) -> None:
        self.records[entity_id] = dict(record)

    def delete_record(self, entity_id: str) -> None:
        self.records.pop(entity_id, None)


def _note_merge(local: dict | None, remote: dict, *, base: dict | None = None):
    if local is None:
        return remote, []
    note, conflict = three_way_note(
        local["note"], remote["note"], entity_id="n", base=None if base is None else base["note"]
    )
    return {"note": note}, [conflict] if conflict else []


def test_the_engine_passes_the_common_ancestor_to_the_merge(tmp_path: Path) -> None:
    vault = crypto.derive_vault_key("phrase", n=2**10)
    remote = FolderTransport(tmp_path / "remote")
    one, two = _Store(), _Store()
    eng1 = SyncEngine(one, vault, device="1", data_dir=tmp_path / "1", merge_fn=_note_merge)
    eng2 = SyncEngine(two, vault, device="2", data_dir=tmp_path / "2", merge_fn=_note_merge)

    one.put_record("n", {"note": "milk\neggs\nflour"})
    eng1.commit("add", ["n"])
    eng1.push(remote)
    eng2.pull(remote)

    # Both devices edit different lines of the same note, then sync.
    one.put_record("n", {"note": "Milk\neggs\nflour"})
    two.put_record("n", {"note": "milk\neggs\nFlour"})
    eng1.commit("edit", ["n"])
    eng2.commit("edit", ["n"])
    eng1.push(remote)
    eng2.push(remote)
    _, conflicts2 = eng2.pull(remote)
    _, conflicts1 = eng1.pull(remote)
    assert conflicts1 == conflicts2 == []
    assert one.records["n"]["note"] == two.records["n"]["note"] == "Milk\neggs\nFlour"


def test_an_old_merge_function_without_base_still_works(tmp_path: Path) -> None:
    vault = crypto.derive_vault_key("phrase", n=2**10)
    remote = FolderTransport(tmp_path / "remote")
    seen: list[tuple] = []

    def two_arg(local: dict | None, remote_record: dict):
        seen.append((local, remote_record))
        return remote_record, []

    one, two = _Store(), _Store()
    eng1 = SyncEngine(one, vault, device="1", data_dir=tmp_path / "1")
    eng2 = SyncEngine(two, vault, device="2", data_dir=tmp_path / "2", merge_fn=two_arg)
    one.put_record("n", {"note": "x"})
    eng1.commit("add", ["n"])
    eng1.push(remote)
    eng2.pull(remote)
    assert two.records["n"] == {"note": "x"} and len(seen) == 1
