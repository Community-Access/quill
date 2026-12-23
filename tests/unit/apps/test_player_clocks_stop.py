"""Destroying or closing a Player window leaves no clock running.

wx does not stop a timer whose owner is deleted: the next tick lands on freed
memory, minutes later, in whatever test (or window) is pumping events then. CI
caught the Player leaving three armed on a destroyed frame (run 51428403903):
the status tick (1 s), the resume save (15 s) and the hand-over poll (600 ms).
Both ways a window goes away must stop them all -- Close, through the app's
own close path, and a bare Destroy, through EVT_WINDOW_DESTROY.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")


class _Engine:
    """Just enough engine for a fade to start."""

    def __init__(self) -> None:
        self.volume = 70

    def is_playing(self) -> bool:
        return True

    def set_volume(self, percent: int) -> None:
        self.volume = int(percent)

    def stop(self) -> None:
        pass


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Every window-owned wx.Timer started while the test runs.

    A ``wx.CallLater`` owns itself (Scribe's five-second start-up check is one,
    and catches the window having gone), so freeing it is what stops it; the
    danger is a timer bound to a window, which outlives that window.
    """
    timers: list[Any] = []
    start, start_once = wx.Timer.Start, wx.Timer.StartOnce

    def record(original: Any) -> Any:
        def run(self: Any, *args: Any, **kwargs: Any) -> Any:
            # Asked now, while the owner is certainly alive (see conftest).
            if isinstance(self.GetOwner(), wx.Window):
                timers.append(self)
            return original(self, *args, **kwargs)

        return run

    monkeypatch.setattr(wx.Timer, "Start", record(start))
    monkeypatch.setattr(wx.Timer, "StartOnce", record(start_once))
    return timers


def _open_with_every_clock(app: Any) -> None:
    """Arm what a listening session arms: the sleep timer, the tick and a fade."""
    app._sleep_timer.StartOnce(60_000)
    panel = app._player
    panel._timer.Start(250)
    panel._engine = _Engine()
    panel._volume.SetValue(70)
    assert panel.fade_out_and_stop(2.0, lambda: None)


def _running(timers: list[Any]) -> list[str]:
    # Never GetOwner() here: after a destroy the owner is freed memory.
    return [f"every {t.GetInterval()} ms" for t in timers if t.IsRunning()]


@pytest.fixture
def app(quill_data_dir: Path, wx_session_app: Any, started: list[Any]) -> Any:
    from quill.apps.player import QuillMediaPlayerFrame

    player = QuillMediaPlayerFrame()
    _open_with_every_clock(player)
    return player


def test_the_window_started_the_clocks_ci_saw(app: Any, started: list[Any]) -> None:
    intervals = {t.GetInterval() for t in started if t.IsRunning()}
    assert {1_000, 15_000, 600} <= intervals
    app.frame.Close(force=True)


def test_closing_stops_every_clock(app: Any, started: list[Any]) -> None:
    app.frame.Close(force=True)
    assert _running(started) == []
    assert app._player._fade is None


def test_destroying_without_closing_stops_every_clock(app: Any, started: list[Any]) -> None:
    app.frame.Destroy()  # deferred on a top-level window: idle deletes it
    wx.Yield()  # what deletes it, and sends EVT_WINDOW_DESTROY
    assert _running(started) == []


def test_the_panel_alone_stops_its_tick_and_fade_when_destroyed(
    wx_session_app: Any, started: list[Any]
) -> None:
    from quill.ui.audio_studio.player_panel import PlayerPanel

    frame = wx.Frame(None)
    panel = PlayerPanel(frame)
    panel._timer.Start(250)
    panel._engine = _Engine()
    panel._volume.SetValue(70)
    assert panel.fade_out_and_stop(2.0, lambda: None)
    panel.Destroy()  # a child is deleted at once
    assert _running(started) == []
    frame.Destroy()


def test_the_seek_coalescer_cancels_both_clocks_unsaid() -> None:
    from quill.ui.media.seek_coalescer import SeekCoalescer

    class Handle:
        def __init__(self) -> None:
            self.stopped = False

        def Stop(self) -> None:  # noqa: N802 - wx's name
            self.stopped = True

    handles: list[Handle] = []
    said: list[int] = []

    def schedule(_ms: int, _callback: Any) -> Handle:
        handles.append(Handle())
        return handles[-1]

    seeker = SeekCoalescer(
        position_ms=lambda: 0,
        length_ms=lambda: 600_000,
        seek=lambda _ms: None,
        announce=said.append,
        schedule=schedule,
    )
    seeker.nudge(5_000)
    assert seeker.busy
    seeker.cancel()
    assert all(h.stopped for h in handles) and len(handles) == 2
    assert not seeker.busy and said == []
