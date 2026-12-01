"""Read a reply with a ceiling (family #2408).

``response.read()`` with no size takes whatever a server sends, so a hostile or
broken host can fill memory from a request that should return a few kilobytes.
:func:`read_capped` is the one way these small API clients read a body.
"""

from __future__ import annotations

import urllib.error
from typing import Any

__all__ = ["MAX_REPLY_BYTES", "ReplyTooLarge", "read_capped"]

#: Ample for any JSON/metadata/XML reply these clients expect.
MAX_REPLY_BYTES = 32 * 1024 * 1024


class ReplyTooLarge(urllib.error.URLError):
    """The server sent more than the ceiling. A ``URLError``, so every network
    handler that already catches that (or ``OSError``) treats it as a failed fetch."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"The reply was larger than {limit // (1024 * 1024)} MB; it was refused.")


def read_capped(response: Any, limit: int = MAX_REPLY_BYTES) -> bytes:
    """The body of *response*, or :class:`ReplyTooLarge` past *limit* bytes."""
    try:
        data = response.read(limit + 1)
    except TypeError:  # a stand-in whose read() takes no size
        data = response.read()
    data = bytes(data)
    if len(data) > limit:
        raise ReplyTooLarge(limit)
    return data
