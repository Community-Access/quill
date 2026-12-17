"""Which lines of a read page are headings (qs.md Part 5, item 5).

Scan's text is plain, so a heading is not marked in it; instead Read > Next
heading (F11) and Previous heading (Shift+F11) move to the lines found here.

A line is a heading when it is short, does not end like a sentence, and either

- stands taller than the page's body lines (1.3 times the usual line height,
  when the reading model gives line positions: RapidOCR, Windows OCR), or
- is written in capitals ("INTRODUCTION", "AMOUNT DUE"), which works with
  every model, Tesseract included.

These are guesses from the picture, so the commands say "heading", never a
level: a reader trusts a level, and a guessed one would mislead.
"""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median

from quill.io.scanning.attempts import ScanRecognitionLine

#: A heading is this many times taller than the page's usual line.
TALLER = 1.3
#: More words than this reads as a sentence, not a heading.
MOST_WORDS = 12
#: Endings that make a line a sentence or a list item rather than a heading.
SENTENCE_ENDS = (".", ",", ";")


def _height(line: ScanRecognitionLine) -> int:
    _left, top, _right, bottom = line.bounds or (0, 0, 0, 0)
    return bottom - top


def _short(text: str) -> bool:
    words = text.split()
    return 0 < len(words) <= MOST_WORDS and not text.endswith(SENTENCE_ENDS)


def _capitals(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 3 and all(c.isupper() for c in letters)


def heading_lines(lines: Sequence[ScanRecognitionLine]) -> list[str]:
    """The text of each line that looks like a heading, in reading order."""
    texts = [line for line in lines if line.text.strip()]
    if len(texts) < 3:
        return []  # a label or a card: nothing to move between
    heights = [_height(line) for line in texts if line.bounds is not None and _height(line) > 0]
    usual = median(heights) if len(heights) >= 3 else 0
    found = []
    for line in texts:
        text = line.text.strip()
        if not _short(text):
            continue
        tall = usual > 0 and line.bounds is not None and _height(line) >= usual * TALLER
        if tall or _capitals(text):
            found.append(text)
    # Every line a "heading" means none of them is: a page of capitals, say.
    return found if len(found) < len(texts) else []


def heading_spans(text: str, lines: Sequence[ScanRecognitionLine]) -> list[tuple[int, int, str]]:
    """(start, end, heading) of each heading found in *text*, in order.

    Searched one after another from where the last was found, so a heading
    that repeats is matched in reading order; one corrected away is left out.
    """
    spans, cursor = [], 0
    for heading in heading_lines(lines):
        found = text.find(heading, cursor)
        if found < 0:
            continue
        spans.append((found, found + len(heading), heading))
        cursor = found + len(heading)
    return spans
