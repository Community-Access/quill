"""Finding misspellings in any text surface: next, previous, the list, the live alert.

Moved here from QUILL Lite's spelling mixins on 2026-12-22, when QUILL Scan got
the family's spell checker (wv.md). Lite and Scan both call these, so the two
cannot drift apart: an ignored word is never a stop, "there are none this way"
says how many are the other way, and the as-you-type alert keeps one throttle
and one rule about falling back from a tone to words. What a surface does with
the answer -- selecting a word in a rich edit or in a plain one, which voice
says it -- stays with the surface.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from quill.core.marks import line_column_for_position
from quill.core.spellcheck import (
    Misspelling,
    list_misspellings,
    next_misspelling,
    no_misspelling_message,
    previous_misspelling,
)
from quill.core.spelling.context_menu import IgnoreList
from quill.core.spelling.voicing import LiveAlertPolicy

__all__ = [
    "alert_channels",
    "listed_misspellings",
    "live_alert_due",
    "misspelling_rows",
    "step_misspelling",
]


def step_misspelling(
    text: str,
    caret: int,
    dictionary: set[str],
    ignores: IgnoreList | None,
    *,
    forward: bool,
    filename: str | Path | None = None,
) -> tuple[Misspelling | None, str]:
    """The next (or previous) misspelling from *caret*, and what to say.

    Stepped rather than filtered: an ignored word is not a stop, so the search
    carries on from where that one was instead of announcing "no further
    misspellings" at the first word somebody chose to skip. Bounded by the
    search itself -- each hop starts past the last hit, so a text of nothing but
    ignored words ends rather than loops.

    With no hit the message is the shared count in the other direction
    (:func:`~quill.core.spellcheck.no_misspelling_message`): "No further
    misspellings" alone reads as "your document is clean", which is a lie when
    seven are sitting behind the caret (bad.md S9). With a hit it is
    ``"Misspelling: <word>"``.
    """
    finder = next_misspelling if forward else previous_misspelling
    here = caret
    item = finder(text, here, dictionary, filename=filename)
    while item is not None and ignores is not None and ignores.skips(text, item):
        here = item.end if forward else item.start
        item = finder(text, here, dictionary, filename=filename)
    if item is None:
        return None, no_misspelling_message(
            text, caret, dictionary, ahead=forward, filename=filename
        )
    return item, "Misspelling: " + item.word


def listed_misspellings(
    text: str,
    dictionary: set[str],
    ignores: IgnoreList | None,
    *,
    filename: str | Path | None = None,
) -> list[Misspelling]:
    """Every misspelling in *text*, in order, with the ignored ones left out.

    Left out because a list that offers you the word you just chose to skip is
    a list you have to re-skip on every visit.
    """
    items = list_misspellings(text, dictionary, filename=filename)
    return items if ignores is None else ignores.survivors(text, items)


def misspelling_rows(text: str, items: Sequence[Misspelling]) -> list[tuple[int, str]]:
    """``(index, "word -- line N")`` for a misspelling list a listener arrows through."""
    rows = []
    for index, item in enumerate(items):
        line, _column = line_column_for_position(text, item.start)
        rows.append((index, f"{item.word} -- line {line:,}"))
    return rows


def live_alert_due(
    last: tuple[str, int] | None,
    last_at: float,
    key: tuple[str, int],
    now: float,
    repeat_ms: int,
) -> bool:
    """Whether the as-you-type alert for *key* (word, start) should sound now.

    The same word at the same place inside *repeat_ms* of the last alert is
    silent, so one stubborn proper noun does not become a drum; ``repeat_ms``
    of 0 or less means a word is said once until the caret leaves it.
    """
    if key != last:
        return True
    return repeat_ms > 0 and (now - last_at) * 1000 >= repeat_ms


def alert_channels(policy: LiveAlertPolicy, has_clip: bool) -> tuple[bool, bool]:
    """``(play the tone, say the words)`` for one live alert.

    A tone asked for and not available falls through to the words, never to
    silence: the setting chooses between two kinds of feedback, and the house
    rule (CLAUDE.md, action_feedback) is that it may never choose down to none
    (bad.md S12).
    """
    play = policy.sound and has_clip
    speak = policy.speech or (policy.sound and not has_clip)
    return play, speak
