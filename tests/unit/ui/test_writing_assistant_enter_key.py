"""Enter in the Writing Assistant respects the focused control (#3588)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.assistant_tools import WritingAssistantDialog

_FOCUS: list[object] = [None]
_WX = SimpleNamespace(
    WXK_RETURN=13,
    WXK_NUMPAD_ENTER=370,
    Window=SimpleNamespace(FindFocus=lambda: _FOCUS[0]),
)


class _Key:
    def __init__(self, target: object, *, code: int = 13, shift: bool = False) -> None:
        _FOCUS[0] = target  # the control that has keyboard focus
        self._code = code
        self._shift = shift
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx shape
        return self._code

    def ShiftDown(self) -> bool:  # noqa: N802 - wx shape
        return self._shift

    def Skip(self) -> None:  # noqa: N802 - wx shape
        self.skipped = True


@pytest.fixture
def assistant():
    dialog = WritingAssistantDialog.__new__(WritingAssistantDialog)
    dialog._wx = _WX
    dialog.results = object()
    dialog.prompt = object()
    dialog.close_button = object()
    dialog.python_button = object()
    ran: list[bool] = []
    dialog._run_selected = lambda: ran.append(True)
    return dialog, ran


def test_enter_on_the_action_list_runs_the_selected_action(assistant) -> None:
    dialog, ran = assistant
    event = _Key(dialog.results)
    dialog._on_char_hook(event)
    assert ran == [True]
    assert not event.skipped


@pytest.mark.parametrize("name", ["prompt", "close_button", "python_button"])
def test_enter_elsewhere_is_left_to_the_focused_control(assistant, name) -> None:
    dialog, ran = assistant
    event = _Key(getattr(dialog, name))
    dialog._on_char_hook(event)
    assert ran == []
    assert event.skipped


def test_other_keys_pass_through(assistant) -> None:
    dialog, ran = assistant
    event = _Key(dialog.results, code=ord("A"))
    dialog._on_char_hook(event)
    assert ran == [] and event.skipped
