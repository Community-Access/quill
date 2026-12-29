"""An editable shared team library, where an edit is never silently lost (IW-LIB-10).

A folder library on a share that several people may change. The rule the
study's lesson asks for -- never last-writer-wins -- is kept by a merge check
on every save:

* Each change starts from **the entry as you opened it** (the *base*).
* Under the folder's lock, the entries are read again. If the entry on disk is
  no longer the one you opened -- somebody saved over it, removed it, or added
  the same trigger -- nothing is written and the warning says what is there
  now. You choose again with what they wrote in front of you.
* Otherwise your change is written, and the library's version goes up by one,
  so everybody subscribed is told what changed (IW-LIB-7).

What a team library cannot do without a server is say *who* changed an entry
while you were editing; the warning says what changed instead.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from quill.core.abbreviations import Abbreviation
from quill.core.error_codes import CodedError
from quill.core.expansion.libraries.content import ENTRIES_FILE, read_library_path
from quill.core.expansion.libraries.manifest import MANIFEST_FILE, manifest_to_text
from quill.core.expansion.libraries.publish import next_version

__all__ = ["EditConflictError", "save_shared_entry"]

_SAME = ("abbreviation", "expansion", "description", "aliases", "pattern", "triggers", "apps")


class EditConflictError(CodedError, ValueError):
    """Somebody changed the shared entry first; ``args[0]`` says what is there now."""

    code = "QUILL-CORE-EXPANSION-LIBRARY-EDIT-CONFLICT"
    user_hint = "Look at what is there now, then make your change again."


def _same(a: Abbreviation, b: Abbreviation) -> bool:
    return all(getattr(a, name) == getattr(b, name) for name in _SAME)


def _find(entries: list[Abbreviation], entry_id: str) -> Abbreviation | None:
    return next((e for e in entries if e.id == entry_id), None)


def _quoted(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= 80 else flat[:77] + "..."


def save_shared_entry(
    folder: Path,
    base: Abbreviation | None,
    edited: Abbreviation | None,
) -> str:
    """Save one change to the team library in *folder*; returns the sentence to say.

    *base* is the entry as it was opened (``None`` to add one); *edited* is the
    entry as it should be (``None`` to remove *base*). Raises
    :class:`EditConflictError` instead of overwriting anybody's change.
    """
    from quill.core.abbreviations_store import entry_to_dict
    from quill.core.file_lock import guarded_write
    from quill.core.storage import write_json_atomic, write_text_atomic

    if base is None and edited is None:
        return "Nothing to save."
    entries_path = folder / ENTRIES_FILE
    with guarded_write(entries_path, require_lock=True):
        content = read_library_path(folder)
        entries = list(content.entries)
        name = content.manifest.name
        if base is not None:
            now = _find(entries, base.id)
            if now is None:
                raise EditConflictError(
                    f"Someone removed {base.abbreviation} from {name} since you opened it, "
                    "so your change was not saved."
                )
            if not _same(now, base):
                raise EditConflictError(
                    f"Someone changed {base.abbreviation} in {name} since you opened it. "
                    f"It now says: {_quoted(now.expansion)}. Your change was not saved."
                )
        if edited is not None:
            trigger = edited.abbreviation.casefold()
            clash = next(
                (
                    e
                    for e in entries
                    if e.abbreviation.casefold() == trigger and (base is None or e.id != base.id)
                ),
                None,
            )
            if clash is not None:
                raise EditConflictError(
                    f"{name} already has {clash.abbreviation}, which says: "
                    f"{_quoted(clash.expansion)}. Yours was not saved."
                )
        if base is None and edited is not None:
            entries.append(replace(edited, id=edited.abbreviation.casefold()))
            did = f"Added {edited.abbreviation} to {name}"
        elif edited is None and base is not None:
            entries = [e for e in entries if e.id != base.id]
            did = f"Removed {base.abbreviation} from {name}"
        else:
            assert base is not None and edited is not None
            entries = [replace(edited, id=base.id) if e.id == base.id else e for e in entries]
            did = f"Saved {edited.abbreviation} in {name}"
        manifest = replace(content.manifest, version=next_version(content.manifest.version))
        rows = []
        for entry in entries:
            row = entry_to_dict(replace(entry, usage_count=0, last_used=""))
            for private in ("usage_count", "last_used"):
                row.pop(private, None)
            rows.append(row)
        write_json_atomic(entries_path, {"abbreviations": rows}, sort_keys=False)
        write_text_atomic(folder / MANIFEST_FILE, manifest_to_text(manifest))
    return f"{did}, now version {manifest.version}. Everybody subscribed is told."
