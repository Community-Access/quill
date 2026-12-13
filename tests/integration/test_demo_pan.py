"""Use the real recovery and export path with synthetic stereo samples."""

import struct
import wave
from pathlib import Path

import pytest

from quill.core.demo_pan import PanSettings, apply_pan
from quill.core.demo_recording import DemoPlan, SoundSource
from quill.core.demo_recording_session import (
    SegmentRecord,
    SessionRecord,
    plan_to_dict,
    work_folder,
)
from quill.core.speech.ffmpeg import find_ffmpeg, find_ffprobe

FFMPEG = find_ffmpeg()
pytestmark = [
    pytest.mark.skipif(
        FFMPEG is None or find_ffprobe() is None, reason="FFmpeg and ffprobe are needed"
    ),
    pytest.mark.timeout(180),
]


def _sample(path: Path, frame: int) -> tuple[int, int]:
    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 2
        assert wav.getframerate() == wav.getnframes() == 48_000
        wav.setpos(frame)
        return struct.unpack("<hh", wav.readframes(1))


@pytest.mark.parametrize("by_track", [False, True])
def test_recovered_mix_and_stems_preserve_pan_and_offsets(tmp_path, by_track):
    from quill.platform.windows.demo_media import Capabilities
    from quill.platform.windows.screen_recorder_finish import finalize

    settings = PanSettings(
        by_track=by_track,
        sources={"microphone": -50, "music": 100, "browser": 0},
        tracks={1: -100, 2: 100},
    )
    sources = (
        SoundSource("microphone", "Mic", "microphone", enabled=True, track=1),
        SoundSource("application", "Music", "music", enabled=True, track=1),
        SoundSource("application", "Browser", "browser", enabled=True),
    )
    plan = DemoPlan(
        target_kind="display",
        target_label="Display 1",
        bounds=(0, 0, 640, 360),
        folder=str(tmp_path),
        screen=False,
        sound_format="wav",
        tracks="both",
        sources=apply_pan(sources, settings),
    )
    output = tmp_path / "Demo.wav"
    work = work_folder(output, "test")
    folder = work / "seg-001"
    folder.mkdir(parents=True)
    for name, sample in [
        ("microphone", (1000, 3000)),
        ("music", (3000, 1000)),
        ("browser", (2500, 500)),
    ]:
        with wave.open(str(folder / f"{name}.wav"), "wb") as wav:
            wav.setnchannels(2)
            wav.setframerate(48_000)
            wav.setsampwidth(2)
            wav.writeframes(struct.pack("<hh", *sample) * 48_000)
    session = SessionRecord(plan=plan_to_dict(plan), output=str(output), started="test")
    session.segments.append(
        SegmentRecord(
            1,
            str(folder),
            video_start=10.0,
            duration=1.0,
            closed=True,
            audio_starts={"microphone": 10.0, "music": 10.5, "browser": 10.0},
        )
    )
    session.save(work)
    result = finalize(work, ffmpeg=FFMPEG, caps=Capabilities())
    assert result.state == "Verified", result.sentence
    shared = next(tmp_path.glob("Demo - Track 1 - *.wav"))
    browser = next(tmp_path.glob("Demo - Track 2 - *.wav"))
    # Read well before and after the Music start, allowing for the mix limiter.
    for frame, music in [(12_000, 0), (36_000, 2000)]:
        first = (2000 + music, 0) if by_track else (1500, 1500 + music)
        second = (0, 1500) if by_track else (2500, 500)
        mixed = (first[0] + second[0], first[1] + second[1])
        for path, expected in [(shared, first), (browser, second), (output, mixed)]:
            left, right = _sample(path, frame)
            assert (left * 0.97, right * 0.97) == pytest.approx(expected, abs=2)
