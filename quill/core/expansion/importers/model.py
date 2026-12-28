"""What every importer hands back: entries, refusals, and the reasons for both.

An importer turns another expander's file into :class:`ImportedEntry` rows
written in Inkwell's own template syntax (``${field:...}``, ``${choice:...}``,
``${clipboard}``, ``${date}``, ``${cursor}`` and the rest of
:func:`quill.core.abbreviations.resolve_expansion`). Anything it cannot carry
over faithfully becomes a :class:`SkippedItem` with a sentence a person can
act on -- never a silent drop, and never a half-translated entry that types
something different from what the old program typed.

Pure and wx-free. Nothing here reads a file or touches the library; that is
:mod:`.registry` and :mod:`.plan`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from quill.core.error_codes import CodedError
from quill.core.expansion.matcher import TRIGGER_CHARS

#: The largest file any importer reads. A library of ten thousand long
#: snippets is well under this; a file past it is not a snippet library.
MAX_FILE_BYTES = 8 * 1024 * 1024

#: The most entries one import may bring in. Past this the file is refused
#: whole, because a preview nobody can listen to the end of is not a preview.
MAX_ENTRIES = 10_000

#: The longest single expansion carried over. Longer ones are skipped, not cut.
MAX_EXPANSION_CHARS = 100_000


class ImportRefusedError(CodedError):
    """The whole file was refused: too big, too many entries, unreadable."""

    code = "QUILL-CORE-EXPANSION-IMPORT-REFUSED"
    user_hint = (
        "Nothing was imported and your library is unchanged. Export the library "
        "again from the other program, or choose a different file."
    )


class SkipKind(Enum):
    """Why an entry was left out, grouped so a preview can count them."""

    RUNS_CODE = "runs_code"
    UNSUPPORTED = "unsupported"
    FORMATTED = "formatted"
    INVALID = "invalid"
    DUPLICATE = "duplicate"
    EMPTY = "empty"


#: How each kind is counted in a spoken summary ("5 skipped because they run
#: code"). Plural forms only: the summary always says how many first.
SKIP_KIND_PHRASES: dict[SkipKind, str] = {
    SkipKind.RUNS_CODE: "run code",
    SkipKind.UNSUPPORTED: "use features Inkwell doesn't have yet",
    SkipKind.FORMATTED: "are formatted text or pictures",
    SkipKind.INVALID: "could not be read",
    SkipKind.DUPLICATE: "repeat an earlier trigger in the file",
    SkipKind.EMPTY: "are empty",
}


class EntrySkipped(CodedError):
    """One entry cannot come across. Raised inside an importer and caught there.

    Never escapes an importer: each turns it into a :class:`SkippedItem` for
    the entry it was reading, so one unsupported entry never stops the rest.
    """

    code = "QUILL-CORE-EXPANSION-IMPORT-ENTRY-SKIPPED"

    def __init__(self, kind: SkipKind, reason: str) -> None:
        super().__init__(reason)
        self.kind = kind
        self.reason = reason


@dataclass(frozen=True, slots=True)
class ImportedEntry:
    """One entry ready to become an abbreviation."""

    trigger: str
    #: The text in Inkwell's syntax.
    expansion: str
    #: Where it came from: "line 12", "entry 4", an id -- whatever lets a
    #: person find it in the original file.
    source_ref: str
    #: A short name or description from the original program, if it had one.
    description: str = ""
    case_sensitive: bool = False
    enabled: bool = True
    #: Reachable only from Quick Insert, never by typing. Used where the
    #: original "trigger" was a name rather than something anyone typed.
    quick_insert_only: bool = False
    #: Programs the entry fired in, as executable stems ("outlook").
    apps: tuple[str, ...] = ()
    #: The group or folder it lived in at the source, kept for the preview.
    source_group: str = ""
    #: Things that will behave a little differently, in plain words.
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SkippedItem:
    """One entry left out, and why."""

    source_ref: str
    trigger: str
    kind: SkipKind
    reason: str


@dataclass(slots=True)
class ImportReport:
    """Everything an importer found in one file."""

    format_name: str
    source_name: str
    entries: list[ImportedEntry] = field(default_factory=list)
    skipped: list[SkippedItem] = field(default_factory=list)
    #: File-wide remarks, each said once: "this file names 2 other files,
    #: which were not read".
    warnings: list[str] = field(default_factory=list)
    #: Entries by folded trigger, so the duplicate check stays linear.
    _by_trigger: dict[str, list[ImportedEntry]] = field(
        default_factory=dict, repr=False, compare=False
    )

    @property
    def imported_count(self) -> int:
        return len(self.entries)

    @property
    def skipped_count(self) -> int:
        return len(self.skipped)

    def warn(self, message: str) -> None:
        if message not in self.warnings:
            self.warnings.append(message)

    def skip(self, source_ref: str, trigger: str, kind: SkipKind, reason: str) -> None:
        self.skipped.append(SkippedItem(source_ref, trigger, kind, reason))

    def add(self, entry: ImportedEntry) -> None:
        """Add *entry*, or skip it when it cannot work as an Inkwell entry.

        The checks every importer needs, in one place: a usable trigger, a
        non-empty expansion within the size limit, and no second entry with the
        same trigger from the same file (the first one wins in Inkwell, so a
        second could never be reached).
        """
        if len(self.entries) >= MAX_ENTRIES:
            raise ImportRefusedError(
                f"{self.source_name} has more than {MAX_ENTRIES:,} entries. Inkwell "
                "imports up to that many at a time."
            )
        problem = (
            ("" if entry.trigger.strip() else "has no name")
            if entry.quick_insert_only
            else trigger_problem(entry.trigger)
        )
        if problem:
            self.skip(entry.source_ref, entry.trigger, SkipKind.INVALID, problem)
            return
        if not entry.expansion:
            self.skip(entry.source_ref, entry.trigger, SkipKind.EMPTY, "has no text to type")
            return
        if len(entry.expansion) > MAX_EXPANSION_CHARS:
            self.skip(
                entry.source_ref,
                entry.trigger,
                SkipKind.INVALID,
                f"is longer than {MAX_EXPANSION_CHARS:,} characters",
            )
            return
        bucket = self._by_trigger.setdefault(entry.trigger.casefold(), [])
        for earlier in bucket:
            if _same_trigger(earlier, entry):
                self.skip(
                    entry.source_ref,
                    entry.trigger,
                    SkipKind.DUPLICATE,
                    f"has the same trigger as the entry at {earlier.source_ref}",
                )
                return
        notes = list(entry.notes)
        for note in trigger_notes(entry):
            if note not in notes:
                notes.append(note)
        accepted = _with_notes(entry, tuple(notes))
        bucket.append(accepted)
        self.entries.append(accepted)


def _with_notes(entry: ImportedEntry, notes: tuple[str, ...]) -> ImportedEntry:
    if notes == entry.notes:
        return entry
    return ImportedEntry(
        trigger=entry.trigger,
        expansion=entry.expansion,
        source_ref=entry.source_ref,
        description=entry.description,
        case_sensitive=entry.case_sensitive,
        enabled=entry.enabled,
        quick_insert_only=entry.quick_insert_only,
        apps=entry.apps,
        source_group=entry.source_group,
        notes=notes,
    )


def _same_trigger(a: ImportedEntry, b: ImportedEntry) -> bool:
    if a.case_sensitive and b.case_sensitive:
        return a.trigger == b.trigger
    return a.trigger.casefold() == b.trigger.casefold()


def trigger_problem(trigger: str) -> str:
    """Why *trigger* can never be an Inkwell trigger, or ``""`` when it can."""
    if not trigger.strip():
        return "has no trigger"
    if any(character.isspace() for character in trigger):
        return "has a space in its trigger, and Inkwell triggers are one word"
    if any(ord(character) < 32 for character in trigger):
        return "has a control character in its trigger"
    return ""


def trigger_notes(entry: ImportedEntry) -> list[str]:
    """Plain-language remarks about a trigger that works, but not everywhere."""
    if entry.quick_insert_only:
        return []
    marks = sorted({character for character in entry.trigger if character in TRIGGER_CHARS})
    if not marks:
        return []
    shown = ", ".join(f"'{mark}'" for mark in marks)
    return [
        f"Its trigger contains {shown}, which ends a word when you type in other "
        "programs, so there it is reached from Quick Insert; it still expands as "
        "you type in QUILL."
    ]


def unsupported(feature: str) -> str:
    """The one wording for a feature Inkwell has not got yet."""
    return f"uses a feature Inkwell doesn't have yet: {feature}"


def literal_notes(text: str) -> tuple[str, ...]:
    """Remarks about literal text that Inkwell would read as a variable."""
    if "${" in text:
        return ("Contains '${', which Inkwell reads as the start of a variable.",)
    return ()
