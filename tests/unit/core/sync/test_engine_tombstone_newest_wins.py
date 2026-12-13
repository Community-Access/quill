"""A remote delete never beats a newer local edit (review #2489, part a).

Two engines share one folder remote. Commit times are pinned through the
engine's clock so "newer" is a fact of the test, not of the machine.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.sync import FolderTransport, SyncEngine, derive_vault_key
from quill.core.sync import engine as engine_module
from quill.core.sync.engine import TOMBSTONE_CONFLICT_FIELD


class _Store:
    def __init__(self) -> None:
        self.data: dict[str, dict] = {}

    def get_record(self, entity_id: str) -> dict | None:
        return self.data.get(entity_id)

    def put_record(self, entity_id: str, record: dict) -> None:
        self.data[entity_id] = record

    def delete_record(self, entity_id: str) -> None:
        self.data.pop(entity_id, None)


class _Clock:
    def __init__(self) -> None:
        self.now = 1_000

    def __call__(self) -> int:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> _Clock:
    clock = _Clock()
    monkeypatch.setattr(engine_module, "_now_ms", clock)
    return clock


def _pair(tmp_path: Path) -> tuple[_Store, SyncEngine, _Store, SyncEngine, FolderTransport]:
    vault = derive_vault_key("shared")
    here, there = _Store(), _Store()
    e_here = SyncEngine(here, vault, device="here", data_dir=tmp_path / "here")
    e_there = SyncEngine(there, vault, device="there", data_dir=tmp_path / "there")
    return here, e_here, there, e_there, FolderTransport(tmp_path / "remote")


def _shared_record(tmp_path: Path, clock: _Clock):
    here, e_here, there, e_there, remote = _pair(tmp_path)
    here.put_record("n1", {"text": "first"})
    e_here.commit("add", ["n1"])
    e_here.push(remote)
    e_there.pull(remote)
    assert there.get_record("n1") == {"text": "first"}
    return here, e_here, there, e_there, remote


def test_delete_older_than_a_local_edit_keeps_the_record_and_reports_it(
    tmp_path: Path, clock: _Clock
) -> None:
    here, e_here, there, e_there, remote = _shared_record(tmp_path, clock)

    clock.now = 2_000  # deleted over there
    there.delete_record("n1")
    e_there.commit("delete", ["n1"])
    e_there.push(remote)

    clock.now = 3_000  # edited here afterwards, committed before the pull
    here.put_record("n1", {"text": "edited later"})
    e_here.commit("edit", ["n1"])

    pulled, conflicts = e_here.pull(remote)

    assert pulled == 1
    # Before: the tombstone deleted the newer edit and reported nothing.
    assert here.get_record("n1") == {"text": "edited later"}
    [conflict] = conflicts
    assert conflict.entity_id == "n1"
    assert conflict.field == TOMBSTONE_CONFLICT_FIELD
    assert "kept" in conflict.message


def test_delete_newer_than_every_local_edit_still_deletes(tmp_path: Path, clock: _Clock) -> None:
    here, e_here, there, e_there, remote = _shared_record(tmp_path, clock)

    clock.now = 2_000  # edited here first
    here.put_record("n1", {"text": "edited"})
    e_here.commit("edit", ["n1"])

    clock.now = 3_000  # then deleted over there
    there.delete_record("n1")
    e_there.commit("delete", ["n1"])
    e_there.push(remote)

    pulled, conflicts = e_here.pull(remote)

    assert pulled == 1
    assert here.get_record("n1") is None
    assert conflicts == []


def test_an_edit_pulled_earlier_in_the_same_sync_also_counts(tmp_path: Path, clock: _Clock) -> None:
    """A third device's newer edit, arriving in the same pull, also beats the delete."""

    here, e_here, there, e_there, remote = _shared_record(tmp_path, clock)
    third = _Store()
    e_third = SyncEngine(third, e_here.vault, device="third", data_dir=tmp_path / "third")
    e_third.pull(remote)

    clock.now = 2_000
    there.delete_record("n1")
    e_there.commit("delete", ["n1"])
    e_there.push(remote)

    clock.now = 3_000
    third.put_record("n1", {"text": "third edit"})
    e_third.commit("edit", ["n1"])
    e_third.push(remote)

    _pulled, conflicts = e_here.pull(remote)

    # Either order of the two commits ends with the newer edit: applied first,
    # it beats the delete (and says so); applied second, it restores the record.
    assert here.get_record("n1") == {"text": "third edit"}
    assert [c.field for c in conflicts] in ([], [TOMBSTONE_CONFLICT_FIELD])


def test_a_tombstone_for_a_record_already_gone_is_quiet(tmp_path: Path, clock: _Clock) -> None:
    here, e_here, there, e_there, remote = _shared_record(tmp_path, clock)

    clock.now = 2_000
    here.delete_record("n1")
    e_here.commit("delete here", ["n1"])
    clock.now = 3_000
    here.put_record("n1", {"text": "brief"})
    e_here.commit("re-add", ["n1"])
    here.delete_record("n1")  # gone again, not yet committed

    clock.now = 1_500
    there.delete_record("n1")
    e_there.commit("delete", ["n1"])
    e_there.push(remote)

    _pulled, conflicts = e_here.pull(remote)
    assert here.get_record("n1") is None
    assert conflicts == []
