"""#2378: plan_jobs never lets two sources share a destination or escape it."""

from __future__ import annotations

from pathlib import Path

from quill.core.audio import convert as cv
from quill.core.audio.convert import ConversionSpec, OnExisting


def _touch(folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(b"x")
    return path


def test_overwrite_does_not_plan_two_jobs_onto_one_destination(tmp_path: Path) -> None:
    src = tmp_path / "src"
    _touch(src, "a.wav")
    _touch(src, "a.flac")
    jobs, _ = cv.plan_jobs(
        [(src, src)],
        tmp_path / "out",
        ConversionSpec(fmt="mp3"),
        recurse=True,
        on_existing=OnExisting.OVERWRITE,
    )
    dests = [j.dest for j in jobs]
    assert len(dests) == 2
    assert len(set(dests)) == 2


def test_bad_filename_template_falls_back_to_the_stem(tmp_path: Path) -> None:
    src = _touch(tmp_path / "src", "song.wav")
    jobs, _ = cv.plan_jobs(
        [(src, None)], tmp_path / "out", ConversionSpec(fmt="mp3"), filename_template="{name}"
    )
    assert [j.dest.name for j in jobs] == ["song.mp3"]


def test_template_cannot_escape_the_destination_folder(tmp_path: Path) -> None:
    src = _touch(tmp_path / "src", "song.wav")
    out = tmp_path / "out"
    jobs, _ = cv.plan_jobs(
        [(src, None)], out, ConversionSpec(fmt="mp3"), filename_template="../../{stem}/x"
    )
    assert jobs[0].dest.parent == out
