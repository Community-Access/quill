"""``${folder:Downloads}``: a real folder's path, typed (IW-SEL-4).

So ``;dl`` types your Downloads folder into a Save As box, wherever Windows
keeps it -- moved to another drive, redirected to OneDrive, or under a user
name that is not the one you would guess. The path comes from Windows' own
known-folder list (:mod:`quill.platform.windows.known_folders`), never from
a guess at ``C:\\Users\\<name>\\Downloads``, which is wrong for exactly the
people who moved theirs.

A name Inkwell does not know is left as typed, so the mistake is visible
where it landed rather than silently becoming nothing.

wx-free and strict-typed; the lookup is passed in, so tests never ask Windows.
"""

from __future__ import annotations

import re
from collections.abc import Callable

__all__ = ["FOLDER_NAMES", "FOLDER_TOKEN", "default_lookup", "folder_problems", "resolve_folders"]

FOLDER_TOKEN = re.compile(r"\$\{folder:([^{}]*)\}", re.IGNORECASE)

#: Every folder name a template may give, folded, to the name it is known by.
FOLDER_NAMES: dict[str, str] = {
    "downloads": "Downloads",
    "download": "Downloads",
    "documents": "Documents",
    "docs": "Documents",
    "desktop": "Desktop",
    "pictures": "Pictures",
    "music": "Music",
    "videos": "Videos",
    "home": "Home",
    "user": "Home",
    "app data": "AppData",
    "appdata": "AppData",
    "local app data": "LocalAppData",
    "localappdata": "LocalAppData",
    "temp": "Temp",
}

Lookup = Callable[[str], str | None]


def _canonical(name: str) -> str:
    return FOLDER_NAMES.get(" ".join(name.split()).casefold(), "")


def default_lookup(name: str) -> str | None:
    """The real path of known folder *name*, from Windows; ``None`` if it has none."""
    from quill.platform.windows.known_folders import known_folder

    return known_folder(name)


def resolve_folders(text: str, lookup: Lookup | None = None) -> str:
    """*text* with every ``${folder:Name}`` replaced by that folder's path."""
    if "${folder:" not in text.lower():
        return text
    find = lookup or default_lookup

    def one(match: re.Match[str]) -> str:
        name = _canonical(match.group(1))
        if not name:
            return match.group(0)
        try:
            path = find(name)
        except Exception:  # noqa: BLE001 - a folder that cannot be found stays visible
            path = None
        return path or match.group(0)

    return FOLDER_TOKEN.sub(one, text)


def folder_problems(text: str) -> list[str]:
    """Each ``${folder:...}`` naming a folder Inkwell does not know, in words."""
    problems: list[str] = []
    for match in FOLDER_TOKEN.finditer(text):
        if not _canonical(match.group(1)):
            known = "Downloads, Documents, Desktop, Pictures, Music, Videos, Home, App Data, Temp"
            problems.append(
                f"{match.group(1).strip() or 'A folder'} is not a folder Inkwell knows: use {known}"
            )
    return problems
