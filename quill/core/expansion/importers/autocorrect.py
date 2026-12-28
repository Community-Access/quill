"""Word's AutoCorrect list, through an adapter that asks Word itself.

Word keeps AutoCorrect in an ``.acl`` file whose layout is not documented, so
this importer does not read it. Word *will* say what is in the list when asked
through its automation interface (``Application.AutoCorrect.Entries``, each
with ``Name``, ``Value`` and ``RichText``:
https://learn.microsoft.com/office/vba/api/word.autocorrectentry). Asking is
platform work and lives outside ``quill/core``: an adapter there implements
:class:`AutoCorrectSource`, and this module only turns what it returns into
entries. Nothing here starts Word, loads COM or reads a file.

Formatted entries (``RichText``) carry formatting that typed text cannot
reproduce, so they are skipped with that reason.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from quill.core.expansion.importers._text import normalise_newlines
from quill.core.expansion.importers.model import (
    ImportedEntry,
    ImportRefusedError,
    ImportReport,
    SkipKind,
    literal_notes,
    unsupported,
)

FORMAT_NAME = "Word AutoCorrect"


@dataclass(frozen=True, slots=True)
class AutoCorrectItem:
    """One AutoCorrect entry as Word reports it."""

    name: str
    value: str
    rich_text: bool = False


class AutoCorrectUnavailableError(ImportRefusedError):
    """The adapter could not reach Word (not installed, or it refused)."""

    code = "QUILL-CORE-EXPANSION-IMPORT-NO-WORD"
    user_hint = (
        "Importing AutoCorrect asks Microsoft Word for its list, so Word must be "
        "installed. Nothing was imported."
    )


class AutoCorrectSource(Protocol):
    """What a Word automation adapter provides."""

    def autocorrect_entries(self) -> Iterable[AutoCorrectItem]:
        """Every AutoCorrect entry, or raise :class:`AutoCorrectUnavailableError`."""
        ...


def import_autocorrect(
    source: AutoCorrectSource, *, source_name: str = "Microsoft Word"
) -> ImportReport:
    """Every entry the adapter reports, as Inkwell entries."""
    report = ImportReport(format_name=FORMAT_NAME, source_name=source_name)
    for number, item in enumerate(source.autocorrect_entries(), start=1):
        ref = f"entry {number}"
        if item.rich_text:
            report.skip(ref, item.name, SkipKind.FORMATTED, unsupported("formatted text"))
            continue
        report.add(
            ImportedEntry(
                trigger=item.name,
                expansion=normalise_newlines(item.value),
                source_ref=ref,
                notes=literal_notes(item.value),
            )
        )
    return report
