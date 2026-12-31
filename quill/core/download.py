"""One audited way to download a file or a bounded body (family #3846).

Each downloader used to re-implement timeout, size cap, short-read detection,
hash check, resume and "already downloaded" logic, and most missed at least one:
no timeout, no cap, a truncated body saved as complete, an installer run without
a digest, a stale partial spliced onto a different rendition. This module is the
single place those rules live. ``download_to_file`` streams to ``<dest>.part``,
and the destination is replaced atomically only after every check has passed, so
a failure never damages an existing good file.

Rules:

* A timeout and a ``max_bytes`` cap are required, never defaulted away.
* A body shorter than ``Content-Length`` is an error, not a success.
* ``sha256`` (when given) is verified before the destination is replaced.
* Resume is attempted only with a saved validator (ETag or Last-Modified) sent
  as ``If-Range``; a 200 answer restarts, a 206 must start where we asked, and a
  416 is settled (finish if the partial verifies, otherwise restart once).
* ``Retry-After`` on 429/503 is honoured but bounded.
* Plain ``http://`` is refused except for loopback, and a redirect to anything
  but ``https://`` is refused, so a hop can never downgrade the transfer.
* ``IncompleteRead`` and every other ``http.client`` error become one coded
  :class:`DownloadError`.

GATE-9 / network egress: the only call site is ``_https_only_opener``; callers
run on an explicit user action. No ``wx`` imports.
"""

from __future__ import annotations

import contextlib
import hashlib
import http.client
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, BinaryIO

from quill.core.error_codes import CodedError

__all__ = [
    "DownloadDigestMismatch",
    "DownloadError",
    "DownloadIncomplete",
    "DownloadTooLarge",
    "download_to_file",
    "read_bounded",
]

#: (bytes_done, total_bytes_or_0)
DownloadProgress = Callable[[int, int], None]

_CHUNK = 256 * 1024
#: A server asking for a longer pause than this is treated as a failure.
MAX_RETRY_AFTER = 30.0
_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})

_sleep = time.sleep  # a test seam


class DownloadError(CodedError):
    """A download failed; the destination was left untouched."""

    code = "QUILL-NET-DOWNLOAD-FAILED"


class DownloadTooLarge(DownloadError):
    """The body is larger than the caller's cap."""

    code = "QUILL-NET-DOWNLOAD-TOO-LARGE"


class DownloadIncomplete(DownloadError):
    """The connection ended before Content-Length bytes arrived."""

    code = "QUILL-NET-DOWNLOAD-INCOMPLETE"


class DownloadDigestMismatch(DownloadError):
    """The bytes do not match the expected SHA-256."""

    code = "QUILL-NET-DOWNLOAD-DIGEST"


class _HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        if urllib.parse.urlsplit(newurl).scheme.lower() != "https":
            raise DownloadError(
                "Refusing a redirect to a non-HTTPS address; the download was stopped."
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _https_only_opener() -> urllib.request.OpenerDirector:
    handlers: list[Any] = [_HttpsOnlyRedirect()]
    try:
        from quill.core.net import verified_ssl_context

        handlers.append(urllib.request.HTTPSHandler(context=verified_ssl_context()))
    except Exception:  # noqa: BLE001 - fall back to the default verified context
        pass
    return urllib.request.build_opener(*handlers)


def _check_url(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme == "https":
        return
    if scheme == "http" and (parts.hostname or "").lower() in _LOOPBACK:
        return
    raise DownloadError("Refusing a download address that is not HTTPS.")


def _retry_after(headers: Any) -> float | None:
    raw = (headers.get("Retry-After") or "").strip() if headers is not None else ""
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None  # an HTTP-date is rare enough to treat as "no usable hint"


def _sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _unlink(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.unlink()


def read_bounded(response: Any, limit: int) -> bytes:
    """Read a whole response body, refusing more than *limit* bytes.

    Raises :class:`DownloadTooLarge` past the cap, :class:`DownloadIncomplete`
    for a body shorter than its Content-Length, and :class:`DownloadError` for
    any ``http.client`` failure, so callers catch one type.
    """
    if limit < 0:
        raise ValueError("limit must not be negative")
    declared = _declared_length(response)
    if declared is not None and declared > limit:
        raise DownloadTooLarge(f"The response is larger than the {limit} byte limit.")
    try:
        data = response.read(limit + 1)
    except http.client.IncompleteRead as exc:
        raise DownloadIncomplete("The connection closed before the response finished.") from exc
    except (http.client.HTTPException, OSError) as exc:
        raise DownloadError(f"The response could not be read: {exc}") from exc
    if len(data) > limit:
        raise DownloadTooLarge(f"The response is larger than the {limit} byte limit.")
    if declared is not None and len(data) < declared:
        raise DownloadIncomplete("The connection closed before the response finished.")
    return bytes(data)


def _declared_length(response: Any) -> int | None:
    headers = getattr(response, "headers", None)
    raw = headers.get("Content-Length") if headers is not None else None
    try:
        value = int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None
    return value if value is not None and value >= 0 else None


def _meta_path(part: Path) -> Path:
    return part.with_name(part.name + ".meta")


def strong_validator(headers: Any) -> str:
    """The ETag or Last-Modified that may be sent as ``If-Range``, or "".

    A weak ETag (``W/"..."``) may not (RFC 9110 13.1.5): a server that keeps the
    rule answers it with the whole file, so a resume restarts from zero.
    """
    tag = (headers.get("ETag") or "").strip()
    return tag if tag and not tag.startswith("W/") else (headers.get("Last-Modified") or "").strip()


def _read_validator(part: Path) -> str:
    try:
        saved = _meta_path(part).read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    return "" if saved.startswith("W/") else saved


def _discard(part: Path) -> None:
    _unlink(part)
    _unlink(_meta_path(part))


def _stream(
    response: Any,
    out: BinaryIO,
    *,
    done: int,
    total: int,
    max_bytes: int,
    progress: DownloadProgress | None,
) -> int:
    while True:
        try:
            chunk = response.read(_CHUNK)
        except http.client.IncompleteRead as exc:
            raise DownloadIncomplete("The connection closed before the file finished.") from exc
        if not chunk:
            return done
        done += len(chunk)
        if done > max_bytes:
            raise DownloadTooLarge(f"The download is larger than the {max_bytes} byte limit.")
        out.write(chunk)
        if progress is not None:
            progress(done, total)


def download_to_file(
    url: str,
    dest: str | os.PathLike[str],
    *,
    sha256: str | None = None,
    max_bytes: int,
    timeout: float,
    resume: bool = False,
    headers: Mapping[str, str] | None = None,
    progress: DownloadProgress | None = None,
    retries: int = 2,
) -> Path:
    """Download *url* to *dest* and return *dest*; raise :class:`DownloadError`.

    The bytes go to ``<dest>.part`` and replace *dest* atomically only when
    complete, within *max_bytes*, and matching *sha256* (if given). With
    ``resume=True`` a kept partial continues only when the server's saved ETag
    or Last-Modified still matches (``If-Range``).
    """
    if max_bytes <= 0 or timeout <= 0:
        raise ValueError("max_bytes and timeout must be positive")
    _check_url(url)
    expected = (sha256 or "").strip().lower() or None
    target = Path(dest)
    part = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not resume:
        _discard(part)

    opener = _https_only_opener()
    restarted_after_416 = False
    attempt = 0
    while True:
        have = part.stat().st_size if part.exists() else 0
        validator = _read_validator(part) if have else ""
        if have and not validator:
            _discard(part)  # nothing proves the partial is the same file
            have = 0
        request = urllib.request.Request(url, headers=dict(headers or {}))
        if have:
            request.add_header("Range", f"bytes={have}-")
            request.add_header("If-Range", validator)
        restart = False
        try:
            with opener.open(request, timeout=timeout) as resp:
                status = getattr(resp, "status", 200)
                append = bool(have) and status == 206
                if append:
                    start = _content_range_start(resp)
                    if start != have:
                        _discard(part)
                        restart = True
                else:
                    have = 0
                if restart:
                    continue
                declared = _declared_length(resp)
                total = (have + declared) if declared is not None else 0
                if declared is not None and have + declared > max_bytes:
                    raise DownloadTooLarge(
                        f"The download is larger than the {max_bytes} byte limit."
                    )
                new_validator = strong_validator(resp.headers)
                if not append:
                    _discard(part)
                if new_validator:
                    _meta_path(part).write_text(new_validator, encoding="utf-8")
                with part.open("ab" if append else "wb") as out:
                    done = _stream(
                        resp, out, done=have, total=total, max_bytes=max_bytes, progress=progress
                    )
                if declared is not None and done < have + declared:
                    raise DownloadIncomplete(
                        "The connection closed before the file finished; "
                        "the partial download was kept."
                    )
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and have:
                if expected and _sha256_of(part) == expected:
                    break  # the partial was already the whole file
                _discard(part)
                if restarted_after_416:
                    raise DownloadError("The server rejected the resume request.") from exc
                restarted_after_416 = True
                continue
            if exc.code in (429, 503) and attempt < retries:
                wait = _retry_after(exc.headers)
                if wait is not None and wait <= MAX_RETRY_AFTER:
                    attempt += 1
                    _sleep(wait)
                    continue
            raise DownloadError(f"The server answered HTTP {exc.code}.") from exc
        except DownloadError:
            if part.exists() and part.stat().st_size > max_bytes:
                _discard(part)
            raise
        except (http.client.HTTPException, urllib.error.URLError, OSError, ValueError) as exc:
            raise DownloadError(f"The download failed: {exc}") from exc
        break

    if part.stat().st_size > max_bytes:
        _discard(part)
        raise DownloadTooLarge(f"The download is larger than the {max_bytes} byte limit.")
    if expected is not None and _sha256_of(part) != expected:
        _discard(part)
        raise DownloadDigestMismatch("The downloaded file does not match its expected checksum.")
    try:
        os.replace(part, target)
    except OSError as exc:
        raise DownloadError(f"The download could not be saved: {exc}") from exc
    _unlink(_meta_path(part))
    return target


def _content_range_start(resp: Any) -> int | None:
    raw = (resp.headers.get("Content-Range") or "").strip().lower()
    if not raw.startswith("bytes "):
        return None
    try:
        return int(raw[6:].split("-", 1)[0])
    except ValueError:
        return None
