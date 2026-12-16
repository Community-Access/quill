"""Chapter changes via real Player key, tree, load, close and save handlers."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
import wx

from quill.apps.player_close import on_player_close
from quill.core.app_keymaps_ai import SMALL_APP_AI_KEYMAPS
from quill.core.media import player_chapter_files as disk
from quill.core.speech.chapters import Chapter
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press
from tests.unit.apps.test_player_resume_policy import _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.apps.test_player_tags import editing as editing
from tests.unit.core.speech.test_audio_tags import silent_mp3 as silent_mp3


class Tree:
    def __init__(self):
        self.rows = []
        self.selection = None
        self.focused = True

    def HasFocus(self):
        return self.focused

    def SetFocus(self):
        self.focused = True

    def GetSelection(self):
        return self.selection

    def GetItemData(self, item):
        return item.payload

    def AppendItem(self, parent, label):
        item = SimpleNamespace(IsOk=lambda: True, label=label)
        self.rows.append(item)
        return item

    def SetItemData(self, item, payload):
        item.payload = payload

    def SelectItem(self, item):
        self.selection = item

    def ExpandAll(self):
        pass

    def DeleteChildren(self, root):
        self.selection = None
        self.rows.clear()


@pytest.fixture
def chapters(editing):
    app = editing
    del app._refresh_chapters
    del app._read_chapters
    app._active_list = None
    app._chapter_tree = Tree()
    app._chapter_root = object()
    app.page = "Chapters"
    app._notebook = Mock()
    app._notebook.GetPageText.side_effect = lambda i: app.page
    app._notebook.SetPageText.side_effect = lambda i, t: setattr(app, "page", t)
    app._player._engine.position_ms.return_value = 12250
    app._prompt_text = Mock(return_value="Guest talk")
    return app


def test_menu_chapter_page_does_not_steal_the_ai_shortcut(chapters, monkeypatch):
    monkeypatch.setattr(wx, "Menu", Mock())
    monkeypatch.setattr(wx, "NewIdRef", Mock(side_effect=iter(range(100))))
    app = chapters
    app._keep_menu_ids = Mock()
    menu = Mock()
    app._navigation_rows(menu)
    app._chapter_menu(menu)
    labels = [c.args[1] for c in menu.Append.call_args_list]
    keys = {name.split("\t")[1] for name in labels if "\t" in name}
    assert "Ctrl+Alt+H" in keys
    assert "Ctrl+Alt+C" == SMALL_APP_AI_KEYMAPS["player"]["player.ai_chapter_summary"]
    assert not keys.intersection(SMALL_APP_AI_KEYMAPS["player"].values())
    app._show_page = Mock()
    app.frame.Bind.call_args_list[0].args[1](None)
    app._show_page.assert_called_once_with(0)


def test_add_edit_delete_and_preview(chapters, silent_mp3):
    app = chapters
    original = silent_mp3.read_bytes()
    press(app, wx.WXK_INSERT)
    assert app.page == "Chapters (changed)"
    assert app._chapter_tree.selection is app._chapter_tree.rows[1]
    assert app.said[-1] == "Chapter 2 added at 12.25 seconds."
    press(app, wx.WXK_F2)
    assert app._chapter_tree.selection.label.startswith("Guest talk")
    for key, ms in [
        (wx.WXK_UP, 12000),
        (wx.WXK_DOWN, 12250),
        (wx.WXK_PAGEUP, 7250),
        (wx.WXK_PAGEDOWN, 12250),
    ]:
        press(app, key, alt=True)
        assert app._player._chapters[1].start_ms == ms
    engine = app._player._engine
    engine.play.reset_mock()
    count = len(app.said)
    app._on_chapter_activate(SimpleNamespace(GetItem=app._chapter_tree.GetSelection))
    engine.seek.assert_called_with(12250, resume=False)
    engine.play.assert_called_once()
    assert app.said[count:] == ["Guest talk, 12.25 seconds."]
    press(app, wx.WXK_DELETE)
    assert len(app._chapter_tree.rows) == 1
    press(app, "Z", ctrl=True)
    assert app._chapter_tree.selection.label.startswith("Guest talk")
    press(app, "Y", ctrl=True)
    assert len(app._chapters) == 1
    for _ in range(7):
        press(app, "Z", ctrl=True)
    assert app.page == "Chapters"
    assert not app._dirty_chapters()
    assert silent_mp3.read_bytes() == original


@pytest.mark.parametrize("playing", [True, False])
@pytest.mark.parametrize("fail", [True, False])
def test_release_save_or_fail_and_return_at_same_position(
    chapters, silent_mp3, playing, fail, monkeypatch
):
    app = chapters
    original = silent_mp3.read_bytes()
    engine = app._player._engine
    engine.is_playing.return_value = playing
    press(app, wx.WXK_INSERT)
    regular = disk.save_chapters
    engine.close.reset_mock()

    def write(state):
        engine.close.assert_called_once()
        if fail:
            raise OSError("Backups is full")
        return regular(state)

    monkeypatch.setattr(disk, "save_chapters", write)
    app._on_save_playlist = Mock()
    engine.load.reset_mock()
    press(app, "S", ctrl=True)
    app._on_save_playlist.assert_not_called()
    engine.load.assert_called_once_with(str(silent_mp3))
    assert app.frame.Enable.call_args_list == [call(False), call(True)]
    assert app._player.item.explicit_ms == 12250
    engine.play.reset_mock()
    _loaded(app, 30000)
    assert engine.play.called is playing
    assert app._player._resume_ms == 12250
    assert bool(app._dirty_chapters()) == fail
    assert app._chapters[1].start_ms == 12250
    if fail:
        assert app.page == "Chapters (changed)"
        assert "Backups is full" in app._show_report.call_args.args[1]
        assert silent_mp3.read_bytes() == original
    else:
        assert app.page == "Chapters"
        assert disk.read_track_chapters(silent_mp3)[1].start_ms == 12250
        assert next((silent_mp3.parent / "Backups").iterdir()).read_bytes() == original


@pytest.mark.parametrize("flag", ["whole_book", "cue", "stream"])
def test_never_modify_books_or_cues(chapters, flag):
    app = chapters
    changes = {"path": "https://media.example.org/live"} if flag == "stream" else {flag: True}
    app._player.item = replace(app._player.item, **changes)
    press(app, wx.WXK_INSERT)
    assert "DAISY" in app.said[-1] and not app._dirty_chapters()


def test_cancel_rename_and_tag_guard(chapters, silent_mp3):
    app = chapters
    press(app, wx.WXK_INSERT)
    app._prompt_text.return_value = None
    press(app, wx.WXK_F2)
    assert app._chapters[-1].title == "Chapter 2"
    app._edit_player_tags([silent_mp3])
    assert "chapter changes" in app.said[-1] and not app.opened


def test_suggestions_require_consent_and_save(chapters, silent_mp3, monkeypatch):
    app = chapters
    original = silent_mp3.read_bytes()
    marks = [Chapter(0, "Opening", 0, 11000), Chapter(1, "Panel", 11000, 30000)]
    monkeypatch.setattr("quill.core.speech.silence.detect_silence_chapters", lambda path: marks)
    app._show_message_box.return_value = wx.NO
    app._suggest_chapters(False)
    assert not app._dirty_chapters()
    app._show_message_box.return_value = wx.YES
    app._suggest_chapters(False)
    assert app._chapters == marks
    assert silent_mp3.read_bytes() == original
    press(app, "Z", ctrl=True)
    assert app._chapters == []


@pytest.mark.parametrize("choice", [wx.YES, wx.NO, wx.CANCEL])
def test_two_recordings_keep_drafts_and_prompt_once(chapters, silent_mp3, choice):
    app = chapters
    other = silent_mp3.with_name("other.mp3")
    other.write_bytes(silent_mp3.read_bytes())
    press(app, wx.WXK_INSERT)
    for path in (other, silent_mp3):
        app._open_launch_arguments([str(path)])
        _loaded(app, 30000)
        if path == other:
            assert app.page == "Chapters"
            press(app, wx.WXK_INSERT)
            press(app, wx.WXK_F2)
    assert app.page == "Chapters (changed)" and app._chapters[1].title == "Chapter 2"
    app._show_message_box.reset_mock()
    app._show_message_box.return_value = choice
    event = Mock()
    on_player_close(app, event)
    app._show_message_box.assert_called_once()
    assert "2 recordings" in app._show_message_box.call_args.args[0]
    assert event.Veto.called is (choice != wx.NO)
    assert event.Skip.called is (choice == wx.NO)
    assert app.frame.Close.called is (choice == wx.YES)
    if choice == wx.YES:
        assert not app._dirty_chapters()
        assert disk.read_track_chapters(other)[1].title == "Guest talk"
        assert disk.read_track_chapters(silent_mp3)[1].title == "Chapter 2"
        on_player_close(app, Mock())
        app._show_message_box.assert_called_once()
    else:
        assert not disk.read_track_chapters(other)


def test_pending_save_vetoes_close_and_stale_suggestions(chapters):
    app = chapters
    app._task_manager.submit = Mock()
    app._suggest_chapters(False)
    ready = app._task_manager.submit.call_args.kwargs["on_success"]
    press(app, wx.WXK_INSERT)
    ready(None, [Chapter(0, "late", 0, 30000)])
    assert app._chapters[0].title == "Chapter 1"
    press(app, "S", ctrl=True)
    event = Mock()
    on_player_close(app, event)
    event.Veto.assert_called_once()
    app._task_manager.submit.call_args.kwargs["on_failure"](None, OSError("stop"))
    assert not app._saving_chapters and app._dirty_chapters()


def test_refused_task_reopens_and_reenables_the_frame(chapters):
    app = chapters
    press(app, wx.WXK_INSERT)
    app._task_manager.submit = Mock(side_effect=RuntimeError("shutting down"))
    press(app, "S", ctrl=True)
    assert not app._task_manager.submit.call_args.kwargs["safe_to_cancel"]
    assert not app._saving_chapters and app._dirty_chapters()
    app.frame.Enable.assert_called_with(True)
    assert app._player.item.explicit_ms == 12250
    assert "shutting down" in app._show_report.call_args.args[1]


def test_save_on_exit_does_not_record_a_zero_while_reopening(chapters):
    app = chapters
    press(app, wx.WXK_INSERT)
    app._save_resume = Mock()
    app._show_message_box.return_value = wx.YES
    on_player_close(app, Mock())
    assert app._player.awaiting_audio
    on_player_close(app, Mock())
    app._save_resume.assert_called_once()
