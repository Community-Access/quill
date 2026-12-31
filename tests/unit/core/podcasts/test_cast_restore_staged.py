"""Ordinary restore failures should leave the original Cast profile available."""

import json
import zipfile
from pathlib import Path

import pytest

from quill.core.podcasts import backup


@pytest.fixture
def copies(tmp_path):
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    names = ["podcasts_library.json", "podcast_history.json", "podcast_episode_notes.json"]
    for name in names:
        (before / name).write_text("[]" if "notes" in name else "{}", encoding="utf-8")
    (after / names[0]).write_bytes(b'{"shows": []}')
    (after / names[2]).write_bytes(b'[{"text": "current"}]')
    return before, after, tmp_path / "copy.qcbackup"


def snapshot(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


@pytest.mark.parametrize("bad", ["{", "null", "true"])
def test_damaged_last_file_leaves_earlier_files_untouched(copies, bad):
    before, after, archive = copies
    original = snapshot(after)
    (before / "podcast_episode_notes.json").write_text(bad, encoding="utf-8")
    backup.create_backup(before, archive)
    with pytest.raises(backup.CastBackupError):
        backup.restore_backup(archive, after)
    assert snapshot(after) == original


def test_late_disk_error_restores_existing_and_removes_new_files(copies, monkeypatch):
    before, after, archive = copies
    original = snapshot(after)
    backup.create_backup(before, archive)
    write = backup.write_bytes_atomic

    def fail_last(path, data):
        if path.name == "podcast_episode_notes.json":
            raise OSError("drive full")
        write(path, data)

    monkeypatch.setattr(backup, "write_bytes_atomic", fail_last)
    with pytest.raises(backup.CastBackupError, match="drive full"):
        backup.restore_backup(archive, after)
    assert snapshot(after) == original


def test_episode_audio_is_copied_in_chunks(copies, monkeypatch, tmp_path):
    before, after, archive = copies
    source, target = tmp_path / "media", tmp_path / "downloads"
    source.mkdir()
    sample = bytes(range(253))
    (source / "lecture.mp3").write_bytes(sample)
    backup.create_backup(before, archive, include_episodes=True, downloads_dir=source)
    read = zipfile.ZipFile.read

    def settings_only(self, member, *args, **kwargs):
        name = member if isinstance(member, str) else member.filename
        assert not name.startswith("episodes/")
        return read(self, member, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "read", settings_only)
    result = backup.restore_backup(archive, after, downloads_dir=target)
    assert result.episodes == ("lecture.mp3",)
    assert (target / "lecture.mp3").read_bytes() == sample


@pytest.mark.parametrize("field,value", [("shows", "many"), ("episodes", -1), ("data_files", None)])
def test_damaged_counts_never_reach_the_restore_prompt(tmp_path: Path, field, value):
    archive = tmp_path / "copy.qcbackup"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(
            "quill-cast-backup.json", json.dumps({"app": "quill-cast", "schema": 1, field: value})
        )
    with pytest.raises(backup.CastBackupError):
        backup.read_manifest(archive)


@pytest.mark.parametrize("raw", ["[]", '{"shows":null}'])
def test_malformed_library_cannot_be_restored_as_empty(copies, raw):
    before, after, archive = copies
    (before / "podcasts_library.json").write_text(raw, encoding="utf-8")
    original = snapshot(after)
    backup.create_backup(before, archive)
    with pytest.raises(backup.CastBackupError):
        backup.restore_backup(archive, after)
    assert snapshot(after) == original


def test_sibling_write_survives_failed_restore_with_original_available(copies, monkeypatch):
    before, after, archive = copies
    current = after / "podcasts_library.json"
    original = current.read_bytes()
    backup.create_backup(before, archive)
    write = backup.write_bytes_atomic

    def concurrent_edit(path, data):
        if path.name == "podcast_history.json":
            write(current, b'{"shows": [], "updated":true}')
            raise OSError("busy")
        write(path, data)

    monkeypatch.setattr(backup, "write_bytes_atomic", concurrent_edit)
    with pytest.raises(backup.CastBackupError, match="recovery copies") as error:
        backup.restore_backup(archive, after)
    assert json.loads(current.read_bytes())["updated"]
    (folder,) = after.glob(".cast-restore-*")
    assert str(folder) in str(error.value)
    assert (folder / "old-podcasts_library.json").read_bytes() == original


def test_restore_command_defaults_to_no_before_stopping_playback(copies, monkeypatch):
    from unittest.mock import MagicMock

    import wx

    from quill.ui.podcasts import backup_ui

    before, _, archive = copies
    backup.create_backup(before, archive)
    chooser = MagicMock()
    chooser.return_value.__enter__.return_value.GetPath.return_value = str(archive)
    monkeypatch.setattr(wx, "FileDialog", chooser)
    frame = MagicMock()
    frame._show_modal_dialog.return_value = wx.ID_OK
    frame._show_message_box.return_value = wx.NO
    stop = MagicMock()
    monkeypatch.setattr(backup_ui, "_stop_playback", stop)
    backup_ui.restore_cast_data(frame)
    frame._show_message_box.assert_called_once()
    assert frame._show_message_box.call_args.args[2] & wx.NO_DEFAULT
    stop.assert_not_called()
    frame._set_status.assert_not_called()


def test_guarded_shared_library_restore_fails_closed_before_writes(copies):
    before, after, archive = copies
    ordinary = snapshot(after)
    (before / "podcasts_library.json").write_text(
        json.dumps({
            "shows": [{"public_collection_only": True, "feed_url": "https://example.org/rss"}]
        }),
        encoding="utf-8",
    )
    backup.create_backup(before, archive)
    with pytest.raises(backup.CastBackupError, match="guarded collection"):
        backup.restore_backup(archive, after)
    assert snapshot(after) == ordinary
