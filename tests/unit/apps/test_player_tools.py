"""Track Facts from the keyboard and transport requests through the command registry."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import mutagen
import pytest

from quill.core.media.player_tools import FACTS, player_action, track_details
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press
from tests.unit.apps.test_player_effects import music as music
from tests.unit.apps.test_player_plugins import _finish
from tests.unit.apps.test_player_plugins import plugins as plugins
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.core.test_player_quillins import _active


def test_track_facts_shortcut_uses_worker_only_on_request(plugins, monkeypatch):
    app = plugins
    _finish(app)
    tags = {
        "title": ["Practice"],
        "artist": ["The Trio"],
        "album": ["Try it"],
        "replaygain_track_gain": ["-4.22 dB"],
    }
    monkeypatch.setattr(
        mutagen,
        "File",
        lambda *a, **k: SimpleNamespace(tags=tags, info=SimpleNamespace(bitrate=192000)),
    )
    assert app.commands.get(FACTS)
    before = len(app.said)
    press(app, "I", ctrl=True, shift=True)
    assert len(app.jobs) == 1 and len(app.said) == before
    _finish(app)
    assert app.said[before:] == [
        "Practice. Artist The Trio. Album Try it. 192 kilobits per second. "
        "ReplayGain -4.22 decibels."
    ]
    app.commands.run(FACTS)
    _finish(app)
    assert app.said[-1] == app.said[-2]


def test_no_web_fetch_or_local_addresses(monkeypatch):
    read = Mock()
    monkeypatch.setattr(mutagen, "File", read)
    assert track_details("https://example.org/stream?key=text", "Radio") == {"title": "Radio"}
    assert track_details("file:///music.mp3", r"Z:\local\item.mp3") == {"title": ""}
    assert track_details("//server/album.mp3", "https://private.invalid") == {"title": ""}
    read.assert_not_called()


def test_mp4_gain_fallback_drops_malformed_artist(monkeypatch):
    read = Mock(
        side_effect=[
            SimpleNamespace(tags={"artist": ["Ada\nTitle"]}),
            SimpleNamespace(tags={"----:com.apple.iTunes:replaygain_track_gain": [b"+1.2 dB"]}),
        ]
    )
    monkeypatch.setattr(mutagen, "File", read)
    assert track_details("demo.m4a", "Song") == {"title": "Song", "track_gain_db": "+1.2"}


@pytest.mark.parametrize(
    "raw",
    [
        '["play"]',
        '{"action":"run","command":"other"}',
        '{"action":"pause","then":"play"}',
        '{"action":"seek","position_ms":-1}',
        '{"action":"queue","row":true}',
        '{"action":"queue","url":"https://example.org"}',
        "unreadable",
        "[" * 257,
    ],
)
def test_reject_general_and_bad_requests(raw):
    assert player_action(raw) is None


@pytest.fixture
def command(plugins, monkeypatch, tmp_path):
    app = plugins
    _finish(app)
    app._app_host = _active(monkeypatch, tmp_path, kind="command")
    (row,) = app._app_host.player_entries()
    app._register_player_tools()
    app._app_host.run_player_entry = Mock()
    app.reply = app._app_host.run_player_entry
    app.invoke = lambda: app.commands.run(row.id)
    app._now_playing.GetValue.return_value = "Song"
    return app


def test_queue_transport_and_undo(command):
    app = command
    app.reply.return_value = '{"action":"queue","row":1}'
    app.invoke()
    app.invoke()
    assert len(app.jobs) == 1 and "already running" in app.said[-1]
    _finish(app)
    assert app._up_next.titles() == [app._playlist[0][0]]
    assert app._sound_path() not in str(app.reply.call_args.args[1])
    press(app, "Z", ctrl=True)
    assert not app._up_next.entries
    app.invoke()
    app._playlist.clear()
    _finish(app)
    assert not app._up_next.entries and "unavailable" in app.said[-1]


def test_play_pause_seek_and_stale_reply(command):
    app = command
    app._player.is_playing = Mock(return_value=True)
    for action, playing in [("pause", True), ("play", False)]:
        app._player.is_playing.return_value = playing
        fun = Mock()
        setattr(app._player, action, fun)
        app.reply.return_value = '{"action":"' + action + '"}'
        app.invoke()
        _finish(app)
        fun.assert_called_once()
    app._player.seek_to = Mock()
    app.reply.return_value = '{"action":"seek","position_ms":90000}'
    app.invoke()
    _finish(app)
    app._player.seek_to.assert_not_called()
    app.reply.return_value = '{"action":"seek","position_ms":1500}'
    app.invoke()
    _finish(app)
    app._player.seek_to.assert_called_once_with(1500, announce=True)
    app.invoke()
    old = app._player.item
    app._player.item = SimpleNamespace(path=old.path)
    _finish(app)
    assert app._player.seek_to.call_count == 1 and "changed" in app.said[-1]
    app._player.item = old


def test_no_late_announcement_after_close(plugins):
    app = plugins
    _finish(app)
    app._now_playing.GetValue.return_value = "Song"
    press(app, "I", ctrl=True, shift=True)
    app.jobs.pop(0)()
    app._close_plugins()
    before = len(app.said)
    fn, args = app.later.pop(0)
    fn(*args)
    assert len(app.said) == before
