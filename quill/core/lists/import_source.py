"""Read a file for List Studio's Import, or say why nothing was imported (#4698 row 18).

An unreadable file and an empty one both used to return silently from Import,
so the person was left wondering whether anything had happened. Neither ever
touches the list being edited.

wx-free, strict-typed.
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["NOTHING_TO_IMPORT", "import_refusal", "read_import_file"]

NOTHING_TO_IMPORT = "There is no text to import."


def read_import_file(path: str | Path) -> tuple[str, str]:
    """``(text, problem)``: the file's text, or "" and the sentence saying why not."""
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return "", f"{target.name} could not be read: {error.strerror or error}."
    if not text.strip():
        return "", f"{target.name} has no text to import."
    return text, ""


def import_refusal(problem: str) -> str:
    """What Import says when it imported nothing: why, and that the list is kept."""
    return f"{problem or NOTHING_TO_IMPORT} Your list is unchanged."
