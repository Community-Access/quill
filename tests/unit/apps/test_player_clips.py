"""Exercise Player clip commands with synthetic files and actual transport callbacks."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.apps.player_close import on_player_close
from quill.core.media.player_clips import PlayerClips
from quill.ui.media import player_clips_dialog
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press
from tests.unit.apps.test_player_resume_policy import _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.apps.test_player_tags import _submit
from tests.unit.core.media.test_player_clip_export import sample


@pytest.fixture
def deck(listening, quill_data_dir, monkeypatch):
    app = listening
    app.frame = Mock()
    app._wx = wx
    app._active_list = None
    app._task_manager = SimpleNamespace(submit=_submit)
    app._winamp_on_deck = lambda: True
    app._now_playing.GetValue.return_value = "Recording"
    app.file = sample(quill_data_dir, ".wav")
    assert app._open_launch_arguments([str(app.file)])
    _loaded(app, 4000)
    app.engine = app._player._engine
    app._player._on_finished_cb = Mock()
    app._show_modal_dialog = Mock(return_value=wx.ID_OK)
    app._show_message_box = Mock(return_value=wx.YES)
    app._prompt_text = Mock(return_value="Shorter")
    app.dialog = MagicMock()
    app.target = quill_data_dir / "Guest talk.wav"
    app.dialog.__enter__.return_value.GetPath.return_value = str(app.target)
    monkeypatch.setattr(wx, "FileDialog", Mock(return_value=app.dialog))
    monkeypatch.setattr(wx, "CallLater", Mock(side_effect=lambda *args: Mock()))
    return app


def mark(app):
    app.engine.position_ms.return_value = 1000
    press(app, "[")
    app.engine.position_ms.return_value = 3000
    press(app, "]")


def test_brackets_nudge_and_text_or_other_focus(deck):
    mark(deck)
    assert deck.said[-2:] == ["Start, 1 second.", "End, 3 seconds."]
    press(deck, "[", alt=True)
    press(deck, "]", alt=True)
    assert deck.said[-2:] == ["Start, 0.75 seconds.", "End, 3.25 seconds."]
    deck.engine.position_ms.return_value = 2000
    press(deck, "[", ctrl=True, alt=True)
    assert deck.said[-1] == "Start, 2 seconds."
    for focused, text in [(False, False), (True, True)]:
        deck._winamp_on_deck = Mock(return_value=focused)
        deck._winamp_focus_is_text_entry = Mock(return_value=text)
        assert not deck._clip_keys(Mock(), ord("P"), False, False, False)
        assert not deck._clip_keys(Mock(), ord("["), False, False, False)
    assert not deck._clip_keys(Mock(), ord("["), False, True, False)


@pytest.mark.parametrize("finish", ["clock", "end", "key", "failed seek"])
def test_preview_restores_position_without_advancing_the_queue(deck, finish):
    mark(deck)
    deck.engine.position_ms.return_value = 3700
    press(deck, "P")
    run = deck._clip_preview
    assert run.start == 1000 and run.end == 3000
    deck.engine.seek.assert_called_with(1000, resume=False)
    deck._check_clip(run)
    assert deck._clip_preview is run  # position still old
    if finish == "failed seek":
        run.deadline = 0
        deck._check_clip(run)
    else:
        deck.engine.position_ms.return_value = 1500
        deck._check_clip(run)
        assert run.landed
        if finish == "clock":
            deck.engine.position_ms.return_value = 3001
            deck._check_clip(run)
        elif finish == "end":
            deck._player._on_engine_finished()
        else:
            press(deck, "P")
    assert deck._clip_preview is None and deck._clip_clock is None
    deck.engine.pause.assert_called()
    deck.engine.seek.assert_called_with(3700, resume=False)
    deck._player._on_finished_cb.assert_not_called()
    assert not deck.target.exists()


@pytest.mark.parametrize("action", ["seek", "stop", "pause", "load", "error"])
def test_preview_clock_cannot_steal_another_position(deck, action):
    mark(deck)
    press(deck, "P")
    run = deck._clip_preview
    timer = deck._clip_clock
    if action == "load":
        deck._open_launch_arguments([str(deck.file)])
        _loaded(deck, 4000)
    elif action == "seek":
        deck._player.seek_to(2400)
    elif action == "error":
        deck._player._on_engine_error("synthetic error")
    else:
        getattr(deck._player, action)()
    timer.Stop.assert_called_once()
    deck.engine.seek.reset_mock()
    deck._check_clip(run)
    assert not deck._clip_preview
    deck.engine.seek.assert_not_called()


def test_save_list_and_play_from_source(deck, monkeypatch, quill_data_dir):
    mark(deck)
    press(deck, "M", ctrl=True, alt=True, shift=True)
    assert deck.target.exists() and "Guest talk.wav" in deck.said[-1]
    shelf = PlayerClips(quill_data_dir)
    (clip,) = shelf.for_file(deck.file)
    assert clip.title == "Guest talk"
    dialog = MagicMock()
    dialog.__enter__.return_value.selected.return_value = clip
    create = Mock(return_value=dialog)
    monkeypatch.setattr(player_clips_dialog, "PlayerClipsDialog", create)
    press(deck, "C", alt=True, shift=True)
    assert create.call_args.args[3] == [clip]
    deck.engine.seek.assert_called_with(1000, resume=False)
    assert deck._clip_preview.end == 3000


def test_rename_confirm_and_delete_never_touch_the_export(deck, quill_data_dir):
    mark(deck)
    deck._make_clip()
    original = deck.target.read_bytes()
    shelf = PlayerClips(quill_data_dir)
    cls = player_clips_dialog.PlayerClipsDialog
    dialog = cls.__new__(cls)
    dialog._host = deck
    dialog._shelf = shelf
    dialog._source = deck.file
    dialog._rows = shelf.for_file(deck.file)
    dialog._list = Mock()
    dialog._list.GetSelection.return_value = 0
    dialog.EndModal = Mock()
    dialog._key(SimpleNamespace(GetModifiers=lambda: 0, GetKeyCode=lambda: wx.WXK_F2))
    assert dialog.selected().title == "Shorter"
    deck._show_message_box.return_value = wx.NO
    dialog._change(remove=True)
    assert len(shelf.for_file(deck.file)) == 1
    deck._show_message_box.return_value = wx.YES
    dialog._key(SimpleNamespace(GetModifiers=lambda: 0, GetKeyCode=lambda: wx.WXK_DELETE))
    assert not shelf.for_file(deck.file)
    assert deck.target.read_bytes() == original
    dialog.EndModal.assert_called_once_with(wx.ID_CANCEL)


def test_missing_marks_and_cancel_leave_no_file(deck):
    deck._make_clip()
    assert "Mark a start" in deck.said[-1]
    deck._show_modal_dialog.assert_not_called()
    mark(deck)
    deck._show_modal_dialog.return_value = wx.ID_CANCEL
    deck._make_clip()
    assert not deck.target.exists()
    deck._list_clips()
    assert "No clips" in deck.said[-1]


def test_background_write_rejects_reentry_and_defers_exit(deck):
    mark(deck)
    deck._task_manager.submit = Mock()
    deck._make_clip()
    assert deck._making_clip
    deck._make_clip()
    deck._task_manager.submit.assert_called_once()
    event = Mock()
    on_player_close(deck, event)
    event.Veto.assert_called_once()
    deck._task_manager.submit.call_args.kwargs["on_failure"]("job", OSError("full"))
    assert not deck._making_clip and "full" in deck.said[-1]


def test_clip_and_volume_menus_do_not_share_a_chord(deck, monkeypatch):
    menu = Mock()
    monkeypatch.setattr(wx, "Menu", Mock(return_value=menu))
    monkeypatch.setattr(wx, "NewIdRef", Mock(side_effect=iter(range(100))))
    deck._keep_menu_ids = Mock()
    deck._clip_menu(menu)
    deck._sound_menu(menu)
    labels = [c.args[1] for c in menu.Append.call_args_list]
    keys = [row.split("\t")[-1] for row in labels if "\t" in row]
    assert keys.count("Ctrl+Alt+Shift+M") == 1
    assert "Ctrl+Alt+Shift+U" in keys and "Alt+Shift+C" in keys
    assert len(keys) == len(set(keys))


def test_preview_clock_failure_restores_the_listener(deck, monkeypatch):
    mark(deck)
    monkeypatch.setattr(wx, "CallLater", Mock(return_value=Mock(IsRunning=lambda: False)))
    deck.engine.position_ms.return_value = 3500
    press(deck, "P")
    deck.engine.seek.assert_called_with(3500, resume=False)
    assert not deck._clip_preview and "clock" in deck.said[-1]


def test_clip_dialog_track_change_and_existing_files_are_safe(deck):
    mark(deck)
    deck.target.write_bytes(b"own file")
    deck._make_clip()
    assert deck.target.read_bytes() == b"own file" and "new file name" in deck.said[-1]

    def switch(dialog, title):
        deck._player.item = None
        return wx.ID_OK

    deck._show_modal_dialog = switch
    deck._make_clip()
    assert "track changed" in deck.said[-1]
    assert deck.target.read_bytes() == b"own file"
