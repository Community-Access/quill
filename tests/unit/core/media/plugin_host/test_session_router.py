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
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import pytest

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.errors import PluginHostError
from quill.core.media.plugin_host.params import ParameterEditorModel
from quill.core.media.plugin_host.remote import HelperParameterSource
from quill.core.media.plugin_host.router import (
    FALLBACK_WORDS,
    ChainEntry,
    HelperEngine,
    NextTrack,
    PluginRoute,
    mpv_gain,
)
from quill.core.media.plugin_host.session import HELPER_MODULE, PluginHostSession, helper_argv

FAKE = str(Path(__file__).with_name("fake_helper.py"))
_sessions: list[PluginHostSession] = []


@pytest.fixture(autouse=True)
def close_test_helpers() -> Iterator[None]:
    """Every fake helper belongs to one test, even on assertion failure.

    Leaving them running floods the worker with heartbeat threads and child
    processes, interfering with subsequent tests and watchdog timing.
    """
    try:
        yield
    finally:
        for session in reversed(_sessions):
            session.close()
        _sessions.clear()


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
    session = PluginHostSession(
        argv=[sys.executable, FAKE],
        on_lost=on_lost,
        on_event=on_event,
        spawn=_spawn,
        stall_seconds=stall,
    )
    _sessions.append(session)
    return session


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
        #: What follows the playing file, as Player would answer (None: nothing).
        self.next: NextTrack | None = None
        #: What Player loads when the helper is heard in the next file ("" = nothing).
        self.then_load: str | None = None
        self.at_advance: list[tuple[int, int]] = []  # (position, length) Player saw then
        self._lock = threading.RLock()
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
            next_track=lambda: self.next,
            on_advanced=self._advanced,
        )

    def _advanced(self) -> None:
        """Player's end-of-track steps: save the old file's place, load what follows."""
        self.at_advance.append((self.route.position_ms(), self.route.length_ms()))
        path = self.next.path if self.then_load is None and self.next else self.then_load
        if path:
            self.route.load(path)

    def asked(self, cmd: str) -> list[dict[str, object]]:
        """Every *cmd* the helper has answered so far, as Player sent it."""
        return [
            m["got"]  # type: ignore[misc]
            for m in list(self.events)
            if m.get("ev") == "ack" and m.get("cmd") == cmd and isinstance(m.get("got"), dict)
        ]

    def near_the_end(self, path: str = "one.mp3") -> None:
        """Play *path* through the helper to ten seconds before its end."""
        self.start()
        assert self.route.load(path)
        assert self.wait_for(lambda: self.loaded == [600_000])
        self.route.play()
        self.route.seek(590_000)
        assert self.wait_for(lambda: self.route.position_ms() >= 590_000)

    def _call_soon(self, fn: Callable[[], None]) -> None:
        with self._lock:  # one at a time, as the UI thread would run them
            fn()

    def wait_for(self, check: Callable[[], bool], seconds: float = 10.0) -> bool:
        # Test commands act like the UI thread: never observe a callback halfway
        # through updating the route, including startup and failure recovery.
        def after_callback() -> bool:
            with self._lock:
                return check()

        return _until(after_callback, seconds)

    def _finished(self) -> None:
        self.finished += 1

    def start(self, *entries: ChainEntry) -> None:
        assert self.route.start(list(entries) or [ChainEntry("C:/p/Nova.vst3", "TDR Nova")])
        assert self.wait_for(lambda: not self.route.starting, 20)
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
    assert h.wait_for(lambda: h.route.position_ms() >= 42_000)  # the fake adds 12.5 s
    assert h.route.is_playing()
    assert h.loaded == []  # a handover is not a new load: the panel is not told
    h.route.pause()
    assert not h.route.is_playing()


def test_a_new_file_through_the_helper_reports_its_length() -> None:
    h = Harness()
    h.start()
    assert h.route.load("song.flac")
    assert h.wait_for(lambda: h.loaded == [600_000])


def test_a_crash_goes_back_to_libmpv_at_the_heard_position_and_says_so_once() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 30_000, 600_000, True
    h.route.load("book.mp3")
    h.start()
    assert h.wait_for(lambda: h.route.position_ms() >= 42_000)
    session = h.route.session
    assert session is not None
    session.send("crash")
    assert h.wait_for(lambda: h.route.helper is None)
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
    assert h.wait_for(lambda: h.route.helper is None)
    assert h.said == ["The plugin chain stopped responding; playing without it."]
    assert h.mpv.loads[-1] == "book.mp3"


def test_a_plugin_that_will_not_load_is_said_and_set_aside() -> None:
    h = Harness()
    assert h.route.start([ChainEntry("C:/p/broken.vst3", "Broken")])
    assert h.wait_for(lambda: not h.route.starting)
    assert h.route.helper is None
    assert h.said and h.said[0].startswith("Broken could not be loaded")
    assert "C:/p/broken.vst3" in h.route.needs_attention


def test_streams_play_through_libmpv_said_once() -> None:
    h = Harness()
    h.start()
    h.route.load("https://example.org/show.mp3")
    assert not h.route.on_helper and h.mpv.loads == ["https://example.org/show.mp3"]
    h.route.load("https://example.org/next.mp3")
    assert h.said == [FALLBACK_WORDS["stream"]]  # once, not per item
    h.route.load("book.mp3")
    assert h.route.on_helper


# -- speed: the plugins stay on --------------------------------------------------


def test_another_speed_stays_on_the_helper_and_nothing_is_said() -> None:
    h = Harness()
    h.start()
    h.route.load("book.mp3")
    assert h.wait_for(lambda: h.loaded == [600_000])
    h.route.play()
    for speed in (1.5, 0.25, 5.0, 1.0):
        h.route.set_rate(speed)
        assert h.route.on_helper and h.mpv.rate == speed  # libmpv knows too, for a fallback
    assert h.wait_for(lambda: [m["rate"] for m in h.asked("speed")] == [1.5, 0.25, 5.0, 1.0])
    assert h.mpv.loads == [] and h.said == []  # never back to libmpv, never a sentence
    assert len(h.asked("open")) == 1  # and the file was not started again
    assert "speed" not in FALLBACK_WORDS


def test_a_helper_started_at_another_speed_is_told_the_speed() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 30_000, 600_000, True
    h.route.load("book.mp3")
    h.route.set_rate(2.0)  # chosen before plugins were turned on
    h.start()
    assert h.route.on_helper
    assert h.wait_for(lambda: [m["rate"] for m in h.asked("speed")] == [2.0])


class _Reports:
    """A session as far as the position readout reads it."""

    position = 100.0
    position_at = 50.0
    position_since = 0
    position_track = 0

    def __init__(self) -> None:
        self.sent: list[tuple[str, dict[str, object]]] = []

    def next_id(self) -> int:
        return len(self.sent) + 1

    def send(self, cmd: str, *, ident: int | None = None, **fields: object) -> int:
        self.sent.append((cmd, fields))
        return len(self.sent)


def test_the_position_moves_on_at_the_speed_between_two_reports() -> None:
    now = [50.0]
    engine = HelperEngine(_Reports(), clock=lambda: now[0])  # type: ignore[arg-type]
    engine.play()
    now[0] = 50.2  # a fifth of a second since the helper last said where it was
    assert engine.position_ms() == 100_200
    engine.set_rate(3.0)
    assert engine.position_ms() == 100_600  # three times as much of the file went by
    engine.pause()
    assert engine.position_ms() == 100_000


def test_a_seek_names_the_file_it_is_for() -> None:
    session = _Reports()
    engine = HelperEngine(session)  # type: ignore[arg-type]
    opened = engine.open("book.mp3", start_ms=0, paused=False)
    engine.seek(5_000)
    assert session.sent[-1] == ("seek", {"pos": 5.0, "track": opened})


def test_between_two_files_the_position_is_never_one_files_place_in_the_other() -> None:
    session = _Reports()
    engine = HelperEngine(session, clock=lambda: 50.0)  # type: ignore[arg-type]
    opened = engine.open("one.mp3", start_ms=0, paused=False)
    engine.opened(200.0)
    session.position, session.position_since, session.position_track = 199.9, opened, opened
    assert engine.position_ms() == 199_900
    engine.hold_end()  # the helper is heard in the next file; Player has not moved on yet
    assert engine.position_ms() == 200_000
    engine.adopt(7, 150_000, 30_000)  # Player took it up; the last report is still the old file's
    assert engine.length_ms() == 150_000
    assert engine.position_ms() == 30_000  # where the new file began, not 199.9 s of 150
    session.position, session.position_track = 30.25, 7  # the first report from inside it
    assert engine.position_ms() == 30_250
    # And before Player has moved on, a report from the next file reads as this one's end.
    engine.open("one.mp3", start_ms=0, paused=False)
    engine.opened(200.0)
    session.position_since, session.position_track = 10_000, 99
    assert engine.position_ms() == 200_000


# -- the file that follows: gapless, and crossfade -------------------------------------


def test_near_the_end_the_helper_is_told_what_follows() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3")
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1)
    cue = h.asked("cue")[0]
    assert (cue["path"], cue["start"], cue["fade"]) == ("two.mp3", 0.0, 0.0)
    assert not h.route.crossfade_cued  # gapless: no mix asked for
    time.sleep(0.4)
    assert len(h.asked("cue")) == 1  # told once, not on every position report


def test_far_from_the_end_nothing_is_asked() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3")
    h.start()
    h.route.load("one.mp3")
    assert h.wait_for(lambda: h.loaded == [600_000])
    h.route.play()
    time.sleep(0.5)  # the fake is 12.5 s in, of 600
    assert h.asked("cue") == []


def test_the_helper_going_on_is_player_moving_on_with_no_second_open() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3")
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1)
    session = h.route.session
    assert session is not None
    session.send("advance")  # the next file's first block is heard
    assert h.wait_for(lambda: h.loaded == [600_000, 300_000])
    # While Player moved on, the file it was leaving stood at its end.
    assert h.at_advance == [(600_000, 600_000)]
    assert h.route.carried_over and h.route.on_helper and h.route.is_playing()
    assert h.route.length_ms() == 300_000
    assert h.wait_for(lambda: 400 <= h.route.position_ms() <= 2_000)  # the new file's own place
    assert [m["path"] for m in h.asked("open")] == ["one.mp3"]  # handed over, not reopened
    assert h.finished == 0 and h.said == [] and h.mpv.loads == []
    # The next load is an ordinary one again.
    h.route.load("three.mp3")
    assert not h.route.carried_over
    assert h.wait_for(lambda: [m["path"] for m in h.asked("open")] == ["one.mp3", "three.mp3"])


def test_a_crossfade_is_asked_of_the_helper_and_libmpv_is_not_doubled() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3", fade_ms=4_000)
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1)
    assert h.asked("cue")[0]["fade"] == 4.0
    assert h.route.crossfade_cued
    assert h.route.refuses_handoff()  # no second libmpv beside the helper
    assert h.said == []  # and nothing to say: the two tracks do overlap


def test_what_follows_can_change_or_go_away_before_the_end() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3", fade_ms=4_000)
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1)
    h.next = NextTrack("three.mp3")  # the listener moved a row
    assert h.wait_for(lambda: [m["path"] for m in h.asked("cue")] == ["two.mp3", "three.mp3"])
    assert not h.route.crossfade_cued
    h.next = None  # Stop After This Track
    assert h.wait_for(lambda: [m["path"] for m in h.asked("cue")] == ["two.mp3", "three.mp3", ""])
    session = h.route.session
    assert session is not None
    session.send("advance")  # nothing is cued: the fake has nothing to go on to
    time.sleep(0.3)
    assert h.at_advance == [] and h.loaded == [600_000]


def test_a_stream_that_follows_is_left_to_the_plain_way() -> None:
    h = Harness()
    h.next = NextTrack("https://example.org/next.mp3")
    h.near_the_end()
    time.sleep(0.6)
    assert h.asked("cue") == []


def test_a_cued_file_that_starts_part_way_in_is_not_sought_twice() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3", start_ms=90_000)
    h.route._on_loaded = lambda length: (h.loaded.append(length), h.route.seek(90_000))[0]  # type: ignore[method-assign]
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1 and h.asked("cue")[0]["start"] == 90.0)
    seeks = len(h.asked("seek"))
    session = h.route.session
    assert session is not None
    session.send("advance")
    assert h.wait_for(lambda: h.loaded[-1] == 300_000)
    h.route.pause()  # one more command, so every earlier one has been answered
    assert h.wait_for(lambda: len(h.asked("pause")) == 1)
    assert len(h.asked("seek")) == seeks  # the helper began it there already
    h.route.seek(90_000)  # a later seek to the same place is the listener's own
    assert h.wait_for(lambda: len(h.asked("seek")) == seeks + 1)


def test_player_loading_something_else_opens_it_the_plain_way() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3")
    h.then_load = "other.mp3"  # the order changed in the last moment
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1)
    session = h.route.session
    assert session is not None
    session.send("advance")
    assert h.wait_for(lambda: [m["path"] for m in h.asked("open")] == ["one.mp3", "other.mp3"])
    assert not h.route.carried_over
    assert h.wait_for(lambda: h.loaded == [600_000, 600_000])


def test_player_loading_nothing_puts_the_helper_back_at_the_end_of_its_file() -> None:
    h = Harness()
    h.next = NextTrack("two.mp3")
    h.then_load = ""  # Stop After This Track, pressed in the last moment
    h.near_the_end()
    assert h.wait_for(lambda: len(h.asked("cue")) == 1)
    session = h.route.session
    assert session is not None
    session.send("advance")
    assert h.wait_for(lambda: len(h.asked("open")) == 2)
    again = h.asked("open")[1]
    assert (again["path"], again["start"], again["paused"]) == ("one.mp3", 600.0, True)
    assert not h.route.is_playing()
    time.sleep(0.2)
    assert h.loaded == [600_000]  # not a new load: Player still shows the file that ended


def test_a_file_the_helper_cannot_open_plays_through_libmpv() -> None:
    h = Harness()
    h.start()
    h.route.load("missing.mp3")
    assert h.wait_for(lambda: not h.route.on_helper)
    assert h.mpv.loads == ["missing.mp3"]
    assert h.said == [FALLBACK_WORDS["open"]]


def test_an_item_libmpv_plays_with_plugins_on_dips_and_says_so_once() -> None:
    h = Harness()
    h.start()
    h.route.load("https://example.org/show.mp3")  # a stream: not through the helper
    h.said.clear()
    assert h.route.refuses_handoff() and h.route.refuses_handoff()
    assert h.said == [FALLBACK_WORDS["crossfade"]]


def test_turning_plugins_off_hands_back_quietly() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 1_000, 600_000, False
    h.route.load("song.flac")
    h.start()
    assert h.wait_for(lambda: h.route.position_ms() >= 13_000)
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
    assert h.wait_for(lambda: h.route.device_name == "Headphones (USB)")
    assert h.route.helper is not None and h.route.on_helper  # plugins kept
    assert h.said == []  # the listener chose it


def test_a_sound_card_the_helper_cannot_open_falls_back_once() -> None:
    h = Harness()
    h.mpv.now, h.mpv.length, h.mpv.playing = 2_000, 600_000, True
    h.route.load("book.mp3")
    h.start()
    h.route._device_for = lambda name: "broken card"
    h.route.set_audio_device("wasapi/{gone}")
    assert h.wait_for(lambda: h.route.helper is None)
    assert not h.route.on_helper and h.mpv.loads[-1] == "book.mp3"
    assert h.said == [FALLBACK_WORDS["device"]]
