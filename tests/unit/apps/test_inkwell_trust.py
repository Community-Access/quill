"""Quill Inkwell's trust commands: Test Expansion Here, Copy Unconfirmed Text and
the Running key (IW-SR-1, IW-TXT-3).

The mixins against a faked platform, so nothing is typed for real: a document
that takes (or garbles) what is typed and reads back what is before its caret.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.expansion.matcher import GlobalMatch
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_runtime import InkwellTextRuntime
from quill.ui.inkwell_destination import InkwellDestinationMixin
from quill.ui.inkwell_expansion import InkwellExpansionMixin
from tests.unit.apps.test_inkwell_destination import _START
from tests.unit.platform.windows.test_typed_readback import Document


class _Host(InkwellExpansionMixin, InkwellDestinationMixin):
    def __init__(self, *, typed_as: str | None = None, place: Any = _START) -> None:
        self.place = place
        self.doc = Document("Dear ")
        self.typed_as = typed_as
        self.mode = "type"
        self.said: list[str] = []
        self.clipboard: list[str] = []
        self.kept: list[tuple[str, bool]] = []
        self.front = False
        self.iconized = False
        self._hook = None
        self.frame = self

    # the frame, faked
    def IsActive(self) -> bool:  # noqa: N802 - wx's name
        return self.front

    def Iconize(self, _on: bool) -> None:  # noqa: N802 - wx's name
        self.iconized = True
        self.front = False

    # the platform, faked
    def _destination_now(self) -> Any:
        return None if self.front else self.place

    def _text_runtime(self) -> Any:
        doc = self.doc

        def send_text(text: str) -> InjectionResult:
            doc.text += self.typed_as if self.typed_as is not None else text
            return InjectionResult(1, 1)

        def send_backspaces(count: int) -> InjectionResult:
            doc.text = doc.text[: len(doc.text) - count] if count else doc.text
            return InjectionResult(1, 1)

        return InkwellTextRuntime(
            target_probe=lambda: self.place,
            send_text=send_text,
            send_backspaces=send_backspaces,
            move_caret=lambda _steps: InjectionResult(1, 1),
            read_around=doc.read_around,
        )

    def _after_focus_settles(self, action: Any) -> None:
        action()

    def _injection_mode_now(self, match: Any = None) -> str:
        return self.mode

    def _match_html(self, _match: Any) -> str:
        return ""

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append(message)

    def _copy_to_clipboard(self, text: str) -> bool:
        self.clipboard.append(text)
        return True


@pytest.fixture(autouse=True)
def _no_activity(monkeypatch):
    from quill.ui import outcome_report

    monkeypatch.setattr(outcome_report, "keep_outcome", lambda *a, **k: None)


def test_test_expansion_here_passes_and_leaves_the_field_as_it_was() -> None:
    host = _Host()
    host.test_expansion_here()
    assert host.said[-1].startswith("Test passed")
    assert host.doc.text == "Dear "


def test_test_expansion_here_fails_in_a_field_that_garbles() -> None:
    host = _Host(typed_as="Inkwel tst")
    host.test_expansion_here()
    assert host.said[-1].startswith("Test failed")
    assert host.doc.text == "Dear Inkwel tst"


def test_from_inkwells_own_window_it_steps_aside_first() -> None:
    host = _Host()
    host.front = True
    host.test_expansion_here()
    assert host.iconized
    assert host.said[-1].startswith("Test passed")


def test_with_nowhere_to_type_it_says_so() -> None:
    host = _Host(place=None)
    host.test_expansion_here()
    assert host.said == [
        "Nothing to test: put the cursor in a text field in another program, then "
        "press the Test Expansion key."
    ]
    assert host.doc.text == "Dear "


def test_in_offer_a_copy_mode_nothing_is_typed() -> None:
    host = _Host()
    host.mode = "paste"
    host.test_expansion_here()
    assert "Offer a copy to paste instead of typing is on" in host.said[-1]
    assert host.doc.text == "Dear "


def _match(text: str) -> GlobalMatch:
    return GlobalMatch(
        abbreviation=None,
        text=text,
        backspace_count=3,
        cursor_offset=len(text),
        has_cursor=False,
        trigger_char=" ",
        trailing_space=False,
        target_window=0,
    )


def test_an_unconfirmed_expansion_names_the_real_keys_and_keeps_the_text(wx_call_after) -> None:
    wx_call_after()  # callbacks run inline
    host = _Host(typed_as="bye way")
    host._show_hide_key = "Ctrl+Alt+Shift+I"
    assert not host._has_unconfirmed_text()
    host._inject(_match("by the way"))
    assert host.said[-1] == (
        "The text may not have arrived as typed; check it. To copy it, press "
        "Ctrl+Alt+Shift+I to open Quill Inkwell, then press Ctrl+Shift+C."
    )
    assert host._has_unconfirmed_text()
    host.copy_unconfirmed_text()
    assert host.clipboard == ["by the way "]
    assert host.said[-1].startswith("Copied the text that may not have arrived")
    host.copy_unconfirmed_text()
    assert host.said[-1].startswith("No text is waiting")
