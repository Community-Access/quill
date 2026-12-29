"""Common policy and cache helpers for followed public media collections."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from quill.core import http_client, net_public
from quill.core.storage import resolve_within

MAX_BYTES = 1024 * 1024
MAX_ITEMS = 5000
MAX_CACHE_BYTES = MAX_BYTES * 4


def portable_address(url: str) -> str:
    """Conservatively portable; do not strip query tokens to guess a URL."""
    try:
        parts = net_public.check_url(url)
    except (OSError, ValueError):
        return ""
    if parts.query or parts.fragment or any(char.isspace() for char in url):
        return ""
    return url


def cache_path(base: Path, directory: str, url: str) -> Path:
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return base / directory / f"{key}.json"


def change_counts(before: dict[str, str], after: dict[str, str]) -> str:
    added = len(after.keys() - before.keys())
    removed = len(before.keys() - after.keys())
    changed = sum(before[key] != after[key] for key in before.keys() & after.keys())
    return f"{added} added, {removed} removed, {changed} renamed."


def require_portable_address(url: str) -> None:
    """Validate every redirect before a request, not merely its final address."""
    if not portable_address(url):
        raise net_public.RefusedAddress("That address is not a portable public media address.")


def public_robots_allow(url: str) -> bool:
    """Use the same redirect policy for robots.txt, including its own redirects."""
    from quill.core.radio.audio_sources_io import robots_allow

    def fetch(address: str, max_bytes: int) -> net_public.HttpReply:
        return net_public.fetch(
            address,
            max_bytes=max_bytes,
            timeout=8,
            deadline_seconds=18,
            headers={"User-Agent": http_client.user_agent()},
            url_policy=require_portable_address,
            require_pinned=True,
        )

    return robots_allow(url, fetch=fetch)


def lockable_path(base: Path, path: Path) -> Path:
    """Validate a cache file and its sibling lock markers beneath user data."""
    result = resolve_within(base, path)
    resolve_within(base, result.with_name(result.name + ".lock"))
    resolve_within(base, result.with_name(result.name + ".lock.guard"))
    return result


def bounded_payload(payload: object, *, max_bytes: int = MAX_CACHE_BYTES) -> None:
    """Bound the exact UTF-8 JSON representation accepted by the cache reader."""
    size = 1  # storage.write_json_atomic also appends a final newline
    encoder = json.JSONEncoder(indent=2, sort_keys=True, ensure_ascii=False)
    for chunk in encoder.iterencode(payload):
        size += len(chunk.encode("utf-8"))
        if size > max_bytes:
            raise ValueError("Collection data exceeds its saved-size limit.")
