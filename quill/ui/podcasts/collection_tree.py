"""The native Cast Podcasts tree's followed publisher collections.

No collection row is a personal subscription/show id. Root expansion loads only
local metadata; a deliberate publisher expansion or Refresh reads the public
OPML through the reviewed collection worker. Programmatic redraw never contacts
publishers. Feed activation delegates to the review-only public preview route.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.podcasts import followed_collections as core
from quill.core.podcasts.library_view import Node

ROOT = "followed_collections"
PUBLISHER = "followed_collection_publisher"
FOLDER = "followed_collection_folder"
FEED = "followed_collection_feed"
ACTION = "followed_collection_action"
KINDS = frozenset({ROOT, PUBLISHER, FOLDER, FEED, ACTION})
ROOT_KEY = (ROOT, "collections")
PAGE_SIZE = 200


@dataclass(frozen=True)
class Target:
    collection: core.Collection | None = None
    path: tuple[str, ...] = ()
    feed: core.Feed | None = None
    action: str = ""


def _identity(*parts: str) -> str:
    return hashlib.sha256("\x00".join(parts).encode("utf-8")).hexdigest()


def _publisher_id(row: core.Collection) -> str:
    return _identity(row.url)


def _folder_id(row: core.Collection, path: tuple[str, ...]) -> str:
    return _identity(row.url, *path)


def _label(row: core.Collection) -> str:
    return str(getattr(row, "display_label", row.name))


def _closed(host: Any) -> bool:
    return bool(getattr(host, "_cast_closed", False) or getattr(host, "_cast_closing", False))


def _reload(host: Any) -> None:
    if not _closed(host):
        host._reload_library_tree()


def plan(host: Any) -> Node:
    """Pure rows from already loaded registry and snapshots, bounded per branch."""
    registry: tuple[core.Collection, ...] | None = getattr(host, "_cast_collection_registry", None)
    snapshots: dict[str, core.Snapshot] = getattr(host, "_cast_collection_snapshots", {})
    opened: set[str] = getattr(host, "_cast_collection_opened", set())
    pages: dict[str, int] = getattr(host, "_cast_collection_pages", {})
    pending = getattr(host, "_cast_collection_pending", set())
    guarded = getattr(host, "_cast_guarded_membership_urls", frozenset())
    targets: dict[tuple[str, str], Target] = {ROOT_KEY: Target()}

    def node(
        kind: str, key: str, label: str, target: Target, children: list[Node] | None = None
    ) -> Node:
        targets[(kind, key)] = target
        return Node(kind, key, label, children or [])

    def action(
        row: core.Collection | None, path: tuple[str, ...], key: str, label: str, operation: str
    ) -> Node:
        return node(ACTION, key, label, Target(row, path, action=operation))

    def children(
        row: core.Collection, snapshot: core.Snapshot, path: tuple[str, ...]
    ) -> list[Node]:
        rows: list[tuple[str, tuple[str, ...] | core.Feed]] = []
        seen: set[tuple[str, ...]] = set()
        for feed in snapshot.feeds:
            if feed.folder[: len(path)] != path:
                continue
            if len(feed.folder) > len(path):
                folder = feed.folder[: len(path) + 1]
                if folder not in seen:
                    seen.add(folder)
                    rows.append((FOLDER, folder))
            else:
                rows.append((FEED, feed))
        parent_id = _folder_id(row, path)
        limit = pages.get(parent_id, PAGE_SIZE)
        result = []
        for kind, value in rows[:limit]:
            if kind == FOLDER:
                folder_path = value
                assert isinstance(folder_path, tuple)
                key = _folder_id(row, folder_path)
                nested = (
                    children(row, snapshot, folder_path)
                    if key in opened
                    else [action(row, folder_path, f"load:{key}", "Open folder", "folder")]
                )
                result.append(node(FOLDER, key, folder_path[-1], Target(row, folder_path), nested))
            else:
                feed = value
                assert isinstance(feed, core.Feed)
                result.append(
                    node(
                        FEED,
                        _identity(row.url, feed.url),
                        feed.title + (" (followed in collection)" if feed.url in guarded else ""),
                        Target(row, path, feed),
                    )
                )
        remaining = len(rows) - len(result)
        if remaining:
            result.append(
                action(
                    row,
                    path,
                    f"more:{parent_id}",
                    f"{remaining} more -- show next {min(PAGE_SIZE, remaining)}",
                    "more",
                )
            )
        return result

    root_label = "Collections"
    if registry is None:
        rows = [action(None, (), "load:root", "Open followed publisher collections", "registry")]
    elif not registry:
        if getattr(host, "_cast_collection_registry_error", False):
            rows = [
                action(None, (), "load:root", "Could not read collections -- retry", "registry")
            ]
        else:
            rows = [action(None, (), "follow:root", "Follow a Podcast Collection...", "follow")]
    else:
        rows = []
        root_label += f" ({len(registry)})"
        ordered = sorted(
            enumerate(registry),
            key=lambda pair: (
                not getattr(pair[1], "pinned", False),
                getattr(pair[1], "pin_order", -1) if getattr(pair[1], "pinned", False) else pair[0],
            ),
        )
        for _index, row in ordered:
            key = _publisher_id(row)
            snapshot = snapshots.get(row.url)
            if snapshot is None:
                text = (
                    "Loading collection..." if row.url in pending else "Open and refresh collection"
                )
                nested = [action(row, (), f"load:{key}", text, "publisher")]
            else:
                nested = children(row, snapshot, ())
                if not nested:
                    nested = [
                        action(row, (), f"load:{key}", "No public feeds -- refresh", "publisher")
                    ]
            label = _label(row)
            if row.url in pending and snapshot is not None:
                label += " (refreshing; last retrieved podcasts)"
            elif snapshot is not None and snapshot.status.startswith("Could not refresh"):
                label += " (last good snapshot)"
            rows.append(node(PUBLISHER, key, label, Target(row), nested))
    from quill.ui.podcasts.collection_membership import enabled

    if enabled():
        count = f" ({len(guarded)})" if hasattr(host, "_cast_guarded_membership_urls") else ""
        rows.append(action(None, (), "my:collections", f"My Collection Podcasts{count}...", "my"))
        rows.append(
            action(None, (), "queue:collections", "Local Collection Play Queue...", "queue")
        )
    host._cast_collection_targets = targets
    return Node(ROOT, ROOT_KEY[1], root_label, rows)


def reload_registry(host: Any) -> None:
    """Reload after follow/rename/remove or an explicit root expansion; no network."""
    if _closed(host):
        return
    try:
        registry = core.load(app_data_dir())
    except (OSError, core.CollectionError):
        host._cast_collection_registry_error = True
        # Preserve the last usable list rather than turning a failed read into deletions.
        if getattr(host, "_cast_collection_registry", None) is None:
            host._cast_collection_registry = ()
        host._announce("Could not read your followed collections. Nothing was changed.")
        _reload(host)
        return
    host._cast_collection_registry_error = False
    host._cast_collection_registry = registry
    from quill.ui.podcasts import collection_membership as membership

    if membership.enabled():
        membership.snapshot(host)  # local metadata only; plan itself never reads disk
    eligible = {row.url for row in registry}
    snapshots = getattr(host, "_cast_collection_snapshots", {})
    host._cast_collection_snapshots = {
        url: data for url, data in snapshots.items() if url in eligible
    }
    pending = getattr(host, "_cast_collection_pending", set())
    pending.intersection_update(eligible)
    requests = getattr(host, "_cast_collection_request_ids", {})
    for url in tuple(requests):
        if url not in eligible:
            requests.pop(url, None)
    _reload(host)


def _target(host: Any, selected: tuple[str, str]) -> Target | None:
    return getattr(host, "_cast_collection_targets", {}).get(selected)


def _still_followed(row: core.Collection) -> bool:
    try:
        return any(item.url == row.url for item in core.load(app_data_dir()))
    except (OSError, core.CollectionError):
        return False


def refresh_publisher(host: Any, row: core.Collection) -> None:
    """One deliberate update, using last-good data if the publisher is unavailable."""
    if _closed(host) or not _still_followed(row):
        return
    pending = host.__dict__.setdefault("_cast_collection_pending", set())
    if row.url in pending:
        return
    pending.add(row.url)
    request_ids = host.__dict__.setdefault("_cast_collection_request_ids", {})
    token = object()
    request_ids[row.url] = token
    host._announce(f"Opening {_label(row)}.")
    _reload(host)

    def deliver_snapshot(snapshot: core.Snapshot | None, *, final: bool, error: str = "") -> None:
        if request_ids.get(row.url) is not token:
            return
        if final:
            request_ids.pop(row.url, None)
            pending.discard(row.url)
        if _closed(host) or not _still_followed(row):
            return
        if snapshot is not None:
            host.__dict__.setdefault("_cast_collection_snapshots", {})[row.url] = snapshot
        if final:
            host._announce(
                error or (snapshot.status if snapshot is not None else "Could not open collection.")
            )
        if final:
            reload_registry(host)
        else:
            _reload(host)

    def work(**_kwargs: object) -> core.Snapshot:
        if not _still_followed(row):
            raise core.CollectionError("This publisher collection is no longer followed.")
        cached_read = getattr(core, "cached_snapshot", None) or core._read
        cached = cached_read(app_data_dir(), row.url)
        if cached is not None:
            host._wx.CallAfter(lambda: deliver_snapshot(cached, final=False))
        return core.refresh(app_data_dir(), row.url, safe_mode=host._safe_mode)

    def failed(_operation: str, error: BaseException) -> None:
        sentence = (
            str(error) if isinstance(error, core.CollectionError) else "Could not open collection."
        )
        host._wx.CallAfter(lambda: deliver_snapshot(None, final=True, error=sentence))

    try:
        host._task_manager.submit(
            "cast-collection-tree-refresh",
            work,
            on_success=lambda _op, snapshot: host._wx.CallAfter(
                lambda: deliver_snapshot(snapshot, final=True)
            ),
            on_failure=failed,
        )
    except RuntimeError:
        deliver_snapshot(None, final=True, error="Collection refresh is unavailable.")


def expanding(host: Any, selected: tuple[str, str]) -> bool:
    """Only actual user expansion reads metadata or requests public refresh."""
    kind, key = selected
    if kind not in KINDS:
        return False
    if getattr(host, "_cast_tree_mutating", False) or _closed(host):
        return True
    target = _target(host, selected)
    if kind == ROOT:
        host._wx.CallAfter(lambda: reload_registry(host))
    elif kind == PUBLISHER and target and target.collection:
        row = target.collection
        host._wx.CallAfter(lambda: refresh_publisher(host, row))
    elif kind == FOLDER:
        host.__dict__.setdefault("_cast_collection_opened", set()).add(key)
        host._wx.CallAfter(lambda: _reload(host))
    return True


def _toggle(host: Any) -> None:
    tree = host._shows_tree
    item = tree.GetSelection()
    if item.IsOk():
        if tree.IsExpanded(item):
            tree.Collapse(item)
        else:
            tree.Expand(item)


def _preview(host: Any, row: core.Collection, feed: core.Feed) -> None:
    if not _still_followed(row):
        host._announce("This publisher collection is no longer followed.")
        return
    from quill.ui.podcasts import collection_membership as membership
    from quill.ui.podcasts.followed_collection_commands import _preview as preview

    guarded = membership.followed(host, feed.url)
    if guarded is not None:
        membership.open_show(host, guarded.id)
        return
    preview(host, feed, collection_url=row.url)


def activate(host: Any, selected: tuple[str, str]) -> bool:
    kind, key = selected
    if kind not in KINDS:
        return False
    target = _target(host, selected)
    if kind in (ROOT, PUBLISHER, FOLDER):
        _toggle(host)
    elif target and kind == FEED and target.collection and target.feed:
        _preview(host, target.collection, target.feed)
    elif target and kind == ACTION:
        row = target.collection
        if target.action == "registry":
            reload_registry(host)
        elif target.action == "queue":
            from quill.ui.podcasts.collection_queue_dialog import open_queue

            open_queue(host)
        elif target.action == "my":
            from quill.ui.podcasts.collection_membership import open_my

            open_my(host)
        elif target.action == "follow":
            from quill.ui.podcasts.followed_collection_commands import follow

            follow(host)
        elif target.action == "publisher" and row:
            refresh_publisher(host, row)
        elif target.action == "folder" and row:
            host.__dict__.setdefault("_cast_collection_opened", set()).add(
                _folder_id(row, target.path)
            )
            _reload(host)
        elif target.action == "more" and row:
            pages = host.__dict__.setdefault("_cast_collection_pages", {})
            parent = _folder_id(row, target.path)
            pages[parent] = pages.get(parent, PAGE_SIZE) + PAGE_SIZE
            _reload(host)
    return True


def context_entries(
    host: Any, selected: tuple[str, str]
) -> list[tuple[str, Callable[[], object]]] | None:
    kind, _key = selected
    if kind not in KINDS:
        return None
    from quill.ui.podcasts import collection_tree_actions as actions
    from quill.ui.podcasts import followed_collection_commands as commands
    from quill.ui.podcasts.collection_membership import enabled as follow_enabled
    from quill.ui.podcasts.feature_rows import area_on

    target = _target(host, selected)
    exports = area_on(host, "backups")
    if kind == ROOT:
        rows = [
            ("&Open or Close Collections", lambda: activate(host, selected)),
            ("What's &New in Collections...", lambda: actions.review_new(host)),
            ("&Refresh All Collections", lambda: actions.refresh_all(host)),
            ("&Search Collections...", lambda: actions.search(host)),
            ("&Manage Collections...", lambda: commands.open_collections(host)),
        ]
        if area_on(host, "directory"):
            rows.insert(4, ("&Follow Podcast Collection...", lambda: commands.follow(host)))
        return rows
    if target is None or target.collection is None:
        return [("&Open", lambda: activate(host, selected))]
    row = target.collection
    if kind == PUBLISHER:
        entries = [
            ("&Open or Close", lambda: activate(host, selected)),
            ("&Refresh Collection", lambda: refresh_publisher(host, row)),
            ("Collection &Information...", lambda: actions.information(host, row)),
            ("Re&name Collection...\tF2", lambda: rename_selected(host, selected)),
            ("S&top Following Collection...\tDelete", lambda: remove_selected(host, selected)),
        ]
        if exports:
            snapshot = ("&Export OPML Snapshot...", lambda: actions.export(host, row))
            entries.insert(-1, snapshot)
        if follow_enabled():
            entries.insert(1, ("&Follow All Podcasts...", lambda: actions.follow_all(host, row)))
        return entries
    if kind == FOLDER:
        entries = [
            ("&Open or Close Folder", lambda: activate(host, selected)),
            ("&Refresh Publisher Collection", lambda: refresh_publisher(host, row)),
        ]
        if exports:
            entries.append((
                "&Export Folder Snapshot...",
                lambda: actions.export(host, row, target.path),
            ))
        if follow_enabled():
            entries.insert(
                1,
                (
                    "&Follow All Podcasts in Folder...",
                    lambda: actions.follow_all(host, row, target.path),
                ),
            )
        return entries
    if kind == FEED and target.feed is not None:
        feed = target.feed
        from quill.ui.podcasts import collection_membership as membership

        guarded = membership.followed(host, feed.url)
        if guarded is not None:
            entries = [
                ("&View Collection Episodes...", lambda: membership.open_show(host, guarded.id)),
                ("&Unfollow Collection Podcast...", lambda: membership.unfollow(host, guarded.id)),
            ]
        elif actions.subscribed_show(host, feed) is None:
            label = "&Preview or Follow Podcast..." if follow_enabled() else "&Preview Podcast..."
            entries = [(label, lambda: activate(host, selected))]
        else:
            entries = [
                ("&View Episodes...", lambda: actions.view_episodes(host, row, feed)),
                ("&Unfollow This Podcast...", lambda: actions.unfollow(host, feed)),
            ]
        entries.append((
            "Podcast &Information and Source...",
            lambda: actions.information(host, row, feed),
        ))
        return entries
    return [("&Open", lambda: activate(host, selected))]


def selection_help(host: Any, selected: tuple[str, str]) -> str:
    kind = selected[0]
    if kind == ROOT:
        return (
            "Collections: followed publishers, separate from the podcasts you follow. "
            "Right Arrow opens it; Shift+F10 manages collections."
        )
    if kind == PUBLISHER:
        return (
            "Publisher collection. Expand to refresh its public OPML; a last good snapshot "
            "remains available offline. Shift+F10 offers actions."
        )
    if kind == FOLDER:
        return (
            "Publisher's folder from the OPML. Expand to browse; this does not change your "
            "own podcast folders."
        )
    if kind == FEED:
        from quill.ui.podcasts.collection_membership import enabled as follow_enabled

        if follow_enabled():
            return (
                "Public collection podcast. Enter previews the feed; explicitly choose whether "
                "to follow it. Selecting it does not play or follow it automatically."
            )
        return (
            "Public collection podcast. Enter previews the feed, without following or playing it."
        )
    if kind == ACTION:
        return "Enter performs the named collection action."
    return ""


def rename_selected(host: Any, selected: tuple[str, str]) -> bool:
    if selected[0] not in KINDS:
        return False
    target = _target(host, selected)
    if selected[0] == PUBLISHER and target and target.collection:
        from quill.ui.podcasts import followed_collection_commands as commands

        rename = getattr(commands, "rename_collection", None)
        if callable(rename):
            rename(host, target.collection)
        else:
            commands.open_collections(host)
    else:
        host._announce(
            "Only a followed collection can be renamed; publisher folders and feeds "
            "keep their names."
        )
    return True


def remove_selected(host: Any, selected: tuple[str, str]) -> bool:
    if selected[0] not in KINDS:
        return False
    target = _target(host, selected)
    if selected[0] == PUBLISHER and target and target.collection:
        from quill.ui.podcasts import followed_collection_commands as commands

        remove = getattr(commands, "remove_collection", None)
        if callable(remove):
            remove(host, target.collection)
        else:
            commands.open_collections(host)
    else:
        host._announce(
            "Remove the followed collection itself; the podcasts you follow stay unchanged."
        )
    return True


def refresh_selected(host: Any, selected: tuple[str, str]) -> bool:
    if selected[0] not in KINDS:
        return False
    target = _target(host, selected)
    if target and target.collection:
        refresh_publisher(host, target.collection)
    else:
        reload_registry(host)
    return True
