"""Number Lines (Advanced) refuses ranges it cannot render (#4694 row 12).

A Roman start of 0, a pad width of a million, or a Roman sequence that runs
below one used to reach ``number_lines_advanced`` and raise out of the command
(or build an enormous string). Now the form opens again with what was typed,
and a sequence that leaves the Roman range mid-way changes nothing and says so.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.ui.main_frame_power_tools import PowerToolsActionsMixin

NL = chr(10)


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.selection = (0, 0)

    def GetValue(self) -> str:
        return self.text

    def GetSelection(self) -> tuple[int, int]:
        return self.selection

    def SetSelection(self, start: int, end: int) -> None:
        self.selection = (start, end)

    def WriteText(self, text: str) -> None:
        start, end = self.selection
        self.text = self.text[:start] + text + self.text[end:]


class _Host(PowerToolsActionsMixin):
    def __init__(self, text: str) -> None:
        self.editor = _Editor(text)
        self.document = type("Doc", (), {"set_text": lambda self, text: None})()
        self.status: list[str] = []
        self.frame = None
        self._wx = None

    def _document_is_read_only(self) -> bool:
        return False

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _confirm_whole_document_rewrite(self) -> bool:
        return True

    def _atomic_replace(self, start: int, end: int, updated: str) -> None:
        self.editor.SetSelection(start, end)
        self.editor.WriteText(updated)


def _form(**typed: str) -> dict[str, str]:
    values = {
        "start": "1",
        "increment": "1",
        "style": "digits",
        "pad_width": "0",
        "suffix": ". ",
        "align": "left",
    }
    values.update(typed)
    return values


def _answer(monkeypatch: pytest.MonkeyPatch, *answers: dict[str, str] | None) -> list[Any]:
    shown: list[Any] = []
    replies = iter(answers)

    def fake_form(_parent: object, _wx: object, **kwargs: Any) -> dict[str, str] | None:
        shown.append(kwargs)
        return next(replies)

    monkeypatch.setattr("quill.ui.web_form.show_web_form", fake_form)
    return shown


def test_a_roman_start_of_zero_reopens_the_form_with_the_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    host = _Host("a" + NL + "b")
    shown = _answer(
        monkeypatch,
        _form(start="0", style="roman", suffix=") "),
        _form(start="2", style="roman", suffix=") "),
    )
    host.number_lines_advanced()
    assert len(shown) == 2
    second = {field["name"]: field["value"] for field in shown[1]["fields"]}
    assert second["start"] == "0" and second["style"] == "roman" and second["suffix"] == ") "
    assert "Roman numerals start from 1" in shown[1]["intro"]
    assert host.editor.text == "II ) a" + NL + "III) b"  # left-justified column


def test_an_enormous_pad_width_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    host = _Host("a")
    _answer(monkeypatch, _form(pad_width="100000000"), None)
    host.number_lines_advanced()
    assert host.editor.text == "a"
    assert host.status[0].startswith("Pad width must be from 0 to")


def test_a_roman_sequence_that_runs_below_one_changes_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    host = _Host("a" + NL + "b" + NL + "c")
    _answer(monkeypatch, _form(start="2", increment="-1", style="roman"))
    host.number_lines_advanced()  # used to raise ValueError out of the command
    assert host.editor.text == "a" + NL + "b" + NL + "c"
    assert "Roman numbering would reach 0" in host.status[-1]
