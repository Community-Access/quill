"""An exact OptiLab polish keeps the rest of what was chosen (#2983, family #3852).

With a polish on, the converter used to convert the whole file when only part
was asked for, and leave out the chapters and the cover art, and still report
success. The exact pass now takes the same clip, chapters and cover art as an
ordinary conversion.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.audio import (
    convert,  # noqa: F401 - first: convert_runner is built on it
    convert_runner,
    exact_optilab,
)
from quill.core.audio.convert import ConversionJob, ConversionSpec
from quill.core.audio.exact_optilab import ExactOptilab
from quill.core.speech.audio_tags_core import Chapter

_POLISH = ExactOptilab(mode="podcast")


def _own_chapters() -> tuple[SimpleNamespace, ...]:
    return (
        SimpleNamespace(title="One", start_s=0.0, end_s=60.0),
        SimpleNamespace(title="Two", start_s=60.0, end_s=120.0),
    )


@pytest.fixture
def exact_pass(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A stand-in engine: records what the runner asked for and writes the temp."""
    seen: dict[str, Any] = {"covers": [], "placed": []}

    def process_file(source: Path, dest: Path, spec: ExactOptilab, **kwargs: Any) -> None:
        seen.update(kwargs)
        command = list(kwargs["encode_command"])
        if "-map_chapters" in command:
            meta = Path(command[command.index("-map_chapters") - 1])
            seen["meta_text"] = meta.read_text(encoding="utf-8")
        Path(dest).write_bytes(b"encoded")

    def carry(source: Path, dest: Path) -> bool:
        seen["covers"].append((source, Path(dest).read_bytes()))
        return True

    def place(path: Path, fmt: str, chapters: list[Chapter]) -> str:
        seen["placed"].append((path, fmt, [c.title for c in chapters]))
        return "Chapters written beside it."

    monkeypatch.setattr(exact_optilab, "available", lambda: True)
    monkeypatch.setattr(exact_optilab, "probe_shape", lambda _source: (44100, 2))
    monkeypatch.setattr(exact_optilab, "process_file", process_file)
    monkeypatch.setattr("quill.core.audio.cover_art.carry_cover_art", carry)
    monkeypatch.setattr("quill.core.audio.chapter_plan.place_chapters", place)
    monkeypatch.setattr(
        "quill.core.audio.media_probe.probe",
        lambda path: SimpleNamespace(duration_s=120.0, chapters=_own_chapters()),
    )
    return seen


def _run(tmp_path: Path, fmt: str, **spec: Any) -> tuple[Any, ConversionJob]:
    source = tmp_path / "in.m4b"
    source.write_bytes(b"source")
    job = ConversionJob(
        source=source,
        dest=tmp_path / f"out.{fmt}",
        spec=ConversionSpec(fmt=fmt, exact_optilab=_POLISH, **spec),
    )
    return convert_runner._default_single_runner("ffmpeg", job), job


def test_the_decode_half_seeks_and_stops_where_the_clip_says() -> None:
    argv = exact_optilab.build_decode_command(
        "ffmpeg", "in.wav", sample_rate=44100, channels=2, clip=("-ss", "30", "-t", "60")
    )
    at = argv.index("-i")
    assert argv[at - 4 : at] == ["-ss", "30", "-t", "60"]  # input side: before -i


def test_no_clip_leaves_the_decode_command_as_it_was() -> None:
    argv = exact_optilab.build_decode_command("ffmpeg", "in.wav", sample_rate=44100, channels=2)
    assert "-ss" not in argv and "-t" not in argv


def test_keep_only_part_reaches_the_exact_pass(tmp_path: Path, exact_pass: dict[str, Any]) -> None:
    result, _job = _run(tmp_path, "mp3", start_s=30.0, end_s=90.0)
    assert result.ok
    assert exact_pass["clip"] == ("-ss", "30", "-t", "60")


def test_process_file_hands_the_clip_to_the_decode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core import optilab_adapter
    from quill.core.speech import ffmpeg as speech_ffmpeg

    ran: list[list[str]] = []
    monkeypatch.setattr(optilab_adapter, "find_adapter", lambda: Path("quill-optilab"))
    monkeypatch.setattr(optilab_adapter, "adapter_command", lambda *_a, **_k: ["quill-optilab"])
    monkeypatch.setattr(speech_ffmpeg, "find_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(
        exact_optilab, "_run_pipeline", lambda decode, *_a, **_k: ran.append(list(decode))
    )
    source = tmp_path / "in.wav"
    source.write_bytes(b"x")
    exact_optilab.process_file(
        source,
        tmp_path / "out.mp3",
        _POLISH,
        encode_command=["ffmpeg", "-i", "pipe:0", "out.mp3"],
        clip=("-ss", "30", "-t", "60"),
        sample_rate=44100,
        channels=2,
    )
    assert ran[0][ran[0].index("-ss") : ran[0].index("-i")] == ["-ss", "30", "-t", "60"]


def test_the_files_own_chapters_survive_a_polish(
    tmp_path: Path, exact_pass: dict[str, Any]
) -> None:
    """The encode reads a pipe, so FFmpeg cannot carry them: they come as a list."""
    result, _job = _run(tmp_path, "m4b")
    assert result.ok
    command = exact_pass["encode_command"]
    assert command[command.index("-map_chapters") + 1] == "1"
    assert "title=One" in exact_pass["meta_text"] and "title=Two" in exact_pass["meta_text"]
    assert not list(tmp_path.glob("*.ffmeta"))  # the list file is cleaned up


def test_clipped_chapters_follow_the_clip(tmp_path: Path, exact_pass: dict[str, Any]) -> None:
    result, _job = _run(tmp_path, "m4b", start_s=60.0)
    assert result.ok
    assert "title=Two" in exact_pass["meta_text"]
    assert "title=One" not in exact_pass["meta_text"]


def test_no_chapters_asked_for_means_none_written(
    tmp_path: Path, exact_pass: dict[str, Any]
) -> None:
    result, _job = _run(tmp_path, "m4b", chapter_source="none")
    assert result.ok
    assert "-map_chapters" not in exact_pass["encode_command"]
    assert exact_pass["placed"] == []


def test_chapters_kept_outside_the_file_are_placed_after_a_polish(
    tmp_path: Path, exact_pass: dict[str, Any]
) -> None:
    result, job = _run(tmp_path, "flac")
    assert result.ok
    assert exact_pass["placed"] == [(job.dest, "flac", ["One", "Two"])]
    assert "Chapters written beside it." in result.error  # the report says so


def test_cover_art_is_carried_after_a_polish(tmp_path: Path, exact_pass: dict[str, Any]) -> None:
    result, job = _run(tmp_path, "mp3")
    assert result.ok
    assert exact_pass["covers"] == [(job.source, b"encoded")]  # into the encoded temp
    assert job.dest.read_bytes() == b"encoded"
