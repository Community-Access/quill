"""What each built-in sidebar destination shows (PRD 13.1).

Each destination is the bookmark list narrowed by one rule, on top of whatever
is typed in the search box. Until 2026-12-14 eight of them narrowed nothing:
Home, Collections, Smart Collections, Listen Later, Podcasts, Radio and Recent
showed the whole library, and Archive showed everything *except* the archived
bookmarks, because it folded ``not:archived`` into the search.

The rules, from the data model (``db.py``):

* **Home** -- your week: bookmarks you saved or opened in the last 7 days.
* **Inbox** -- saved and not yet archived (``in_inbox``).
* **All Bookmarks** -- everything outside the Trash.
* **Collections** -- bookmarks in at least one collection.
* **Smart Collections** -- bookmarks at least one smart collection finds.
* **Listen Later** -- bookmarks in the collection named Listen Later, the one
  ``feeds.listen_later`` files into; Edit > Add to Collection adds to it.
* **Podcasts** -- podcast shows, episodes and chapters.
* **Radio** -- radio stations, streams and programs.
* **Recent** -- bookmarks you opened in the last 30 days.
* **Favorites**, **Needs Attention** (a broken link), **Archive** (archived),
  **Trash** (trashed).

Trashed bookmarks appear only in the Trash. wx-free and unit-testable.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from quill.apps.beacon import search
from quill.apps.beacon.search_dates import day_start_ms

HOME_DAYS = 7
RECENT_DAYS = 30
LISTEN_LATER = "Listen Later"
PODCAST_TYPES = ("podcastShow", "podcastEpisode", "podcastChapter")
RADIO_TYPES = ("radioStation", "radioStream", "radioProgram")

#: Destinations narrowed by words the search grammar already has.
_GRAMMAR = {
    "inbox": "inbox",
    "favorites": "favorite",
    "trash": "trash",
    "attention": "health:broken",
    "archive": "archived",
    "listen": f'collection:"{LISTEN_LATER}"',
}


def _types(types: tuple[str, ...]) -> str:
    names = ",".join(f"'{t}'" for t in types)  # constants above, never user text
    return (
        "AND EXISTS (SELECT 1 FROM resources r WHERE r.resource_id=b.resource_id "
        f"AND r.type IN ({names}))"
    )


def _since(days: int, now: datetime) -> int:
    return day_start_ms((now - timedelta(days=days - 1)).date())


def destination_sql(scope: str, now: datetime | None = None) -> str:
    """The SQL condition for a destination the grammar has no word for ("" for none)."""
    now = now or datetime.now()
    if scope == "home":
        since = _since(HOME_DAYS, now)
        return f"AND (b.date_added >= {since} OR b.last_opened >= {since})"
    if scope == "recent":
        return f"AND b.last_opened >= {_since(RECENT_DAYS, now)}"
    if scope == "collections":
        return "AND EXISTS (SELECT 1 FROM beacon_collections bc WHERE bc.beacon_id=b.beacon_id)"
    if scope == "podcasts":
        return _types(PODCAST_TYPES)
    if scope == "radio":
        return _types(RADIO_TYPES)
    return ""


def query_for(scope: str, query: str) -> str:
    """The search text for *scope*: what was typed, plus the destination's own words."""
    if scope in _GRAMMAR:
        return f"{query} {_GRAMMAR[scope]}".strip()
    if scope.startswith("collection:"):
        return f'{query} collection:"{scope.split(":", 1)[1]}"'.strip()
    return query


def results(
    store: Any, scope: str, query: str, sort: str, *, limit: int = 2000, now: datetime | None = None
) -> list[Any]:
    """The bookmarks *scope* shows for the typed *query*, in *sort* order."""
    found = search.search(
        store,
        query_for(scope, query),
        destination_sql=destination_sql(scope, now),
        sort=sort,
        limit=limit,
    )
    if scope != "smart":
        return found
    matched: set[str] = set()
    for saved in store.list_saved_searches():
        try:
            found_by = search.evaluate_saved_search(store, saved, limit=100000)
            matched.update(b.beacon_id for b in found_by)
        except Exception:  # noqa: BLE001 - one bad saved query must not empty the rest
            continue
    return [b for b in found if b.beacon_id in matched]


def is_filtered(scope: str, query: str) -> bool:
    """Whether the list is narrowed at all (the count then says "results", not "bookmarks")."""
    return bool(query.strip()) or scope not in ("all", "")
