"""Radio Restore must explain an unreadable backup before asking to overwrite."""

import json
import zipfile
from unittest.mock import MagicMock

import pytest
import wx

from quill.core.radio import backup
from quill.ui.radio import backup_ui


def choose(monkeypatch, path):
    frame = MagicMock()
    frame._show_modal_dialog.return_value = wx.ID_OK
    chooser = MagicMock()
    chooser.return_value.__enter__.return_value.GetPath.return_value = str(path)
    monkeypatch.setattr(wx, "FileDialog", chooser)
    backup_ui.restore_radio_data(frame)
    frame._show_message_box.assert_called_once()
    message, _, style = frame._show_message_box.call_args.args
    assert "backup" in message.lower()
    assert style & wx.ICON_ERROR
    assert not style & wx.YES_NO
    frame._set_status.assert_not_called()


@pytest.mark.parametrize(
    "field, value",
    [
        ("recordings", "unknown"),
        ("recordings", -1),
        ("recordings", True),
        ("recordings", 1.5),
        ("data_files", None),
        ("data_files", "stations"),
        ("incomplete", 5),
        ("incomplete", [None]),
        ("schema", True),
    ],
)
def test_bad_manifest_stops_before_confirmation_and_restore(tmp_path, monkeypatch, field, value):
    path = tmp_path / "copy.qrbackup"
    favorites = tmp_path / "radio_favorites.json"
    favorites.write_bytes(b"current")
    raw = {"app": "quill-radio", "schema": 1, field: value}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("quill-radio-backup.json", json.dumps(raw))
        archive.writestr("data/radio_favorites.json", b"earlier")
    choose(monkeypatch, path)
    with pytest.raises(backup.RadioBackupError):
        backup.restore_backup(path, tmp_path)
    assert favorites.read_bytes() == b"current"


def test_file_removed_after_selection(tmp_path, monkeypatch):
    choose(monkeypatch, tmp_path / "missing.qrbackup")


@pytest.mark.parametrize("error", [NotImplementedError, RuntimeError])
def test_unavailable_archive_reader_gets_a_backup_message(tmp_path, monkeypatch, error):
    path = tmp_path / "copy.qrbackup"
    with zipfile.ZipFile(path, "w"):
        pass
    monkeypatch.setattr(zipfile.ZipFile, "read", MagicMock(side_effect=error))
    choose(monkeypatch, path)
    with pytest.raises(backup.RadioBackupError):
        backup.restore_backup(path, tmp_path)
