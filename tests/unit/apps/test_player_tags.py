"""Use the Player's file, keyboard, transport and actual tag writer entry points."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.player_close import on_player_close
from quill.core.media import player_edits as disk
from quill.core.media.player_playlist import track_item
from quill.core.media.player_tags import inspect_tracks, save_selection
from quill.core.speech.audio_tag_patch import FIELDS, patch_copy, read_fields
from quill.ui.media import player_info_dialog
from quill.ui.media import player_tags_dialog as editor
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press
from tests.unit.apps.test_player_resume_policy import _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.core.speech.test_audio_tags import silent_mp3 as silent_mp3


def _submit(name, job, *, on_success, on_failure, safe_to_cancel=True):
    try:
        result = job()
    except Exception as error:
        on_failure(name, error)
    else:
        on_success(name, result)


@pytest.fixture
def editing(listening, silent_mp3, monkeypatch):
    app = listening
    app.frame = Mock()
    app._wx = wx
    app._task_manager = SimpleNamespace(submit=_submit)
    app._now_playing.GetValue.return_value = "First"
    assert app._open_launch_arguments([str(silent_mp3)])
    _loaded(app, 30000)
    app._show_message_box = Mock()
    app._show_report = Mock()
    app.reply = wx.ID_OK
    app.info_reply = wx.ID_EDIT
    app.changed = {"title": "Updated"}
    app.opened = []

    class Dialog:
        def __init__(self, parent, selection, host):
            self.edits = app.changed
            app.selection = selection

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

    def show(dialog, title):
        app.opened.append(title)
        return app.info_reply if title == "File Info" else app.reply

    app.info = Mock()
    monkeypatch.setattr(player_info_dialog, "PlayerInfoDialog", app.info)
    monkeypatch.setattr(editor, "PlayerTagsDialog", Dialog)
    app._show_modal_dialog = show
    return app


def test_file_info_edits_current_and_cancel_leaves_tags(editing, silent_mp3):
    app = editing
    app._on_file_info()
    assert app.info.call_args.kwargs["edit_tags"]
    assert app.opened == ["File Info", "Edit Player Tags"]
    app.info.return_value.close.assert_called_once()
    assert read_fields(silent_mp3).get("title") == "Updated"
    app.changed = {"title": "Cancelled"}
    app.reply = wx.ID_CANCEL
    before = silent_mp3.read_bytes()
    app._on_file_info()
    assert before == silent_mp3.read_bytes() and not app._editing_tags


def test_keyboard_batch_and_list_info_keep_other_files(editing, silent_mp3):
    app = editing
    second = silent_mp3.with_name("Second.mp3")
    second.write_bytes(silent_mp3.read_bytes())
    patch_copy(second, {"title": "Other"})
    app._playlist = [track_item(p) for p in (silent_mp3, second, second)]
    app._playlist_index = 0
    app._refresh_playlist()
    app._playlist_view.select_rows([0, 1, 2])
    app.changed = {"artist": "Voices"}
    press(app, "E", ctrl=True, shift=True)
    assert len(app.selection.files) == 2 and app.selection.mixed == {"title"}
    assert read_fields(silent_mp3).values == {"artist": "Voices"}
    assert read_fields(second).values == {"artist": "Voices", "title": "Other"}
    app.changed = {"title": "Selected"}
    app._playlist_view.select_rows([1])
    app._on_row_file_info()
    assert (
        read_fields(second).get("title") == "Selected"
        and read_fields(silent_mp3).get("title") == ""
    )


def test_batch_requires_apply_even_when_edited_and_can_clear(silent_mp3):
    panel = editor.PlayerTagFields.__new__(editor.PlayerTagFields)
    panel._fields = FIELDS
    panel.controls = {f.key: Mock() for f in FIELDS}
    panel.totals = {"track": Mock()}
    panel.apply_checks = {f.key: Mock() for f in FIELDS}
    for key, control in panel.controls.items():
        control.GetValue.return_value = "Other value"
        panel.apply_checks[key].GetValue.return_value = False
    panel.totals["track"].GetValue.return_value = ""
    assert not panel.changes()
    panel.apply_checks["album_artist"].GetValue.return_value = True
    panel.apply_checks["comment"].GetValue.return_value = True
    panel.controls["comment"].GetValue.return_value = ""
    assert panel.changes() == {"album_artist": "Other value", "comment": ""}
    dialog = editor.PlayerTagsDialog.__new__(editor.PlayerTagsDialog)
    dialog._host = Mock()
    dialog.fields = panel
    dialog.EndModal = Mock()
    dialog._host._show_message_box.return_value = wx.NO
    dialog._save(None)
    dialog.EndModal.assert_not_called()
    dialog._host._show_message_box.return_value = wx.YES
    dialog._save(None)
    dialog.EndModal.assert_called_once_with(wx.ID_OK)


def _defer(app, monkeypatch):
    original = disk.PreparedEdit.install
    calls = []

    def once(work):
        calls.append(work)
        return False if len(calls) == 1 else original(work)

    monkeypatch.setattr(disk.PreparedEdit, "install", once)
    app._player._engine.is_playing.return_value = True
    app._player._engine.position_ms.return_value = 7300
    app._on_file_info()
    assert app._pending_tags and "when this track stops" in app.said[-1]
    return app._pending_tags


@pytest.mark.parametrize("event", ["pause", "stop", "next", "close", "newer"])
def test_deferred_swap_releases_and_reopens_or_protects_a_newer_edit(
    editing, silent_mp3, monkeypatch, event
):
    app = editing
    panel = app._player
    engine = panel._engine
    before = silent_mp3.read_bytes()
    work = _defer(app, monkeypatch)
    assert before == silent_mp3.read_bytes() and work.copy.exists()
    engine.is_playing.return_value = False
    engine.close.reset_mock()
    if event == "close":
        app._check_pending_tags(closing=True)
        engine.close.assert_called_once()
    elif event == "next":
        path = silent_mp3.with_name("Another.mp3")
        path.write_bytes(before)
        assert app._open_launch_arguments([str(path)])
        _loaded(app, 30000)
        assert app._sound_path() == str(path)
        engine.close.assert_not_called()
    else:
        if event == "newer":
            patch_copy(silent_mp3, {"artist": "Newer edit"})
        engine.seek.reset_mock()
        if event == "stop":
            panel.stop()
        else:
            panel.pause()
        engine.close.assert_called_once()
        assert panel.awaiting_audio
        _loaded(app, 30000)
        if event == "stop":
            engine.seek.assert_not_called()
        else:
            engine.seek.assert_called_with(7300, resume=False)
    assert not app._pending_tags
    if event == "newer":
        assert read_fields(silent_mp3).values == {"artist": "Newer edit"}
        assert work.copy.exists() and str(work.copy) in app._show_message_box.call_args.args[0]
    else:
        assert not work.copy.exists() and read_fields(silent_mp3).get("title") == "Updated"


def test_changed_file_is_reported_without_overwriting_other_rows(silent_mp3, quill_data_dir):
    second = silent_mp3.with_name("Second.mp3")
    second.write_bytes(silent_mp3.read_bytes())
    selection = inspect_tracks([silent_mp3, second])
    second.write_bytes(b"external edit")
    result = save_selection(selection, {"album": "Set"}, "")
    assert result.saved == 1 and len(result.errors) == 1 and "Second.mp3" in result.message()
    assert second.read_bytes() == b"external edit"
    assert read_fields(silent_mp3).get("album") == "Set"


def test_close_waits_for_an_active_save(editing):
    editing._editing_tags = True
    event = Mock()
    event.CanVeto.return_value = True
    on_player_close(editing, event)
    event.Veto.assert_called_once()
    event.Skip.assert_not_called()


def test_stream_selected_never_opens_writer(editing):
    editing._playlist = [("Stream", ("load", "https://example.org/a.mp3"))]
    editing._playlist_view.select_rows([0])
    press(editing, "E", ctrl=True, shift=True)
    assert "Web tracks" in editing.said[-1] and not editing.opened
