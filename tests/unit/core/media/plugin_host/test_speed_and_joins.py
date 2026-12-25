"""Speed, gapless playback and crossfade inside the plugin helper.

The helper's own decode thread and audio callback, on real files, with no
sound card and no plugin: the test writes short tones to disk, runs the
:class:`Feeder`, and calls the engine's callback by hand as WASAPI would. What
it listens for is what a listener would: how long the sound lasts at each
speed and that its pitch is kept, that the place is kept when the speed
changes, that two files join with no silence between them, that a crossfade
really holds both, and that the change of track is reported when it is heard.
"""

from __future__ import annotations

import time
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("av")

from quill.core.media.plugin_host.engine import Engine  # noqa: E402
from quill.core.media.plugin_host.filters import tempo_filters  # noqa: E402
from quill.core.media.plugin_host.sources import Feeder  # noqa: E402
from quill.core.media.sound_effects import pitch_filters  # noqa: E402

RATE = 48000
BLOCK = 480  # 10 ms, as the helper runs
PER_SECOND = RATE // BLOCK


def _tone(path: Path, hz: float, seconds: float, *, rate: int = RATE, channels: int = 2) -> str:
    """A sine at *hz* written as a 16-bit WAV; returns the path as text."""
    t = np.arange(int(seconds * rate)) / rate
    wave_data = (np.sin(2 * np.pi * hz * t) * 0.5 * 32767).astype("<i2")
    frames = np.repeat(wave_data[:, None], channels, axis=1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(frames.tobytes())
    return str(path)


class Out:
    """The helper's stdout, kept as a list."""

    def __init__(self) -> None:
        self.messages: list[dict[str, object]] = []

    def post(self, message: dict[str, object]) -> None:
        self.messages.append(message)

    send = post

    def of(self, kind: str) -> list[dict[str, object]]:
        return [m for m in self.messages if m.get("ev") == kind]


class Listening(Engine):
    """The engine, keeping every block that reached the plugin chain."""

    def __init__(self, out: Out, *, queue_blocks: int = 20) -> None:
        super().__init__(out, rate=RATE, blocksize=BLOCK, queue_blocks=queue_blocks)
        self.heard: list[Any] = []

    def _process(self, signal: Any, frames: int) -> Any:
        self.heard.append(signal.T.copy())
        return super()._process(signal, frames)


class Rig:
    """An engine, its decode thread, and a hand that turns the audio callback."""

    def __init__(self, *, queue_blocks: int = 20) -> None:
        self.out = Out()
        self.engine = Listening(self.out, queue_blocks=queue_blocks)
        self.engine.paused = False
        self.feeder = Feeder(self.engine)
        self.feeder.start()
        #: For each block heard: (media position, the file's id).
        self.places: list[tuple[float, int]] = []
        self._buffer = np.zeros((BLOCK, 2), dtype=np.float32)

    def close(self) -> None:
        self.feeder.stop = True
        self.engine.cut()  # a decode thread waiting for room in the queue lets go
        self.feeder.join(5)

    def _turn(self) -> None:
        engine = self.engine
        before = len(engine.heard)
        engine._callback(self._buffer, BLOCK)
        if len(engine.heard) > before:
            self.places.append((engine.heard_pos, engine.heard_track))

    def pump(self, until: Callable[[], bool], *, seconds: float = 60.0) -> None:
        """Run callbacks until *until*; never faster than the decode thread fills the queue."""
        engine = self.engine
        deadline = time.monotonic() + seconds
        while not until():
            assert time.monotonic() < deadline, "the helper never got there"
            if not engine.queue and not engine.source_done and not engine.ops:
                time.sleep(0.001)
                continue
            self._turn()

    def settle(self) -> None:
        """Give the decode thread the moment it has, in real time, before the next block.

        A real callback comes every 10 ms; this hand is far faster, so after
        asking for something it waits until that has been taken up, turning the
        callback only when the decode thread has left it something to decide.
        """
        deadline = time.monotonic() + 30
        while self.feeder.requests or self.feeder.serving or self.engine.ops:
            assert time.monotonic() < deadline, "the decode thread never answered"
            if self.engine.ops:
                self._turn()
            else:
                time.sleep(0.001)

    def to_the_end(self) -> None:
        self.pump(lambda: bool(self.out.of("eof")))

    def blocks(self) -> int:
        return len(self.engine.heard)

    def sound(self, start: int = 0, stop: int | None = None) -> Any:
        return np.concatenate(self.engine.heard[start:stop])[:, 0]


@pytest.fixture
def rig() -> Any:
    made = Rig()
    try:
        yield made
    finally:
        made.close()


def _pitch(samples: Any) -> float:
    """The loudest frequency in *samples*, in Hz."""
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
    return float(np.argmax(spectrum) * RATE / len(samples))


def _level(samples: Any, hz: float) -> float:
    """How much of *hz* is in *samples* (1.0 = a full-scale sine)."""
    t = np.arange(len(samples)) / RATE
    return float(abs(np.dot(samples, np.exp(-2j * np.pi * hz * t))) * 2 / len(samples))


# -- speed ---------------------------------------------------------------------------


def test_the_speed_filters_stay_inside_what_one_step_does_well() -> None:
    assert tempo_filters(1.0) == []
    assert tempo_filters(2.0) == ["atempo=2.000000"]
    assert tempo_filters(5.0) == ["atempo=2.000000", "atempo=2.000000", "atempo=1.250000"]
    assert tempo_filters(0.25) == ["atempo=0.500000", "atempo=0.500000"]
    assert tempo_filters(0.3) == ["atempo=0.500000", "atempo=0.600000"]
    assert tempo_filters(float("nan")) == [] and tempo_filters(0) == []


@pytest.mark.parametrize("speed", [0.25, 0.5, 0.75, 1.5, 2.0, 3.0, 5.0])
def test_each_speed_changes_how_long_it_lasts_and_keeps_the_pitch(
    rig: Rig, tmp_path: Path, speed: float
) -> None:
    seconds = 2.0
    rig.engine.speed = speed
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, seconds), 0.0, 1)
    rig.to_the_end()
    heard = rig.blocks() / PER_SECOND
    assert heard == pytest.approx(seconds / speed, rel=0.06, abs=0.06)
    middle = rig.sound(rig.blocks() // 4, 3 * rig.blocks() // 4)
    assert _pitch(middle) == pytest.approx(440, abs=12)  # stretched, not sped up
    # The position is media time: it reaches the end of the file at any speed.
    assert rig.places[-1][0] == pytest.approx(seconds, abs=0.15)
    steps = np.diff([pos for pos, _track in rig.places])
    assert float(np.median(steps)) == pytest.approx(speed * BLOCK / RATE, rel=0.01)


def test_changing_the_speed_keeps_the_place_and_does_not_start_again(
    rig: Rig, tmp_path: Path
) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 4.0), 0.0, 1)
    rig.pump(lambda: bool(rig.places) and rig.places[-1][0] >= 1.5)
    at_change = rig.blocks()
    where = rig.places[-1][0]
    rig.engine.speed = 2.0
    rig.feeder.refilter()  # what the helper does for a "speed" command
    rig.to_the_end()
    after = [pos for pos, _track in rig.places[at_change:]]
    assert after[0] == pytest.approx(where, abs=0.05)  # carried on from where it was
    assert min(after) >= where - 0.05  # never back to the start
    assert len(after) / PER_SECOND == pytest.approx((4.0 - where) / 2.0, abs=0.12)
    assert rig.out.of("opened") == [{"ev": "opened", "id": 1, "duration": 4.0}]  # one open only


def test_the_pitch_effect_still_moves_the_pitch_at_another_speed(rig: Rig, tmp_path: Path) -> None:
    rig.engine.filters = pitch_filters(12)  # an octave up, speed kept
    rig.engine.speed = 2.0
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 2.0), 0.0, 1)
    rig.to_the_end()
    assert rig.blocks() / PER_SECOND == pytest.approx(1.0, abs=0.1)
    assert _pitch(rig.sound(25, 75)) == pytest.approx(880, abs=20)


def test_a_seek_at_another_speed_lands_where_it_was_asked(rig: Rig, tmp_path: Path) -> None:
    rig.engine.speed = 1.5
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 4.0), 0.0, 1)
    rig.pump(lambda: rig.blocks() >= 20)
    mark = rig.blocks()
    rig.feeder.seek(3.0, 1)
    rig.to_the_end()
    assert rig.places[mark][0] == pytest.approx(3.0, abs=0.03)
    assert (rig.blocks() - mark) / PER_SECOND == pytest.approx(1.0 / 1.5, abs=0.1)


# -- gapless ---------------------------------------------------------------------------


def test_the_next_file_follows_with_no_silence_and_is_reported_when_heard(
    rig: Rig, tmp_path: Path
) -> None:
    first = _tone(tmp_path / "a.wav", 440, 1.0, rate=44100, channels=1)  # another format
    second = _tone(tmp_path / "b.wav", 880, 1.0)
    rig.feeder.open(first, 0.0, 1)
    rig.feeder.cue(second, 0.0, 0.0, 2)
    rig.pump(lambda: bool(rig.out.of("track")))
    # Said at the first block of the new file, not before and not after.
    assert [track for _pos, track in rig.places].count(2) == 1
    assert rig.out.of("track") == [{"ev": "track", "id": 2, "path": second, "duration": 1.0}]
    assert not rig.out.of("eof")
    rig.to_the_end()
    assert rig.blocks() / PER_SECOND == pytest.approx(2.0, abs=0.05)  # nothing added between
    loudness = [float(np.abs(block).max()) for block in rig.engine.heard[:-1]]
    assert min(loudness) > 0.3  # no silent block anywhere, the join included
    tracks = [track for _pos, track in rig.places]
    change = tracks.index(2)
    assert tracks == [1] * change + [2] * (len(tracks) - change)
    assert rig.places[change][0] < 0.02  # the new file's own position, from its start
    assert rig.places[change - 1][0] == pytest.approx(1.0, abs=0.03)
    assert _pitch(rig.sound(change + 20, change + 70)) == pytest.approx(880, abs=20)
    assert len(rig.out.of("eof")) == 1 and len(rig.out.of("track")) == 1


def test_a_cued_file_may_start_part_way_in(rig: Rig, tmp_path: Path) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 0.5), 0.0, 1)
    rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 2.0), 1.5, 0.0, 2)
    rig.to_the_end()
    change = [track for _pos, track in rig.places].index(2)
    assert rig.places[change][0] == pytest.approx(1.5, abs=0.02)
    assert rig.blocks() / PER_SECOND == pytest.approx(1.0, abs=0.05)


def test_with_nothing_cued_the_file_just_ends(rig: Rig, tmp_path: Path) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 0.5), 0.0, 1)
    rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 0.5), 0.0, 0.0, 2)
    rig.feeder.cue("", 0.0, 0.0, 3)  # Player took it back: stop after this track
    rig.to_the_end()
    assert rig.blocks() / PER_SECOND == pytest.approx(0.5, abs=0.03)
    assert not rig.out.of("track")


def test_a_cue_that_cannot_be_opened_is_said_and_the_file_ends_as_usual(
    rig: Rig, tmp_path: Path
) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 0.5), 0.0, 1)
    rig.feeder.cue(str(tmp_path / "gone.wav"), 0.0, 0.0, 2)
    rig.to_the_end()
    assert [m["cmd"] for m in rig.out.of("error")] == ["cue"]
    assert not rig.out.of("track")


def test_what_follows_the_next_file_can_be_named_the_moment_it_is_heard(
    rig: Rig, tmp_path: Path
) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 0.5), 0.0, 1)
    rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 0.5), 0.0, 0.0, 2)
    rig.pump(lambda: bool(rig.out.of("track")))
    # Player, told of the change, names the third file at once: short tracks leave no time.
    rig.feeder.cue(_tone(tmp_path / "c.wav", 660, 0.5), 0.0, 0.25, 3)
    rig.to_the_end()
    assert [m["id"] for m in rig.out.of("track")] == [2, 3]
    assert rig.blocks() / PER_SECOND == pytest.approx(1.25, abs=0.05)  # the last pair overlapped


# -- crossfade ---------------------------------------------------------------------------


def test_a_crossfade_holds_both_files_and_is_as_loud_as_either(rig: Rig, tmp_path: Path) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 2.0), 0.0, 1)
    rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 2.0), 0.0, 1.0, 2)
    rig.to_the_end()
    # One second of overlap: three seconds in all, not four.
    assert rig.blocks() / PER_SECOND == pytest.approx(3.0, abs=0.06)
    tracks = [track for _pos, track in rig.places]
    change = tracks.index(2)
    assert change == pytest.approx(PER_SECOND, abs=3)  # reported as the overlap starts
    assert rig.places[change][0] < 0.02
    before = rig.sound(change - 40, change - 10)
    middle = rig.sound(change + 40, change + 60)
    after = rig.sound(change + 130, change + 160)
    assert _level(before, 440) > 0.45 and _level(before, 880) < 0.02
    assert _level(middle, 440) > 0.25 and _level(middle, 880) > 0.25  # both, together
    assert _level(after, 880) > 0.45 and _level(after, 440) < 0.02
    solo = float(np.sqrt(np.mean(before**2)))
    assert float(np.sqrt(np.mean(middle**2))) == pytest.approx(solo, rel=0.12)  # equal power
    assert len(rig.out.of("track")) == 1 and len(rig.out.of("eof")) == 1


def test_a_seek_during_the_crossfade_belongs_to_the_new_file(rig: Rig, tmp_path: Path) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 2.0), 0.0, 1)
    rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 3.0), 0.0, 1.0, 2)
    rig.pump(lambda: bool(rig.out.of("track")))
    rig.pump(lambda: rig.places[-1][0] >= 0.2)
    mark = rig.blocks()
    rig.feeder.seek(2.0, 2)
    rig.to_the_end()
    assert rig.places[mark] == (pytest.approx(2.0, abs=0.03), 2)  # the very next block
    landed = rig.sound(mark + 5, mark + 40)
    assert _level(landed, 880) > 0.45 and _level(landed, 440) < 0.02  # the old file stopped


# -- a seek between two files ----------------------------------------------------------


def test_a_seek_before_the_next_file_is_heard_goes_back_to_the_one_playing(
    tmp_path: Path,
) -> None:
    rig = Rig(queue_blocks=400)  # room to decode right through the join unheard
    try:
        rig.feeder.open(_tone(tmp_path / "a.wav", 440, 1.0), 0.0, 1)
        rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 1.0), 0.0, 0.0, 2)
        deadline = time.monotonic() + 30
        while rig.feeder.old is None:  # the decode thread is already in the next file
            assert time.monotonic() < deadline
            time.sleep(0.005)
        rig.feeder.seek(0.25, 1)  # the listener, still hearing the first file, goes back
        rig.settle()
        rig.pump(lambda: rig.blocks() >= 1)
        assert rig.places[0] == (pytest.approx(0.25, abs=0.03), 1)
        assert not rig.out.of("track")  # never said, so never taken back
        rig.to_the_end()
        tracks = [track for _pos, track in rig.places]
        assert tracks.count(1) == pytest.approx(75, abs=3) and tracks.count(2) > 90
        assert len(rig.out.of("track")) == 1  # and the next file still follows, once
    finally:
        rig.close()


def test_a_seek_for_a_file_already_left_does_not_move_the_new_one(rig: Rig, tmp_path: Path) -> None:
    rig.feeder.open(_tone(tmp_path / "a.wav", 440, 0.5), 0.0, 1)
    rig.feeder.cue(_tone(tmp_path / "b.wav", 880, 2.0), 0.0, 0.0, 2)
    rig.pump(lambda: bool(rig.places) and rig.places[-1] == (pytest.approx(0.5, abs=0.02), 2))
    mark = rig.blocks()
    rig.feeder.seek(0.1, 1)  # sent a moment too late: Player still thought file 1 was playing
    rig.settle()
    rig.pump(lambda: rig.blocks() >= mark + 5)
    assert rig.places[mark] == (pytest.approx(0.5, abs=0.05), 2)
