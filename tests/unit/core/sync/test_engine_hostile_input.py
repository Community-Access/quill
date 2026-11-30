"""The sync engine survives long histories, torn logs and hostile names (review #2489)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.sync.engine import SyncEngine
from quill.core.sync.protocol import Commit, ManifestEntry
from quill.core.sync.transports import FolderTransport


def _bare_engine(tmp_path: Path) -> SyncEngine:
    engine = SyncEngine.__new__(SyncEngine)
    engine.data_dir = tmp_path
    (tmp_path / "sync").mkdir()
    engine.log_path = tmp_path / "sync" / "log.jsonl"
    return engine


def test_order_commits_handles_a_very_long_chain(tmp_path: Path) -> None:
    transport = FolderTransport(tmp_path / "remote")
    count = 1500
    ids = [f"c{n:05d}" for n in range(count)]
    for n, cid in enumerate(ids):
        commit = Commit(cid, ids[n - 1] if n else None, "", 0, "d")
        # plain writes: the fsync in write_commit would only slow the test
        (transport.root / "commits" / f"{cid}.json").write_text(
            json.dumps(commit.to_dict()), encoding="utf-8"
        )
    ordered = _bare_engine(tmp_path)._order_commits(transport, set(ids))  # noqa: SLF001
    assert ordered == ids


def test_order_commits_survives_a_parent_cycle(tmp_path: Path) -> None:
    transport = FolderTransport(tmp_path / "remote")
    transport.write_commit(Commit("a", "b", "", 0, "d"))
    transport.write_commit(Commit("b", "a", "", 0, "d"))
    ordered = _bare_engine(tmp_path)._order_commits(transport, {"a", "b"})  # noqa: SLF001
    assert sorted(ordered) == ["a", "b"]


def test_torn_log_line_is_skipped(tmp_path: Path) -> None:
    engine = _bare_engine(tmp_path)
    engine._append_log(Commit("one", None, "", 0, "d"))  # noqa: SLF001
    with engine.log_path.open("a", encoding="utf-8") as handle:
        handle.write('{"commit_id": "tw')
    assert [c.commit_id for c in engine._read_log()] == ["one"]  # noqa: SLF001


def test_manifest_entry_ignores_unknown_keys() -> None:
    entry = ManifestEntry.from_dict({
        "entity_id": "e",
        "entity_type": "t",
        "tombstone": False,
        "blob_hash": "h",
        "wrapped_dek": "w",
        "from_the_future": 1,
    })
    assert entry.entity_id == "e"


@pytest.mark.parametrize("name", ["../x", "..\\x", "a/b", "short", "G" * 64])
def test_folder_transport_refuses_a_hostile_object_name(tmp_path: Path, name: str) -> None:
    transport = FolderTransport(tmp_path / "remote")
    assert transport.has_object(name) is False
    with pytest.raises(ValueError):
        transport.read_object(name)
    with pytest.raises(ValueError):
        transport.write_object(name, b"x")


def test_folder_transport_refuses_a_hostile_commit_id(tmp_path: Path) -> None:
    transport = FolderTransport(tmp_path / "remote")
    assert transport.has_commit("../../evil") is False
    assert transport.read_commit("../../evil") is None


def test_marker_is_written_only_after_the_commit(tmp_path: Path) -> None:
    from quill.core.sync import places

    marker = tmp_path / "sync" / "last-commit.hash"
    engine = SimpleNamespace(
        data_dir=tmp_path, store=SimpleNamespace(get_record=lambda _e: {"a": 1})
    )
    assert places._has_changed(engine, ["x"]) is True  # noqa: SLF001
    assert not marker.exists()
    places._mark_committed(engine, ["x"])  # noqa: SLF001
    assert places._has_changed(engine, ["x"]) is False  # noqa: SLF001
