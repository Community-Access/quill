"""Review collection changes, cached search, inspection and explicit refresh-all."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from quill.core.file_lock import serialized_write
from quill.core.podcasts import followed_collections as collections
from quill.core.public_collection import (
    MAX_CACHE_BYTES,
    bounded_payload,
    cache_path,
    lockable_path,
    portable_address,
)
from quill.core.storage import write_json_atomic


@dataclass(frozen=True, slots=True)
class CollectionChange:
    collection: collections.Collection
    snapshot: collections.Snapshot
    added: tuple[collections.Feed, ...]
    removed: tuple[collections.Feed, ...]
    renamed: tuple[tuple[collections.Feed, collections.Feed], ...]


@dataclass(frozen=True, slots=True)
class CollectionMatch:
    collection: collections.Collection
    feed: collections.Feed


def _baseline(base: Path, url: str) -> tuple[str, tuple[collections.Feed, ...]] | None:
    path = cache_path(base, "cast-collection-reviews", url)
    try:
        with path.open("rb") as file:
            data = file.read(MAX_CACHE_BYTES + 1)
    except FileNotFoundError:
        return None
    try:
        if len(data) > MAX_CACHE_BYTES:
            raise ValueError
        raw = json.loads(data)
        if raw["version"] != 1 or raw["url"] != url:
            raise ValueError
        timestamp = raw["timestamp"]
        if not isinstance(timestamp, str):
            raise ValueError
        rows = tuple(
            collections.Feed(item["title"], item["url"], tuple(item.get("folder", ())))
            for item in raw["feeds"]
        )
        if any(
            not isinstance(row.title, str)
            or not portable_address(row.url)
            or len(row.folder) > 32
            or any(not isinstance(part, str) for part in row.folder)
            for row in rows
        ):
            raise ValueError
        if len(rows) != len({row.url for row in rows}):
            raise ValueError
        return timestamp, rows
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError) as error:
        # A malformed baseline is not "never reviewed". That would falsely
        # call every current row new and erase the last review on next save.
        raise collections.CollectionError(
            "Could not read the previous collection review."
        ) from error


def _diff(
    old: tuple[collections.Feed, ...], new: tuple[collections.Feed, ...]
) -> tuple[
    tuple[collections.Feed, ...],
    tuple[collections.Feed, ...],
    tuple[tuple[collections.Feed, collections.Feed], ...],
]:
    before = {row.url: row for row in old}
    after = {row.url: row for row in new}
    added = tuple(row for row in new if row.url not in before)
    removed = tuple(row for row in old if row.url not in after)
    renamed = tuple(
        (before[row.url], row)
        for row in new
        if row.url in before
        and (row.title != before[row.url].title or row.folder != before[row.url].folder)
    )
    return added, removed, renamed


def review_changes(base: Path) -> tuple[CollectionChange, ...]:
    """Inspect latest cached entries against an explicit prior review; no fetch."""
    result = []
    for row in collections.load(base):
        current = collections.cached_snapshot(base, row.url)
        if current is None:
            continue
        baseline = _baseline(base, row.url)
        added, removed, renamed = _diff(baseline[1] if baseline else (), current.feeds)
        if added or removed or renamed:
            result.append(CollectionChange(row, current, added, removed, renamed))
    return tuple(result)


def mark_reviewed(base: Path, snapshots: Mapping[str, collections.Snapshot]) -> int:
    """Mark exactly the snapshots the user reviewed, never a newer unseen refresh."""
    followed = {row.url for row in collections.load(base)}
    count = 0
    for url, snapshot in snapshots.items():
        if url not in followed or not portable_address(url):
            continue
        path = lockable_path(base, cache_path(base, "cast-collection-reviews", url))
        with serialized_write(path, timeout_s=0.2):
            previous = _baseline(base, url)
            if previous is not None and previous[0] > snapshot.timestamp:
                continue
            # A newer refresh may finish while this user is reading. Persist
            # only the captured list, so those subsequent changes stay new.
            payload = {
                "version": 1,
                "url": url,
                "timestamp": snapshot.timestamp,
                "feeds": [
                    {"title": item.title, "url": item.url, "folder": list(item.folder)}
                    for item in snapshot.feeds
                    if portable_address(item.url)
                ],
            }
            bounded_payload(payload)
            write_json_atomic(path, payload, base=base)
            count += 1
    return count


def search_collections(base: Path, query: str) -> tuple[CollectionMatch, ...]:
    """Find publisher, collection, folder or show text in existing cached lists."""
    words = query.casefold().split()
    if not words:
        return ()
    result = []
    for row in collections.load(base):
        snapshot = collections.cached_snapshot(base, row.url)
        if snapshot is None:
            continue
        for feed in snapshot.feeds:
            text = " ".join((
                row.display_label,
                row.publisher,
                row.title,
                feed.title,
                *feed.folder,
            )).casefold()
            if all(word in text for word in words):
                result.append(CollectionMatch(row, feed))
    return tuple(result)


def collection_information(base: Path, row: collections.Collection) -> str:
    snapshot = collections.cached_snapshot(base, row.url)
    details = [
        row.display_label,
        f"Publisher: {row.publisher or 'Not provided'}",
        f"Source: {row.url}",
    ]
    if snapshot is None:
        details.append("No successful refresh is saved yet.")
    else:
        details.extend((
            f"Last successful refresh: {snapshot.timestamp}",
            f"{len(snapshot.feeds)} podcasts in the cached list.",
            snapshot.status or "Showing the last saved collection.",
        ))
    attempt = collections.last_attempt(base, row.url)
    if attempt:
        details.append(attempt)
    details.append("Your personal subscriptions are independent of the collection.")
    return "\n".join(details)


@dataclass(frozen=True, slots=True)
class RefreshSummary:
    checked: int
    fresh: int
    stale: int
    failed: int
    added: int
    removed: int
    renamed: int
    remaining: int


def refresh_all(
    base: Path, *, safe_mode: bool = False, is_cancelled: Callable[[], bool] = lambda: False
) -> RefreshSummary:
    """Refresh each followed collection once; stop promptly between requests."""
    rows = collections.load(base)
    fresh = stale = failed = added = removed = renamed = checked = 0
    for row in rows:
        if is_cancelled():
            break
        checked += 1
        previous = collections.cached_snapshot(base, row.url)
        try:
            result = collections.refresh(base, row.url, safe_mode=safe_mode)
        except (OSError, collections.CollectionError):
            failed += 1
            continue
        if result.fresh:
            fresh += 1
            a, r, n = _diff(previous.feeds if previous else (), result.feeds)
            added += len(a)
            removed += len(r)
            renamed += len(n)
        else:
            stale += 1
    return RefreshSummary(
        checked, fresh, stale, failed, added, removed, renamed, len(rows) - checked
    )
