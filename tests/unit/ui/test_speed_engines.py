"""Every engine plays the family's speed scale, and a high speed is never silent.

libmpv keeps the pitch with ``scaletempo2``, which plays silence above its own
ceiling (8x on the bundled libmpv 0.41: audio at 8x, silence at 8.25x). The
mpv engines name that filter with ``max-speed`` set to the listener's Fastest
speed whenever the Fastest speed passes that ceiling. Until this change both
mpv engines also clamped every speed to 4x, so Cast's Speed Up past 4
announced 4.05x to 5x while still playing 4x.

The Windows engines (``wx.media`` and Media Foundation) stop at 4x and the
player says so rather than announcing a speed it is not playing.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.media import speed_prefs
from quill.core.paths import app_data_dir


class _FakeMpv:
    def __init__(self) -> None:
        self.props: list[tuple[str, str]] = []

    def set_str(self, name: str, value: str) -> int:
        self.props.append((name, value))
        return 0

    def last(self, name: str) -> str | None:
        values = [value for key, value in self.props if key == name]
        return values[-1] if values else None


def _audio_engine() -> Any:
    pytest.importorskip("wx")
    from quill.ui.audio.mpv_engine import MpvAudioEngine

    engine = MpvAudioEngine.__new__(MpvAudioEngine)
    engine._mpv = _FakeMpv()
    engine._af_chain = ""
    engine._tempo_top = 0.0
    return engine


def _radio_engine() -> Any:
    pytest.importorskip("wx")
    from quill.ui.radio.mpv_radio_engine import MpvRadioEngine

    engine = MpvRadioEngine.__new__(MpvRadioEngine)
    engine._mpv = _FakeMpv()
    engine._af_chain = ""
    engine._tempo_top = 0.0
    engine._bounded = True
    return engine


@pytest.mark.parametrize("make", [_audio_engine, _radio_engine])
def test_five_times_plays_at_five_times(make: Any) -> None:
    speed_prefs.save(app_data_dir(), speed_prefs.SpeedPrefs())
    engine = make()
    engine.set_rate(4.5)
    assert engine._mpv.last("speed") == "4.50"
    engine.set_rate(5.0)
    assert engine._mpv.last("speed") == "5.00"
    engine.set_rate(9.0)
    assert engine._mpv.last("speed") == "5.00"  # the Fastest speed
    # At the default scale libmpv's own filter already reaches 8x, so the
    # audio path is left exactly as it was.
    assert engine._mpv.last("af") in (None, "")


@pytest.mark.parametrize("make", [_audio_engine, _radio_engine])
def test_a_higher_fastest_speed_moves_the_pitch_filter_with_it(make: Any) -> None:
    speed_prefs.save(app_data_dir(), speed_prefs.SpeedPrefs(fastest=20.0))
    engine = make()
    engine.set_rate(12.0)
    assert engine._mpv.last("af") == "scaletempo2=max-speed=20"
    assert engine._mpv.last("speed") == "12.00"


def test_the_filter_stays_on_the_end_of_the_sound_chain() -> None:
    speed_prefs.save(app_data_dir(), speed_prefs.SpeedPrefs(fastest=10.0))
    engine = _audio_engine()
    engine.set_audio_filters("lavfi=[volume=2]")
    assert engine._mpv.last("af") == "lavfi=[volume=2],scaletempo2=max-speed=10"
    radio = _radio_engine()
    radio.set_filter_graph("volume=2")
    assert radio._mpv.last("af") == "lavfi=[volume=2],scaletempo2=max-speed=10"


def test_the_windows_engines_stop_at_four_and_say_so() -> None:
    pytest.importorskip("wx")
    from quill.core.media.speed_scale import WINDOWS_ENGINE_MAX_SPEED
    from quill.ui.speed_prefs import engine_limit_note

    class _Windows:
        def max_speed(self) -> float:
            return WINDOWS_ENGINE_MAX_SPEED

    assert engine_limit_note(_Windows(), 3.0) == ""
    note = engine_limit_note(_Windows(), 5.0)
    assert "up to 4 times" in note and "mpv" in note
    assert engine_limit_note(object(), 5.0) == ""  # an engine that cannot say claims nothing

    from quill.ui.audio.winrt_engine import WinRtMediaEngine

    assert WinRtMediaEngine.max_speed == WINDOWS_ENGINE_MAX_SPEED
    assert "up to 4 times" in engine_limit_note(WinRtMediaEngine, 4.5)
