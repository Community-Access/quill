"""Typed text is reported applied only once it is seen to have arrived (#5122)."""

from __future__ import annotations

import ctypes
import inspect

from quill.core.expansion.destination import held_offer, refusal_sentence
from quill.core.external_text import (
    ExternalTextReason,
    OperationStatus,
    TargetSnapshot,
    TargetState,
    TextCapability,
)
from quill.platform.windows import external_target
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_runtime import InkwellTextRuntime
from quill.platform.windows.text_transaction import TextTransaction
from tests.unit.platform.windows.test_text_transaction import FakeClipboard


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class Document:
    """A target editor: what arrives, and what reads back before the caret."""

    def __init__(self, text: str = "Dear ") -> None:
        self.text = text
        self.reads = 0

    def read_around(self, _target: TargetSnapshot, before: int, after: int) -> tuple[str, str]:
        self.reads += 1
        return self.text[-before:] if before else "", ""


def _target(control_class: str = "Edit") -> TargetSnapshot:
    return TargetSnapshot(
        target_id="target",
        window_handle=11,
        process_id=22,
        control_id="hwnd:45",
        control_class=control_class,
        state=TargetState.SUPPORTED,
        privilege_match=True,
        capabilities=frozenset({TextCapability.INSERT_TEXT, TextCapability.REPLACE_SELECTION}),
    )


def _transaction(doc: Document, *, typed_as=None, target=None, **kwargs) -> TextTransaction:
    clock = Clock()
    snapshot = target or _target()

    def send_text(text: str) -> InjectionResult:
        doc.text += typed_as if typed_as is not None else text
        return InjectionResult(2 * len(text), 2 * len(text))

    def send_backspaces(count: int) -> InjectionResult:
        doc.text = doc.text[: len(doc.text) - count] if count else doc.text
        return InjectionResult(2 * count, 2 * count)

    return TextTransaction(
        lambda: snapshot,
        send_text=send_text,
        send_backspaces=send_backspaces,
        clock=clock,
        sleep=clock.sleep,
        read_around=doc.read_around,
        **kwargs,
    )


def test_garbled_typing_is_needs_review_never_applied() -> None:
    doc = Document()
    result = _transaction(doc, typed_as="café ✓ na✓ve ✓").insert_text("café — naïve ✓")

    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.TYPED_UNCONFIRMED
    assert result.message == "The text may not have arrived as typed, so check it."


def test_typing_that_reads_back_exactly_is_applied() -> None:
    doc = Document()
    result = _transaction(doc).insert_text("café — naïve ✓")

    assert result.status is OperationStatus.APPLIED
    assert doc.text == "Dear café — naïve ✓"


def test_line_breaks_read_back_as_carriage_returns_still_match() -> None:
    doc = Document()
    transaction = _transaction(doc, typed_as="one\rtwo")
    assert transaction.insert_text("one\ntwo").status is OperationStatus.APPLIED


def test_garbled_abbreviation_expansion_is_needs_review() -> None:
    doc = Document("Note btw")
    result = _transaction(doc, typed_as="bye way").replace_typed_text(
        "by the way", backspace_count=3
    )

    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.TYPED_UNCONFIRMED


def test_a_target_that_cannot_be_read_keeps_the_old_answer() -> None:
    doc = Document()
    transaction = _transaction(doc, typed_as="garbled")
    transaction._read_around = lambda *_args: None

    assert transaction.insert_text("text").status is OperationStatus.APPLIED


def test_notepad_editor_is_given_the_clipboard_and_the_paste_is_confirmed() -> None:
    doc = Document()
    clipboard = FakeClipboard()
    typed: list[str] = []
    pasted: list[bool] = []

    def send_paste() -> InjectionResult:
        pasted.append(True)
        doc.text += "café — naïve ✓"
        return InjectionResult(4, 4)

    transaction = _transaction(
        doc,
        target=_target("RichEditD2DPT"),
        clipboard=clipboard,
        send_paste=send_paste,
    )
    transaction._send_text = lambda text: typed.append(text) or InjectionResult(2, 2)

    result = transaction.insert_text("café — naïve ✓")

    assert pasted and not typed
    assert result.status is OperationStatus.APPLIED
    assert result.fallback == "clipboard"
    assert doc.text == "Dear café — naïve ✓"
    assert clipboard.items[0].data == b"before\x00\x00"  # the person's clipboard is back


def test_needs_review_never_offers_insert_again() -> None:
    doc = Document()
    result = _transaction(doc, typed_as="x").insert_text("text")

    offer = held_offer(result)
    assert offer is not None and offer.can_insert is False
    assert refusal_sentence(result, action="expanded") == (
        "Possibly not expanded as typed; check the text."
    )


def test_inkwell_runtime_reads_back_by_default() -> None:
    from quill.platform.windows.selection_capture import read_text_around_caret

    default = inspect.signature(InkwellTextRuntime).parameters["read_around"].default
    assert default is read_text_around_caret


def test_a_null_com_pattern_is_not_a_supported_pattern() -> None:
    class Element:
        def GetCurrentPattern(self, _pattern_id: int) -> object:
            return ctypes.POINTER(ctypes.c_int)()  # what comtypes gives for "none"

    assert external_target._supports_pattern(Element(), 10002) == (False, None)


def test_value_pattern_is_queried_before_reading_read_only() -> None:
    class ValuePattern:
        CurrentIsReadOnly = True

    class Unknown:
        def __init__(self) -> None:
            self.asked: object = None

        def QueryInterface(self, interface: object) -> ValuePattern:
            self.asked = interface
            return ValuePattern()

    interface = object()
    unknown = Unknown()
    assert external_target._as_interface(unknown, interface).CurrentIsReadOnly is True
    assert unknown.asked is interface


def test_word_and_notepad_editors_can_still_replace_a_selection() -> None:
    """With NULL patterns no longer counted, Word's ``_WwG`` and Notepad's
    ``RichEditD2DPT`` (TextPattern, no ValuePattern) keep Replace Selection
    through their native class."""
    for class_name, control_type in (("_WwG", 50030), ("RichEditD2DPT", 50030)):
        element = external_target.UIAElementSnapshot(
            class_name=class_name,
            control_type=control_type,
            is_keyboard_focusable=True,
            has_text_pattern=True,
        )
        capabilities, _evidence, _patterns = external_target._capability_facts(element, class_name)
        assert TextCapability.REPLACE_SELECTION in capabilities, class_name


def test_a_reader_that_stops_answering_after_typing_is_needs_review() -> None:
    """Word, busy, dropped every key and then stopped answering UIA: the
    reader worked before typing, so its silence afterwards is not success."""
    doc = Document()
    answers = iter([True])

    def read_around(target: TargetSnapshot, before: int, after: int) -> tuple[str, str] | None:
        return doc.read_around(target, before, after) if next(answers, False) else None

    transaction = _transaction(doc, typed_as="")
    transaction._read_around = read_around

    result = transaction.insert_text("by the way")

    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.TYPED_UNCONFIRMED
