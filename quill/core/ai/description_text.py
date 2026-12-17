"""A picture description as plain words: the one cleaning every AI picture answer gets (#2276).

Vision models answer in Markdown whether or not anybody asked, and some leave
invisible characters behind. In a picture description both are harmful
rather than merely untidy: a screen reader says "star star" for bold markers
and "hash hash" for a heading, a zero-width space leaves a blank braille cell
or stops the reader mid-word, and a bidirectional control can make the text
read in the wrong order. A description is also *kept* -- as alternative text in
an HTML tag, inside a saved picture file, in a results document -- so whatever
the model left in it travels to everyone who meets the picture later.

:func:`clean_description` is applied where the answer arrives, before it is
shown, spoken, copied or saved:

* the shared AI service's ``describe_image`` (Studio, Beacon, Cast, Radio,
  WordPress, the change watch and every other app that asks about a picture),
* :func:`quill.core.ai.vision.describe_image` (the editors' own-key path), and
* :func:`quill.core.ai.reviewed_picture_alt.parse_drafts` (the alternative-text
  review in Scan, Converter, Studio and the Picture Maker).

What it does, in order: decode character references; remove invisible and
direction-control characters (a non-breaking space becomes a space); unwrap a
whole-answer code fence and drop fence lines; reduce Markdown to its words --
heading hashes, emphasis markers, inline code ticks, list bullets, block-quote
markers, links and images kept as their labels, a table as one line per row
with its cells joined by commas and its separator row gone; and tidy the
spacing. The words themselves are never changed or reordered, and paragraphs
stay paragraphs. Ordinary punctuation survives: an asterisk or underscore
inside a word (``file_name``, ``5*3``) is not emphasis and is kept.

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import re

from quill.core.display_text import decode_entities

__all__ = ["clean_description"]

#: Removed outright: zero-width characters, joiners, the word joiner, the
#: combining grapheme joiner, soft hyphen, byte-order mark, and every
#: bidirectional mark, embedding, override and isolate. Spaces that look
#: like spaces become one.
_INVISIBLE = str.maketrans({
    **dict.fromkeys([
        "\u00ad",
        "\u034f",
        "\u061c",
        "\u180e",
        "\u200b",
        "\u200c",
        "\u200d",
        "\u200e",
        "\u200f",
        "\u2060",
        "\u2061",
        "\u2062",
        "\u2063",
        "\u2064",
        "\ufeff",
        *[chr(c) for c in range(0x202A, 0x202F)],
        *[chr(c) for c in range(0x2066, 0x206A)],
    ]),
    **dict.fromkeys(["\u00a0", "\u2007", "\u202f", "\u3000", "\t"], " "),
})

_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+")
_HEADING_TAIL = re.compile(r"\s+#+\s*$")
_QUOTE = re.compile(r"^\s*(?:>\s?)+")
_BULLET = re.compile(r"^(\s*)(?:[-*+\u2022])\s+")
_RULE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")
_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_CODE = re.compile(r"`+([^`]*)`+")
#: Emphasis markers that wrap words: ``**bold**``, ``__bold__``, ``*it*``,
#: ``_it_``, ``~~gone~~``. A marker must touch a non-space on its inner side and
#: must not sit inside a word on its outer side, which is what keeps
#: ``file_name`` and ``5*3*2`` intact.
_EMPHASIS = re.compile(r"(?<![\w*_~])(\*\*\*|\*\*|\*|___|__|_|~~)(?=\S)(.+?)(?<=\S)\1(?![\w*_~])")


def _table_row(line: str) -> str | None:
    stripped = line.strip()
    if stripped.count("|") < 2:
        return None
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    return ", ".join(cell for cell in cells if cell)


def _line(line: str) -> str | None:
    """*line* as words; ``None`` for a line that is only markup (a rule)."""
    if _TABLE_RULE.match(line) and "|" in line:
        return None  # a table's separator row: gone, not a paragraph break
    if _RULE.match(line):
        return ""  # a horizontal rule separates paragraphs
    row = _table_row(line)
    if row is not None:
        line = row
    line = _QUOTE.sub("", line)
    if _HEADING.match(line):
        line = _HEADING_TAIL.sub("", _HEADING.sub("", line))
    line = _BULLET.sub(r"\1", line)
    line = _IMAGE.sub(r"\1", line)
    line = _LINK.sub(r"\1", line)
    line = _CODE.sub(r"\1", line)
    for _ in range(3):  # nested emphasis, such as ***bold italic*** or **_both_**
        unwrapped = _EMPHASIS.sub(r"\2", line)
        if unwrapped == line:
            break
        line = unwrapped
    return " ".join(line.split())


def clean_description(text: object) -> str:
    """*text*, an AI picture answer, as plain words a reader and a file can carry.

    Never raises. An empty or whitespace-only answer comes back as ``""``.
    """
    text = decode_entities(str(text or "")).translate(_INVISIBLE)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line for line in text.split("\n") if not _FENCE.match(line)]
    cleaned = [_line(line) for line in lines]
    paragraphs: list[str] = []
    for line in cleaned:
        if line is None:
            continue
        if line:
            paragraphs.append(line)
        elif paragraphs and paragraphs[-1] != "":
            paragraphs.append("")
    return "\n".join(paragraphs).strip()
