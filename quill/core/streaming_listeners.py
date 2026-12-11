"""Who is listening: each server's public listener count, asked for and said (drop.md G10).

Icecast publishes every mount's numbers at ``/status-json.xsl``; SHOUTcast
publishes one line of numbers at ``/7.html`` (the first is the current
listener count). Both pages are public: neither request carries the source
password or any login, so asking can never leak it.

wx-free and network-free: the address, the parsing and the sentence are here,
and :mod:`quill.platform.windows.live_listeners` makes the request.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import urlparse

from quill.core.streaming import StreamSettings

__all__ = [
    "ListenerCount",
    "listeners_sentence",
    "listeners_url",
    "parse_icecast_status",
    "parse_shoutcast_seven",
]


@dataclass(frozen=True)
class ListenerCount:
    """One server's answer: a count, or the plain reason there is none."""

    name: str
    count: int | None = None
    problem: str = ""


def listeners_url(target: StreamSettings) -> str:
    """The server's public statistics page for this stream; never a password."""
    scheme = "https" if target.secure else "http"
    base = f"{scheme}://{target.host}:{target.port}"
    if target.kind == "icecast":
        return f"{base}/status-json.xsl"
    return f"{base}/7.html?sid={target.stream_id}"


def parse_icecast_status(text: str, mount: str) -> int | None:
    """The listener count of *mount* in Icecast's status JSON, or ``None``."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    stats = data.get("icestats") if isinstance(data, dict) else None
    sources = stats.get("source") if isinstance(stats, dict) else None
    if isinstance(sources, dict):
        sources = [sources]
    if not isinstance(sources, list):
        return None
    wanted = mount.casefold()
    for source in sources:
        if not isinstance(source, dict):
            continue
        path = urlparse(str(source.get("listenurl") or "")).path.casefold()
        if path == wanted:
            try:
                return int(source.get("listeners") or 0)
            except (TypeError, ValueError):
                return None
    return None


def parse_shoutcast_seven(text: str) -> int | None:
    """The current listener count from SHOUTcast's ``7.html`` line, or ``None``."""
    line = re.sub(r"<[^>]*>", "", text).strip()
    first = line.split(",", 1)[0].strip()
    return int(first) if first.isdigit() else None


def _people(count: int) -> str:
    return f"{count} listener" if count == 1 else f"{count} listeners"


def listeners_sentence(counts: Sequence[ListenerCount]) -> str:
    """What Who is listening says: the total first, then each server when several."""
    if not counts:
        return "Nothing is being broadcast."
    known = [c for c in counts if c.count is not None]
    if len(counts) == 1:
        only = counts[0]
        if only.count is None:
            return f"The server did not say how many are listening: {only.problem}"
        return "No listeners yet." if only.count == 0 else f"{_people(only.count)}."
    parts = []
    for c in counts:
        if c.count is None:
            parts.append(f"{c.name} did not say: {c.problem}")
        else:
            parts.append(f"{c.name} {c.count}")
    if not known:
        return "No server said how many are listening. " + "; ".join(parts) + "."
    total = sum(c.count or 0 for c in known)
    if total == 0 and len(known) == len(counts):
        head = "No listeners yet"
    else:
        head = (
            f"{_people(total)} in all"
            if len(known) == len(counts)
            else f"At least {_people(total)}"
        )
    return f"{head}: " + "; ".join(parts) + "."
