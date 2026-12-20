"""The HTTP shapes Scribe's REST calls use: multipart bodies, file names, sizes.

Kept apart from :mod:`quill.core.scribe.client` (the one egress site) so each
module stays under the 600-line cap (GATE-11). No I/O beyond reading the file
being uploaded, which is read a block at a time as it is sent.

wx-free.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any, BinaryIO
from urllib.parse import quote, unquote

from quill.core.download import DownloadError, DownloadTooLarge, read_bounded
from quill.core.scribe.errors import GENERIC_MESSAGE, ScribeError, ScribeOfflineError

#: The most of one JSON answer (or a voice sample) read into memory. A document
#: list or settings page is far smaller; past this the reply is a bad one, not a
#: reason to hold it all (#4694 row 5). An error envelope is a sentence, so only
#: a prefix of one is read.
MAX_REPLY_BYTES = 16 * 1024 * 1024
MAX_ERROR_BYTES = 64 * 1024


def read_body(response: Any) -> bytes:
    """*response*'s whole body, no more than :data:`MAX_REPLY_BYTES` (#4694 row 5).

    A body cut short is a dropped connection (:class:`ScribeOfflineError`); one
    past the cap is a reply QUILL will not hold (:class:`ScribeError`), so a
    partial answer is never parsed as if it were the whole of one.
    """
    try:
        return read_bounded(response, MAX_REPLY_BYTES)
    except DownloadTooLarge:
        raise ScribeError(GENERIC_MESSAGE, reason="reply_too_large") from None
    except DownloadError:
        raise ScribeOfflineError(
            "Couldn't connect to Scribe. Check your connection and try again."
        ) from None


def content_disposition_file_name(header: str) -> str:
    """The server's file name: UTF-8 ``filename*`` first, then ``filename``,
    keeping only the last path part so it can never leave its folder."""
    fallback = ""
    extended = ""
    for param in (part.strip() for part in (header or "").split(";")):
        lower = param.lower()
        if lower.startswith("filename*="):
            parts = param[len("filename*=") :].split("'", 2)
            if len(parts) == 3 and parts[0].lower() == "utf-8":
                extended = unquote(parts[2], encoding="utf-8", errors="replace")
        elif lower.startswith("filename="):
            fallback = param[len("filename=") :].strip().strip('"')
    name = (extended or fallback).replace("\\", "/").rsplit("/", 1)[-1]
    return name.strip()


#: How much of the uploaded file is read at a time (#4714 row 37).
UPLOAD_BLOCK_BYTES = 1024 * 1024


class MultipartBody:
    """A ``multipart/form-data`` body read a block at a time, so a large upload
    never holds the file in memory, let alone twice (#4714 row 37).

    :attr:`length` is the exact ``Content-Length``. A local file that cannot be
    read, or that got shorter while it was being sent, raises a
    :class:`ScribeError` that says so -- not an ``OSError``, which the client
    would take for a dropped connection and wait to retry for ever.
    :meth:`rewind` starts it again, for the one retry after a refreshed token.
    """

    def __init__(self, head: bytes, path: Path | None, tail: bytes) -> None:
        self._head = head
        self._path = path
        self._tail = tail
        self._file_size = path.stat().st_size if path is not None else 0
        self.length = len(head) + self._file_size + len(tail)
        self._handle: BinaryIO | None = None
        self.rewind()

    def prepare(self, headers: Mapping[str, str] | None) -> dict[str, str]:
        """Rewound, ready to send (again): *headers* with the Content-Length."""
        self.rewind()
        return {**(headers or {}), "Content-Length": str(self.length)}

    def rewind(self) -> None:
        self.close()
        self._part = 0  # 0 the fields and file header, 1 the file, 2 the end
        self._offset = 0
        self._left = self._file_size

    def close(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None

    def __len__(self) -> int:
        return self.length

    def read(self, size: int = -1) -> bytes:
        want = self.length if size < 0 else size
        out = bytearray()
        while len(out) < want and self._part < 3:
            if self._part == 1:
                out += self._read_file(want - len(out))
                continue
            data = self._head if self._part == 0 else self._tail
            piece = data[self._offset : self._offset + want - len(out)]
            out += piece
            self._offset += len(piece)
            if self._offset >= len(data):
                self._part += 1
                self._offset = 0
        return bytes(out)

    def _read_file(self, want: int) -> bytes:
        if self._left <= 0 or self._path is None:
            self.close()  # all sent: the file is not held open while the reply comes
            self._part = 2
            return b""
        name = self._path.name
        try:
            if self._handle is None:
                self._handle = self._path.open("rb")
            piece = self._handle.read(min(want, self._left, UPLOAD_BLOCK_BYTES))
        except OSError as error:
            self.close()
            raise ScribeError(
                f"{name} could not be read while it was being sent: {error.strerror or error}",
                reason="upload_read_failed",
            ) from None
        if not piece:
            self.close()
            raise ScribeError(
                f"{name} changed while it was being sent, so the upload stopped. Try again.",
                reason="upload_file_changed",
            )
        self._left -= len(piece)
        return piece


def multipart(
    fields: list[tuple[str, str]], file_field: tuple[str, Path] | None
) -> tuple[MultipartBody, str]:
    """A ``multipart/form-data`` body and its content type. The file is not read
    here: :class:`MultipartBody` reads it as it is sent. Raises ``OSError`` when
    the file cannot be found (its size is needed for the Content-Length)."""
    boundary = uuid.uuid4().hex
    chunks: list[bytes] = []
    for name, value in fields:
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
            + value.encode("utf-8")
            + b"\r\n"
        )
    path: Path | None = None
    if file_field is not None:
        name, path = file_field
        safe = path.name.replace('"', "'")
        chunks.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; '
                f"filename=\"{safe}\"; filename*=UTF-8''{quote(path.name)}\r\n"
                "Content-Type: application/octet-stream\r\n\r\n"
            ).encode()
        )
    tail = (b"\r\n" if path is not None else b"") + f"--{boundary}--\r\n".encode()
    body = MultipartBody(b"".join(chunks), path, tail)
    return body, f"multipart/form-data; boundary={boundary}"


def total_bytes(response: Any, have: int) -> int | None:
    """The whole file's size from a download response, when it says."""
    headers = response.headers
    content_range = headers.get("content-range", "")
    if "/" in content_range:
        tail = content_range.rsplit("/", 1)[1].strip()
        if tail.isdigit():
            return int(tail)
    for key in ("content-length", "x-scribe-content-length"):
        value = headers.get(key, "").strip()
        if value.isdigit():
            return int(value) + (have if response.status == 206 and key == "content-length" else 0)
    return None


__all__ = [
    "UPLOAD_BLOCK_BYTES",
    "MultipartBody",
    "content_disposition_file_name",
    "multipart",
    "total_bytes",
]
