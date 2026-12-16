"""Parse Player source suggestions. Only the host may select or open a resource."""

from __future__ import annotations

import ipaddress
import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from quill.core.media.player_sources import valid_web_source
from quill.core.media.player_tools import short_text


@dataclass(frozen=True, slots=True)
class SourcePick:
    title: str
    url: str = ""
    row: int = 0
    chapters: tuple[tuple[int, str], ...] = ()

    def label(self) -> str:
        if self.url:
            return f"{self.title} — {urlsplit(self.url).netloc}"
        return f"{self.title} — playlist row {self.row}"


def public_source(url: object) -> bool:
    if not isinstance(url, str) or len(url) > 2048 or not valid_web_source(url):
        return False
    if not url.isascii() or not url.isprintable() or any(c in url for c in " \\#"):
        return False
    host = (urlsplit(url).hostname or "").lower()
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global and not ip.is_multicast and not ip.is_reserved
    except ValueError:
        pass
    # Require a fully qualified host. Reject alternate integer and octal IP spellings.
    labels = host.split(".")
    return (
        1 < len(labels) <= 127
        and len(host) <= 253
        and labels[-1] not in {"local", "localhost", "internal", "lan", "home", "arpa"}
        and bool(re.fullmatch("[a-z]{2,63}", labels[-1]))
        and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in labels)
    )


def _source(data: object) -> SourcePick | None:
    if not isinstance(data, dict) or set(data) - {"title", "url", "row", "chapters"}:
        return None
    title = short_text(data.get("title"))
    if not title or ("url" in data) == ("row" in data):
        return None
    if "row" in data:
        row = data["row"]
        if type(row) is int and row > 0 and "chapters" not in data:
            return SourcePick(title, row=row)
        return None
    if not public_source(data["url"]):
        return None
    chapters = data.get("chapters", [])
    if not isinstance(chapters, list) or len(chapters) > 200:
        return None
    markers: list[tuple[int, str]] = []
    for chapter in chapters:
        if not isinstance(chapter, dict) or set(chapter) != {"title", "position_ms"}:
            return None
        label = short_text(chapter["title"])
        ms = chapter["position_ms"]
        if (
            not label
            or type(ms) is not int
            or not 0 <= ms < 2**31
            or (markers and ms <= markers[-1][0])
        ):
            return None
        markers.append((ms, label))
    return SourcePick(title, data["url"], chapters=tuple(markers))


def source_picks(reply: str) -> list[SourcePick]:
    if len(reply) > 65536:
        return []
    try:
        results = json.loads(reply)
    except (ValueError, RecursionError):
        return []
    if not isinstance(results, list) or len(results) > 100:
        return []
    return [pick for row in results if (pick := _source(row)) is not None]
