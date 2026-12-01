"""A right-click acts on the row under the pointer (#3809)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.ui.podcasts.context_row import select_row_under_pointer


class _ContextMenuEvent:
    def __init__(self, position: Any) -> None:
        self._position = position

    def GetPosition(self) -> Any:  # noqa: N802 - wx spelling
        return self._position


class _MouseEvent:
    def __init__(self, position: Any) -> None:
        self._position = position

    def GetPosition(self) -> Any:  # noqa: N802
        return self._position


_WX = SimpleNamespace(DefaultPosition=(-1, -1), NOT_FOUND=-1, ContextMenuEvent=_ContextMenuEvent)


class _List:
    def __init__(self, selected: int, hit: int) -> None:
        self.selected = selected
        self._hit = hit
        self.hit_at: Any = None

    def GetSelection(self) -> int:  # noqa: N802
        return self.selected

    def SetSelection(self, row: int) -> None:  # noqa: N802
        self.selected = row

    def HitTest(self, position: Any) -> int:  # noqa: N802
        self.hit_at = position
        return self._hit

    def ScreenToClient(self, position: Any) -> Any:  # noqa: N802
        return ("client", position)


def test_a_mouse_right_click_selects_the_row_under_it() -> None:
    listbox = _List(selected=0, hit=4)
    select_row_under_pointer(listbox, _MouseEvent((10, 90)), _WX)
    assert listbox.selected == 4
    assert listbox.hit_at == (10, 90)


def test_a_context_menu_event_converts_screen_to_client_first() -> None:
    listbox = _List(selected=0, hit=2)
    select_row_under_pointer(listbox, _ContextMenuEvent((300, 400)), _WX)
    assert listbox.hit_at == ("client", (300, 400))
    assert listbox.selected == 2


def test_the_keyboard_context_menu_keeps_the_selection() -> None:
    listbox = _List(selected=3, hit=1)
    select_row_under_pointer(listbox, _ContextMenuEvent((-1, -1)), _WX)
    assert listbox.selected == 3
    assert listbox.hit_at is None


def test_a_click_below_the_last_row_keeps_the_selection() -> None:
    listbox = _List(selected=3, hit=-1)
    select_row_under_pointer(listbox, _MouseEvent((5, 500)), _WX)
    assert listbox.selected == 3
