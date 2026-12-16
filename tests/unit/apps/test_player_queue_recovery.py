"""Do not lose a listener's original Up Next when a load fails."""

from __future__ import annotations

import pytest

from quill.core import persistence_outcome, storage
from quill.core.media.up_next import FILE_NAME, UpNextEntry, load_up_next, save_up_next
from quill.core.media.up_next_storage import QueueNotSaved
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import queue

A = UpNextEntry("A.mp3", "A")
B = UpNextEntry("B.mp3", "B")


@pytest.mark.parametrize(
    "original",
    [
        b'{"entries":[{"path":"old.mp3"}',
        b"\xff\xfe\x00",
        b'{"entries":"unreadable"}',
        b'{"entries":[{"path":"A.mp3"},"broken"]}',
    ],
)
def test_next_save_preserves_bytes_and_existing_backups(tmp_path, original):
    path = tmp_path / FILE_NAME
    path.write_bytes(original)
    first = tmp_path / (FILE_NAME + ".bad-1")
    first.write_bytes(b"earlier")
    entries, warning = load_up_next(tmp_path)
    assert warning or entries == [A]
    assert path.read_bytes() == original
    backup = save_up_next(tmp_path, [B], failed_at_launch=bool(warning))
    assert backup == tmp_path / (FILE_NAME + ".bad-2")
    assert backup.read_bytes() == original and first.read_bytes() == b"earlier"
    assert load_up_next(tmp_path) == ([B], "")
    assert save_up_next(tmp_path, [B, A]) is None
    assert load_up_next(tmp_path) == ([B, A], "")
    assert len(list(tmp_path.glob("*.bad-*"))) == 2


def test_future_format_and_temporary_locks_stay_in_place(tmp_path, monkeypatch):
    path = tmp_path / FILE_NAME
    original = b'{"version":42,"entries":[]}'
    path.write_bytes(original)
    with pytest.raises(QueueNotSaved):
        save_up_next(tmp_path, [B])
    assert path.read_bytes() == original
    path.write_bytes(b'{"entries":[{"path":"A.mp3"}]}')
    with monkeypatch.context() as m:

        def locked(*args):
            raise storage.StoreUnreadableError("locked")

        m.setattr(storage, "read_json_strict", locked)
        assert load_up_next(tmp_path)[1]
        with pytest.raises(QueueNotSaved):
            save_up_next(tmp_path, [B])
    with pytest.raises(QueueNotSaved, match="restart"):
        save_up_next(tmp_path, [B], failed_at_launch=True)
    assert load_up_next(tmp_path) == ([A], "")
    assert not list(tmp_path.glob("*.bad-*"))


def test_failed_backup_blocks_save_and_retry_protects_current_changes(
    host, quill_data_dir, monkeypatch
):
    path = quill_data_dir / FILE_NAME
    path.write_bytes(b"damaged")
    host._queue_read_failed = bool(load_up_next(quill_data_dir)[1])
    outcomes = []
    unsubscribe = persistence_outcome.subscribe(outcomes.append)
    try:
        with monkeypatch.context() as m:
            m.setattr(storage, "quarantine_damaged", lambda _: None)
            queue(host, 0)
            retry = next(e.retry for e in outcomes if e.path == path and not e.ok)
            assert any("recovery copy" in message for message in host.said)
            queue(host, 1)
            with pytest.raises(QueueNotSaved):
                retry()
            assert path.read_bytes() == b"damaged"
            assert not any(e.ok for e in outcomes if e.path == path)
        retry()  # A retry of the first failure must save both edits.
        assert outcomes[-1].ok
        assert [entry.title for entry in load_up_next(quill_data_dir)[0]] == ["A", "B"]
        assert (quill_data_dir / (FILE_NAME + ".bad-1")).read_bytes() == b"damaged"
        assert any(".bad-1" in message for message in host.said)
        assert not host._queue_read_failed
    finally:
        unsubscribe()
