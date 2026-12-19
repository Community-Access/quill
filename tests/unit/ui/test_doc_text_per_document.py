"""The status bar's text mirror and edit journal belong to one document (#4520, #4542).

``Document.revision`` is a per-document counter. A single frame-wide mirror
synced on the revision alone kept answering with the previous tab's text,
counts and caret offsets -- and its last edit -- whenever the newly active tab
happened to be at the same revision.
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.document import Document
from quill.ui.main_frame import MainFrame


class _Editor:
    def GetInsertionPoint(self) -> int:  # noqa: N802 - wx's name
        return 0


def _doc(text: str, revision: int) -> Document:
    document = Document(text=text)
    document._revision = revision
    return document


def _frame(*docs: Document) -> MainFrame:
    frame = MainFrame.__new__(MainFrame)
    frame.editor = _Editor()
    frame._document_tabs = [SimpleNamespace(document=doc) for doc in docs]  # type: ignore[misc]
    return frame


def test_switching_to_a_tab_at_the_same_revision_reads_that_tab() -> None:
    first = _doc("one two three", 4)
    second = _doc("alpha\nbeta", 4)
    frame = _frame(first, second)
    frame.document = first
    assert frame.doc_text.text == "one two three"
    stats = frame._statusbar_document_stats()
    assert (stats.words, stats.lines) == (3, 1)  # type: ignore[union-attr]
    frame.document = second
    assert frame.doc_text.text == "alpha\nbeta"
    stats = frame._statusbar_document_stats()
    assert (stats.words, stats.lines) == (2, 2)  # type: ignore[union-attr]
    frame.document = first
    assert frame.doc_text.text == "one two three"


def test_same_tab_caching_is_kept() -> None:
    reads: list[str] = []
    first = _doc("cached", 1)
    frame = _frame(first)
    frame.document = first
    original = frame._document_text_for_display

    def counting() -> str:
        reads.append("read")
        return original()

    frame._document_text_for_display = counting  # type: ignore[method-assign]
    frame.doc_text.text  # noqa: B018 - the read is the point
    frame.doc_text.text  # noqa: B018
    assert reads == ["read"]


def test_the_edit_journal_is_per_document() -> None:
    first = _doc("b\na", 2)
    second = _doc("other", 2)
    frame = _frame(first, second)
    frame.document = first
    frame.doc_text.record("Sorted lines", "b\na", "a\nb", position=0)
    frame.document = second
    assert frame.doc_text.last_edit is None
    frame.document = first
    assert frame.doc_text.last_edit is not None
    assert frame.doc_text.last_edit.action == "Sorted lines"


def test_a_closed_tabs_mirror_is_released() -> None:
    first = _doc("one", 1)
    second = _doc("two", 1)
    frame = _frame(first, second)
    frame.document = first
    frame.doc_text.text  # noqa: B018
    frame._document_tabs = [SimpleNamespace(document=second)]  # type: ignore[misc]
    frame.document = second
    frame.doc_text.text  # noqa: B018
    assert len(frame._doc_text_mirrors) == 1
