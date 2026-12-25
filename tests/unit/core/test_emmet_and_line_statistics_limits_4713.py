"""Emmet refuses a runaway expansion; Line Statistics ignores non-numbers (#4713 row 8)."""

from __future__ import annotations

import time

import pytest

from quill.core import emmet
from quill.core.format_ops import compute_line_statistics


@pytest.mark.parametrize(
    "abbreviation",
    [
        "li*99999999",
        "ul*500>li*500>b*500",
        "(li>span)*4000",
        "li*" + "9" * 5000,
        "table>tr*80>td*80",
    ],
)
def test_an_expansion_past_the_limit_is_refused_at_once(abbreviation: str) -> None:
    started = time.perf_counter()

    with pytest.raises(emmet.EmmetSyntaxError, match="more than 5,000 elements"):
        emmet.expand_html_abbreviation(abbreviation)

    assert time.perf_counter() - started < 2.0


def test_an_ordinary_large_table_still_expands() -> None:
    html = emmet.expand_html_abbreviation("table>tr*20>td*10")

    assert html.count("<td>") == 200
    assert html.count("<tr>") == 20


def test_the_limit_itself_is_allowed() -> None:
    html = emmet.expand_html_abbreviation(f"p*{emmet.MAX_EXPANDED_NODES}")

    assert html.count("<p>") == emmet.MAX_EXPANDED_NODES


def test_explaining_a_huge_multiplier_does_not_build_it() -> None:
    # Explain describes the abbreviation as written; it never expands it.
    assert "repeated 5000 times" in emmet.explain_abbreviation("li*5000")


def test_line_statistics_counts_only_finite_numbers() -> None:
    report = compute_line_statistics("1\nnan\ninf\n-Infinity\n3\n1e999\nword\n")

    assert report.splitlines() == [
        "Numeric lines: 2",
        "Total: 4",
        "Average: 2",
        "Median: 2",
        "Mode: 1",
        "Standard deviation: 1.41421",
    ]


def test_line_statistics_with_only_non_finite_lines_finds_none() -> None:
    assert compute_line_statistics("nan\ninf\n") == "No numeric lines were found."
