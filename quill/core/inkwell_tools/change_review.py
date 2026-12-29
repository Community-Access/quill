"""Review each change before applying: an AI's rewrite, word by word (IW-WRITE-2).

The AI's version of a selection is compared with the original a word at a
time (spaces and line breaks are kept as they were between the words). Each
place they differ is one :class:`Change` -- a word or a run of words replaced,
added or removed -- and the person accepts or rejects each. :func:`apply`
builds the text with only the accepted ones, so rejecting one change and
accepting the rest puts back exactly that. wx-free.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from difflib import SequenceMatcher

__all__ = ["Change", "Review", "apply", "review"]

_TOKEN = re.compile(r"\s+|[^\s]+")


@dataclass(frozen=True, slots=True)
class Change:
    #: Token ranges in the original and the revision.
    old_start: int
    old_end: int
    new_start: int
    new_end: int
    old: str
    new: str

    def spoken(self) -> str:
        if not self.old.strip():
            return f"Add: {self.new.strip()}"
        if not self.new.strip():
            return f"Remove: {self.old.strip()}"
        return f"Change {self.old.strip()} to {self.new.strip()}"


@dataclass(frozen=True, slots=True)
class Review:
    original: tuple[str, ...]
    revised: tuple[str, ...]
    changes: tuple[Change, ...]


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text)


def review(original: str, revised: str) -> Review:
    """The changes from *original* to *revised*, in reading order."""
    old, new = _tokens(original), _tokens(revised)
    matcher = SequenceMatcher(a=old, b=new, autojunk=False)
    changes: list[Change] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        old_text, new_text = "".join(old[i1:i2]), "".join(new[j1:j2])
        if not old_text.strip() and not new_text.strip():
            continue  # spacing alone is not a change anybody reviews
        changes.append(Change(i1, i2, j1, j2, old_text, new_text))
    return Review(tuple(old), tuple(new), tuple(changes))


def apply(result: Review, accepted: Iterable[int]) -> str:
    """The original with only the changes whose index is in *accepted*."""
    take = set(accepted)
    out: list[str] = []
    position = 0
    for index, change in enumerate(result.changes):
        out.extend(result.original[position : change.old_start])
        if index in take:
            out.extend(result.revised[change.new_start : change.new_end])
        else:
            out.extend(result.original[change.old_start : change.old_end])
        position = change.old_end
    out.extend(result.original[position:])
    return "".join(out)
