"""Follow public OPML collections without implicitly changing subscriptions."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from quill.core import http_client, net_public
from quill.core.display_text import clean_display_text
from quill.core.error_codes import CodedError
from quill.core.file_lock import DEFAULT_LOCK_TIMEOUT_S, serialized_write
from quill.core.podcasts.opml import decode_opml_bytes, parse_opml
from quill.core.public_collection import (
    MAX_BYTES,
    MAX_CACHE_BYTES,
    MAX_ITEMS,
    bounded_payload,
    cache_path,
    change_counts,
    lockable_path,
    portable_address,
    require_portable_address,
)
from quill.core.public_collection import public_robots_allow as robots_allow
from quill.core.safe_xml import fromstring
from quill.core.storage import write_json_atomic

REGISTRY = "cast-followed-collections.json"
MAX_COLLECTIONS = 256


class CollectionError(CodedError):
    code = "QUILL-CAST-FOLLOWED-COLLECTION"


@dataclass(frozen=True, slots=True)
class Collection:
    name: str
    url: str
    publisher: str = ""
    title: str = ""
    custom_name: str = ""
    folder: str = ""
    pinned: bool = False
    pin_order: int = -1

    @property
    def publisher_label(self) -> str:
        return self.folder or self.publisher or self.title or source_label(self.url)

    @property
    def collection_label(self) -> str:
        return (
            self.custom_name or self.title or self.publisher or self.name or source_label(self.url)
        )

    @property
    def display_label(self) -> str:
        label = self.collection_label
        publisher = self.publisher_label
        return label if label == publisher else f"{publisher} — {label}"


def source_label(url: str) -> str:
    try:
        host = urlsplit(url).hostname
    except ValueError:
        host = None
    return f"Source: {host or 'public OPML'}"


def _meaningful_label(value: object) -> str:
    if not isinstance(value, str):
        return ""
    text = " ".join(clean_display_text(value).split())[:200]
    if text.casefold() in {"owner", "unknown", "anonymous", "untitled", "opml", "none"}:
        return ""
    # A publisher's public name is useful. An accidentally supplied email or
    # URI is not a publisher label, so do not keep or display it.
    if "@" in text or "://" in text:
        return ""
    return text


def parse_metadata(body: bytes) -> tuple[str, str]:
    root = fromstring(decode_opml_bytes(body))
    head = root.find("head")
    if head is None:
        return "", ""
    return _meaningful_label(head.findtext("ownerName")), _meaningful_label(head.findtext("title"))


@dataclass(frozen=True, slots=True)
class Feed:
    title: str
    url: str
    folder: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Snapshot:
    feeds: tuple[Feed, ...]
    timestamp: str
    status: str
    publisher: str = ""
    title: str = ""
    fresh: bool = True


def load(base: Path) -> tuple[Collection, ...]:
    try:
        with (base / REGISTRY).open("rb") as file:
            data = file.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return ()
    try:
        if len(data) > MAX_BYTES:
            raise ValueError
        raw = json.loads(data)
        if (
            raw["version"] != 1
            or set(raw) != {"version", "collections"}
            or not isinstance(raw["collections"], list)
            or len(raw["collections"]) > MAX_COLLECTIONS
        ):
            raise ValueError
        allowed = {
            "name",
            "url",
            "publisher",
            "title",
            "custom_name",
            "folder",
            "pinned",
            "pin_order",
        }
        if any(not isinstance(item, dict) or set(item) - allowed for item in raw["collections"]):
            raise ValueError
        rows = tuple(
            Collection(
                item["name"],
                item["url"],
                item.get("publisher", ""),
                item.get("title", ""),
                item.get("custom_name", item["name"]),
                item.get("folder", ""),
                item.get("pinned", False),
                item.get("pin_order", -1),
            )
            for item in raw["collections"]
        )
        if any(
            not isinstance(row.name, str)
            or not row.name.strip()
            or len(row.name) > 200
            or not isinstance(row.url, str)
            or not portable_address(row.url)
            or any(
                not isinstance(value, str) or len(value) > 200
                for value in (row.publisher, row.title, row.custom_name, row.folder)
            )
            or type(row.pinned) is not bool
            or type(row.pin_order) is not int
            or not -1 <= row.pin_order <= MAX_COLLECTIONS
            for row in rows
        ):
            raise ValueError
        if len({row.url for row in rows}) != len(rows):
            raise ValueError
        return rows
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError) as error:
        raise CollectionError(
            "Could not read your followed collections. Nothing was changed."
        ) from error


def change(
    base: Path,
    row: Collection,
    *,
    remove: bool = False,
    lock_timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
) -> bool:
    """Re-read before modifying; refuse corrupted data, duplicate IDs or oversize stores."""
    if not row.name.strip() or len(row.name) > 200 or not portable_address(row.url):
        raise CollectionError(
            "Use a name and a public OPML address without credentials or a query."
        )
    with serialized_write(lockable_path(base, base / REGISTRY), timeout_s=lock_timeout_s):
        return _change_locked(base, row, remove=remove)


def _change_locked(base: Path, row: Collection, *, remove: bool) -> bool:
    current = load(base)
    matched = next((item for item in current if item.url == row.url), None)
    if remove:
        if matched is None:
            return False
        changed = [item for item in current if item.url != row.url]
    else:
        if matched is not None:
            return False
        if len(current) >= MAX_COLLECTIONS:
            raise CollectionError("Too many followed collections.")
        changed = [*current, row]
    _save_registry(base, changed)
    return True


def _save_registry(base: Path, rows: list[Collection]) -> None:
    payload = {
        "version": 1,
        "collections": [
            {
                "name": item.name,
                "url": item.url,
                "publisher": item.publisher,
                "title": item.title,
                "custom_name": item.custom_name,
                "folder": item.folder,
                "pinned": item.pinned,
                "pin_order": item.pin_order,
            }
            for item in rows
        ],
    }
    try:
        bounded_payload(payload, max_bytes=MAX_BYTES)
    except ValueError as error:
        raise CollectionError("The collection registry is too large.") from error
    write_json_atomic(base / REGISTRY, payload, base=base)


def rename(
    base: Path,
    expected: Collection,
    alias: str,
    *,
    lock_timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
) -> bool:
    alias = " ".join(clean_display_text(alias).split())
    if len(alias) > 200:
        raise CollectionError("The collection name is too long.")
    with serialized_write(lockable_path(base, base / REGISTRY), timeout_s=lock_timeout_s):
        rows = list(load(base))
        if expected not in rows:
            return False
        index = rows.index(expected)
        rows[index] = replace(expected, custom_name=alias)
        _save_registry(base, rows)
        return True


def update_metadata(base: Path, url: str, snapshot: Snapshot) -> None:
    """Refresh publisher metadata without touching aliases, folders, pins or order."""
    with serialized_write(lockable_path(base, base / REGISTRY)):
        rows = list(load(base))
        for index, row in enumerate(rows):
            if row.url == url:
                updated = replace(row, publisher=snapshot.publisher, title=snapshot.title)
                if row != updated:
                    rows[index] = updated
                    _save_registry(base, rows)
                return


def _remember_attempt(base: Path, url: str, *, success: bool) -> None:
    """Small regenerable status, separate from the last completely good list."""
    try:
        write_json_atomic(
            cache_path(base, "cast-collection-status", url),
            {
                "version": 1,
                "url": url,
                "timestamp": datetime.now(UTC).isoformat(),
                "success": success,
            },
            base=base,
        )
    except (OSError, ValueError):
        pass


def last_attempt(base: Path, url: str) -> str:
    try:
        with cache_path(base, "cast-collection-status", url).open("rb") as stream:
            data = stream.read(8193)
        if len(data) > 8192:
            return ""
        raw = json.loads(data)
        if raw["version"] != 1 or raw["url"] != url or type(raw["success"]) is not bool:
            return ""
        when = datetime.fromisoformat(raw["timestamp"]).isoformat()
        status = "succeeded" if raw["success"] else "failed; last good list retained if available"
        return f"Last refresh attempt {status}: {when}."
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return ""


def cached_snapshot(base: Path, url: str) -> Snapshot | None:
    """Last good public collection, without any network call."""
    return _read(base, url)


def _read(base: Path, url: str) -> Snapshot | None:
    try:
        with cache_path(base, "cast-collection-cache", url).open("rb") as file:
            data = file.read(MAX_CACHE_BYTES + 1)
        if len(data) > MAX_CACHE_BYTES:
            return None
        raw = json.loads(data)
        if raw["version"] != 1 or raw["url"] != url or len(raw["feeds"]) > MAX_ITEMS:
            return None
        feeds = tuple(Feed(row["title"], row["url"], tuple(row["folder"])) for row in raw["feeds"])
        if not feeds or not all(
            isinstance(row.title, str)
            and len(row.title) <= 600
            and isinstance(row.url, str)
            and portable_address(row.url)
            and len(row.folder) <= 32
            and all(isinstance(part, str) and len(part) <= 200 for part in row.folder)
            for row in feeds
        ):
            return None
        stamp = datetime.fromisoformat(raw["timestamp"]).isoformat()
        return Snapshot(
            feeds,
            stamp,
            str(raw.get("status", "")),
            _meaningful_label(raw.get("publisher")),
            _meaningful_label(raw.get("title")),
            False,
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return None


def parse_collection(body: bytes, *, strict: bool = False) -> tuple[Feed, ...]:
    if len(body) > MAX_BYTES:
        raise CollectionError("The collection is too large.")
    rows = parse_opml(decode_opml_bytes(body))
    if len(rows) > MAX_ITEMS:
        raise CollectionError("Too many feeds in the collection.")
    if any(
        len(row.folder_path) > 32
        or any(len(part) > 200 for part in row.folder_path)
        or len(row.title) > 600
        for row in rows
    ):
        raise CollectionError("The collection has oversized names or folder paths.")
    result: dict[str, Feed] = {}
    for row in rows:
        if portable_address(row.feed_url):
            result.setdefault(
                row.feed_url, Feed(row.title or row.feed_url, row.feed_url, tuple(row.folder_path))
            )
    if strict and any(not portable_address(row.feed_url) for row in rows):
        raise CollectionError("The collection has unsupported or incomplete entries.")
    if not result:
        raise CollectionError("No eligible public feeds were found.")
    return tuple(result.values())


def refresh(base: Path, url: str, *, safe_mode: bool = False) -> Snapshot:
    if not portable_address(url):
        raise CollectionError("That collection address is not portable.")
    if safe_mode:
        return _cached_or_raise(base, url, CollectionError("Safe Mode is on."))
    try:
        path = lockable_path(base, cache_path(base, "cast-collection-cache", url))
        with serialized_write(path, timeout_s=0.2):
            return _refresh_locked(base, url)
    except (OSError, ValueError) as error:
        return _cached_or_raise(base, url, error)


def _cached_or_raise(base: Path, url: str, error: BaseException) -> Snapshot:
    old = _read(base, url)
    if old is not None:
        return Snapshot(
            old.feeds,
            old.timestamp,
            f"Could not refresh. Showing last good collection from {old.timestamp}.",
            old.publisher,
            old.title,
            False,
        )
    if isinstance(error, CollectionError):
        raise error
    raise CollectionError("Could not read the collection.") from error


def _refresh_locked(base: Path, url: str) -> Snapshot:
    if not portable_address(url):
        raise CollectionError("That collection address is not portable.")
    old = _read(base, url)
    try:
        if not robots_allow(url):
            raise CollectionError("The publisher asks programs not to read this collection.")
        reply = net_public.fetch(
            url,
            max_bytes=MAX_BYTES + 1,
            timeout=8,
            deadline_seconds=18,
            headers={"User-Agent": http_client.user_agent()},
            url_policy=require_portable_address,
            require_pinned=True,
        )
        if reply.status != 200 or not portable_address(reply.final_url or url):
            raise CollectionError("Could not read the public collection.")
        feeds = parse_collection(reply.body, strict=True)
        publisher, title = parse_metadata(reply.body)
        when = datetime.now(UTC).isoformat()
        before = {row.url: row.title for row in old.feeds} if old else {}
        after = {row.url: row.title for row in feeds}
        status = f"Refreshed {len(feeds)} podcasts. {change_counts(before, after)}"
        payload = {
            "version": 1,
            "url": url,
            "timestamp": when,
            "status": status,
            "publisher": publisher,
            "title": title,
            "feeds": [
                {"title": row.title, "url": row.url, "folder": list(row.folder)} for row in feeds
            ],
        }
        bounded_payload(payload)
        write_json_atomic(cache_path(base, "cast-collection-cache", url), payload, base=base)
        _remember_attempt(base, url, success=True)
        snapshot = Snapshot(feeds, when, status, publisher, title)
        try:
            update_metadata(base, url, snapshot)
        except (OSError, CollectionError):
            pass  # cache is valid; registry metadata can catch up on the next refresh
        return snapshot
    except (OSError, ValueError, UnicodeError, CodedError) as error:
        _remember_attempt(base, url, success=False)
        return _cached_or_raise(base, url, error)


def export_snapshot(snapshot: Snapshot, name: str) -> str:
    """OPML with nested publisher folders and only the cached public feeds."""
    root = ET.Element("opml", version="2.0")
    head = ET.SubElement(root, "head")
    ET.SubElement(head, "title").text = name
    body = ET.SubElement(root, "body")
    folders: dict[tuple[str, ...], ET.Element] = {(): body}
    for row in snapshot.feeds:
        if not portable_address(row.url):
            continue
        for length in range(1, len(row.folder) + 1):
            key = row.folder[:length]
            if key not in folders:
                folders[key] = ET.SubElement(folders[key[:-1]], "outline", text=key[-1])
        ET.SubElement(folders[row.folder], "outline", type="rss", text=row.title, xmlUrl=row.url)
    return ET.tostring(root, encoding="unicode")
