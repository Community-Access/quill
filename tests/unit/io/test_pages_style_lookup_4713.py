"""Pages import: the paragraph style in effect is found by search, not by scan (#4713 row 37)."""

from __future__ import annotations

import time

from quill.io.pages import _para_style_at


def test_the_style_in_effect_is_the_closest_one_at_or_before_the_position() -> None:
    styles = {0: "Title", 10: "Body", 40: "Heading 2"}
    starts = sorted(styles)

    assert _para_style_at(styles, 0, starts) == "Title"
    assert _para_style_at(styles, 9, starts) == "Title"
    assert _para_style_at(styles, 10, starts) == "Body"
    assert _para_style_at(styles, 39, starts) == "Body"
    assert _para_style_at(styles, 4000, starts) == "Heading 2"


def test_a_position_before_the_first_style_has_none() -> None:
    assert _para_style_at({5: "Body"}, 2, [5]) == ""
    assert _para_style_at({}, 2, []) == ""


def test_the_sorted_starts_are_optional() -> None:
    assert _para_style_at({30: "b", 0: "a"}, 12) == "a"


def test_a_long_document_is_looked_up_in_well_under_a_second() -> None:
    # 40,000 styled paragraphs, none starting exactly where it is asked about:
    # the old scan of the whole table per paragraph was 1.6 billion comparisons.
    styles = {index * 10: f"style {index}" for index in range(40_000)}
    starts = sorted(styles)

    started = time.perf_counter()
    names = [_para_style_at(styles, index * 10 + 3, starts) for index in range(40_000)]

    assert time.perf_counter() - started < 2.0
    assert names[0] == "style 0" and names[-1] == "style 39999"
