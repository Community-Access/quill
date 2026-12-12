"""Field parsing shared by the Listening Places and subscription readers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit


def canonical_url(url: str) -> str:
    """sync.md 6.7: the one form two apps hash to the same id."""
    try:
        parts = urlsplit(url.strip())
        scheme = parts.scheme.lower()
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return ""
    if not host or scheme not in {"http", "https"}:
        return ""
    default = {"http": 80, "https": 443}.get(scheme)
    netloc = host if port is None or port == default else f"{host}:{port}"
    path = parts.path.rstrip("/")
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def valid_addresses(row: dict[str, Any]) -> bool:
    """Ignore an incomplete draft before it can hide another device's good row."""
    feed = row.get("feed_url")
    aliases = row.get("alt_urls", [])
    if not isinstance(aliases, list):
        return False
    if (feed or not row.get("deleted")) and (not isinstance(feed, str) or not canonical_url(feed)):
        return False
    return all(isinstance(url, str) and canonical_url(url) for url in aliases)


def parse_instant(stamp: object) -> datetime | None:
    """Use UTC for comparisons without throwing away sub-second ordering."""
    if not isinstance(stamp, str):
        return None
    try:
        parsed = datetime.fromisoformat(stamp.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    except (ValueError, OverflowError):
        return None


def place_number(value: object) -> int | None:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, (float, str)):
        try:
            return int(float(value))
        except OverflowError:
            return None
        except (TypeError, ValueError):
            return 0
    return 0
