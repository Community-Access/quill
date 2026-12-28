"""Clipman's named entries come across for Quick Insert; history does not."""

from __future__ import annotations

import gzip
from pathlib import Path

import pytest

from quill.core.expansion.importers import ImportRefusedError, SkipKind
from quill.core.expansion.importers.clipman import parse

FIXTURES = Path(__file__).parent / "fixtures"
JSON_BYTES = (FIXTURES / "clipman_export.json").read_bytes()


def _entries(report):  # type: ignore[no-untyped-def]
    return {e.trigger: e for e in report.entries}


@pytest.mark.parametrize(
    "data",
    [
        JSON_BYTES,
        b"CLIPDB1" + gzip.compress(JSON_BYTES),
        gzip.compress(JSON_BYTES),
    ],
    ids=["json", "clipdb", "bare-gzip"],
)
def test_every_container_reads_the_same(data: bytes) -> None:
    report = parse(data, source_name="export.clipdb")
    assert set(_entries(report)) == {
        "Home address",
        "Today sentence",
        "Long date",
        "Signed",
        "Not a template",
    }


def test_named_entries_are_quick_insert_only() -> None:
    entry = _entries(parse(JSON_BYTES, source_name="x.json"))["Home address"]
    assert entry.quick_insert_only is True
    assert entry.expansion == "12 High Street\nTownsville"
    assert entry.source_group == "Personal"
    assert "a1" in entry.source_ref


def test_template_variables_map_to_inkwell() -> None:
    entries = _entries(parse(JSON_BYTES, source_name="x.json"))
    assert entries["Today sentence"].expansion == "Today is ${month} ${day}, ${year}"
    assert entries["Long date"].expansion == "${date}"
    # Unknown names stay literal, as Clipman leaves them.
    assert entries["Signed"].expansion == "Signed ${username} {{not_a_variable}}"
    # A non-template's braces are text.
    assert entries["Not a template"].expansion == "{{year_full}} stays literal here"


def test_unmappable_template_is_skipped() -> None:
    report = parse(JSON_BYTES, source_name="x.json")
    (skip,) = report.skipped
    assert skip.trigger == "Slash date"
    assert skip.kind is SkipKind.UNSUPPORTED
    assert "month_num_padded" in skip.reason


def test_unnamed_history_is_counted_once() -> None:
    report = parse(JSON_BYTES, source_name="x.json")
    assert any(w.startswith("2 clipboard history entries") for w in report.warnings)


def test_encrypted_and_text_exports_are_refused_with_the_fix() -> None:
    with pytest.raises(ImportRefusedError, match="without a password"):
        parse(b"CLIPDB2" + b"\x00" * 64, source_name="locked.clipdb")
    with pytest.raises(ImportRefusedError, match="no entry names"):
        parse(b"one\n---\ntwo", source_name="clips.txt")


def test_decompression_bomb_is_refused() -> None:
    bomb = b"CLIPDB1" + gzip.compress(b" " * (40 * 1024 * 1024))
    with pytest.raises(ImportRefusedError, match="unpacks"):
        parse(bomb, source_name="bomb.clipdb")


def test_damaged_gzip_is_refused() -> None:
    with pytest.raises(ImportRefusedError):
        parse(b"CLIPDB1not gzip at all", source_name="bad.clipdb")
