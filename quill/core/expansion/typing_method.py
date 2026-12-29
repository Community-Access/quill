"""Which way Inkwell types, chosen per screen reader and per program (IW-SR-2).

Two methods, both already in the injector:

* :attr:`TypingMethod.KEYS` -- each character as the real key that types it
  on the target's keyboard layout, and Unicode only for a character no key
  types. A screen reader treats it as ordinary typing. JAWS announced every
  Unicode keystroke as a key of its own ("c" after each phrase, 2026-10-12),
  which is why this is the default.
* :attr:`TypingMethod.UNICODE` -- every character as a Unicode keystroke
  (``VK_PACKET``). Independent of the layout, so it cannot type the wrong
  character on a layout the key lookup misreads.

The table starts with KEYS everywhere because that is the only method with a
field result behind it. The test matrix
(``docs/qa/inkwell-screen-reader-test-matrix.md``) records each reader and
program; a cell that fails with KEYS and passes with UNICODE becomes a row in
:data:`PROGRAM_OVERRIDES`, so the fix is one line and a reason. Pure and
wx-free.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = ["PROGRAM_OVERRIDES", "READER_METHODS", "TypingMethod", "typing_method"]


class TypingMethod(StrEnum):
    KEYS = "keys"
    UNICODE = "unicode"


#: The method for each reader ``sr_detect`` names ("none" when none runs).
READER_METHODS: dict[str, TypingMethod] = {
    "JAWS": TypingMethod.KEYS,  # Unicode keystrokes are announced as keys (2026-10-12)
    "NVDA": TypingMethod.KEYS,  # matrix rows N1 and N2 not yet recorded
    "Narrator": TypingMethod.KEYS,  # matrix row R1 not yet recorded
    "none": TypingMethod.KEYS,
}

#: ``(reader, process image name in lower case) -> method``; "*" as the reader
#: matches any. Each row cites the matrix cell that chose it. Empty until a
#: recorded cell fails with the reader's method and passes with the other.
PROGRAM_OVERRIDES: dict[tuple[str, str], TypingMethod] = {}


def typing_method(reader: str, process_name: str = "") -> TypingMethod:
    """The method for *reader* typing into *process_name*."""
    process = process_name.strip().lower()
    if process:
        for key in ((reader, process), ("*", process)):
            if key in PROGRAM_OVERRIDES:
                return PROGRAM_OVERRIDES[key]
    return READER_METHODS.get(reader, TypingMethod.KEYS)
