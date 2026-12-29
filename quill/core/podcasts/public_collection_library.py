"""Isolated Cast-only subscriptions from reviewed public collections.

Unreleased foundation. Never project these records into PodcastLibrary,
its browse records, queue, ordinary exports or ordinary subscription sync. The old Cast/Radio
writers know only their existing filenames; they must never receive these
addresses or IDs. All mutations compare the exact reviewed sidecar snapshot.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.error_codes import CodedError
from quill.core.file_lock import serialized_write
from quill.core.podcasts.public_collection_feed import require_public_url
from quill.core.public_collection import bounded_payload, lockable_path
from quill.core.storage import write_json_atomic

if TYPE_CHECKING:
    from quill.core.podcasts.feed_reader import FeedInfo

FILENAME = "cast-guarded-subscriptions.json"
DOWNLOAD_DIR = "cast-guarded-downloads"
FORMAT = "quill-cast-guarded-subscriptions/2"
_LEGACY_FORMAT = "quill-cast-guarded-subscriptions/1"
MAX_BYTES = 8 * 1024 * 1024
MAX_SHOWS = 256
MAX_EPISODES = 500
MAX_BATCH = 20
MAX_POSITION_MS = 365 * 24 * 60 * 60 * 1000
_SECRET_PATH = re.compile(r"(?:^|/)(?:token|auth|password|secret|key|private)(?:/|$)", re.I)


class GuardedLibraryError(CodedError):
    code = "QUILL-CAST-GUARDED-LIBRARY"


@dataclass(frozen=True, slots=True)
class GuardedEpisode:
    guid: str
    title: str
    audio_url: str
    published: str = ""
    duration_seconds: int = 0
    description: str = ""
    played: bool = False
    position_ms: int = 0


@dataclass(frozen=True, slots=True)
class GuardedShow:
    id: str
    title: str
    feed_url: str
    public_collection_source_url: str
    episodes: tuple[GuardedEpisode, ...]
    pending: bool = False  # synced membership with no feed fetched on this device

    @property
    def public_collection_only(self) -> bool:
        return True

    def find_episode(self, guid: str) -> GuardedEpisode | None:
        return next((row for row in self.episodes if row.guid == guid), None)


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: int = 0
    shows: tuple[GuardedShow, ...] = ()
    digest: str = ""
    retired: tuple[GuardedShow, ...] = ()  # local-only episode/position recovery

    def find_show(self, show_id: str) -> GuardedShow | None:
        return next((row for row in self.shows if row.id == show_id), None)

    def find_show_by_feed_url(self, url: str) -> GuardedShow | None:
        return next((row for row in self.shows if row.feed_url == url), None)


def _stable_id(namespace: str, *parts: str) -> str:
    # Length/pair framing is unambiguous even for arbitrary publisher GUIDs.
    identity = json.dumps(parts, ensure_ascii=True, separators=(",", ":"))
    return namespace + hashlib.sha256(identity.encode()).hexdigest()


def show_id(source: str, address: str) -> str:
    return _stable_id("guarded-show-", source, address)


def episode_id(publisher_guid: str) -> str:
    return _stable_id("guarded-episode-", publisher_guid)


def _require_url(value: object) -> str:
    from urllib.parse import urlsplit

    if (
        not isinstance(value, str)
        or not value
        or len(value) > 2048
        or any(ord(char) <= 32 or ord(char) >= 127 for char in value)
        or "?" in value
        or "#" in value
        or "\\" in value
    ):
        raise GuardedLibraryError("A collection address is not a portable public address.")
    try:
        require_public_url(value)
        path = urlsplit(value).path
        if "%" in path or _SECRET_PATH.search(path):
            raise ValueError("Sensitive path")
    except (OSError, ValueError) as error:
        raise GuardedLibraryError(
            "A collection address is not a portable public address."
        ) from error
    return value


def _text(value: object, limit: int, *, required: bool = False) -> str:
    if (
        not isinstance(value, str)
        or len(value) > limit
        or (required and not value.strip())
        or any(ord(ch) < 32 and ch not in "\n\t" for ch in value)
    ):
        raise GuardedLibraryError("A guarded record has invalid text.")
    return value


def _bounded_int(value: object, maximum: int) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise GuardedLibraryError("A guarded record has an invalid number.")
    return value


def _episode(raw: object) -> GuardedEpisode:
    if not isinstance(raw, dict) or set(raw) != {
        "guid",
        "title",
        "audio_url",
        "published",
        "duration_seconds",
        "description",
        "played",
        "position_ms",
    }:
        raise GuardedLibraryError("A guarded episode is incomplete or from a newer format.")
    guid = raw["guid"]
    if not isinstance(guid, str) or not re.fullmatch(r"guarded-episode-[a-f0-9]{64}", guid):
        raise GuardedLibraryError("A guarded episode identity is invalid.")
    if type(raw["played"]) is not bool:
        raise GuardedLibraryError("A guarded episode has an invalid played state.")
    return GuardedEpisode(
        guid,
        _text(raw["title"], 500, required=True),
        _require_url(raw["audio_url"]),
        _text(raw["published"], 100),
        _bounded_int(raw["duration_seconds"], MAX_POSITION_MS // 1000),
        _text(raw["description"], 16000),
        raw["played"],
        _bounded_int(raw["position_ms"], MAX_POSITION_MS),
    )


def _show(raw: object, *, legacy: bool = False) -> GuardedShow:
    fields = {
        "id",
        "title",
        "feed_url",
        "public_collection_source_url",
        "episodes",
    }
    if not legacy:
        fields.add("pending")
    if not isinstance(raw, dict) or set(raw) != fields:
        raise GuardedLibraryError("A guarded show is incomplete or from a newer format.")
    source = _require_url(raw["public_collection_source_url"])
    feed = _require_url(raw["feed_url"])
    if raw["id"] != show_id(source, feed):
        raise GuardedLibraryError("A guarded show identity is invalid.")
    episodes = raw["episodes"]
    pending = raw.get("pending", False)
    if (
        type(pending) is not bool
        or not isinstance(episodes, (list, tuple))
        or len(episodes) > MAX_EPISODES
        or bool(episodes) == pending
    ):
        raise GuardedLibraryError("A guarded show has an invalid pending state or episode count.")
    parsed = tuple(_episode(row) for row in episodes)
    if len({row.guid for row in parsed}) != len(parsed):
        raise GuardedLibraryError("A guarded show has duplicate episode identities.")
    return GuardedShow(
        show_id(source, feed),
        _text(raw["title"], 500, required=True),
        feed,
        source,
        parsed,
        pending,
    )


def pending_show(source: str, feed: str, title: str) -> GuardedShow:
    """Metadata-only membership from an explicitly selected sync category."""
    return _show(asdict(GuardedShow(show_id(source, feed), title, feed, source, (), True)))


def _payload(
    revision: int, shows: tuple[GuardedShow, ...], retired: tuple[GuardedShow, ...] = ()
) -> dict[str, object]:
    return {
        "format": FORMAT,
        "revision": revision,
        "guarded_subscriptions": [asdict(row) for row in shows],
        "local_retired": [asdict(row) for row in retired],
    }


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise GuardedLibraryError("A guarded record contains a duplicate field.")
        result[key] = value
    return result


def _parse(data: bytes) -> Snapshot:
    if len(data) > MAX_BYTES:
        raise GuardedLibraryError("The guarded library exceeds its size budget.")
    try:
        raw = json.loads(data, object_pairs_hook=_unique_object)
        if not isinstance(raw, dict):
            raise GuardedLibraryError("The guarded library is incomplete or from a newer format.")
        legacy = raw.get("format") == _LEGACY_FORMAT
        fields = {"format", "revision", "guarded_subscriptions"}
        if not legacy:
            fields.add("local_retired")
        if (
            set(raw) != fields
            or raw["format"] not in (FORMAT, _LEGACY_FORMAT)
            or not isinstance(raw["guarded_subscriptions"], list)
            or len(raw["guarded_subscriptions"]) > MAX_SHOWS
        ):
            raise GuardedLibraryError("The guarded library is incomplete or from a newer format.")
        revision = _bounded_int(raw["revision"], 2**53 - 1)
        rows = tuple(_show(row, legacy=legacy) for row in raw["guarded_subscriptions"])
        archived = raw.get("local_retired", [])
        if not isinstance(archived, list) or len(archived) > MAX_SHOWS:
            raise GuardedLibraryError("The guarded recovery archive is invalid or too large.")
        retired = tuple(_show(row) for row in archived)
        if revision == 0 and (rows or retired):
            raise GuardedLibraryError("The guarded library revision is invalid.")
        if (
            len({row.id for row in rows}) != len(rows)
            or len({row.id for row in retired}) != len(retired)
            or len({row.feed_url for row in rows}) != len(rows)
            or any(row.pending for row in retired)
            or {row.id for row in rows if not row.pending} & {row.id for row in retired}
        ):
            raise GuardedLibraryError("The guarded library has duplicate or invalid identities.")
    except (UnicodeError, ValueError, RecursionError) as error:
        raise GuardedLibraryError("The guarded library could not be read safely.") from error
    return Snapshot(revision, rows, hashlib.sha256(data).hexdigest(), retired)


def _ordinary(info: os.stat_result) -> bool:
    return stat.S_ISREG(info.st_mode) and not (
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def load(data_dir: Path) -> Snapshot:
    path = data_dir / FILENAME
    try:
        before = path.lstat()
    except FileNotFoundError:
        return Snapshot()
    if not _ordinary(before) or before.st_nlink != 1 or before.st_size > MAX_BYTES:
        raise GuardedLibraryError("The guarded library is not an ordinary bounded file.")
    # The path itself must not escape the user's Cast data folder.
    lockable_path(data_dir, path)
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as handle:
        actual = os.fstat(handle.fileno())
        if (
            not _ordinary(actual)
            or actual.st_nlink != 1
            or (before.st_dev, before.st_ino)
            != (
                actual.st_dev,
                actual.st_ino,
            )
        ):
            raise GuardedLibraryError("The guarded library changed while opening.")
        return _parse(handle.read(MAX_BYTES + 1))


def prepare(address: str, title: str, info: FeedInfo, *, collection_url: str) -> GuardedShow:
    """Build a candidate from a read-only feed preview; never fetch or save here."""
    from quill.core.podcasts.show_notes import html_to_plain_text

    source, feed = _require_url(collection_url), _require_url(address)
    rows: list[GuardedEpisode] = []
    for item in info.episodes:
        if not item.guid.strip():
            continue
        try:
            audio = _require_url(item.audio_url)
            candidate = GuardedEpisode(
                episode_id(item.guid),
                _text(item.title[:500], 500, required=True),
                audio,
                _text(item.published[:100], 100),
                _bounded_int(item.duration_seconds, MAX_POSITION_MS // 1000),
                _text(html_to_plain_text(item.description)[:16000], 16000),
            )
        except GuardedLibraryError:
            continue
        rows.append(candidate)
        if len(rows) > MAX_EPISODES:
            raise GuardedLibraryError("This public feed exceeds the guarded episode limit.")
    if not rows:
        raise GuardedLibraryError("The public feed has no eligible episodes.")
    return _show(
        asdict(
            GuardedShow(
                show_id(source, feed), (info.title or title)[:500], feed, source, tuple(rows)
            )
        )
    )


def _commit(
    data_dir: Path,
    expected: Snapshot,
    shows: tuple[GuardedShow, ...],
    *,
    retired: tuple[GuardedShow, ...] | None = None,
) -> Snapshot:
    archived = expected.retired if retired is None else retired
    # Resolve the parent once, then write only this lexical filename. A
    # symlink to another file *inside* data_dir is just as unsafe as one
    # outside: it could turn a sidecar write into a shared-library write.
    path = data_dir.resolve() / FILENAME
    if lockable_path(data_dir, path) != path:
        raise GuardedLibraryError("The guarded library path is not independent.")
    with serialized_write(path, timeout_s=0.2):
        if load(data_dir) != expected:
            raise GuardedLibraryError("The guarded library changed. Review it again before saving.")
        if shows == expected.shows and archived == expected.retired:
            return expected
        if expected.revision >= 2**53 - 1:
            raise GuardedLibraryError("The guarded library revision limit has been reached.")
        payload = _payload(expected.revision + 1, shows, archived)
        # Validate everything before writing; unknown/future fields and
        # oversized proposals must never replace the current file.
        try:
            bounded_payload(payload, max_bytes=MAX_BYTES)
            _parse(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        except (UnicodeError, ValueError, RecursionError) as error:
            raise GuardedLibraryError("The guarded library cannot be saved safely.") from error
        if data_dir.resolve() != path.parent or lockable_path(data_dir, path) != path:
            raise GuardedLibraryError("The guarded library path changed.")
        # Atomic replacement operates on the proven lexical filename,
        # without resolving again into an adjacent shared file.
        write_json_atomic(path, payload)
        return load(data_dir)


def follow_many(data_dir: Path, expected: Snapshot, prepared: tuple[GuardedShow, ...]) -> Snapshot:
    """Enroll only explicit reviewed candidates; never replace an existing subscription.

    The activation caller must revalidate each source and feed against the
    currently followed collection and its reviewed snapshot immediately before
    calling this storage-only operation. It never fetches or grants permission.
    """
    if len(prepared) > MAX_BATCH:
        raise GuardedLibraryError(f"Review at most {MAX_BATCH} podcasts at a time.")
    rows = list(expected.shows)
    retired = list(expected.retired)
    known = {row.feed_url for row in rows}
    for proposed in prepared:
        row = _show(asdict(proposed))
        if row.feed_url in known:
            continue
        if row.pending or any(episode.played or episode.position_ms for episode in row.episodes):
            raise GuardedLibraryError("A new guarded subscription requires a reviewed feed.")
        known.add(row.feed_url)
        previous = next((item for item in retired if item.id == row.id), None)
        if previous is not None:
            row = _merge_show(previous, row)
            retired.remove(previous)
        rows.append(row)
    return _commit(data_dir, expected, tuple(rows), retired=tuple(retired))


def unfollow(data_dir: Path, expected: Snapshot, identifier: str) -> Snapshot:
    """Remove exactly one reviewed subscription, without touching another store."""
    old = expected.find_show(identifier)
    if old is None:
        raise GuardedLibraryError("The guarded subscription is no longer present.")
    retired = expected.retired if old.pending else (*expected.retired, old)
    return _commit(
        data_dir,
        expected,
        tuple(row for row in expected.shows if row.id != identifier),
        retired=retired,
    )


def refresh(data_dir: Path, expected: Snapshot, replacement: GuardedShow) -> Snapshot:
    """Refresh a reviewed show; preserve user state and no-longer-listed episodes."""
    row = _show(asdict(replacement))
    old = expected.find_show(row.id)
    if old is None:
        raise GuardedLibraryError("The guarded subscription is no longer present.")
    archived = next((item for item in expected.retired if item.id == row.id), None)
    updated = _merge_show(archived or old, row)
    return _commit(
        data_dir,
        expected,
        tuple(updated if previous.id == row.id else previous for previous in expected.shows),
        retired=tuple(item for item in expected.retired if item.id != row.id),
    )


def _merge_show(old: GuardedShow, row: GuardedShow) -> GuardedShow:
    if row.pending:
        raise GuardedLibraryError("A feed refresh must provide reviewed episodes.")
    refreshed = []
    incoming = {episode.guid for episode in row.episodes}
    for episode in row.episodes:
        previous = old.find_episode(episode.guid)
        if previous is not None and previous.audio_url != episode.audio_url:
            raise GuardedLibraryError(
                "A guarded episode address changed; review before replacing it."
            )
        refreshed.append(
            replace(
                episode,
                played=previous.played if previous else False,
                position_ms=previous.position_ms if previous else 0,
            )
        )
    refreshed.extend(episode for episode in old.episodes if episode.guid not in incoming)
    return replace(row, episodes=tuple(refreshed))


def set_position(
    data_dir: Path,
    expected: Snapshot,
    identifier: str,
    guid: str,
    *,
    audio_url: str,
    position_ms: int,
    played: bool,
) -> Snapshot:
    """Save local state only for the exact reviewed show, episode and address."""
    show = expected.find_show(identifier)
    episode = show.find_episode(guid) if show else None
    if show is None or episode is None or episode.audio_url != audio_url:
        raise GuardedLibraryError("The guarded playback identity changed.")
    if type(played) is not bool:
        raise GuardedLibraryError("The guarded played state is invalid.")
    item = replace(episode, position_ms=_bounded_int(position_ms, MAX_POSITION_MS), played=played)
    edited = replace(show, episodes=tuple(item if e.guid == guid else e for e in show.episodes))
    return _commit(
        data_dir,
        expected,
        tuple(edited if previous.id == identifier else previous for previous in expected.shows),
    )


def backup_bytes(snapshot: Snapshot) -> bytes:
    """Private Cast-only backup payload; never use ordinary OPML/export/sync."""
    data = json.dumps(
        _payload(snapshot.revision, snapshot.shows, snapshot.retired), ensure_ascii=False
    ).encode("utf-8")
    _parse(data)
    return data


def restore_bytes(data_dir: Path, expected: Snapshot, payload: bytes) -> Snapshot:
    """Restore only this exact versioned sidecar after explicit review."""
    candidate = _parse(payload)
    return _commit(data_dir, expected, candidate.shows, retired=candidate.retired)


def download_path(data_dir: Path, show: GuardedShow, episode: GuardedEpisode) -> Path:
    """Canonical Cast-only location; the caller must verify media before playback.

    Never accept a stored/downloaded path or use the ordinary media registry.
    Recheck this identity before starting a transfer and before local playback.
    """
    from quill.core.storage import PathEscapeError, resolve_within

    validated = _show(asdict(show))
    if validated.find_episode(episode.guid) != episode:
        raise GuardedLibraryError("The guarded download identity changed.")
    base = data_dir.resolve()
    if not base.is_absolute() or str(base).startswith(("//", "\\")):
        raise GuardedLibraryError("Guarded downloads require a local data folder.")
    root = base / DOWNLOAD_DIR
    name = _stable_id("guarded-", show.id, episode.guid, episode.audio_url) + ".mp3"
    target = root / name
    try:
        independent = resolve_within(data_dir, target) == target
    except (PathEscapeError, OSError, RuntimeError) as error:
        raise GuardedLibraryError("The guarded download path is not independent.") from error
    if not independent:
        raise GuardedLibraryError("The guarded download path is not independent.")
    try:
        info = root.lstat()
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISDIR(info.st_mode) or (
            getattr(info, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        ):
            raise GuardedLibraryError("The guarded download directory is not ordinary.")
    try:
        existing = target.lstat()
    except FileNotFoundError:
        return target
    if not _ordinary(existing) or existing.st_nlink != 1:
        raise GuardedLibraryError("The guarded media path is not an ordinary local file.")
    return target


def validate_backup(payload: bytes) -> Snapshot:
    """Validate the exact private member before any Cast backup restore writes."""
    return _parse(payload)


def staged_restore_bytes(expected: Snapshot, payload: bytes) -> bytes:
    """Build a validated next generation, never rewind the on-disk CAS revision."""
    candidate = validate_backup(payload)
    if expected.revision >= 2**53 - 1:
        raise GuardedLibraryError("The guarded library revision limit has been reached.")
    data = _payload(expected.revision + 1, candidate.shows, candidate.retired)
    try:
        bounded_payload(data, max_bytes=MAX_BYTES)
        result = (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    except (UnicodeError, ValueError, RecursionError) as error:
        raise GuardedLibraryError("The guarded backup cannot be restored safely.") from error
    validate_backup(result)
    return result


@contextmanager
def restore_guard(data_dir: Path) -> Iterator[Snapshot]:
    """Hold the sidecar's own writer lock across Cast's staged multi-file restore."""
    from quill.core.storage import PathEscapeError

    path = data_dir.resolve() / FILENAME
    try:
        independent = lockable_path(data_dir, path) == path
    except (PathEscapeError, OSError, RuntimeError) as error:
        raise GuardedLibraryError("The guarded library path is not independent.") from error
    if not independent:
        raise GuardedLibraryError("The guarded library path is not independent.")
    with serialized_write(path, timeout_s=0.2):
        if data_dir.resolve() != path.parent:
            raise GuardedLibraryError("The guarded library path changed.")
        yield load(data_dir)
