"""Radio, Studio and Transcribe build from the shared runtime, not their own spec (#2964).

Their build_release.ps1 scripts call standalone/runtime/build_runtime.ps1, so a
per-app spec that still says "Build with: pyinstaller ..." sends a packager to a
recipe that produces a different layout from the shipped one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("spec", "script"),
    [
        ("standalone/radio/quill-radio.spec", "standalone/radio/scripts/build_release.ps1"),
        (
            "standalone/studio/quill-audio-studio.spec",
            "standalone/studio/scripts/build_release.ps1",
        ),
        (
            "standalone/transcribe/quill-transcribe.spec",
            "standalone/transcribe/scripts/build_release.ps1",
        ),
    ],
)
def test_a_spec_the_release_script_does_not_use_says_it_is_legacy(spec: str, script: str) -> None:
    release = (_REPO / script).read_text(encoding="utf-8")
    assert "build_runtime.ps1" in release, "the release script no longer uses the runtime"
    head = (_REPO / spec).read_text(encoding="utf-8").splitlines()[0]
    assert head.startswith("# Legacy "), f"{spec} does not say it is legacy"
