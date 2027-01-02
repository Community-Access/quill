"""The web page that stands in for a guide this copy does not carry.

A quiet first install from QuillVille leaves the documentation out (the compact
type, ``quill.core.updater.setup_progress.quiet_arguments``), but Help keeps its
User Guide, Release Notes and Key Card rows. Each then opens the same page on
quillforall.org instead of ending at "not found".

Only Help opens these, and only when the person chooses the row. wx-free.
"""

from __future__ import annotations

import re
import webbrowser
from collections.abc import Callable, Iterable
from pathlib import Path

__all__ = ["DOCS_INDEX", "PAGES", "app_of", "online_page", "open_missing", "open_online"]

#: The family's documentation page, which links every app's guides.
DOCS_INDEX = "https://quillforall.org/docs.html"

_ROOT = "https://quillforall.org/docs/"

_COMMON = ("userguide", "release-notes", "prd", "key-card")

#: The documents each app has on the site. tests/unit/core/test_online_docs.py
#: fails when one names a page that ``docs/site/docs`` does not have.
PAGES: dict[str, frozenset[str]] = {
    "radio": frozenset((*_COMMON, "tutorials")),
    "cast": frozenset((*_COMMON, "tutorials")),
    "weather": frozenset((*_COMMON, "tutorials", "release-notes-3.0", "release-notes-3.2")),
    "player": frozenset((*_COMMON, "release-notes-1.1")),
    "quillscan": frozenset((*_COMMON, "keyboard-reference", "release-notes-1.4")),
    "quillville": frozenset((
        "userguide",
        "release-notes",
        "release-notes-1.1",
        "release-notes-1.0",
        "key-card",
    )),
    "quilllite": frozenset(("userguide", "release-notes", "prd", "tutorials")),
    "converter": frozenset((*_COMMON, "keyboard-reference")),
    "studio": frozenset(_COMMON),
    "transcribe": frozenset((*_COMMON, "tutorials")),
    "inkwell": frozenset(_COMMON),
}

#: Folder names the apps' own code still uses, and the site's name for each.
_ALIASES = {"QUILL-AS": "studio"}

_VERSION_SUFFIX = re.compile(r"-\d+(\.\d+)*$")


def online_page(app: str, stem: str) -> str:
    """The page for *app*'s document *stem*, else the page that lists every guide.

    Release notes named for a version with no page of its own open the app's
    release notes page, which the site keeps at the newest version.
    """
    app = _ALIASES.get(app, app)
    pages = PAGES.get(app, frozenset())
    for name in (stem, _VERSION_SUFFIX.sub("", stem)):
        if name in pages:
            return f"{_ROOT}{app}-{name}.html"
    return DOCS_INDEX


def app_of(candidates: Iterable[Path]) -> tuple[str, str]:
    """``(app, stem)`` from the places a document was looked for, else ``("", "")``.

    Every app's list includes its source folder, ``standalone/<app>/docs``,
    which is the one place that says whose document it is.
    """
    for path in candidates:
        if path.parent.name == "docs" and path.parent.parent.parent.name == "standalone":
            return path.parent.parent.name, path.stem
    return "", ""


def open_online(
    app: str,
    stem: str,
    title: str,
    announce: Callable[[str], object],
    open_url: Callable[[str], bool] | None = None,
) -> bool:
    """Open the page for *title*, which this copy lacks, and say so; True when it opened."""
    url = online_page(app, stem)
    if (open_url or webbrowser.open)(url):
        announce(f"{title} is not in this copy, so it opened online in your browser")
        return True
    announce(f"{title} is not in this copy. Read it online at {url}")
    return False


def open_missing(candidates: Iterable[Path], title: str, announce: Callable[[str], object]) -> None:
    """:func:`open_online` for a document found in none of *candidates*."""
    app, stem = app_of(candidates)
    if app:
        open_online(app, stem, title, announce)
    else:
        announce(f"{title} was not found in this build.")
