"""The abbreviations a new library starts with.

Moved out of :mod:`quill.core.abbreviations` under GATE-11 (extract, never
rebaseline) when entries gained their per-word and per-program settings;
re-exported from there, so every existing import still works.

wx-free, strict-typed.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.abbreviations import AbbreviationLibrary

_BUILTINS: list[tuple[str, str, str]] = [
    ("afaik", "as far as I know", ""),
    ("afaict", "as far as I can tell", ""),
    ("asap", "as soon as possible", ""),
    ("atm", "at the moment", ""),
    ("btw", "by the way", "Common shorthand"),
    ("fwiw", "for what it's worth", ""),
    ("imo", "in my opinion", ""),
    ("imho", "in my humble opinion", ""),
    ("irl", "in real life", ""),
    ("omw", "on my way", ""),
    ("tbh", "to be honest", ""),
    ("tbc", "to be confirmed", ""),
    ("tbd", "to be determined", ""),
    ("ttyl", "talk to you later", ""),
    ("wrt", "with regard to", ""),
]


def _make_default_library() -> AbbreviationLibrary:
    from quill.core.abbreviations import Abbreviation, AbbreviationLibrary

    return AbbreviationLibrary(
        version=1,
        abbreviations=[
            Abbreviation(
                id=str(uuid.uuid4()),
                abbreviation=abbr,
                expansion=exp,
                description=desc,
            )
            for abbr, exp, desc in _BUILTINS
        ],
    )
