"""Audiobookshelf's JSON, as plain frozen records.

Only the fields the apps use. Times are seconds as floats, the way the API
sends them (``duration``, ``currentTime``, a chapter's ``start``/``end``);
the wording module turns them into speech.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "MEDIA_BOOK",
    "MEDIA_PODCAST",
    "AudioTrack",
    "Chapter",
    "Episode",
    "Library",
    "LibraryItem",
    "ListPage",
    "MediaProgress",
    "PlaySession",
    "ServerInfo",
]

MEDIA_BOOK = "book"
MEDIA_PODCAST = "podcast"


@dataclass(frozen=True, slots=True)
class ServerInfo:
    """Who answered: the version, and the account the token belongs to."""

    version: str = ""
    user_name: str = ""
    user_id: str = ""


@dataclass(frozen=True, slots=True)
class Library:
    id: str
    name: str
    #: ``"book"`` or ``"podcast"``.
    media_type: str = MEDIA_BOOK

    @property
    def is_podcast(self) -> bool:
        return self.media_type == MEDIA_PODCAST


@dataclass(frozen=True, slots=True)
class MediaProgress:
    """The server's saved place in one book or episode."""

    current_time: float = 0.0
    duration: float = 0.0
    #: 0.0 to 1.0.
    progress: float = 0.0
    is_finished: bool = False
    last_update_ms: int = 0


@dataclass(frozen=True, slots=True)
class Chapter:
    start: float
    end: float
    title: str = ""


@dataclass(frozen=True, slots=True)
class AudioTrack:
    """One file of a book (a multi-file book has several, end to end)."""

    index: int
    start_offset: float
    duration: float
    content_url: str
    title: str = ""
    mime_type: str = ""


@dataclass(frozen=True, slots=True)
class Episode:
    id: str
    title: str
    duration: float = 0.0
    published_ms: int = 0
    description: str = ""
    progress: MediaProgress | None = None


@dataclass(frozen=True, slots=True)
class LibraryItem:
    """A book or a podcast in a library."""

    id: str
    library_id: str
    media_type: str
    title: str
    author: str = ""
    narrator: str = ""
    series: str = ""
    duration: float = 0.0
    description: str = ""
    chapters: tuple[Chapter, ...] = ()
    episodes: tuple[Episode, ...] = ()
    num_tracks: int = 0
    progress: MediaProgress | None = None

    @property
    def is_podcast(self) -> bool:
        return self.media_type == MEDIA_PODCAST


@dataclass(frozen=True, slots=True)
class ListPage:
    """One page of a library's items."""

    items: tuple[LibraryItem, ...]
    total: int
    page: int
    limit: int

    @property
    def has_more(self) -> bool:
        return self.limit > 0 and (self.page + 1) * self.limit < self.total


@dataclass(frozen=True, slots=True)
class PlaySession:
    """What ``POST /api/items/<id>/play`` answers: a session and its tracks."""

    id: str
    item_id: str
    episode_id: str = ""
    display_title: str = ""
    display_author: str = ""
    duration: float = 0.0
    current_time: float = 0.0
    tracks: tuple[AudioTrack, ...] = ()
    chapters: tuple[Chapter, ...] = field(default=())

    def track_at(self, position: float) -> AudioTrack | None:
        """The track holding *position* (seconds into the whole book)."""
        if not self.tracks:
            return None
        chosen = self.tracks[0]
        for track in self.tracks:
            if track.start_offset <= position:
                chosen = track
            else:
                break
        return chosen
