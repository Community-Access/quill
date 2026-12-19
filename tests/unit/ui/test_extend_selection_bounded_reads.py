"""#4694 row 61: Extend Selection reads the document only when a key needs it.

``_move_extend_selection_caret`` copied the whole buffer (``GetValue``) at the
top of every movement key, including Up, Down, Page Up and Page Down, which
never used it. These tests drive the shared mixin with a counting control.
"""

from __future__ import annotations

import types

from quill.core.document_text import DocumentText
from quill.ui.extend_selection_mode import ExtendSelectionMixin

_WX = types.SimpleNamespace(
    WXK_LEFT=314,
    WXK_UP=315,
    WXK_RIGHT=316,
    WXK_DOWN=317,
    WXK_HOME=313,
    WXK_END=312,
    WXK_PAGEUP=366,
    WXK_PAGEDOWN=367,
)


class _Control:
    """A text control that counts whole-buffer copies; no visual line mapping."""

    def __init__(self, text: str, caret: int) -> None:
        self.text = text
        self.caret = caret
        self.selection = (caret, caret)
        self.value_reads = 0

    def GetValue(self) -> str:  # noqa: N802 - wx's name
        self.value_reads += 1
        return self.text

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return self.caret

    def SetInsertionPoint(self, position: int) -> None:  # noqa: N802
        self.caret = position

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self.selection = (start, end)

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802
        return self.selection

    def GetClientSize(self) -> types.SimpleNamespace:  # noqa: N802
        return types.SimpleNamespace(height=100)

    def GetCharHeight(self) -> int:  # noqa: N802
        return 20

    def PositionToXY(self, position: int) -> tuple[bool, int, int]:  # noqa: N802
        before = self.text[:position]
        row = before.count("\n")
        return True, position - (before.rfind("\n") + 1), row

    def XYToPosition(self, column: int, row: int) -> int:  # noqa: N802
        starts = [0] + [i + 1 for i, ch in enumerate(self.text) if ch == "\n"]
        return starts[row] + column

    def GetNumberOfLines(self) -> int:  # noqa: N802
        return self.text.count("\n") + 1

    def GetLineLength(self, row: int) -> int:  # noqa: N802
        return len(self.text.split("\n")[row])


class _Host(ExtendSelectionMixin):
    def __init__(self, text: str, caret: int, *, mirror: bool) -> None:
        self._wx = _WX
        self.control = _Control(text, caret)
        self.spoken: list[str] = []
        self._announce = self.spoken.append
        if mirror:
            self.doc_text = DocumentText(lambda: self.control.text)


def _key(code: int, *, ctrl: bool = False) -> types.SimpleNamespace:
    return types.SimpleNamespace(
        GetKeyCode=lambda: code, ControlDown=lambda: ctrl, AltDown=lambda: False
    )


def test_vertical_keys_never_copy_the_buffer() -> None:
    host = _Host("one\ntwo\nthree\nfour", 1, mirror=False)
    host.toggle_extend_selection_mode(True)
    host.control.value_reads = 0
    for code in (_WX.WXK_DOWN, _WX.WXK_DOWN, _WX.WXK_UP, _WX.WXK_PAGEDOWN, _WX.WXK_PAGEUP):
        assert host.handle_extend_selection_key(_key(code))
    assert host.control.value_reads == 0
    assert host.control.caret == 1


def test_with_a_mirror_no_key_copies_the_buffer_and_the_range_is_exact() -> None:
    text = "alpha beta\ngamma delta"
    host = _Host(text, 0, mirror=True)
    host.toggle_extend_selection_mode(True)
    for code, ctrl in (
        (_WX.WXK_RIGHT, True),  # word right
        (_WX.WXK_END, False),
        (_WX.WXK_DOWN, False),
        (_WX.WXK_LEFT, False),
        (_WX.WXK_END, True),  # document end
    ):
        assert host.handle_extend_selection_key(_key(code, ctrl=ctrl))
    assert host.control.value_reads == 0
    assert host.control.caret == len(text)
    host._apply_extend_selection()  # noqa: SLF001
    assert host.control.selection == (0, len(text))


def test_without_a_mirror_horizontal_keys_still_read_the_control() -> None:
    host = _Host("alpha beta", 0, mirror=False)
    host.toggle_extend_selection_mode(True)
    assert host.handle_extend_selection_key(_key(_WX.WXK_END))
    assert host.control.caret == len("alpha beta")
