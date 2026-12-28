"""Word AutoCorrect through an adapter; a fake stands in for Word."""

from __future__ import annotations

from collections.abc import Iterable

import pytest

from quill.core.error_codes import CodedError
from quill.core.expansion.importers import (
    AutoCorrectItem,
    AutoCorrectUnavailableError,
    SkipKind,
    import_autocorrect,
)


class _FakeWord:
    def __init__(self, items: list[AutoCorrectItem]) -> None:
        self.items = items
        self.calls = 0

    def autocorrect_entries(self) -> Iterable[AutoCorrectItem]:
        self.calls += 1
        return iter(self.items)


class _NoWord:
    def autocorrect_entries(self) -> Iterable[AutoCorrectItem]:
        raise AutoCorrectUnavailableError("Microsoft Word is not installed.")


def test_plain_entries_come_across() -> None:
    word = _FakeWord([
        AutoCorrectItem("teh", "the"),
        AutoCorrectItem("adn", "and"),
        AutoCorrectItem("sig", "Kind regards\r\nSam"),
    ])
    report = import_autocorrect(word)
    assert word.calls == 1
    assert [(e.trigger, e.expansion) for e in report.entries] == [
        ("teh", "the"),
        ("adn", "and"),
        ("sig", "Kind regards\nSam"),
    ]
    assert report.format_name == "Word AutoCorrect"


def test_formatted_entries_are_skipped() -> None:
    report = import_autocorrect(_FakeWord([AutoCorrectItem("logo", "x", rich_text=True)]))
    assert report.entries == []
    assert report.skipped[0].kind is SkipKind.FORMATTED


def test_symbol_triggers_import_without_a_caveat() -> None:
    # A trigger with punctuation now fires everywhere, so there is nothing to warn about.
    report = import_autocorrect(_FakeWord([AutoCorrectItem("(c)", "©")]))
    assert report.entries[0].trigger == "(c)"
    assert report.entries[0].notes == ()


def test_word_missing_is_a_coded_refusal() -> None:
    with pytest.raises(AutoCorrectUnavailableError) as caught:
        import_autocorrect(_NoWord())
    assert isinstance(caught.value, CodedError)
    assert "Word must be installed" in caught.value.user_message()
