from __future__ import annotations

import re


def to_upper(text: str) -> str:
    return text.upper()


def to_lower(text: str) -> str:
    return text.lower()


#: A run of letters, carried across an apostrophe (straight or curly) that sits
#: between two letters: "don't" and "O’Brien" are one word each.
_TITLE_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_APOSTROPHE = re.compile(r"(['’])")
#: What follows the apostrophe of a contraction or possessive at a word's end.
_CONTRACTION_SUFFIXES = frozenset({"s", "t", "d", "m", "re", "ve", "ll"})


def _title_piece(piece: str) -> str:
    return piece[:1].title() + piece[1:].lower()


def _title_word(word: str) -> str:
    # ["o", "'", "brien", "'", "s"]: letters and the apostrophes between them.
    parts = _APOSTROPHE.split(word)
    out = [_title_piece(parts[0])]
    for index in range(2, len(parts), 2):
        piece = parts[index]
        last = index == len(parts) - 1
        if last and piece.lower() in _CONTRACTION_SUFFIXES:
            out.append(parts[index - 1] + piece.lower())  # don't, it's, we'll
        else:
            out.append(parts[index - 1] + _title_piece(piece))  # O'Brien, D'Angelo
    return "".join(out)


def to_title(text: str) -> str:
    """Title Case: each word's first letter up, the rest down.

    ``str.title()`` starts a new word after *any* non-letter, so it wrote
    "Don'T" and "It'S" (#4714 row 34). After an apostrophe between two
    letters, a contraction ending (s, t, d, m, re, ve, ll) at the end of the
    word stays lower case; anything else is capitalised as before, so names
    keep theirs: "O'Brien", "D'Angelo".
    """
    return _TITLE_WORD.sub(lambda m: _title_word(m.group(0)), text)


def to_toggle_case(text: str) -> str:
    return text.swapcase()


def to_sentence_case(text: str) -> str:
    lowered = text.lower()
    if not lowered:
        return lowered

    pieces = re.split(r"([.!?]\s+)", lowered)
    transformed: list[str] = []
    for piece in pieces:
        if not piece:
            continue
        if re.fullmatch(r"[.!?]\s+", piece):
            transformed.append(piece)
            continue
        transformed.append(_capitalize_first_alpha(piece))
    return "".join(transformed)


def _capitalize_first_alpha(text: str) -> str:
    for index, char in enumerate(text):
        if char.isalpha():
            return text[:index] + char.upper() + text[index + 1 :]
    return text
