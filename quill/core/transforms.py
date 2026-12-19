from __future__ import annotations

import re


def to_upper(text: str) -> str:
    return text.upper()


def to_lower(text: str) -> str:
    return text.lower()


#: A run of letters, carried across an apostrophe (straight or curly) that sits
#: between two letters: "don't" and "O’Brien" are one word each.
_TITLE_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


def to_title(text: str) -> str:
    """Title Case: each word's first letter up, the rest down.

    ``str.title()`` starts a new word after *any* non-letter, so it wrote
    "Don'T" and "It'S" (#4714 row 34). An apostrophe between two letters is
    now part of the word; everything else breaks words exactly as before.
    """
    return _TITLE_WORD.sub(lambda m: m.group(0)[:1].title() + m.group(0)[1:].lower(), text)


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
