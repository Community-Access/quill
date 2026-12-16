"""Shared checks for web media from Open Location, playlists, IPC and Up Next."""

from __future__ import annotations

from urllib.parse import urlsplit


def valid_web_source(text: str) -> bool:
    """Player accepts HTTPS without embedded credentials or broken authorities."""
    if not text.lower().startswith("https://") or any(ord(c) < 32 for c in text):
        return False
    try:
        parts = urlsplit(text)
        return (
            bool(parts.hostname)
            and not any(c.isspace() or c == "\\" for c in parts.netloc)
            and parts.username is None
            and parts.port != 0
        )
    except ValueError:
        return False
