"""Real ffmpeg decode tests with synthetic test tone, no services or network."""

from pathlib import Path

import pytest

from quill.core.radio.recognition_sample import CaptureStatus, prepare_sample
from quill.core.speech.ffmpeg import find_ffmpeg
from quill.stability.safe_subprocess import run_subprocess_safely


@pytest.mark.parametrize(
    ("duration", "expected"), [(12, CaptureStatus.READY), (2, CaptureStatus.SHORT)]
)
def test_real_matroska_audio(duration: int, expected: CaptureStatus, tmp_path: Path) -> None:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        pytest.skip("FFmpeg unavailable")
    source, output = tmp_path / "synthetic.mka", tmp_path / "sample.wav"
    result = run_subprocess_safely([
        ffmpeg,
        "-nostdin",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=440:duration={duration}",
        "-c:a",
        "aac",
        "-y",
        str(source),
    ])
    assert result.returncode == 0
    assert prepare_sample(source, output, 20) is expected


def test_corrupt_sample_is_not_short(tmp_path: Path) -> None:
    source = tmp_path / "corrupt.mka"
    source.write_bytes(b"not audio")
    assert prepare_sample(source, tmp_path / "output.wav", 20) is CaptureStatus.FAILED
