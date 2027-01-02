"""What a family backup carries, and what it leaves behind and why: one table.

Moving to a new computer has to bring along everything a person set up, in
every app. The engine (:mod:`quill.core.quillville.backup`) carries exactly the
rows of :data:`ENTRIES` whose decision is ``backup``; every other row is a
written reason for leaving something out. The table is data, so it can be read
by a person, rendered, and checked: ``tests/unit/core/quillville/
test_backup_inventory.py`` scans the source (:mod:`quill.tools.backup_inventory_audit`)
and fails when an app starts keeping a file or folder that is not a row here.

**Where.** A row's ``location`` is one of the family's data folders:

* ``shared`` -- QUILL's data folder (``paths.app_data_dir``), which QUILL,
  Inkwell and every QuillVille app share; the Data Folder window moves it;
* ``lite`` -- QUILL Lite's own folder (``%LOCALAPPDATA%\\QuillLite``);
* ``scan`` -- QUILL Scan's own folder (``%APPDATA%\\QUILL Scan``);
* ``dictation`` -- the family's dictation folder (``%LOCALAPPDATA%\\QuillVille\\Dictation``);
* ``beacon`` and ``social`` -- the two later apps' own folders;
* ``capture`` -- QUILL Capture's own folder (``%APPDATA%\\QUILL Capture``);
* ``machine`` -- :func:`quill.core.paths.machine_local_dir`, caches on purpose.

**Name.** A top-level file (``macros.json``), a whole folder (``sound_schemes/``,
trailing slash), a file inside a folder (``ai/writing-style.json``), or a
pattern (``preset-*.json``). A folder whose row says ``mixed`` travels only as
the rows under it say.

**Decision.** ``backup``, or why not:

* ``cache`` -- made again by the app when it is needed;
* ``log`` -- logs and diagnostics about this computer's runs;
* ``state`` -- a note the app keeps about its own work (a queue, a marker, a
  half-finished job); a new computer starts it fresh;
* ``machine`` -- belongs to this computer: its devices, its file paths, a pairing;
* ``secret`` -- a password, key or token, which Windows protects for this
  computer only; the restore names the accounts to sign in to instead;
* ``download`` -- program parts, voices and models, fetched again on demand;
* ``large`` -- something you made, too big for a settings file: the backup's
  summary names it with its folder, so it can be copied by hand
  (:data:`LARGE_CONTENT`);
* ``app_backup`` -- private app-specific state, carry only through the owning
  app's versioned backup, or explicitly re-acquire local media;
* ``mixed`` -- a folder some of whose files travel (rows below it);
* ``not_data`` -- a name the source scan sees that is not kept in a data
  folder at all (a file inside a model, a default export name).

wx-free and strict-typed. Data only, apart from the tiny lookups at the end.
"""

from __future__ import annotations

from dataclasses import dataclass
from fnmatch import fnmatchcase
from typing import Literal

from quill.core.quillville.backup_inventory_rows import ROWS

__all__ = [
    "BACKUP",
    "DECISIONS",
    "ENTRIES",
    "LOCATIONS",
    "Entry",
    "backed_up",
    "entries_in",
    "is_classified",
]

Location = Literal["shared", "lite", "scan", "dictation", "beacon", "social", "capture", "machine"]
Decision = Literal[
    "backup",
    "cache",
    "log",
    "state",
    "machine",
    "secret",
    "download",
    "large",
    "app_backup",
    "mixed",
    "not_data",
]

BACKUP = "backup"
LOCATIONS: tuple[str, ...] = (
    "shared",
    "lite",
    "scan",
    "dictation",
    "beacon",
    "social",
    "capture",
    "machine",
)
DECISIONS: tuple[str, ...] = (
    "backup",
    "cache",
    "log",
    "state",
    "machine",
    "secret",
    "download",
    "large",
    "app_backup",
    "mixed",
    "not_data",
)


@dataclass(frozen=True, slots=True)
class Entry:
    """One file, folder or pattern an app keeps, and what a backup does with it."""

    location: str
    name: str
    #: The app it belongs to (a release-catalogue key, or ``family`` for the
    #: settings every app shares). The backup groups its files by it.
    app: str
    decision: str
    #: What it is, in plain words; for a row that stays behind, also why.
    why: str

    @property
    def is_folder(self) -> bool:
        return self.name.endswith("/")

    @property
    def is_pattern(self) -> bool:
        return "*" in self.name

    def matches(self, relative: str) -> bool:
        """Whether the path *relative* (``/``-separated) is this row's to carry."""
        if self.is_folder:
            return relative.startswith(self.name) and len(relative) > len(self.name)
        if self.is_pattern:
            return "/" not in relative and fnmatchcase(relative, self.name)
        return relative == self.name


ENTRIES: tuple[Entry, ...] = tuple(Entry(*row) for row in ROWS)


def entries_in(location: str) -> tuple[Entry, ...]:
    return tuple(entry for entry in ENTRIES if entry.location == location)


def backed_up() -> tuple[Entry, ...]:
    """Every row a backup carries."""
    return tuple(entry for entry in ENTRIES if entry.decision == BACKUP)


def _names() -> frozenset[str]:
    names: set[str] = set()
    for entry in ENTRIES:
        bare = entry.name.rstrip("/")
        names.add(bare)
        names.add(bare.rsplit("/", 1)[-1])
        names.add(bare.split("/", 1)[0])
    return frozenset(names)


_ALL_NAMES = _names()
_PATTERNS = tuple(entry.name for entry in ENTRIES if entry.is_pattern)


def is_classified(name: str) -> bool:
    """Whether *name* (as the source scan finds it) has a row in the table."""
    bare = name.rstrip("/")
    if bare in _ALL_NAMES:
        return True
    return any(fnmatchcase(bare, pattern) for pattern in _PATTERNS)


_APP_BACKUP_ONLY = frozenset(
    entry.name.rstrip("/").casefold() for entry in ENTRIES if entry.decision == "app_backup"
)


def app_backup_only_name(relative: str) -> bool:
    """App-private files are never included or restored by generic family backups."""
    return any(part.casefold() in _APP_BACKUP_ONLY for part in relative.split("/"))
