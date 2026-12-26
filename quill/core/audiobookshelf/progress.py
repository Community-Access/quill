"""Listening position, back to the server -- and never in the way of playback.

The point of the whole feature: the place a listener reached in Quill Radio is
the place the Audiobookshelf phone app opens at, and the other way round.

**While playing**, the open listening session is synced
(``POST /api/session/<id>/sync``) every :data:`SYNC_INTERVAL_SECONDS` and on
pause; on stop, on switching away and on close it is closed
(``POST /api/session/<id>/close``). A session the server no longer knows (it
restarted) is not an error: the place goes by ``PATCH /api/me/progress``
instead, which needs no session.

**At the end** the book is marked finished with the same PATCH.

**When the server cannot be reached** the report is kept in a small on-disk
queue (``<data>/audiobookshelf/pending_progress.json``), one entry per book or
episode, latest wins, and sent at the next chance. Before a queued place is
sent, the server's own saved place is read: if the server's is *newer* (the
listener carried on on their phone while Quill was offline) the queued one is
dropped, because sending it would rewind them.

Nothing here is called on the UI thread, and nothing here ever raises into
playback: every report answers with an :class:`Outcome`.

wx-free, strict-typed.
"""

from __future__ import annotations

import enum
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from quill.core.audiobookshelf.client import ServerClient
from quill.core.audiobookshelf.errors import (
    AbsError,
    AbsNotFoundError,
    AbsSafeModeError,
    AbsUnauthorizedError,
)
from quill.core.audiobookshelf.models import PlaySession
from quill.core.audiobookshelf.servers import store_dir

__all__ = [
    "SYNC_INTERVAL_SECONDS",
    "Outcome",
    "PendingProgress",
    "PendingStore",
    "SessionReporter",
    "flush_pending",
]

#: How often an open session is synced while playing.
SYNC_INTERVAL_SECONDS = 30.0
#: Positions are compared to this many seconds: a nudge smaller is not news.
_MIN_MOVE_SECONDS = 1.0
_FILE = "pending_progress.json"
_LOCK = threading.Lock()


class Outcome(enum.Enum):
    SENT = "sent"
    QUEUED = "queued"
    SKIPPED = "skipped"
    #: The server refused the sign-in: queued, and the server needs Sign In Again.
    SIGN_IN_NEEDED = "sign_in_needed"


@dataclass(frozen=True, slots=True)
class PendingProgress:
    server_id: str
    item_id: str
    episode_id: str
    current_time: float
    duration: float
    finished: bool
    #: When it was heard, in ms since the epoch -- compared with the server's
    #: ``lastUpdate`` so an older place never overwrites a newer one.
    recorded_ms: int
    title: str = ""

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.server_id, self.item_id, self.episode_id)


class PendingStore:
    """The queue of places not yet sent. Latest per book wins."""

    def __init__(self, data_dir: Path) -> None:
        self._path = store_dir(data_dir) / _FILE

    def load(self) -> list[PendingProgress]:
        from quill.core.storage import read_json

        data = read_json(self._path, {})
        found: list[PendingProgress] = []
        for row in data.get("pending", []) if isinstance(data, dict) else []:
            try:
                found.append(
                    PendingProgress(
                        server_id=str(row["server_id"]),
                        item_id=str(row["item_id"]),
                        episode_id=str(row.get("episode_id", "")),
                        current_time=float(row.get("current_time", 0.0)),
                        duration=float(row.get("duration", 0.0)),
                        finished=bool(row.get("finished", False)),
                        recorded_ms=int(row.get("recorded_ms", 0)),
                        title=str(row.get("title", "")),
                    )
                )
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
        return found

    def _write(self, rows: list[PendingProgress]) -> None:
        from quill.core.storage import write_json_atomic

        write_json_atomic(self._path, {"version": 1, "pending": [asdict(r) for r in rows]})

    def add(self, entry: PendingProgress) -> None:
        with _LOCK:
            rows = [r for r in self.load() if r.key != entry.key]
            rows.append(entry)
            self._write(rows)

    def discard(self, entry: PendingProgress) -> None:
        """Drop *entry* -- unless a newer place for the same book arrived meanwhile."""
        with _LOCK:
            rows = self.load()
            kept = [
                r for r in rows if not (r.key == entry.key and r.recorded_ms <= entry.recorded_ms)
            ]
            if len(kept) != len(rows):
                self._write(kept)

    def forget_server(self, server_id: str) -> None:
        with _LOCK:
            rows = self.load()
            kept = [r for r in rows if r.server_id != server_id]
            if len(kept) != len(rows):
                self._write(kept)

    def count(self, server_id: str = "") -> int:
        return sum(1 for r in self.load() if not server_id or r.server_id == server_id)


def _now_ms() -> int:
    return int(time.time() * 1000)


def flush_pending(client: ServerClient, server_id: str, store: PendingStore) -> int:
    """Send this server's queued places; returns how many are still waiting.

    Stops at the first failure to reach the server (the rest would fail too).
    An entry the server has since moved past is dropped, not sent.
    """
    for entry in [r for r in store.load() if r.server_id == server_id]:
        try:
            theirs = client.media_progress(entry.item_id, entry.episode_id)
            if theirs is not None and theirs.last_update_ms > entry.recorded_ms:
                store.discard(entry)  # newer elsewhere: sending ours would rewind them
                continue
            client.update_progress(
                entry.item_id,
                entry.episode_id,
                current_time=entry.current_time,
                duration=entry.duration,
                finished=entry.finished,
            )
        except AbsNotFoundError:
            store.discard(entry)  # the book is gone from the server
            continue
        except AbsError:
            break
        store.discard(entry)
    return store.count(server_id)


class SessionReporter:
    """One playing book or episode's reports to the server.

    Thread-safe: reports arrive from task-manager workers, possibly out of
    order, and an older report is never sent after a newer one.
    """

    def __init__(
        self,
        client: ServerClient,
        server_id: str,
        session: PlaySession,
        pending: PendingStore,
        *,
        title: str = "",
    ) -> None:
        self._client = client
        self._server_id = server_id
        self._session = session
        self._pending = pending
        self._title = title
        self._lock = threading.Lock()
        self._sequence = 0
        self._sent_sequence = 0
        self._last_wall = time.monotonic()
        self._last_position = session.current_time
        self._session_open = True
        self._finished = False

    @property
    def session(self) -> PlaySession:
        return self._session

    @property
    def finished(self) -> bool:
        return self._finished

    def next_sequence(self) -> int:
        """Stamp a report on the UI thread, so order is the order things happened."""
        with self._lock:
            self._sequence += 1
            return self._sequence

    def report(
        self,
        position: float,
        *,
        sequence: int,
        closing: bool = False,
        finished: bool = False,
    ) -> Outcome:
        """Tell the server where playback is (*position*: seconds into the whole item)."""
        duration = self._session.duration
        with self._lock:
            if sequence <= self._sent_sequence:
                return Outcome.SKIPPED
            if self._finished and not finished:
                return Outcome.SKIPPED
            moved = abs(position - self._last_position) >= _MIN_MOVE_SECONDS
            if not (moved or closing or finished):
                return Outcome.SKIPPED
            now = time.monotonic()
            # Time listened is wall time since the last report, never more than
            # the position moved at the fastest speed: a seek is not listening.
            listened = min(now - self._last_wall, max(0.0, position - self._last_position) + 1.0)
            self._sent_sequence = sequence
            self._last_wall = now
            self._last_position = position
            if finished:
                self._finished = True
            session_open = self._session_open
            if closing or finished:
                self._session_open = False
        try:
            if session_open:
                try:
                    send = (
                        self._client.close_session
                        if closing or finished
                        else self._client.sync_session
                    )
                    send(
                        self._session.id,
                        current_time=position,
                        time_listened=listened,
                        duration=duration,
                    )
                except AbsNotFoundError:
                    # The server restarted and forgot the session: the place
                    # still goes, without one.
                    with self._lock:
                        self._session_open = False
                    self._patch(position, duration, finished)
                    return Outcome.SENT
                if finished:
                    self._patch(position, duration, True)  # closing does not mark it
                return Outcome.SENT
            self._patch(position, duration, finished)
            return Outcome.SENT
        except AbsSafeModeError:
            return Outcome.SKIPPED
        except AbsUnauthorizedError:
            self._queue(position, duration, finished)
            return Outcome.SIGN_IN_NEEDED
        except AbsError:
            self._queue(position, duration, finished)
            return Outcome.QUEUED

    def _patch(self, position: float, duration: float, finished: bool) -> None:
        self._client.update_progress(
            self._session.item_id,
            self._session.episode_id,
            current_time=position,
            duration=duration,
            finished=finished,
        )

    def _queue(self, position: float, duration: float, finished: bool) -> None:
        try:
            self._pending.add(
                PendingProgress(
                    server_id=self._server_id,
                    item_id=self._session.item_id,
                    episode_id=self._session.episode_id,
                    current_time=position,
                    duration=duration,
                    finished=finished,
                    recorded_ms=_now_ms(),
                    title=self._title,
                )
            )
        except OSError:
            return  # a full disk costs the place, never the playback
