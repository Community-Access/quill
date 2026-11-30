"""#2920: Copy Sections must not leave its pieces (or a copy of the target) behind."""

from __future__ import annotations

from pathlib import Path

import pytest

import quill.core.radio.recording_join as recording_join
import quill.core.speech.audio_edit as audio_edit
from quill.core.audio.sections import Section, SectionCollection, save_sections


def _collection(tmp_path: Path) -> SectionCollection:
    source = tmp_path / "interview.mp3"
    source.write_bytes(b"original audio")
    collection = SectionCollection()
    collection.add(Section(source, 0, 60_000))
    return collection


def _fake_trim(src: Path, out: Path, *, start_ms: int, end_ms: int) -> Path:
    out.write_bytes(b"cut")
    return out


def test_an_append_leaves_no_work_folder_behind(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(audio_edit, "trim_file", _fake_trim)

    class _Outcome:
        joined = True
        reason = ""

        def __init__(self, path: Path) -> None:
            self.path = path

    def fake_join(parts: list[Path], *, output: Path) -> _Outcome:
        output.write_bytes(b"".join(p.read_bytes() for p in parts))
        return _Outcome(output)

    monkeypatch.setattr(recording_join, "join_recording_parts", fake_join)
    destination = tmp_path / "show.mp3"
    destination.write_bytes(b"existing")
    work = tmp_path / ".quill-sections"
    save_sections(_collection(tmp_path), destination, work_dir=work, append=True)
    assert destination.read_bytes() == b"existingcut"
    assert not work.exists()


def test_a_failed_save_cleans_up_too(tmp_path: Path, monkeypatch) -> None:
    def failing_trim(src: Path, out: Path, *, start_ms: int, end_ms: int) -> Path:
        out.write_bytes(b"partial")
        raise RuntimeError("ffmpeg fell over")

    monkeypatch.setattr(audio_edit, "trim_file", failing_trim)
    destination = tmp_path / "show.mp3"
    destination.write_bytes(b"existing")
    work = tmp_path / ".quill-sections"
    with pytest.raises(RuntimeError):
        save_sections(_collection(tmp_path), destination, work_dir=work, append=True)
    assert not work.exists()
    assert destination.read_bytes() == b"existing"
