"""Change case and count, on the text selected in any program (IW-SPELL-7, IW-SPELL-8).

The same rules QUILL's editor uses -- :mod:`quill.core.transforms` for case and
:mod:`quill.core.metrics` for the counts -- so a selection gives the same answer
in Inkwell as in QUILL. wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable

from quill.core import transforms
from quill.core.metrics import compute_document_stats, count_paragraphs

__all__ = ["CASE_MODES", "change_case", "count_sentence"]

#: Each case, in the order the chooser lists it: (id, what the row says, rule).
CASE_MODES: tuple[tuple[str, str, Callable[[str], str]], ...] = (
    ("upper", "UPPERCASE", transforms.to_upper),
    ("lower", "lowercase", transforms.to_lower),
    ("title", "Title Case", transforms.to_title),
    ("sentence", "Sentence case", transforms.to_sentence_case),
)


def change_case(text: str, mode: str) -> str:
    """*text* in case *mode* ("upper", "lower", "title" or "sentence")."""
    for mode_id, _label, rule in CASE_MODES:
        if mode_id == mode:
            return rule(text)
    raise ValueError(f"unknown case {mode!r}")


def _plural(count: int, one: str, many: str) -> str:
    return f"{count:,} {one if count == 1 else many}"


def count_sentence(text: str) -> str:
    """Words, characters, lines and paragraphs of *text*, as one spoken sentence.

    The words, lines and characters are QUILL's Word Count; the paragraphs are
    QUILL's Document Statistics, so the two agree for the same text.
    """
    stats = compute_document_stats(text)
    paragraphs = count_paragraphs(text)
    return (
        f"Selection: {_plural(stats.words, 'word', 'words')}, "
        f"{_plural(stats.characters, 'character', 'characters')}, "
        f"{_plural(stats.lines, 'line', 'lines')}, "
        f"{_plural(paragraphs, 'paragraph', 'paragraphs')}."
    )
