"""Which entry a typed trigger names: several triggers, punctuation, patterns.

One matching rule for QUILL's editor, QUILL Lite and Quill Inkwell (parity
4.7):

* **Several triggers for one entry.** ``Abbreviation.aliases`` adds triggers
  to the main one, so ``addr`` and ``myaddr`` both type the address.
* **Triggers with punctuation in them.** ``:sig``, ``e.g`` or ``;date`` work
  everywhere, including system-wide, where the typed buffer used to be cut at
  every punctuation mark so such a trigger could never be seen whole. A
  trigger is now compared against the end of what was typed, and must start
  at a word boundary: the start, a space, or -- for a trigger that is a plain
  word -- whatever the caller already counts as one.
* **Pattern triggers** (``Abbreviation.pattern``). The trigger is a regular
  expression matched against the end of what was typed: ``;(\\d+)tsp`` turns
  ";3tsp" into "3 teaspoons" with ``${capture:1} teaspoons``. Advanced, so it
  is checked last, after every plain trigger.

The longest plain trigger wins, so "addr" is never shadowed by "ad". A
trigger starts at a word boundary unless its entry fires **anywhere in a word**
(``Abbreviation.anywhere``, IW-TPL-18), and :func:`sharing_trigger` lists every
entry one typed trigger names, for the chooser (IW-TPL-17).

Pure and wx-free.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol

CAPTURE_TOKEN = re.compile(r"\$\{capture:\s*(\d{1,2})\s*\}")

#: The longest pattern accepted; past this it is not a trigger.
MAX_PATTERN_CHARS = 200


class TriggerEntry(Protocol):
    """What matching needs from an entry (an :class:`Abbreviation`)."""

    abbreviation: str
    case_sensitive: bool

    @property
    def aliases(self) -> tuple[str, ...]: ...

    @property
    def pattern(self) -> bool: ...


@dataclass(frozen=True, slots=True)
class TriggerHit:
    """Where a trigger was found at the end of the typed text."""

    entry: object
    #: Index in the typed text where the trigger starts.
    start: int
    #: The trigger exactly as it was typed.
    typed: str
    #: A pattern trigger's captured groups, in order.
    captures: tuple[str, ...] = ()


def literal_triggers(entry: TriggerEntry) -> tuple[str, ...]:
    """Every plain trigger an entry answers to, main one first."""
    if getattr(entry, "pattern", False):
        return ()
    found: list[str] = []
    for trigger in (entry.abbreviation, *getattr(entry, "aliases", ())):
        if trigger and trigger not in found:
            found.append(trigger)
    return tuple(found)


def all_triggers(entry: TriggerEntry) -> tuple[str, ...]:
    """Every trigger, plain or pattern, for conflict checks and the manager."""
    if getattr(entry, "pattern", False):
        return (entry.abbreviation,) if entry.abbreviation else ()
    return literal_triggers(entry)


@functools.lru_cache(maxsize=256)
def compile_pattern(pattern: str, case_sensitive: bool) -> re.Pattern[str] | None:
    """The compiled pattern anchored at the end, or None when it is invalid."""
    if not pattern or len(pattern) > MAX_PATTERN_CHARS:
        return None
    try:
        return re.compile(f"(?:{pattern})\\Z", 0 if case_sensitive else re.IGNORECASE)
    except re.error:
        return None


def pattern_problem(pattern: str) -> str:
    """Why *pattern* cannot be a pattern trigger, or ``""``."""
    if not pattern:
        return "a pattern trigger needs a pattern"
    if len(pattern) > MAX_PATTERN_CHARS:
        return f"a pattern trigger can be at most {MAX_PATTERN_CHARS} characters"
    try:
        compiled = re.compile(pattern)
    except re.error as error:
        return f"the pattern cannot be read: {error}"
    if compiled.match(""):
        return "the pattern matches nothing at all, so it would fire everywhere"
    return ""


def _starts_cleanly(
    text: str, start: int, trigger: str, is_boundary: Callable[[str], bool]
) -> bool:
    if start == 0:
        return True
    before = text[start - 1]
    if before.isspace():
        return True
    if trigger[:1].isalnum():
        return is_boundary(before)
    # A trigger that starts with punctuation (":sig") is a word of its own:
    # it may follow anything that is not part of a word.
    return not before.isalnum()


def _anywhere(entry: TriggerEntry) -> bool:
    """Whether *entry* may fire at the end of a longer word (IW-TPL-18)."""
    return bool(getattr(entry, "anywhere", False))


def _same(typed: str, trigger: str, case_sensitive: bool) -> bool:
    return typed == trigger if case_sensitive else typed.casefold() == trigger.casefold()


def find_trigger(
    typed: str,
    entries: Iterable[TriggerEntry],
    *,
    is_boundary: Callable[[str], bool],
    accepts: Callable[[TriggerEntry], bool] | None = None,
) -> TriggerHit | None:
    """The entry whose trigger *typed* ends with, longest plain trigger first.

    *typed* is everything before the trigger character. *is_boundary* says
    which characters end a word for a plain-word trigger -- QUILL's editor
    counts only spaces, system-wide expansion counts punctuation too, and each
    keeps its own rule. *accepts* filters entries (enabled, right program,
    right trigger character) before anything is compared.
    """
    candidates: list[tuple[str, TriggerEntry]] = []
    patterns: list[TriggerEntry] = []
    for entry in entries:
        if accepts is not None and not accepts(entry):
            continue
        if getattr(entry, "pattern", False):
            patterns.append(entry)
            continue
        candidates.extend((trigger, entry) for trigger in literal_triggers(entry))
    candidates.sort(key=lambda row: len(row[0]), reverse=True)
    for trigger, entry in candidates:
        if len(trigger) > len(typed):
            continue
        start = len(typed) - len(trigger)
        if not _same(typed[start:], trigger, entry.case_sensitive):
            continue
        if not _anywhere(entry) and not _starts_cleanly(typed, start, trigger, is_boundary):
            continue
        return TriggerHit(entry, start, typed[start:])
    for entry in patterns:
        compiled = compile_pattern(entry.abbreviation, entry.case_sensitive)
        if compiled is None:
            continue
        match = compiled.search(typed)
        if match is None or match.start() == match.end():
            continue
        if not _anywhere(entry) and not _starts_cleanly(
            typed, match.start(), match.group(0), is_boundary
        ):
            continue
        captures = tuple(group or "" for group in match.groups())
        return TriggerHit(entry, match.start(), match.group(0), captures)
    return None


def sharing_trigger(
    hit: TriggerHit,
    entries: Iterable[TriggerEntry],
    *,
    accepts: Callable[[TriggerEntry], bool] | None = None,
) -> list[TriggerEntry]:
    """Every entry whose plain trigger is what *hit* typed, *hit*'s own first.

    One trigger may belong to several entries ("sig" for work and for home);
    the chooser lists them all (IW-TPL-17). A pattern hit names one entry only.
    """
    found: list[TriggerEntry] = [hit.entry]  # type: ignore[list-item]
    if getattr(hit.entry, "pattern", False):
        return found
    for entry in entries:
        if entry is hit.entry or entry in found:
            continue
        if accepts is not None and not accepts(entry):
            continue
        if any(_same(hit.typed, t, entry.case_sensitive) for t in literal_triggers(entry)):
            found.append(entry)
    return found


def apply_captures(text: str, captures: Sequence[str]) -> str:
    """``${capture:1}`` and friends filled from a pattern trigger's groups.

    ``${capture:0}`` is not offered: the whole trigger is what is being
    replaced, so typing it back would only undo the expansion.
    """
    if "${capture" not in text:
        return text

    def _one(match: re.Match[str]) -> str:
        index = int(match.group(1))
        return captures[index - 1] if 1 <= index <= len(captures) else ""

    return CAPTURE_TOKEN.sub(_one, text)


def trigger_conflicts(entries: Iterable[TriggerEntry]) -> dict[str, list[TriggerEntry]]:
    """Plain triggers shared by more than one entry, by folded trigger."""
    seen: dict[str, list[TriggerEntry]] = {}
    for entry in entries:
        for trigger in literal_triggers(entry):
            bucket = seen.setdefault(trigger.casefold(), [])
            if entry not in bucket:
                bucket.append(entry)
    return {trigger: found for trigger, found in seen.items() if len(found) > 1}
