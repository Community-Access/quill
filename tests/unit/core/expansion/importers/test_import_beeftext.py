"""Beeftext combos become Inkwell entries; PowerShell never comes across."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.expansion.importers import ImportRefusedError, SkipKind
from quill.core.expansion.importers.beeftext import parse

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def report():  # type: ignore[no-untyped-def]
    data = (FIXTURES / "beeftext_backup.json").read_bytes()
    return parse(data, source_name="beeftext_backup.json")


def _entries(report):  # type: ignore[no-untyped-def]
    return {e.trigger: e for e in report.entries}


def _skips(report):  # type: ignore[no-untyped-def]
    return {s.trigger: s for s in report.skipped}


def test_input_cursor_and_group(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["hi!"]
    # Only the first #{cursor} counts, as in Beeftext.
    assert entry.expansion == "Hello ${field:Name},${cursor} welcome."
    assert entry.source_group == "Work"
    assert entry.description == "Greeting"


def test_clipboard_case_and_loose_matching(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["pc"]
    assert entry.expansion == "Clipboard: ${clipboard}"
    assert entry.case_sensitive is True
    assert entry.description == "Paste - Paste with a label"
    assert any("inside words" in n for n in entry.notes)


def test_formatted_dates(report) -> None:  # type: ignore[no-untyped-def]
    assert _entries(report)["ld"].expansion == "${date}"
    assert "MM" in _skips(report)["iso"].reason
    assert "region format" in _skips(report)["dt"].reason
    assert "before or after today" in _skips(report)["yd"].reason


def test_code_nesting_and_keys_are_skipped(report) -> None:  # type: ignore[no-untyped-def]
    skips = _skips(report)
    assert skips["ps"].kind is SkipKind.RUNS_CODE
    assert "inside another" in skips["nest"].reason
    assert "pressing keys" in skips["tabby"].reason


def test_username_and_disabled_group(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["me"]
    assert entry.expansion == "${username}"
    assert entry.enabled is False


def test_older_file_format_keys(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["old"]
    assert entry.expansion == "Old format text"
    assert entry.enabled is False


def test_unknown_variable_stays_literal(report) -> None:  # type: ignore[no-untyped-def]
    assert _entries(report)["lit"].expansion == "#{notAVariable} stays"


def test_expands_immediately_warning(report) -> None:  # type: ignore[no-untyped-def]
    assert any("as soon as" in w for w in report.warnings)


def test_not_beeftext_is_refused() -> None:
    with pytest.raises(ImportRefusedError):
        parse(b'{"something": []}', source_name="x.json")
    with pytest.raises(ImportRefusedError):
        parse(b"{not json", source_name="x.json")
