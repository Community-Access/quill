"""The symbols and emoji picker's search (IW-SPELL-6).

Every Unicode emoji (from QUILL's emoji catalogue, :mod:`quill.core.emoji_data`)
and every symbol and accented letter in the blocks people reach for -- arrows,
currency, maths, punctuation, check marks, letters with accents -- found by
its spoken name. Each row says its name, because a screen reader reads many of
these as nothing, a question mark, or several pieces: an emoji built from
several characters says so, so a listener knows why theirs reads it strangely.

wx-free and strict-typed.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache

__all__ = ["SymbolRow", "row_for", "search_symbols"]

#: The blocks searched besides the emoji catalogue: (first, last) code points.
_BLOCKS: tuple[tuple[int, int], ...] = (
    (0x00A1, 0x00FF),  # Latin-1: accented letters, ©, °, ½
    (0x0100, 0x024F),  # Latin Extended-A and B
    (0x2010, 0x205E),  # General Punctuation: dashes, quotes, bullets
    (0x20A0, 0x20C0),  # Currency
    (0x2100, 0x214F),  # Letterlike: ™, ℃, №
    (0x2150, 0x218B),  # Number forms: fractions, Roman numerals
    (0x2190, 0x21FF),  # Arrows
    (0x2200, 0x22FF),  # Mathematical operators
    (0x2300, 0x23FF),  # Miscellaneous technical
    (0x25A0, 0x25FF),  # Geometric shapes
    (0x2600, 0x26FF),  # Miscellaneous symbols
    (0x2700, 0x27BF),  # Dingbats: ✓ check mark, ✗ ballot x
)

_LIMIT = 200
_JOINERS = frozenset("‍️︎")


@dataclass(frozen=True, slots=True)
class SymbolRow:
    char: str
    name: str
    #: Built from several characters: a screen reader may read it in pieces.
    sequence: bool = False

    def spoken(self) -> str:
        note = ", made of several characters" if self.sequence else ""
        return f"{self.char} {self.name}{note}"


def _plain_name(char: str) -> str:
    try:
        name = unicodedata.name(char)
    except ValueError:
        return ""
    return name[:1] + name[1:].lower()


@lru_cache(maxsize=1)
def _block_rows() -> tuple[SymbolRow, ...]:
    rows: list[SymbolRow] = []
    for first, last in _BLOCKS:
        for point in range(first, last + 1):
            char = chr(point)
            name = _plain_name(char)
            if name and unicodedata.category(char) not in {"Cc", "Cf", "Zs"}:
                rows.append(SymbolRow(char, name))
    return tuple(rows)


def _is_sequence(char: str) -> bool:
    return len([c for c in char if c not in _JOINERS]) > 1 or "‍" in char


def row_for(char: str) -> SymbolRow:
    """The row for *char*, named from the emoji catalogue or Unicode."""
    from quill.core import emoji_data

    entry = emoji_data.entry_by_char(char) if emoji_data.is_available() else None
    if entry is not None:
        return SymbolRow(entry.char, entry.name, _is_sequence(entry.char))
    name = _plain_name(char[:1]) if len(char) == 1 else ""
    return SymbolRow(char, name or "no name", _is_sequence(char))


def rows_for(chars: Iterable[str]) -> list[SymbolRow]:
    return [row_for(c) for c in chars if c]


def search_symbols(query: str, *, limit: int = _LIMIT) -> list[SymbolRow]:
    """Emoji first, then symbols and letters, whose names hold every word of *query*."""
    from quill.core import emoji_data

    words = query.casefold().split()
    if not words:
        return []
    found: list[SymbolRow] = []
    seen: set[str] = set()
    if emoji_data.is_available():
        for entry in emoji_data.search(query):
            if entry.char not in seen:
                seen.add(entry.char)
                found.append(SymbolRow(entry.char, entry.name, _is_sequence(entry.char)))
    for row in _block_rows():
        name = row.name.casefold()
        if row.char not in seen and all(word in name for word in words):
            seen.add(row.char)
            found.append(row)
    wanted = " ".join(words)
    # The symbol named exactly what was typed first, then names starting with it.
    found.sort(
        key=lambda r: (r.name.casefold() != wanted, not r.name.casefold().startswith(wanted))
    )
    return found[:limit]
