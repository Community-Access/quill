"""Exercise My Notes with a real temporary store and synthetic controls."""

from types import SimpleNamespace
from unittest.mock import Mock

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
