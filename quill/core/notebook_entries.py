"""Which files a notebook may read: only the ones inside its own folder.

A notebook lists its entries as paths relative to its folder (``root_dir``, or
the folder the ``.quillnotebook`` file sits in). The file is plain JSON, so an
entry can be hand-edited -- or arrive from somebody else -- as ``../../x`` or
an absolute path. Commands that walk every entry (Go to Heading in Notebook)
must not read or open such a file as though the notebook owned it (#4711 B05).
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["notebook_folder", "owned_entry_path", "problems_sentence"]


def notebook_folder(notebook: object) -> Path | None:
    """The folder *notebook*'s entries live under, or None when it has none."""
    root = getattr(notebook, "root_dir", None)
    if root:
        return Path(str(root))
    saved_at = getattr(notebook, "_path", None)
    if saved_at is not None:
        return Path(saved_at).parent
    return None


def owned_entry_path(notebook: object, entry_path: str) -> Path | None:
    """The file for *entry_path* when it stays inside the notebook's folder.

    None for an empty path, a notebook with no folder, or a path that resolves
    outside it (``..`` segments, another drive, an absolute path elsewhere).
    """
    folder = notebook_folder(notebook)
    if folder is None or not str(entry_path).strip():
        return None
    try:
        base = folder.resolve()
        candidate = (base / str(entry_path)).resolve()
    except (OSError, ValueError):
        return None
    if candidate != base and base in candidate.parents:
        return candidate
    return None


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def problems_sentence(outside: list[str], unreadable: list[str]) -> str:
    """One sentence about the entries that were left out; "" when none were."""
    parts: list[str] = []
    if outside:
        parts.append(
            _count(len(outside), "entry points", "entries point")
            + " outside the notebook and "
            + ("was" if len(outside) == 1 else "were")
            + " not opened"
        )
    if unreadable:
        parts.append(_count(len(unreadable), "entry", "entries") + " could not be read")
    if not parts:
        return ""
    names = ", ".join((outside + unreadable)[:3])
    more = len(outside) + len(unreadable) - 3
    listed = names + (f" and {more} more" if more > 0 else "")
    return f"Skipped: {'; '.join(parts)} ({listed})."
