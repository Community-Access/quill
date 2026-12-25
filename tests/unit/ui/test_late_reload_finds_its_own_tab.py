"""A reload that finishes late goes to its own document, or nowhere (#4706 row 16).

Reloading an office or PDF file is read on a worker. The tab's *index* was
captured before the read and used after it, so closing or reordering tabs in
between installed the reloaded text into whichever tab now held that number --
over another document's unsaved text.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from quill.core.document import Document
from quill.ui import main_frame
from quill.ui.main_frame import MainFrame


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text

    def ChangeValue(self, text: str) -> None:  # noqa: N802
        self.text = text

    def GetValue(self) -> str:  # noqa: N802
        return self.text


def _tab(path: Path, text: str) -> SimpleNamespace:
    return SimpleNamespace(document=Document(text=text, path=path), editor=_Editor(text))


@pytest.fixture
def frame(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    monkeypatch.setattr(main_frame, "get_publishing_linkage", lambda _path: None)
    host = MagicMock()
    host._pdf_open_needs_password.return_value = False
    host._maybe_apply_illumination.return_value = False
    host._find_tab_index = lambda path: MainFrame._find_tab_index(host, path)
    host.selected = []
    host._select_tab = host.selected.append
    host.status = []
    host._set_status = host.status.append
    return host


def _finish(frame: MagicMock, path: Path, text: str, existing_index: int) -> None:
    MainFrame._finish_open_document(
        frame,
        (Document(text=text, path=path), None),
        selected_path=path,
        suffix=".docx",
        existing_index=existing_index,
        record_recent=False,
        line=None,
        column=None,
    )


def test_a_reload_for_a_closed_tab_touches_no_other_tab(frame, tmp_path: Path) -> None:
    report = tmp_path / "report.docx"
    other = _tab(tmp_path / "letter.md", "unsaved letter text")
    third = _tab(tmp_path / "notes.md", "unsaved notes")
    # report.docx was at index 1 when its reload started; the user closed it,
    # and notes.md slid into index 1.
    frame._document_tabs = [other, third]

    _finish(frame, report, "reloaded report", existing_index=1)

    assert other.editor.text == "unsaved letter text"
    assert third.editor.text == "unsaved notes"
    assert third.document.path == tmp_path / "notes.md"
    assert frame.selected == [], "focus stays where the user is"
    assert frame.status == ["report.docx was closed before the reload finished; nothing changed"]


def test_a_reload_follows_its_tab_when_the_tabs_were_reordered(frame, tmp_path: Path) -> None:
    report = tmp_path / "report.docx"
    report_tab = _tab(report, "old report text")
    other = _tab(tmp_path / "letter.md", "unsaved letter text")
    # report.docx was at index 1 when its reload started; it is at index 0 now.
    frame._document_tabs = [report_tab, other]

    _finish(frame, report, "reloaded report", existing_index=1)

    assert report_tab.editor.text == "reloaded report"
    assert other.editor.text == "unsaved letter text", "the tab now at index 1 is not written"
    assert frame.selected == [0]


def test_a_reload_whose_tab_did_not_move_still_lands(frame, tmp_path: Path) -> None:
    report = tmp_path / "report.docx"
    report_tab = _tab(report, "old report text")
    frame._document_tabs = [_tab(tmp_path / "letter.md", "letter"), report_tab]

    _finish(frame, report, "reloaded report", existing_index=1)

    assert report_tab.editor.text == "reloaded report"
    assert frame.selected == [1]
