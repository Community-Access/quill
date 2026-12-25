"""The helper session, its watchdog, and the route between libmpv and the helper.

The child is ``fake_helper.py``: a real process, so "the helper died" is a
real kill and a real broken pipe, and "the helper hung" is a real stopped
heartbeat, but it loads no plugin and plays nothing.
"""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.errors import PluginHostError
from quill.core.media.plugin_host.params import ParameterEditorModel
from quill.core.media.plugin_host.remote import HelperParameterSource
from quill.core.media.plugin_host.router import (
    FALLBACK_WORDS,
    ChainEntry,
    PluginRoute,
    mpv_gain,
)
from quill.core.media.plugin_host.session import HELPER_MODULE, PluginHostSession, helper_argv

FAKE = str(Path(__file__).with_name("fake_helper.py"))


def _spawn(argv: Sequence[str]) -> subprocess.Popen[bytes]:
    return subprocess.Popen(  # noqa: S603 - fixed argv: this interpreter and a test script
        list(argv),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        bufsize=0,
    )


def _session(
    on_lost: Callable[[str], None] | None = None,
    on_event: Callable[[protocol.Message], None] | None = None,
    *,
    stall: float = 2.0,
) -> PluginHostSession:
    return PluginHostSession(
        argv=[sys.executable, FAKE],
        on_lost=on_lost,
        on_event=on_event,
        spawn=_spawn,
        stall_seconds=stall,
    )


def _until(check: Callable[[], bool], seconds: float = 10.0) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return True
        time.sleep(0.01)
    return check()


def test_helper_argv_runs_the_helper_module_with_this_python() -> None:
    argv = helper_argv(blocksize=240)
    assert argv[:3] == [sys.executable, "-m", HELPER_MODULE]
    assert argv[argv.index("--blocksize") + 1] == "240"


def test_start_waits_for_ready_and_close_is_not_a_loss() -> None:
    lost: list[str] = []
    session = _session(lost.append)
    assert session.start(timeout=20)["rate"] == 48000
    assert session.alive
    session.close()
    assert lost == []


def test_a_killed_helper_is_reported_once() -> None:
    lost: list[str] = []
    done = threading.Event()

    def on_lost(reason: str) -> None:
        lost.append(reason)
        done.set()

    session = _session(on_lost)
    session.start(timeout=20)
    session.send("crash")
    assert done.wait(10)
    assert len(lost) == 1 and "exit code 3" in lost[0]
    with pytest.raises(PluginHostError):
        session.send("play")
    assert lost == [lost[0]]  # still once


def test_the_watchdog_ends_a_helper_whose_audio_stopped() -> None:
    lost: list[str] = []
    done = threading.Event()

    def on_lost(reason: str) -> None:
        lost.append(reason)
        done.set()

    session = _session(on_lost, stall=0.6)
    session.start(timeout=20)
    time.sleep(1.0)  # a moving heartbeat is left alone
    assert session.alive and not session.stalled
    started = time.monotonic()
    session.send("hang")
    assert done.wait(10)
    assert session.stalled and lost == ["The plugin helper stopped responding."]
    assert time.monotonic() - started < 5


def test_the_watchdog_waits_while_a_chain_loads() -> None:
    session = _session(stall=0.4)
    session.start(timeout=20)
    try:
        with session.loading():
            session.send("hang")
            time.sleep(1.2)
            assert session.alive and not session.stalled
    finally:
        session.close()


def test_parameter_editor_through_the_helper() -> None:
    session = _session()
    session.start(timeout=20)
    try:
        model = ParameterEditorModel("Fake", HelperParameterSource(session, 0))
        assert model.get("mix").value_words == "50%"
        assert model.step("mix", +1, big=True).value_words == "60%"
    finally:
        session.close()


# -- the route ------------------------------------------------------------------


class FakeMpv:
    """Player's libmpv engine, as far as the route touches it."""

    def __init__(self) -> None:
        self.loads: list[str] = []
        self.seeks: list[tuple[int, bool | None]] = []
        self.closed = 0
        self.now = 0
        self.length = 0
        self.playing = False
        self.volume = 100
        self.rate = 1.0
        self.filters = ""
        self.device = ""

    def load(self, path: str) -> bool:
        self.loads.append(path)
        return True

    def close(self) -> None:
        self.closed += 1
        self.length = 0

    def play(self) -> None:
        self.playing = True

    def pause(self) -> None:
        self.playing = False

    def stop(self) -> None:
        self.playing = False

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        self.seeks.append((ms, resume))

    def position_ms(self) -> int:
        return self.now

    def length_ms(self) -> int:
        return self.length

    def is_playing(self) -> bool:
        return self.playing

    def set_volume(self, percent: int) -> None:
        self.volume = percent

    def set_rate(self, rate: float) -> None:
        self.rate = rate

    def set_audio_filters(self, chain: str) -> None:
        self.filters = chain

    def audio_device(self) -> str:
        return self.device

    def set_audio_device(self, name: str) -> None:
        self.device = name


class Harness:
    """A route over FakeMpv and the fake helper, with call_soon run inline."""

    def __init__(self) -> None:
        self.mpv = FakeMpv()
        self.said: list[str] = []
        self.loaded: list[int] = []
        self.finished = 0
        self.lost: list[list[str]] = []
        self.events: list[protocol.Message] = []
        self._lock = threading.Lock()
        self.route = PluginRoute(
            direct=self.mpv,
            make_session=lambda on_lost, on_event, _device: _session(
                on_lost, lambda m: (self.events.append(m), on_event(m))
            ),
            announce=self.said.append,
            call_soon=self._call_soon,
            run_soon=lambda work: threading.Thread(target=work, daemon=True).start(),
            on_loaded=self.loaded.append,
            on_finished=self._finished,
            on_error=self.said.append,
            on_lost=lambda _reason, paths: self.lost.append(paths),
        )

    def _call_soon(self, fn: Callable[[], None]) -> None:
        with self._lock:  # one at a time, as the UI thread would run them
            fn()

    def _finished(self) -> None:
        self.finished += 1

    def start(self, *entries: ChainEntry) -> None:
        assert self.route.start(list(entries) or [ChainEntry("C:/p/Nova.vst3", "TDR Nova")])
        assert _until(lambda: self.route.helper is not None or not self.route.starting, 20)
        assert self.route.helper is not None, self.said


def test_mpv_gain_is_cubic_like_libmpv() -> None:
    assert mpv_gain(100) == 1.0
    assert mpv_gain(50) == pytest.approx(0.125)
    assert mpv_gain(0) == 0.0


def test_starting_moves_a_playing_file_onto_the_helper_where_it_was() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 30_000, 600_000, True
    h.route.load("book.mp3")
    h.start()
    assert h.route.on_helper and h.mpv.closed >= 1
    assert _until(lambda: h.route.position_ms() >= 42_000)  # the fake adds 12.5 s
    assert h.route.is_playing()
    assert h.loaded == []  # a handover is not a new load: the panel is not told
    h.route.pause()
    assert not h.route.is_playing()


def test_a_new_file_through_the_helper_reports_its_length() -> None:
    h = Harness()
    h.start()
    assert h.route.load("song.flac")
    assert _until(lambda: h.loaded == [600_000])


def test_a_crash_goes_back_to_libmpv_at_the_heard_position_and_says_so_once() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 30_000, 600_000, True
    h.route.load("book.mp3")
    h.start()
    assert _until(lambda: h.route.position_ms() >= 42_000)
    session = h.route.session
    assert session is not None
    session.send("crash")
    assert _until(lambda: h.route.helper is None)
    assert h.mpv.loads[-1] == "book.mp3" and not h.route.on_helper
    h.route.direct_loaded(600_000)  # libmpv finished loading: it resumes in place
    ms, resume = h.mpv.seeks[-1]
    assert 42_000 <= ms <= 43_000 and resume is True
    assert h.loaded == []  # the panel already has this file
    assert h.said == ["TDR Nova stopped working; playing without it."]
    assert h.lost == [["C:/p/Nova.vst3"]]
    # A plugin needing attention is not loaded again in a loop.
    assert not h.route.start([ChainEntry("C:/p/Nova.vst3", "TDR Nova")])
    assert h.said == ["TDR Nova stopped working; playing without it."]


def test_a_hung_plugin_is_ended_and_libmpv_takes_over() -> None:
    h = Harness()
    h.route._make_session = lambda on_lost, on_event, _d: _session(on_lost, on_event, stall=0.5)  # type: ignore[method-assign]
    h.mpv.now, h.mpv.length, h.mpv.playing = 5_000, 600_000, True
    h.route.load("book.mp3")
    h.start(ChainEntry("a.vst3", "A"), ChainEntry("b.vst3", "B"))
    session = h.route.session
    assert session is not None
    session.send("hang")
    assert _until(lambda: h.route.helper is None)
    assert h.said == ["The plugin chain stopped responding; playing without it."]
    assert h.mpv.loads[-1] == "book.mp3"


def test_a_plugin_that_will_not_load_is_said_and_set_aside() -> None:
    h = Harness()
    assert h.route.start([ChainEntry("C:/p/broken.vst3", "Broken")])
    assert _until(lambda: not h.route.starting)
    assert h.route.helper is None
    assert h.said and h.said[0].startswith("Broken could not be loaded")
    assert "C:/p/broken.vst3" in h.route.needs_attention


def test_streams_and_other_speeds_play_through_libmpv_said_once() -> None:
    h = Harness()
    h.start()
    h.route.load("https://example.org/show.mp3")
    assert not h.route.on_helper and h.mpv.loads == ["https://example.org/show.mp3"]
    h.route.load("https://example.org/next.mp3")
    assert h.said == [FALLBACK_WORDS["stream"]]  # once, not per item
    h.route.load("book.mp3")
    assert h.route.on_helper
    h.route.set_rate(1.5)
    assert not h.route.on_helper and h.mpv.rate == 1.5
    assert h.said[-1] == FALLBACK_WORDS["speed"]


def test_a_file_the_helper_cannot_open_plays_through_libmpv() -> None:
    h = Harness()
    h.start()
    h.route.load("missing.mp3")
    assert _until(lambda: not h.route.on_helper)
    assert h.mpv.loads == ["missing.mp3"]
    assert h.said == [FALLBACK_WORDS["open"]]


def test_crossfade_is_refused_while_plugins_are_on() -> None:
    h = Harness()
    assert h.route.refuses_handoff() and h.route.refuses_handoff()
    assert h.said == [FALLBACK_WORDS["crossfade"]]


def test_turning_plugins_off_hands_back_quietly() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 1_000, 600_000, False
    h.route.load("song.flac")
    h.start()
    assert _until(lambda: h.route.position_ms() >= 13_000)
    h.route.stop_plugins()
    assert h.route.helper is None and h.mpv.loads[-1] == "song.flac"
    h.route.direct_loaded(600_000)
    ms, resume = h.mpv.seeks[-1]
    assert ms >= 13_000 and resume is False  # paused stays paused
    assert h.said == []


def test_volume_and_effects_reach_both_engines() -> None:
    h = Harness()
    h.start()
    h.route.set_volume(40)
    h.route.set_audio_filters("lavfi=[volume=3dB]")
    assert h.mpv.volume == 40 and h.mpv.filters == "lavfi=[volume=3dB]"
    assert h.route.audio_filters() == "lavfi=[volume=3dB]"
    assert h.route.audio_device() == ""  # anything else is libmpv's


def test_a_new_sound_card_moves_the_plugins_with_it_quietly() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 2_000, 600_000, True
    h.route.load("book.mp3")
    h.start()
    assert h.route.device_name == "Speakers (Fake)"
    h.route._device_for = lambda name: "Headphones (USB)" if name else ""
    h.route.set_audio_device("wasapi/{headset}")
    assert h.mpv.device == "wasapi/{headset}"
    assert _until(lambda: h.route.device_name == "Headphones (USB)")
    assert h.route.helper is not None and h.route.on_helper  # plugins kept
    assert h.said == []  # the listener chose it


def test_a_sound_card_the_helper_cannot_open_falls_back_once() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 2_000, 600_000, True
    h.route.load("book.mp3")
    h.start()
    h.route._device_for = lambda name: "broken card"
    h.route.set_audio_device("wasapi/{gone}")
    assert _until(lambda: h.route.helper is None)
    assert not h.route.on_helper and h.mpv.loads[-1] == "book.mp3"
    assert h.said == [FALLBACK_WORDS["device"]]
