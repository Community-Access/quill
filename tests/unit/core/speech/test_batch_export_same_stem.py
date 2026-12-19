"""Batch export never writes two sources to one output file (#3293)."""

from __future__ import annotations

import threading
import wave
from pathlib import Path

import pytest

from quill.core.speech import batch_export
from quill.core.speech.batch_export import (
    BatchExportOptions,
    BatchFileResult,
    run_batch_export,
)


def _fake_synth(text: str, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\x00" * 2205)


@pytest.fixture(autouse=True)
def _engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        batch_export, "_synthesize_one", lambda text, out, opts: _fake_synth(text, out)
    )


def _run(opts: BatchExportOptions, files: list[Path]) -> list[BatchFileResult]:
    results = [BatchFileResult(source_path=f) for f in files]
    run_batch_export(opts, results, lambda d, t, r: None, threading.Event())
    return results


def _src(root: Path, rel: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("Some words to speak.", encoding="utf-8")
    return path


def test_same_stem_different_extension_keeps_both(tmp_path: Path) -> None:
    src, out = tmp_path / "in", tmp_path / "out"
    files = [_src(src, "notes.md"), _src(src, "notes.txt")]
    results = _run(BatchExportOptions(source_folder=src, output_folder=out), files)
    paths = [r.output_path for r in results]
    assert all(r.status == "done" for r in results)
    assert len(set(paths)) == 2
    assert sorted(p.name for p in out.iterdir()) == ["notes (txt).wav", "notes.wav"]
    assert results[1].error and "notes.wav" in results[1].error


def test_flatten_with_same_name_in_two_folders(tmp_path: Path) -> None:
    src, out = tmp_path / "in", tmp_path / "out"
    files = [_src(src, "a/intro.txt"), _src(src, "b/intro.txt")]
    opts = BatchExportOptions(source_folder=src, output_folder=out, flatten=True)
    results = _run(opts, files)
    assert len({r.output_path for r in results}) == 2
    assert len(list(out.iterdir())) == 2


def test_template_without_index_does_not_collapse_files(tmp_path: Path) -> None:
    src, out = tmp_path / "in", tmp_path / "out"
    files = [_src(src, "one.txt"), _src(src, "two.txt"), _src(src, "three.txt")]
    opts = BatchExportOptions(source_folder=src, output_folder=out, filename_template="Book")
    results = _run(opts, files)
    assert len({r.output_path for r in results}) == 3
    assert len(list(out.iterdir())) == 3


def test_parallel_workers_get_distinct_paths(tmp_path: Path) -> None:
    src, out = tmp_path / "in", tmp_path / "out"
    files = [_src(src, "x.md"), _src(src, "x.txt"), _src(src, "x.html")]
    opts = BatchExportOptions(source_folder=src, output_folder=out, engine="piper", max_workers=3)
    results = _run(opts, files)
    assert len({r.output_path for r in results}) == 3


def test_an_existing_output_is_never_overwritten_by_default(tmp_path: Path) -> None:
    # #2386 (carried in #4718): the retained pipeline defaulted to "overwrite",
    # so a second run silently replaced the first run's audio.
    src = _src(tmp_path / "in", "chapter.md")
    out_dir = tmp_path / "out"
    opts = BatchExportOptions(source_folder=tmp_path / "in", output_folder=out_dir)
    assert opts.on_existing == "rename"
    first = _run(opts, [src])[0]
    assert first.output_path is not None
    first.output_path.write_bytes(b"the first run's audio")
    second = _run(opts, [src])[0]
    assert second.output_path is not None
    assert second.output_path != first.output_path
    assert first.output_path.read_bytes() == b"the first run's audio"
