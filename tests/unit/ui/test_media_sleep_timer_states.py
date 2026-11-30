"""The sleep timer stops Radio in every state that has a station on or coming."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.media_sleep_timer import SleepTimerController
from quill.ui.radio.playback_state import RadioPlayerState
from tests.wx_session import shared_wx_app


@pytest.mark.parametrize(
    "state",
    [
        RadioPlayerState.CONNECTING,
        RadioPlayerState.BUFFERING,
        RadioPlayerState.PLAYING,
        RadioPlayerState.RECONNECTING,
        RadioPlayerState.PAUSED,
    ],
)
def test_the_timer_stops_radio_in_every_live_state(state) -> None:
    shared_wx_app()
    stopped: list[bool] = []
    radio = SimpleNamespace(state=SimpleNamespace(state=state), stop=lambda: stopped.append(True))
    timer = SleepTimerController(
        get_radio_controller=lambda: radio, get_podcast_controller=lambda: None
    )
    assert [name for name, _c in timer._active_controllers()] == ["radio"]
    timer._finish()
    assert stopped == [True]


def test_an_idle_radio_is_left_alone() -> None:
    shared_wx_app()
    radio = SimpleNamespace(state=SimpleNamespace(state=RadioPlayerState.STOPPED))
    timer = SleepTimerController(
        get_radio_controller=lambda: radio, get_podcast_controller=lambda: None
    )
    assert timer._active_controllers() == []
