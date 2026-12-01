"""A disabled verb's 'Not available' help is undone when it is available again (#3809)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.ui.radio.calendar_dialog import _CalendarWindow


class _Button:
    def __init__(self, help_text: str) -> None:
        self._help = help_text

    def GetHelpText(self) -> str:  # noqa: N802 - wx spelling
        return self._help

    def SetHelpText(self, text: str) -> None:  # noqa: N802
        self._help = text

    def SetLabel(self, _label: str) -> None:  # noqa: N802
        pass

    def Enable(self, _on: bool) -> None:  # noqa: N802
        pass


def test_help_text_returns_after_a_row_becomes_available_again() -> None:
    button = _Button("Open the show notes for this program.")
    enabled = {"on": False}

    def actions_for(_event: Any, _now: Any) -> list[Any]:
        return [
            SimpleNamespace(
                action_id="notes",
                label="Show Notes",
                enabled=enabled["on"],
                reason="there are none",
            )
        ]

    fake: Any = SimpleNamespace(
        _selected=lambda: object(),
        _actions_for=actions_for,
        _verb_buttons=[("notes", button)],
        _verb_help={},
    )
    _CalendarWindow._sync(fake)
    assert button.GetHelpText() == "Not available: there are none."
    enabled["on"] = True
    _CalendarWindow._sync(fake)
    assert button.GetHelpText() == "Open the show notes for this program."
