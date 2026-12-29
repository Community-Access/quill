"""What an update changed, in words (IW-LIB-7).

"Help desk replies updated to 1.4: 4 new, 1 changed, 1 removed", and a What
changed list with one line per entry. Entries are matched on their trigger,
case-insensitively, because the trigger is what a person knows an entry by.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from quill.core.abbreviations import Abbreviation

__all__ = ["LibraryChange", "compare", "update_sentence"]

_COMPARED = (
    "expansion",
    "description",
    "category",
    "triggers",
    "aliases",
    "pattern",
    "apps",
    "case_sensitive",
    "enabled",
    "trailing_space",
    "speak_mode",
    "sound",
)


@dataclass(slots=True)
class LibraryChange:
    added: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not (self.added or self.changed or self.removed)

    def counts(self) -> str:
        """ "4 new, 1 changed, 1 removed", leaving out what is zero."""
        parts = []
        if self.added:
            parts.append(f"{len(self.added)} new")
        if self.changed:
            parts.append(f"{len(self.changed)} changed")
        if self.removed:
            parts.append(f"{len(self.removed)} removed")
        return ", ".join(parts) if parts else "no entries changed"

    def lines(self) -> list[str]:
        """The What changed list: one line per entry."""
        return (
            [f"New: {name}" for name in self.added]
            + [f"Changed: {name}" for name in self.changed]
            + [f"Removed: {name}" for name in self.removed]
        )


def _by_trigger(entries: Sequence[Abbreviation]) -> dict[str, Abbreviation]:
    found: dict[str, Abbreviation] = {}
    for entry in entries:
        found.setdefault(entry.abbreviation.casefold(), entry)
    return found


def compare(old: Sequence[Abbreviation], new: Sequence[Abbreviation]) -> LibraryChange:
    before, after = _by_trigger(old), _by_trigger(new)
    change = LibraryChange()
    for key, entry in after.items():
        previous = before.get(key)
        if previous is None:
            change.added.append(entry.abbreviation)
        elif any(getattr(previous, name) != getattr(entry, name) for name in _COMPARED):
            change.changed.append(entry.abbreviation)
    change.removed.extend(entry.abbreviation for key, entry in before.items() if key not in after)
    return change


def update_sentence(name: str, version: str, change: LibraryChange) -> str:
    return f"{name} updated to {version}: {change.counts()}."
