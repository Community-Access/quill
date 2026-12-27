"""The family's one Markdown-to-plain-text converter for notes boxes.

``quill.core.text_utils.strip_md_to_plain`` turns release notes, update notes
and news into the plain text a ``TextCtrl`` shows, because a screen reader reads
every ``#``, ``*`` and ``-`` in the box aloud. Every rule of the 2026-12-26
contract has a case here, including the setext headings Quill Weather's notes
use, and ``markdown_markers`` -- the publishing gate's half -- is held to the
converter's output.
"""

from __future__ import annotations

import pytest

from quill.core.text_utils import markdown_markers, plain_notes, strip_md_to_plain


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("# Title\nBody.", "Title\n\nBody."),
        ("### Deep heading ###\n\nBody.", "Deep heading\n\nBody."),
        ("Before.\n## Middle\nAfter.", "Before.\n\nMiddle\n\nAfter."),
        # setext, as Weather writes them
        (
            "What's new since 3.2.1\n----------------------\n\n- One.",
            "What's new since 3.2.1\n\n- One.",
        ),
        ("Quill Weather 3.2\n=================\nBody.", "Quill Weather 3.2\n\nBody."),
    ],
)
def test_headings_are_their_own_line_with_a_blank_line_around(source: str, expected: str) -> None:
    assert strip_md_to_plain(source) == expected


def test_a_rule_after_a_blank_line_is_not_a_heading() -> None:
    assert strip_md_to_plain("One.\n\n---\n\nTwo.") == "One.\n\nTwo."


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("**bold** and *italic* and _under_", "bold and italic and under"),
        ("Run `QuillLite-Setup-1.1.2.exe` now.", "Run QuillLite-Setup-1.1.2.exe now."),
        ("***both*** and ~~gone~~", "both and gone"),
        ("snake_case_name and __init__ stay", "snake_case_name and __init__ stay"),
        ("A note cut short **mid-bold", "A note cut short mid-bold"),
        ("Ctrl+B wraps `**` in Markdown.", "Ctrl+B wraps ** in Markdown."),
        (r"Escaped \*stars\* stay", "Escaped *stars* stay"),
    ],
)
def test_inline_markers_are_removed(source: str, expected: str) -> None:
    assert strip_md_to_plain(source) == expected


def test_list_items_become_dash_items_nested_by_two_spaces() -> None:
    source = "* one\n+ two\n    - nested\n        - deeper\n- three"
    assert strip_md_to_plain(source) == "- one\n- two\n  - nested\n    - deeper\n- three"


def test_an_ordered_item_keeps_its_number() -> None:
    assert strip_md_to_plain("1) first\n2. second") == "1. first\n2. second"


def test_a_wrapped_list_item_is_one_line() -> None:
    source = "- Recent Rain works again. In\n  3.2.1, it said nothing.\n\n- Radar is right."
    assert strip_md_to_plain(source) == (
        "- Recent Rain works again. In 3.2.1, it said nothing.\n\n- Radar is right."
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("See [the guide](https://example.com/g).", "See the guide (https://example.com/g)."),
        ("[https://example.com](https://example.com/)", "https://example.com"),
        ("[example.com](https://www.example.com)", "example.com"),
        ("Go <https://example.com> now", "Go https://example.com now"),
        ("[@bot[bot]](https://github.com/apps/x)", "@bot[bot] (https://github.com/apps/x)"),
        ("Jump [up](#top).", "Jump up."),
    ],
)
def test_links_become_text_and_url(source: str, expected: str) -> None:
    assert strip_md_to_plain(source) == expected


def test_images_become_their_alt_text_or_go() -> None:
    assert strip_md_to_plain("![The main window](shot.png) and ![](x.png) end") == (
        "The main window and end"
    )


def test_html_is_stripped_and_entities_unescaped() -> None:
    source = (
        '<p>Fish &amp; chips <b>now</b></p><img alt="Logo" src="l.png"> '
        '<a href="https://example.com">site</a><br>Press <Enter> to go.'
    )
    assert strip_md_to_plain(source) == (
        "Fish & chips now\n\nLogo site (https://example.com)\nPress <Enter> to go."
    )


def test_line_endings_and_blank_runs_are_normalised() -> None:
    assert strip_md_to_plain("## A\r\n\r\n\r\n\r\nB\rC") == "A\n\nB C"


def test_wrapped_paragraph_lines_are_joined_and_hard_breaks_kept() -> None:
    source = "One sentence\nwrapped twice\nhere.\n\nInstalled: 1  \nLatest: 2"
    assert strip_md_to_plain(source) == (
        "One sentence wrapped twice here.\n\nInstalled: 1\nLatest: 2"
    )


def test_blockquotes_tables_and_code_blocks() -> None:
    source = (
        "> Quoted\n> line.\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```\nx = 1\ny = 2\n```\nAfter."
    )
    assert strip_md_to_plain(source) == (
        "Quoted line.\n\n- A, B\n- 1, 2\n\n    x = 1\n    y = 2\n\nAfter."
    )


def test_unicode_survives() -> None:
    assert strip_md_to_plain("## QUILL Lite 1.1.2 — Tools ▸ AI") == (
        "QUILL Lite 1.1.2 — Tools ▸ AI"
    )


REAL_NOTES = (
    "# QuillVille 1.0 Release Notes\n\n*Version 1.0.0 was released on 24 December 2026;"
    " build 2 followed the same\nday.*\n\n## Build 3: Perspective Meetings\n\nIf you chose"
    " portable copies, build 2 could not\ninstall it: see [the guide](https://x.org/g).\n\n"
    "- **Install** works.\n  It is checked.\n- `F5` refreshes.\n",
    "What's new since 3.2.1\n----------------------\n\n- Recent Rain works again. In\n"
    "  3.2.1 it did not.\n\n- Radar is right.\n",
    "## QUILL Lite 1.1.2 — your plan\r\n\r\n*Released September 30, 2026.*\r\n\r\n"
    "**1.1.2 fixes it.** Choosing it\r\nclosed QUILL Lite.\r\n\r\n---\r\n\r\n## AI help\r\n",
)


@pytest.mark.parametrize("source", REAL_NOTES)
def test_real_notes_come_out_plain_and_stay_put(source: str) -> None:
    out = strip_md_to_plain(source)
    assert markdown_markers(source)
    assert markdown_markers(out) == []
    assert strip_md_to_plain(out) == out
    assert plain_notes(out) == out


def test_the_quillville_notes_read_as_sentences() -> None:
    assert strip_md_to_plain(REAL_NOTES[0]).splitlines()[:5] == [
        "QuillVille 1.0 Release Notes",
        "",
        "Version 1.0.0 was released on 24 December 2026; build 2 followed the same day.",
        "",
        "Build 3: Perspective Meetings",
    ]


def test_plain_text_is_left_exactly_as_it_is() -> None:
    text = "Quill Weather 3.2.1 improves Recent Rain.\n\nTo get it, press F5."
    assert strip_md_to_plain(text) == text
    assert plain_notes("  " + text + "\n") == text


@pytest.mark.parametrize(
    ("text", "marker"),
    [
        ("a\r\nb", "carriage return"),
        ("bad � dash", "U+FFFD"),
        ("# Heading", "# heading"),
        ("Title\n-----", "underline"),
        ("**bold**", "bold"),
        ("an *emphasis* word", "emphasis"),
        ("`code`", "code"),
        ("[a](b)", "link"),
        ("* item", "list marker"),
        ("<b>x</b>", "HTML"),
    ],
)
def test_markdown_markers_names_each_kind(text: str, marker: str) -> None:
    assert any(marker in found for found in markdown_markers(text))


def test_markdown_markers_passes_plain_text() -> None:
    assert markdown_markers("- A list item, #5 in line, 2 * 3, and <Enter>.") == []
