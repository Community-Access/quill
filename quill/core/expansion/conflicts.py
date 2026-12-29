"""Trigger conflicts, said in words (IW-ORG-4, IW-TPL-16).

Other expanders show a clash as a colour. Inkwell says it: "sig is also the
start of sig2 in the Work group". Two kinds are found, across every trigger an
entry answers to -- its main one and each extra trigger (alias):

* **the same trigger** on two entries, which leaves the choice to whichever
  the matcher reaches first (or, with several, to a short list);
* **a trigger that is the start of another**, which is harmless while both are
  whole-word triggers but means the shorter one fires first in an entry set to
  expand immediately or anywhere in a word, and is usually a typing slip.

A pattern trigger is compared with nothing: what it matches cannot be read off
its text. AutoCorrect corrections share the file but are not abbreviations, so
they are left out on both sides.

:func:`entry_conflicts` is what the edit window says on save, for one entry
against the rest; :func:`library_conflicts` is the whole library's list, for
the Groups window.

The fourth kind is **a trigger in a subscribed library** (IW-LIB-6):
:func:`subscribed_conflicts` says, for an entry of yours being saved, which
library it overrides or overlaps ("sig is also the trigger of an entry in the
Help desk replies library, and yours is the one that expands");
:func:`incoming_conflicts` says, for a library being subscribed or updated,
which of its triggers are already answered ahead of it. Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

__all__ = [
    "entry_conflicts",
    "incoming_conflicts",
    "library_conflicts",
    "plain_triggers",
    "subscribed_conflicts",
]

_AUTOCORRECT = "AutoCorrect"


def plain_triggers(entry: Any) -> list[str]:
    """Every literal trigger *entry* answers to, main one first; none for a pattern."""
    if getattr(entry, "pattern", False):
        found: list[str] = []
    else:
        found = [str(getattr(entry, "abbreviation", "") or "").strip()]
    found.extend(str(alias).strip() for alias in getattr(entry, "aliases", ()) or ())
    unique: list[str] = []
    for trigger in found:
        if trigger and trigger.casefold() not in {t.casefold() for t in unique}:
            unique.append(trigger)
    return unique


def _where(entry: Any) -> str:
    group = str(getattr(entry, "category", "") or "")
    return f" in the {group} group" if group else ""


def _name(entry: Any) -> str:
    return str(getattr(entry, "abbreviation", "") or "")


def _counted(entry: Any) -> bool:
    return str(getattr(entry, "category", "") or "") != _AUTOCORRECT


def _pair_sentences(mine: Sequence[str], other: Any, where: str | None = None) -> list[str]:
    said: list[str] = []
    theirs = plain_triggers(other)
    place = _where(other) if where is None else where
    for trigger in mine:
        folded = trigger.casefold()
        for their in theirs:
            other_folded = their.casefold()
            if other_folded == folded:
                owner = _name(other)
                if owner.casefold() == folded:
                    what = "the trigger of another abbreviation"
                else:
                    what = f"an extra trigger of {owner}"
                said.append(f"{trigger} is also {what}{place}")
            elif other_folded.startswith(folded):
                said.append(f"{trigger} is also the start of {their}{place}")
            elif folded.startswith(other_folded):
                said.append(f"{trigger} starts with {their}, another abbreviation{place}")
    return said


def entry_conflicts(entry: Any, others: Iterable[Any]) -> list[str]:
    """Every conflict between *entry* and *others*, each as a sentence.

    *others* may include *entry* itself (matched by ``id``); it is skipped.
    """
    if not _counted(entry):
        return []
    mine = plain_triggers(entry)
    if not mine:
        return []
    own_id = getattr(entry, "id", None)
    said: list[str] = []
    for other in others:
        if other is entry or (own_id is not None and getattr(other, "id", None) == own_id):
            continue
        if not _counted(other):
            continue
        for sentence in _pair_sentences(mine, other):
            if sentence not in said:
                said.append(sentence)
    return said


def library_conflicts(entries: Sequence[Any]) -> list[str]:
    """Every conflict in the library, each pair said once, in list order."""
    said: list[str] = []
    counted = [entry for entry in entries if _counted(entry)]
    for index, entry in enumerate(counted):
        mine = plain_triggers(entry)
        for other in counted[index + 1 :]:
            for sentence in _pair_sentences(mine, other):
                line = f"{_name(entry)}{_where(entry)}: {sentence}."
                if line not in said:
                    said.append(line)
    return said


#: (library name, its entries): a subscribed library as conflicts reads it.
NamedEntries = tuple[str, Iterable[Any]]


def subscribed_conflicts(entry: Any, libraries: Iterable[NamedEntries]) -> list[str]:
    """Every clash between *entry* (yours, being saved) and a subscribed library.

    Yours comes first, so on the same trigger yours is the one that expands,
    and the sentence says so: the library entry is not lost, only behind it.
    """
    if not _counted(entry):
        return []
    mine = plain_triggers(entry)
    if not mine:
        return []
    said: list[str] = []
    for name, entries in libraries:
        place = f" in the {name} library"
        for other in entries:
            for sentence in _pair_sentences(mine, other, place):
                if (
                    " is also the trigger of " in sentence
                    or " is also an extra trigger " in sentence
                ):
                    sentence += ", and yours is the one that expands"
                if sentence not in said:
                    said.append(sentence)
    return said


def incoming_conflicts(
    name: str, entries: Iterable[Any], ahead: Sequence[NamedEntries]
) -> list[str]:
    """For library *name*, every trigger already answered ahead of it, in words.

    *ahead* is what comes first, in order: ``("your abbreviations", yours)``
    and then each earlier subscription. A trigger taken ahead is not used from
    this library; a trigger that is the start of one ahead is said too.
    """
    said: list[str] = []
    for entry in entries:
        mine = plain_triggers(entry)
        if not mine or not _counted(entry):
            continue
        for owner, others in ahead:
            for other in others:
                if not _counted(other):
                    continue
                theirs = {t.casefold(): t for t in plain_triggers(other)}
                for trigger in mine:
                    folded = trigger.casefold()
                    if folded in theirs:
                        line = (
                            f"{trigger} from {name} is not used, because {owner} "
                            f"already has {theirs[folded]}"
                        )
                    else:
                        longer = next((t for k, t in theirs.items() if k.startswith(folded)), "")
                        if not longer:
                            continue
                        line = f"{trigger} from {name} is the start of {longer} in {owner}"
                    if line not in said:
                        said.append(line)
    return said
