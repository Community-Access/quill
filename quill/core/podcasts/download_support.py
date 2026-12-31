"""Small helpers the podcast download queue leans on (family #3846).

Kept out of ``download_queue`` so that module stays inside its size budget: the
free-space readout, the failure log line, header parsing, and the ``.part`` /
validator-sidecar handling that makes a podcast download atomic and resumable
only against the same file (#2421, #3019, #3679). wx-free.
"""

from __future__ import annotations

import heapq
import logging
import os
import shutil
import threading
import urllib.parse
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from quill.core.download import strong_validator
from quill.core.error_codes import CodedError

_log = logging.getLogger("quill.core.podcasts.download_queue")


DownloadStatus = Literal["queued", "downloading", "paused", "completed", "failed", "cancelled"]


@dataclass(slots=True)
class DownloadItem:
    """One queued/in-flight/finished episode download."""

    item_id: str
    show_id: str
    episode_guid: str
    url: str
    destination: Path
    status: DownloadStatus = "queued"
    bytes_downloaded: int = 0
    total_bytes: int = 0
    error_message: str = ""
    #: ISO timestamps for the Status page's task rows ("" until reached).
    started_at: str = ""
    finished_at: str = ""
    #: How many reconnect attempts this item has used after a dropped
    #: connection (0 = still on the first, uninterrupted attempt).
    reconnect_attempts: int = 0
    #: The last failure's kind: "" (none), "network", "disk" or "refused".
    error_kind: str = ""
    #: Ready "Authorization" header value for private feeds ("" = none).
    #: Computed by the enqueueing UI via feed_auth.auth_header_for_url, so
    #: the same-host gate has already been applied by the time it's here.
    #: Session-only by construction (DownloadItem is never persisted), and
    #: repr=False so a logged/debugged item can never print the credential.
    auth_header: str = field(default="", repr=False)
    public_collection_only: bool = False
    _pause_event: threading.Event = field(default_factory=threading.Event, repr=False)
    _cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)


def free_space_text(folder: Path) -> str:
    """ "120 MB free" for the drive *folder* is on, or "" when it cannot be read."""
    try:
        free = shutil.disk_usage(folder if folder.exists() else folder.parent).free
    except OSError:
        return ""
    if free >= 1024**3:
        return f"{free / 1024**3:.1f} GB free"
    return f"{free // 1024**2} MB free"


def content_length(value: str | None) -> int:
    """A Content-Length header as a count; 0 (unknown) when absent or malformed."""
    try:
        return max(0, int(value)) if value else 0
    except ValueError:
        return 0


def reason(error: BaseException) -> str:
    reason = getattr(error, "reason", None)
    return str(reason or error) or type(error).__name__


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def discard(*paths: Path) -> None:
    for path in paths:
        try:
            path.unlink()
        except OSError:
            pass


def finish(part: Path, meta: Path, destination: Path, wrap: Callable[[OSError], Exception]) -> None:
    """Replace the episode with the finished download, atomically.

    A failure comes back as ``wrap(error)`` (a full disk reads differently).
    """
    try:
        os.replace(part, destination)
    except OSError as error:
        raise wrap(error) from error
    discard(meta)


def range_start(value: str | None) -> int | None:
    """The first byte of a ``Content-Range: bytes A-B/N`` answer, if stated."""
    raw = (value or "").strip().lower()
    if not raw.startswith("bytes "):
        return None
    head = raw[6:].split("-", 1)[0]
    return int(head) if head.isdigit() else None


def range_total(headers: object) -> int | None:
    """N from ``Content-Range: bytes A-B/N`` (or a 416's ``*/N``), or None."""
    getter = getattr(headers, "get", None)
    raw = str(getter("Content-Range") or "") if getter else ""
    tail = raw.strip().rpartition("/")[2]
    return int(tail) if tail.isdigit() else None


#: How much of the partial is asked for again, and compared, when a server
#: gives nothing that can prove it still has the same file.
OVERLAP_BYTES = 16384


@dataclass(frozen=True, slots=True)
class ResumeProof:
    """What the sidecar beside a ``.part`` says about the file it came from.

    *validator* is safe to send as ``If-Range``. Without one, *total* (and
    *weak_tag*, if the server sent one) must match the answer, and so must the
    end of the partial (:func:`confirm_resume`).
    """

    validator: str = ""
    total: int = 0
    weak_tag: str = ""

    def asks_from(self, have: int) -> int | None:
        """The byte to resume from with *have* bytes kept, or None to start over."""
        if self.validator:
            return have
        return max(0, have - OVERLAP_BYTES) if 0 < have <= self.total else None


def save_proof(meta: Path, headers: Mapping[str, str], total: int) -> None:
    validator = strong_validator(headers)
    if validator:
        meta.write_text(validator, encoding="utf-8")
    elif total:
        meta.write_text(f"total={total}\n{(headers.get('ETag') or '').strip()}", encoding="utf-8")
    else:
        meta.unlink(missing_ok=True)


def read_proof(meta: Path) -> ResumeProof:
    text = read_text(meta)
    if text.startswith("total="):
        size, _, tag = text[6:].partition("\n")
        return ResumeProof(total=content_length(size), weak_tag=tag.strip())
    # A weak ETag alone was saved before 2026-12-31. It proves nothing.
    return ResumeProof() if text.startswith("W/") else ResumeProof(validator=text)


class StalePartial(CodedError):
    """The kept partial is not the start of the file the server has now."""

    code = "QUILL-PODCASTS-DOWNLOAD-STALE"


def confirm_resume(resp: Any, part: Path, proof: ResumeProof, asked: int | None, have: int) -> int:
    """Raise :class:`StalePartial` unless a 206 carries on the same file.

    With a validator the server has vouched for the file, and only the place is
    checked. Without one, the repeated bytes are read off *resp* and compared,
    so what is left starts at *have*. Returns how many were repeated.
    """
    start = range_start(resp.headers.get("Content-Range"))
    if proof.validator:
        if start not in (None, asked):
            raise StalePartial
        return 0
    if asked is None or start != asked or range_total(resp.headers) != proof.total:
        raise StalePartial
    if proof.weak_tag and (resp.headers.get("ETag") or "").strip() != proof.weak_tag:
        raise StalePartial
    again = b""
    while len(again) < have - asked:
        chunk = resp.read(have - asked - len(again))
        if not chunk:
            raise ConnectionError("the server closed it before the download resumed")
        again += chunk
    with part.open("rb") as kept:
        kept.seek(asked)
        if kept.read(have - asked) != again:
            raise StalePartial
    return have - asked


def log_failure(
    url: str,
    destination: Path,
    error: BaseException,
    written: int,
    total: int,
    resume_from: int,
    resumed: bool,
) -> None:
    """Everything a dropped download report needs, in the diagnostic log.

    The host only (never the path or query, which can carry a private feed's
    token), the error's type and errno or HTTP status, how far it got, whether
    the server honoured a resume, and the free space where it was writing.
    """
    host = urllib.parse.urlsplit(url).hostname or "?"
    _log.warning(
        "Podcast download stopped: host=%s error=%s errno=%s http=%s "
        "bytes=%d of %s resume_from=%d resumed=%s %s",
        host,
        type(error).__name__,
        getattr(error, "errno", None),
        getattr(error, "code", None),
        written,
        total or "unknown",
        resume_from,
        resumed,
        free_space_text(destination.parent) or "free space unknown",
    )


def utc_timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def waiting_items(items: Iterable[DownloadItem], sequence: dict[str, int]) -> list[DownloadItem]:
    return sorted(
        (item for item in items if item.status == "queued"), key=lambda item: sequence[item.item_id]
    )


def reorder_waiting(
    item_id: str,
    action: str,
    items: Iterable[DownloadItem],
    sequence: dict[str, int],
    writing: set[str],
    queued_heap: list[tuple[int, str]],
) -> tuple[int, int] | None:
    """Move a waiting item under the queue lock; return its position and total."""
    if action not in {"up", "down", "front"}:
        raise ValueError("Unknown waiting-download move")
    rows = waiting_items(items, sequence)
    old = next((i for i, item in enumerate(rows) if item.item_id == item_id), -1)
    if old < 0:
        return None
    new = {"up": max(0, old - 1), "down": min(len(rows) - 1, old + 1), "front": 0}[action]
    if new != old:
        # Reuse slots so individually paused transfers keep their positions.
        slots = [sequence[item.item_id] for item in rows]
        rows.insert(new, rows.pop(old))
        for item, slot in zip(rows, slots, strict=True):
            sequence[item.item_id] = slot
        # A replaced transfer must wait until the old worker releases its file.
        queued_heap[:] = [
            (sequence[item.item_id], item.item_id) for item in rows if item.item_id not in writing
        ]
        heapq.heapify(queued_heap)
    return new + 1, len(rows)
