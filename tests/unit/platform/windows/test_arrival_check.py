"""Test Expansion Here: the runtime types, reads back and tidies up (IW-SR-1)."""

from __future__ import annotations

from quill.core.expansion.arrival_check import (
    COPY_UNCONFIRMED_KEY,
    TEST_SENTENCE,
    ArrivalVerdict,
    outcome_sentence,
    unconfirmed_sentence,
)
from quill.core.external_text import ExternalTextReason, TargetSnapshot, TargetState
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_runtime import InkwellTextRuntime
from tests.unit.platform.windows.test_typed_readback import Document, _target


def _runtime(doc: Document, *, typed_as: str | None = None, readable: bool = True, target=None):
    snapshot = target or _target()

    def send_text(text: str) -> InjectionResult:
        doc.text += typed_as if typed_as is not None else text
        return InjectionResult(2 * len(text), 2 * len(text))

    def send_backspaces(count: int) -> InjectionResult:
        doc.text = doc.text[: len(doc.text) - count] if count else doc.text
        return InjectionResult(2 * count, 2 * count)

    return InkwellTextRuntime(
        target_probe=lambda: snapshot,
        send_text=send_text,
        send_backspaces=send_backspaces,
        read_around=doc.read_around if readable else (lambda *_a: None),
    )


def test_a_field_that_takes_the_sentence_passes_and_is_left_as_it_was() -> None:
    doc = Document("Dear ")
    verdict, result = _runtime(doc).test_arrival(TEST_SENTENCE)
    assert verdict is ArrivalVerdict.PASSED
    assert doc.text == "Dear "  # the sentence was taken out again
    assert result.reason is ExternalTextReason.APPLIED


def test_a_field_that_garbles_fails_and_keeps_what_arrived() -> None:
    doc = Document("Dear ")
    verdict, result = _runtime(doc, typed_as="Inkwell tst Quik").test_arrival(TEST_SENTENCE)
    assert verdict is ArrivalVerdict.FAILED
    assert result.reason is ExternalTextReason.TYPED_UNCONFIRMED
    assert doc.text == "Dear Inkwell tst Quik"  # never erased: it may not be all ours


def test_a_field_that_cannot_be_read_says_it_cannot_tell() -> None:
    doc = Document("Dear ")
    verdict, _result = _runtime(doc, readable=False).test_arrival(TEST_SENTENCE)
    assert verdict is ArrivalVerdict.UNREADABLE
    assert doc.text == "Dear " + TEST_SENTENCE


def test_a_field_that_refuses_types_nothing() -> None:
    doc = Document("Dear ")
    refusing = TargetSnapshot(target_id="t", window_handle=11, state=TargetState.UNSUPPORTED)
    verdict, result = _runtime(doc, target=refusing).test_arrival(TEST_SENTENCE)
    assert verdict is ArrivalVerdict.NOT_TYPED
    assert result.reason is not ExternalTextReason.APPLIED
    assert doc.text == "Dear "


def test_a_moved_focus_types_nothing() -> None:
    doc = Document("Dear ")
    elsewhere = TargetSnapshot(target_id="other", window_handle=99, state=TargetState.SUPPORTED)
    verdict, result = _runtime(doc).test_arrival(TEST_SENTENCE, expected_target=elsewhere)
    assert verdict is ArrivalVerdict.NOT_TYPED
    assert result.reason is ExternalTextReason.STALE_TARGET
    assert doc.text == "Dear "


def test_each_outcome_has_its_sentence() -> None:
    assert outcome_sentence(ArrivalVerdict.PASSED).startswith("Test passed")
    failed = outcome_sentence(ArrivalVerdict.FAILED)
    assert failed.startswith("Test failed") and "Offer a copy to paste" in failed
    assert TEST_SENTENCE in outcome_sentence(ArrivalVerdict.UNREADABLE)
    assert outcome_sentence(ArrivalVerdict.NOT_TYPED, "that place is read-only") == (
        "Not tested, because that place is read-only."
    )


def test_the_unconfirmed_sentence_names_the_keys_that_really_copy() -> None:
    with_key = unconfirmed_sentence("Ctrl+Alt+Shift+I")
    assert "press Ctrl+Alt+Shift+I to open Quill Inkwell" in with_key
    assert with_key.endswith(f"then press {COPY_UNCONFIRMED_KEY}.")
    assert "F9" not in with_key
    assert "from the tray" in unconfirmed_sentence("")


def test_an_unconfirmed_paste_says_pasted() -> None:
    assert unconfirmed_sentence("", pasted=True).startswith(
        "The text may not have arrived as pasted; check it."
    )
