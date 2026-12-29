"""Test Expansion Here: does typed text arrive intact in this field? (IW-SR-1)

The way a person finds out a program needs pasting, before an expansion
garbles in it: Inkwell types :data:`TEST_SENTENCE` into the focused field,
reads the field back through UI Automation, and says which of four things
happened (:class:`ArrivalVerdict`). On a pass the sentence is taken out again,
so the field is as it was; on anything else what arrived is left there to be
looked at, because erasing text that did not arrive as sent could erase the
person's own.

The sentence mixes what fast typing loses first: capitals, punctuation, a
digit run and a letter most keyboard layouts do not have (which goes as a
Unicode keystroke rather than a key).

Also here, because it is the same promise: :func:`unconfirmed_sentence`, what
an expansion says when its read-back did not find the text, naming the keys
that really copy it (the PRD's first draft said "press F9", and F9 only
repeats a result).

Pure and wx-free.
"""

from __future__ import annotations

from enum import Enum

__all__ = [
    "COPY_UNCONFIRMED_KEY",
    "TEST_SENTENCE",
    "ArrivalVerdict",
    "outcome_sentence",
    "unconfirmed_sentence",
]

#: What Test Expansion Here types. Nothing in it is a trigger, a template
#: token or a word a screen reader would read as symbols.
TEST_SENTENCE = "Inkwell test: Quick brown fox, 12345, café."

#: The in-app key of Edit > Copy Unconfirmed Text, said in the sentences below.
COPY_UNCONFIRMED_KEY = "Ctrl+Shift+C"


class ArrivalVerdict(Enum):
    """What one test found."""

    #: Typed, read back exactly, and taken out again.
    PASSED = "passed"
    #: Typed, and the read-back did not find it as sent.
    FAILED = "failed"
    #: Typed, but the field does not let Inkwell read it, so nobody can tell.
    UNREADABLE = "unreadable"
    #: Nothing was typed; the reason says why.
    NOT_TYPED = "not_typed"


def outcome_sentence(outcome: ArrivalVerdict, reason: str = "") -> str:
    """The one sentence a test says. *reason* is a clause, for NOT_TYPED."""
    if outcome is ArrivalVerdict.PASSED:
        return (
            "Test passed: the test sentence arrived intact, and Inkwell took it out "
            "again. Expansions type correctly here."
        )
    if outcome is ArrivalVerdict.FAILED:
        return (
            "Test failed: the test sentence did not arrive intact, and what arrived "
            "is left in the field for you to check. For this program, turn on Offer a "
            "copy to paste instead of typing, on the Expansion page of Preferences."
        )
    if outcome is ArrivalVerdict.UNREADABLE:
        return (
            "The test sentence was typed, but this field does not let Inkwell read "
            "it back, so Inkwell cannot tell whether it arrived intact. It is left "
            "in the field: check that it reads " + TEST_SENTENCE
        )
    because = reason or "Windows did not accept it"
    return f"Not tested, because {because}."


def unconfirmed_sentence(show_hide_key: str = "", *, pasted: bool = False) -> str:
    """What an expansion whose read-back did not find the text says (IW-SR-1).

    The text is kept for Edit > Copy Unconfirmed Text. Those keys work in
    Inkwell's window, so the sentence names how to get there: the show and
    hide key when one is chosen, otherwise the tray. *pasted* is a paste,
    formatted or plain, that the read-back did not see land (IW-TPL-21).
    """
    route = (
        f"press {show_hide_key} to open Quill Inkwell"
        if show_hide_key.strip()
        else "open Quill Inkwell from the tray"
    )
    return (
        f"The text may not have arrived as {'pasted' if pasted else 'typed'}; check it. "
        "To copy it, "
        f"{route}, then press {COPY_UNCONFIRMED_KEY}."
    )
