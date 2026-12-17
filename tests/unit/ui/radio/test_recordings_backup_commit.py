"""Radio's Back Up command must retain a usable previous backup until read-back."""

from __future__ import annotations

import os
import queue
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import wx

from quill.core.radio import backup
from quill.ui.radio import backup_ui


def _profile(data):
    (data / "radio_favorites.json").write_text('{"favorites": ["News"]}', encoding="utf-8")
    recordings = data / "recordings"
    recordings.mkdir()
    (recordings / "news.mp3").write_bytes(b"synthetic episode")
    return recordings


@pytest.mark.parametrize("fail", [False, True])
def test_backup_with_recordings_from_station_menu(
    quill_data_dir, tmp_path, monkeypatch, wx_call_after, fail
):
    folder = _profile(quill_data_dir)
    # A valid file from a legacy drive with a timestamp before the ZIP epoch.
    os.utime(folder / "news.mp3", (86400, 86400))
    target = tmp_path / "old.qrbackup"
    backup.create_backup(quill_data_dir, target)
    prior = target.read_bytes()
    window = MagicMock()
    window._app_version = "test"
    window._show_message_box.return_value = wx.YES
    window._show_modal_dialog.return_value = wx.ID_OK
    dlg = MagicMock()
    dlg.__enter__.return_value.GetPath.return_value = str(target)
    monkeypatch.setattr(wx, "FileDialog", lambda *a, **kw: dlg)
    monkeypatch.setattr(backup_ui, "_recordings_dir", lambda frame: folder)
    results = queue.Queue()
    wx_call_after()
    monkeypatch.setattr(backup_ui, "_backup_done", lambda frame, report: results.put(report))
    monkeypatch.setattr(backup_ui, "_backup_failed", lambda frame, reason: results.put(reason))
    if fail:

        def refuse(path, payloads):
            assert target.read_bytes() == prior
            raise backup.RadioBackupError("read-back failed")

        monkeypatch.setattr(backup, "_verify", refuse)
    backup_ui.back_up_radio_data(window)
    result = results.get(timeout=15)
    if fail:
        assert "read-back failed" in str(result)
        assert target.read_bytes() == prior
        assert backup.read_manifest(target).recordings == 0
    else:
        assert isinstance(result, backup.BackupReport), result
        assert result.recordings == ("news.mp3",)
        restored = tmp_path / "restored"
        backup.restore_backup(target, restored, recordings_dir=restored / "audio")
        assert (restored / "audio" / "news.mp3").read_bytes() == b"synthetic episode"
        assert (restored / "radio_favorites.json").read_bytes() == (
            quill_data_dir / "radio_favorites.json"
        ).read_bytes()
    assert not list(tmp_path.glob("*.part.qrbackup"))


@pytest.mark.parametrize("error", [OSError, ValueError])
@pytest.mark.parametrize("existing", [False, True])
def test_write_failure_never_destroys_the_previous_archive(
    tmp_path: Path, monkeypatch, error, existing
):
    folder = _profile(tmp_path)
    dest = tmp_path / "daily.qrbackup"
    if existing:
        backup.create_backup(tmp_path, dest)
    before = dest.read_bytes() if existing else None

    def interrupted(*args, **kwargs):
        raise error("cannot write recording")

    monkeypatch.setattr(backup, "copy_recording", interrupted)
    with pytest.raises(backup.RadioBackupError, match="cannot write recording"):
        backup.create_backup_report(tmp_path, dest, recordings_dir=folder, include_recordings=True)
    if existing:
        assert dest.read_bytes() == before
    else:
        assert not dest.exists()
    assert not list(tmp_path.glob("*.part.qrbackup"))


def test_locked_destination_keeps_existing_backup(tmp_path, monkeypatch):
    folder = _profile(tmp_path)
    target = tmp_path / "daily.qrbackup"
    backup.create_backup(tmp_path, target)
    prior = target.read_bytes()
    replace = os.replace

    def locked(source, destination, **kwargs):
        if destination == target:
            raise PermissionError("archive in use")
        return replace(source, destination, **kwargs)

    monkeypatch.setattr(os, "replace", locked)
    with pytest.raises(backup.RadioBackupError, match="archive in use"):
        backup.create_backup_report(
            tmp_path, target, recordings_dir=folder, include_recordings=True
        )
    assert target.read_bytes() == prior
    assert not list(tmp_path.glob("*.part.qrbackup"))
