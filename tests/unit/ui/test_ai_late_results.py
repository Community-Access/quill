"""A late AI answer lands only on the text it was asked about (#4691 row 2).

AI Spell Check, AI Grammar Check and AI Translate answer seconds after they
were asked. The user may have switched tabs or kept typing by then: the answer
must not be written into another document, or over newer text, and the status
must say what happened instead of "no fixes applied".
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui import ai_late_results
from quill.ui.main_frame import MainFrame


class _Editor:
    """A text control fake: value, selection, and a log of writes."""

    def __init__(self, text: str = "") -> None:
        self.text = text
        self.selection = (0, 0)
        self.writes: list[tuple[int, int, str]] = []

    def GetValue(self) -> str:  # noqa: N802
        return self.text

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802
        return self.selection

    def GetStringSelection(self) -> str:  # noqa: N802
        start, end = self.selection
        return self.text[start:end]

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self.selection = (start, end)

    def WriteText(self, text: str) -> None:  # noqa: N802
        start, end = self.selection
        self.writes.append((start, end, text))
        self.text = self.text[:start] + text + self.text[end:]
        self.selection = (start + len(text), start + len(text))


def _frame(editor: _Editor) -> SimpleNamespace:
    status: list[str] = []
    shown: list[str] = []
    return SimpleNamespace(
        editor=editor,
        frame=None,
        status=status,
        shown=shown,
        _set_status=status.append,
        _show_modal_dialog=lambda *_a, **_k: shown.append("dialog") or 0,
    )


# -- grammar ---------------------------------------------------------------------


def test_grammar_answer_for_another_tab_changes_nothing_and_says_so() -> None:
    asked_in = _Editor("Their is a problem.")
    now_in_front = _Editor("A different document.")
    frame = _frame(now_in_front)

    MainFrame._show_ai_grammar_dialog(frame, "Their is a problem.", [object()], asked_in)

    assert asked_in.writes == [] and now_in_front.writes == []
    assert frame.shown == [], "no review dialog for a document that is not in front"
    assert "moved to another document" in frame.status[-1]


def test_grammar_answer_after_more_typing_changes_nothing_and_says_so() -> None:
    editor = _Editor("Their is a problem. And I typed more since.")
    frame = _frame(editor)

    MainFrame._show_ai_grammar_dialog(frame, "Their is a problem.", [object()], editor)

    assert editor.writes == []
    assert editor.text == "Their is a problem. And I typed more since."
    assert "text changed" in frame.status[-1]
    assert "no fixes applied" not in frame.status[-1]


# -- spelling --------------------------------------------------------------------


def test_spelling_answer_for_another_tab_changes_nothing_and_says_so() -> None:
    asked_in = _Editor("teh cat")
    now_in_front = _Editor("teh dog is in another document")
    frame = _frame(now_in_front)

    MainFrame._show_ai_spell_check_dialog(frame, "teh cat", [object()], asked_in)

    assert now_in_front.text == "teh dog is in another document"
    assert frame.shown == []
    assert "moved to another document" in frame.status[-1]


# -- translation -----------------------------------------------------------------


def test_translation_replaces_the_selection_it_translated_as_one_write() -> None:
    editor = _Editor("Hello world. Keep this.")
    editor.selection = (0, 12)
    frame = _frame(editor)

    said = ai_late_results.apply_translation(
        frame, editor, "Hello world.", "Hola mundo.", selection_only=True
    )

    assert said == ai_late_results.TRANSLATION_APPLIED
    assert editor.text == "Hola mundo. Keep this."
    assert editor.writes == [(0, 12, "Hola mundo.")], "one select-and-write: one undo step"


def test_translation_refuses_when_the_selection_moved() -> None:
    editor = _Editor("Hello world. Keep this.")
    editor.selection = (13, 23)  # the user selected something else meanwhile
    frame = _frame(editor)

    said = ai_late_results.apply_translation(
        frame, editor, "Hello world.", "Hola mundo.", selection_only=True
    )

    assert editor.text == "Hello world. Keep this." and editor.writes == []
    assert "selection changed" in said and "Open in New Document" in said


def test_whole_document_translation_refuses_when_the_text_changed() -> None:
    editor = _Editor("Hello world. Plus a new sentence.")
    frame = _frame(editor)

    said = ai_late_results.apply_translation(
        frame, editor, "Hello world.", "Hola mundo.", selection_only=False
    )

    assert editor.text == "Hello world. Plus a new sentence." and editor.writes == []
    assert "document changed" in said


def test_translation_refuses_when_another_tab_is_in_front() -> None:
    asked_in = _Editor("Hello world.")
    frame = _frame(_Editor("Hello world."))

    said = ai_late_results.apply_translation(
        frame, asked_in, "Hello world.", "Hola mundo.", selection_only=False
    )

    assert asked_in.writes == [] and frame.editor.writes == []
    assert "moved to another document" in said


def test_whole_document_translation_rewrites_only_what_differs() -> None:
    editor = _Editor("Title\nHello world.\nFooter")
    frame = _frame(editor)

    said = ai_late_results.apply_translation(
        frame,
        editor,
        "Title\nHello world.\nFooter",
        "Title\nHola mundo.\nFooter",
        selection_only=False,
    )

    assert said == ai_late_results.TRANSLATION_APPLIED
    assert editor.text == "Title\nHola mundo.\nFooter"
    assert len(editor.writes) == 1, "one narrow edit"
    start, _end, written = editor.writes[0]
    assert start > len("Title") and "Footer" not in written
