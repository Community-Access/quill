"""Reduce a long document's chunk summaries until they fit, losing none (#4708 row 11).

``Assistant.transform("summarize", ...)`` summarizes a long document a chunk at
a time and then summarizes those summaries. When the joined summaries were
still longer than one window they used to be cut to it, so the end of every
long enough document was left out without a word. This summarizes them again,
round by round, until they fit; only a round that cannot shrink them (or the
sixth) stops early, and then the note says how much the summary used.
"""

from __future__ import annotations

from collections.abc import Callable

__all__ = ["MAX_ROUNDS", "reduce_summaries"]

#: Six rounds of five-to-one cover far more text than any document.
MAX_ROUNDS = 6


def reduce_summaries(
    pieces: list[str],
    summarize: Callable[[str], str],
    window: int,
    split: Callable[[str, int], list[str]],
) -> tuple[str, str]:
    """Return ``(text, note)``: *pieces* joined and reduced to fit *window*.

    *note* is "" when everything was covered, else a sentence for the person
    saying how much of the section summaries the final summary used.
    """
    combined = "\n\n".join(pieces)
    for _round in range(MAX_ROUNDS):
        if len(combined) <= window:
            return combined, ""
        shorter = "\n\n".join(summarize(part) for part in split(combined, window))
        stuck = len(shorter) >= len(combined)
        combined = shorter
        if stuck:
            break
    if len(combined) <= window:
        return combined, ""
    note = (
        f"The summary used the first {window:,} of {len(combined):,} characters "
        "of section summaries."
    )
    return combined[:window], note
