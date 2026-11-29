"""The bundled ffmpeg must keep its MP3 encoder.

Chapter and clip audio defaults to MP3 (docs/design/data-sources-and-credits.md),
so a future ffmpeg build swap that drops libmp3lame would break it silently.
Skipped where no bundled ffmpeg is present (CI has none); a PATH ffmpeg is not
the bundled one and is not checked.
"""

from __future__ import annotations

import os
import subprocess

import pytest

from quill.core.speech.ffmpeg import ffmpeg_search_dirs


def _bundled_ffmpeg() -> str | None:
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    for directory in ffmpeg_search_dirs():
        candidate = directory / exe
        if candidate.is_file():
            return str(candidate)
    return None


def test_bundled_ffmpeg_lists_libmp3lame() -> None:
    ffmpeg = _bundled_ffmpeg()
    if ffmpeg is None:
        pytest.skip("no bundled ffmpeg in this environment")
    result = subprocess.run(  # noqa: S603 - argv list, no shell, fixed arguments
        [ffmpeg, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert "libmp3lame" in result.stdout, "the bundled ffmpeg cannot write MP3"
