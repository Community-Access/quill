"""One book or episode being listened to, whichever app is playing it.

A play row opens a listening session on the server (:func:`open_playback`,
on a worker thread) and the app hands the result to its player. Everything
the player then needs is answered here, so Quill Radio and Quill Player do the
same arithmetic:

* **Which file, and where in it.** A multi-file book is several tracks end to
  end. The player plays one track at a time; :class:`Playback` maps between a
  position in the whole book and a position in the current track, and names
  the next track when one ends.
* **The address the engine opens** (:meth:`Playback.engine_url`) carries the
  token as ``?token=``, the server's documented method for media elements. The
  address the app *remembers* (:meth:`Playback.identity_url`) carries none, so
  history, resume points and favorites never hold a token.
* **The chapters of the current track**, in milliseconds from its start, as
  ``start_ms``/``title`` marks -- the shape both apps' chapter commands read.
* **Where to start.** Places queued while the server was unreachable are sent
  first (:func:`~quill.core.audiobookshelf.progress.flush_pending`), so the
  session opens at the newest place -- this computer's or the phone's,
  whichever came later.

The active playbacks are kept in a small in-process registry keyed by the
identity URL, so the app's playback hooks can find one from the station or
file they are playing.

wx-free, strict-typed.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.audiobookshelf.client import ServerClient, signed_url
from quill.core.audiobookshelf.errors import AbsError, AbsUnauthorizedError
from quill.core.audiobookshelf.models import AudioTrack, PlaySession
from quill.core.audiobookshelf.progress import (
    Outcome,
    PendingStore,
    SessionReporter,
    flush_pending,
)
from quill.core.audiobookshelf.servers import SavedServer, ServerStore

__all__ = [
    "SOURCE",
    "ChapterMark",
    "Playback",
    "active_for",
    "forget",
    "open_playback",
    "register",
]

#: The ``source`` a playing station or file carries, so every hook can tell
#: an Audiobookshelf play apart in one string comparison.
SOURCE = "Audiobookshelf"

#: How close to the end counts as finished, in seconds (the credits, the
#: publisher's outro).
FINISHED_MARGIN_SECONDS = 30.0


@dataclass(frozen=True, slots=True)
class ChapterMark:
    """A chapter as the players' chapter commands read one."""

    start_ms: int
    title: str


@dataclass
class Playback:
    server: SavedServer
    client: ServerClient
    session: PlaySession
    reporter: SessionReporter
    title: str
    author: str = ""
    track_index: int = 0
    #: Where to start, in seconds into the whole item.
    start_position: float = 0.0
    #: The data folder the server list lives in (to flag a refused sign-in).
    data_dir: Path | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # -- tracks -------------------------------------------------------------

    @property
    def track(self) -> AudioTrack:
        return self.session.tracks[self.track_index]

    @property
    def is_multi_track(self) -> bool:
        return len(self.session.tracks) > 1

    def select_track_for(self, position: float) -> AudioTrack:
        """Move to the track holding *position*; returns it."""
        for index, track in enumerate(self.session.tracks):
            if track.start_offset <= position:
                self.track_index = index
        return self.track

    def next_track(self) -> AudioTrack | None:
        """Advance to the following track, or ``None`` at the end of the book."""
        if self.track_index + 1 >= len(self.session.tracks):
            return None
        self.track_index += 1
        return self.track

    def local_seconds(self, position: float) -> float:
        """A whole-book position as seconds into the current track."""
        return max(0.0, position - self.track.start_offset)

    def global_seconds(self, local_ms: int) -> float:
        """A position in the current track (ms) as seconds into the whole item."""
        return self.track.start_offset + max(0, local_ms) / 1000.0

    def is_at_end(self, local_ms: int) -> bool:
        duration = self.session.duration
        return duration > 0 and self.global_seconds(local_ms) >= duration - FINISHED_MARGIN_SECONDS

    # -- addresses ----------------------------------------------------------

    def identity_url(self, track: AudioTrack | None = None) -> str:
        """The token-free address the app may remember."""
        return signed_url(self.server.address, (track or self.track).content_url, "")

    def engine_url(self, track: AudioTrack | None = None) -> str:
        """The address the engine opens: with the token. Never stored, never logged."""
        return self.client.stream_url((track or self.track).content_url)

    def display_name(self) -> str:
        if not self.is_multi_track:
            return self.title
        return f"{self.title}, part {self.track_index + 1} of {len(self.session.tracks)}"

    # -- chapters -----------------------------------------------------------

    def chapter_marks(self) -> list[ChapterMark]:
        """The chapters that fall in the current track, from its own start."""
        track = self.track
        end = track.start_offset + track.duration if track.duration > 0 else float("inf")
        marks: list[ChapterMark] = []
        for index, chapter in enumerate(self.session.chapters):
            if chapter.end <= track.start_offset or chapter.start >= end:
                continue
            start = max(0.0, chapter.start - track.start_offset)
            title = chapter.title or f"Chapter {index + 1}"
            marks.append(ChapterMark(int(start * 1000), title))
        return marks

    # -- progress -----------------------------------------------------------

    def report(self, local_ms: int, *, sequence: int, closing: bool = False) -> Outcome:
        """Send the place (worker thread). At the end, mark the item finished."""
        position = self.global_seconds(local_ms)
        finished = self.is_at_end(local_ms) and not self.is_multi_track_midway()
        outcome = self.reporter.report(
            position, sequence=sequence, closing=closing or finished, finished=finished
        )
        if outcome is Outcome.SIGN_IN_NEEDED and self.data_dir is not None:
            try:
                ServerStore(self.data_dir).mark_sign_in_needed(self.server.id)
            except OSError:
                pass
        return outcome

    def is_multi_track_midway(self) -> bool:
        return self.track_index + 1 < len(self.session.tracks)


def open_playback(
    data_dir: Path,
    server_id: str,
    item_id: str,
    episode_id: str = "",
    *,
    start: float | None = None,
    safe_mode: bool = False,
) -> Playback:
    """Open a session and decide where to start (worker thread; raises AbsError).

    *start* is a chapter's start in seconds, or ``None`` to resume where the
    server says the listener is.
    """
    from quill.core.audiobookshelf.browse import client_for

    store = ServerStore(data_dir)
    server = store.get(server_id)
    if server is None:
        raise AbsError("That server is no longer connected.")
    client = client_for(server, data_dir, safe_mode=safe_mode)
    if client is None:
        raise AbsUnauthorizedError("no sign-in")
    pending = PendingStore(data_dir)
    try:
        flush_pending(client, server_id, pending)
    except AbsError:
        pass  # the session request below says what is wrong, once
    session = client.start_session(item_id, episode_id)
    if not session.tracks:
        raise AbsError("This item has no audio the server can stream.")
    title = session.display_title or "Audiobookshelf"
    reporter = SessionReporter(client, server_id, session, pending, title=title)
    position = session.current_time if start is None else max(0.0, start)
    if session.duration > 0 and position >= session.duration - FINISHED_MARGIN_SECONDS:
        position = 0.0  # a finished book starts again from the top
    playback = Playback(
        server=server,
        client=client,
        session=session,
        reporter=reporter,
        title=title,
        author=session.display_author,
        start_position=position,
        data_dir=data_dir,
    )
    playback.select_track_for(position)
    return playback


_ACTIVE: dict[str, Playback] = {}
_REGISTRY_LOCK = threading.Lock()


def register(playback: Playback) -> str:
    """Remember *playback* under its current identity URL; returns that URL."""
    url = playback.identity_url()
    with _REGISTRY_LOCK:
        for key in [k for k, v in _ACTIVE.items() if v is playback]:
            del _ACTIVE[key]
        _ACTIVE[url] = playback
    return url


def active_for(url: str) -> Playback | None:
    with _REGISTRY_LOCK:
        return _ACTIVE.get(url)


def forget(url: str) -> None:
    with _REGISTRY_LOCK:
        _ACTIVE.pop(url, None)
