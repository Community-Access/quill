"""Identify an ephemeral playback capability, never a portable station."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

SOURCE = "Guarded public playlist audio"


def is_guarded_session(station: object) -> bool:
    """The private local capability is not a favorite or reusable media URL."""
    return getattr(station, "source", "") == SOURCE


def is_followed_row(station: object) -> bool:
    return (
        bool(getattr(station, "playlist_source_url", ""))
        or getattr(station, "source", "") == "Followed playlist"
    )


def is_capability_url(value: str) -> bool:
    try:
        parts = urlsplit(value)
        return (
            parts.scheme == "http"
            and parts.hostname == "127.0.0.1"
            and bool(re.fullmatch(r"/[A-Za-z0-9_-]{43}/stream", parts.path))
        )
    except ValueError:
        return False
