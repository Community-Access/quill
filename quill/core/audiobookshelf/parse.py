"""Audiobookshelf JSON into :mod:`.models` records -- defensively.

A self-hosted server can be any version from 2.0 on, and a reverse proxy can
answer in its place, so nothing here trusts a field to exist or to have the
type the documentation shows. A missing field is a blank, never a crash.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

from typing import Any

from quill.core.audiobookshelf.models import (
    MEDIA_BOOK,
    AudioTrack,
    Chapter,
    Episode,
    Library,
    LibraryItem,
    ListPage,
    MediaProgress,
    PlaySession,
    ServerInfo,
)

__all__ = [
    "parse_item",
    "parse_libraries",
    "parse_list_page",
    "parse_progress",
    "parse_progress_map",
    "parse_search",
    "parse_server_info",
    "parse_session",
    "version_tuple",
]


def _dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: object) -> list[Any]:
    return value if isinstance(value, list) else []


def _str(value: object) -> str:
    if value is None or isinstance(value, (dict, list)):
        return ""
    return str(value).strip()


def _float(value: object) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0
    return number if number == number and number >= 0 else 0.0  # NaN and negatives


def _int(value: object) -> int:
    return int(_float(value))


def version_tuple(version: str) -> tuple[int, ...]:
    """``"2.17.2"`` -> ``(2, 17, 2)``; anything unreadable -> ``()``."""
    parts: list[int] = []
    for piece in version.strip().lstrip("vV").split("."):
        digits = ""
        for ch in piece:
            if not ch.isdigit():
                break
            digits += ch
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)


def parse_server_info(payload: object) -> ServerInfo:
    """``/login`` or ``/api/authorize``: the version and the account."""
    data = _dict(payload)
    user = _dict(data.get("user"))
    settings = _dict(data.get("serverSettings"))
    return ServerInfo(
        version=_str(settings.get("version")),
        user_name=_str(user.get("username")),
        user_id=_str(user.get("id")),
    )


def parse_libraries(payload: object) -> list[Library]:
    data = payload if isinstance(payload, list) else _dict(payload).get("libraries")
    libraries: list[Library] = []
    for row in _list(data):
        entry = _dict(row)
        library_id = _str(entry.get("id"))
        if not library_id:
            continue
        libraries.append(
            Library(
                id=library_id,
                name=_str(entry.get("name")) or "Library",
                media_type=_str(entry.get("mediaType")) or MEDIA_BOOK,
            )
        )
    return libraries


def parse_progress(payload: object) -> MediaProgress | None:
    data = _dict(payload)
    if not data:
        return None
    return MediaProgress(
        current_time=_float(data.get("currentTime")),
        duration=_float(data.get("duration")),
        progress=min(1.0, _float(data.get("progress"))),
        is_finished=bool(data.get("isFinished")),
        last_update_ms=_int(data.get("lastUpdate")),
    )


def parse_progress_map(payload: object) -> dict[tuple[str, str], MediaProgress]:
    """``GET /api/me``'s ``mediaProgress``, keyed ``(item id, episode id or "")``."""
    found: dict[tuple[str, str], MediaProgress] = {}
    for row in _list(_dict(payload).get("mediaProgress")):
        entry = _dict(row)
        item_id = _str(entry.get("libraryItemId"))
        progress = parse_progress(entry)
        if item_id and progress is not None:
            found[(item_id, _str(entry.get("episodeId")))] = progress
    return found


def _chapters(rows: object) -> tuple[Chapter, ...]:
    chapters: list[Chapter] = []
    for row in _list(rows):
        entry = _dict(row)
        start = _float(entry.get("start"))
        end = _float(entry.get("end"))
        chapters.append(Chapter(start=start, end=max(end, start), title=_str(entry.get("title"))))
    chapters.sort(key=lambda chapter: chapter.start)
    return tuple(chapters)


def _episode(row: object) -> Episode | None:
    entry = _dict(row)
    episode_id = _str(entry.get("id"))
    if not episode_id:
        return None
    audio = _dict(entry.get("audioFile")) or _dict(entry.get("audioTrack"))
    return Episode(
        id=episode_id,
        title=_str(entry.get("title")) or "Untitled episode",
        duration=_float(entry.get("duration")) or _float(audio.get("duration")),
        published_ms=_int(entry.get("publishedAt")),
        description=_str(entry.get("subtitle")) or _str(entry.get("description")),
    )


def parse_item(payload: object, *, progress: MediaProgress | None = None) -> LibraryItem | None:
    """One library item, minified or expanded."""
    data = _dict(payload)
    item_id = _str(data.get("id"))
    if not item_id:
        return None
    media = _dict(data.get("media"))
    metadata = _dict(media.get("metadata"))
    media_type = _str(data.get("mediaType")) or MEDIA_BOOK
    episodes = tuple(e for e in (_episode(row) for row in _list(media.get("episodes"))) if e)
    episodes = tuple(sorted(episodes, key=lambda e: e.published_ms, reverse=True))
    tracks = _list(media.get("tracks")) or _list(media.get("audioFiles"))
    own_progress = parse_progress(data.get("userMediaProgress"))
    return LibraryItem(
        id=item_id,
        library_id=_str(data.get("libraryId")),
        media_type=media_type,
        title=_str(metadata.get("title")) or "Untitled",
        author=_str(metadata.get("authorName")) or _str(metadata.get("author")),
        narrator=_str(metadata.get("narratorName")),
        series=_str(metadata.get("seriesName")),
        duration=_float(media.get("duration")),
        description=_str(metadata.get("description")),
        chapters=_chapters(media.get("chapters")),
        episodes=episodes,
        num_tracks=len(tracks) or _int(media.get("numTracks")) or _int(media.get("numAudioFiles")),
        progress=own_progress or progress,
    )


def parse_list_page(
    payload: object, *, progress: dict[tuple[str, str], MediaProgress] | None = None
) -> ListPage:
    data = _dict(payload)
    known = progress or {}
    items = tuple(
        item
        for item in (
            parse_item(row, progress=known.get((_str(_dict(row).get("id")), "")))
            for row in _list(data.get("results"))
        )
        if item is not None
    )
    return ListPage(
        items=items,
        total=_int(data.get("total")) or len(items),
        page=_int(data.get("page")),
        limit=_int(data.get("limit")),
    )


def parse_search(
    payload: object, *, progress: dict[tuple[str, str], MediaProgress] | None = None
) -> list[LibraryItem]:
    """``/api/libraries/<id>/search``: the ``book`` or ``podcast`` matches."""
    data = _dict(payload)
    known = progress or {}
    found: list[LibraryItem] = []
    for key in ("book", "podcast"):
        for row in _list(data.get(key)):
            raw = _dict(row).get("libraryItem")
            item = parse_item(raw, progress=known.get((_str(_dict(raw).get("id")), "")))
            if item is not None:
                found.append(item)
    return found


def parse_session(payload: object) -> PlaySession | None:
    """``POST /api/items/<id>/play``: the session id, tracks and chapters."""
    data = _dict(payload)
    session_id = _str(data.get("id"))
    if not session_id:
        return None
    tracks: list[AudioTrack] = []
    for row in _list(data.get("audioTracks")):
        entry = _dict(row)
        url = _str(entry.get("contentUrl"))
        if not url:
            continue
        tracks.append(
            AudioTrack(
                index=_int(entry.get("index")),
                start_offset=_float(entry.get("startOffset")),
                duration=_float(entry.get("duration")),
                content_url=url,
                title=_str(entry.get("title")),
                mime_type=_str(entry.get("mimeType")),
            )
        )
    tracks.sort(key=lambda track: track.start_offset)
    return PlaySession(
        id=session_id,
        item_id=_str(data.get("libraryItemId")),
        episode_id=_str(data.get("episodeId")),
        display_title=_str(data.get("displayTitle")),
        display_author=_str(data.get("displayAuthor")),
        duration=_float(data.get("duration")),
        current_time=_float(data.get("currentTime")),
        tracks=tuple(tracks),
        chapters=_chapters(data.get("chapters")),
    )
