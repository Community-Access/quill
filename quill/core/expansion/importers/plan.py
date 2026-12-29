"""Preview an import, apply it into a group, and take it back in one step.

Three pure functions over the library's entry list, so the UI can show what
will happen before anything changes, and so an import is one undoable act
rather than a hundred:

- :func:`plan_import` -- an :class:`ImportPlan`: the report, plus which
  entries collide with a trigger the library already has. Its
  :meth:`~ImportPlan.summary` is the sentence a preview speaks first
  ("142 entries, 3 conflicts, 5 skipped because they run code").
- :func:`apply_plan` -- a new entry list with the import in it, and an
  :class:`ImportRecord` of exactly what was added and what was replaced.
- :func:`undo_import` -- that record reversed.

**Groups.** The library's group today is :attr:`Abbreviation.category`: the
unit Quill Inkwell already turns on and off as a set, and what the manager and
Quick Insert filter by. Applying an import writes the chosen group name there,
so the groups feature planned for Inkwell adopts imported entries with no
migration. Nothing here assumes more than that one string.

The library itself is never mutated: callers pass ``library.abbreviations``
and assign the result back, so a preview that is cancelled leaves nothing to
clean up.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from enum import Enum

from quill.core.abbreviations import AUTOCORRECT_CATEGORY, Abbreviation
from quill.core.abbreviations_store import entry_from_dict, entry_to_dict
from quill.core.expansion.importers.model import (
    SKIP_KIND_PHRASES,
    ImportedEntry,
    ImportReport,
    SkipKind,
)


class ConflictPolicy(Enum):
    """What to do when an imported trigger is one the library already has."""

    #: Keep what the library has; the imported entry is not added. The default,
    #: because an import should never quietly change a signature you wrote.
    KEEP_EXISTING = "keep_existing"
    #: Replace the existing entry's text and settings (undo puts them back).
    REPLACE = "replace"
    #: Add the imported entry beside the existing one.
    KEEP_BOTH = "keep_both"


@dataclass(frozen=True, slots=True)
class Conflict:
    """An imported entry whose trigger the library already uses."""

    entry: ImportedEntry
    existing_id: str
    existing_expansion: str
    existing_group: str


def _plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


@dataclass(slots=True)
class ImportPlan:
    """What an import will do, before it does it."""

    report: ImportReport
    conflicts: list[Conflict] = field(default_factory=list)
    #: The group the preview offers by default.
    suggested_group: str = ""

    @property
    def entry_count(self) -> int:
        return self.report.imported_count

    def skipped_by_kind(self) -> dict[SkipKind, int]:
        counts: dict[SkipKind, int] = {}
        for item in self.report.skipped:
            counts[item.kind] = counts.get(item.kind, 0) + 1
        return counts

    def summary(self) -> str:
        """The one sentence a preview says first."""
        parts = [
            _plural(self.entry_count, "entry", "entries"),
            _plural(len(self.conflicts), "conflict", "conflicts"),
        ]
        by_kind = self.skipped_by_kind()
        if len(by_kind) == 1:
            kind, count = next(iter(by_kind.items()))
            parts.append(f"{count} skipped because they {SKIP_KIND_PHRASES[kind]}")
        elif by_kind:
            detail = ", ".join(
                f"{count} {SKIP_KIND_PHRASES[kind]}"
                for kind, count in sorted(by_kind.items(), key=lambda row: -row[1])
            )
            parts.append(f"{self.report.skipped_count} skipped: {detail}")
        else:
            parts.append("none skipped")
        return ", ".join(parts)

    def details(self) -> list[str]:
        """Every skip, conflict and remark as its own line, for a review list."""
        lines: list[str] = list(self.report.warnings)
        for item in self.report.skipped:
            name = item.trigger or "(no trigger)"
            lines.append(f"Skipped {name} at {item.source_ref}: {item.reason}.")
        for conflict in self.conflicts:
            lines.append(
                f"Conflict: {conflict.entry.trigger} is already in your library"
                + (f" in {conflict.existing_group}." if conflict.existing_group else ".")
            )
        for entry in self.report.entries:
            for note in entry.notes:
                lines.append(f"{entry.trigger}: {note}")
        return lines


def _plain_triggers(trigger: str, aliases: Sequence[str], pattern: bool) -> list[str]:
    """Every literal trigger: the main one unless it is a pattern, and each alias."""
    found = [] if pattern else [trigger]
    found.extend(alias for alias in aliases if alias)
    return [t for t in found if t]


def _collides(entry: ImportedEntry, existing: Abbreviation) -> bool:
    """Whether any trigger of *entry* is any trigger of *existing*.

    Aliases count on both sides: an imported ``addr`` collides with a library
    entry whose main trigger is ``myaddr`` but which also answers to ``addr``,
    and an imported entry whose alias is ``sig`` collides with ``sig``. Two
    pattern triggers collide only when the patterns are the same text.
    """
    if existing.category == AUTOCORRECT_CATEGORY:
        return False
    if entry.pattern and existing.pattern and entry.trigger == existing.abbreviation:
        return True
    incoming = _plain_triggers(entry.trigger, entry.aliases, entry.pattern)
    present = _plain_triggers(existing.abbreviation, existing.aliases, existing.pattern)
    if entry.case_sensitive and existing.case_sensitive:
        return any(t in present for t in incoming)
    folded = {t.casefold() for t in present}
    return any(t.casefold() in folded for t in incoming)


def _autocorrect_collides(entry: ImportedEntry, existing: Abbreviation) -> bool:
    return (
        existing.category == AUTOCORRECT_CATEGORY
        and entry.trigger.casefold() == existing.abbreviation.casefold()
    )


def plan_import(
    report: ImportReport,
    library_entries: Sequence[Abbreviation],
    *,
    suggested_group: str = "",
) -> ImportPlan:
    """The plan for *report* against the library as it is now.

    AutoCorrect corrections are a separate list that shares the file
    (:data:`AUTOCORRECT_CATEGORY`), so an abbreviation never conflicts with a
    correction -- except when the import itself goes into AutoCorrect.
    """
    group = suggested_group or f"Imported from {report.format_name}"
    test = _autocorrect_collides if group == AUTOCORRECT_CATEGORY else _collides
    conflicts: list[Conflict] = []
    for entry in report.entries:
        for existing in library_entries:
            if test(entry, existing):
                conflicts.append(
                    Conflict(entry, existing.id, existing.expansion, existing.category)
                )
                break
    return ImportPlan(report=report, conflicts=conflicts, suggested_group=group)


@dataclass(frozen=True, slots=True)
class ImportRecord:
    """Exactly what one import changed, so it can be taken back."""

    group: str
    source_name: str
    format_name: str
    added_ids: tuple[str, ...]
    #: The replaced entries as they were before, in the stored shape.
    replaced: tuple[dict[str, object], ...] = ()

    @property
    def change_count(self) -> int:
        return len(self.added_ids) + len(self.replaced)

    def to_dict(self) -> dict[str, object]:
        return {
            "group": self.group,
            "source_name": self.source_name,
            "format_name": self.format_name,
            "added_ids": list(self.added_ids),
            "replaced": [dict(row) for row in self.replaced],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, object]) -> ImportRecord:
        added = raw.get("added_ids")
        replaced = raw.get("replaced")
        return cls(
            group=str(raw.get("group", "")),
            source_name=str(raw.get("source_name", "")),
            format_name=str(raw.get("format_name", "")),
            added_ids=tuple(str(x) for x in added) if isinstance(added, list) else (),
            replaced=tuple(dict(row) for row in replaced if isinstance(row, dict))
            if isinstance(replaced, list)
            else (),
        )


@dataclass(slots=True)
class ApplyResult:
    entries: list[Abbreviation]
    record: ImportRecord


def to_abbreviation(entry: ImportedEntry, *, group: str, new_id: str) -> Abbreviation:
    """*entry* as a library entry in *group*."""
    description = entry.description
    if entry.source_group and entry.source_group != group:
        description = f"{description} ({entry.source_group})" if description else entry.source_group
    return Abbreviation(
        id=new_id,
        abbreviation=entry.trigger,
        expansion=entry.expansion,
        case_sensitive=entry.case_sensitive,
        enabled=entry.enabled,
        description=description,
        category=group,
        triggers="manual" if entry.quick_insert_only else "both",
        apps=entry.apps,
        aliases=entry.aliases,
        pattern=entry.pattern,
    )


def apply_plan(
    library_entries: Sequence[Abbreviation],
    plan: ImportPlan,
    *,
    group: str | None = None,
    policy: ConflictPolicy = ConflictPolicy.KEEP_EXISTING,
    new_id: Callable[[], str] = lambda: str(uuid.uuid4()),
) -> ApplyResult:
    """A new entry list with *plan* applied, and the record that undoes it.

    *group* defaults to the plan's suggestion. A replaced entry keeps its id,
    its place in the list and its usage history; only what the import brings
    (text, case, description, group, scoping) changes.
    """
    target = plan.suggested_group if group is None else group
    conflict_ids = {id(c.entry): c.existing_id for c in plan.conflicts}
    result = list(library_entries)
    index_by_id = {entry.id: index for index, entry in enumerate(result)}
    added: list[str] = []
    replaced: list[dict[str, object]] = []
    for entry in plan.report.entries:
        existing_id = conflict_ids.get(id(entry))
        if existing_id is not None and existing_id in index_by_id:
            if policy is ConflictPolicy.KEEP_EXISTING:
                continue
            if policy is ConflictPolicy.REPLACE:
                index = index_by_id[existing_id]
                old = result[index]
                if any(row.get("id") == old.id for row in replaced):
                    continue
                fresh = to_abbreviation(entry, group=target, new_id=old.id)
                result[index] = replace(
                    fresh,
                    usage_count=old.usage_count,
                    last_used=old.last_used,
                    speak_mode=old.speak_mode,
                    sound=old.sound,
                    trailing_space=old.trailing_space,
                )
                replaced.append(entry_to_dict(old))
                continue
        abbreviation = to_abbreviation(entry, group=target, new_id=new_id())
        result.append(abbreviation)
        added.append(abbreviation.id)
    record = ImportRecord(
        group=target,
        source_name=plan.report.source_name,
        format_name=plan.report.format_name,
        added_ids=tuple(added),
        replaced=tuple(replaced),
    )
    return ApplyResult(entries=result, record=record)


def undo_import(
    library_entries: Sequence[Abbreviation], record: ImportRecord
) -> list[Abbreviation]:
    """*library_entries* with *record*'s import taken back.

    Added entries are removed and replaced ones restored in place. An entry
    the user has deleted since is simply not there to remove or restore.
    """
    added = set(record.added_ids)
    originals = {str(row.get("id")): row for row in record.replaced}
    result: list[Abbreviation] = []
    for entry in library_entries:
        if entry.id in added:
            continue
        original = originals.get(entry.id)
        result.append(entry_from_dict(dict(original)) if original is not None else entry)
    return result


def changed_since_import(
    library_entries: Sequence[Abbreviation], record: ImportRecord, plan: ImportPlan
) -> list[str]:
    """Triggers of added entries edited after the import, for undo to warn about.

    Compared against the text the plan brought in; an entry whose text no
    longer matches anything in the plan has been edited by hand, and undo
    would discard that edit.
    """
    brought = {(e.trigger, e.expansion) for e in plan.report.entries}
    added = set(record.added_ids)
    return [
        entry.abbreviation
        for entry in library_entries
        if entry.id in added and (entry.abbreviation, entry.expansion) not in brought
    ]
