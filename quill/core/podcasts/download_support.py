"""Small helpers the podcast download queue leans on (family #3846).

Kept out of ``download_queue`` so that module stays inside its size budget: the
free-space readout, the failure log line, header parsing, and the ``.part`` /
validator-sidecar handling that makes a podcast download atomic and resumable
only against the same file (#2421, #3019, #3679). wx-free.
"""

from __future__ import annotations

import logging
import os
import shutil
import urllib.parse
from collections.abc import Callable
from pathlib import Path

_log = logging.getLogger("quill.core.podcasts.download_queue")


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
    """N from a 416's ``Content-Range: bytes */N``, or None when not stated."""
    getter = getattr(headers, "get", None)
    raw = str(getter("Content-Range") or "") if getter else ""
    tail = raw.strip().rpartition("/")[2]
    return int(tail) if tail.isdigit() else None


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
