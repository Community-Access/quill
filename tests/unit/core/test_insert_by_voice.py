"""Insert by voice (IW-TXT-4): which abbreviation or clip was meant, and what goes in.

QUILL Transcribe's "insert abbreviation sig" and "insert clip 3" decide the
entry from a snapshot of the shared files, the way Quill Inkwell decides it:
your own entries first, then each subscribed library in order; entries that
are off, kept to other programs or held back for their keys are refused with
the reason; fields are asked by voice when voice can answer them. These are
the pure rules (``quill.core.windows_dictation.insert_by_voice``) and the
read-only snapshot (``voice_library``).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.windows_dictation.insert_by_voice import (
    NOTHING_TYPED,
    AbbreviationFill,
    abbreviation_insert,
    clip_insert,
    match_spoken,
)
from quill.core.windows_dictation.voice_library import (
    ClipSlot,
    VoiceLibrary,
    fresh_voice_library,
    library_stamp,
    load_voice_library,
)


def _entry(trigger: str, expansion: str, **fields: object) -> Abbreviation:
    return Abbreviation(
        id=fields.pop("id", trigger), abbreviation=trigger, expansion=expansion, **fields
    )  # type: ignore[arg-type]


def _voice(
    *entries: Abbreviation, held: frozenset[str] = frozenset(), **kw: object
) -> VoiceLibrary:
    library = AbbreviationLibrary(version=1, abbreviations=list(entries))
    for name, value in kw.items():
        setattr(library, name, value)
    return VoiceLibrary(library=library, held_back=held)


def _said(text: str) -> list[str]:
    return text.split()


# -- matching spoken words to triggers ---------------------------------------------- #


@pytest.mark.parametrize(
    ("said", "trigger"),
    [
        ("sig", ";sig"),  # the mark is not said
        ("semicolon sig", ";sig"),  # or it is, by name
        ("s i g", ";sig"),  # spelled letters
        ("S. I. G.", ";sig"),
        ("addr two", "addr2"),  # numbers either way
        ("addr 2", "addr2"),
        ("BTW", "btw"),
        ("my address", "myaddress"),  # spaces between words do not count
    ],
)
def test_a_trigger_is_found_however_it_is_said(said: str, trigger: str) -> None:
    entry = _entry(trigger, "x")
    other = _entry("zzz", "y")
    assert match_spoken([other, entry], _said(said)) == [entry]


def test_an_alias_is_a_trigger_too() -> None:
    entry = _entry("addr", "1 Main St", aliases=("home",))
    assert match_spoken([entry], ["home"]) == [entry]


def test_an_exact_trigger_wins_over_a_name() -> None:
    by_trigger = _entry("sig", "Sam")
    by_name = _entry("zz", "Other", description="sig")
    assert match_spoken([by_name, by_trigger], ["sig"]) == [by_trigger]


def test_the_name_works_whole_or_by_its_first_words() -> None:
    entry = _entry(";ha", "1 Main Street", description="Home address, full")
    assert match_spoken([entry], _said("home address full")) == [entry]
    assert match_spoken([entry], _said("home address")) == [entry]
    assert match_spoken([entry], _said("address")) == []  # not from the middle


def test_a_mark_said_by_name_needs_a_trigger_that_starts_with_one() -> None:
    plain = _entry("board", "x")
    assert match_spoken([plain], _said("dash board")) == []
    marked = _entry("-board", "y")
    assert match_spoken([plain, marked], _said("dash board")) == [marked]


def test_a_trigger_is_never_matched_by_its_start() -> None:
    assert match_spoken([_entry("signature", "x")], ["sig"]) == []


def test_a_pattern_trigger_cannot_be_said() -> None:
    assert match_spoken([_entry("sig", "x", pattern=True)], ["sig"]) == []


# -- what is inserted ---------------------------------------------------------------- #


def test_the_expansion_goes_in_with_its_variables_resolved() -> None:
    voice = _voice(_entry(";sig", "Best,${cursor} Sam ${year}"))
    result = abbreviation_insert(voice, ["sig"])
    import datetime

    assert result.text == f"Best, Sam {datetime.date.today().year}"
    assert result.what == "sig" and not result.refusal  # said back without its mark


def test_case_is_as_the_entry_is_written() -> None:
    """Spoken words carry no capitals, so an expansion is never re-cased."""
    voice = _voice(_entry("btw", "by the way"))
    assert abbreviation_insert(voice, ["BTW"]).text == "by the way"


def test_the_clipboard_is_read_only_when_the_entry_uses_it() -> None:
    reads: list[int] = []

    def clipboard() -> str:
        reads.append(1)
        return "pasted"

    voice = _voice(_entry("cb", "[${clipboard}]"), _entry("pl", "plain"))
    assert abbreviation_insert(voice, ["pl"], clipboard=clipboard).text == "plain"
    assert reads == []
    assert abbreviation_insert(voice, ["cb"], clipboard=clipboard).text == "[pasted]"


def test_a_nested_entry_is_brought_in() -> None:
    voice = _voice(_entry("sig", "Sam"), _entry("bye", "Thanks, ${abbr:sig}"))
    assert abbreviation_insert(voice, ["bye"]).text == "Thanks, Sam"


def test_formatting_goes_in_as_plain_text() -> None:
    voice = _voice(_entry("warn", "${bold}Note${end}: read this"))
    assert abbreviation_insert(voice, ["warn"]).text == "Note: read this"


def test_nothing_matched_is_said_and_nothing_is_typed() -> None:
    result = abbreviation_insert(_voice(_entry("addr", "x")), ["sig"])
    assert result.refusal == "No abbreviation called sig."
    assert result.text == "" and result.fill is None


def test_two_entries_that_answer_alike_are_not_guessed_between() -> None:
    voice = _voice(
        _entry("BTW", "By The Way", id="a", case_sensitive=True),
        _entry("btw", "by the way", id="b", case_sensitive=True),
    )
    result = abbreviation_insert(voice, ["btw"])
    assert result.refusal == f"2 abbreviations match btw. {NOTHING_TYPED}"
    assert result.text == ""


def test_your_own_entry_comes_before_a_subscribed_library(tmp_path: Path) -> None:
    """Inkwell's order: yours first, then each subscription; a trigger yours
    already answers is left out of the library."""
    _write_library(tmp_path, [{"id": "1", "abbreviation": "sig", "expansion": "Mine"}])
    _subscribe(
        tmp_path,
        "team",
        [
            {"id": "t1", "abbreviation": "sig", "expansion": "The team's"},
            {"id": "t2", "abbreviation": "hours", "expansion": "9 to 5"},
        ],
    )
    voice = load_voice_library(tmp_path)
    assert abbreviation_insert(voice, ["sig"]).text == "Mine"
    assert abbreviation_insert(voice, ["hours"]).text == "9 to 5"


def test_an_entry_switched_off_is_refused_with_the_reason() -> None:
    voice = _voice(_entry("sig", "x", enabled=False))
    assert abbreviation_insert(voice, ["sig"]).refusal == (
        f"The abbreviation sig is switched off. {NOTHING_TYPED}"
    )


def test_an_entry_in_a_group_switched_off_is_refused() -> None:
    voice = _voice(_entry("sig", "x", category="Work"), disabled_groups=["Work"])
    assert "switched off" in abbreviation_insert(voice, ["sig"]).refusal


def test_an_entry_kept_to_other_programs_is_refused_here() -> None:
    voice = _voice(_entry("sig", "x", apps=("outlook",)))
    assert abbreviation_insert(voice, ["sig"], program="outlook.exe").text == "x"
    refusal = abbreviation_insert(voice, ["sig"], program="notepad.exe").refusal
    assert refusal == f"sig is not used in this program. {NOTHING_TYPED}"


def test_an_entry_that_presses_keys_is_not_typed() -> None:
    """Dictation can only type; Inkwell's typed triggers never press keys either
    (fires_on_its_own), and Quick Insert is where they are pressed."""
    voice = _voice(_entry("login", "me${key:Tab}secret"))
    result = abbreviation_insert(voice, ["login"])
    assert result.text == ""
    assert "presses keys, so insert it from Quill Inkwell's Quick Insert" in result.refusal


def test_a_library_entry_held_back_for_its_keys_says_so(tmp_path: Path) -> None:
    _write_library(tmp_path, [])
    _subscribe(tmp_path, "keys", [{"id": "k", "abbreviation": "go", "expansion": "a${key:Enter}"}])
    voice = load_voice_library(tmp_path)
    refusal = abbreviation_insert(voice, ["go"]).refusal
    assert refusal == f"go presses keys, and keys are not allowed for its library. {NOTHING_TYPED}"


def test_an_entry_that_reads_the_selection_is_refused() -> None:
    voice = _voice(_entry("q", "> ${selection}"))
    assert "selected text" in abbreviation_insert(voice, ["q"]).refusal


# -- fields, asked by voice ------------------------------------------------------------ #


def test_simple_fields_are_asked_by_voice() -> None:
    voice = _voice(
        _entry(
            "dear", "Dear ${field:Name},${cursor} ${choice:Tone|Formal|Friendly} ${number:Copies=1}"
        )
    )
    result = abbreviation_insert(voice, ["dear"])
    fill = result.fill
    assert isinstance(fill, AbbreviationFill) and result.text == "" and not result.refusal
    assert fill.opening() == "Abbreviation dear, 3 questions. Say cancel to stop. Name?"
    assert fill.answer(["ana"], "Ana") == ""
    assert fill.prompt() == "Tone: Formal or Friendly?"
    assert fill.answer(["choose", "two"], "choose two") == ""
    assert fill.prompt() == "Copies, a number? Skip keeps 1."
    assert fill.answer(["lots"], "lots").startswith("Say a number for Copies")
    fill.skip()
    assert fill.done
    assert fill.render() == ("Dear Ana, Friendly 1", 0)
    assert fill.inserted() == "Inserted dear"


def test_text_that_follows_a_spoken_choice_is_worked_out_as_inkwell_would() -> None:
    voice = _voice(
        _entry("hi", "${choice:Tone|Formal|Friendly}: ${if:Tone=Formal}Dear${else}Hi${end} Sam")
    )
    fill = abbreviation_insert(voice, ["hi"]).fill
    assert fill is not None
    assert fill.answer(["friendly"], "friendly") == ""
    assert fill.render() == ("Friendly: Hi Sam", 0)


def test_back_asks_the_one_before_again_and_cancel_says_nothing_was_typed() -> None:
    voice = _voice(_entry("t", "${field:A} ${field:B}"))
    fill = abbreviation_insert(voice, ["t"]).fill
    assert fill is not None
    assert fill.back() is False
    fill.answer(["x"], "x")
    assert fill.back() is True and fill.prompt() == "A?"
    assert fill.cancelled() == f"Abbreviation cancelled. {NOTHING_TYPED}"


@pytest.mark.parametrize(
    "expansion",
    [
        "${datefield:Due=+7d}",
        "${choices:Toppings|Cheese|Ham}",
        "${optional:Include refund}Refund.${end}",
        "${repeat:Items}${field:Item}${end}",
        "${choice:Tone|Formal|Friendly}${if:Tone=Formal}${field:Title}${end}",
    ],
)
def test_questions_voice_cannot_answer_send_you_to_inkwell(expansion: str) -> None:
    result = abbreviation_insert(_voice(_entry("f", expansion)), ["f"])
    assert result.fill is None and result.text == ""
    assert result.refusal == (
        f"f asks questions voice cannot answer, so insert it from Quill Inkwell. {NOTHING_TYPED}"
    )


# -- clips ----------------------------------------------------------------------------- #

_SLOTS = (
    ClipSlot(1, "1 Main Street", "Address"),
    ClipSlot(2, ""),
    ClipSlot(3, "Kind regards"),
    ClipSlot(4, "a", "Phone"),
    ClipSlot(5, "b", "Phone"),
)


@pytest.mark.parametrize("said", ["three", "3", "number three"])
def test_a_clip_by_its_number(said: str) -> None:
    result = clip_insert(_SLOTS, _said(said))
    assert (result.text, result.what, result.slot) == ("Kind regards", "clip 3", 3)


def test_a_clip_by_its_name() -> None:
    assert clip_insert(_SLOTS, ["address"]).text == "1 Main Street"


def test_clip_refusals_say_why() -> None:
    assert clip_insert(_SLOTS, ["two"]).refusal == "Slot 2 is empty."
    assert clip_insert(_SLOTS, ["nine"]).refusal == "There is no clip 9. The clips are 1 to 5."
    assert clip_insert(_SLOTS, ["fax"]).refusal == "No clip called fax."
    assert clip_insert(_SLOTS, ["phone"]).refusal == (
        f"2 clips are called phone. Say its number. {NOTHING_TYPED}"
    )
    # "paste clip" keeps the editors' sentence for a slot it cannot find.
    assert clip_insert(_SLOTS, ["fax"], pasting=True).refusal == (
        "Say a slot number, like paste clip three."
    )


def test_a_result_never_shows_its_text_in_a_log() -> None:
    assert "Main" not in repr(clip_insert(_SLOTS, ["one"]))
    assert "Main" not in repr(_SLOTS[0])


# -- the snapshot: read-only, and only when something changed ---------------------------- #


def _write_library(folder: Path, rows: list[dict[str, object]]) -> None:
    (folder / "abbreviations.json").write_text(
        json.dumps({"version": 1, "abbreviations": rows}), encoding="utf-8"
    )


def _subscribe(folder: Path, sub_id: str, rows: list[dict[str, object]]) -> None:
    store = folder / "inkwell_libraries.json"
    subs = (
        json.loads(store.read_text(encoding="utf-8")) if store.exists() else {"subscriptions": []}
    )
    subs["subscriptions"].append({
        "id": sub_id,
        "kind": "file",
        "source": str(folder / f"{sub_id}.json"),
    })
    store.write_text(json.dumps(subs), encoding="utf-8")
    cache = folder / "inkwell-libraries"
    cache.mkdir(exist_ok=True)
    (cache / f"{sub_id}.json").write_text(
        json.dumps({
            "version": 1,
            "manifest": {"name": sub_id.title(), "version": "1.0.0"},
            "abbreviations": rows,
        }),
        encoding="utf-8",
    )


def _tree(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_the_snapshot_reads_the_shared_files_and_writes_nothing(tmp_path: Path) -> None:
    _write_library(tmp_path, [{"id": "1", "abbreviation": "sig", "expansion": "Sam"}])
    (tmp_path / "copy_tray.json").write_text(
        json.dumps({"version": 1, "slots": [{"text": "hello", "label": "Greeting"}]}),
        encoding="utf-8",
    )
    before = _tree(tmp_path)
    voice = load_voice_library(tmp_path)
    assert abbreviation_insert(voice, ["sig"]).text == "Sam"
    assert clip_insert(voice.slots, ["greeting"]).text == "hello"
    assert len(voice.slots) == 12
    assert _tree(tmp_path) == before


def test_a_damaged_file_is_read_as_empty_and_left_exactly_as_it_is(tmp_path: Path) -> None:
    (tmp_path / "abbreviations.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "inkwell_libraries.json").write_text("[]", encoding="utf-8")
    before = _tree(tmp_path)
    voice = load_voice_library(tmp_path)
    assert voice.library.abbreviations == []
    assert _tree(tmp_path) == before


def test_it_is_read_again_only_when_a_file_changed(tmp_path: Path) -> None:
    _write_library(tmp_path, [{"id": "1", "abbreviation": "sig", "expansion": "Sam"}])
    first = fresh_voice_library(tmp_path, None)
    assert first is not None
    assert fresh_voice_library(tmp_path, first.stamp) is None
    _write_library(tmp_path, [{"id": "1", "abbreviation": "sig", "expansion": "Samantha, longer"}])
    again = fresh_voice_library(tmp_path, first.stamp)
    assert again is not None and abbreviation_insert(again, ["sig"]).text == "Samantha, longer"
    assert again.stamp == library_stamp(tmp_path)


def test_no_file_at_all_is_the_starter_set_as_in_inkwell(tmp_path: Path) -> None:
    from quill.core.abbreviations import _make_default_library

    voice = load_voice_library(tmp_path)
    expected = [entry.abbreviation for entry in _make_default_library().abbreviations]
    assert [entry.abbreviation for entry in voice.library.abbreviations] == expected
    assert list(tmp_path.iterdir()) == []
