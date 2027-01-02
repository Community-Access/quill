"""Where each file of a family backup lives inside the zip, and where it goes back.

Issue #5290. One app key can keep files in more than one of the family's data
folders: ``family`` keeps its shared settings in QUILL's data folder and its
dictation settings in the family's dictation folder, and both of those have a
``dictation.md`` (the current word list, and the one from before it moved). A
format-2 backup wrote every file of a key under ``apps/<key>/<name>``, so the
two came out as one name twice, and a restore put both into the first folder.

**The layout (format 3).** A file still lives at ``apps/<key>/<name>`` when it
is in its key's *home* folder (:func:`home_location`) -- which is every file of
every key but ``family``'s dictation folder today -- and at
``apps/<key>/@<location>/<name>`` when it is not. ``@`` can never begin a real
name (:func:`name_ok` refuses it), so the marked path cannot collide with
anything. A backup that needs no marked path, and holds no name another folder
of its key also carries (an unmarked ``dictation.md`` means the home folder only
from format 3 on), is still written as format 2: byte for byte the layout every
released app reads.

**Reading older backups.** A format-1 or format-2 backup carries no location.
Each file goes to the one folder of its key whose inventory carries that name;
when two of them do, the backup does not say which folder the file came from,
so that file is left alone and reported rather than guessed. A backup that
names one file twice, or one target twice, is refused whole: nothing is written.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Protocol

from quill.core.quillville.backup_scrub import is_secret_name

__all__ = [
    "DUPLICATE_SENTENCE",
    "LOCATED_FORMAT",
    "KEY_RE",
    "MALFORMED_SENTENCE",
    "NOT_A_BACKUP_SENTENCE",
    "TOO_NEW_SENTENCE",
    "MARK",
    "AmbiguousEntry",
    "Planned",
    "RestoreTargets",
    "Target",
    "archive_relative",
    "entry_kind",
    "home_location",
    "layout_problem",
    "name_ok",
    "plan_restore",
    "source_location",
    "split_location",
    "spec_matches",
]

#: The first format that can say which folder a file came from.
LOCATED_FORMAT = 3
MARK = "@"
#: Folders a backup may name; ``machine`` holds caches and never travels.
_LOCATIONS = frozenset({"shared", "lite", "scan", "dictation", "beacon", "social", "capture"})
_HOMES = {
    "quilllite": "lite",
    "quillscan": "scan",
    "beacon": "beacon",
    "social": "social",
    "capture": "capture",
}

DUPLICATE_SENTENCE = (
    "That backup names the same file more than once, so it cannot be restored safely. "
    "Nothing was changed."
)
NOT_A_BACKUP_SENTENCE = "That file is not a QuillVille family backup."
TOO_NEW_SENTENCE = (
    "That backup was made by a newer version of the QUILL apps. Update this app, "
    "then restore it again. Nothing was changed."
)
MALFORMED_SENTENCE = (
    "That backup has a file in a place no QUILL app writes, so it cannot be restored "
    "safely. Nothing was changed."
)


KEY_RE = re.compile(r"^[a-z0-9]+$")
#: One segment of a path inside the zip: no separators, no ``..``, no drive, no
#: leading ``@`` (which is how a location mark stays apart from every name).
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._()'+,-]{0,120}$")
_MAX_DEPTH = 6
_TEXT_SUFFIXES = frozenset({".md", ".txt", ".csv", ".xml", ".opml", ".ini", ".dic", ".lex", ".pls"})
#: Kept as bytes, only inside a carried folder (a sound scheme's sounds).
_BINARY_SUFFIXES = frozenset({".wav", ".ogg", ".mp3", ".flac", ".opus", ".m4a"})


def name_ok(name: str) -> bool:
    """Whether *name* is a safe, non-secret relative name for a carried file."""
    from quill.core.quillville.backup_inventory import app_backup_only_name

    parts = name.rstrip("/").split("/")
    if app_backup_only_name(name) or not parts or len(parts) > _MAX_DEPTH:
        return False
    for part in parts:
        if "*" in part:
            part = part.replace("*", "x")
        if not _SEGMENT_RE.fullmatch(part) or part in (".", "..") or part.endswith((".", " ")):
            return False
    return not is_secret_name(parts[-1])


def entry_kind(relative: str, *, in_folder: bool) -> str | None:
    """``json``, ``text`` or ``bytes`` (sounds, only in a folder); None for anything else."""
    suffix = Path(relative).suffix.lower()
    if suffix == ".json":
        return "json"
    if suffix in _TEXT_SUFFIXES:
        return "text"
    if in_folder and suffix in _BINARY_SUFFIXES:
        return "bytes"
    return None


class _Source(Protocol):
    @property
    def app_key(self) -> str: ...
    @property
    def app_name(self) -> str: ...
    @property
    def folder(self) -> Path: ...
    @property
    def files(self) -> tuple[str, ...]: ...
    @property
    def location(self) -> str: ...


def home_location(key: str) -> str:
    """The inventory folder an app key's unmarked files belong to."""
    return _HOMES.get(key, "shared")


def source_location(source: _Source) -> str:
    """A source's folder name; a source made without one is at its key's home."""
    return source.location or home_location(source.app_key)


def archive_relative(source: _Source, relative: str) -> str:
    """The name under ``apps/<key>/`` that *relative* of *source* is written as."""
    location = source_location(source)
    if location == home_location(source.app_key):
        return relative
    return f"{MARK}{location}/{relative}"


def split_location(rest: str, form: int) -> tuple[str | None, str] | None:
    """``(location, name)`` for the part of an entry after ``apps/<key>/``.

    The location is None for an unmarked name. None overall when the entry is
    malformed: a mark in a backup older than format 3, an unknown folder, or a
    mark naming nothing.
    """
    if not rest.startswith(MARK):
        return None, rest
    location, sep, relative = rest[len(MARK) :].partition("/")
    if form < LOCATED_FORMAT or not sep or not relative or location not in _LOCATIONS:
        return None
    return location, relative


def layout_problem(names: Iterable[str], form: int) -> str | None:
    """A plain sentence when the zip's entry names cannot be restored safely.

    The same name twice -- also when only its capitals differ, because Windows
    keeps one file for both -- is ambiguous; a misplaced location mark is
    malformed. Either way the whole backup is refused, before anything is written.
    """
    seen: set[str] = set()
    for name in names:
        folded = name.casefold()
        if folded in seen:
            return DUPLICATE_SENTENCE
        seen.add(folded)
        parts = name.split("/", 2)
        if len(parts) == 3 and parts[0] == "apps" and not name.endswith("/"):
            split = split_location(parts[2], form)
            if split is None:
                return MALFORMED_SENTENCE
            location, _relative = split
            if location is not None and location == home_location(parts[1]):
                # The home folder is always written unmarked: two spellings of
                # one target would let a backup write one file twice.
                return MALFORMED_SENTENCE
    return None


def spec_matches(spec: str, relative: str) -> bool:
    """Whether the inventory name *spec* (file, ``folder/`` or pattern) covers *relative*."""
    if spec.endswith("/"):
        return relative.startswith(spec) and len(relative) > len(spec)
    if "*" in spec:
        return "/" not in relative and fnmatchcase(relative, spec)
    return relative == spec


@dataclass(frozen=True, slots=True)
class Target:
    """Where one entry of the backup is written back, and what row carries it."""

    folder: Path
    spec: str
    label: str
    location: str


@dataclass(frozen=True, slots=True)
class AmbiguousEntry:
    """An older backup's file that more than one of its key's folders carries."""

    label: str
    locations: tuple[str, ...]


@dataclass(slots=True)
class RestoreTargets:
    """This build's folders, read once, for resolving every entry of one backup."""

    #: ``(key, location)`` -> the source keeping that key's files there.
    by_key_location: dict[tuple[str, str], _Source] = field(default_factory=dict)
    #: Each key's folders, in inventory order.
    key_locations: dict[str, list[str]] = field(default_factory=dict)
    #: Every carried name by folder (a file may have changed hands between apps).
    by_folder: dict[str, list[str]] = field(default_factory=dict)
    #: The first folder each location names.
    locations: dict[str, Path] = field(default_factory=dict)

    @classmethod
    def build(cls, sources: Sequence[_Source]) -> RestoreTargets:
        targets = cls()
        for source in sources:
            location = source_location(source)
            targets.by_key_location.setdefault((source.app_key, location), source)
            places = targets.key_locations.setdefault(source.app_key, [])
            if location not in places:
                places.append(location)
            targets.by_folder.setdefault(str(source.folder).lower(), []).extend(source.files)
            targets.locations.setdefault(location, source.folder)
        return targets

    def _at(self, key: str, location: str, relative: str) -> Target | None:
        owner = self.by_key_location.get((key, location))
        if owner is not None:
            folder: Path | None = owner.folder
        elif key in self.key_locations:
            folder = None
        else:
            # A key this build no longer has: its files are matched by the
            # folder they lived in, as a format-1 backup's always were.
            folder = self.locations.get(location)
        if folder is None:
            return None
        specs = self.by_folder.get(str(folder).lower(), [])
        spec = next((s for s in specs if spec_matches(s, relative)), None)
        if spec is None:
            return None
        label = owner.app_name if owner is not None else key
        return Target(folder, spec, label, location)

    def resolve(
        self, key: str, location: str | None, relative: str, form: int
    ) -> Target | AmbiguousEntry | None:
        """The target of ``apps/<key>/<relative>``; None when nothing here carries it.

        A marked entry (*location* given) or any entry of a format-3 backup has
        exactly one candidate folder. An entry of an older backup, which never
        said where it came from, may match more than one of its key's folders:
        that is reported as :class:`AmbiguousEntry`, never guessed.
        """
        if location is not None or form >= LOCATED_FORMAT:
            return self._at(key, location or home_location(key), relative)
        places = self.key_locations.get(key) or [home_location(key)]
        found: list[Target] = []
        for place in places:
            target = self._at(key, place, relative)
            if target is not None and all(
                str(t.folder).lower() != str(target.folder).lower() for t in found
            ):
                found.append(target)
        if len(found) > 1:
            return AmbiguousEntry(found[0].label, tuple(t.location for t in found))
        return found[0] if found else None

    def carried_elsewhere(self, source: _Source, relative: str) -> bool:
        """Whether another folder of *source*'s key also carries *relative*.

        Such a file cannot go in a format-2 backup, whose reader could not tell
        the two folders apart.
        """
        own = source_location(source)
        return any(
            place != own and self._at(source.app_key, place, relative) is not None
            for place in self.key_locations.get(source.app_key, [])
        )


@dataclass(frozen=True, slots=True)
class Planned:
    """One entry of a backup, and the folder it is written back into."""

    entry: str
    relative: str
    folder: Path
    kind: str
    label: str


def plan_restore(
    names: Sequence[str],
    form: int,
    targets: RestoreTargets,
    only_apps: set[str] | None,
    report: tuple[list[str], list[str]],
    *,
    reserved: tuple[str, ...],
) -> list[Planned] | str:
    """Every entry's target, decided before anything is written; or why none may be.

    *report* is the restore's ``(skipped, failed)`` lists, added to here. A
    string back is the plain sentence for refusing the whole backup.
    """
    skipped, failed = report
    problem = layout_problem(names, form)
    if problem is not None:
        return problem
    planned: list[Planned] = []
    for entry in names:
        if entry in reserved or entry.endswith("/"):
            continue
        parts = entry.split("/", 2)
        split = split_location(parts[2], form) if len(parts) == 3 else None
        if split is None or parts[0] != "apps" or not KEY_RE.fullmatch(parts[1]):
            skipped.append(entry)
            continue
        key, (location, relative) = parts[1], split
        if only_apps is not None and key not in only_apps:
            skipped.append(entry)
            continue
        target = targets.resolve(key, location, relative, form) if name_ok(relative) else None
        if isinstance(target, AmbiguousEntry):
            failed.append(
                f"{target.label}, {relative}: the backup does not say which of its folders "
                "this came from, so it was left alone"
            )
            continue
        kind = entry_kind(relative, in_folder=target is not None and target.spec.endswith("/"))
        if target is None or kind is None:
            skipped.append(entry)
            continue
        planned.append(Planned(entry, relative, target.folder, kind, target.label))
    destinations = [str(item.folder / Path(*item.relative.split("/"))) for item in planned]
    if len({path.casefold() for path in destinations}) != len(destinations):
        return DUPLICATE_SENTENCE
    return planned
