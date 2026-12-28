"""Choosing an importer, and the limits every import obeys."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.expansion.importers import (
    IMPORTERS,
    MAX_ENTRIES,
    MAX_FILE_BYTES,
    ImportedEntry,
    ImportRefusedError,
    ImportReport,
    detect,
    import_bytes,
    import_file,
    importer,
    menu_entries,
)
from quill.core.expansion.importers._text import (
    date_from_pattern,
    date_from_strftime,
    decode_text,
)
from quill.core.expansion.importers.registry import NEEDS_SAMPLE

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("espanso_base.yml", "espanso"),
        ("autohotkey_base.ahk", "autohotkey"),
        ("beeftext_backup.json", "beeftext"),
        ("raycast_snippets.json", "raycast"),
        ("clipman_export.json", "clipman"),
    ],
)
def test_detect_by_name_and_content(name: str, key: str) -> None:
    data = (FIXTURES / name).read_bytes()
    assert detect(name, data) is importer(key)
    # Content alone is enough when the name says nothing.
    assert detect("backup", data) is importer(key)


def test_import_file_runs_the_detected_importer() -> None:
    report = import_file(FIXTURES / "raycast_snippets.json")
    assert report.format_name == "Raycast"
    assert report.source_name == "raycast_snippets.json"


def test_unknown_file_is_refused() -> None:
    assert detect("notes.txt", b"just some notes") is None
    with pytest.raises(ImportRefusedError, match="does not recognise"):
        import_bytes("notes.txt", b"just some notes")


def test_menu_lists_every_program_with_plain_names() -> None:
    names = [info.menu_label() for info in menu_entries()]
    assert names[:5] == ["Espanso", "AutoHotkey", "Beeftext", "Raycast", "Clipman"]
    assert "Microsoft Word AutoCorrect" in names
    for program in ("PhraseExpress", "aText", "Typinator", "Breevy", "Alfred"):
        assert f"{program} (needs a sample file)" in names


def test_needs_sample_importers_refuse_with_the_reason() -> None:
    pending = [info for info in IMPORTERS if info.status == NEEDS_SAMPLE]
    assert len(pending) == 5
    for info in pending:
        assert not info.available
        assert "sample" in info.sample_note
        with pytest.raises(ImportRefusedError, match="sample"):
            import_bytes("x.dat", b"data", key=info.key)


def test_word_autocorrect_is_not_a_file_import() -> None:
    with pytest.raises(ImportRefusedError, match="not imported from a file"):
        import_bytes("x.acl", b"data", key="word_autocorrect")


def test_oversized_file_is_refused_before_reading(tmp_path: Path) -> None:
    big = tmp_path / "huge.yml"
    with open(big, "wb") as handle:
        handle.truncate(MAX_FILE_BYTES + 1)
    with pytest.raises(ImportRefusedError, match="larger than"):
        import_file(big)
    with pytest.raises(ImportRefusedError, match="larger than"):
        import_bytes("huge.yml", b" " * (MAX_FILE_BYTES + 1))


def test_missing_file_is_a_refusal(tmp_path: Path) -> None:
    with pytest.raises(ImportRefusedError, match="could not be opened"):
        import_file(tmp_path / "gone.yml")


def test_entry_count_is_capped() -> None:
    report = ImportReport(format_name="X", source_name="many")
    for number in range(MAX_ENTRIES):
        report.add(ImportedEntry(f"t{number}", "x", f"line {number}"))
    with pytest.raises(ImportRefusedError, match="more than"):
        report.add(ImportedEntry("one-more", "x", "last"))


def test_binary_and_damaged_text_are_refused() -> None:
    with pytest.raises(ImportRefusedError, match="not a text file"):
        decode_text(b"MZ\x00\x00\x90", "tool.exe")
    with pytest.raises(ImportRefusedError):
        decode_text(b"\xff\xfe\x00\xd8", "bad16.txt")


def test_bad_triggers_are_skipped_not_imported() -> None:
    report = ImportReport(format_name="X", source_name="y")
    report.add(ImportedEntry("two words", "x", "line 1"))
    report.add(ImportedEntry("", "x", "line 2"))
    report.add(ImportedEntry("ok", "", "line 3"))
    report.add(ImportedEntry("long", "x" * 100_001, "line 4"))
    assert report.entries == []
    assert [s.source_ref for s in report.skipped] == ["line 1", "line 2", "line 3", "line 4"]


@pytest.mark.parametrize(
    ("fmt", "expected"),
    [
        ("%B %d, %Y", "${date}"),
        ("%I:%M %p", "${time}"),
        ("%B %d, %Y %I:%M %p", "${datetime}"),
        ("%Y", "${year}"),
        ("%-d %B", "${day} ${month}"),
        ("100%% on %B %d, %Y", "100% on ${date}"),
    ],
)
def test_strftime_formats_inkwell_can_type(fmt: str, expected: str) -> None:
    assert date_from_strftime(fmt) == (expected, "")


@pytest.mark.parametrize(
    ("fmt", "expected"),
    [
        ("%m/%d", "${date:MM/dd}"),
        ("%d", "${date:dd}"),
        ("%H:%M", "${time:HH:mm}"),
        ("%A", "${date:dddd}"),
        ("%Y-%m-%d", "${date:yyyy-MM-dd}"),
    ],
)
def test_strftime_formats_become_date_patterns(fmt: str, expected: str) -> None:
    assert date_from_strftime(fmt) == (expected, "")


def test_a_strftime_offset_rides_on_the_date_token() -> None:
    assert date_from_strftime("%Y-%m-%d", "+7 days") == ("${date+7 days:yyyy-MM-dd}", "")


@pytest.mark.parametrize("fmt", ["%j", "%U", "%s"])
def test_strftime_formats_inkwell_cannot_type(fmt: str) -> None:
    text, problem = date_from_strftime(fmt)
    assert text == ""
    assert problem


def test_letter_patterns() -> None:
    assert date_from_pattern("MMMM dd, yyyy") == ("${date}", "")
    assert date_from_pattern("d 'of' MMMM") == ("${day} of ${month}", "")
    assert date_from_pattern("yyyy-MM-dd") == ("${date:yyyy-MM-dd}", "")
