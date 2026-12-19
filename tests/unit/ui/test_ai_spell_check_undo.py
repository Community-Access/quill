"""AI Spell Check applies corrections as one undo step, keeping history and caret (#3544).

Live wx: the claim is about what a real Rich Edit control records, so a stub
could not prove it. No provider is called -- the corrections are fixed.
"""

from __future__ import annotations

import sys

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.spell_check import SpellCorrection  # noqa: E402
from quill.ui.ai_spell_check_dialog import apply_corrections_to_editor  # noqa: E402

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit undo")


@pytest.fixture
def editor(wx_session_app):
    frame = wx.Frame(None)
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    yield ctrl
    frame.Destroy()


def _typed(ctrl, text: str) -> None:
    """Text arriving as an edit (so it is in the undo history), not a load."""
    ctrl.SetInsertionPointEnd()
    ctrl.WriteText(text)


def test_corrections_are_one_undo_step_and_keep_earlier_history(editor) -> None:
    editor.ChangeValue("The teh cat sat on teh mat.")
    _typed(editor, " Then it slept.")
    before = editor.GetValue()
    editor.SetInsertionPoint(editor.GetLastPosition())

    count = apply_corrections_to_editor(
        editor,
        [SpellCorrection("teh", "the", "The teh cat"), SpellCorrection("teh", "the", "on teh mat")],
    )

    assert count == 2
    assert editor.GetValue() == "The the cat sat on the mat. Then it slept."
    # The caret stayed where the writer left it, not back at the top.
    assert editor.GetInsertionPoint() == editor.GetLastPosition()
    editor.Undo()
    assert editor.GetValue() == before, "one Undo must take back exactly the corrections"
    editor.Undo()
    assert editor.GetValue() == "The teh cat sat on teh mat.", "earlier history survived"


def test_corrections_land_on_the_current_text_not_the_snapshot(editor) -> None:
    editor.ChangeValue("Smile \U0001f600 recieve it.")
    _typed(editor, " Added while the model was thinking.")
    count = apply_corrections_to_editor(editor, [SpellCorrection("recieve", "receive", "")])
    assert count == 1
    assert editor.GetValue() == ("Smile \U0001f600 receive it. Added while the model was thinking.")


def test_applying_nothing_leaves_document_and_undo_alone(editor) -> None:
    editor.ChangeValue("Fine text.")
    _typed(editor, " More.")
    assert apply_corrections_to_editor(editor, []) == 0
    assert apply_corrections_to_editor(editor, [SpellCorrection("absent", "x", "")]) == 0
    assert editor.GetValue() == "Fine text. More."
    editor.Undo()
    assert editor.GetValue() == "Fine text.", "the user's own last edit is still the top of undo"


def test_quick_check_callback_keeps_undo(editor, monkeypatch) -> None:
    """The MainFrame path itself: it used to SetValue the corrected document."""
    import quill.ui.ai_spell_check_dialog as dialogs
    from quill.ui.main_frame import MainFrame

    class _Dialog:
        def __init__(self, _parent, text, corrections, _show) -> None:
            self.accepted_corrections = list(corrections)

        def show(self):
            return "ignored", len(self.accepted_corrections)

    monkeypatch.setattr(dialogs, "AISpellCheckDialog", _Dialog)

    class _Host:
        frame = None
        _show_modal_dialog = None
        statuses: list[str] = []

        def _set_status(self, message: str) -> None:
            self.statuses.append(message)

    host = _Host()
    host.editor = editor
    editor.ChangeValue("One teh.")
    _typed(editor, " Two.")
    MainFrame._show_ai_spell_check_dialog(
        host, editor.GetValue(), [SpellCorrection("teh", "the", "")]
    )
    assert editor.GetValue() == "One the. Two."
    editor.Undo()
    assert editor.GetValue() == "One teh. Two."
    editor.Undo()
    assert editor.GetValue() == "One teh."
    assert host.statuses[-1] == "AI spell check: 1 correction(s) applied."
