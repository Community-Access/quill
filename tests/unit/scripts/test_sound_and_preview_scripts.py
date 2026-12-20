"""Two generator scripts from #4704: no audio is written, no engine runs.

Row 37: ``gen_ink_sounds`` with no flag regenerates the whole Ink inventory,
the inline-note and diff cues included.
Row 38: ``gen_voice_previews`` skips an absent Kokoro or eSpeak with the same
three numbers every other engine returns, instead of crashing on the unpack.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest

_ROOT = Path(__file__).resolve().parents[3]


def _load(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, _ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_default_ink_run_includes_inline_note_and_diff_cues(monkeypatch) -> None:
    ink = _load("gen_ink_sounds")
    written: list[str] = []
    monkeypatch.setattr(ink, "write_wav", lambda name, *_a, **_k: written.append(name))
    ink.generate_all()
    assert "inline_note_line.wav" in written
    assert {"diff_line_added.wav", "diff_line_removed.wav"} <= set(written)


def test_an_absent_kokoro_is_a_three_number_skip(monkeypatch, tmp_path: Path) -> None:
    import quill.core.read_aloud as read_aloud

    previews = _load("gen_voice_previews")
    monkeypatch.setattr(read_aloud, "kokoro_onnx_ready", lambda: False)
    assert previews._gen_kokoro("hi", tmp_path, overwrite=False) == (0, 0, 0)


def test_an_absent_espeak_is_a_three_number_skip(monkeypatch, tmp_path: Path) -> None:
    import quill.core.read_aloud as read_aloud

    previews = _load("gen_voice_previews")
    if not hasattr(read_aloud, "discover_espeak_executable"):
        pytest.skip("eSpeak discovery lives elsewhere in this build")
    monkeypatch.setattr(read_aloud, "discover_espeak_executable", lambda _exe: None)
    result = previews._gen_espeak("hi", tmp_path, espeak_exe=None, espeak_rate=0, overwrite=False)
    assert result == (0, 0, 0)
