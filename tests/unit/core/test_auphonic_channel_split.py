"""Channel splitting operates only on the explicitly selected local source."""

import shutil
import struct
import subprocess
import wave

import pytest

from quill.core.audio.ffmpeg_live import LiveResult
from quill.core.audio.media_probe import MediaInfo, StreamInfo
from quill.core.audio.multitrack_mix import LocalMixError
from quill.core.audio.multitrack_split import channel_count, split_channels


def test_actual_stereo_channels_split_and_never_overwrite(tmp_path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("FFmpeg unavailable")
    original = tmp_path / "stereo.wav"
    with wave.open(str(original), "wb") as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(48000)
        audio.writeframes(struct.pack("<hh", 5000, -9000) * 1200)
    before = original.read_bytes()
    info = MediaInfo(original, duration_s=0.025, streams=(StreamInfo("audio", "pcm", channels=2),))
    saved = split_channels(ffmpeg, original, cancel=None, inspect=lambda _: info)
    again = split_channels(ffmpeg, original, cancel=None, inspect=lambda _: info)
    assert saved[0].parent != again[0].parent
    assert original.read_bytes() == before and len(saved) == 2
    # The two mono WAV payloads differ: extraction is not a duplicated stereo mix.
    assert saved[0].read_bytes() != saved[1].read_bytes()
    for output, expected in zip(saved, (5000, -9000), strict=True):
        samples = subprocess.check_output([
            ffmpeg,
            "-loglevel",
            "error",
            "-i",
            str(output),
            "-f",
            "s16le",
            "-c:a",
            "pcm_s16le",
            "-",
        ])
        assert list(struct.iter_unpack("<h", samples)) == [(expected,)] * 1200
    assert all(p.is_file() for p in (*saved, *again))


@pytest.mark.parametrize("counts", [[], [1], [33], [2, 2]])
def test_unsupported_audio_stream_shape_is_refused(tmp_path, counts):
    info = MediaInfo(
        tmp_path / "source.wav",
        streams=tuple(StreamInfo("audio", "pcm", channels=c) for c in counts),
    )
    with pytest.raises(LocalMixError):
        channel_count(info)


def test_partial_failure_removes_all_mono_outputs(tmp_path):
    source = tmp_path / "source.wav"
    source.write_bytes(b"untouched")
    info = MediaInfo(source, streams=(StreamInfo("audio", "pcm", channels=2),))
    calls = []

    def runner(args, **kwargs):
        from pathlib import Path

        target = Path(args[-1])
        calls.append(target)
        target.write_bytes(b"0" * 100)
        return LiveResult(0 if len(calls) == 1 else 1, "")

    with pytest.raises(LocalMixError, match="Nothing was saved"):
        split_channels("ffmpeg", source, cancel=None, inspect=lambda _: info, run=runner)
    assert list(tmp_path.iterdir()) == [source]
