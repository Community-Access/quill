"""One access key per letter on a browse row's context menu (#3484).

A playable row's menu is assembled from a dozen optional parts -- chapters,
captions, the YouTube extras, the reminder, the note, the line-up -- and every
part brings its own letters. Rena&me and Re&minder, &Edit Website and Show
Not&es, Speed &Up and Line&up all met on real rows. A duplicate makes Windows
cycle between the pair instead of pressing either, and nothing says so.

The earlier item keeps the key (the menu is in priority order) and the later
one goes without: CLAUDE.md's third GATE-14 remedy, which prefers silence to a
duplicate, because arrows still reach the item and a transport item still shows
its keystroke after the tab.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

__all__ = ["first_claim_wins", "mnemonic"]

_ACCESS_KEY = re.compile(r"&([^&])")


def _key_match(label: str) -> re.Match[str] | None:
    # "&&" is a literal ampersand; blank it out so it is never read as a key.
    return _ACCESS_KEY.search(label.replace("&&", "  "))


def mnemonic(label: str) -> str:
    """The lower-cased access key in *label*, or ``""`` when it has none."""
    match = _key_match(label)
    return match.group(1).lower() if match else ""


def first_claim_wins[A: Any](actions: list[A]) -> list[A]:
    """*actions* with every repeated access key removed from the later item."""
    claimed: set[str] = set()
    result: list[A] = []
    for action in actions:
        match = _key_match(action.label)
        key = match.group(1).lower() if match else ""
        if match and key in claimed:
            at = match.start()
            action = replace(action, label=action.label[:at] + action.label[at + 1 :])
        elif key:
            claimed.add(key)
        result.append(action)
    return result
