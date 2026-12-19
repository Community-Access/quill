"""List Manager: nested items move only among their siblings (#4538).

Drives the real dialog: selects a node in the tree, presses Move Up / Move Down,
and reads back the list block it would write. Before the fix, moving child B up
past its own parent put it under parent A; at a boundary the button now says
why nothing moved instead of doing nothing in silence.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.main_frame import MainFrame
from quill.ui.main_frame_list_manager import _ListManagerItem, _ListManagerState

#   - A
#     - A1
#   - B
#     - B1
#       - B1x      (two depth levels; moves with B1)
#     - B2
ITEMS = [
    ("A", 0),
    ("A1", 1),
    ("B", 0),
    ("B1", 1),
    ("B1x", 2),
    ("B2", 1),
]


def _press(wx: Any, dialog: Any, label: str) -> None:
    for child in dialog.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel() == label:
            event = wx.CommandEvent(wx.wxEVT_BUTTON, child.GetId())
            event.SetEventObject(child)
            child.GetEventHandler().ProcessEvent(event)
            return
    raise AssertionError(f"no {label} button")


def _select(wx: Any, dialog: Any, text: str) -> None:
    tree = next(child for child in _descendants(dialog) if isinstance(child, wx.TreeCtrl))
    found: list[Any] = []

    def walk(node: Any) -> None:
        if tree.GetItemText(node).endswith(f" {text}"):
            found.append(node)
        child, cookie = tree.GetFirstChild(node)
        while child.IsOk():
            walk(child)
            child, cookie = tree.GetNextChild(node, cookie)

    walk(tree.GetRootItem())
    tree.SelectItem(found[0])
    event = wx.TreeEvent(wx.wxEVT_TREE_SEL_CHANGED, tree, found[0])
    tree.GetEventHandler().ProcessEvent(event)


def _descendants(window: Any) -> list[Any]:
    out: list[Any] = []
    for child in window.GetChildren():
        out.append(child)
        out.extend(_descendants(child))
    return out


def _run(script: Callable[[Any, Any], None]) -> tuple[list[str], list[str]]:
    import wx

    frame = MainFrame.__new__(MainFrame)
    frame._wx = wx
    frame.frame = wx.Frame(None)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]
    frame._indent_unit = lambda: "  "  # type: ignore[method-assign]

    class _Editor:
        def GetValue(self) -> str:  # noqa: N802 - wx's name
            return ""

    frame.editor = _Editor()

    def modal(dialog: Any, _title: str) -> int:
        script(wx, dialog)
        return wx.ID_OK

    frame._show_modal_dialog = modal  # type: ignore[method-assign]
    state = _ListManagerState(
        start=0,
        end=0,
        trailing_newline=False,
        base_indent="",
        items=[_ListManagerItem(kind="bullet", text=t, level=lv) for t, lv in ITEMS],
    )
    try:
        result = frame._show_list_manager_dialog(state)
    finally:
        frame.frame.Destroy()
    assert result is not None
    return result.split("\n"), statuses


def test_moving_a_first_child_up_stays_under_its_parent(wx_session_app: Any) -> None:
    def script(wx: Any, dialog: Any) -> None:
        _select(wx, dialog, "B1")
        _press(wx, dialog, "Move Up")

    lines, statuses = _run(script)
    assert lines == ["- A", "  - A1", "- B", "  - B1", "    - B1x", "  - B2"]
    assert statuses == ["Already the first item at this level"]


def test_moving_a_last_child_down_stays_under_its_parent(wx_session_app: Any) -> None:
    def script(wx: Any, dialog: Any) -> None:
        _select(wx, dialog, "A1")
        _press(wx, dialog, "Move Down")

    lines, statuses = _run(script)
    assert lines == ["- A", "  - A1", "- B", "  - B1", "    - B1x", "  - B2"]
    assert statuses == ["Already the last item at this level"]


def test_sibling_moves_carry_the_whole_subtree_both_ways(wx_session_app: Any) -> None:
    def script(wx: Any, dialog: Any) -> None:
        _select(wx, dialog, "B2")
        _press(wx, dialog, "Move Up")
        # The selection follows the moved item, so a second press moves it again.
        _press(wx, dialog, "Move Up")
        _press(wx, dialog, "Move Down")

    lines, statuses = _run(script)
    assert lines == ["- A", "  - A1", "- B", "  - B1", "    - B1x", "  - B2"]
    assert statuses == [
        "Moved list item up",
        "Already the first item at this level",
        "Moved list item down",
    ]


def test_top_level_moves_carry_children(wx_session_app: Any) -> None:
    def script(wx: Any, dialog: Any) -> None:
        _select(wx, dialog, "B")
        _press(wx, dialog, "Move Up")

    lines, statuses = _run(script)
    assert lines == ["- B", "  - B1", "    - B1x", "  - B2", "- A", "  - A1"]
    assert statuses == ["Moved list item up"]
