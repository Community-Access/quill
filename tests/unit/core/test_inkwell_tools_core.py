"""The wx-free rules behind Quill Inkwell's tools (IW-SPELL, IW-SEL, IW-WRITE, IW-CMD)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

# -- what the tools keep ------------------------------------------------------ #


def test_tool_settings_round_trip_and_default_to_nothing(tmp_path: Path) -> None:
    from quill.core.inkwell_tools.settings import (
        InkwellToolSettings,
        SavedPrompt,
        load_tool_settings,
        save_tool_settings,
    )

    fresh = load_tool_settings(tmp_path)
    assert fresh.prefix_key == "" and fresh.saved_prompts == [] and fresh.table_separator == "tab"
    settings = InkwellToolSettings(
        prefix_key="F12",
        prefix_letters={"list": "K"},
        alt_codes={"999": "→"},
        saved_prompts=[SavedPrompt("Tidy", "Tidy this up.")],
        program_notes={"outlook.exe": "Ctrl+Shift+M is a new message."},
        table_separator="comma",
    )
    save_tool_settings(tmp_path, settings)
    back = load_tool_settings(tmp_path)
    assert back.prefix_key == "F12"
    assert back.prefix_letters == {"list": "K"}
    assert back.alt_codes == {"999": "→"}
    assert back.saved_prompts == [SavedPrompt("Tidy", "Tidy this up.")]
    assert back.program_notes == {"outlook.exe": "Ctrl+Shift+M is a new message."}
    assert back.table_separator == "comma"


def test_a_file_from_a_newer_build_is_read_and_never_written_over(tmp_path: Path) -> None:
    from quill.core.inkwell_tools.settings import load_tool_settings, save_tool_settings

    path = tmp_path / "inkwell_tools.json"
    path.write_text(json.dumps({"schema_version": 99, "prefix_key": "F11"}), encoding="utf-8")
    settings = load_tool_settings(tmp_path)
    assert settings.prefix_key == "F11" and settings.read_only
    settings.prefix_key = "F10"
    save_tool_settings(tmp_path, settings)
    assert json.loads(path.read_text(encoding="utf-8"))["prefix_key"] == "F11"


def test_bad_values_fall_back_rather_than_fail(tmp_path: Path) -> None:
    from quill.core.inkwell_tools.settings import load_tool_settings

    (tmp_path / "inkwell_tools.json").write_text(
        json.dumps({"table_separator": "pipes", "saved_prompts": [{"name": "x"}, 3]}),
        encoding="utf-8",
    )
    settings = load_tool_settings(tmp_path)
    assert settings.table_separator == "tab" and settings.saved_prompts == []


def test_recent_symbols_move_to_the_front_and_favourites_toggle() -> None:
    from quill.core.inkwell_tools.settings import InkwellToolSettings

    settings = InkwellToolSettings()
    settings.note_symbol_used("✓")
    settings.note_symbol_used("€")
    settings.note_symbol_used("✓")
    assert settings.symbol_recent == ["✓", "€"]
    assert settings.toggle_symbol_favourite("€") is True
    assert settings.toggle_symbol_favourite("€") is False
    assert settings.symbol_favourites == []


# -- case and counts (IW-SPELL-7, IW-SPELL-8) --------------------------------- #


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("upper", "THE QUICK FOX. IT RAN."),
        ("lower", "the quick fox. it ran."),
        ("title", "The Quick Fox. It Ran."),
        ("sentence", "The quick fox. It ran."),
    ],
)
def test_change_case(mode: str, expected: str) -> None:
    from quill.core.inkwell_tools.text_tools import change_case

    assert change_case("the QUICK fox. it ran.", mode) == expected


def test_count_says_words_characters_lines_and_paragraphs() -> None:
    from quill.core.inkwell_tools.text_tools import count_sentence

    said = count_sentence("One two three.\nFour.\n\nFive")
    assert said.startswith("Selection: 5 words")
    assert "4 lines" in said and "2 paragraphs" in said


# -- Alt codes (IW-SPELL-5) ---------------------------------------------------- #


@pytest.mark.parametrize(
    ("code", "char"),
    [("0233", "é"), ("130", "é"), ("8364", "€"), ("1", "☺"), ("0128", "€")],
)
def test_alt_codes_follow_windows(code: str, char: str) -> None:
    from quill.core.inkwell_tools.alt_codes import character_for

    assert character_for(code, {}) == char


def test_your_own_codes_win_and_bad_codes_give_nothing() -> None:
    from quill.core.inkwell_tools.alt_codes import alt_code_problem, character_for, code_rows

    assert character_for("130", {"130": "→"}) == "→"
    assert character_for("abc", {}) is None
    assert character_for("", {}) is None
    assert alt_code_problem("12a", "x")
    assert alt_code_problem("999", "")
    assert alt_code_problem("999", "→") == ""
    rows = code_rows({"999": "→"}, ["0233"])
    assert rows[0].code == "0233" and rows[0].favourite
    assert rows[1].code == "999" and rows[1].yours
    assert "e acute" in rows[0].spoken().lower() or "acute" in rows[0].spoken().lower()


# -- the word before the cursor (IW-SPELL-4) ----------------------------------- #


def test_the_word_before_the_caret() -> None:
    from quill.core.inkwell_tools.word_info import phonetic, spelled, word_and_tail, word_before

    assert word_before("I am very happy") == "happy"
    assert word_before("I am happy. ") == ""
    assert word_and_tail("I am happy. ") == ("happy", ". ")
    assert word_and_tail("I am happy") == ("happy", "")
    assert word_and_tail("   ") == ("", "")
    assert spelled("cat") == "c a t"
    assert phonetic("cat") == "Charlie Alfa Tango"


def test_word_report_has_spelling_meanings_and_synonyms() -> None:
    from quill.core.inkwell_tools.word_info import word_report

    report = word_report("happy", dictionary=set())
    headings = [h for h, _t in report.rows]
    assert headings[:3] == ["Spelling", "Phonetic", "Syllables"]
    assert report.known
    words = [w for _t, w in report.choices]
    assert words, "the offline thesaurus gives happy synonyms"


def test_a_misspelled_word_is_said_with_suggestions(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import spellcheck
    from quill.core.inkwell_tools.word_info import word_report

    class NativeDictionary:
        def check(self, word: str) -> bool:
            return word in {"receive", "relieve", "reverie"}

        def suggest(self, _word: str) -> list[str]:
            return ["receive", "relieve", "reverie"]

    # Native dictionaries vary by installed language/provider and version; the
    # presentation contract should not depend on any machine's vocabulary.
    monkeypatch.setattr(spellcheck, "_try_enchant", lambda: NativeDictionary())
    report = word_report("recieve", dictionary=set())
    assert not report.known
    assert any(h == "Spelling" for h, _t in report.rows)
    assert ("Not in the dictionary", "Did you mean receive, relieve, reverie?") in report.rows


def test_the_bundled_dictionary_still_suggests_receive(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import spellcheck
    from quill.core.inkwell_tools.word_info import word_report

    # Also exercise the actual bundled corpus rather than a fixture, with the
    # optional native provider deliberately absent. Don't pin all its suggestions:
    # the correct spelling must remain prominent as the vocabulary evolves.
    monkeypatch.setattr(spellcheck, "_try_enchant", lambda: None)
    report = word_report("recieve", dictionary=set())
    assert not report.known
    message = dict(report.rows)["Not in the dictionary"]
    assert message.startswith("Did you mean ") and message.endswith("?")
    candidates = message.removeprefix("Did you mean ").removesuffix("?").split(", ")
    assert "receive" in candidates[:3]
    assert 1 <= len(candidates) <= 5
    assert len(set(candidates)) == len(candidates)


# -- the Inkwell key (IW-CMD-1) ------------------------------------------------ #


def test_the_prefix_key_rules() -> None:
    from quill.core.inkwell_tools.prefix import prefix_key_problem

    assert prefix_key_problem("") == ""  # none
    assert prefix_key_problem("F12") == ""
    assert prefix_key_problem("`") == ""
    assert prefix_key_problem("Ctrl+Alt+Shift+K") == ""
    assert prefix_key_problem("L")
    assert prefix_key_problem("5")
    assert prefix_key_problem("Space")
    assert prefix_key_problem("Win+K")


def test_the_grave_warning_names_no_product() -> None:
    from quill.core.inkwell_tools.prefix import grave_warning

    assert grave_warning("F12", reader_suite_running=True) == ""
    assert grave_warning("`", reader_suite_running=False) == ""
    warning = grave_warning("`", reader_suite_running=True)
    assert "grave accent" in warning
    for name in ("JAWS", "NVDA", "Freedom"):
        assert name not in warning


def test_the_session_arms_types_itself_lists_and_times_out() -> None:
    from quill.core.inkwell_tools.prefix import PrefixSession

    session = PrefixSession()
    assert session.press_prefix() == "arm"
    assert session.press_prefix() == "type_key"
    assert not session.armed
    session.press_prefix()
    assert session.key("f1") == ("help", None)
    session.press_prefix()
    outcome, command = session.key("h")
    assert outcome == "help" and command is not None
    session.press_prefix()
    outcome, command = session.key("l")
    assert outcome == "command" and command.handler == "open_clipboard_history"
    session.press_prefix()
    assert session.key("Escape") == ("cancel", None)
    assert session.key("l") == ("unknown", None)  # not armed
    session.press_prefix()
    assert session.timeout() is True and session.timeout() is False


def test_changed_letters_apply_and_a_clash_keeps_the_defaults() -> None:
    from quill.core.inkwell_tools.prefix import letter_problem, letters_sentence, resolved_letters

    table = resolved_letters({"list": "K"})
    assert table["K"].command_id == "list" and "L" not in table
    clash = resolved_letters({"list": "S"})  # S is spell
    assert clash["L"].command_id == "list" and clash["S"].command_id == "spell"
    assert (
        letter_problem("list", "S", resolved_letters()) == "S is already Spell check the selection."
    )
    assert letter_problem("list", "F1", resolved_letters())
    assert letter_problem("list", "K", resolved_letters()) == ""
    said = letters_sentence(resolved_letters())
    assert said.startswith("Inkwell key letters: H List these letters; L Clipboard History")
    assert "1 and F2, F3" in said and said.endswith("Escape cancels.")


# -- review each change (IW-WRITE-2) ------------------------------------------ #


def test_changes_are_listed_and_only_the_accepted_ones_applied() -> None:
    from quill.core.inkwell_tools.change_review import apply, review

    found = review("the quick brown fox", "a quick red fox jumps")
    assert [c.spoken() for c in found.changes] == [
        "Change the to a",
        "Change brown to red",
        "Add: jumps",
    ]
    assert apply(found, [1, 2]) == "the quick red fox jumps"
    assert apply(found, []) == "the quick brown fox"
    assert apply(found, [0, 1, 2]) == "a quick red fox jumps"


def test_presets_ask_for_the_result_only_and_answers_are_cleaned() -> None:
    from quill.core.inkwell_tools.ai_presets import (
        AI_PRESETS,
        MAX_SELECTION_CHARS,
        clean_answer,
        selection_prompt,
    )

    assert len({p.preset_id for p in AI_PRESETS}) == len(AI_PRESETS)
    prompt = selection_prompt("Make it shorter.", "x" * (MAX_SELECTION_CHARS + 50))
    assert prompt.startswith("Make it shorter.")
    assert prompt.split("Text:\n", 1)[1] == "x" * MAX_SELECTION_CHARS
    assert clean_answer('"Hello there."') == "Hello there."
    assert clean_answer("```text\nHi\n```") == "Hi"


# -- Ask Inkwell how to (IW-CMD-4) -------------------------------------------- #


def test_how_to_answers_from_the_real_user_guide() -> None:
    from quill.core.inkwell_tools.how_to import answer, find_user_guide, sections

    path = find_user_guide()
    assert path is not None
    guide = sections(path.read_text(encoding="utf-8"))
    found = answer("how do I turn off a group", guide)
    assert found.found and "group" in found.section.lower()
    nothing = answer("zzzz qqqq", guide)
    assert not nothing.found


def test_the_grounded_prompt_holds_only_the_question_and_the_sections() -> None:
    from quill.core.inkwell_tools.how_to import GuideSection, grounded_prompt

    prompt = grounded_prompt("how?", [GuideSection("Groups", ("Turn one off here.",))])
    assert "how?" in prompt and "Turn one off here." in prompt


# -- tables, notes, symbols ---------------------------------------------------- #


def test_table_capture_parts() -> None:
    from quill.core.inkwell_tools.tables import CapturedTable, capture_text

    table = CapturedTable((("a", "b"), ("c", "d")), ("H1", "H2"), 1, 0)
    assert capture_text(table, "table", "\t") == "a\tb\nc\td"
    assert capture_text(table, "row", ", ") == "c, d"
    assert capture_text(table, "column", "\t") == "a\nc"
    assert capture_text(table, "cell") == "c"
    assert capture_text(table, "headers", " | ") == "H1 | H2"
    assert table.size == "2 rows by 2 columns"


def test_a_quick_note_is_saved_by_date_and_time(tmp_path: Path) -> None:
    from quill.core.inkwell_tools.notes import note_file_name, note_title, save_note

    moment = dt.datetime(2026, 12, 29, 14, 5, 9)
    assert note_title(moment) == "Quick Note, Tuesday 29 December 2026, 2:05 PM"
    assert note_file_name(moment) == "Note 2026-12-29 140509.txt"
    path = save_note("Call back.\nTomorrow.", moment, tmp_path / "Quill Notes")
    assert path.read_bytes() == b"Call back.\r\nTomorrow.\r\n"
    assert path.parent.name == "Quill Notes"


def test_symbols_are_found_by_name_and_say_so() -> None:
    from quill.core.inkwell_tools.symbols import row_for, search_symbols

    rows = search_symbols("check mark")
    assert any(r.char == "✓" for r in rows)
    assert any(r.char == "€" for r in search_symbols("euro"))
    assert search_symbols("   ") == []
    assert row_for("é").name.lower().startswith("latin small letter e with acute")
    family = row_for("👨‍👩‍👧")
    assert family.sequence and "several characters" in family.spoken()
