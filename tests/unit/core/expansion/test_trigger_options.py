"""Per-entry trigger options and program rules (IW-TPL-17, IW-TPL-18, IW-TPL-19,
IW-ORG-2, IW-ORG-3): what the matcher does with them, and that they survive the
library file."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.abbreviations import (
    Abbreviation,
    AbbreviationLibrary,
    load_abbreviation_library,
    save_abbreviation_library,
)
from quill.core.expansion.matcher import match_abbreviation, match_buffer
from quill.core.expansion.ring_buffer import RingBuffer
from quill.core.expansion.targets import delivery_for


def _lib(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _e(trigger: str, text: str = "", **kw: object) -> Abbreviation:
    return Abbreviation(
        id=f"{trigger}-{text}", abbreviation=trigger, expansion=text or trigger.upper(), **kw
    )  # type: ignore[arg-type]


def _typed(text: str) -> RingBuffer:
    buffer = RingBuffer(pause_seconds=0)
    for char in text:
        buffer.push(char)
    return buffer


# -- IW-TPL-17: one trigger, several entries ---------------------------------- #


def test_a_trigger_two_entries_share_offers_both_the_matched_one_first() -> None:
    work = _e("sig", "Regards, Jeff Bishop", description="Work")
    home = _e("sig", "Cheers, Jeff", description="Home")
    other = _e("sign", "Signed")
    match = match_buffer(_typed("sig "), _lib(work, home, other))
    assert match is not None
    assert match.choices == (work, home)
    assert match.abbreviation is work


def test_a_trigger_one_entry_owns_offers_no_choice() -> None:
    match = match_buffer(_typed("sig "), _lib(_e("sig", "Regards"), _e("sign", "Signed")))
    assert match is not None and match.choices == ()


def test_an_entry_that_cannot_fire_here_is_not_a_choice() -> None:
    mail = _e("sig", "Regards", apps=("outlook",))
    anywhere = _e("sig", "Cheers")
    off = _e("sig", "Old", enabled=False)
    match = match_buffer(_typed("sig "), _lib(mail, anywhere, off), process_name="notepad.exe")
    assert match is not None and match.abbreviation is anywhere and match.choices == ()


# -- IW-TPL-18: whole word or anywhere in a word ------------------------------ #


def test_an_anywhere_entry_expands_at_the_end_of_a_longer_word() -> None:
    match = match_buffer(_typed("walkign "), _lib(_e("ign", "ing", anywhere=True)))
    assert match is not None
    assert match.text == "ing" and match.backspace_count == 3


def test_a_whole_word_entry_does_not_expand_inside_a_longer_word() -> None:
    assert match_buffer(_typed("walkign "), _lib(_e("ign", "ing"))) is None
    assert match_buffer(_typed("ign "), _lib(_e("ign", "ing"))) is not None


def test_the_editor_honours_anywhere_too() -> None:
    from quill.core.abbreviations import try_expand

    text = "walkign "
    assert try_expand(text, len(text), _lib(_e("ign", "ing", anywhere=True))) is not None
    assert try_expand(text, len(text), _lib(_e("ign", "ing"))) is None


# -- IW-TPL-19: immediate expansion ------------------------------------------- #


def test_an_immediate_entry_expands_on_its_last_letter_with_no_ending_key() -> None:
    library = _lib(_e(";sig", "Regards", immediate=True))
    match = match_abbreviation(";sig", library, immediate=True)
    assert match is not None
    assert match.text == "Regards"
    # The last letter was swallowed by the hook, so only the three before it are erased.
    assert match.backspace_count == 3 and match.trigger_char == ""


def test_immediate_is_off_by_default() -> None:
    assert Abbreviation(id="x", abbreviation="sig", expansion="R").immediate is False
    assert match_abbreviation("sig", _lib(_e("sig", "R")), immediate=True) is None


def test_an_immediate_entry_set_to_quick_insert_only_never_fires() -> None:
    library = _lib(_e(";sig", "Regards", immediate=True, triggers="manual"))
    assert match_abbreviation(";sig", library, immediate=True) is None


# -- IW-ORG-2: never in these programs ---------------------------------------- #


def test_a_never_in_entry_expands_everywhere_but_there() -> None:
    entry = _e("sig", "Regards", deny_apps=("windowsterminal",))
    assert entry.matches_app("notepad.exe") is True
    assert entry.matches_app("WindowsTerminal.exe") is False
    assert entry.matches_app("") is False  # unknown is refused, the safe direction
    library = _lib(entry)
    assert match_buffer(_typed("sig "), library, process_name="windowsterminal.exe") is None
    assert match_buffer(_typed("sig "), library, process_name="notepad.exe") is not None


def test_an_only_in_entry_still_expands_only_there() -> None:
    entry = _e("sig", "Regards", apps=("outlook",))
    assert entry.matches_app("OUTLOOK.EXE") and not entry.matches_app("notepad.exe")


# -- IW-ORG-3: typing or pasting per entry, per group, per program ---------- #


@pytest.mark.parametrize(
    ("entry", "group", "listed", "default", "expected"),
    [
        ("inherit", "paste", set(), "type", "paste"),  # group beats a program set to type
        ("type", "paste", set(), "type", "type"),  # entry beats its group
        ("inherit", "inherit", {"word.exe"}, "type", "paste"),  # program list
        ("inherit", "type", {"word.exe"}, "type", "type"),  # group beats the program list
        ("inherit", "inherit", set(), "paste", "paste"),  # the preference, last
        ("paste", "inherit", set(), "type", "paste"),
    ],
)
def test_delivery_precedence_is_entry_then_group_then_program(
    entry: str, group: str, listed: set[str], default: str, expected: str
) -> None:
    assert (
        delivery_for(
            "word.exe",
            entry_mode=entry,
            group_mode=group,
            default_mode=default,
            paste_processes=listed,
        )
        == expected
    )


def test_a_group_delivery_is_set_read_and_cleared_by_name() -> None:
    library = _lib(_e("w", category="Work"))
    assert library.delivery_of("Work") == "inherit"
    library.set_delivery("Work", "paste")
    assert library.delivery_of("work") == "paste"
    library.set_delivery("WORK", "inherit")
    assert library.group_delivery == {}
    library.set_delivery("", "paste")
    assert library.group_delivery == {}


# -- the file ----------------------------------------------------------------- #


def test_every_new_setting_survives_the_library_file(tmp_path: Path) -> None:
    library = _lib(
        _e("ign", "ing", anywhere=True),
        _e(";sig", "Regards", immediate=True, deny_apps=("cmd",), delivery="paste"),
        _e("plain", "Plain", category="Work"),
    )
    library.set_delivery("Work", "paste")
    save_abbreviation_library(library, tmp_path)
    loaded = load_abbreviation_library(tmp_path)
    first, second, third = loaded.abbreviations
    assert first.anywhere is True and first.immediate is False
    assert second.immediate is True and second.deny_apps == ("cmd",)
    assert second.delivery == "paste"
    assert third.delivery == "inherit" and third.deny_apps == ()
    assert loaded.delivery_of("Work") == "paste"


def test_an_entry_nobody_changed_writes_none_of_the_new_keys(tmp_path: Path) -> None:
    import json

    save_abbreviation_library(_lib(_e("plain", "Plain")), tmp_path)
    data = json.loads((tmp_path / "abbreviations.json").read_text(encoding="utf-8"))
    row = data["abbreviations"][0]
    assert not {"anywhere", "immediate", "deny_apps", "delivery"} & set(row)
    assert "group_delivery" not in data


def test_a_hand_edited_file_with_nonsense_degrades_to_the_defaults(tmp_path: Path) -> None:
    import json

    (tmp_path / "abbreviations.json").write_text(
        json.dumps({
            "version": 2,
            "abbreviations": [
                {"id": "1", "abbreviation": "a", "expansion": "A", "delivery": "teleport"}
            ],
            "group_delivery": {"Work": "fax", "": "paste", "Home": "type"},
        }),
        encoding="utf-8",
    )
    loaded = load_abbreviation_library(tmp_path)
    assert loaded.abbreviations[0].delivery == "inherit"
    assert loaded.group_delivery == {"Home": "type"}
