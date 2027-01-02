r"""QUILL Lite's and QUILL Scan's own folders, and the family's Data Folder.

The Data Folder window moves QUILL's data folder (``%APPDATA%\Quill``), which
QUILL, Inkwell and every QuillVille app share. Two apps keep their own settings
somewhere else on purpose: **QUILL Lite** in ``%LOCALAPPDATA%\QuillLite``
(``core/lite/paths.py`` says why) and **QUILL Scan** in ``%APPDATA%\QUILL
Scan``. Until 2026-12-27 a move left both behind, so somebody who pointed the
family at a OneDrive folder to keep two computers in step found that QUILL Lite's
abbreviations and Scan's profiles were the two things that did not follow.

They are *companions* of the Data Folder now. While the family's folder is a
chosen one (storage mode ``custom``), each companion's settings live in a
subfolder of it -- ``QuillLite`` and ``QUILL Scan`` -- and a move carries them
there and back with the rest, copy first and delete only after the switch,
exactly as :func:`quill.core.data_location._change_location` does for the
family's own files. A subfolder, because Lite's ``settings.json`` and QUILL's
must never be the same file.

**What stays on this computer whatever the Data Folder says** is each
companion's :attr:`Companion.local` list: things that describe this computer
or one run on it (logs, a recovery copy of unsaved work, the running copy's
process id, this computer's scanner, camera and paired phone, downloaded
updates). A synced folder carrying a recovery slot or a "QUILL Lite is
running" marker to another computer would be wrong there, not just useless.
The app reads those from :attr:`Companion.local_dir`, which never moves.

Not followed: a portable copy (its folder is its own, and the Data Folder
window is not offered there), a folder set by ``QUILL_LITE_DATA_DIR`` (an
explicit override wins), and the test suite's ``QUILL_DATA_DIR``.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "COMPANIONS",
    "LITE",
    "SCAN",
    "Companion",
    "CompanionMove",
    "companion_moves",
    "dev_override_active",
    "family_custom_dir",
]


def dev_override_active() -> bool:
    """The test suite's (and a developer's) ``QUILL_DATA_DIR``: companions never move."""
    from quill.core import paths

    return bool(paths._DEV_BUILD and os.environ.get("QUILL_DATA_DIR", "").strip())


def family_custom_dir() -> Path | None:
    """The family's chosen Data Folder, or None while it is in its usual place.

    None as well under the developer override (``QUILL_DATA_DIR``) and in a
    confined (portable) run, where a companion keeps its own folder.
    """
    from quill.core import paths, storage_mode

    if paths._CONFINED_APP_DATA_DIR is not None and not paths.family_data_dir_outside():
        return None
    if dev_override_active():
        return None
    try:
        if storage_mode.load_storage_mode() != "custom":
            return None
        return storage_mode.custom_path()
    except (OSError, ValueError, RuntimeError):
        return None


def _lite_local() -> Path | None:
    if os.environ.get("QUILL_LITE_DATA_DIR", "").strip() or os.environ.get("QUILL_PORTABLE"):
        return None
    local = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
    base = Path(local) if local else Path.home()
    from quill.core.lite import APP_ID

    return base / APP_ID


def _scan_local() -> Path | None:
    from quill.io.scanning.scan_paths import APP_FOLDER, portable_data

    if portable_data() is not None:
        return None
    roaming = os.environ.get("APPDATA", "").strip()
    return (Path(roaming) if roaming else Path.home()) / APP_FOLDER


@dataclass(frozen=True, slots=True)
class Companion:
    """An app whose own folder follows the family's chosen Data Folder."""

    key: str
    name: str
    #: The subfolder of a chosen Data Folder it lives in.
    subfolder: str
    #: Where it lives on this computer while the Data Folder is in its usual
    #: place; None when it never follows (portable, an explicit override).
    resolve_local: Callable[[], Path | None]
    #: Entries that always stay in :attr:`local_dir`.
    local: frozenset[str]

    def local_dir(self) -> Path | None:
        return self.resolve_local()

    def folder_for(self, family: Path | None) -> Path | None:
        """Where its settings live when the family's chosen folder is *family*."""
        local = self.resolve_local()
        if local is None:
            return None
        return family / self.subfolder if family is not None else local

    def current(self) -> Path | None:
        """Where its settings live now."""
        return self.folder_for(family_custom_dir())


LITE = Companion(
    "quilllite",
    "QUILL Lite",
    "QuillLite",
    _lite_local,
    frozenset({
        "recovery",
        "inbox",
        "running.pid",
        "logs",
        "diagnostics",
        "check.log",
        "updates",
        "user-guide",
        "backups",
        "comtypes_gen",
        "spell",
        "background-work.json",
        "shared",
    }),
)
SCAN = Companion(
    "quillscan",
    "QUILL Scan",
    "QUILL Scan",
    _scan_local,
    frozenset({
        "scanner.json",
        "camera.json",
        "phone.json",
        "recovery.json",
        "described-once",
        "Opened",
        "logs",
    }),
)
COMPANIONS: tuple[Companion, ...] = (LITE, SCAN)


@dataclass(frozen=True, slots=True)
class CompanionMove:
    """One companion's part of a Data Folder move: from, to, and what goes."""

    companion: Companion
    source: Path
    target: Path
    names: tuple[str, ...]


def companion_moves(
    current_family: Path | None,
    target_family: Path | None,
    companions: tuple[Companion, ...] = COMPANIONS,
) -> list[CompanionMove]:
    """What each companion moves when the family's chosen folder changes.

    *current_family* and *target_family* are the chosen folders before and
    after (None for the usual place). Nothing is listed for a companion that
    does not follow, or whose folder does not change or does not exist yet.
    """
    moves: list[CompanionMove] = []
    for companion in companions:
        source = companion.folder_for(current_family)
        target = companion.folder_for(target_family)
        if source is None or target is None or not source.is_dir():
            continue
        if source.resolve() == target.resolve():
            continue
        local_lower = {name.lower() for name in companion.local}
        names = tuple(
            sorted(
                entry.name
                for entry in source.iterdir()
                if entry.name.lower() not in local_lower and not entry.name.startswith(".")
            )
        )
        if names:
            moves.append(CompanionMove(companion, source, target, names))
    return moves
