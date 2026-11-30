"""Converter planning and probe fixes from family #3865 (#2954, #2959)."""

from __future__ import annotations

from pathlib import Path

from quill.core.audio import convert as cv
from quill.core.audio.convert import ConversionSpec


def test_rerun_does_not_plan_the_previous_outputs_again(tmp_path: Path) -> None:
    """#2954: a destination folder inside the recursive source holds old outputs."""
    root = tmp_path / "music"
    (root / "converted").mkdir(parents=True)
    (root / "a.wav").write_bytes(b"x")
    (root / "converted" / "a.mp3").write_bytes(b"x")
    (root / "converted" / "b.wav").write_bytes(b"x")
    jobs, _ = cv.plan_jobs(
        [(root, root)],
        root / "converted",
        ConversionSpec(fmt="mp3"),
        recurse=True,
    )
    assert [j.source.name for j in jobs] == ["a.wav"]


def test_a_failed_encoder_probe_is_not_cached() -> None:
    """#2959: one failed probe must not hide compressed formats all session."""
    cv.clear_probe_cache()
    try:

        def broken(command):
            raise OSError("ffmpeg went away")

        assert "mp3" not in cv.available_output_formats("ffmpeg-x", broken)

        class Good:
            stdout = "Encoders:\n ------\n A..... libmp3lame           MP3\n"

        formats = cv.available_output_formats("ffmpeg-x", lambda command: Good())
        assert "mp3" in formats
    finally:
        cv.clear_probe_cache()
