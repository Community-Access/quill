"""Pinned repositories + favorited items for the GitHub Items viewer.

Ported from GHManage (https://github.com/kellylford/GHManage —
``pinned_repos.py`` / ``favorites.py``) onto QUILL's persistence conventions:
atomic JSON writes under the app data dir, corrupt files degrade to empty
(never a crash), keys deduplicate case-insensitively.

* **Pinned repositories** — a short, curated ``owner/repo`` list so switching
  between the handful of repos you actually work in is one pick, not retyping.
* **Favorites** — bookmarked items (an issue, a PR, a branch, a release...)
  from any repo, carrying enough metadata to list them in one mixed view and
  reopen them in the browser.

wx-free; in scope for strict ``mypy``.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.storage import (
    StoreUnreadableError,
    quarantine_damaged,
    read_json,
    read_json_strict,
    write_json_atomic,
)

__all__ = [
    "FavoriteItem",
    "GitHubSavedItems",
]

_FILENAME = "github_saved_items.json"
_log = logging.getLogger(__name__)


def _listed(raw: dict[str, object], key: str) -> list[object]:
    """``raw[key]`` when it is a list; a wrong-typed field (``{"pinned": 5}``) is empty."""
    value = raw.get(key)
    return value if isinstance(value, list) else []


def _read_store(target: Path) -> tuple[object, bool]:
    """The file's JSON, and whether saving over it is safe.

    A damaged file is moved aside to ``<name>.bad-<n>`` first, so the next save
    starts a fresh file without destroying it; a file that cannot be read right
    now (locked by a sync client, say) is left alone and saving is refused for
    this session, so the last known-good copy is never overwritten (#4697).
    """
    try:
        return read_json_strict(target, {}, expected_type=dict), True
    except StoreUnreadableError as exc:
        _log.warning("GitHub saved items: %s", exc)
        if exc.damaged and quarantine_damaged(target) is not None:
            return {}, True
        return {}, False


@dataclass(frozen=True, slots=True)
class FavoriteItem:
    """A bookmarked GitHub item from any view, across any repo (GHManage parity)."""

    repo: str
    item_type: str  # "issue" / "pr" / "branch" / "commit" / "tag" / "release" / "workflow"
    url: str
    title: str
    subtitle: str = ""
    added_at: str = ""

    @property
    def key(self) -> str:
        return f"{self.repo.lower()}|{self.item_type}|{self.url}"


@dataclass(slots=True)
class GitHubSavedItems:
    """Pinned repos, favorites, columns, and reusable global search queries."""

    path: Path
    pinned: list[str]
    favorites: list[FavoriteItem]
    columns: dict[str, list[str]]
    searches: list[str] | None = None
    recent: list[str] | None = None
    pinned_searches: list[str] | None = None
    """Saved searches that are also nodes of their own under Saved Searches (GH-R-053)."""
    writable: bool = True
    """False when the file exists but could not be read: saving would destroy it."""

    @classmethod
    def load(
        cls,
        path: Path | None = None,
        *,
        account_key: str | None = None,
    ) -> GitHubSavedItems:
        """Load local navigation preferences, isolated by authenticated account.

        ``path`` retains the legacy/test API. A first authenticated account
        adopts the old shared file once; the legacy file is kept beside the
        account-scoped copy as a migration backup.
        """
        if path is not None:
            target = path
        elif account_key is None:
            target = app_data_dir() / _FILENAME
        else:
            digest = hashlib.sha256(account_key.encode("utf-8")).hexdigest()[:32]
            data_dir = app_data_dir()
            target = data_dir / f"github_saved_items_{digest}.json"
            legacy = data_dir / _FILENAME
            if account_key != "anonymous" and not target.exists() and legacy.exists():
                marker = data_dir / "github_saved_items_migration.json"
                marker_data = read_json(marker, default={})
                owner_key = marker_data.get("owner_key") if isinstance(marker_data, dict) else None
                if owner_key is None:
                    try:
                        write_json_atomic(marker, {"owner_key": account_key})
                    except OSError:
                        owner_key = ""
                    else:
                        owner_key = account_key
                if owner_key == account_key:
                    legacy_data = read_json(legacy, default={})
                    if isinstance(legacy_data, dict):
                        write_json_atomic(target, legacy_data)
        raw, writable = _read_store(target)
        pinned: list[str] = []
        favorites: list[FavoriteItem] = []
        columns: dict[str, list[str]] = {}
        searches: list[str] = []
        recent: list[str] = []
        pinned_searches: list[str] = []
        if isinstance(raw, dict):
            for entry in _listed(raw, "pinned"):
                if isinstance(entry, str) and "/" in entry:
                    pinned.append(entry)
            for entry in _listed(raw, "favorites"):
                if not isinstance(entry, dict):
                    continue
                repo = str(entry.get("repo", ""))
                url = str(entry.get("url", ""))
                if not repo or not url:
                    continue
                favorites.append(
                    FavoriteItem(
                        repo=repo,
                        item_type=str(entry.get("item_type", "issue")),
                        url=url,
                        title=str(entry.get("title", "")),
                        subtitle=str(entry.get("subtitle", "")),
                        added_at=str(entry.get("added_at", "")),
                    )
                )
            raw_columns = raw.get("columns", {})
            if isinstance(raw_columns, dict):
                for view, cols in raw_columns.items():
                    if isinstance(view, str) and isinstance(cols, list):
                        names = [c for c in cols if isinstance(c, str)]
                        if names:
                            columns[view] = names
            raw_searches = raw.get("searches", [])
            if isinstance(raw_searches, list):
                searches = [
                    value for value in raw_searches if isinstance(value, str) and value.strip()
                ]
            pinned_searches = [
                value
                for value in _listed(raw, "pinned_searches")
                if isinstance(value, str) and value.strip() and value in searches
            ]
            raw_recent = raw.get("recent", [])
            if isinstance(raw_recent, list):
                recent = [value for value in raw_recent if isinstance(value, str) and "/" in value][
                    :20
                ]
        return cls(
            path=target,
            pinned=pinned,
            favorites=favorites,
            columns=columns,
            searches=searches,
            recent=recent,
            pinned_searches=pinned_searches,
            writable=writable,
        )

    def save(self) -> None:
        if not self.writable:
            _log.warning("GitHub saved items: %s was unreadable; not saving over it", self.path)
            return
        write_json_atomic(
            self.path,
            {
                "pinned": list(self.pinned),
                "favorites": [asdict(entry) for entry in self.favorites],
                "columns": {view: list(cols) for view, cols in self.columns.items()},
                "searches": list(self.searches or []),
                "recent": list(self.recent or []),
                "pinned_searches": list(self.pinned_searches or []),
            },
        )

    # -- pinned repositories ------------------------------------------------ #

    def pin_repo(self, repo: str) -> bool:
        """Pin ``owner/repo`` (case-insensitive dedup). True when newly added."""
        name = repo.strip()
        if not name or "/" not in name:
            return False
        if name.lower() in (existing.lower() for existing in self.pinned):
            return False
        self.pinned.append(name)
        self.save()
        return True

    def unpin_repo(self, repo: str) -> bool:
        """Remove ``owner/repo`` from the pinned list. True when it was pinned."""
        before = len(self.pinned)
        self.pinned = [entry for entry in self.pinned if entry.lower() != repo.strip().lower()]
        if len(self.pinned) != before:
            self.save()
            return True
        return False

    def is_pinned(self, repo: str) -> bool:
        return repo.strip().lower() in (entry.lower() for entry in self.pinned)

    # -- favorites ------------------------------------------------------------ #

    def add_favorite(self, item: FavoriteItem) -> bool:
        """Bookmark an item (dedup by repo+type+url). True when newly added."""
        if not item.repo or not item.url:
            return False
        if any(existing.key == item.key for existing in self.favorites):
            return False
        stamped = (
            item
            if item.added_at
            else FavoriteItem(
                repo=item.repo,
                item_type=item.item_type,
                url=item.url,
                title=item.title,
                subtitle=item.subtitle,
                added_at=datetime.now(UTC).isoformat(timespec="seconds"),
            )
        )
        self.favorites.append(stamped)
        self.save()
        return True

    def remove_favorite(self, key: str) -> bool:
        before = len(self.favorites)
        self.favorites = [entry for entry in self.favorites if entry.key != key]
        if len(self.favorites) != before:
            self.save()
            return True
        return False

    # -- per-view column visibility (Columns... menu) ------------------------ #

    def get_columns(self, view: str, default: list[str]) -> list[str]:
        """Saved visible columns for *view*, or *default* if never set."""
        saved = self.columns.get(view)
        return list(saved) if saved else list(default)

    def set_columns(self, view: str, visible: list[str]) -> None:
        """Persist *visible* as the chosen columns for *view*."""
        self.columns[view] = list(visible)
        self.save()

    def save_search(self, query: str) -> bool:
        value = query.strip()
        if not value or value.casefold() in (entry.casefold() for entry in self.searches or []):
            return False
        if self.searches is None:
            self.searches = []
        self.searches.append(value)
        self.save()
        return True

    def pin_search(self, query: str, pinned: bool = True) -> bool:
        """Make a saved search a node of its own, or stop; True when that changed."""
        have = list(self.pinned_searches or [])
        known = query in (self.searches or [])
        if pinned and (not known or query in have):
            return False
        if not pinned and query not in have:
            return False
        self.pinned_searches = [*have, query] if pinned else [q for q in have if q != query]
        self.save()
        return True

    def remove_search(self, query: str) -> bool:
        self.pinned_searches = [
            entry for entry in self.pinned_searches or [] if entry.casefold() != query.casefold()
        ]
        before = len(self.searches or [])
        self.searches = [
            entry for entry in self.searches or [] if entry.casefold() != query.casefold()
        ]
        if len(self.searches) == before:
            return False
        self.save()
        return True

    def remember_repo(self, repo: str) -> None:
        name = repo.strip()
        if not name or "/" not in name:
            return
        if self.recent and self.recent[0].casefold() == name.casefold():
            return
        self.recent = [name] + [
            entry for entry in self.recent or [] if entry.casefold() != name.casefold()
        ][:19]
        self.save()
