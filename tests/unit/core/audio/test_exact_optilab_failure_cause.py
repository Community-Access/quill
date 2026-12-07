"""#2989: exact OptiLab names the stage that failed, not the one that noticed."""

from __future__ import annotations

from quill.core.audio.exact_optilab import cause_of


def test_a_broken_pipe_upstream_points_at_the_encoder() -> None:
    failures = [
        ("ffmpeg (decode)", 1, "av_interleaved_write_frame(): Broken pipe"),
        ("the OptiLab adapter", 1, "write failed: [Errno 32] Broken pipe"),
        ("ffmpeg (encode)", 1, "Unknown encoder 'libmp3lame'"),
    ]
    assert cause_of(failures) == ("ffmpeg (encode)", 1, "Unknown encoder 'libmp3lame'")


def test_a_bad_input_is_still_blamed_on_the_decoder() -> None:
    failures = [
        ("ffmpeg (decode)", 1, "input.mp3: Invalid data found when processing input"),
        ("ffmpeg (encode)", 1, "pipe:: End of file"),
    ]
    assert cause_of(failures)[0] == "ffmpeg (decode)"


def test_when_every_stage_reports_a_pipe_the_first_is_kept() -> None:
    failures = [("ffmpeg (decode)", 1, "Broken pipe"), ("ffmpeg (encode)", 1, "Broken pipe")]
    assert cause_of(failures)[0] == "ffmpeg (decode)"
