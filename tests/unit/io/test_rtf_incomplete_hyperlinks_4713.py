"""RTF import and hyperlink fields that are never finished (#4713 row 39).

``quill.io.rtf`` is the reader QUILL and QUILL Lite both open ``.rtf`` files
with. Its hyperlink pass used one regular expression that, for each field
opened and never closed, scanned to the end of the file -- quadratic work on
the thread that opens the document. The scanner in ``quill.io.rtf_links`` does
the same replacement in one pass.
"""

from __future__ import annotations

import re
import time

import pytest

from quill.io.rtf import rtf_to_markdown
from quill.io.rtf_links import MAX_LINK_ADDRESS, replace_hyperlink_fields

# The expression the reader used before, kept here as the reference for what
# a *complete* field must still turn into.
_OLD = re.compile(
    r'\{\\field\{\\\*\\fldinst\s*HYPERLINK\s*"([^"]*)"\s*\}\{\\fldrslt\s*(.*?)\}\}',
    re.DOTALL,
)


def _old(rtf: str) -> str:
    return _OLD.sub(lambda m: f"<{m.group(1)}|{m.group(2)}>", rtf)


def _new(rtf: str) -> str:
    return replace_hyperlink_fields(rtf, lambda address, result: f"<{address}|{result}>")


def _field(address: str, text: str) -> str:
    return '{\\field{\\*\\fldinst HYPERLINK "' + address + '"}{\\fldrslt ' + text + "}}"


COMPLETE = [
    "no fields at all",
    _field("https://example.com", "Example"),
    "before " + _field("https://a.example", "A") + " middle " + _field("https://b.example", "B"),
    _field("https://a.example", "{\\ul\\cf2 underlined}"),
    '{\\field{\\*\\fldinst   HYPERLINK   "https://spaced.example"  }{\\fldrslt   Spaced}}',
    '{\\field{\\*\\fldinst\nHYPERLINK\n"https://lines.example"\n}{\\fldrslt\nLines}}',
    _field("", "empty address"),
    _field("https://x.example", ""),
    # A field that is not a hyperlink, then one that is.
    "{\\field{\\*\\fldinst PAGE}{\\fldrslt 3}} and " + _field("https://c.example", "C"),
    # An unfinished head followed by a complete field.
    '{\\field{\\*\\fldinst HYPERLINK "https://half.example" and '
    + _field("https://d.example", "D"),
    _field("https://a.example", "A") + _field("https://b.example", "B"),
]


@pytest.mark.parametrize("rtf", COMPLETE)
def test_complete_fields_are_replaced_exactly_as_before(rtf: str) -> None:
    assert _new(rtf) == _old(rtf)


def test_a_link_still_reaches_the_document() -> None:
    rtf = "{\\rtf1\\ansi See " + _field("https://example.com/page", "the page") + " now.\\par}"

    assert "[the page](https://example.com/page)" in rtf_to_markdown(rtf)


INCOMPLETE = [
    # No closing quote anywhere.
    '{\\field{\\*\\fldinst HYPERLINK "https://never.example',
    # A quote, but no result group.
    '{\\field{\\*\\fldinst HYPERLINK "https://no-result.example"}',
    # A result group that is never closed.
    '{\\field{\\*\\fldinst HYPERLINK "https://open.example"}{\\fldrslt text with no end',
    # Closed once only.
    '{\\field{\\*\\fldinst HYPERLINK "https://one.example"}{\\fldrslt text}',
]


@pytest.mark.parametrize("fragment", INCOMPLETE)
def test_an_incomplete_field_is_left_as_it_is(fragment: str) -> None:
    rtf = "before " + fragment
    assert _new(rtf) == rtf  # not a link, and nothing is lost or invented


@pytest.mark.parametrize("fragment", INCOMPLETE)
def test_an_incomplete_field_opens_without_an_error(fragment: str) -> None:
    rtf = "{\\rtf1\\ansi Kept text. " + fragment + " \\par}"

    assert "Kept text." in rtf_to_markdown(rtf)


def test_an_address_longer_than_any_real_one_is_not_a_link() -> None:
    rtf = _field("https://x.example/" + "a" * (MAX_LINK_ADDRESS + 1), "Too long")

    assert _new(rtf) == rtf


def _seconds(rtf: str) -> float:
    started = time.perf_counter()
    _new(rtf)
    return time.perf_counter() - started


@pytest.mark.parametrize(
    "unit",
    [
        # Each of these made the old expression scan to the end of the file
        # from every field start.
        '{\\field{\\*\\fldinst HYPERLINK "https://open.example"}{\\fldrslt text ',
        '{\\field{\\*\\fldinst HYPERLINK "',
        "{\\field{\\*\\fldinst HYPERLINK ",
        "{\\field{\\*\\fldinst ",
    ],
)
def test_many_unfinished_fields_cost_time_in_proportion_to_their_number(unit: str) -> None:
    """The bound, stated as work rather than as a wall-clock guess.

    Forty thousand unfinished fields is about two megabytes. The old expression
    needed tens of seconds for a tenth of that; a linear scan needs a fraction
    of a second for all of it, on any machine.
    """
    small = unit * 4_000
    large = unit * 40_000
    assert _new(large) == large

    best_small = min(_seconds(small) for _ in range(3))
    best_large = min(_seconds(large) for _ in range(3))

    assert best_large < 2.0
    # Ten times the input: far less than the hundredfold a quadratic scan costs.
    assert best_large < max(best_small, 0.0005) * 40


def test_a_quote_at_the_very_end_does_not_bring_the_scan_back() -> None:
    """Every field start can see a closing quote a megabyte away. The address
    is bounded, so none of them reads that far."""
    rtf = '{\\field{\\*\\fldinst HYPERLINK "' * 40_000 + '"'

    started = time.perf_counter()
    assert _new(rtf) == rtf
    assert time.perf_counter() - started < 2.0


def test_the_whole_reader_opens_a_file_of_unfinished_fields_promptly() -> None:
    unit = '{\\field{\\*\\fldinst HYPERLINK "https://open.example"}{\\fldrslt t '
    rtf = "{\\rtf1\\ansi Start. " + unit * 3_000 + "\\par}"

    started = time.perf_counter()
    markdown = rtf_to_markdown(rtf)

    assert "Start." in markdown
    assert time.perf_counter() - started < 10.0
