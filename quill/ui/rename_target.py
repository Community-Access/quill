"""Choosing the target path for Rename Current File.

Kept out of ``main_frame_power_tools.py`` (a size-budgeted module) and free of
``wx`` so the rules can be tested without a window.
"""

from __future__ import annotations

import os
from pathlib import Path

__all__ = ["resolve_rename_target"]


def _is_case_only_rename_of(current: Path, target: Path) -> bool:
    """True when *target* is *current* spelled with different letter case.

    On Windows ``target.exists()`` is True for ``Notes.md`` -> ``notes.md``
    because both spellings name the one file, so the check that guards against
    clobbering another file must not refuse the user's own case change.
    """
    if current.name == target.name or current.name.casefold() != target.name.casefold():
        return False
    try:
        return os.path.samefile(current, target)
    except OSError:
        return False


def resolve_rename_target(current: Path, new_name: str) -> tuple[Path | None, str]:
    """The path to rename *current* to, or ``None`` plus the sentence saying why.

    A name is a name, not a path: a separator would move the file (or make
    ``with_name`` raise), and ``.`` / ``..`` name no file at all. A different
    file already holding the name is refused; the same file under different
    letter case is a valid rename.
    """
    if "/" in new_name or "\\" in new_name or new_name in {".", ".."}:
        return None, "A file name cannot contain slashes or be . or .."
    try:
        target = current.with_name(new_name)
    except ValueError:
        return None, f"{new_name} is not a valid file name"
    if target.exists() and not _is_case_only_rename_of(current, target):
        return None, f"A file named {new_name} already exists"
    return target, ""
