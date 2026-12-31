"""Cast-only manual queue of verified, downloaded collection episodes.

Separate from subscriptions and ordinary queues. No address fields, downloaded
paths, credentials, media, or sync records are written here. Queue entries
remain reviewable if their subscription or media disappears; never auto-fetch.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from dataclasses import asdict, dataclass
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.file_lock import serialized_write
from quill.core.podcasts import public_collection_library as library
from quill.core.podcasts.public_collection_feed import verified_audio
from quill.core.public_collection import bounded_payload, lockable_path
from quill.core.storage import write_json_atomic

FILENAME = "cast-guarded-queue.json"
FORMAT = "quill-cast-guarded-queue/1"
MAX_BYTES = 1024 * 1024
MAX_ENTRIES = 500


class GuardedQueueError(CodedError):
    code = "QUILL-CAST-GUARDED-QUEUE"


@dataclass(frozen=True, slots=True)
class Entry:
    show_id: str
    guid: str
    enclosure_digest: str
    show_title: str
    episode_title: str

    @property
    def key(self) -> tuple[str, str, str]:
        return self.show_id, self.guid, self.enclosure_digest


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: int = 0
    entries: tuple[Entry, ...] = ()
    digest: str = ""


def enclosure_digest(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def _entry(raw: object) -> Entry:
    if not isinstance(raw, dict) or set(raw) != {
        "show_id",
        "guid",
        "enclosure_digest",
        "show_title",
        "episode_title",
    }:
        raise GuardedQueueError("The collection queue contains an invalid entry.")
    show, guid, digest = raw["show_id"], raw["guid"], raw["enclosure_digest"]
    if (
        not isinstance(show, str)
        or not re.fullmatch(r"guarded-show-[a-f0-9]{64}", show)
        or not isinstance(guid, str)
        or not re.fullmatch(r"guarded-episode-[a-f0-9]{64}", guid)
        or not isinstance(digest, str)
        or not re.fullmatch(r"[a-f0-9]{64}", digest)
    ):
        raise GuardedQueueError("The collection queue has an invalid identity.")
    titles = (raw["show_title"], raw["episode_title"])
    if any(
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 500
        or any(ord(char) < 32 and char not in "\n\t" for char in value)
        for value in titles
    ):
        raise GuardedQueueError("The collection queue has an invalid label.")
    return Entry(show, guid, digest, titles[0], titles[1])


def _parse(raw: bytes) -> Snapshot:
    if not 0 < len(raw) <= MAX_BYTES:
        raise GuardedQueueError("The collection queue exceeds its saved-size limit.")

    def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise GuardedQueueError("The collection queue contains a duplicate field.")
            result[key] = value
        return result

    try:
        data = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise GuardedQueueError("The collection queue could not be read.") from error
    if (
        not isinstance(data, dict)
        or set(data) != {"format", "revision", "entries"}
        or data["format"] != FORMAT
    ):
        raise GuardedQueueError("The collection queue is from an unsupported format.")
    revision, entries = data["revision"], data["entries"]
    if (
        type(revision) is not int
        or not 0 <= revision <= 2**53 - 1
        or not isinstance(entries, list)
        or len(entries) > MAX_ENTRIES
    ):
        raise GuardedQueueError("The collection queue is invalid or too large.")
    rows = tuple(_entry(item) for item in entries)
    if revision == 0 and rows:
        raise GuardedQueueError("The collection queue revision is invalid.")
    if len({(row.show_id, row.guid) for row in rows}) != len(rows):
        raise GuardedQueueError("The collection queue contains duplicate episodes.")
    return Snapshot(revision, rows, hashlib.sha256(raw).hexdigest())


def _path(data_dir: Path) -> Path:
    base = data_dir.resolve()
    if not base.is_absolute() or str(base).startswith(("//", "\\\\")):
        raise GuardedQueueError("The collection queue must stay in a local data folder.")
    path = base / FILENAME
    if lockable_path(base, path) != path:
        raise GuardedQueueError("The collection queue is not an independent local file.")
    return path


def load(data_dir: Path) -> Snapshot:
    path = _path(data_dir)
    try:
        before = path.lstat()
    except FileNotFoundError:
        return Snapshot()
    if not _ordinary(before) or before.st_size > MAX_BYTES:
        raise GuardedQueueError("The collection queue is not an ordinary bounded file.")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        current = os.fstat(stream.fileno())
        if not _ordinary(current) or (before.st_dev, before.st_ino) != (
            current.st_dev,
            current.st_ino,
        ):
            raise GuardedQueueError("The collection queue changed while opening.")
        return _parse(stream.read(MAX_BYTES + 1))


def _ordinary(info: os.stat_result) -> bool:
    return (
        stat.S_ISREG(info.st_mode)
        and info.st_nlink == 1
        and not (
            getattr(info, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        )
    )


def _commit(data_dir: Path, expected: Snapshot, rows: tuple[Entry, ...]) -> Snapshot:
    path = _path(data_dir)
    with serialized_write(path, timeout_s=0.2):
        if load(data_dir) != expected:
            raise GuardedQueueError("The collection queue changed. Open it again before editing.")
        if rows == expected.entries:
            return expected
        if expected.revision >= 2**53 - 1:
            raise GuardedQueueError("The collection queue revision limit was reached.")
        data = {
            "format": FORMAT,
            "revision": expected.revision + 1,
            "entries": [asdict(row) for row in rows],
        }
        bounded_payload(data, max_bytes=MAX_BYTES)
        _parse(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        if _path(data_dir) != path:
            raise GuardedQueueError("The collection queue path changed.")
        # Replace only the proven lexical filename, never a resolved adjacent file.
        write_json_atomic(path, data)
        return load(data_dir)


def resolve(
    data_dir: Path, entry: Entry
) -> tuple[library.GuardedShow, library.GuardedEpisode, Path] | None:
    """Read current membership and verify the exact local enclosure before play."""
    current = library.load(data_dir)
    show = current.find_show(entry.show_id)
    episode = show.find_episode(entry.guid) if show is not None else None
    if (
        show is None
        or episode is None
        or getattr(show, "pending", False)
        or enclosure_digest(episode.audio_url) != entry.enclosure_digest
    ):
        return None
    path = library.download_path(data_dir, show, episode)
    return (show, episode, path) if verified_audio(path) else None


def add_local(data_dir: Path, expected: Snapshot, show_id: str, guid: str) -> Snapshot:
    """Only a currently downloaded, verified local enclosure is eligible."""
    current = library.load(data_dir)
    show = current.find_show(show_id)
    episode = show.find_episode(guid) if show is not None else None
    if show is None or episode is None or getattr(show, "pending", False):
        raise GuardedQueueError(
            "This collection episode is not available. Refresh its podcast first."
        )
    item = Entry(
        show.id, episode.guid, enclosure_digest(episode.audio_url), show.title, episode.title
    )
    if resolve(data_dir, item) is None:
        raise GuardedQueueError(
            "Download this collection MP3 explicitly before adding it to the local queue."
        )
    previous = next(
        (row for row in expected.entries if (row.show_id, row.guid) == (show_id, guid)), None
    )
    if previous is not None:
        if previous.key != item.key:
            raise GuardedQueueError(
                "Remove the previous unavailable queue entry before adding this one."
            )
        return _commit(data_dir, expected, expected.entries)
    if len(expected.entries) >= MAX_ENTRIES:
        raise GuardedQueueError("The local collection queue is full.")
    return _commit(data_dir, expected, (*expected.entries, item))


def remove(data_dir: Path, expected: Snapshot, key: tuple[str, str, str]) -> Snapshot:
    if not any(row.key == key for row in expected.entries):
        raise GuardedQueueError("That collection queue entry is no longer present.")
    return _commit(data_dir, expected, tuple(row for row in expected.entries if row.key != key))


def move(data_dir: Path, expected: Snapshot, key: tuple[str, str, str], offset: int) -> Snapshot:
    if offset not in (-1, 1):
        raise GuardedQueueError("Move one position at a time.")
    rows = list(expected.entries)
    index = next((i for i, row in enumerate(rows) if row.key == key), -1)
    if index < 0:
        raise GuardedQueueError("That collection queue entry is no longer present.")
    destination = index + offset
    if not 0 <= destination < len(rows):
        return _commit(data_dir, expected, expected.entries)
    rows[index], rows[destination] = rows[destination], rows[index]
    return _commit(data_dir, expected, tuple(rows))
