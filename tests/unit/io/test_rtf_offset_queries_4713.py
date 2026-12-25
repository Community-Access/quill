"""Markdown offset and formatting queries reuse one parse (#4713 row 40).

``quill.io.rtf_model`` answers "what is the formatting at the caret?" and the
markup-to-visible mapping for both editors. Each answer used to analyse the
whole document again. These tests hold the two halves of the fix -- one parse
per revision, and a caret query that walks one line -- and the two answers that
were wrong on any document with more than one line.
"""

from __future__ import annotations

import pytest

from quill.io import rtf_model, rtf_offsets
from quill.io.rtf_model import (
    analyze_markdown,
    format_at_markdown_offset,
    markdown_offset_to_plain_offset,
    plain_offset_to_markdown_offset,
)

DOC = "\n".join([
    "plain line",  # 0
    "second plain",  # 1
    "third **bold** end",  # 2
    "# Heading here",  # 3
    "- item *slanted* text",  # 4
    '::: {align="center"}',  # 5
    "centred [link](https://example.com) words",  # 6
    ":::",  # 7
    "",  # 8
    "last",  # 9
])


@pytest.fixture(autouse=True)
def _fresh():
    rtf_offsets.forget()
    yield
    rtf_offsets.forget()


def _at(marker: str, into: int = 0) -> int:
    return DOC.index(marker) + into


# --------------------------------------------------------------------------- #
# The answers
# --------------------------------------------------------------------------- #


def test_the_word_before_a_bold_run_on_line_three_is_not_bold() -> None:
    """The old lookup drifted one character later per line above the caret."""
    assert format_at_markdown_offset(DOC, _at("third", 5)).bold is False
    assert format_at_markdown_offset(DOC, _at("third", 3)).bold is False


def test_inside_and_after_a_bold_run() -> None:
    assert format_at_markdown_offset(DOC, _at("bold", 1)).bold is True
    assert format_at_markdown_offset(DOC, _at("bold", 4)).bold is True  # after the d
    assert format_at_markdown_offset(DOC, _at(" end", 1)).bold is False
    assert format_at_markdown_offset(DOC, _at(" end", 3)).bold is False


def test_a_heading_says_heading_from_its_first_position() -> None:
    for into in (0, 1, 2, 5, len("# Heading here")):
        fmt = format_at_markdown_offset(DOC, _at("# Heading", into))
        assert fmt.heading_level == 1, into
        assert fmt.bullet is False


def test_the_line_after_a_heading_is_not_a_heading() -> None:
    fmt = format_at_markdown_offset(DOC, _at("- item"))
    assert fmt.heading_level == 0
    assert fmt.bullet is True


def test_a_list_item_and_its_italic_run() -> None:
    assert format_at_markdown_offset(DOC, _at("item", 2)).bullet is True
    assert format_at_markdown_offset(DOC, _at("slanted", 3)).italic is True
    assert format_at_markdown_offset(DOC, _at(" text", 3)).italic is False


def test_a_block_and_a_link_inside_it() -> None:
    fmt = format_at_markdown_offset(DOC, _at("centred", 3))
    assert fmt.align == "center"
    assert fmt.href is None
    linked = format_at_markdown_offset(DOC, _at("link", 2))
    assert linked.href == "https://example.com"
    assert linked.align == "center"
    assert format_at_markdown_offset(DOC, _at(" words", 3)).href is None


def test_structure_lines_and_empty_lines_report_nothing() -> None:
    assert format_at_markdown_offset(DOC, _at("::: {align")) == rtf_model.InlineFormat()
    empty_line = _at("last") - 1
    assert format_at_markdown_offset(DOC, empty_line) == rtf_model.InlineFormat()
    assert format_at_markdown_offset("", 0) == rtf_model.InlineFormat()
    assert format_at_markdown_offset("# ", 2).heading_level == 1  # a heading being typed


def test_the_last_line_and_an_offset_past_the_end() -> None:
    assert format_at_markdown_offset(DOC, len(DOC)).bold is False
    assert format_at_markdown_offset(DOC, len(DOC) + 500) == format_at_markdown_offset(
        DOC, len(DOC)
    )
    assert format_at_markdown_offset(DOC, -5) == format_at_markdown_offset(DOC, 0)


def test_the_caret_answer_agrees_with_the_full_analysis_for_every_position() -> None:
    """One line is walked, not the document -- and the answer is the one the
    whole-document analysis gives for the same character."""
    analysis = analyze_markdown(DOC)
    by_md = {segment.md_offset: segment for segment in analysis.segments}
    line_start = 0
    for line in DOC.split("\n"):
        visible = [o for o in range(line_start, line_start + len(line)) if o in by_md]
        for offset in range(line_start, line_start + len(line) + 1):
            left = [o for o in visible if o < offset]
            if not visible:
                continue
            expected = by_md[left[-1] if left else visible[0]]
            got = format_at_markdown_offset(DOC, offset)
            for field in ("bold", "italic", "href", "heading_level", "bullet", "align"):
                assert getattr(got, field) == getattr(expected, field), (offset, field)
        line_start += len(line) + 1


def test_a_visible_offset_maps_back_to_its_markup_offset() -> None:
    analysis = analyze_markdown(DOC)
    for segment in analysis.segments:
        assert plain_offset_to_markdown_offset(DOC, segment.plain_offset) == segment.md_offset


def test_a_line_break_maps_to_the_line_break_not_the_end_of_the_document() -> None:
    plain = analyze_markdown(DOC).plain_text
    first_break = plain.index("\n")

    assert plain_offset_to_markdown_offset(DOC, first_break) == DOC.index("\n")
    for offset, char in enumerate(plain):
        if char == "\n":
            md = plain_offset_to_markdown_offset(DOC, offset)
            assert DOC[md] == "\n"
            assert markdown_offset_to_plain_offset(DOC, md) == offset


def test_the_end_of_the_visible_text_maps_to_the_end_of_the_markup() -> None:
    plain = analyze_markdown(DOC).plain_text
    assert plain_offset_to_markdown_offset(DOC, len(plain)) == len(DOC)
    assert plain_offset_to_markdown_offset(DOC, len(plain) + 99) == len(DOC)


def test_heading_level_at_a_visible_offset_is_right_below_the_first_line() -> None:
    analysis = analyze_markdown(DOC)
    plain = analysis.plain_text
    assert analysis.heading_level_at_plain(plain.index("Heading") + 2) == 1
    assert analysis.heading_level_at_plain(plain.index("third") + 2) == 0
    assert analysis.heading_level_at_plain(plain.index("item") + 1) == 0


# --------------------------------------------------------------------------- #
# The work
# --------------------------------------------------------------------------- #


@pytest.fixture
def parses(monkeypatch):
    """Counts whole-document parses."""
    counted: list[int] = []
    real = rtf_model._analyze_markdown

    def counting(markdown: str):
        counted.append(len(markdown))
        return real(markdown)

    monkeypatch.setattr(rtf_model, "_analyze_markdown", counting)
    return counted


def test_queries_between_two_edits_share_one_parse(parses) -> None:
    for offset in range(0, len(DOC), 7):
        markdown_offset_to_plain_offset(DOC, offset)
        plain_offset_to_markdown_offset(DOC, offset // 2)
    analyze_markdown(DOC)
    analyze_markdown("".join([DOC]))  # an equal string that is another object

    assert len(parses) == 1


def test_an_edit_is_parsed_once_and_the_old_text_is_not_served(parses) -> None:
    first = analyze_markdown(DOC)
    edited = DOC.replace("third", "third and more")
    second = analyze_markdown(edited)
    again = analyze_markdown(edited)

    assert len(parses) == 2
    assert second is again
    assert second.plain_text != first.plain_text
    assert "third and more" in second.plain_text


def test_the_caret_query_never_parses_the_whole_document(parses) -> None:
    for offset in range(len(DOC) + 1):
        format_at_markdown_offset(DOC, offset)

    assert parses == []


def test_the_caret_query_walks_only_the_caret_line(monkeypatch) -> None:
    walked: list[str] = []
    real = rtf_model._walk_inline

    def recording(text, *args, **kwargs):
        walked.append(text)
        return real(text, *args, **kwargs)

    monkeypatch.setattr(rtf_model, "_walk_inline", recording)
    long = "\n".join(f"line {n} with **bold** in it" for n in range(2000))

    format_at_markdown_offset(long, long.index("line 1500") + 4)

    assert walked[0] == "line 1500 with **bold** in it"
    assert all("line 1500" in text or "bold" == text for text in walked)


def test_caret_moves_reuse_the_line_table(monkeypatch) -> None:
    classified: list[int] = []
    real = rtf_model._classify_lines

    def counting(lines):
        classified.append(len(lines))
        return real(lines)

    monkeypatch.setattr(rtf_model, "_classify_lines", counting)

    for offset in range(len(DOC) + 1):  # arrowing through an unchanged document
        format_at_markdown_offset(DOC, offset)

    assert len(classified) == 1


def test_a_very_large_document_is_answered_but_not_kept(parses, monkeypatch) -> None:
    monkeypatch.setattr(rtf_offsets, "CACHE_LIMIT", 10)

    analyze_markdown(DOC)
    analyze_markdown(DOC)
    assert format_at_markdown_offset(DOC, _at("bold", 2)).bold is True

    assert len(parses) == 2
    assert rtf_offsets._analysis is None
    assert rtf_offsets._lines is None
