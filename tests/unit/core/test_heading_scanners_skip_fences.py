"""Heading scanners ignore fenced code (#3056).

A ``# install deps`` comment inside a ```bash fence is not a heading. Before
this, Insert Table of Contents linked it, check_heading_structure warned about
it, and Next/Previous Heading stopped on it -- while the section tools, which
were fence-aware, disagreed with all three.
"""

from __future__ import annotations

from quill.core.markdown_extensions import (
    check_heading_structure,
    extract_headings,
    generate_toc,
    insert_toc,
)
from quill.core.markdown_fences import fenced_lines
from quill.core.navigation import next_heading_start, previous_heading_start

README = (
    "# Project\n"
    "\n"
    "```bash\n"
    "# install deps\n"
    "### deep comment\n"
    "[TOC]\n"
    "```\n"
    "\n"
    "## Usage\n"
    "\n"
    "~~~~\n"
    "# still code\n"
    "~~~\n"
    "# still code after a short closer\n"
    "~~~~\n"
    "\n"
    "## Usage\n"
)


def test_extract_headings_skips_fenced_lines() -> None:
    titles = [heading.title for heading in extract_headings(README)]
    assert titles == ["Project", "Usage", "Usage"]
    assert [heading.slug for heading in extract_headings(README)] == [
        "project",
        "usage",
        "usage-2",
    ]


def test_toc_has_no_bogus_links() -> None:
    toc = generate_toc(README)
    assert "install" not in toc
    assert "still code" not in toc


def test_heading_check_raises_no_false_skip() -> None:
    assert check_heading_structure(README) == []


def test_toc_marker_inside_a_fence_is_left_alone() -> None:
    updated, count = insert_toc(README)
    assert count == 3
    assert "```bash\n# install deps\n### deep comment\n[TOC]\n```" in updated


def test_next_and_previous_heading_skip_fenced_comments() -> None:
    starts = []
    cursor = -1
    while (found := next_heading_start(README, cursor, "markdown")) is not None:
        starts.append(found)
        cursor = found
    assert [README[start : README.index("\n", start)] for start in starts] == [
        "# Project",
        "## Usage",
        "## Usage",
    ]
    assert previous_heading_start(README, starts[2], "markdown") == starts[1]


def test_a_bare_hash_line_is_not_a_heading_start() -> None:
    text = "intro\n#\nTitle on the next line\n"
    assert next_heading_start(text, -1, "markdown") is None


def test_fenced_lines_follows_commonmark_closers() -> None:
    lines = ["```py", "x", "``` not a closer", "````", "after"]
    # An info string means it is not a closer; a longer run of the same char is.
    assert fenced_lines(lines) == [True, True, True, True, False]
    assert fenced_lines(["~~~", "a", "```", "b", "~~~", "c"]) == [
        True,
        True,
        True,
        True,
        True,
        False,
    ]
