"""Rename Current File: bad names are refused kindly; a case-only rename works."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.ui.main_frame_power_tools import PowerToolsActionsMixin


class _Frame(PowerToolsActionsMixin):
    def __init__(self, path: Path, answer: str) -> None:
        self.document = SimpleNamespace(path=path)
        self.status = ""
        self._answer = answer

    def _power_tools_prompt_single(self, *_args: object) -> str:
        return self._answer

    def _set_status(self, message: str) -> None:
        self.status = message

    def _refresh_title(self) -> None:
        pass


def test_a_name_with_a_separator_is_refused_and_nothing_moves(tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    source.write_text("x", encoding="utf-8")
    for bad in ("sub/b.txt", "sub" + chr(92) + "b.txt", "..", "."):
        frame = _Frame(source, bad)
        frame.rename_current_file()
        assert source.exists() and frame.document.path == source
        assert "cannot contain" in frame.status


def test_a_case_only_rename_is_carried_out(tmp_path: Path) -> None:
    source = tmp_path / "Notes.md"
    source.write_text("x", encoding="utf-8")
    frame = _Frame(source, "notes.md")
    frame.rename_current_file()
    assert frame.document.path == tmp_path / "notes.md"
    assert "notes.md" in [p.name for p in tmp_path.iterdir()]
    assert frame.status == "Renamed to notes.md"


def test_an_existing_different_file_is_still_not_overwritten(tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    other = tmp_path / "b.txt"
    source.write_text("a", encoding="utf-8")
    other.write_text("b", encoding="utf-8")
    frame = _Frame(source, "b.txt")
    frame.rename_current_file()
    assert other.read_text(encoding="utf-8") == "b"
    assert "already exists" in frame.status
