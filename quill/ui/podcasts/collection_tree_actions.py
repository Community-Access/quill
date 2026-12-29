"""Explicit Cast publisher-collection review, search, refresh and follow actions.

The tree never creates a generic personal subscription or hands a feed URL to
playback. The single and batch follow routes use the restricted public collection
reader and constructor, and only after review. Existing personal subscriptions
use the established unsubscribe and episode-view surfaces.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.podcasts import followed_collections as core


def _closed(host: Any) -> bool:
    return bool(getattr(host, "_cast_closed", False) or getattr(host, "_cast_closing", False))


def _label(row: core.Collection) -> str:
    return str(getattr(row, "display_label", row.name))


def _report(host: Any, title: str, text: str) -> None:
    # The family's generic read-only, keyboard-readable report, with Copy/Close.
    from quill.ui.converter_dialogs import show_text

    show_text(host, title, text)


def _confirm(host: Any, title: str, text: str) -> bool:
    from quill.ui.dialog_contract import show_message_box

    wx = host._wx
    return (
        show_message_box(
            text,
            title,
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            host.frame,
            announce=host._announce,
        )
        == wx.YES
    )


def _submit(host: Any, name: str, work: Any, arrived: Any) -> None:
    def show(value: Any) -> None:
        if not _closed(host):
            arrived(value)

    try:
        host._task_manager.submit(
            name,
            work,
            on_success=lambda _op, value: host._wx.CallAfter(lambda: show(value)),
            on_failure=lambda _op, _exc: host._wx.CallAfter(
                lambda: (
                    not _closed(host) and host._announce("The collection action could not finish.")
                )
            ),
        )
    except RuntimeError:
        host._announce("Collection work is unavailable.")


def review_new(host: Any) -> None:
    from quill.core.podcasts import collection_review
    from quill.ui.podcasts.followed_collection_commands import _choose

    def work(**_kw: object) -> Any:
        return collection_review.review_changes(app_data_dir())

    def arrived(changes: Any) -> None:
        if not changes:
            host._announce(
                "No new changes in the last collection snapshots. Refresh All to check online."
            )
            return
        labels = [
            f"{_label(change.collection)}: {len(change.added)} added, "
            f"{len(change.removed)} removed, {len(change.renamed)} renamed"
            for change in changes
        ]
        index = _choose(
            host,
            "What's New in Collections",
            "Choose a publisher's last retrieved changes to review.",
            labels,
        )
        if index is None:
            return
        change = changes[index]
        lines = [
            labels[index],
            "",
            *[f"Added: {feed.title}" for feed in change.added],
            *[f"Removed: {feed.title}" for feed in change.removed],
            *[f"Changed: {before.title} to {after.title}" for before, after in change.renamed],
        ]
        _report(host, "Collection Changes", "\n".join(lines))
        if _confirm(
            host,
            "Mark Collection Changes Reviewed",
            "Mark this displayed snapshot as reviewed? The podcasts you follow stay unchanged.",
        ):
            try:
                count = collection_review.mark_reviewed(
                    app_data_dir(), {change.collection.url: change.snapshot}
                )
            except (OSError, core.CollectionError):
                host._announce("Could not save the reviewed snapshot.")
                return
            host._announce(f"Marked {count} collection snapshot(s) reviewed.")

    _submit(host, "cast-collection-review", work, arrived)


def search(host: Any) -> None:
    from quill.core.podcasts import collection_review
    from quill.ui.podcasts.followed_collection_commands import _choose, _entry

    query = _entry(
        host, "Search Collections", "Find podcasts in the last retrieved publisher collections:"
    )
    if not query:
        return

    def work(**_kw: object) -> Any:
        return collection_review.search_collections(app_data_dir(), query)

    def arrived(matches: Any) -> None:
        if not matches:
            host._announce(
                "No matches in the last retrieved collections. Refresh All to check again."
            )
            return
        labels = [f"{match.feed.title}, {_label(match.collection)}" for match in matches]
        index = _choose(host, "Collection Matches", "Choose a podcast to preview.", labels)
        if index is not None:
            match = matches[index]
            from quill.ui.podcasts.collection_tree import _preview

            _preview(host, match.collection, match.feed)

    _submit(host, "cast-collection-search", work, arrived)


def refresh_all(host: Any) -> None:
    from quill.core.podcasts import collection_review
    from quill.ui.podcasts.collection_tree import reload_registry

    if getattr(host, "_safe_mode", False):
        host._announce(
            "Collection refresh is off in Safe Mode. The last retrieved lists remain available."
        )
        return
    if getattr(host, "_cast_collection_refresh_all_running", False):
        host._announce("Collection refresh is already running.")
        return
    host._cast_collection_refresh_all_running = True
    host._announce("Refreshing followed public publisher collections.")

    opened = tuple(getattr(host, "_cast_collection_snapshots", {}))

    def work(cancellation_token: Any = None, **_kw: object) -> Any:
        summary = collection_review.refresh_all(
            app_data_dir(),
            safe_mode=host._safe_mode,
            is_cancelled=lambda: bool(cancellation_token and cancellation_token.is_cancelled()),
        )

        updates = {
            url: cached
            for url in opened
            if (cached := core.cached_snapshot(app_data_dir(), url)) is not None
        }
        return summary, updates

    def finish(result: Any) -> None:
        host._cast_collection_refresh_all_running = False
        summary, updates = result
        host.__dict__.setdefault("_cast_collection_snapshots", {}).update(updates)
        reload_registry(host)
        host._announce(
            f"Checked {summary.checked} collections: {summary.fresh} refreshed, "
            f"{summary.stale} last-good, {summary.failed} failed, "
            f"{summary.added} podcasts added, {summary.removed} removed, "
            f"{summary.renamed} renamed, {summary.remaining} not checked."
        )

    def fail(_op: str, _error: BaseException) -> None:
        def show() -> None:
            host._cast_collection_refresh_all_running = False
            if not _closed(host):
                host._announce(
                    "Collection refresh stopped. The last retrieved data remains available."
                )

        host._wx.CallAfter(show)

    try:
        host._task_manager.submit(
            "cast-collection-refresh-all",
            work,
            on_success=lambda _op, value: host._wx.CallAfter(
                lambda: not _closed(host) and finish(value)
            ),
            on_failure=fail,
        )
    except RuntimeError as error:
        fail("", error)


def information(host: Any, row: core.Collection, feed: core.Feed | None = None) -> None:
    from quill.core.podcasts import collection_review

    if feed is not None:
        path = " / ".join(feed.folder) or "Collection root"
        _report(
            host,
            "Collection Podcast Information",
            f"{feed.title}\nPublisher collection: {_label(row)}\n"
            f"Folder: {path}\nPublic feed: {feed.url}\nCollection source: {row.url}\n"
            "Listing data only. This information action has not checked the publisher feed.",
        )
        return
    try:
        text = collection_review.collection_information(app_data_dir(), row)
    except (OSError, core.CollectionError):
        host._announce("Could not read collection information.")
        return
    _report(host, "Collection Information", text)


def export(host: Any, row: core.Collection, path: tuple[str, ...] = ()) -> None:
    from quill.ui.podcasts.followed_collection_commands import _export

    snapshot = core.cached_snapshot(app_data_dir(), row.url)
    if snapshot is None:
        host._announce("Open the collection before exporting its last retrieved OPML.")
        return
    if path:
        snapshot = replace(
            snapshot, feeds=tuple(f for f in snapshot.feeds if f.folder[: len(path)] == path)
        )
    _export(host, row, snapshot)


def subscribed_show(host: Any, feed: core.Feed) -> Any:
    return host._podcast_library.find_show_by_feed_url(feed.url)


def view_episodes(host: Any, row: core.Collection, feed: core.Feed) -> None:
    show = subscribed_show(host, feed)
    if show is not None:
        host._open_show_in_place(show)
        return
    from quill.ui.podcasts.collection_tree import _preview

    _preview(host, row, feed)


def unfollow(host: Any, feed: core.Feed) -> None:
    from quill.ui.podcasts.show_actions import unsubscribe_show_prompt

    show = subscribed_show(host, feed)
    if show is None:
        host._announce("You do not follow this podcast personally.")
        return
    unsubscribe_show_prompt(
        host.frame,
        host._podcast_library,
        show,
        announce=host._announce,
        on_change=lambda: host._save_podcast_library(refresh_now=True),
        download_queue=getattr(host, "_podcast_download_queue", None),
    )


def follow_all(host: Any, row: core.Collection, path: tuple[str, ...] = ()) -> None:
    from quill.ui.podcasts.collection_membership import enabled as follow_enabled

    if not follow_enabled():
        host._announce("Following public collection feeds is not enabled yet.")
        return
    from quill.ui.podcasts.collection_tree import _still_followed
    from quill.ui.podcasts.followed_collection_commands import follow_all as review_follow

    if not _still_followed(row):
        host._announce("This publisher collection is no longer followed.")
        return
    snapshot = core.cached_snapshot(app_data_dir(), row.url)
    if snapshot is None:
        host._announce("Open this collection before reviewing its podcasts.")
        return
    review_follow(
        host,
        [(row.url, feed) for feed in snapshot.feeds if feed.folder[: len(path)] == path],
    )
