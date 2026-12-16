"""Player key events and listening-time reports with a synthetic clock and transport."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.media.player_navigation import SKIP_SECONDS, skip_seconds, step_skip, time_at_speed
from quill.ui.radio import winamp_keys
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press


def _start(host):
    host.started.append("Example")
    host.elapsed = 120_000
    host.duration = 300_000
    host._chapters = []
    host._sleep_eoc = False
    host._sleep_timer = Mock()
    host._player._rew_btn = Mock()
    host._player._fwd_btn = Mock()
    host._player.seek_to = Mock()
    host._player.current_speed = lambda: 1.5
    host._player.current_chapter_index = lambda: 2
    host._winamp_focus_takes_arrows = lambda: False


@pytest.mark.parametrize("direction", [-1, 1])
def test_both_ends_of_the_skip_scale(direction):
    values = SKIP_SECONDS if direction == 1 else SKIP_SECONDS[::-1]
    for current, following in zip(values[:-1], values[1:], strict=True):
        assert step_skip(current, direction) == following
    assert step_skip(values[-1], direction) == values[-1]
    assert skip_seconds("garbage", book=True) == 30
    assert skip_seconds(1, book=False) == 10


def test_skip_keys_and_buttons_follow_the_item_but_plain_arrows_stay_winamp(host):
    from quill.ui.audio_studio.player_panel import PlayerPanel

    _start(host)
    host._sync_skip_controls()
    assert host._player._skip_step_ms == 10_000
    press(host, "]", shift=True)
    assert host.said[-1] == "Skip 15 seconds for music."
    press(host, wx.WXK_RIGHT, ctrl=True)
    host._player.seek_to.assert_called_with(135_000, announce=False)
    press(host, wx.WXK_LEFT, ctrl=True)
    host._player.seek_to.assert_called_with(105_000, announce=False)
    press(host, wx.WXK_LEFT)
    host._player.seek_to.assert_called_with(115_000, announce=False)
    press(host, wx.WXK_RIGHT, shift=True)
    host._player.seek_to.assert_called_with(150_000, announce=False)
    # Exercise the same methods the transport buttons bind.
    host._player._skip = Mock()
    PlayerPanel._on_rewind(host._player)
    host._player._skip.assert_called_once_with(-15_000)
    PlayerPanel._on_forward(host._player)
    host._player._skip.assert_called_with(15_000)
    assert "15 seconds" in host._player._rew_btn.SetHelpText.call_args.args[0]
    host._whole_book = True
    host._sync_skip_controls()
    assert host._player._skip_step_ms == 30_000
    press(host, "}", shift=True)
    assert host.said[-1] == "Skip 1 minute for books."
    press(host, "}", shift=True)
    assert host.said[-1] == "Skip 2 minutes for books."
    press(host, "{", shift=True)
    assert host._player._skip_step_ms == 60_000
    host._skip_state = None
    host._whole_book = False
    assert host._skip_amount() == 15
    host._whole_book = True
    assert host._skip_amount() == 60


@pytest.mark.parametrize(
    ("code", "mods", "action"),
    [
        ("T", {"ctrl": True, "shift": True}, winamp_keys.ACTION_TIME_AT_SPEED),
        ("LEFT", {"ctrl": True}, winamp_keys.ACTION_SKIP_BACK),
        ("RIGHT", {"ctrl": True}, winamp_keys.ACTION_SKIP_FORWARD),
        ("[", {"shift": True}, winamp_keys.ACTION_SHORTER_SKIP),
        ("]", {"shift": True}, winamp_keys.ACTION_LONGER_SKIP),
    ],
)
def test_only_player_inherits_the_new_actions(code, mods, action):
    assert winamp_keys.resolve_player_action(code, **mods) == action
    assert winamp_keys.resolve_winamp_action(code, **mods) is None


def test_time_at_speed_and_sleep_use_the_real_deck_handler(host, monkeypatch):
    from quill.apps import player_navigation

    _start(host)
    clock = [100.0]
    monkeypatch.setattr(player_navigation, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    host.voice_set_sleep(15)
    host._sleep_timer.StartOnce.assert_called_with(900_000)
    clock[0] += 60
    press(host, "T", ctrl=True, shift=True)
    assert host.said[-1] == (
        "2 minutes of 5 minutes. 3 minutes left, 2 minutes at 1.5 times. Sleep in 14 minutes."
    )
    host.voice_sleep_eoc()
    press(host, "T", ctrl=True, shift=True)
    assert host.said[-1].endswith("Sleep at the end of this chapter.")
    host.voice_set_sleep(0)
    press(host, "T", ctrl=True, shift=True)
    assert "Sleep" not in host.said[-1]
    press(host, "T", shift=True)
    assert host.said[-1] == "Total length 5 minutes"
    press(host, "T")
    remaining = host.said[-1]
    press(host, "T")
    assert host.said[-1] != remaining and ":" not in remaining


def test_stream_unknown_length_and_short_remaining_times_are_spoken():
    assert time_at_speed(21_000, 0, 2) == "21 seconds in. The length is not known yet."
    assert "6 seconds at 2 times" in time_at_speed(19_000, 30_000, 2)
    assert "0 seconds left" in time_at_speed(31_000, 30_000, 1)
    assert "1 hour 12 minutes at 1.5 times" in time_at_speed(0, 6_480_000, 1.5)
    assert "normal speed" in time_at_speed(0, 45_000, float("nan"))


def test_second_f1_closes_context_help_before_keyboard_reference(host, monkeypatch):
    from quill.ui import app_context_help, context_help

    host.frame = Mock()
    topic = Mock()
    monkeypatch.setattr(app_context_help, "topics_for", lambda *_a: (topic, topic))
    dialog = Mock()
    monkeypatch.setattr(context_help, "ContextHelpDialog", Mock(return_value=dialog))
    opened = []

    def show(_dialog, title):
        opened.append(title)
        handler = dialog.Bind.call_args.args[1]
        key = Mock(GetKeyCode=lambda: wx.WXK_F1, GetModifiers=lambda: 0)
        handler(key)
        dialog.EndModal.assert_called_once_with(wx.ID_HELP)
        return wx.ID_HELP

    def keys(title, text, label):
        dialog.Destroy.assert_called_once_with()
        assert "Ctrl+Shift+T" in text and "Ctrl+Left" in text
        opened.append(title)

    host._show_modal_dialog = show
    host._show_report = keys
    press(host, wx.WXK_F1)
    assert opened == ["Context Help", "Winamp Keys"]


@pytest.mark.parametrize("page", [0, 1])
def test_chapters_and_bookmarks_leave_compact_mode_and_take_focus(host, page):
    host._compact = True
    host._notebook = Mock()
    host._chapter_tree = Mock()
    host._bookmarks_list = Mock()
    host._main_panel = Mock()
    host.frame = Mock()
    host._view_toggle_ids = {"compact": 41}
    host._show_page(page)
    assert not host._compact
    host.frame.GetMenuBar().Check.assert_called_with(41, False)
    host._notebook.SetSelection.assert_called_once_with(page)
    (host._chapter_tree if page == 0 else host._bookmarks_list).SetFocus.assert_called_once()
