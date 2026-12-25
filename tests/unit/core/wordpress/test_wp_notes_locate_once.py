"""Finding notes reads each top-level block once (#4713 row 32).

``locate`` asked ``block_at`` for every span. For a nested span that converts
(Markdown) or parses (block markup) the whole top-level block again, so a
group holding forty paragraphs was read forty-one times.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress import block_notes as bn
from quill.core.wordpress import block_spans as bs

MARKDOWN = (
    "Intro paragraph.\n\n"
    "::: columns\n"
    "::: column\n"
    "Morning sessions run from nine.\n\n"
    "Bring a cup.\n"
    "::: column\n"
    "Evening sessions run from six.\n"
    "::: end columns\n\n"
    "- tea\n- cake\n\n"
    "::: block core/paragraph island-1\n"
)
ISLANDS = {
    "island-1": (
        '<!-- wp:paragraph {"metadata":{"noteId":12}} -->\n<p>Hi</p>\n<!-- /wp:paragraph -->'
    )
}

_NOTED = '<!-- wp:paragraph {"metadata":{"noteId":7}} -->\n<p>Deep.</p>\n<!-- /wp:paragraph -->'
HTML = (
    "<!-- wp:paragraph -->\n<p>First.</p>\n<!-- /wp:paragraph -->\n\n"
    '<!-- wp:group -->\n<div class="wp-block-group">'
    "<!-- wp:paragraph -->\n<p>One.</p>\n<!-- /wp:paragraph -->\n\n"
    '<!-- wp:group -->\n<div class="wp-block-group">'
    f"{_NOTED}"
    "</div>\n<!-- /wp:group -->"
    "</div>\n<!-- /wp:group -->\n"
)


def _note(ident: int) -> bn.Note:
    return bn.Note(ident, 0, "Ada", "2026-01-01T00:00:00", "Words", "approve")


@pytest.mark.parametrize(
    ("text", "fmt", "islands"),
    [(MARKDOWN, "markdown", ISLANDS), (HTML, "html", None)],
)
def test_blocks_for_answers_exactly_as_block_at(text: str, fmt: str, islands: Any) -> None:
    spans = bs.spans_for(text, fmt)
    assert any(s.parent is not None for s in spans)
    assert bs.blocks_for(text, fmt, spans, islands) == [
        bs.block_at(text, fmt, spans, index, islands) for index in range(len(spans))
    ]


def test_locate_converts_each_top_level_markdown_block_once(monkeypatch: Any) -> None:
    spans = bs.markdown_spans(MARKDOWN)
    top_level = sum(1 for s in spans if s.parent is None)
    assert len(spans) > top_level  # the columns hold nested blocks
    calls: list[str] = []
    real = bs.convert_markdown

    def counted(text: str, islands: Any = None) -> Any:
        calls.append(text)
        return real(text, islands)

    monkeypatch.setattr(bs, "convert_markdown", counted)
    thread = bn.Thread(_note(12))
    bn.locate(MARKDOWN, "markdown", [thread], ISLANDS)
    assert len(calls) == top_level
    assert thread.span is not None and thread.place == "the fifth paragraph"


def test_locate_parses_each_top_level_html_block_once(monkeypatch: Any) -> None:
    calls: list[str] = []
    real = bs.parse

    def counted(text: str) -> Any:
        calls.append(text)
        return real(text)

    thread = bn.Thread(_note(7))
    spans = bs.html_spans(HTML)
    monkeypatch.setattr(bs, "parse", counted)
    bn.locate(HTML, "html", [thread])
    # One parse of the whole text for the spans, then one per top-level block.
    assert len(calls) == 1 + sum(1 for s in spans if s.parent is None)
    assert thread.span == len(spans) - 1
    assert thread.place == "the third paragraph"


def test_a_note_on_a_block_that_is_gone_has_no_place() -> None:
    thread = bn.Thread(_note(99))
    bn.locate(MARKDOWN, "markdown", [thread], ISLANDS)
    assert thread.span is None and thread.place == ""
