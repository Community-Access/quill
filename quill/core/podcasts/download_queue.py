"""The podcast episode download queue: its own thread, resumable transfers,
and two independent pause controls.

Runs on a dedicated background worker thread rather than the shared
``QuillTaskManager`` pool, so a backlog of podcast downloads never competes
with or slows down other QUILL background work (AI calls, transcription,
etc.) for a pool slot.

Two genuinely independent pause controls, not one setting wearing two hats:

- :meth:`PodcastDownloadQueue.pause_all` / :meth:`resume_all` stop the worker
  from *starting* new transfers; anything already mid-transfer keeps running
  to completion.
- :meth:`PodcastDownloadQueue.pause_item` / :meth:`resume_item` halt one
  specific transfer immediately, wherever it is (queued-but-not-started, or
  actively downloading) -- resuming continues from the partial bytes already
  on disk via an HTTP ``Range`` request when the server supports it, falling
  back to a clean restart when it doesn't.

wx-free, strict-typed. All callbacks fire on the worker thread; callers that
touch wx must marshal back to the UI thread themselves (e.g. via
``wx.CallAfter``), the same contract QUILL's other background workers use.
"""

from __future__ import annotations

import errno
import heapq
import http.client
import logging
import ssl
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC
from pathlib import Path

from quill.core import http_client, net_public
from quill.core.error_codes import CodedError
from quill.core.podcasts import feed_auth, feed_problems, transport
from quill.core.podcasts.download_support import DownloadItem as DownloadItem
from quill.core.podcasts.download_support import DownloadStatus as DownloadStatus
from quill.core.podcasts.download_support import (
    content_length,
    discard,
    finish,
    free_space_text,
    log_failure,
    range_start,
    range_total,
    read_text,
    reason,
)

_log = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 20.0
_CHUNK_BYTES = 65536
#: How often a download's progress reaches the listener, at most. Every chunk is
#: 64 KB, so reporting each one sent a 60 MB episode's progress about a thousand
#: times, and each report is work on the UI thread (the status bar, the manager
#: window): on a fast line the window stalled until the download ended (Chris
#: Nova, 2026-11-18). Twice a second is still a live progress readout.
PROGRESS_INTERVAL_SECONDS = 0.5
_MAX_CONCURRENT = 3


def _now_iso() -> str:
    from datetime import datetime

    return datetime.now(UTC).isoformat(timespec="seconds")


class DownloadError(CodedError):
    """A podcast episode download failed outright (not paused/cancelled)."""

    code = "QUILL-PODCASTS-DOWNLOAD-FAILED"

    #: What kind of failure: "network" (worth trying again), "disk" (this
    #: computer could not write the file) or "refused" (the server said no).
    kind = "network"


class DownloadDiskError(DownloadError):
    """The episode could not be written here: usually the disk is full.

    Reported as such, and never retried: trying again fills the same disk.
    Before 2026-11-18 this read "Download connection dropped" and was retried
    five times (Jessica Dail, on a BrailleNote Evolve with little free space).
    """

    code = "QUILL-PODCASTS-DOWNLOAD-DISK"
    kind = "disk"


class DownloadRefusedError(DownloadError):
    """A prohibited destination or a server refusal, such as not found or gone.

    Not retried either; the same request gets the same answer.
    """

    code = "QUILL-PODCASTS-DOWNLOAD-REFUSED"
    kind = "refused"


#: HTTP answers that may come right on another try.
_RETRYABLE_HTTP = frozenset({408, 425, 429, 500, 502, 503, 504})


def _fetch_chunked(
    url: str,
    destination: Path,
    *,
    auth_header: str = "",
    pause_event: threading.Event,
    cancel_event: threading.Event,
    on_progress: Callable[[int, int], None],
) -> DownloadStatus:
    """One resumable public HTTP(S) download -- the reviewed egress site.

    Reads in bounded chunks so pause/cancel take effect within one chunk,
    not only between whole-file attempts.
    """
    if not transport.is_allowed(url):
        raise DownloadRefusedError("An episode link must start with https:// or http://.")
    # Bytes go to "<episode>.part", renamed over the episode only when complete
    # (#2421, #3679); a sidecar holds the ETag the partial belongs to and a resume
    # sends it as If-Range, so a changed episode restarts instead of splicing (#3019).
    part = destination.with_name(destination.name + ".part")
    meta = part.with_name(part.name + ".meta")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        resume_from = part.stat().st_size if part.exists() else 0
        validator = read_text(meta) if resume_from else ""
        if resume_from and not validator:
            discard(part, meta)  # nothing proves the partial is the same episode
            resume_from = 0
    except OSError as error:
        raise _disk_error(destination, error) from error
    headers = {"User-Agent": http_client.podcast_user_agent()}
    if auth_header:
        headers["Authorization"] = auth_header
    if resume_from:
        headers["Range"] = f"bytes={resume_from}-"
        headers["If-Range"] = validator
    written = resume_from
    total = 0
    resumed = False
    try:
        try:
            request = urllib.request.Request(url, headers=headers)
        except ValueError as error:
            raise DownloadRefusedError("The episode address is not valid.") from error
        with feed_auth.urlopen_auth_safe(request, timeout=_TIMEOUT_SECONDS, enclosure=True) as resp:
            resumed = bool(resume_from) and getattr(resp, "status", 200) == 206
            if resumed and range_start(resp.headers.get("Content-Range")) not in (
                None,
                resume_from,
            ):
                discard(part, meta)
                raise DownloadError("The server resumed from the wrong place; starting over.")
            written = resume_from if resumed else 0
            declared = content_length(resp.headers.get("Content-Length"))
            total = written + declared
            mode = "ab" if resumed else "wb"
            try:
                if not resumed:
                    new_validator = (
                        resp.headers.get("ETag") or resp.headers.get("Last-Modified") or ""
                    ).strip()
                    if new_validator:
                        meta.write_text(new_validator, encoding="utf-8")
                    else:
                        meta.unlink(missing_ok=True)
                handle = open(part, mode)  # noqa: SIM115 - closed below
            except OSError as error:
                raise _disk_error(destination, error) from error
            with handle:
                while True:
                    if cancel_event.is_set():
                        return "cancelled"
                    if pause_event.is_set():
                        return "paused"
                    chunk = resp.read(_CHUNK_BYTES)
                    if not chunk:
                        break
                    try:
                        handle.write(chunk)
                    except OSError as error:
                        raise _disk_error(destination, error) from error
                    written += len(chunk)
                    on_progress(written, total)
        if declared and written < total:
            # The connection closed early: not a finished episode. The .part and
            # its validator stay, so the reconnect resumes where this stopped.
            raise DownloadError("The download connection dropped before the episode finished.")
        finish(part, meta, destination, lambda e: _disk_error(destination, e))
        return "completed"
    except DownloadError:
        raise
    except net_public.RefusedAddress as error:
        raise DownloadRefusedError(str(error)) from error
    except urllib.error.HTTPError as error:
        if error.code == 416 and resume_from:
            # Range Not Satisfiable: the partial is as long as the file, or longer.
            if range_total(error.headers) == resume_from:
                finish(part, meta, destination, lambda e: _disk_error(destination, e))
                return "completed"
            discard(part, meta)
            return _fetch_chunked(
                url,
                destination,
                auth_header=auth_header,
                pause_event=pause_event,
                cancel_event=cancel_event,
                on_progress=on_progress,
            )
        log_failure(url, destination, error, written, total, resume_from, resumed)
        if error.code in _RETRYABLE_HTTP:
            raise DownloadError(
                f"The podcast's server was busy or failed (HTTP {error.code})."
            ) from error
        if error.code in (404, 410):
            # The publisher took this one episode down (Boom: A Serial Drama's
            # newest answered 410, iACast's 404, while older ones downloaded).
            # Said as what it is, so nobody waits for a retry that cannot help.
            raise DownloadRefusedError(
                "This episode is no longer on the publisher's server "
                f"(HTTP {error.code}). Older episodes may still download; "
                "the publisher may put it back. Hide Episode (Ctrl+Delete) takes "
                "it out of the list; Show Hidden Episodes brings it back."
            ) from error
        raise DownloadRefusedError(
            f"The podcast's server refused the episode (HTTP {error.code})."
        ) from error
    except (
        urllib.error.URLError,
        TimeoutError,
        ssl.SSLError,
        OSError,
        http.client.HTTPException,
    ) as error:
        log_failure(url, destination, error, written, total, resume_from, resumed)
        if feed_problems.classify(error).kind == feed_problems.CERTIFICATE:  # not a dropped line
            raise DownloadError(feed_problems.sentence_for(feed_problems.CERTIFICATE)) from error
        raise DownloadError(f"The download connection dropped: {reason(error)}") from error


def _disk_error(destination: Path, error: OSError) -> DownloadDiskError:
    free = free_space_text(destination.parent)
    _log.warning(
        "Podcast download could not write %s: %s (errno %s, %s)",
        destination.name,
        type(error).__name__,
        error.errno,
        free or "free space unknown",
    )
    if error.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", -1)):
        return DownloadDiskError(
            f"The disk is full{f' ({free})' if free else ''}. Free some space, "
            "or delete episodes you have played, then download again."
        )
    return DownloadDiskError(
        f"Could not save the episode on this computer: {error.strerror or error}"
        f"{f' ({free})' if free else ''}."
    )


class PodcastDownloadQueue:
    """Owns the one background download worker for the whole app.

    **Every state question is O(1)** (F-09). A row asks about its own download
    through :meth:`get` (a dict lookup); the status bar's "3 of 40" asks
    :meth:`count` rather than copying and scanning the whole session's history
    on every progress tick; and the worker finds the next item to start from a
    heap of queued items in enqueue order, rather than walking past every
    finished download from the top each time. All three are kept current by
    :meth:`_set_status`, the one place an item's status changes.
    """

    def __init__(
        self,
        *,
        max_concurrent: int = _MAX_CONCURRENT,
        on_status_changed: Callable[[DownloadItem], None] | None = None,
        on_completed: Callable[[DownloadItem], None] | None = None,
        on_reconnect: Callable[[DownloadItem, int, int], None] | None = None,
        reconnect_enabled: bool = True,
        reconnect_max_attempts: int = 5,
        reconnect_wait_seconds: float = 10.0,
        progress_interval: float = PROGRESS_INTERVAL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._progress_interval = max(0.0, progress_interval)
        self._clock = clock
        self._max_concurrent = max(1, max_concurrent)
        self._on_status_changed = on_status_changed or (lambda _item: None)
        self._on_completed = on_completed or (lambda _item: None)
        #: (item, attempt, max_attempts) -- announced so a listening user
        #: knows a drop was noticed and is being handled, not just stuck.
        self._on_reconnect = on_reconnect or (lambda _item, _attempt, _max: None)
        self._reconnect_enabled = reconnect_enabled
        self._reconnect_max_attempts = max(0, reconnect_max_attempts)
        self._reconnect_wait_seconds = max(1.0, reconnect_wait_seconds)
        self._items: dict[str, DownloadItem] = {}
        # A replacement can be queued while its cancelled predecessor still
        # owns the file. Only the worker releasing it may schedule that retry.
        self._writing: set[str] = set()
        #: How many items are in each status, kept by :meth:`_set_status`.
        self._counts: dict[str, int] = {}
        #: Queued items as ``(enqueue sequence, item id)``; stale entries (the
        #: item has since started, paused or gone) are skipped when popped.
        self._queued_heap: list[tuple[int, str]] = []
        self._sequence: dict[str, int] = {}
        self._next_sequence = 0
        self._lock = threading.Lock()
        self._all_paused = False
        self._wake = threading.Event()
        self._active_count = 0
        self._shutdown = False
        self._worker = threading.Thread(
            target=self._run, name="quill-podcast-downloads", daemon=True
        )
        self._worker.start()

    def set_reconnect_settings(
        self, *, enabled: bool, max_attempts: int, wait_seconds: float
    ) -> None:
        """Live-update from Podcast Settings -- takes effect on the next
        drop, no restart needed."""
        self._reconnect_enabled = enabled
        self._reconnect_max_attempts = max(0, max_attempts)
        self._reconnect_wait_seconds = max(1.0, wait_seconds)

    # -- public API -----------------------------------------------------

    def enqueue(
        self,
        item_id: str,
        *,
        show_id: str,
        episode_guid: str,
        url: str,
        destination: Path,
        auth_header: str = "",
    ) -> DownloadItem:
        item = DownloadItem(
            item_id=item_id,
            show_id=show_id,
            episode_guid=episode_guid,
            url=url,
            destination=destination,
            auth_header=auth_header,
        )
        with self._lock:
            # Reinsert at the end so the Status page follows the same order
            # as the worker, with just one row for each current item.
            replaced = self._items.pop(item_id, None)
            if replaced is not None:
                replaced._cancel_event.set()
                self._counts[replaced.status] = self._counts.get(replaced.status, 1) - 1
            self._items[item_id] = item
            self._sequence[item_id] = self._next_sequence
            self._next_sequence += 1
            self._counts[item.status] = self._counts.get(item.status, 0) + 1
            if item_id not in self._writing:
                heapq.heappush(self._queued_heap, (self._sequence[item_id], item_id))
        self._wake.set()
        self._on_status_changed(item)
        return item

    def snapshot(self) -> list[DownloadItem]:
        """The latest entry for each item this session, in enqueue order (the
        Status page's download-task rows read this)."""
        with self._lock:
            return list(self._items.values())

    def waiting_items(self) -> list[DownloadItem]:
        """Waiting transfers in the order the scheduler will start them."""
        with self._lock:
            return self._waiting_items()

    def _waiting_items(self) -> list[DownloadItem]:
        return sorted(
            (item for item in self._items.values() if item.status == "queued"),
            key=lambda item: self._sequence[item.item_id],
        )

    def prioritize_waiting(self, item_id: str, action: str) -> tuple[int, int] | None:
        """Move a waiting item and return its one-based position and queue size.

        Keep individually paused and active items in their existing state. A
        queued replacement can change position even while its old worker owns
        the file; only the old worker may release it into the scheduler.
        """
        if action not in {"up", "down", "front"}:
            raise ValueError("Unknown waiting-download move")
        with self._lock:
            rows = self._waiting_items()
            old = next((i for i, item in enumerate(rows) if item.item_id == item_id), -1)
            if old < 0:
                return None
            new = {"up": max(0, old - 1), "down": min(len(rows) - 1, old + 1), "front": 0}[action]
            if new != old:
                # Reuse the same slots; leave paused items' positions alone.
                slots = [self._sequence[item.item_id] for item in rows]
                rows.insert(new, rows.pop(old))
                for item, slot in zip(rows, slots, strict=True):
                    self._sequence[item.item_id] = slot
                self._queued_heap = [
                    (self._sequence[item.item_id], item.item_id)
                    for item in rows
                    if item.item_id not in self._writing
                ]
                heapq.heapify(self._queued_heap)
        self._wake.set()
        return new + 1, len(rows)

    def move_waiting(self, move: Callable[[DownloadItem], Path | None]) -> int:
        """Re-point each queued or paused download to *move*'s path (None leaves
        it), under the lock so none starts half-moved. Returns how many moved."""
        moved = 0
        with self._lock:
            for item in self._items.values():
                if item.status in ("queued", "paused") and (target := move(item)):
                    item.destination, moved = target, moved + 1
        return moved

    def pause_all(self) -> None:
        """Stop starting new transfers; anything already mid-transfer keeps
        running to completion (podcasts.md §4, control 1)."""
        with self._lock:
            self._all_paused = True

    def resume_all(self) -> None:
        with self._lock:
            self._all_paused = False
        self._wake.set()

    @property
    def all_paused(self) -> bool:
        with self._lock:
            return self._all_paused

    def pause_item(self, item_id: str) -> bool:
        """Halt this one transfer immediately, wherever it is
        (podcasts.md §4, control 2)."""
        with self._lock:
            item = self._items.get(item_id)
            if item is None or item.status in ("completed", "cancelled"):
                return False
            item._pause_event.set()
            if item.status == "queued":
                self._set_status(item, "paused")
        self._on_status_changed(item)
        return True

    def resume_item(self, item_id: str) -> bool:
        with self._lock:
            item = self._items.get(item_id)
            if item is None or item.status not in ("paused",):
                return False
            item._pause_event.clear()
            self._set_status(item, "queued")
        self._on_status_changed(item)
        self._wake.set()
        return True

    def cancel_item(self, item_id: str) -> bool:
        with self._lock:
            item = self._items.get(item_id)
            if item is None:
                return False
            item._cancel_event.set()
            if item.status in ("queued", "paused"):
                self._set_status(item, "cancelled")
        self._on_status_changed(item)
        return True

    def cancel_show(self, show_id: str) -> int:
        """Cancel a subscription's transfers, including legacy and qualified item ids."""
        with self._lock:
            items = [
                item
                for item in self._items.values()
                if item.show_id == show_id and item.status not in ("completed", "cancelled")
            ]
            for item in items:
                item._cancel_event.set()
                if item.status in ("queued", "paused"):
                    self._set_status(item, "cancelled")
        for item in items:
            self._on_status_changed(item)
        return len(items)

    def get(self, item_id: str) -> DownloadItem | None:
        with self._lock:
            return self._items.get(item_id)

    def active_count(self) -> int:
        """How many items are currently downloading (for a status summary)."""
        return self.count("downloading")

    def count(self, status: str) -> int:
        """How many items are in *status* -- O(1), for a status cell on every tick."""
        with self._lock:
            return max(0, self._counts.get(status, 0))

    def _set_status(self, item: DownloadItem, status: DownloadStatus) -> None:
        """The one place an item's status changes. Call with the lock held."""
        if item.status == status:
            return
        if self._items.get(item.item_id) is item:
            self._counts[item.status] = self._counts.get(item.status, 1) - 1
            self._counts[status] = self._counts.get(status, 0) + 1
            if status == "queued" and item.item_id not in self._writing:
                sequence = self._sequence.get(item.item_id, self._next_sequence)
                heapq.heappush(self._queued_heap, (sequence, item.item_id))
        item.status = status

    def shutdown(self) -> None:
        with self._lock:
            self._shutdown = True
            for item in self._items.values():
                if item.status not in ("completed", "failed", "cancelled"):
                    item._cancel_event.set()
        self._wake.set()

    # -- worker -----------------------------------------------------------

    def _next_startable(self) -> DownloadItem | None:
        with self._lock:
            if self._all_paused or self._active_count >= self._max_concurrent:
                return None
            while self._queued_heap:
                sequence, item_id = heapq.heappop(self._queued_heap)
                item = self._items.get(item_id)
                if (
                    item is None
                    or item.status != "queued"
                    or self._sequence.get(item_id) != sequence
                ):
                    continue  # started, paused, cancelled or replaced since
                self._set_status(item, "downloading")
                item.started_at = _now_iso()
                self._writing.add(item_id)
                self._active_count += 1
                return item
            return None

    def _run(self) -> None:
        while not self._shutdown:
            item = self._next_startable()
            if item is None:
                self._wake.wait(timeout=1.0)
                self._wake.clear()
                continue
            self._on_status_changed(item)
            threading.Thread(
                target=self._run_one,
                args=(item,),
                daemon=True,
                name=f"quill-podcast-dl-{item.item_id}",
            ).start()

    def _maybe_reconnect(self, item: DownloadItem) -> bool:
        """After a dropped connection: wait and report True if this item
        should retry (the partial file stays on disk -- the next
        ``_fetch_chunked`` call resumes via Range); False to give up."""
        if not self._reconnect_enabled or item._cancel_event.is_set():
            return False
        attempt = item.reconnect_attempts + 1
        if attempt > self._reconnect_max_attempts:
            return False
        item.reconnect_attempts = attempt
        with self._lock:  # still active, not a hard failure, while retrying
            self._set_status(item, "downloading")
        self._on_status_changed(item)
        self._on_reconnect(item, attempt, self._reconnect_max_attempts)
        # Interruptible wait: a cancel during the pause must not block shutdown.
        item._cancel_event.wait(self._reconnect_wait_seconds)
        return not item._cancel_event.is_set()

    def _run_one(self, item: DownloadItem) -> None:
        last_report = [float("-inf")]

        def progress(written: int, total: int) -> None:
            item.bytes_downloaded = written
            item.total_bytes = total
            # The counts stay exact on the item; only the listener is told less
            # often: at most every progress_interval, and always at the last byte.
            now = self._clock()
            finished = bool(total) and written >= total
            if not item._cancel_event.is_set() and (
                finished or now - last_report[0] >= self._progress_interval
            ):
                last_report[0] = now
                self._on_status_changed(item)

        result: DownloadStatus = "failed"
        try:
            while True:
                try:
                    result = _fetch_chunked(
                        item.url,
                        item.destination,
                        auth_header=item.auth_header,
                        pause_event=item._pause_event,
                        cancel_event=item._cancel_event,
                        on_progress=progress,
                    )
                    break
                except DownloadError as error:
                    item.error_message = str(error)
                    item.error_kind = error.kind
                    _log.warning(
                        "Podcast download failed for %s (%s, attempt %d, %d active): %s",
                        item.item_id,
                        error.kind,
                        item.reconnect_attempts + 1,
                        self._active_count,
                        error,
                    )
                    # A full disk or a refusal comes back the same on every try.
                    if error.kind != "network" or not self._maybe_reconnect(item):
                        result = "cancelled" if item._cancel_event.is_set() else "failed"
                        break
                    # Partial bytes stay on disk; the retried _fetch_chunked call
                    # resumes via Range, same as a manual Resume would.
                    continue
        except Exception as error:  # noqa: BLE001 - the slot must always be freed
            item.error_message = f"The download stopped unexpectedly: {reason(error)}"
            item.error_kind = "network"
            _log.exception("Podcast download crashed for %s", item.item_id)
            result = "cancelled" if item._cancel_event.is_set() else "failed"
        finally:
            item.finished_at = _now_iso()
            with self._lock:
                self._set_status(item, result)
                self._active_count = max(0, self._active_count - 1)
                self._writing.discard(item.item_id)
                current = self._items.get(item.item_id)
                if current is not None and current is not item and current.status == "queued":
                    heapq.heappush(self._queued_heap, (self._sequence[item.item_id], item.item_id))
            self._wake.set()
        if current is not item:
            return
        self._on_status_changed(item)
        if result == "completed":
            self._on_completed(item)
