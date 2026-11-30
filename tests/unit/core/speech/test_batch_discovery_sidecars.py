"""#2375: discovery must not re-ingest the batch run's own sidecar files."""

from __future__ import annotations

from pathlib import Path

from quill.core.speech.batch_discovery import discover_files


def test_discover_files_skips_output_sidecars(tmp_path: Path) -> None:
    for name in ("a.txt", "a.md", "a.spoken.txt", "a.preview.txt", "Book.chapters.txt"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    found = discover_files(tmp_path, [".md", ".txt"], False)
    assert sorted(p.name for p in found) == ["a.md", "a.txt"]
