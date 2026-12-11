"""What's Being Recorded? (Capture PRD, Audio Sources)."""

from __future__ import annotations

import time

from quill.core.capture_whats_recorded import SourceState, describe


def test_contributing_sources_come_first_then_the_rest_in_order():
    states = [
        SourceState("Microphone, USB Mic", "muted"),
        SourceState("Browser", "quiet"),
        SourceState("Music", "contributing"),
        SourceState("Game", "lost"),
    ]
    assert describe(states, recording=True) == (
        "Recording: Music, contributing; Microphone, USB Mic, muted in the recording; "
        "Browser, quiet; Game, disconnected, recording silence; screen reader out."
    )


def test_before_a_take_it_says_what_would_be_recorded():
    states = [SourceState("USB Mic", "included"), SourceState("Music", "not running")]
    assert describe(states, recording=False, reader_included=True) == (
        "Not recording. When you record: USB Mic, included; Music, not running; screen reader in."
    )
    assert describe([], recording=False) == "No sound source is chosen to record."


def test_a_wav_stream_knows_when_sound_last_reached_it(tmp_path):
    import numpy as np

    from quill.platform.windows.demo_audio import HEARD_PEAK, WavStream

    stream = WavStream(tmp_path / "a.wav")
    stream.write(bytes(4 * 480), time.time())  # silence
    assert stream.last_heard is None
    loud = np.full(960, HEARD_PEAK * 4, dtype=np.int16).tobytes()
    stream.muted = True
    stream.write(loud, time.time())
    assert stream.last_heard is None  # muted sound does not reach the file
    stream.muted = False
    stream.write(loud, time.time())
    assert stream.last_heard is not None
    stream.finish()
