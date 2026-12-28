"""Nesting (IW-TPL-14) and keys inside an expansion (IW-TPL-15)."""

from __future__ import annotations

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary, try_expand
from quill.core.expansion import keys, nesting
from quill.core.expansion.compose import entry_template, library_lookup
from quill.core.expansion.fields import parse_fields
from quill.core.expansion.matcher import match_buffer
from quill.core.expansion.ring_buffer import RingBuffer


def _library(*pairs: tuple[str, str]) -> AbbreviationLibrary:
    return AbbreviationLibrary(
        version=2,
        abbreviations=[
            Abbreviation(id=f"id{i}", abbreviation=a, expansion=e) for i, (a, e) in enumerate(pairs)
        ],
    )


def _buffer(text: str) -> RingBuffer:
    buffer = RingBuffer()
    for char in text:
        buffer.push(char)
    return buffer


# -- nesting -------------------------------------------------------------------


def test_a_nested_entry_comes_in_with_its_fields_asked_once() -> None:
    library = _library(
        ("sig", "Regards, ${field:Name}"),
        ("letter", "Dear ${field:Customer},\n\n${abbr:sig}\n${field:Name}"),
    )
    template, problem = entry_template(library.abbreviations[1], library)
    assert problem == ""
    assert template == "Dear ${field:Customer},\n\nRegards, ${field:Name}\n${field:Name}"
    assert [s.label for s in parse_fields(template)] == ["Customer", "Name"]


def test_nesting_stops_after_five_levels() -> None:
    chain = [(f"e{i}", f"{i} ${{abbr:e{i + 1}}}") for i in range(7)] + [("e7", "end")]
    lookup = library_lookup(_library(*chain))
    with pytest.raises(nesting.NestingError) as raised:
        nesting.inline_nested("${abbr:e0}", lookup)
    assert "at most 5 levels" in raised.value.args[0]
    assert nesting.inline_nested("${abbr:e3}", lookup) == "3 4 5 6 end"


def test_a_loop_is_refused_with_a_spoken_reason() -> None:
    library = _library(("a", "A ${abbr:b}"), ("b", "B ${abbr:a}"))
    template, problem = entry_template(library.abbreviations[0], library)
    assert template == "A ${abbr:b}"
    assert problem == "a includes itself: a includes b includes a."


def test_the_loop_reaches_the_editor_as_a_problem_to_say() -> None:
    library = _library(("a", "A ${abbr:b}"), ("b", "B ${abbr:a}"))
    match = try_expand("a ", 2, library)
    assert match is not None
    assert "includes itself" in match.problem


def test_deleting_an_entry_others_use_warns_first() -> None:
    entries = [("sig", "Regards"), ("a", "${abbr:sig}"), ("b", "x ${abbr:SIG}"), ("c", "no")]
    entries += [("d", "${abbr:sig}${abbr:sig}"), ("e", "${abbr:sig}")]
    assert nesting.delete_warning("sig", entries) == "sig is used by 4 other abbreviations"
    assert nesting.delete_warning("c", entries) == ""
    assert nesting.delete_warning("a", [("x", "${abbr:a}")]) == "a is used by 1 other abbreviation"


def test_a_missing_entry_stays_visible_and_is_reported() -> None:
    lookup = library_lookup(_library())
    assert nesting.inline_nested("x ${abbr:ghost}", lookup) == "x ${abbr:ghost}"
    assert nesting.nesting_problems("${abbr:ghost}", lookup) == [
        "there is no abbreviation called ghost"
    ]


def test_a_snippet_can_be_nested_by_trigger_or_name() -> None:
    from quill.core.snippets import Snippet, SnippetLibrary

    snippets = SnippetLibrary(
        version=1,
        snippets=[Snippet(id="s", name="Reader", trigger=";sr", body="${choice:NVDA|JAWS}")],
    )
    lookup = library_lookup(None, snippets)
    assert (
        lookup("snippet", ";sr")
        == lookup("snippet", "reader")
        == "${choice:NVDA or JAWS|NVDA|JAWS}"
    )


def test_nesting_works_system_wide_too() -> None:
    library = _library(("sig", "Regards, Ana"), ("thx", "Thanks. ${abbr:sig}"))
    match = match_buffer(_buffer("thx "), library)
    assert match is not None and match.text == "Thanks. Regards, Ana"


# -- keys ------------------------------------------------------------------------


def test_keys_split_into_text_presses_and_waits() -> None:
    segments = keys.split_segments("Ana${key:Tab}Smith${key:Shift+Tab}${wait:500}${key:Enter}")
    assert segments == [
        keys.TextSegment("Ana"),
        keys.KeySegment(keys.KeyPress("Tab")),
        keys.TextSegment("Smith"),
        keys.KeySegment(keys.KeyPress("Tab", ("Shift",))),
        keys.WaitSegment(500),
        keys.KeySegment(keys.KeyPress("Enter")),
    ]


@pytest.mark.parametrize("spec", ["Alt+F4", "Win+R", "F5", "Ctrl+Alt+Delete", ""])
def test_unsafe_keys_are_refused(spec: str) -> None:
    with pytest.raises(keys.KeySyntaxError):
        keys.parse_key(spec)


def test_waits_are_capped() -> None:
    with pytest.raises(keys.KeySyntaxError):
        keys.split_segments("${wait:9000}")
    with pytest.raises(keys.KeySyntaxError):
        keys.split_segments("${wait:5000}" * 7)
    assert keys.key_problems("${key:Alt+F4}") == [
        "'Alt' cannot be held with a key; only Shift and Ctrl can"
    ]


def test_an_entry_with_keys_never_fires_on_its_own() -> None:
    library = _library(("form", "Ana${key:Tab}Smith"))
    assert try_expand("form ", 5, library) is None
    assert match_buffer(_buffer("form "), library) is None
    assert keys.fires_on_its_own("plain") and not keys.fires_on_its_own("${key:Tab}")
    assert not keys.backspace_undo_allowed("${wait:10}")


def test_a_nested_entry_with_keys_does_not_fire_either() -> None:
    library = _library(("tabby", "${key:Tab}"), ("outer", "x ${abbr:tabby}"))
    assert try_expand("outer ", 6, library) is None


def test_in_a_document_keys_become_the_characters_they_type() -> None:
    assert keys.keys_as_text("a${key:Tab}b${key:Enter}c${wait:200}${key:Up}d") == "a\tb\ncd"
    from quill.core.abbreviations import resolve_expansion

    assert resolve_expansion("a${key:Shift+Enter}b")[0] == "a\nb"


def test_typing_only_where_you_started_with_keys() -> None:
    guard = keys.KeyTypingGuard(window=1, focus=10)
    assert guard.check(1, 10) == ""
    guard.after_key()
    assert guard.check(1, 11) == ""  # our Tab moved focus: allowed
    assert guard.check(1, 12) == "Stopped typing: the focus moved to another place."
    assert guard.check(2, 11) == "Stopped typing: a different window came to the front."
