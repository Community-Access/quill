"""Quill Eraser applies a fix as one narrow edit (#4499) and keeps the
remaining findings pointing at the right text afterwards (#4500).

Live wx on Windows: a real Rich Edit's undo history and positions.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.hygiene.engine import HygieneEngine, refresh_after_fix  # noqa: E402
from quill.core.read_only_guards import DocumentReadOnlyError  # noqa: E402
from quill.ui.main_frame_hygiene import HygieneMixin  # noqa: E402

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit undo")


class _Host(HygieneMixin):
    def __init__(self, editor, *, read_only: bool = False) -> None:
        self.editor = editor
        self.document = SimpleNamespace(set_text=lambda text: setattr(self, "mirror", text))
        self.read_only = read_only
        self.announced: list[str] = []

    def _announce(self, message: str) -> None:
        self.announced.append(message)

    def _refuse_edit_if_read_only(self) -> None:
        if self.read_only:
            raise DocumentReadOnlyError()


@pytest.fixture
def editor(wx_session_app):
    frame = wx.Frame(None)
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    yield ctrl
    frame.Destroy()


def test_a_fix_is_one_undo_step_after_an_emoji_and_keeps_history(editor) -> None:
    editor.ChangeValue("\U0001f600 Hello")
    editor.SetInsertionPointEnd()
    editor.WriteText("  world.")  # the user's own edit, which must survive
    text = editor.GetValue()
    finding = HygieneEngine().check(text)[0]
    host = _Host(editor)

    assert host._hygiene_apply_fix(finding) == "\U0001f600 Hello world."
    assert editor.GetValue() == "\U0001f600 Hello world."
    assert host.mirror == editor.GetValue()
    editor.Undo()
    assert editor.GetValue() == text, "one Undo takes back only the Eraser fix"
    editor.Undo()
    assert editor.GetValue() == "\U0001f600 Hello"


def test_a_read_only_document_is_refused_untouched(editor) -> None:
    editor.ChangeValue("Hello  world.")
    finding = HygieneEngine().check(editor.GetValue())[0]
    with pytest.raises(DocumentReadOnlyError):
        _Host(editor, read_only=True)._hygiene_apply_fix(finding)
    assert editor.GetValue() == "Hello  world."


def test_later_findings_follow_the_text_after_a_fix() -> None:
    text = "Hello   world.\nBye   now  ok."
    findings = HygieneEngine().check(text)
    new_text = HygieneEngine().apply_fix(text, findings[0])
    assert new_text is not None

    refreshed, stale = refresh_after_fix(findings, 0, new_text)

    assert stale == set()
    for finding in refreshed[1:]:
        assert new_text[finding.start_offset : finding.end_offset] == finding.original_text
        assert HygieneEngine().apply_fix(new_text, finding) is not None
    second = refreshed[1]
    assert (second.line, second.column) == (2, 3)


def test_a_finding_the_fix_overlapped_is_invalidated() -> None:
    text = "aaa  bbb"
    findings = HygieneEngine().check(text)
    from dataclasses import replace

    overlapping = replace(findings[0], start_offset=findings[0].start_offset + 1)
    new_text = HygieneEngine().apply_fix(text, findings[0])
    _refreshed, stale = refresh_after_fix([findings[0], overlapping], 0, new_text or "")
    assert stale == {1}


def test_the_dialog_shifts_the_rows_it_has_left(wx_session_app, editor) -> None:
    from quill.ui.hygiene_dialog import HygieneReviewDialog

    editor.ChangeValue("Hello   world.\nBye   now  ok.")
    host = _Host(editor)
    parent = wx.Frame(None)
    findings = HygieneEngine().check(editor.GetValue())
    dialog = HygieneReviewDialog(
        parent,
        findings,
        on_apply_fix=host._hygiene_apply_fix,
        on_go_to=lambda _f: None,
        on_rescan=lambda: None,
    )
    try:
        dialog._select_list_row(0)
        dialog._on_apply(None)
        dialog._select_list_row(0)  # the next finding, now first
        dialog._on_apply(None)
        assert editor.GetValue() == "Hello world.\nBye now  ok."
        assert dialog._list.GetItemCount() == 1
    finally:
        dialog.close()
        parent.Destroy()
