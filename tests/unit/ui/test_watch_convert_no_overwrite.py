"""Watch Convert never replaces a file that is already next to the original."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.ui import main_frame_watch_folder as module
from quill.ui.main_frame_watch_folder import WatchFolderRuntimeMixin


def _convert(path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> Path:
    monkeypatch.setattr(
        module, "convert_document_with_pandoc", lambda *_a, **_k: SimpleNamespace(text=text)
    )
    return WatchFolderRuntimeMixin()._watch_convert_file(path, "markdown")


def test_an_existing_sibling_is_kept_and_the_output_gets_a_new_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "report.html"
    source.write_text("<p>x</p>", encoding="utf-8")
    sibling = tmp_path / "report.md"
    sibling.write_text("my own notes", encoding="utf-8")
    written = _convert(source, monkeypatch, "converted")
    assert sibling.read_text(encoding="utf-8") == "my own notes"
    assert written == tmp_path / "report (2).md"
    assert written.read_text(encoding="utf-8") == "converted"


def test_with_no_sibling_the_usual_name_is_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "report.html"
    source.write_text("<p>x</p>", encoding="utf-8")
    assert _convert(source, monkeypatch, "converted") == tmp_path / "report.md"
