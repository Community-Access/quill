"""Restore Previous Version shows its list without reading every snapshot first.

#4706 row 9. The versions are synthetic, written to a store under the test's
own temporary folder. The real dialog is built and never shown: the stand-in
for ``_show_modal_dialog`` looks at it and answers.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")

import wx  # noqa: E402

import quill.core.restore_points as store  # noqa: E402
import quill.ui.main_frame_restore_points as ui_module  # noqa: E402
from quill.ui.main_frame import MainFrame  # noqa: E402

VERSIONS = 40


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


@pytest.fixture
def history(tmp_path, monkeypatch) -> Path:
    """A document with forty saved versions; the newest is its current text."""
    monkeypatch.setattr(store, "_store_root", lambda: tmp_path / "restore_points")
    path = tmp_path / "chapter.md"
    for number in range(1, VERSIONS + 1):
        assert store.record_restore_point(path, _text(number)) is not None
    return path


def _text(number: int) -> str:
    return f"# Chapter\n\nDraft {number} of the chapter.\n" + ("word " * number) + "\n"


@pytest.fixture
def reads(monkeypatch) -> list[str]:
    """Every snapshot the dialog code reads, in order."""
    seen: list[str] = []
    real = ui_module.read_restore_point

    def counting(path: Path, content_hash: str) -> str | None:
        seen.append(content_hash)
        return real(path, content_hash)

    monkeypatch.setattr(ui_module, "read_restore_point", counting)
    return seen


def _frame(parent: Any, path: Path, text: str) -> Any:
    frame = MainFrame.__new__(MainFrame)
    frame.frame = parent
    frame._wx = wx
    frame.editor = SimpleNamespace(GetValue=lambda: text)
    frame.document = SimpleNamespace(name=path.name, path=path)
    frame.said: list[str] = []  # type: ignore[attr-defined, misc]
    frame._announce = lambda m: frame.said.append(m)  # type: ignore[method-assign]
    frame._set_status = lambda m: frame.said.append(m)  # type: ignore[method-assign]
    frame._document_is_read_only = lambda: False  # type: ignore[method-assign]
    return frame


def _controls(dialog: Any) -> tuple[Any, list[str]]:
    listbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
    buttons = [
        c.GetLabel().replace("&", "") for c in dialog.GetChildren() if isinstance(c, wx.Button)
    ]
    return listbox, buttons


def test_the_dialog_is_ready_before_any_snapshot_is_read(parent, history, reads) -> None:
    frame = _frame(parent, history, _text(VERSIONS))
    shown: dict[str, Any] = {}

    def look(dialog: Any, title: str) -> int:
        listbox, buttons = _controls(dialog)
        shown["title"] = title
        shown["rows"] = listbox.GetCount()
        shown["selected"] = listbox.GetSelection()
        shown["name"] = listbox.GetName()
        shown["buttons"] = buttons
        shown["reads_when_shown"] = len(reads)
        return wx.ID_CANCEL

    frame._show_modal_dialog = look

    frame.restore_previous_version()

    assert shown["reads_when_shown"] == 0, "no snapshot is read before the controls are shown"
    assert shown["title"] == "Restore Previous Version"
    assert shown["rows"] == VERSIONS - 1, "the version equal to the current text is not offered"
    assert shown["selected"] == 0 and shown["name"] == "Earlier versions"
    assert shown["buttons"] == ["Restore", "Open as Copy", "Compare...", "Close"]
    assert reads == [], "closing the dialog reads nothing either"


def test_only_the_chosen_version_is_read(parent, history, reads) -> None:
    frame = _frame(parent, history, _text(VERSIONS))
    opened: list[str] = []
    frame._open_restore_point_copy = lambda text: opened.append(text)  # type: ignore[method-assign]

    def open_third_as_copy(dialog: Any, _title: str) -> int:
        listbox, _buttons = _controls(dialog)
        listbox.SetSelection(2)  # newest first: 39, 38, then 37
        return wx.ID_APPLY

    frame._show_modal_dialog = open_third_as_copy

    frame.restore_previous_version()

    assert opened == [_text(VERSIONS - 3)]
    assert len(reads) == 1, "one read, for the version that was chosen"


def test_an_unsaved_edit_still_offers_the_last_saved_version(parent, history, reads) -> None:
    frame = _frame(parent, history, _text(VERSIONS) + "typed since the last save\n")
    rows: list[int] = []

    def look(dialog: Any, _title: str) -> int:
        rows.append(_controls(dialog)[0].GetCount())
        return wx.ID_CANCEL

    frame._show_modal_dialog = look

    frame.restore_previous_version()

    assert rows == [VERSIONS], "every version differs from the edited text, so all are offered"
    assert reads == []


def test_a_document_whose_only_version_is_its_current_text_says_so(
    parent, tmp_path, monkeypatch, reads
) -> None:
    monkeypatch.setattr(store, "_store_root", lambda: tmp_path / "restore_points")
    path = tmp_path / "new.md"
    store.record_restore_point(path, "only text\n")
    frame = _frame(parent, path, "only text\n")
    frame._show_modal_dialog = lambda *_a: pytest.fail("no dialog when there is nothing earlier")

    frame.restore_previous_version()

    assert frame.said == ["No earlier versions of this document yet"]
    assert reads == []


def test_the_hash_is_the_one_a_restore_point_carries(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(store, "_store_root", lambda: tmp_path / "restore_points")
    text = "Text with accents: café, naïve.\r\nSecond line.\n"
    point = store.record_restore_point(tmp_path / "a.md", text)

    assert point is not None and store.content_hash_of(text) == point.content_hash
    assert store.content_hash_of(text + " ") != point.content_hash
    assert store.content_hash_of("lone surrogate \ud800") is None
