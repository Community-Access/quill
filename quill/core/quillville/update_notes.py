"""Update notes: what changed in every version newer than the one installed.

``quillville-hub.md`` section 4.2a. When an installed app has an update, the
Apps page, Apps > Update Notes for This App and the Update question show the
notes for every version newer than the installed one, up to the newest on the
person's channel, newest first, each under one heading line::

    Version 3.2.0, released 23 December 2026

**Where the notes come from: the signed catalogue, never the open listing.**
Each app's v2 update feed (``docs/site/updates/v2/<app>.json``) is signed with
the family's feed key and carries every listed build's ``notes_summary``. The
catalogue builder (``scripts/build_quillville_catalog.py``) copies those notes,
from feeds that verify against the bundled key only, into each app's
``release_notes`` row of the catalogue (:func:`feed_release_notes`), and the
catalogue is itself signed. So QuillVille shows notes it has verified, makes no
call of its own for them, and the release-feeds workflow -- which already
rebuilds the catalogue whenever a feed changes -- keeps them current. The
GitHub release body in the releases listing is not used: nothing signs it.

An app released from a repository of its own (Perspective Meetings) has the
same door: when the release-feeds workflow lists one of its releases, the
release's ``SHA256SUMS.txt``, GitHub's digests and the Authenticode signature
are checked before anything is written, and its release text becomes that
build's signed ``notes_summary``. Until its feed is published it has no signed
notes -- and it is not lit, since a signed feed is one of the signs.

**The notes are plain text** (``docs/release/RELEASE.md``, "Published notes
are plain text"): every box that shows them is a plain ``TextCtrl``, so the
builder runs each one through :func:`~quill.core.text_utils.plain_notes` -- the
family's one converter -- before it is signed, and the
window does the same to whatever it is given, so a catalogue signed before the
rule still reads cleanly in a build made after it.

A version on the person's channel with no signed notes says
:data:`NO_NOTES`, rather than leaving a gap that reads like a mistake.

Old readers: the catalogue's schema is unchanged; a QuillVille from before
this field ignores it (``parse_remote_catalogue``: "Fields this build does not
know are ignored"), which ``tests/unit/release`` proves against a frozen copy.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.text_utils import plain_notes

if TYPE_CHECKING:
    from quill.core.quillville.fetch import AppRelease
    from quill.core.updater.feed import ReleaseFeed

__all__ = [
    "MAX_NOTES_PER_APP",
    "MAX_NOTE_LENGTH",
    "NO_NOTES",
    "ReleaseNote",
    "UpdateNote",
    "feed_release_notes",
    "format_update_notes",
    "notes_from_feed",
    "parse_release_notes",
    "plain_notes",
    "release_notes_to_json",
    "update_notes",
]

#: Said for a version on the person's channel that has no signed notes.
NO_NOTES = "No notes were published for this version."
#: The most releases one app's row carries, newest first.
MAX_NOTES_PER_APP = 30
#: The feed caps a build's summary at this many characters, and so does this.
MAX_NOTE_LENGTH = 4000
_MAX_FIELD = 64
_CHANNELS = frozenset({"stable", "beta", "dev"})


@dataclass(frozen=True, slots=True)
class ReleaseNote:
    """One build's signed notes, as the catalogue carries them."""

    version: str
    published_at: str = ""
    channels: tuple[str, ...] = ()
    notes: str = ""


@dataclass(frozen=True, slots=True)
class UpdateNote:
    """One version newer than the installed one, with what to say about it."""

    version: str
    #: ``YYYY-MM-DD``; "" when neither source gives a date.
    date: str
    #: The signed notes; "" when none were published.
    notes: str

    @property
    def heading(self) -> str:
        from quill.core.quillville.news_pages import long_date

        when = f", released {long_date(self.date)}" if self.date else ""
        return f"Version {self.version}{when}"

    @property
    def text(self) -> str:
        return f"{self.heading}\n\n{self.notes.strip() or NO_NOTES}"


# -- the catalogue field ------------------------------------------------------------ #


def _short(name: str, value: object, error: Callable[[str], Exception]) -> str:
    if not isinstance(value, str) or len(value) > _MAX_FIELD or "\n" in value:
        raise error(f"release_notes {name} must be short text.")
    return value.strip()


def parse_release_notes(
    value: object, error: Callable[[str], Exception] = ValueError
) -> tuple[ReleaseNote, ...]:
    """The ``release_notes`` field of one catalogue row; raises *error* if it is wrong.

    A list of at most :data:`MAX_NOTES_PER_APP` objects with ``version``,
    ``published_at``, ``channels`` and ``notes``. Unknown keys are ignored, so
    a later builder can add one without older readers refusing the catalogue.
    """
    from quill.core.versioning import ReleaseVersion

    if not isinstance(value, list | tuple) or len(value) > MAX_NOTES_PER_APP:
        raise error(f"release_notes must be a list of at most {MAX_NOTES_PER_APP} releases.")
    found: list[ReleaseNote] = []
    for item in value:
        if not isinstance(item, Mapping):
            raise error("a release note is not an object.")
        version = _short("version", item.get("version"), error)
        if ReleaseVersion.try_parse(version) is None:
            raise error(f"release_notes version {version!r} is not a version.")
        channels = item.get("channels", [])
        if not isinstance(channels, list | tuple) or not set(channels) <= _CHANNELS:
            raise error("release_notes channels must name stable, beta or dev.")
        notes = item.get("notes", "")
        if not isinstance(notes, str) or len(notes) > MAX_NOTE_LENGTH:
            raise error(f"release_notes notes must be text of at most {MAX_NOTE_LENGTH}.")
        found.append(
            ReleaseNote(
                version=version,
                published_at=_short("published_at", item.get("published_at", ""), error),
                channels=tuple(str(channel) for channel in channels),
                notes=notes.strip(),
            )
        )
    return tuple(found)


def release_notes_to_json(notes: Iterable[ReleaseNote]) -> list[dict[str, Any]]:
    """The published shape of :func:`parse_release_notes`'s result."""
    return [
        {
            "version": note.version,
            "published_at": note.published_at,
            "channels": list(note.channels),
            "notes": note.notes,
        }
        for note in notes
    ]


# -- the builder's half: from the signed feeds ---------------------------------------- #


def _without_build(version: str) -> str:
    """``3.1.1+1`` and ``3.1.1-build.1`` as ``3.1.1``: a build is not a new version."""
    from quill.core.versioning import ReleaseVersion

    parsed = ReleaseVersion.try_parse(version)
    if parsed is None or not parsed.build:
        return version.split("+", 1)[0].strip()
    return version.split("+", 1)[0].removesuffix(f"-build.{parsed.build}").strip()


def notes_from_feed(feed: ReleaseFeed) -> list[dict[str, Any]]:
    """Every listed, unrevoked build in *feed*, newest first, as catalogue rows."""
    from quill.core.versioning import sort_key

    listed = [r for r in feed.releases if r.channels and not r.revoked]
    listed.sort(key=lambda release: sort_key(release.version), reverse=True)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for release in listed:
        version = _without_build(release.version)
        if version in seen:
            continue  # a rebuild of a version already listed says nothing new
        seen.add(version)
        rows.append({
            "version": version,
            "published_at": release.published_at.strip()[:_MAX_FIELD],
            "channels": sorted(set(release.channels) & _CHANNELS),
            "notes": plain_notes(release.notes_summary)[:MAX_NOTE_LENGTH],
        })
    return rows[:MAX_NOTES_PER_APP]


def feed_release_notes(
    keys: Iterable[str],
    root: Path,
    *,
    reader: Any = None,
    feed_keys: Sequence[bytes] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """``{app key: rows}`` from each app's v2 feed that verifies; [] for any other."""
    from quill.core.quillville.signs import _feed, _read_feed_files

    return {
        key: notes_from_feed(feed) if feed is not None else []
        for key in keys
        for feed in [_feed(key, root, reader or _read_feed_files, feed_keys)]
    }


# -- the window's half ---------------------------------------------------------------- #


def update_notes(
    releases: Iterable[AppRelease],
    signed: Iterable[ReleaseNote],
    installed_version: str,
    *,
    include_prereleases: bool,
) -> list[UpdateNote]:
    """Every version newer than *installed_version* on this channel, newest first.

    The versions are the ones QuillVille can install (*releases*, already this
    edition's); the words are only the signed ones (*signed*, the catalogue's
    ``release_notes``). With nothing installed (``""``), every version counts.
    """
    from quill.core.quillville.fetch import release_notes_since

    by_version = {_without_build(note.version): note for note in signed}
    found: list[UpdateNote] = []
    seen: set[str] = set()
    newer = release_notes_since(
        releases, installed_version, include_prereleases=include_prereleases
    )
    for release in newer:
        version = _without_build(release.version)
        if version in seen:
            continue
        seen.add(version)
        note = by_version.get(version)
        when = (note.published_at if note is not None else "") or release.published_at
        notes = plain_notes(note.notes) if note else ""
        found.append(UpdateNote(version, when.strip()[:10], notes))
    return found


def format_update_notes(notes: Sequence[UpdateNote]) -> str:
    """The whole text for one box: each version's heading and notes, newest first."""
    return "\n\n".join(note.text for note in notes)
