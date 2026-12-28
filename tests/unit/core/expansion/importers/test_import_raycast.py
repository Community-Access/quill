"""Raycast snippets and their placeholders."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.expansion.fields import parse_fields
from quill.core.expansion.importers import ImportRefusedError
from quill.core.expansion.importers.raycast import parse

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def report():  # type: ignore[no-untyped-def]
    data = (FIXTURES / "raycast_snippets.json").read_bytes()
    return parse(data, source_name="raycast_snippets.json")


def _entries(report):  # type: ignore[no-untyped-def]
    return {e.trigger: e for e in report.entries}


def _skips(report):  # type: ignore[no-untyped-def]
    return {s.trigger: s for s in report.skipped}


def test_keyword_name_and_text(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["@@"]
    assert entry.expansion == "you@example.com"
    assert entry.description == "Personal Email"
    assert entry.quick_insert_only is False


def test_arguments_become_fields_and_choices(report) -> None:  # type: ignore[no-untyped-def]
    assert _entries(report)["hey"].expansion == "Hi ${field:who=there},${cursor} thanks!"
    tone = _entries(report)["tone"].expansion
    assert tone == "${choice:tone|happy|sad} and ${field:tone}"
    # Asked once: the same argument name is one question.
    assert len(parse_fields(tone)) == 1
    two = _entries(report)["two"].expansion
    assert [s.label for s in parse_fields(two)] == ["Argument 1", "Argument 2"]


def test_clipboard_and_formatted_date(report) -> None:  # type: ignore[no-untyped-def]
    assert _entries(report)["clip"].expansion == "Copied: ${clipboard}"
    assert _entries(report)["yr"].expansion == "${year}"


def test_dates_map_with_patterns_offsets_and_the_region(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert entries["iso"].expansion == "${date:yyyy-MM-dd}"
    assert entries["dt"].expansion == "${date:short}"
    assert entries["ny"].expansion == "${date+1 years:yyyy}"


def test_weekday_and_another_snippet_map() -> None:
    data = (
        b'[{"name": "Sig", "text": "Regards", "keyword": ";sig"},'
        b' {"name": "Letter", "text": "On {day}: {snippet name=\\"Sig\\"}", "keyword": "let"},'
        b' {"name": "Ghost", "text": "{snippet name=\\"Nobody\\"}", "keyword": "gh"}]'
    )
    report = parse(data, source_name="x.json")
    assert _entries(report)["let"].expansion == "On ${date:dddd}: ${abbr:;sig}"
    assert "Nobody" in _skips(report)["gh"].reason


def test_unmappable_placeholders_are_skipped(report) -> None:  # type: ignore[no-untyped-def]
    skips = _skips(report)
    assert "uppercase" in skips["shout"].reason
    assert "web page" in skips["tab"].reason
    assert "selected text" in skips["quote"].reason


def test_snippet_without_keyword_is_quick_insert_only(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["No keyword"]
    assert entry.quick_insert_only is True
    # Braces that are not placeholders stay as written.
    assert entry.expansion == "Just text with {braces}"


def test_not_raycast_is_refused() -> None:
    with pytest.raises(ImportRefusedError):
        parse(b'{"a": 1}', source_name="x.json")
