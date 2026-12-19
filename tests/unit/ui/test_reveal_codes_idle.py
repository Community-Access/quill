"""#2673: Reveal Codes keeps up with the editor without rebuilding per keystroke.

The idle handler used to compare ``(editor, length, caret)`` and rebuild the
whole token stream whenever the length moved -- once per typed character on a
document of any size -- while a same-length edit (overtype, an equal-size
replacement, the Undo of one) never rebuilt at all and left the pane stale.
It now follows the document's own revision counter and coalesces rebuilds
behind one restarting timer.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.document import Document
from quill.ui.main_frame_reveal_codes import RevealCodesMixin


class _Timer:
    def __init__(self, delay: int, callback: Any) -> None:
        self.delay = delay
        self.callback = callback
        self.stopped = False

    def Stop(self) -> None:
        self.stopped = True


class _Wx:
    def __init__(self) -> None:
        self.timers: list[_Timer] = []

    def CallLater(self, delay: int, callback: Any) -> _Timer:
        timer = _Timer(delay, callback)
        self.timers.append(timer)
        return timer

    def fire_pending(self) -> None:
        for timer in [t for t in self.timers if not t.stopped]:
            timer.stopped = True
            timer.callback()


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.caret = 0

    def GetLastPosition(self) -> int:
        return len(self.text)

    def GetInsertionPoint(self) -> int:
        return self.caret


class _Pane:
    def __init__(self) -> None:
        self.rebuilds = 0
        self.syncs = 0
        self.shown = True
        self.panel = SimpleNamespace(IsShown=lambda: self.shown)

    def rebuild(self) -> None:
        self.rebuilds += 1

    def sync_from_editor(self) -> None:
        self.syncs += 1

    def has_focus(self) -> bool:
        return False


class _Host(RevealCodesMixin):
    def __init__(self, text: str) -> None:
        self._wx = _Wx()
        self.editor = _Editor(text)
        self.document = Document(text=text)
        self._reveal_pane = _Pane()

    def type(self, new_text: str, caret: int) -> None:
        """What one keystroke does: the control changes, EVT_TEXT syncs the document."""
        self.editor.text = new_text
        self.editor.caret = caret
        self.document.set_text(new_text)

    def idle(self) -> None:
        self._reveal_on_idle(SimpleNamespace(Skip=lambda: None))


def test_typing_coalesces_rebuilds_behind_one_timer() -> None:
    host = _Host("# Title\n")
    host.idle()  # first sight: build at once
    pane = host._reveal_pane
    assert pane.rebuilds == 1

    text = host.editor.text
    for letter in "hello":
        text += letter
        host.type(text, len(text))
        host.idle()
    assert pane.rebuilds == 1, "the pane was rebuilt on a keystroke"
    pending = [t for t in host._wx.timers if not t.stopped]
    assert len(pending) == 1, "each keystroke restarts the one timer"

    host._wx.fire_pending()
    assert pane.rebuilds == 2, "a pause in typing rebuilds once"


def test_a_same_length_edit_still_rebuilds() -> None:
    host = _Host("**bold**")
    host.idle()
    pane = host._reveal_pane
    host.type("*italic*", 0)  # same length, caret where it was
    host.idle()
    host._wx.fire_pending()
    assert pane.rebuilds == 2, "a same-length edit left the pane stale"


def test_switching_editors_rebuilds_at_once_and_caret_moves_only_sync() -> None:
    host = _Host("one")
    host.idle()
    pane = host._reveal_pane
    host.editor.caret = 2
    host.idle()
    assert (pane.rebuilds, pane.syncs) == (1, 1)

    host.editor = _Editor("another tab")
    host.document = Document(text="another tab")
    host.idle()
    assert pane.rebuilds == 2


def test_a_late_timer_after_the_pane_is_hidden_does_nothing() -> None:
    host = _Host("text")
    host.idle()
    pane = host._reveal_pane
    host.type("text!", 5)
    host.idle()
    pane.shown = False
    host._wx.fire_pending()
    assert pane.rebuilds == 1
