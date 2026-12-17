"""Right and Tab step over *runs* of hidden status cells, not just one."""

from __future__ import annotations

from types import SimpleNamespace

from quill.apps.lite_status_cells import CELLS
from quill.apps.lite_window_status import DocumentStatusMixin

_HIDDEN = {"page", "project", "workbench", "progress"}


def _bar(hidden: set[str]):
    focused: list[str] = []
    buttons = {
        cell.key: SimpleNamespace(
            IsShown=(lambda key=cell.key: key not in hidden),
            SetFocus=(lambda key=cell.key: focused.append(key)),
        )
        for cell in CELLS
    }
    bar = SimpleNamespace(_status_buttons=buttons, _active_cell_index=0)
    return bar, focused


def _index(key: str) -> int:
    return [cell.key for cell in CELLS].index(key)


def test_right_from_saved_state_reaches_ai_past_hidden_cells() -> None:
    bar, focused = _bar(_HIDDEN)
    DocumentStatusMixin._focus_cell(bar, _index("saved") + 1)
    assert focused == ["ai"]
    assert CELLS[bar._active_cell_index].key == "ai"


def test_left_from_ai_reaches_saved_state_past_hidden_cells() -> None:
    bar, focused = _bar(_HIDDEN)
    DocumentStatusMixin._focus_cell(bar, _index("ai") - 1, -1)
    assert focused == ["saved"]


def test_running_progress_is_focusable_from_saved_state() -> None:
    bar, focused = _bar(_HIDDEN - {"progress"})
    DocumentStatusMixin._focus_cell(bar, _index("saved") + 1)
    assert focused == ["progress"]


def test_nothing_visible_ahead_leaves_focus_alone() -> None:
    bar, focused = _bar(_HIDDEN | {"ai", "message"})
    bar._active_cell_index = _index("saved")
    DocumentStatusMixin._focus_cell(bar, _index("saved") + 1)
    assert focused == []
    assert bar._active_cell_index == _index("saved")
