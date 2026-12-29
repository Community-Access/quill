"""Quick Note and the notes for each program (IW-WRITE-4, IW-WRITE-5).

**Quick Note** is a small window titled with the date and time; what you type
is saved as a plain-text file in a Notes folder -- ``Documents\\Quill Notes``
-- which QUILL (or any editor) opens like any other document. One file per
note, named by the moment it was started, so two notes never overwrite each
other and the folder sorts by date.

**Notes for this program** are a few lines of your own for a program, shown
from a key while that program is in front: a trainer's reminders for Outlook,
say. Kept by program file name (``outlook.exe``) in Inkwell's tool settings.

wx-free and strict-typed.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

__all__ = [
    "NOTES_FOLDER_NAME",
    "note_file_name",
    "note_title",
    "note_when",
    "notes_folder",
    "program_label",
    "save_note",
]

NOTES_FOLDER_NAME = "Quill Notes"


def notes_folder(documents: Path | None = None) -> Path:
    """``Documents\\Quill Notes``; *documents* is the Documents folder (tests)."""
    if documents is None:
        try:
            from quill.core.expansion.folders import default_lookup

            found = default_lookup("Documents")
            documents = Path(found) if found else Path.home() / "Documents"
        except Exception:  # noqa: BLE001 - no known-folder answer: the usual place
            documents = Path.home() / "Documents"
    return documents / NOTES_FOLDER_NAME


def note_when(moment: _dt.datetime) -> str:
    """ "Tuesday 29 December 2026, 2:05 PM"."""
    hour = moment.strftime("%I").lstrip("0") or "12"
    day = f"{moment.strftime('%A')} {moment.day} {moment.strftime('%B %Y')}"
    return f"{day}, {hour}:{moment.strftime('%M %p')}"


def note_title(moment: _dt.datetime) -> str:
    """ "Quick Note, Tuesday 29 December 2026, 2:05 PM"."""
    return f"Quick Note, {note_when(moment)}"


def note_file_name(moment: _dt.datetime) -> str:
    """ "Note 2026-12-29 1405.txt" -- sortable, and safe in every file system."""
    return f"Note {moment.strftime('%Y-%m-%d %H%M%S')}.txt"


def save_note(text: str, moment: _dt.datetime, folder: Path) -> Path:
    """Write *text* to its file in *folder*, made if needed, atomically. The path."""
    import os
    import tempfile

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / note_file_name(moment)
    handle, temp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\r\n") as stream:
            stream.write(text if text.endswith("\n") else text + "\n")
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise
    return path


def program_label(process_name: str) -> str:
    """ "outlook.exe" -> "Outlook"; how a program is named in a sentence."""
    name = process_name.strip().lower()
    name = name[:-4] if name.endswith(".exe") else name
    return name[:1].upper() + name[1:]
