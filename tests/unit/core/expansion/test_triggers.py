"""Triggers: several per entry, punctuation inside, and patterns (IW-TPL-16, IW-TPL-20)."""

from __future__ import annotations

from pathlib import Path

from quill.core.abbreviations import (
    Abbreviation,
    AbbreviationLibrary,
    load_abbreviation_library,
    save_abbreviation_library,
    try_expand,
)
from quill.core.expansion import triggers
from quill.core.expansion.matcher import match_abbreviation, match_buffer
from quill.core.expansion.ring_buffer import RingBuffer


def _entry(abbr: str, expansion: str, **kwargs: object) -> Abbreviation:
    return Abbreviation(id=abbr, abbreviation=abbr, expansion=expansion, **kwargs)  # type: ignore[arg-type]


def _library(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _typed(text: str) -> RingBuffer:
    buffer = RingBuffer()
    for char in text:
        buffer.push(char)
    return buffer


ADDRESS = _entry("addr", "1 Main St", aliases=("myaddr",))
SIG = _entry(":sig", "Regards, Ana")
TSP = _entry(r";(\d+)tsp", "${capture:1} teaspoons", pattern=True)


def test_every_trigger_of_an_entry_expands_it_everywhere() -> None:
    library = _library(ADDRESS)
    for typed in ("addr", "myaddr"):
        assert match_buffer(_typed(f"go {typed} "), library) is not None
        match = try_expand(f"go {typed} ", len(typed) + 4, library)
        assert match is not None and match.resolved_text == "1 Main St"


def test_a_trigger_with_punctuation_fires_system_wide() -> None:
    match = match_buffer(_typed("thanks :sig "), _library(SIG))
    assert match is not None
    assert match.text == "Regards, Ana"
    assert match.backspace_count == len(":sig")


def test_a_trigger_with_punctuation_fires_in_the_editor() -> None:
    match = try_expand("thanks :sig ", 12, _library(SIG))
    assert match is not None and match.token_start == 7


def test_a_punctuation_trigger_needs_a_boundary_before_it() -> None:
    assert match_buffer(_typed("word:sig "), _library(SIG)) is None
    assert match_buffer(_typed("(:sig "), _library(SIG)) is not None


def test_a_plain_word_still_needs_a_word_start() -> None:
    btw = _library(_entry("btw", "by the way"))
    assert match_buffer(_typed("so btw "), btw) is not None
    assert match_buffer(_typed("xbtw "), btw) is None
    assert try_expand("xbtw ", 5, btw) is None


def test_the_longest_trigger_wins() -> None:
    library = _library(_entry("ad", "short"), ADDRESS)
    match = match_buffer(_typed("myaddr "), library)
    assert match is not None and match.text == "1 Main St"


def test_a_pattern_trigger_types_its_captured_parts() -> None:
    match = match_buffer(_typed("add ;3tsp "), _library(TSP))
    assert match is not None
    assert match.text == "3 teaspoons"
    assert match.backspace_count == len(";3tsp")
    editor = try_expand("add ;12tsp ", 11, _library(TSP))
    assert editor is not None and editor.resolved_text == "12 teaspoons"


def test_plain_triggers_are_tried_before_patterns() -> None:
    library = _library(TSP, _entry(";3tsp", "exactly"))
    match = match_buffer(_typed(";3tsp "), library)
    assert match is not None and match.text == "exactly"


def test_a_pattern_keeps_its_case_and_typed_case_is_not_forced_on_it() -> None:
    match = match_buffer(_typed(";3TSP "), _library(TSP))
    assert match is not None and match.text == "3 teaspoons"


def test_bad_patterns_are_reported_and_never_fire() -> None:
    assert triggers.pattern_problem("(").startswith("the pattern cannot be read")
    assert "matches nothing" in triggers.pattern_problem("x*")
    assert triggers.pattern_problem(r";(\d+)tsp") == ""
    broken = _entry("(", "never", pattern=True)
    assert match_buffer(_typed("( "), _library(broken)) is None


def test_expand_word_matches_the_end_of_what_was_typed() -> None:
    match = match_abbreviation("thanks :sig", _library(SIG), trigger_char=None)
    assert match is not None and match.typed == ":sig"


def test_conflicts_cover_every_trigger() -> None:
    other = _entry("home", "Home address", aliases=("myaddr",))
    conflicts = triggers.trigger_conflicts([ADDRESS, other])
    assert list(conflicts) == ["myaddr"]


def test_aliases_and_patterns_survive_the_library_file(tmp_path: Path) -> None:
    library = _library(ADDRESS, TSP, _entry("plain", "x"))
    save_abbreviation_library(library, tmp_path)
    loaded = {a.abbreviation: a for a in load_abbreviation_library(tmp_path).abbreviations}
    assert loaded["addr"].aliases == ("myaddr",)
    assert loaded[r";(\d+)tsp"].pattern is True
    assert loaded["plain"].aliases == () and loaded["plain"].pattern is False
    raw = (tmp_path / "abbreviations.json").read_text(encoding="utf-8")
    # A field nobody set is not written.
    assert raw.count('"aliases"') == 1 and raw.count('"pattern"') == 1


def test_captures_beyond_the_groups_are_empty() -> None:
    assert triggers.apply_captures("${capture:1}-${capture:2}", ("a",)) == "a-"
