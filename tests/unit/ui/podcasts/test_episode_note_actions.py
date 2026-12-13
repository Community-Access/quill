"""Exercise My Notes with a real temporary store and synthetic controls."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.core.podcasts import episode_notes as store
from quill.ui.podcasts.episode_notes_dialog import EpisodeNotesDialog


@pytest.fixture
def notes(tmp_path, monkeypatch):
    path = tmp_path / "notes.json"
    monkeypatch.setattr(store, "episode_notes_path", lambda: path)
    rows = [store.EpisodeNote(str(i), "show", "ep", i * 1000, f"Note {i}", "") for i in range(30)]
    store.save_episode_notes(rows)
    panel = EpisodeNotesDialog.__new__(EpisodeNotesDialog)
    panel._show_id, panel._episode_guid = "show", "ep"
    panel._show_title, panel._episode_title, panel._audio_url = "Cast", "Talk", ""
    panel._notes = rows
    panel._on_delete = store.delete_episode_note
    panel._announce = Mock()
    panel._list = Mock()
    panel._list.GetSelection.return_value = 13
    panel.dialog = Mock()
    panel._wx = wx
    confirm = Mock(return_value=wx.YES)
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", confirm)
    return panel, confirm, path


@pytest.mark.parametrize("answer", [wx.NO, wx.CANCEL])
def test_only_explicit_yes_deletes(notes, answer):
    panel, confirm, path = notes
    confirm.return_value = answer
    before = path.read_bytes()
    panel._on_delete_click(None)
    assert path.read_bytes() == before
    assert confirm.call_args.args[2] & wx.NO_DEFAULT
    assert "13 seconds" in confirm.call_args.args[0]
    panel._list.Clear.assert_not_called()
    panel._list.SetFocus.assert_called_once()


@pytest.mark.parametrize("row,neighbor", [(13, 14), (29, 28)])
def test_selects_neighbor_after_confirmed_delete(notes, row, neighbor):
    panel, confirm, _ = notes
    panel._list.GetSelection.return_value = row
    panel._on_delete_click(None)
    confirm.assert_called_once()
    remaining = store.load_episode_notes()
    assert len(remaining) == 29 and all(n.note_id != str(row) for n in remaining)
    selection = panel._list.SetSelection.call_args.args[0]
    assert panel._notes[selection].note_id == str(neighbor)
    panel._list.SetFocus.assert_called_once()


def test_last_note_leaves_no_stale_jump(notes):
    panel, _, _ = notes
    panel._notes = panel._notes[:1]
    store.save_episode_notes(panel._notes)
    panel._list.GetSelection.return_value = 0
    panel._on_delete_click(None)
    panel._on_jump(None)
    assert not panel._notes and not store.load_episode_notes()
    panel.dialog.EndModal.assert_not_called()
    panel._list.SetFocus.assert_called_once()


@pytest.mark.parametrize("data", [b"unreadable", b'{"wrong":"shape"}'])
def test_damaged_store_is_preserved_if_it_changes_while_dialog_open(notes, data):
    panel, _, path = notes
    path.write_bytes(data)
    panel._on_delete_click(None)
    assert path.read_bytes() == data
    assert panel._announce.call_args.args[0].startswith("Could not delete")
    panel._list.Clear.assert_not_called()


def test_failed_save_keeps_existing_selection_and_file(notes, monkeypatch):
    panel, _, path = notes
    before = path.read_bytes()
    monkeypatch.setattr(store, "write_json_atomic", Mock(side_effect=OSError("busy")))
    panel._on_delete_click(None)
    assert path.read_bytes() == before
    panel._list.Clear.assert_not_called()
    panel._list.SetFocus.assert_called_once()
    assert panel._announce.call_args.args[0].startswith("Could not delete")


@pytest.mark.parametrize(
    "opened,written", [(False, False), (True, False), (True, True), (True, RuntimeError("busy"))]
)
def test_copy_reports_only_confirmed_clipboard_writes(notes, opened, written):
    panel, _, _ = notes
    clipboard = Mock()
    clipboard.Open.return_value = opened
    if isinstance(written, Exception):
        clipboard.SetData.side_effect = written
    else:
        clipboard.SetData.return_value = written
    panel._wx = SimpleNamespace(TheClipboard=clipboard, TextDataObject=str)
    panel._on_copy_click(None)
    assert clipboard.Close.call_count == int(opened)
    assert clipboard.SetData.call_count == int(opened)
    if opened:
        assert "Note 13" in clipboard.SetData.call_args.args[0]
    message = panel._announce.call_args.args[0]
    assert ("Note copied" in message) == (written is True)


def test_duplicate_id_cannot_remove_two_notes(notes):
    panel, _, path = notes
    store.save_episode_notes([*panel._notes, panel._notes[13]])
    before = path.read_bytes()
    panel._on_delete_click(None)
    assert path.read_bytes() == before
    panel._list.Clear.assert_not_called()
    assert panel._announce.call_args.args[0].startswith("Could not delete")


def test_confirmed_delete_keeps_another_episodes_newer_fields(notes):
    import json

    panel, _, path = notes
    other = {**panel._notes[0].to_dict(), "episode_guid": "another", "note_id": "new", "extra": 2}
    path.write_text(
        json.dumps([*json.loads(path.read_text(encoding="utf-8")), other]), encoding="utf-8"
    )
    panel._on_delete_click(None)
    assert json.loads(path.read_text(encoding="utf-8"))[-1] == other
    assert len(panel._notes) == 29


@pytest.mark.parametrize("command", ["player", "manager"])
@pytest.mark.parametrize("failure", ["damaged", "write"])
def test_add_reports_failed_save_without_overwriting_existing_notes(
    notes, monkeypatch, command, failure
):
    from quill.ui.main_frame_podcasts import PodcastsMixin
    from quill.ui.podcasts.manager_verbs import ManagerVerbsMixin

    _, _, path = notes
    if failure == "damaged":
        path.write_bytes(b"[{")
    else:
        monkeypatch.setattr(store, "write_json_atomic", Mock(side_effect=OSError("busy")))
    before = path.read_bytes()
    player = SimpleNamespace(
        state=SimpleNamespace(show_id="show", episode_guid="ep"), position_ms=lambda: 2000
    )
    host = SimpleNamespace(_controller=player, _podcast_controller=player, _announce=Mock())
    if command == "player":
        entry = MagicMock()
        dialog = entry.return_value.__enter__.return_value
        dialog.ShowModal.return_value = wx.ID_OK
        dialog.GetValue.return_value = "new note"
        host._wx = SimpleNamespace(TextEntryDialog=entry, ID_OK=wx.ID_OK)
        host.frame = Mock()
        PodcastsMixin.add_podcast_note(host)
    else:
        assert ManagerVerbsMixin.add_note_for_playing_episode(host, "new note") is False
    host._announce.assert_called_once()
    assert host._announce.call_args.args[0].startswith("Could not save the note")
    assert path.read_bytes() == before


def test_now_playing_busy_store_keeps_draft_for_retry(notes):
    from quill.ui.podcasts.now_playing_window import NowPlayingWindow

    _, _, path = notes
    before = path.read_bytes()
    draft = Mock(GetValue=lambda: "episode draft")
    window = SimpleNamespace(_note_key=("show", "ep"), _note=draft, _host=Mock())
    with store._exclusive(path):
        assert not NowPlayingWindow._save_note(window)
    window._host._announce.assert_called_once_with("Your note could not be saved.")
    assert path.read_bytes() == before
    draft.SetValue.assert_not_called()
    draft.ChangeValue.assert_not_called()
    assert NowPlayingWindow._save_note(window)
    assert (
        store.episode_level_note(store.load_episode_notes(), "show", "ep").text == "episode draft"
    )
