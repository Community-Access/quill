"""The one naming rule for What's New pages, so a version finds its notes by rule.

The rule (owner, 2026-12-27; docs/release/RELEASE.md, "What's New pages"):

* **Shipped**, in each app's docs folder (``standalone/<app>/docs``, and the
  ``docs`` folder an installer or a portable zip lays beside the launcher):
  ``whats-new-<MAJOR>.<MINOR>.<PATCH>.md``, rendered to ``.html`` and ``.epub``.
* **Source**, for every app including QUILL:
  ``docs/release/whats-new/whats-new-<appkey>-<MAJOR>.<MINOR>.<PATCH>.md`` --
  the file ``publish_release.py --notes-file`` takes, copied byte for byte to
  the shipped name by ``scripts/sync_whats_new_copies.py``.
* **No build number in either name.** A rebuild of one version (4.0.1 build 2)
  shares that version's page; a new version writes a new page.

Lookup builds the exact name from the running version and never guesses: there
is no "newest page at or below" fallback, because that would show 4.0.0's notes
inside 4.0.1. When the exact page is missing, Help > What's New offers the
changelog instead (``quill.ui.whats_new.open_whats_new``), and
``tests/unit/release/test_whats_new_ships.py`` fails the build first: every app's
current version constant must have its page, by these names, before it ships.

wx-free and strict-typed: QuillVille's signs, the build scripts and the gate use
it as well as every app's Help menu.
"""

from __future__ import annotations

import re
from pathlib import Path

__all__ = [
    "RELEASE_DIR",
    "notes_version",
    "release_name",
    "release_page",
    "shipped_name",
]

#: Where the source pages live, relative to the repository root.
RELEASE_DIR = Path("docs") / "release" / "whats-new"

_VERSION = re.compile(r"^\s*(\d+)\.(\d+)\.(\d+)")


def notes_version(version: str) -> str:
    """``4.0.1`` from ``4.0.1+1``, ``4.0.1-beta.2`` or ``4.0.1``; "" if not a version.

    The build and any pre-release label are dropped: they never appear in a name.
    """
    match = _VERSION.match(version or "")
    return ".".join(match.groups()) if match else ""


def shipped_name(version: str, suffix: str = ".html") -> str:
    """The page's name in an app's docs folder: ``whats-new-4.0.1.html``; "" if none."""
    plain = notes_version(version)
    return f"whats-new-{plain}{suffix}" if plain else ""


def release_name(app: str, version: str, suffix: str = ".md") -> str:
    """The source page's name: ``whats-new-radio-4.0.1.md``; "" if no version."""
    plain = notes_version(version)
    return f"whats-new-{app}-{plain}{suffix}" if plain else ""


def release_page(root: Path, app: str, version: str, suffix: str = ".md") -> Path | None:
    """The source page's path under repository *root*, or None without a version."""
    name = release_name(app, version, suffix)
    return root / RELEASE_DIR / name if name else None
