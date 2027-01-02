"""Entries and their words, chords and the clash check, and the config's defaults."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.clipboard_history.config import (
    DEFAULT_MAX_ENTRIES,
    DEFAULT_RECENT_KEYS,
    SLOT_COUNT,
    ClipboardHistoryConfig,
    load_config,
    save_config,
)
from quill.core.clipboard_history.keys import (
    ANOTHER_PROGRAM,
    ClashKind,
    chord_to_win32,
    find_key_clashes,
    normalise_chord,
)
from quill.core.clipboard_history.model import (
    EntryKind,
    HistoryEntry,
    describe,
    preview_words,
    spoken_summary,
)


def _entry(text: str, **kw: object) -> HistoryEntry:
    return HistoryEntry("id1", kw.pop("kind", EntryKind.TEXT), text, 1, 1, **kw)  # type: ignore[arg-type]


# -- model --


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("https://www.example.com/a?b=1", "Link: example.com"),
        ("C:\\Users\\sam\\Downloads", "Path: C:\\Users\\sam\\Downloads"),
        ("\\\\server\\share", "Path: \\\\server\\share"),
        ("hello there", "Text, 1 line"),
        ("one\ntwo\nthree\nfour", "Text, 4 lines"),
        ("see https://example.com today", "Text, 1 line"),
    ],
)
def test_describe_says_what_kind_of_thing_an_entry_is(text: str, expected: str) -> None:
    assert describe(_entry(text)) == expected


def test_describe_files() -> None:
    one = _entry("C:\\a\\report.docx", kind=EntryKind.FILES, files=("C:\\a\\report.docx",))
    three = _entry("x", kind=EntryKind.FILES, files=("a", "b", "c"))
    assert describe(one) == "File: report.docx"
    assert describe(three) == "3 files"


def test_spoken_summary_names_first_then_kind_then_words() -> None:
    assert spoken_summary(_entry("Dear Sam, thanks for the lovely parcel that came today")) == (
        "Text, 1 line: Dear Sam, thanks for the lovely parcel that..."
    )
    assert spoken_summary(_entry("12 High Street", name="Address")) == "Address, Text, 1 line"
    assert spoken_summary(_entry("https://example.com")) == "Link: example.com"


def test_preview_words_marks_more() -> None:
    assert preview_words("a b c", 5) == "a b c"
    assert preview_words("a b c d", 2) == "a b..."


def test_an_entry_never_puts_its_text_in_its_repr() -> None:
    entry = _entry("my secret address")
    assert "secret" not in repr(entry)


def test_entry_mapping_round_trip_and_rejects_junk() -> None:
    entry = _entry("text", name="N", pinned=True, files=())
    again = HistoryEntry.from_mapping(entry.to_mapping())
    assert again is not None
    assert (again.text, again.name, again.pinned) == ("text", "N", True)
    assert HistoryEntry.from_mapping({"id": "x", "text": ""}) is None
    assert HistoryEntry.from_mapping({"id": "x", "text": "t", "kind": "image"}) is None
    assert HistoryEntry.from_mapping("nope") is None


# -- keys --


def test_normalise_chord_puts_modifiers_in_one_order() -> None:
    assert normalise_chord("shift+alt+1") == "Alt+Shift+1"
    assert normalise_chord("Ctrl + Shift + F5") == "Ctrl+Shift+F5"
    assert normalise_chord("F9") == "F9"


@pytest.mark.parametrize(
    "chord", ["", "A", "1", "Shift+A", "Alt+Alt+1", "Ctrl+", "Hyper+X", "Alt+F99"]
)
def test_unusable_chords_are_refused(chord: str) -> None:
    assert normalise_chord(chord) == ""
    assert chord_to_win32(chord) is None


def test_chord_to_win32() -> None:
    assert chord_to_win32("Alt+Shift+1") == (0x0001 | 0x0004, ord("1"))
    assert chord_to_win32("Ctrl+Alt+Shift+F12") == (0x0001 | 0x0002 | 0x0004, 0x7B)


def test_clash_check_finds_duplicates_reserved_and_other_programs() -> None:
    bindings = {"a": "Alt+Shift+1", "b": "shift+alt+1", "c": "Ctrl+Alt+K", "d": "Alt+Shift+2"}
    clashes = find_key_clashes(
        bindings,
        labels={"a": "Paste first"},
        reserved={"Ctrl+Alt+K": "Quick Insert"},
        taken_elsewhere=lambda chord: chord == "Alt+Shift+2",
    )
    kinds = {clash.command: clash.kind for clash in clashes}
    assert kinds == {
        "b": ClashKind.DUPLICATE,
        "c": ClashKind.RESERVED,
        "d": ClashKind.ANOTHER_PROGRAM,
    }
    sentences = {clash.command: clash.sentence for clash in clashes}
    assert sentences["b"] == "Alt+Shift+1 is already the key for Paste first."
    assert ANOTHER_PROGRAM in sentences["d"]


def test_clash_wording_is_generic_about_other_programs() -> None:
    assert ANOTHER_PROGRAM == "another program is already using that key"


def test_clash_check_does_not_probe_its_own_keys_or_trust_unknowns() -> None:
    probed: list[str] = []

    def probe(chord: str) -> bool | None:
        probed.append(chord)
        if chord == "Alt+Shift+3":
            raise RuntimeError("boom")
        return None

    clashes = find_key_clashes(
        {"a": "Alt+Shift+1", "b": "Alt+Shift+2", "c": "Alt+Shift+3", "d": ""},
        taken_elsewhere=probe,
        held_by_us=["alt+shift+1"],
    )
    assert clashes == []
    assert probed == ["Alt+Shift+2", "Alt+Shift+3"]


def test_clash_check_reports_an_unusable_key() -> None:
    (clash,) = find_key_clashes({"a": "Q"})
    assert clash.kind is ClashKind.UNUSABLE


# -- config --


def test_defaults_are_off_with_a_thousand_entries_and_the_familiar_keys() -> None:
    config = ClipboardHistoryConfig()
    assert config.enabled is False
    assert config.max_entries == DEFAULT_MAX_ENTRIES == 1000
    assert config.recent_keys == DEFAULT_RECENT_KEYS
    assert DEFAULT_RECENT_KEYS[0] == "Alt+Shift+1"
    # QUILL has Alt+Shift+9 and Alt+Shift+0, so the 9th and 10th start with no key.
    assert DEFAULT_RECENT_KEYS[7:] == ("Alt+Shift+8", "", "")
    assert SLOT_COUNT == 12
    assert len(config.slot_paste_keys) == len(config.slot_store_keys) == 12


def test_a_missing_or_damaged_config_is_the_defaults(tmp_path: Path) -> None:
    assert load_config(tmp_path) == ClipboardHistoryConfig()
    (tmp_path / "clipboard_history_settings.json").write_text("{nope", encoding="utf-8")
    assert load_config(tmp_path).enabled is False


def test_config_coercion_and_round_trip(tmp_path: Path) -> None:
    config = ClipboardHistoryConfig.from_mapping({
        "enabled": "yes",  # only a real true turns it on
        "max_entries": 5,
        "keep_days": 30,
        "exclude_programs": ["Notepad", "notepad.exe", "C:\\Tools\\Secret.exe", 3],
        "sensitive_patterns": ["card_number", "made_up"],
        "recent_keys": ["Ctrl+Alt+1"] * 10,
        "slot_paste_keys": ["x"],
        "clipman_choice": "never",
    })
    assert config.enabled is False
    assert config.max_entries == 10
    assert config.keep_days == 30
    assert config.exclude_programs == ("notepad.exe", "secret.exe")
    assert config.sensitive_patterns == ("card_number",)
    assert config.recent_keys == ("Ctrl+Alt+1",) * 10
    assert len(config.slot_paste_keys) == 12
    assert config.clipman_choice == ""
    on = config.with_changes(enabled=True)
    save_config(tmp_path, on)
    assert load_config(tmp_path) == on
