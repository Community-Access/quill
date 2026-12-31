"""The line-feed to carriage-return-line-feed offset layer. No window needed."""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from surfaces.offsets import LineMap, normalise, to_native  # noqa: E402


def test_no_line_breaks_is_identity() -> None:
    lines = LineMap("hello")
    assert [lines.to_native(i) for i in range(6)] == list(range(6))
    assert [lines.to_text(i) for i in range(6)] == list(range(6))
    assert lines.line_count == 1 and lines.native_length == 5


def test_each_break_before_a_position_adds_one() -> None:
    text = "ab\ncd\n\nef"
    lines = LineMap(text)
    native = to_native(text)
    assert native == "ab\r\ncd\r\n\r\nef"
    for offset in range(len(text) + 1):
        assert native[: lines.to_native(offset)] == to_native(text[:offset])


def test_round_trip_every_offset() -> None:
    text = "\n\nfirst\nsecond line\n\nlast\n"
    lines = LineMap(text)
    for offset in range(len(text) + 1):
        assert lines.to_text(lines.to_native(offset)) == offset


def test_between_cr_and_lf_maps_to_the_break() -> None:
    lines = LineMap("ab\ncd")
    assert lines.to_text(2) == 2  # before the carriage return
    assert lines.to_text(3) == 2  # between the two: not a caret place
    assert lines.to_text(4) == 3  # start of the second line


def test_out_of_range_is_clamped() -> None:
    lines = LineMap("a\nb")
    assert lines.to_native(-5) == 0 and lines.to_native(99) == 4
    assert lines.to_text(-5) == 0 and lines.to_text(99) == 3


def test_line_and_column() -> None:
    text = "one\n\nthree\n"
    lines = LineMap(text)
    assert lines.line_count == 4
    assert lines.line_column(0) == (0, 0)
    assert lines.line_column(3) == (0, 3)  # on the break: end of line one
    assert lines.line_column(4) == (1, 0)  # the empty line
    assert lines.line_column(5) == (2, 0)
    assert lines.line_column(len(text)) == (3, 0)  # the empty last line
    for offset in range(len(text) + 1):
        assert lines.offset_of(*lines.line_column(offset)) == offset


def test_offset_of_clamps_the_column_to_the_line() -> None:
    lines = LineMap("ab\ncdef")
    assert lines.offset_of(0, 99) == 2
    assert lines.offset_of(1, 99) == 7
    assert lines.offset_of(9, 0) == 3


def test_mixed_line_endings_normalise() -> None:
    assert normalise("a\r\nb\rc\nd") == "a\nb\nc\nd"
    assert to_native("a\r\nb\rc\nd") == "a\r\nb\r\nc\r\nd"


def test_random_texts_agree_with_string_slicing() -> None:
    rng = random.Random(1999)
    for _ in range(200):
        text = "".join(rng.choice("ab \n") for _ in range(rng.randrange(0, 60)))
        lines = LineMap(text)
        native = to_native(text)
        assert lines.native_length == len(native)
        for offset in range(len(text) + 1):
            there = lines.to_native(offset)
            assert native[:there].replace("\r\n", "\n") == text[:offset]
            assert lines.to_text(there) == offset
            line, column = lines.line_column(offset)
            assert text.split("\n")[line][:column] == text[:offset].rsplit("\n", 1)[-1]


def test_one_megabyte_is_fast_enough() -> None:
    import time

    text = ("Line of sample text for a large document.\n" * 25000)[:1_000_000]
    started = time.perf_counter()
    lines = LineMap(text)
    for offset in range(0, len(text), 997):
        assert lines.to_text(lines.to_native(offset)) == offset
    assert time.perf_counter() - started < 2.0
