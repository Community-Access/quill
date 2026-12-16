"""Review source results before the Player's existing open or playlist route runs."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.core.media.player_catalogue import source_picks
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_effects import music as music
from tests.unit.apps.test_player_plugins import _finish
from tests.unit.apps.test_player_plugins import plugins as plugins
from tests.unit.apps.test_player_resume_policy import _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.core.test_player_quillins import _active

URL = "https://audio.example.org/talk.mp3"
WEB = {
    "title": "Demo",
    "url": URL,
    "chapters": [{"position_ms": 0, "title": "First"}, {"position_ms": 2000, "title": "Next"}],
}


@pytest.mark.parametrize(
    "value",
    [
        "file:///C:/data.mp3",
        "http://example.org",
        "https://user@public.example.org",
        "https://example.org:66000",
        "https://localhost",
        "https://127.0.0.1",
        "https://224.0.0.1",
        "https://[::1]",
        "https://scene.local",
        "https://169.254.169.254",
        "https://0x7f000001",
        "https://10.1.2.3",
        "https://127.1",
        "https://127.0.0.1.",
        "https://192.168.0.1",
        "https://[fe80::1]",
        "https://a.example.org\\@b.example.org",
        "https://a.example.org\n/next",
        "https://a.example.org/" + "a" * 2048,
        None,
        [],
        False,
    ],
)
def test_bad_source(value):
    assert not source_picks(json.dumps([dict(WEB, url=value)]))


@pytest.mark.parametrize(
    "bad",
    [
        {"title": "file", "path": "x.mp3"},
        dict(WEB, row=1),
        {"title": "x", "row": True},
        {"title": "x", "row": -1},
        dict(WEB, chapters=WEB["chapters"][::-1]),
        dict(WEB, chapters=[{"title": "x", "position_ms": False}]),
        dict(WEB, chapters="now"),
        dict(WEB, chapters=WEB["chapters"] * 101),
        dict(WEB, title="secret\nmore"),
        None,
    ],
)
def test_bad_rows_do_not_hide_good_ones(bad):
    (pick,) = source_picks(json.dumps([bad, WEB]))
    assert pick.chapters == ((0, "First"), (2000, "Next")) and "audio.example.org" in pick.label()
    assert not source_picks("[" * 1200)
    assert not source_picks(json.dumps([{"row": 1, "title": "A"}] * 101))


@pytest.fixture
def catalogue(plugins, monkeypatch, tmp_path):
    app = plugins
    app.frame = Mock()
    _finish(app)
    app._app_host = _active(monkeypatch, tmp_path, kind="source")
    (row,) = app._app_host.player_entries()
    app._register_player_tools()
    app.reply = Mock(return_value=json.dumps([WEB]))
    app._app_host.run_player_entry = app.reply
    app._wx.TextEntryDialog = MagicMock()
    app._wx.TextEntryDialog.return_value.__enter__.return_value.GetValue.return_value = "sample"
    app._wx.SingleChoiceDialog = MagicMock()
    app._wx.SingleChoiceDialog.return_value.__enter__.return_value.GetSelection.return_value = 0
    for name in ("ID_OK", "YES", "NO", "YES_NO", "NO_DEFAULT", "ICON_QUESTION"):
        setattr(app._wx, name, getattr(wx, name))
    app._show_modal_dialog = Mock(return_value=wx.ID_OK)
    app._show_message_box = Mock(return_value=wx.NO)
    app.invoke = lambda: app.commands.run(row.id)
    return app


def test_decline_and_confirm_then_use_existing_open_and_chapters(catalogue, monkeypatch):
    app = catalogue
    from quill.ui.media import now_playing_apps

    monkeypatch.setattr(now_playing_apps, "refresh_player_card", Mock())
    original = app._sound_path()
    app.invoke()
    assert not app.reply.called
    _finish(app)
    assert app._sound_path() == original
    assert app.reply.call_args.args[1] == {"query": "sample", "playlist_count": len(app._playlist)}
    prompt, _, flags = app._show_message_box.call_args.args
    assert flags & wx.NO_DEFAULT and URL in prompt
    app._show_message_box.return_value = wx.YES
    app.invoke()
    _finish(app)
    _loaded(app, 5000)
    assert app._sound_path() == URL
    assert app._chapter_title_at(2100) == "Next"
    assert app._playlist == [("Demo", ("load", URL))]


def test_cancel_before_running_source(catalogue):
    app = catalogue
    app._show_modal_dialog.return_value = wx.ID_CANCEL
    app.invoke()
    assert not app.jobs
    app._show_message_box.assert_not_called()


def test_local_row_revalidated_after_question(catalogue):
    app = catalogue
    app.reply.return_value = json.dumps([{"title": "Suggestion", "row": 1}])
    app._play_row = Mock()
    app._show_message_box.return_value = wx.YES
    app.invoke()
    _finish(app)
    app._play_row.assert_called_once_with(0)
    app.invoke()
    app._playlist.clear()
    _finish(app)
    assert app._play_row.call_count == 1
    assert "changed" in app.said[-1]


def test_unloaded_source_cannot_offer_track(catalogue):
    app = catalogue
    app.invoke()
    app.jobs.pop(0)()
    app._close_plugins()
    fn, args = app.later.pop(0)
    fn(*args)
    app._wx.SingleChoiceDialog.assert_not_called()
