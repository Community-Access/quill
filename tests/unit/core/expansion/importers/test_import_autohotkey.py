"""AutoHotkey hotstrings are read as text, never run."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.expansion.importers import SkipKind
from quill.core.expansion.importers.autohotkey import parse

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def report():  # type: ignore[no-untyped-def]
    data = (FIXTURES / "autohotkey_base.ahk").read_bytes()
    return parse(data, source_name="autohotkey_base.ahk")


def _entries(report):  # type: ignore[no-untyped-def]
    return {e.trigger: e for e in report.entries}


def _skips(report):  # type: ignore[no-untyped-def]
    return {s.trigger: s for s in report.skipped}


def test_plain_hotstring_and_comment(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert entries["btw"].expansion == "by the way"
    assert entries["btw"].case_sensitive is False
    assert entries["AHK"].expansion == "AutoHotkey"
    assert entries["AHK"].case_sensitive is True
    assert entries["btw"].source_ref == "line 6"


def test_send_keys_that_are_text(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert entries["sig"].expansion == "Kind regards,\nSam"
    assert entries["brace"].expansion == "{x}"
    assert entries["semi"].expansion == "a ; b"
    assert entries["paren"].expansion == "(${cursor})"
    assert entries["paren"].notes == ()


def test_raw_and_text_modes_are_literal(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert entries["raw"].expansion == "Hello! {Enter} stays"
    assert entries["txt"].expansion == "C++ is fine here"


def test_continuation_sections(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert entries["para"].expansion == "First line\n  Indented line"
    assert entries["lt"].expansion == "Trimmed one\nTrimmed two"


def test_options_that_change_timing_are_noted(report) -> None:  # type: ignore[no-untyped-def]
    entries = _entries(report)
    assert any("inside words" in n for n in entries["ing"].notes)
    omit = " ".join(entries["omit"].notes)
    assert "without an ending character" in omit
    assert "left out the ending character" in omit


def test_code_is_skipped_and_never_imported(report) -> None:  # type: ignore[no-untyped-def]
    skips = _skips(report)
    for trigger in ("mb", "code1", "code2"):
        assert skips[trigger].kind is SkipKind.RUNS_CODE
    assert not any("MsgBox" in e.expansion for e in report.entries)


def test_modifier_symbols_are_skipped(report) -> None:  # type: ignore[no-untyped-def]
    skips = _skips(report)
    assert "Ctrl, Alt, Shift" in skips["bang"].reason
    assert "B0" in skips["keep"].reason


def test_safe_keys_are_pressed_from_quick_insert(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entries(report)["keys"]
    assert entry.expansion == "Press ${key:Home} now"
    assert any("Quick Insert" in note for note in entry.notes)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("::st::a+{Tab}b", "a${key:Shift+Tab}b"),
        ("::top::^{Home}", "${key:Ctrl+Home}"),
        ("::dn::{Down 2}", "${key:Down}${key:Down}"),
        ("::pg::{PgDn}", "${key:Page Down}"),
    ],
)
def test_modifier_keys_map_when_inkwell_presses_them(line: str, expected: str) -> None:
    report = parse(line.encode(), source_name="x.ahk")
    assert report.entries[0].expansion == expected


@pytest.mark.parametrize("line", ["::f::{F5}", "::w::#{Tab}", "::a::!{Tab}", "::x::+a"])
def test_keys_inkwell_does_not_press_are_skipped(line: str) -> None:
    report = parse(line.encode(), source_name="x.ahk")
    assert report.entries == []
    assert report.skipped


def test_block_comments_and_hotkeys_are_ignored(report) -> None:  # type: ignore[no-untyped-def]
    triggers = set(_entries(report)) | set(_skips(report))
    assert "hidden" not in triggers
    assert "after" in _entries(report)


def test_hotstring_directive_sets_defaults(report) -> None:  # type: ignore[no-untyped-def]
    assert _entries(report)["Case"].case_sensitive is True
    assert _entries(report)["after"].case_sensitive is False


def test_program_scope_and_unknown_conditions(report) -> None:  # type: ignore[no-untyped-def]
    assert _entries(report)["mail"].apps == ("outlook",)
    assert _entries(report)["after"].apps == ()
    assert "window condition" in _skips(report)["np"].reason


def test_include_is_not_followed(report) -> None:  # type: ignore[no-untyped-def]
    assert any("includes other files" in w for w in report.warnings)


def test_legacy_encoding_is_read_with_a_warning() -> None:
    report = parse("::cafe::café\n".encode("cp1252"), source_name="old.ahk")
    assert report.entries[0].expansion == "café"
    assert report.warnings


def test_utf16_with_bom() -> None:
    data = "﻿::hi::hello\n".encode("utf-16-le")
    assert parse(data, source_name="u16.ahk").entries[0].expansion == "hello"
