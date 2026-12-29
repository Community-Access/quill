"""What Inkwell notices when a word ends (IW-SR-5, IW-SR-6, IW-SPELL-2, IW-SPELL-3),
and that every one of those switches starts off."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion import word_watch as ww
from quill.core.expansion.matcher import match_buffer
from quill.core.expansion.ring_buffer import RingBuffer
from quill.core.expansion.settings import InkwellSettings, load_settings, save_settings


def _lib(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _e(trigger: str, text: str, **kw: object) -> Abbreviation:
    return Abbreviation(id=trigger + text, abbreviation=trigger, expansion=text, **kw)  # type: ignore[arg-type]


# -- near misses (IW-SR-6) ---------------------------------------------------- #


@pytest.mark.parametrize(
    ("typed", "trigger", "near"),
    [
        ("sgi", "sig", True),  # two swapped
        ("sog", "sig", True),  # one wrong
        ("sigg", "sig", True),  # one extra
        ("addr", "adr", True),  # one missing, either way round
        ("sig", "sig", False),  # the same word
        ("SIG", "sig", False),
        ("gis", "sig", False),  # two apart
        ("sgnature", "sig", False),
    ],
)
def test_one_edit_apart(typed: str, trigger: str, near: bool) -> None:
    assert ww.one_edit_apart(typed, trigger) is near


def test_sgi_is_a_near_miss_for_sig() -> None:
    sig = _e("sig", "Regards, Jeff")
    miss = ww.near_miss("sgi", _lib(sig, _e("addr", "1 Main St")))
    assert miss is not None and miss.trigger == "sig" and miss.entry is sig


def test_a_near_miss_needs_an_entry_that_could_have_fired_here() -> None:
    assert ww.near_miss("sgi", _lib(_e("sig", "R", enabled=False))) is None
    assert ww.near_miss("sgi", _lib(_e("sig", "R", apps=("outlook",))), process_name="x") is None
    assert ww.near_miss("sgi", _lib(_e("sig", "R", triggers="manual"))) is None
    assert ww.near_miss("sgi", _lib(_e("sig", "R", triggers="space")), trigger_char=".") is None


def test_short_words_and_real_triggers_are_never_near_misses() -> None:
    library = _lib(_e("sig", "R"), _e("sgi", "Other"), _e("ab", "About"))
    assert ww.near_miss("sgi", library) is None  # it is itself a trigger
    assert ww.near_miss("ac", library) is None  # two letters: too short to mean anything
    assert ww.near_miss("s1g", library) is None  # not a word


def test_the_most_used_entry_wins_a_near_miss_tie() -> None:
    rarely = _e("sig", "Rare", usage_count=1)
    often = _e("sog", "Often", usage_count=9)
    assert ww.near_miss("sag", _lib(rarely, often)).entry is often  # type: ignore[union-attr]


# -- AutoCorrect everywhere (IW-SPELL-2) -------------------------------------- #


def test_teh_becomes_the_and_teh_capital_becomes_the_capital() -> None:
    fix = ww.correction("I saw teh ", None)
    assert fix is not None
    assert (fix.typed, fix.text, fix.backspace_count, fix.trigger_char) == ("teh", "the", 3, " ")
    assert fix.kind == "correction"
    capital = ww.correction("Teh ", None)
    assert capital is not None and capital.text == "The"


def test_a_closing_bracket_after_the_typo_is_kept() -> None:
    fix = ww.correction("(teh) ", None)
    assert fix is not None
    assert fix.typed == "teh)" and fix.text == "the)" and fix.backspace_count == 4


@pytest.mark.parametrize(
    "typed",
    [
        "http://teh.example.com ",
        "www.example.com/teh ",
        "teh@example.com ",
        r"C:\teh ",
        "TEH ",  # capitals throughout: an acronym
        "steh ",  # not the typo
    ],
)
def test_links_addresses_paths_and_capitals_are_left_alone(typed: str) -> None:
    assert ww.correction(typed, None) is None


def test_a_word_taken_back_is_never_corrected_again() -> None:
    assert ww.correction("teh ", None, declined={"teh"}) is None


def test_a_full_buffer_with_no_space_is_not_a_word() -> None:
    assert ww.correction("x" * 60 + "teh ", None) is None


def test_your_own_stopped_correction_is_not_made() -> None:
    from quill.core.autocorrect import stop_correction

    library = _lib()
    stop_correction(library, "teh")
    assert ww.correction("teh ", library) is None


# -- the finished word (IW-SPELL-3) ------------------------------------------- #


@pytest.mark.parametrize(
    ("typed", "word"),
    [
        ("hello wrold ", "wrold"),
        ("(wrold), ", ""),  # said at the bracket, not again
        ("(wrold)", "wrold"),
        ("don't ", "don't"),
        ("http://x.com ", ""),
        ("abc123 ", ""),
        (" ", ""),
    ],
)
def test_finished_word(typed: str, word: str) -> None:
    assert ww.finished_word(typed) == word


def test_misspelled_skips_acronyms_and_single_letters(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import spellcheck

    monkeypatch.setattr(spellcheck, "is_known_word", lambda word, extra=None: word == "world")
    assert ww.misspelled("wrold") is True
    assert ww.misspelled("world") is False
    assert ww.misspelled("NASA") is False
    assert ww.misspelled("x") is False


# -- learn mode (IW-SR-5) ----------------------------------------------------- #


def _typed(text: str) -> RingBuffer:
    buffer = RingBuffer(pause_seconds=0)
    for char in text:
        buffer.push(char)
    return buffer


def test_learn_mode_says_what_a_trigger_would_type() -> None:
    match = match_buffer(_typed("sig "), _lib(_e("sig", "Regards,\nJeff")))
    assert match is not None
    assert ww.describe_for_learning(match) == "sig types Regards, Jeff. 2 lines."


def test_learn_mode_names_fields_and_the_description() -> None:
    entry = _e("addr", "${field:Name}, 1 Main St", description="Home address")
    match = match_buffer(_typed("addr "), _lib(entry))
    said = ww.describe_for_learning(match)  # type: ignore[arg-type]
    assert said.startswith("addr, Home address, types ")
    assert said.endswith("1 field: Name.")


def test_learn_mode_lists_the_choices_a_shared_trigger_has() -> None:
    work = _e("sig", "Regards", description="Work")
    home = _e("sig", "Cheers, Jeff\nmore")
    match = match_buffer(_typed("sig "), _lib(work, home))
    assert ww.describe_for_learning(match) == "sig: 2 choices: Work, Cheers, Jeff."  # type: ignore[arg-type]


# -- every switch starts off -------------------------------------------------- #


def test_every_new_switch_is_off_on_a_new_install(tmp_path: Path) -> None:
    fresh = load_settings(tmp_path)
    assert fresh.learn_mode is False
    assert fresh.near_miss_alert is False and fresh.near_miss_speak is False
    assert fresh.autocorrect_everywhere is False
    assert fresh.spelling_alert is False
    assert fresh.action_feedback == "both"


def test_the_new_switches_are_saved_and_read_back(tmp_path: Path) -> None:
    settings = InkwellSettings(
        learn_mode=True,
        near_miss_alert=True,
        near_miss_speak=True,
        autocorrect_everywhere=True,
        spelling_alert=True,
        action_feedback="silent",
    )
    save_settings(tmp_path, settings)
    loaded = load_settings(tmp_path)
    assert (loaded.learn_mode, loaded.near_miss_alert, loaded.near_miss_speak) == (True,) * 3
    assert loaded.autocorrect_everywhere and loaded.spelling_alert
    assert loaded.action_feedback == "silent"


def test_an_unknown_feedback_mode_falls_back_to_both(tmp_path: Path) -> None:
    import json

    (tmp_path / "inkwell.json").write_text(
        json.dumps({"schema_version": 1, "action_feedback": "loud"}), encoding="utf-8"
    )
    assert load_settings(tmp_path).action_feedback == "both"
