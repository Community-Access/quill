"""Where a Beacon place's heading is in the text QUILL opens (PRD 8.7)."""

from __future__ import annotations

from quill.core.scribe.headings import heading_line

TEXT = """# Garden Club

Welcome.

## Watering

Early.

## Results

Beans.

# Appendix

## Results

Again.
"""


def test_the_line_of_a_heading_is_one_based() -> None:
    assert heading_line(TEXT, ["Garden Club"]) == 1
    assert heading_line(TEXT, ["Garden Club", "Watering"]) == 5


def test_a_repeated_heading_lands_under_the_right_parent() -> None:
    assert heading_line(TEXT, ["Garden Club", "Results"]) == 9
    assert heading_line(TEXT, ["Appendix", "Results"]) == 15


def test_marks_case_and_spacing_do_not_matter_and_plain_lines_work() -> None:
    assert heading_line("Intro\n\nWATERING   early\nwatering   Early\n", ["watering early"]) == 3


def test_a_missing_heading_or_no_path_is_none() -> None:
    assert heading_line(TEXT, ["Garden Club", "Pruning"]) is None
    assert heading_line(TEXT, []) is None
    assert heading_line("", ["Anything"]) is None
