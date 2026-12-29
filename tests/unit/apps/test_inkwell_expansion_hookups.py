"""Inkwell's expansion, joined to the template language (IW-TPL-15, formatting, IW-EXP-3).

* a nested entry that could not come in is said, and the rest still expands;
* an entry that presses keys is typed piece by piece under the typing guard,
  stops with a spoken reason when the window or field changes, and is never
  offered a Backspace undo;
* a formatted entry carries its HTML to the transaction, which pastes it only
  where the target takes formatting;
* a refused undo says so and answers False, so the hook gives the Backspace back.

Every platform call is faked; nothing is typed for real.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.abbreviations import Abbreviation
from quill.core.expansion.matcher import GlobalMatch
from quill.core.external_text import ExternalTextReason, OperationResult, OperationStatus
from quill.ui.inkwell_expansion import InkwellExpansionMixin
from quill.ui.inkwell_key_typing import formatted_html


class _Runtime:
    def __init__(self, status: OperationStatus = OperationStatus.APPLIED) -> None:
        self.calls: list[dict[str, Any]] = []
        self.status = status

    def replace_typed_text(self, text: str, **kwargs: Any) -> OperationResult:
        self.calls.append({"text": text, **kwargs})
        return OperationResult(self.status, ExternalTextReason.APPLIED, "")


class _Hook:
    def __init__(self) -> None:
        self.noted: list[str] = []

    def note_expansion(
        self, *, abbreviation: str, expanded_text: str, trailing_space: bool
    ) -> None:
        self.noted.append(abbreviation)


class _Host(InkwellExpansionMixin):
    def __init__(self) -> None:
        self.said: list[str] = []
        self.runtime = _Runtime()
        self._hook = _Hook()
        self.frame = None
        self.places: list[tuple[int, int]] = []
        self.sent: list[str] = []
        self.waited: list[float] = []

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append(message)

    def _text_runtime(self) -> Any:
        return self.runtime

    def _injection_mode_now(self, match: Any = None) -> str:
        return "keys"

    def _clipboard_text(self) -> str:
        return "copied"

    def _after_expansion(self, match: GlobalMatch) -> None:
        pass

    # the key-typing seams
    def _front_window_and_focus(self) -> tuple[int, int]:
        return self.places.pop(0) if self.places else (5, 70)

    def _send_text_segment(self, text: str) -> bool:
        self.sent.append(text)
        return True

    def _press_key(self, key: str, modifiers: tuple[str, ...]) -> bool:
        self.sent.append("+".join((*modifiers, key)))
        return True

    def _wait(self, seconds: float) -> None:
        self.waited.append(seconds)


def _match(expansion: str, *, text: str = "", problem: str = "") -> GlobalMatch:
    entry = Abbreviation(id="1", abbreviation="sig", expansion=expansion)
    return GlobalMatch(
        abbreviation=entry,
        text=text or expansion,
        backspace_count=3,
        cursor_offset=0,
        has_cursor=False,
        trailing_space=False,
        trigger_char=" ",
        template=expansion,
        target_window=5,
        problem=problem,
    )


def test_a_nested_entry_problem_is_said_and_the_rest_expands(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host._on_global_match(_match("Best, Sam", problem="sig includes itself"))
    assert host.said == ["sig includes itself"]
    assert [call["text"] for call in host.runtime.calls] == ["Best, Sam"]


def test_a_plain_entry_arms_the_undo(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host._on_global_match(_match("Best, Sam"))
    assert host._hook.noted == ["sig "]
    assert "html" not in host.runtime.calls[0]


def test_an_entry_with_keys_never_arms_the_undo(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host._expanded(_match("Name${key:Tab}Address", text="Name\tAddress"))
    assert host._hook.noted == []


def test_a_formatted_entry_hands_its_html_to_the_transaction(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host._on_global_match(_match("${bold}Note:${end} closed", text="Note: closed"))
    (call,) = host.runtime.calls
    assert call["text"] == "Note: closed"  # the plain fallback, for a plain target
    assert call["html"] == "<strong>Note:</strong> closed"


def test_formatted_html_resolves_variables_and_keeps_the_marks() -> None:
    assert formatted_html("plain words") == ""
    html = formatted_html("${bold}${clipboard}${end}", "copied")
    assert html == "<strong>copied</strong>"
    listed = formatted_html("${list}\nOne\nTwo\n${end}")
    assert listed.startswith("<ul>")  # more than one paragraph: kept as blocks


def test_keys_are_pressed_between_the_pieces_of_text(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host.places = [(5, 70), (5, 70), (5, 71), (5, 70)]  # each key moves the focus
    assert host._type_with_keys("Sam${key:Tab}${key:Shift+Tab}${wait:200}", window=5, focus=70)
    assert host.sent == ["Sam", "Tab", "Shift+Tab"]
    assert 0.2 in host.waited
    assert host.said == []


def test_the_text_pieces_are_resolved_like_any_expansion(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host._type_with_keys("[${clipboard}]${key:Enter}", window=5, focus=70)
    assert host.sent[0] == "[copied]"


def test_a_different_window_stops_it_with_a_reason(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host.places = [(5, 70), (5, 70), (9, 72)]
    assert not host._type_with_keys("Sam${key:Tab}Address", window=5, focus=70)
    assert host.sent == ["Sam", "Tab"]
    assert host.said == ["Stopped typing: a different window came to the front."]


def test_focus_moving_without_a_key_stops_it(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    host.places = [(5, 71)]
    assert not host._type_with_keys("Sam${key:Tab}", window=5, focus=70)
    assert host.sent == []
    assert host.said == ["Stopped typing: the focus moved to another place."]


def test_an_unsafe_key_types_nothing_and_says_why(wx_call_after) -> None:
    wx_call_after()
    host = _Host()
    assert not host._type_with_keys("Sam${key:Alt+F4}", window=5, focus=70)
    assert host.sent == []
    assert host.said and host.said[0].startswith("Nothing was typed, because")


@pytest.mark.parametrize(
    ("status", "applied"),
    [(OperationStatus.APPLIED, True), (OperationStatus.STALE, False)],
)
def test_the_undo_answers_whether_it_was_typed(wx_call_after, status, applied) -> None:
    from quill.core.expansion.undo import UndoPlan

    wx_call_after()
    host = _Host()
    host.runtime = _Runtime(status)
    assert host._on_global_undo(UndoPlan(backspaces=4, text="sig ", window_handle=5)) is applied
    assert host.said and (host.said[0] == "Undone.") is applied


def test_an_empty_plan_is_not_an_undo() -> None:
    from quill.core.expansion.undo import UndoPlan

    assert _Host()._on_global_undo(UndoPlan(backspaces=0, text="")) is False
