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
    entries = _entries(report)
    assert entries["ld"].expansion == "${date}"
    assert entries["iso"].expansion == "${date:yyyy-MM-dd}"
    assert entries["dt"].expansion == "${date:short}"
    assert entries["yd"].expansion == "${date-1 days:yyyy}"


def test_code_is_skipped(report) -> None:  # type: ignore[no-untyped-def]
    assert _skips(report)["ps"].kind is SkipKind.RUNS_CODE


def test_combos_keys_and_delays_map(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert entries["nest"].expansion == "${abbr:hi!}"
    assert entries["tabby"].expansion == "a${key:Tab}b"
    assert any("Quick Insert" in note for note in entries["tabby"].notes)


def test_delays_and_unsafe_keys() -> None:
    data = (
        b'{"combos": ['
        b'{"uuid": "1", "keyword": "w", "snippet": "a#{delay:200}b", "enabled": true},'
        b'{"uuid": "2", "keyword": "f", "snippet": "#{key:F4}", "enabled": true},'
        b'{"uuid": "3", "keyword": "s", "snippet": "#{shortcut:Ctrl+C}", "enabled": true}'
        b"]}"
    )
    report = parse(data, source_name="x.json")
    assert _entries(report)["w"].expansion == "a${wait:200}b"
    assert set(_skips(report)) == {"f", "s"}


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
