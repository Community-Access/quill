"""Encode All Non-ASCII writes back only into the unchanged span it converted (#4491).

The worker is delayed by a test double: ``_run_background_task`` keeps the
completion callback so the test can edit the document, or switch tabs, before
the result arrives.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.ui.atomic_edit import replace_changed_text  # noqa: E402
from quill.ui.power_tools_entities import (  # noqa: E402
    STALE_MESSAGE,
    WRONG_TAB_MESSAGE,
    encode_all_non_ascii,
)

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit")


class _Host:
    def __init__(self, editor) -> None:
        self.editor = editor
        self.document = SimpleNamespace(encoding="utf-8-sig", set_text=lambda _t: None)
        self.pending: list = []
        self.announced: list[str] = []
        self.statuses: list[str] = []

    def _document_is_read_only(self) -> bool:
        return False

    def _run_background_task(self, _label, work, done) -> None:
        self.pending.append((work, done))

    def finish(self) -> None:
        work, done = self.pending.pop()
        done(work(lambda *_a: None))

    def _replace_document_text(self, updated: str) -> None:
        replace_changed_text(self.editor, self.editor.GetValue(), updated)

    def _announce(self, message: str) -> None:
        self.announced.append(message)

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)


@pytest.fixture
def frame(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _editor(frame, text: str):
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    ctrl.ChangeValue(text)
    return ctrl


def test_unchanged_document_converts_as_one_undo_step(frame) -> None:
    editor = _editor(frame, "café \U0001f600")
    host = _Host(editor)
    encode_all_non_ascii(host)
    host.finish()
    assert editor.GetValue().startswith("caf&")
    assert editor.GetValue().isascii()
    assert host.document.encoding == "utf-8"
    editor.Undo()
    assert editor.GetValue() == "café \U0001f600"


def test_typing_after_the_span_is_kept(frame) -> None:
    editor = _editor(frame, "naïve")
    host = _Host(editor)
    editor.SetSelection(0, 5)
    encode_all_non_ascii(host)
    editor.SetInsertionPointEnd()
    editor.WriteText(" text typed meanwhile")
    host.finish()
    assert editor.GetValue().endswith(" text typed meanwhile")
    assert "ï" not in editor.GetValue()


def test_an_edit_inside_the_span_refuses_and_keeps_the_edit(frame) -> None:
    editor = _editor(frame, "café au lait")
    host = _Host(editor)
    encode_all_non_ascii(host)
    editor.SetInsertionPoint(0)
    editor.WriteText("Le ")
    host.finish()
    assert editor.GetValue() == "Le café au lait"
    assert host.announced == [STALE_MESSAGE]


def test_a_tab_switch_refuses_and_leaves_both_documents_alone(frame) -> None:
    first = _editor(frame, "café")
    second = _editor(frame, "other ü")
    host = _Host(first)
    encode_all_non_ascii(host)
    host.editor = second
    host.document = SimpleNamespace(encoding="utf-8", set_text=lambda _t: None)
    host.finish()
    assert first.GetValue() == "café"
    assert second.GetValue() == "other ü"
    assert host.announced == [WRONG_TAB_MESSAGE]


def test_the_power_tools_command_uses_the_guarded_path(frame) -> None:
    """Through the command itself: on the old path this edit was silently undone."""
    from quill.ui.main_frame_power_tools import PowerToolsActionsMixin

    editor = _editor(frame, "café")
    host = _Host(editor)
    PowerToolsActionsMixin.encode_all_non_ascii(host)
    editor.SetInsertionPoint(0)
    editor.WriteText("Le ")
    host.finish()
    assert editor.GetValue() == "Le café"
