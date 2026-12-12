"""Drive Radio's Export as M3U command with only the file picker simulated."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.core import storage
from quill.core.radio.local_media import LocalMediaLibrary
from quill.core.radio.local_media_files import read_playlist_file
from quill.ui import outcome_report
from quill.ui.radio.local_media_manage import export_playlist


@pytest.fixture
def export(monkeypatch, tmp_path):
    library = LocalMediaLibrary()
    playlist = library.add_playlist("Favorites")
    playlist.items.append(playlist.make_item(tmp_path / "Café.mp3", title="Café"))
    said = []
    host = SimpleNamespace(
        _local_media_library=library,
        _announce=said.append,
        _show_modal_dialog=lambda dialog, label: wx.ID_OK,
    )
    dialog = MagicMock()
    monkeypatch.setattr(wx, "FileDialog", dialog)
    outcome = Mock()
    monkeypatch.setattr(outcome_report, "keep_outcome", outcome)

    def save(path: Path) -> bool:
        dialog.return_value.__enter__.return_value.GetPath.return_value = str(path)
        return export_playlist(host, playlist.id)

    return save, playlist, said, outcome


@pytest.mark.parametrize("field", ["path", "title"])
def test_legacy_export_refuses_loss_then_m3u8_preserves_names(export, tmp_path, field):
    save, playlist, said, outcome = export
    item = playlist.items[0]
    setattr(item, field, str(tmp_path / "東京.mp3") if field == "path" else "Ω 🎵")
    legacy = tmp_path / "favorites.m3u"
    legacy.write_bytes(b"my old list")
    assert not save(legacy)
    assert legacy.read_bytes() == b"my old list"
    assert "M3U8" in said[-1]
    outcome.assert_not_called()
    target = legacy.with_suffix(".m3u8")
    assert not target.exists()
    assert save(target)
    entries, skipped = read_playlist_file(target)
    assert skipped == 0
    assert Path(entries[0].path) == Path(item.path)
    assert entries[0].title == item.title
    outcome.assert_called_once()


def test_legacy_export_keeps_supported_characters(export, tmp_path):
    save, _, _, _ = export
    target = tmp_path / "music.m3u"
    assert save(target)
    assert b"Caf\xe9.mp3" in target.read_bytes()


def test_export_failure_preserves_previous_playlist(export, monkeypatch, tmp_path):
    save, _, said, outcome = export
    target = tmp_path / "music.m3u8"
    target.write_bytes(b"earlier playlist")
    monkeypatch.setattr(storage, "_atomic_replace", Mock(side_effect=OSError("disk busy")))
    assert not save(target)
    assert target.read_bytes() == b"earlier playlist"
    assert "could not be saved" in said[-1]
    outcome.assert_not_called()
    assert list(tmp_path.iterdir()) == [target]
