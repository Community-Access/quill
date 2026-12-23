"""Shift+V fades out, then stops, as in Winamp -- and never leaves the volume low.

Driven through the real Player window's handler with a fake engine standing in
for libmpv, so every step of the fade is visible and nothing plays.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.media.fade import FADE_STEPS, fade_interval_ms, fade_levels
from quill.ui.radio import winamp_keys as wk

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


class FakeEngine:
    """Records what the panel asks of it."""

    def __init__(self) -> None:
        self.volume = 70
        self.playing = True
        self.calls: list[str] = []

    def set_volume(self, percent: int) -> None:
        self.volume = int(percent)

    def is_playing(self) -> bool:
        return self.playing

    def play(self) -> None:
        self.calls.append("play")
        self.playing = True

    def pause(self) -> None:
        self.calls.append("pause")
        self.playing = False

    def stop(self) -> None:
        self.calls.append("stop")
        self.playing = False

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        self.calls.append(f"seek {ms}")

    def load(self, path: str) -> bool:
        self.calls.append("load")
        return True

    def position_ms(self) -> int:
        return 1000

    def length_ms(self) -> int:
        return 600_000

    def set_rate(self, rate: float) -> None:
        self.calls.append("rate")

    def close(self) -> None:
        self.calls.append("close")


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request):  # type: ignore[no-untyped-def]
    from tests.unit.docs._app_menu_bar import real_app_shell

    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        spoken: list[str] = []
        app._speak_announcement = lambda message, **_kw: spoken.append(str(message))
        app.spoken = spoken
        engine = FakeEngine()
        panel = app._player
        panel._engine = engine
        panel._loaded = True
        panel._volume.SetValue(70)
        app.engine = engine
        yield app
        panel.end_fade()


def _finish(panel: Any) -> None:
    for _ in range(FADE_STEPS + 2):
        panel.fade_step()


def test_the_curve_falls_from_the_level_to_silence_and_never_rises() -> None:
    levels = fade_levels(80)
    assert len(levels) == FADE_STEPS and levels[-1] == 0
    assert all(a >= b for a, b in zip(levels, levels[1:], strict=False))
    # curved, not a straight line: half way down the steps it is under half
    assert levels[FADE_STEPS // 2 - 1] < 40
    assert fade_interval_ms(2.0) == round(2000 / FADE_STEPS)


def test_shift_v_fades_says_nothing_then_stops_and_says_stopped_once(player) -> None:  # type: ignore[no-untyped-def]
    panel, engine = player._player, player.engine
    player._run_winamp_action(wk.ACTION_STOP_FADE)
    assert panel.fading() and player.spoken == []
    heard = []
    for _ in range(FADE_STEPS - 1):
        panel.fade_step()
        heard.append(engine.volume)
    assert heard == fade_levels(70)[:-1] and engine.playing
    panel.fade_step()
    assert engine.calls[-1] == "stop" and not engine.playing
    assert engine.volume == 70  # back to the listener's level for the next play
    assert panel._volume.GetValue() == 70
    assert player.spoken == ["Stopped"]
    assert not panel.fading()


def test_shift_v_twice_lets_the_first_fade_finish(player) -> None:  # type: ignore[no-untyped-def]
    panel, engine = player._player, player.engine
    player._run_winamp_action(wk.ACTION_STOP_FADE)
    panel.fade_step()
    low = engine.volume
    player._run_winamp_action(wk.ACTION_STOP_FADE)
    assert panel.fading() and engine.volume == low


_INTERRUPTIONS = [
    ("play", lambda app: app._run_winamp_action(wk.ACTION_PLAY)),
    ("pause", lambda app: app._run_winamp_action(wk.ACTION_PAUSE)),
    ("stop", lambda app: app._run_winamp_action(wk.ACTION_STOP)),
    ("seek", lambda app: app._player.seek_to(5000, announce=False)),
    ("volume key", lambda app: app._run_winamp_action(wk.ACTION_VOLUME_UP)),
    ("volume slider", lambda app: app._player.set_volume(40)),
    ("mute", lambda app: app._player.toggle_mute()),
    ("next", lambda app: app._player._engine.load("next.mp3")),
]


@pytest.mark.parametrize(("name", "interrupt"), _INTERRUPTIONS, ids=[n for n, _ in _INTERRUPTIONS])
def test_an_interruption_at_every_step_ends_the_fade_and_restores_the_volume(
    player, name: str, interrupt
) -> None:  # type: ignore[no-untyped-def]
    """Kill the fade at each of its steps in turn; the level always comes back."""
    panel, engine = player._player, player.engine
    saved: list[int] = []
    panel._on_volume_cb = saved.append
    expected = {"volume key": 75, "volume slider": 40, "mute": 0}.get(name, 70)
    for step in range(FADE_STEPS):
        if panel._muted:
            panel.toggle_mute()
        panel._volume.SetValue(70)
        engine.volume, engine.playing = 70, True
        saved.clear()
        player._run_winamp_action(wk.ACTION_STOP_FADE)
        for _ in range(step):
            panel.fade_step()
        interrupt(player)
        assert not panel.fading(), (name, step)
        assert engine.volume == expected, (name, step)
        # The level that is saved per book never went down with the fade.
        assert all(value in (70, expected) for value in saved), (name, step, saved)
        _finish(panel)  # nothing left running: further ticks change nothing
        assert engine.volume == expected, (name, step)


def test_closing_the_window_mid_fade_stops_at_once(player) -> None:  # type: ignore[no-untyped-def]
    panel, engine = player._player, player.engine
    player._run_winamp_action(wk.ACTION_STOP_FADE)
    panel.fade_step()
    panel.stop()  # what closing the window does to the player
    assert not panel.fading() and not engine.playing and engine.volume == 70


def test_paused_or_muted_stops_at_once(player) -> None:  # type: ignore[no-untyped-def]
    panel, engine = player._player, player.engine
    engine.playing = False
    player._run_winamp_action(wk.ACTION_STOP_FADE)
    assert not panel.fading() and player.spoken == ["Stopped"]


def test_plain_v_fades_only_when_preferences_says_so(player) -> None:  # type: ignore[no-untyped-def]
    from quill.apps.player_winamp_switches import saved_fade_on_stop

    panel, engine = player._player, player.engine
    assert not saved_fade_on_stop()
    player._run_winamp_action(wk.ACTION_STOP)
    assert not panel.fading() and engine.calls[-1] == "stop"
    engine.playing = True
    player._set_fade_prefs(1.0, True)
    player._run_winamp_action(wk.ACTION_STOP)
    assert panel.fading()
    _finish(panel)
    assert engine.volume == 70 and not engine.playing


def test_the_fade_length_is_the_saved_one(player, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from quill.apps.player_winamp_switches import saved_fade_seconds

    assert saved_fade_seconds() == 2.0
    player._set_fade_prefs(4.0, False)
    assert saved_fade_seconds() == 4.0
    assert player._winamp_fade_seconds() == 4.0
    assert "4 seconds" in player.spoken[-1]
