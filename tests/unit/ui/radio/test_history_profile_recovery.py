"""Radio startup must not turn a read failure into a profile reset (#2800)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import settings_recovery
from quill.core.radio import history, history_store
from quill.ui.radio import history_save


@pytest.fixture(autouse=True)
def _fresh_launch(tmp_path, monkeypatch):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    settings_recovery._forget()
    yield
    settings_recovery._forget()


def test_read_failure_protects_both_queued_and_shutdown_saves(tmp_path, monkeypatch):
    path = tmp_path / "radio_history.json"
    original = b'{"volume_percent": 37, "share_play_counts": false}'
    path.write_bytes(original)
    open_file = Path.open

    def locked(self, *args, **kwargs):
        if self == path:
            raise PermissionError("profile is locked")
        return open_file(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", locked)
        record = history.load_history(tmp_path)
    assert record.volume_percent == -1
    assert not record.share_play_counts
    said = []
    coordinator = history_save.RadioHistorySaveCoordinator(
        said.append, dispatch=lambda call: call()
    )
    host = SimpleNamespace(_radio_history=record, _radio_history_save_coordinator=coordinator)
    try:
        assert history_save.save_history_async(host)
        assert not coordinator.flush(3)
    finally:
        history_save.close_history_writer(host)
    assert said
    assert path.read_bytes() == original
    assert not history_save.save_history_async(host)
    assert path.read_bytes() == original
    # A later successful load permits a normal save without unblocking stale defaults.
    reloaded = history.load_history(tmp_path)
    reloaded.resume_on_launch = True
    history.save_history(tmp_path, reloaded)
    with pytest.raises(OSError):
        history.save_history(tmp_path, record)
    assert history.load_history(tmp_path).resume_on_launch
    assert not history.load_history(tmp_path).share_play_counts


@pytest.mark.parametrize("original", [b'{"stations": [', b"\xff", b"[]", b"null"])
def test_invalid_profile_is_kept_byte_for_byte_before_repair(tmp_path, original):
    path = tmp_path / "radio_history.json"
    path.write_bytes(original)
    record = history.load_history(tmp_path)
    assert path.read_bytes() == original
    (kept,) = tmp_path.glob("*.damaged-*")
    assert kept.read_bytes() == original
    assert kept.name in settings_recovery.take_notice("Quill Radio")
    record.volume_percent = 29
    history.save_history(tmp_path, record)
    record.volume_percent = 39
    history.save_history(tmp_path, record)
    assert history.load_history(tmp_path).volume_percent == 39
    assert kept.read_bytes() == original
    assert "_recovery" not in json.loads(path.read_bytes())
    assert set(json.loads(path.read_bytes())) == set(history_store.snapshot_history(record))


@pytest.mark.parametrize("original", [b'{"stations": [', b'{"volume_percent": Infinity}'])
def test_queued_repair_cannot_overwrite_a_restored_profile(tmp_path, original):
    path = tmp_path / "radio_history.json"
    path.write_bytes(original)
    snapshot = history_store.ticketed_snapshot(tmp_path, history.load_history(tmp_path))
    restored = b'{"share_play_counts": false, "volume_percent": 48}'
    path.write_bytes(restored)
    with pytest.raises(OSError):
        history_store.save_history_snapshot(tmp_path, snapshot)
    assert path.read_bytes() == restored


def test_failed_recovery_copy_keeps_the_only_copy_in_place(tmp_path, monkeypatch):
    path = tmp_path / "radio_history.json"
    original = b'{"stations": ['
    path.write_bytes(original)
    monkeypatch.setattr(settings_recovery, "keep_damaged", lambda *_a, **_k: None)
    record = history.load_history(tmp_path)
    with pytest.raises(OSError):
        history.save_history(tmp_path, record)
    assert path.read_bytes() == original


def test_no_profile_is_a_writable_first_run(tmp_path):
    record = history.load_history(tmp_path)
    record.volume_percent = 38
    history.save_history(tmp_path, record)
    assert history.load_history(tmp_path).volume_percent == 38
    assert not settings_recovery.take_notice("Quill Radio")


def test_an_earlier_copy_does_not_authorize_a_different_damaged_file(tmp_path):
    path = tmp_path / "radio_history.json"
    path.write_bytes(b'{"volume_percent":')
    history.load_history(tmp_path)
    # The family's recovery copy is cached once per profile per launch.
    second = b'{"stations": ['
    path.write_bytes(second)
    record = history.load_history(tmp_path)
    with pytest.raises(OSError):
        history.save_history(tmp_path, record)
    assert path.read_bytes() == second
