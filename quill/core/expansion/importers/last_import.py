"""The last import, kept so Undo Last Import works after a restart.

:func:`~quill.core.expansion.importers.plan.apply_plan` returns an
:class:`~quill.core.expansion.importers.plan.ImportRecord` of exactly what one
import added and replaced. This keeps the most recent one beside the library,
with the text each imported entry arrived with, so undo can warn before it
discards an entry edited by hand since. One import is kept, not a history:
Undo Last Import is one step back, and a second import replaces the first.

Losing the file costs only the undo, so the persistence audit classifies it
``cache``. Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.abbreviations import Abbreviation
from quill.core.expansion.importers.plan import ImportPlan, ImportRecord, undo_import

__all__ = [
    "LAST_IMPORT_FILE",
    "KeptImport",
    "edited_since",
    "forget_last_import",
    "load_last_import",
    "save_last_import",
    "undo_kept",
]

LAST_IMPORT_FILE = "abbreviation_last_import.json"


@dataclass(frozen=True, slots=True)
class KeptImport:
    record: ImportRecord
    #: ``(trigger, text)`` of every entry as the import brought it.
    brought: tuple[tuple[str, str], ...] = ()

    def summary(self) -> str:
        """ "142 abbreviations from base.yml, in Imported from Espanso"."""
        count = len(self.record.added_ids)
        noun = "abbreviation" if count == 1 else "abbreviations"
        replaced = len(self.record.replaced)
        extra = f" and {replaced} replaced" if replaced else ""
        where = f", in {self.record.group}" if self.record.group else ""
        return f"{count} {noun} added{extra} from {self.record.source_name}{where}"


def _path(data_dir: Path | None) -> Path:
    from quill.core import paths

    return (data_dir if data_dir is not None else paths.app_data_dir()) / LAST_IMPORT_FILE


def save_last_import(
    record: ImportRecord, plan: ImportPlan, data_dir: Path | None = None
) -> KeptImport:
    """Keep *record* as the one Undo Last Import takes back."""
    from quill.core.storage import write_json_atomic

    kept = KeptImport(record, tuple((e.trigger, e.expansion) for e in plan.report.entries))
    write_json_atomic(
        _path(data_dir),
        {
            "version": 1,
            "record": record.to_dict(),
            "brought": [list(pair) for pair in kept.brought],
        },
    )
    return kept


def load_last_import(data_dir: Path | None = None) -> KeptImport | None:
    """The kept import, or ``None`` when there is none or it cannot be read."""
    from quill.core.storage import read_json

    path = _path(data_dir)
    if not path.exists():
        return None
    try:
        data = read_json(path, default=None)
    except Exception:  # noqa: BLE001 - an unreadable record only loses the undo
        return None
    if not isinstance(data, dict) or not isinstance(data.get("record"), dict):
        return None
    record = ImportRecord.from_dict(data["record"])
    raw = data.get("brought")
    brought = tuple(
        (str(pair[0]), str(pair[1]))
        for pair in (raw if isinstance(raw, list) else [])
        if isinstance(pair, list) and len(pair) == 2
    )
    if not record.change_count:
        return None
    return KeptImport(record, brought)


def forget_last_import(data_dir: Path | None = None) -> None:
    """Drop the kept import once it has been undone."""
    try:
        _path(data_dir).unlink(missing_ok=True)
    except OSError:
        pass


def edited_since(entries: Sequence[Abbreviation], kept: KeptImport) -> list[str]:
    """Triggers of imported entries changed by hand since, which undo would discard."""
    brought = set(kept.brought)
    added = set(kept.record.added_ids)
    return [
        entry.abbreviation
        for entry in entries
        if entry.id in added and (entry.abbreviation, entry.expansion) not in brought
    ]


def undo_kept(entries: Sequence[Abbreviation], kept: KeptImport) -> tuple[list[Abbreviation], int]:
    """The entries with *kept* taken back, and how many were removed or restored."""
    after = undo_import(entries, kept.record)
    present = {entry.id for entry in entries}
    removed = sum(1 for entry_id in kept.record.added_ids if entry_id in present)
    restored = sum(1 for row in kept.record.replaced if str(row.get("id")) in present)
    return after, removed + restored
