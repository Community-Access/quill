"""Autosave de-duplication and throttling are kept per document (#2687).

``Document.revision`` is a per-document counter, so a frame-wide "last
snapshotted revision" let a second tab at the same revision be skipped, and a
frame-wide throttle let a busy tab delay a quiet one.
"""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace

from quill.core.document import Document
from quill.ui.main_frame import MainFrame

_TINY = timedelta(microseconds=1)


def _frame(docs: list[Document], interval: timedelta = _TINY) -> tuple[MainFrame, list[str]]:
    frame = MainFrame.__new__(MainFrame)
    frame._autosave_interval = interval
    frame._document_tabs = [SimpleNamespace(document=doc) for doc in docs]  # type: ignore[misc]
    frame.editor = None
    frame._rich_autosave_payload = lambda: None  # type: ignore[method-assign]
    written: list[str] = []
    frame._write_autosave_snapshot = (  # type: ignore[method-assign]
        lambda snapshot, _rich, _caret: written.append(snapshot.text)
    )
    return frame, written


def _doc_at_revision(text: str, revision: int) -> Document:
    document = Document(text=text)
    document._revision = revision
    return document


def test_second_tab_with_the_same_revision_is_still_snapshotted() -> None:
    tab_a = _doc_at_revision("alpha", 5)
    tab_b = _doc_at_revision("beta", 5)
    frame, written = _frame([tab_a, tab_b])
    frame.document = tab_a
    frame._maybe_autosave()
    frame.document = tab_b
    frame._maybe_autosave()
    assert written == ["alpha", "beta"]


def test_unchanged_document_is_not_snapshotted_twice() -> None:
    tab_a = _doc_at_revision("alpha", 5)
    frame, written = _frame([tab_a])
    frame.document = tab_a
    frame._maybe_autosave()
    frame._maybe_autosave()
    assert written == ["alpha"]


def test_busy_tab_throttle_does_not_delay_a_quiet_tab() -> None:
    busy = _doc_at_revision("busy", 3)
    quiet = _doc_at_revision("quiet", 1)
    frame, written = _frame([busy, quiet], interval=timedelta(hours=1))
    frame.document = busy
    frame._maybe_autosave()
    frame.document = quiet
    frame._maybe_autosave()
    # The busy tab is inside its own interval; the quiet tab has never been
    # snapshotted, so both were written.
    busy.set_text("busier")
    frame.document = busy
    frame._maybe_autosave()
    assert written == ["busy", "quiet"]


def test_marks_for_closed_tabs_are_forgotten() -> None:
    tab_a = _doc_at_revision("alpha", 1)
    tab_b = _doc_at_revision("beta", 1)
    frame, _written = _frame([tab_a, tab_b])
    frame.document = tab_a
    frame._maybe_autosave()
    frame._document_tabs = [SimpleNamespace(document=tab_b)]  # type: ignore[misc]
    frame.document = tab_b
    frame._maybe_autosave()
    assert len(frame._autosave_marks) == 1
    assert tab_b in frame._autosave_marks
