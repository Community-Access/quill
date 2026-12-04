from __future__ import annotations

import io
import shutil

import pytest
from PIL import Image

from quill.core.audio.convert import ConversionSpec
from quill.core.audio.picture_preview import compare_picture
from quill.core.media.ffmpeg_run import run_ffmpeg


def test_cancel_before_probe(tmp_path):
    def unexpected(*args, **kwargs):
        pytest.fail("Started a process after cancellation")

    with pytest.raises(InterruptedError):
        compare_picture(
            "ffmpeg",
            "ffprobe",
            tmp_path / "source.mkv",
            ConversionSpec(fmt="mp4"),
            0,
            lambda: True,
            runner=unexpected,
        )


@pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg tools unavailable"
)
def test_trimmed_resized_second_scene_and_track_loss(tmp_path):
    source = tmp_path / "scene.mkv"
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "color=red:s=160x120:r=10:d=1",
        "-f",
        "lavfi",
        "-i",
        "color=blue:s=160x120:r=10:d=2",
        "-f",
        "lavfi",
        "-i",
        "anullsrc",
        "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1:a=0[v]",
        "-map",
        "[v]",
        "-map",
        "2:a",
        "-map",
        "2:a",
        "-t",
        "3",
        "-c:v",
        "ffv1",
        "-c:a",
        "pcm_s16le",
        "-disposition:a:1",
        "visual_impaired",
        str(source),
    ]
    assert run_ffmpeg(args, timeout_seconds=30).returncode == 0
    initial = source.read_bytes()
    result = compare_picture(
        "ffmpeg",
        "ffprobe",
        source,
        ConversionSpec(fmt="avi", video_max_height=60, start_s=0.6),
        0.6,
        lambda: False,
    )
    for data, size in [(result.source, (160, 120)), (result.converted, (80, 60))]:
        with Image.open(io.BytesIO(data)) as frame:
            assert frame.size == size
            r, g, b = frame.convert("RGB").getpixel((10, 10))
            assert b > 180 and r < 50 and g < 50
    assert "marked as described audio" in result.report
    assert "1 fewer audio" in result.report
    assert source.read_bytes() == initial


@pytest.mark.parametrize("interrupt", [False, True])
def test_failed_or_cancelled_encode_discards_partial_output(tmp_path, interrupt):
    import json
    from pathlib import Path
    from types import SimpleNamespace

    scratch_outputs = []
    source = tmp_path / "input.mkv"
    source.write_bytes(b"original")

    def runner(args, **kwargs):
        if args[0] == "probe":
            return SimpleNamespace(
                returncode=0,
                stdout=json.dumps({
                    "streams": [{"codec_type": "video", "width": 80, "height": 60}]
                }),
            )
        scratch_outputs.append(Path(args[-1]))
        scratch_outputs[0].write_bytes(b"incomplete")
        if interrupt:
            return None
        return SimpleNamespace(returncode=1, stderr="encode failed")

    with pytest.raises(InterruptedError if interrupt else ValueError):
        compare_picture(
            "encode", "probe", source, ConversionSpec(fmt="mp4"), 0, lambda: False, runner=runner
        )
    assert len(scratch_outputs) == 1
    assert not scratch_outputs[0].exists()
    assert source.read_bytes() == b"original"
