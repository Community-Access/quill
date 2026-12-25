"""An AI answer goes back to the document it was asked from, or says why not.

#4705 row 1. The code is the shared ``AiAnswersMixin`` both editors mix in, so
it is exercised here through QUILL Lite's window (one control, where the risk
is a different file opened in the same window) and through a two-control host
standing in for QUILL's tabs (where the risk is another tab in front).
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.ai.answer_origin import CHANGED, CLOSED, ELSEWHERE, same_document
from quill.ui.hosted_ai_answers import AiAnswersMixin, AnswerOrigin


class _Recorder:
    last: dict | None = None

    def __init__(self, *args, **kwargs):
        type(self).last = {"args": args, "kwargs": kwargs}

    def Show(self):  # noqa: N802 - wx API shape
        pass

    def Raise(self):  # noqa: N802 - wx API shape
        pass

    def SetFocus(self):  # noqa: N802 - wx API shape
        pass

    def Bind(self, *_args, **_kwargs):  # noqa: N802 - wx API shape
        pass


@pytest.fixture
def result_frame(monkeypatch):
    import quill.ui.hosted_ai_pad as pad

    cls = type("AiResultFrame", (_Recorder,), {"last": None})
    monkeypatch.setattr(pad, "AiResultFrame", cls)
    return cls


# --------------------------------------------------------------------------- #
# The rule, wx-free
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("before", "after", "same"),
    [
        ("One two three.", "One two three.", True),
        ("One two three.", "One two and a half three.", True),  # typed in one place
        ("One two three.", "One two three. And then a great deal more was typed.", True),
        ("", "Typed into an empty document.", True),
        ("A chapter about owls.\n" * 40, "Minutes of the March meeting.\n" * 40, False),
        ("A chapter about owls.", "", False),  # emptied: New, or everything deleted
    ],
)
def test_same_document_allows_typing_and_refuses_another_file(before, after, same) -> None:
    assert same_document(before, after) is same


def test_same_document_holds_for_a_long_document_edited_in_one_place() -> None:
    long = "x" * 200000
    assert same_document(long + "tail", long + " typed here " + "tail")
    assert same_document("head" + long, "head and more " + long)
    assert not same_document(long, "y" * 200000)


# --------------------------------------------------------------------------- #
# QUILL Lite: one control, another file opened in it
# --------------------------------------------------------------------------- #


def test_the_answer_goes_in_at_the_cursor_when_the_document_is_the_same(
    lite_window, result_frame
) -> None:
    win = lite_window("Hello world.", cursor=5)
    win.app.settings.ai_answer_delivery = "cursor"
    origin = win._ai_origin()
    win.control.SetValue("Hello world. More typed while waiting.")
    win.control.SetInsertionPoint(5)

    win._show_ai_result("ask", " there", "", 0, 0, "", "ask", origin=origin)

    assert win.control.GetValue() == "Hello there world. More typed while waiting."
    assert result_frame.last is None


def test_another_file_in_the_same_window_does_not_receive_the_answer(
    lite_window, result_frame
) -> None:
    win = lite_window("A chapter about owls, asked about while it was open.", cursor=5)
    win.app.settings.ai_answer_delivery = "cursor"
    origin = win._ai_origin()
    other = "Minutes of the March meeting, opened while the answer was coming."
    win.control.SetValue(other)

    win._show_ai_result("ask", "An answer about owls.", "", 0, 0, "", "ask", origin=origin)

    assert win.control.GetValue() == other
    built = result_frame.last["kwargs"]
    assert built["text"] == "An answer about owls."  # kept, in the window
    assert CHANGED in built["note"]
    assert any(CHANGED in said for said in win.announcements)
    assert not any("inserted at the cursor" in said for said in win.announcements)


def test_replace_pressed_later_checks_the_document_again(lite_window, result_frame) -> None:
    win = lite_window("First paragraph.\n\nSecond paragraph.")
    origin = win._ai_origin()
    win._show_ai_result("rewrite", "A summary.", "", 0, 16, "First paragraph.", "", origin=origin)
    replace = result_frame.last["kwargs"]["on_replace"]
    assert replace is not None
    changed = "Something else entirely is here now, in the same window."
    win.control.SetValue(changed)

    assert replace("A summary.") is False

    assert win.control.GetValue() == changed
    assert any("was not replaced" in said for said in win.announcements)


def test_replace_still_replaces_when_nothing_moved(lite_window, result_frame) -> None:
    win = lite_window("First paragraph.\n\nSecond paragraph.")
    origin = win._ai_origin()
    win._show_ai_result("rewrite", "A summary.", "", 0, 16, "First paragraph.", "", origin=origin)

    assert result_frame.last["kwargs"]["on_replace"]("A summary.") is True

    assert win.control.GetValue() == "A summary.\n\nSecond paragraph."


# --------------------------------------------------------------------------- #
# QUILL: one control per tab, another tab in front
# --------------------------------------------------------------------------- #


class _Control:
    def __init__(self, text: str, caret: int = 0, alive: bool = True) -> None:
        self.text = text
        self.caret = caret
        self.alive = alive
        self._selection = (caret, caret)

    def __bool__(self) -> bool:  # a destroyed wx window is falsy
        return self.alive

    def GetValue(self) -> str:  # noqa: N802 - wx API shape
        return self.text

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return self.caret

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self._selection = (start, end)

    def WriteText(self, text: str) -> None:  # noqa: N802
        start, end = self._selection
        self.text = self.text[:start] + text + self.text[end:]


class _TabbedHost(AiAnswersMixin):
    """The hooks QUILL's adapter supplies, over two tabs' controls."""

    def __init__(self, *controls: _Control) -> None:
        self.tabs = list(controls)
        self.editor = controls[0]
        self.said: list[str] = []
        self.shown: list = []
        self._host = SimpleNamespace(
            settings=SimpleNamespace(ai_answer_delivery="cursor"), save_settings=lambda: None
        )

    def _ai_control(self):
        return self.editor

    def _ai_host(self):
        return self._host

    def _ai_parent(self):
        return None

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _show_ai_window(self, frame) -> None:
        self.shown.append(frame)

    def _open_ai_pad(self, **_kwargs) -> None:
        pass

    def _open_ai_chat(self, **_kwargs) -> None:
        pass

    def _selection_unchanged(self, start: int, end: int, original: str) -> bool:
        return self.editor.GetValue()[start:end] == original

    def _replace_range(self, start: int, end: int, answer: str) -> None:
        self.editor.SetSelection(start, end)
        self.editor.WriteText(answer)

    _insert_below = None


def test_an_answer_does_not_land_in_the_tab_that_is_in_front_now(result_frame) -> None:
    asked_in = _Control("The report.", caret=4)
    in_front = _Control("A private letter.", caret=2)
    host = _TabbedHost(asked_in, in_front)
    origin = host._ai_origin()
    host.editor = in_front  # the person switched tabs while the answer was coming

    host._show_ai_result("ask", "ANSWER", "", 0, 0, "", "ask", origin=origin)

    assert in_front.text == "A private letter."
    assert asked_in.text == "The report."
    assert len(host.shown) == 1
    assert ELSEWHERE in result_frame.last["kwargs"]["note"]
    assert any(ELSEWHERE in said for said in host.said)


def test_a_closed_document_keeps_the_answer_in_the_window(result_frame) -> None:
    asked_in = _Control("The report.", caret=4)
    in_front = _Control("A private letter.", caret=2)
    host = _TabbedHost(asked_in, in_front)
    origin = host._ai_origin()
    asked_in.alive = False  # the tab was closed
    host.editor = in_front

    host._show_ai_result("ask", "ANSWER", "", 0, 0, "", "ask", origin=origin)

    assert in_front.text == "A private letter."
    assert CLOSED in result_frame.last["kwargs"]["note"]


def test_the_same_tab_still_receives_the_answer_at_its_cursor(result_frame) -> None:
    asked_in = _Control("The report.", caret=4)
    host = _TabbedHost(asked_in, _Control("A private letter."))
    origin = host._ai_origin()

    host._show_ai_result("ask", "ANSWER ", "", 0, 0, "", "ask", origin=origin)

    assert asked_in.text == "The ANSWER report."
    assert host.shown == []
    assert any("inserted at the cursor" in said for said in host.said)


def test_replace_is_not_offered_for_a_selection_in_another_tab(result_frame) -> None:
    """The offsets can hold the same words in two tabs (a template, a copy)."""
    asked_in = _Control("Dear Sir, thank you.")
    twin = _Control("Dear Sir, thank you.")
    host = _TabbedHost(asked_in, twin)
    host._host.settings.ai_answer_delivery = "window"
    origin = host._ai_origin()
    host.editor = twin

    host._show_ai_result("rewrite", "Dear Madam,", "", 0, 9, "Dear Sir,", "", origin=origin)

    assert result_frame.last["kwargs"]["on_replace"] is None
    assert "note" not in result_frame.last["kwargs"]  # the window was the choice anyway


def test_no_origin_keeps_the_old_behaviour_for_hosts_without_a_document() -> None:
    host = _TabbedHost(_Control("Text.", caret=0))
    assert host._origin_problem(None) == ""
    assert isinstance(host._ai_origin(), AnswerOrigin)
