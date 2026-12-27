"""Selection-bound local voice review: no microphone or provider is used."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

from quill.ui.agent_voice_composer_target import NativeComposerVoiceTarget


class _NativeRange:
    """Native offset endpoint; record Replace arguments, not Python indexing."""

    def __init__(self) -> None:
        self.value = "🎄 line\nKeep old suffix"
        self.selection = (13, 16)  # native offset, intentionally opaque
        self.deleted = False
        self.editable = True
        self.enabled = True
        self.replacements = []
        self.handler = None

    def Bind(self, _event, handler) -> None:
        self.handler = handler

    def Unbind(self, _event, *, handler) -> None:
        assert handler == self.handler
        self.handler = None

    def GetValue(self):
        return self.value

    def GetSelection(self):
        return self.selection

    def IsBeingDeleted(self) -> bool:
        return self.deleted

    def IsEditable(self) -> bool:
        return self.editable

    def IsEnabled(self) -> bool:
        return self.enabled

    def Replace(self, start, end, text) -> None:
        self.replacements.append((start, end, text))

    def edit_and_restore(self) -> None:
        event = SimpleNamespace(Skip=lambda: None)
        old = self.value
        self.value = "temporary edit"
        self.handler(event)
        self.value = old
        self.handler(event)


def test_exact_original_native_range_is_consumed_once() -> None:
    control = _NativeRange()
    target = NativeComposerVoiceTarget(lambda: control, lambda: None)
    captured = target.target()
    assert target.insert_selection(captured, "local reviewed text")
    assert control.replacements == [(13, 16, "local reviewed text")]
    assert not target.insert_selection(captured, "duplicate")
    assert len(control.replacements) == 1
    target.close()
    assert control.handler is None


def test_stale_text_selection_owner_pending_and_destroyed_ranges_refused() -> None:
    first, other = _NativeRange(), _NativeRange()
    current = [first]
    waiting = [None]
    target = NativeComposerVoiceTarget(lambda: current[0], lambda: waiting[0])
    captured = target.target()
    first.selection = (12, 12)
    assert not target.insert_selection(captured, "stale")
    captured = target.target()
    first.edit_and_restore()
    assert not target.insert_selection(captured, "ABA edit")
    captured = target.target()
    first.value += " altered without event"
    assert not target.insert_selection(captured, "stale draft")
    captured = target.target()
    current[0] = other
    assert not target.insert_selection(captured, "wrong owner")
    captured = target.target()
    waiting[0] = object()
    assert not target.insert_selection(captured, "pending question")
    blocked = target.target()
    assert not target.insert_selection(blocked, "pending")
    waiting[0] = None
    captured = target.target()
    other.editable = False
    assert not target.insert_selection(captured, "read only")
    other.editable = True
    other.enabled = False
    assert not target.insert_selection(captured, "disabled")
    other.enabled = True
    other.deleted = True
    assert not target.insert_selection(captured, "deleted")
    assert not first.replacements and not other.replacements


def test_empty_review_cannot_remove_selection() -> None:
    control = _NativeRange()
    target = NativeComposerVoiceTarget(lambda: control, lambda: None)
    assert not target.insert_selection(target.target(), "  ")
    assert not control.replacements
    target.close()


def test_unavailable_owner_or_pending_lookup_refuses_review() -> None:
    control = _NativeRange()
    failed = [False]

    def pending():
        if failed[0]:
            raise RuntimeError("native owner destroyed")
        return None

    target = NativeComposerVoiceTarget(lambda: control, pending)
    captured = target.target()
    failed[0] = True
    assert not target.insert_selection(captured, "must not insert")
    assert not control.replacements
    target.close()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="actual native text control requires a display",
)
def test_real_native_control_replaces_exact_range(wx_session_app) -> None:
    import wx

    frame = wx.Frame(None)
    control = wx.TextCtrl(frame, style=wx.TE_MULTILINE)
    target = NativeComposerVoiceTarget(lambda: control, lambda: None)
    try:
        control.SetValue("🎄 first\nKeep target suffix\nlast")
        control.SetSelection(control.XYToPosition(5, 1), control.XYToPosition(11, 1))
        assert control.GetStringSelection() == "target"
        captured = target.target()
        assert target.insert_selection(captured, "reviewed")
        assert control.GetValue().replace("\r\n", "\n") == "🎄 first\nKeep reviewed suffix\nlast"
        assert not target.insert_selection(captured, "repeat")
    finally:
        target.close()
        frame.Destroy()
