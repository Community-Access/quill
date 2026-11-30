"""A short Backspace send must not be treated as erased (#2618)."""

from __future__ import annotations

import pytest

from quill.ui.windows_dictation_external import ExternalDocument


def _document(*, accepts: bool, typed: list[str], erased: list[int]) -> ExternalDocument:
    def type_text(text: str, *_a: object) -> bool:
        typed.append(text)
        return True

    def backspace(count: int) -> bool:
        erased.append(count)
        return accepts

    return ExternalDocument(
        problem=lambda: "",
        where=lambda: ("notepad", 1, "edit"),
        type_text=type_text,
        backspace=backspace,
    )


def test_replace_does_not_type_over_a_half_erased_phrase() -> None:
    typed: list[str] = []
    erased: list[int] = []
    document = _document(accepts=False, typed=typed, erased=erased)
    document.insert("hello world")
    typed.clear()

    with pytest.raises(OSError, match="erasing"):
        document.replace(0, len("hello world"), "goodbye")

    assert erased == [len("hello world")]
    assert typed == []  # nothing was typed over the leftovers
    assert document.text_between(0, 100) == "hello world"  # and it still counts them


def test_a_complete_erase_still_replaces() -> None:
    typed: list[str] = []
    erased: list[int] = []
    document = _document(accepts=True, typed=typed, erased=erased)
    document.insert("hello")
    document.replace(0, 5, "bye")
    assert document.text_between(0, 100) == "bye"
