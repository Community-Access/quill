"""Developer Console writes honour the Read-Only Guard and keep native Undo (#4691 row 21).

``q.set_text(...)`` called ``SetValue`` on the editor: that ignored the
Read-Only Guard and threw away the control's whole Undo history. Checked only
with a local synthetic editor; no console window is opened and no code is run.
"""

from __future__ import annotations

import sys

import pytest

from quill.core.read_only_guards import DocumentReadOnlyError
from quill.ui.main_frame_devtools import DevToolsMixin

wx = pytest.importorskip("wx")


class _Frame(DevToolsMixin):
    def __init__(self, editor, *, read_only: bool = False) -> None:
        self.editor = editor
        self._read_only = read_only

    def _refuse_edit_if_read_only(self) -> None:
        if self._read_only:
            raise DocumentReadOnlyError()


@pytest.fixture
def editor(wx_session_app):
    frame = wx.Frame(None)
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    yield ctrl
    frame.Destroy()


def test_set_text_on_a_read_only_document_is_refused_and_changes_nothing(editor) -> None:
    editor.ChangeValue("keep me")
    frame = _Frame(editor, read_only=True)

    with pytest.raises(DocumentReadOnlyError):
        frame.console_set_editor_text("replaced")

    assert editor.GetValue() == "keep me"


def test_replace_selection_on_a_read_only_document_is_refused(editor) -> None:
    editor.ChangeValue("keep me")
    editor.SetSelection(0, 4)
    frame = _Frame(editor, read_only=True)

    with pytest.raises(DocumentReadOnlyError):
        frame.console_replace_selection("lose")

    assert editor.GetValue() == "keep me"


@pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit undo")
def test_set_text_is_one_undo_step_and_earlier_edits_stay_undoable(editor) -> None:
    editor.ChangeValue("first line\n")
    editor.SetInsertionPointEnd()
    editor.WriteText("typed by hand\n")
    before = editor.GetValue()
    frame = _Frame(editor)

    frame.console_set_editor_text("first line\ntyped by script\n")

    assert editor.GetValue() == "first line\ntyped by script\n"
    editor.Undo()
    assert editor.GetValue() == before, "one Undo takes back the console's write"
    assert editor.CanUndo(), "and what was typed before it is still undoable"
    editor.Undo()
    assert editor.GetValue() == "first line\n"


def test_setting_the_same_text_touches_nothing(editor) -> None:
    editor.ChangeValue("same")
    editor.EmptyUndoBuffer()
    frame = _Frame(editor)

    frame.console_set_editor_text("same")

    assert editor.GetValue() == "same"
    assert not editor.CanUndo()
