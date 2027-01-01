"""Cast's followed public podcast collections: explicit preview and follow."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.podcasts import followed_collections as collections
from quill.ui import collection_surface as life
from quill.ui.podcasts import collection_membership as membership

FOLLOW_BATCH_LIMIT = 20
# These explicit edits run on the UI thread; report contention instead of
# waiting for the longer bounded core/worker lock budget.
_UI_LOCK_TIMEOUT_S = 0.2


def add_collection_items(host: Any, menu: Any, wx: Any) -> None:
    from quill.ui.podcasts import audiobook_collections_command as audiobooks

    audiobook_id, add_id, open_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
    from quill.ui.podcasts.feature_rows import area_on

    directory = area_on(host, "directory")  # both rows bring podcasts in
    if directory:
        menu.Append(audiobook_id, host._menu_label(audiobooks.MENU_LABEL, audiobooks.COMMAND_ID))
    host.frame.Bind(wx.EVT_MENU, lambda _e: host.open_audiobook_collections(), id=audiobook_id)
    from quill.core.podcasts.interface_profiles import area_visible

    if directory and area_visible(getattr(host, "_podcast_library", None), "collections"):
        menu.Append(add_id, "Follow Podcast Collection...")
        host.frame.Bind(wx.EVT_MENU, lambda _e: follow(host), id=add_id)
    host.frame.Bind(wx.EVT_MENU, lambda _e: open_collections(host), id=open_id)
    host._keep_menu_ids(audiobook_id, add_id, open_id)


def _choose(host: Any, title: str, question: str, labels: list[str]) -> int | None:
    wx = host._wx
    with wx.SingleChoiceDialog(host.frame, question, title, labels) as dialog:
        if life.modal(host, dialog, title) != wx.ID_OK:
            return None
        index = dialog.GetSelection()
        return index if 0 <= index < len(labels) else None


def _entry(host: Any, title: str, label: str) -> str | None:
    wx = host._wx
    with wx.TextEntryDialog(host.frame, label, title) as dialog:
        return dialog.GetValue().strip() if life.modal(host, dialog, title) == wx.ID_OK else None


def _load(host: Any, row: collections.Collection, arrived: Any) -> None:
    generation = life.begin(host)
    if not life.current(host, generation):
        return
    host._announce(f"Opening {row.name}.")

    def _work(**_kwargs: object) -> collections.Snapshot:
        return collections.refresh(app_data_dir(), row.url, safe_mode=host._safe_mode)

    def _ok(_op: str, snapshot: collections.Snapshot) -> None:
        life.deliver(host, generation, arrived, snapshot)

    def _failed(_op: str, error: BaseException) -> None:
        message = (
            str(error)
            if isinstance(error, collections.CollectionError)
            else "Could not load the collection."
        )
        life.deliver(host, generation, host._announce, message)

    host._task_manager.submit("cast-followed-collection", _work, on_success=_ok, on_failure=_failed)


def _reload(host: Any) -> None:
    if not life.alive(host):
        return
    if hasattr(host, "_shows_tree"):
        try:
            from quill.ui.podcasts.collection_tree import reload_registry
        except ImportError:
            pass
        else:
            reload_registry(host)
            return
    reload_tree = getattr(host, "_reload_library_tree", None)
    if callable(reload_tree):
        reload_tree()


def follow(host: Any) -> None:
    url = _entry(host, "Follow Podcast Collection", "Public OPML collection address:")
    if not url:
        return
    if not collections.portable_address(url):
        host._announce("Enter a portable public OPML address.")
        return
    provisional = collections.Collection(collections.source_label(url), url)

    def _arrived(snapshot: collections.Snapshot) -> None:
        if not life.alive(host):
            return
        row = collections.Collection(
            snapshot.title or snapshot.publisher or provisional.name,
            url,
            publisher=snapshot.publisher,
            title=snapshot.title,
        )
        try:
            changed = collections.change(app_data_dir(), row, lock_timeout_s=_UI_LOCK_TIMEOUT_S)
        except TimeoutError:
            host._announce("Collections are busy. Nothing was changed. Try following again.")
            return
        except (OSError, collections.CollectionError):
            host._announce("Could not save the collection. Nothing was changed.")
            return
        _reload(host)
        host._announce(
            f"{'Following' if changed else 'Already following'} {row.display_label}. "
            f"{snapshot.status}"
        )

    _load(host, provisional, _arrived)


def rename_collection(host: Any, row: collections.Collection) -> None:
    alias = _entry(
        host, "Collection Name", "Your name for this collection, or blank for the publisher name:"
    )
    if alias is None or not life.alive(host):
        return
    try:
        changed = collections.rename(app_data_dir(), row, alias, lock_timeout_s=_UI_LOCK_TIMEOUT_S)
    except TimeoutError:
        host._announce("Collections are busy. Nothing was changed. Try renaming again.")
        return
    except (OSError, collections.CollectionError):
        changed = False
    if changed:
        _reload(host)
        host._announce("Collection name updated.")
    else:
        host._announce("Could not rename the collection. It may have changed.")


def remove_collection(host: Any, row: collections.Collection) -> None:
    wx = host._wx
    if wx.MessageBox(  # MSGBOX-OK: explicit collection removal confirmation
        f"Stop following {row.display_label}? Saved podcasts remain in your library.",
        "Stop Following Collection",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        host.frame,
    ) != wx.YES or not life.alive(host):
        return
    try:
        if row in collections.load(app_data_dir()) and collections.change(
            app_data_dir(), row, remove=True, lock_timeout_s=_UI_LOCK_TIMEOUT_S
        ):
            _reload(host)
            host._announce(
                "Stopped following the collection. The podcasts you follow stay unchanged."
            )
    except TimeoutError:
        host._announce("Collections are busy. Nothing was changed. Try removing again.")
    except (OSError, collections.CollectionError):
        host._announce("Could not remove the collection.")


def open_collection(host: Any, row: collections.Collection) -> None:
    _load(host, row, lambda snapshot: _show_current(host, row, snapshot))


def open_collections(host: Any) -> None:
    try:
        rows = collections.load(app_data_dir())
    except (OSError, collections.CollectionError):
        host._announce("Could not read your collections.")
        return
    if not rows:
        host._announce("No collections followed. Use Follow Podcast Collection to add one.")
        return
    index = _choose(
        host, "Collections", "Choose a collection.", [row.display_label for row in rows]
    )
    if index is None:
        return
    row = rows[index]
    action = _choose(
        host,
        "Collection Action",
        row.display_label,
        ["Open and refresh", "Rename", "Stop following"],
    )
    if action == 0:
        open_collection(host, row)
    elif action == 1:
        rename_collection(host, row)
    elif action == 2:
        remove_collection(host, row)


def _show_current(host: Any, row: collections.Collection, snapshot: collections.Snapshot) -> None:
    # A refresh that finished after removal must not open an obsolete collection.
    if not life.alive(host):
        return
    try:
        current_row = next(
            (entry for entry in collections.load(app_data_dir()) if entry.url == row.url), None
        )
        if current_row is None:
            return
        row = current_row
    except (OSError, collections.CollectionError):
        return
    host._announce(snapshot.status)
    labels = [
        f"{' / '.join(feed.folder)}: {feed.title}" if feed.folder else feed.title
        for feed in snapshot.feeds
    ]
    generation = getattr(host, "_media_collection_generation", 0)
    index = _choose(host, "Collection Podcasts", f"{row.display_label}. {snapshot.status}", labels)
    if index is None:
        return
    selected = snapshot.feeds[index]
    action = _choose(
        host,
        "Collection Podcast Action",
        selected.title,
        ["Preview podcast", "Export OPML snapshot", "Copy podcast feed address"],
    )
    if not life.current(host, generation):
        return
    try:
        if not any(entry.url == row.url for entry in collections.load(app_data_dir())):
            return
    except (OSError, collections.CollectionError):
        return
    if action == 0:
        _preview(host, selected, collection_url=row.url)
    elif action == 1:
        _export(host, row, snapshot)
    elif action == 2:
        if host._copy_to_clipboard(selected.url):
            host._announce("Copied the public podcast feed address.")


def _preview(host: Any, row: collections.Feed, *, collection_url: str) -> None:
    from quill.core.podcasts.public_collection_feed import read_public_collection_feed
    from quill.core.public_collection import portable_address
    from quill.ui.podcasts.feed_preview_dialog import FeedPreviewDialog

    if host._safe_mode or not life.alive(host):
        host._announce("Podcast preview is off in Safe Mode.")
        return
    address = portable_address(row.url)
    if not address or not portable_address(collection_url):
        host._announce("That is not a portable public podcast address.")
        return
    expected = membership.snapshot(host) if membership.enabled() else None
    ordinary = membership.ordinary_urls(host) if expected is not None else None
    can_follow = expected is not None and ordinary is not None and address not in ordinary
    can_follow = can_follow and not any(show.feed_url == address for show in expected.shows)
    generation = life.begin(host)

    def _work(cancellation_token: Any = None, **_kwargs: object) -> Any:
        if cancellation_token is not None and cancellation_token.is_cancelled():
            return None, cancellation_token
        return read_public_collection_feed(address, safe_mode=host._safe_mode), cancellation_token

    def _show(result: Any) -> None:
        info, token = result
        if (
            not life.current(host, generation)
            or info is None
            or (token is not None and token.is_cancelled())
        ):
            return
        preview = FeedPreviewDialog(
            host.frame,
            feed=info,
            announce_cb=host._announce,
            allow_follow=can_follow and membership.enabled(),
            collection_follow=can_follow and membership.enabled(),
        )
        if not preview.show() or not can_follow or not membership.enabled():
            return
        if not life.current(host, generation) or not _source_contains(collection_url, address):
            return
        from quill.core.podcasts import public_collection_library as store

        try:
            show = store.prepare(address, row.title, info, collection_url=collection_url)
        except Exception:  # noqa: BLE001 - no unchecked data may enter the sidecar
            host._announce("This feed could not be followed safely.")
            return
        result = membership.commit_follow(host, expected, (show,))
        if result is not None:
            host._announce(
                f"Now following {show.title} in My Collection Podcasts."
                if result[0]
                else (
                    "You already follow that podcast or it is no longer in the source. "
                    "Nothing changed."
                )
            )

    host._announce("Loading the public feed preview.")
    host._task_manager.submit(
        "cast-collection-preview",
        _work,
        on_success=lambda _op, result: life.deliver(host, generation, _show, result),
        on_failure=lambda _op, _error: life.deliver(
            host, generation, host._announce, "Could not preview the public feed."
        ),
    )


def _source_follows(url: str) -> bool:
    try:
        return any(row.url == url for row in collections.load(app_data_dir()))
    except (OSError, collections.CollectionError):
        return False


def _source_contains(collection_url: str, feed_url: str) -> bool:
    if not _source_follows(collection_url):
        return False
    snapshot = collections.cached_snapshot(app_data_dir(), collection_url)
    return bool(snapshot and any(row.url == feed_url for row in snapshot.feeds))


def follow_all(host: Any, choices: list[tuple[str, collections.Feed]]) -> None:
    """Review at most 20 new public feeds; never silently subscribe to a collection."""
    if not membership.enabled():
        host._announce("Following public collection feeds is not enabled yet.")
        return
    if not life.alive(host) or host._safe_mode or getattr(host, "_podcast_library_loading", False):
        host._announce("Following collection podcasts is unavailable right now.")
        return
    from quill.core.podcasts.public_collection_feed import read_public_collection_feed
    from quill.core.public_collection import portable_address

    expected = membership.snapshot(host)
    existing = membership.ordinary_urls(host)
    if expected is None or existing is None:
        host._announce(
            "Could not check your collection podcasts and personal library. Nothing was followed."
        )
        return
    existing.update(show.feed_url for show in expected.shows)
    from quill.core.podcasts import public_collection_library as store

    unique: dict[str, tuple[str, collections.Feed]] = {}
    for source, row in choices:
        if portable_address(row.url) and portable_address(source) and row.url not in existing:
            unique.setdefault(row.url, (source, row))
    pending = list(unique.values())
    if not pending:
        host._announce("No new eligible public podcasts to follow.")
        return
    generation = life.begin(host)
    wx = host._wx
    labels = [row.title for _source, row in pending]
    with wx.MultiChoiceDialog(
        host.frame,
        f"{len(pending)} new eligible podcasts. Select at most {FOLLOW_BATCH_LIMIT}. "
        "Already followed podcasts keep their names and settings.",
        "Review Podcasts to Follow",
        labels,
    ) as dialog:
        dialog.SetSelections(list(range(min(len(pending), FOLLOW_BATCH_LIMIT))))
        if life.modal(host, dialog, "Review Podcasts to Follow") != wx.ID_OK:
            return
        selected = [pending[index] for index in dialog.GetSelections() if 0 <= index < len(pending)]
    if not life.current(host, generation) or not selected:
        return
    if len(selected) > FOLLOW_BATCH_LIMIT:
        host._announce(f"Choose at most {FOLLOW_BATCH_LIMIT} podcasts in one reviewed batch.")
        return
    if wx.MessageBox(  # MSGBOX-OK: explicit batch subscription confirmation
        f"Follow these {len(selected)} public podcasts? The other {len(pending) - len(selected)} "
        "new eligible podcasts are not included. Media is not downloaded automatically.",
        "Confirm Podcasts to Follow",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        host.frame,
    ) != wx.YES or not life.current(host, generation):
        return

    def _work(cancellation_token: Any = None, progress_callback: Any = None, **_kwargs: Any):
        if not membership.enabled():
            return [], 0, True, cancellation_token
        prepared = []
        failures = 0
        for index, (source, row) in enumerate(selected, 1):
            if not membership.enabled() or (
                cancellation_token is not None and cancellation_token.is_cancelled()
            ):
                return [], 0, True, cancellation_token
            if progress_callback is not None:
                progress_callback(f"Checking public podcast {index} of {len(selected)}.")
            try:
                if not _source_contains(source, row.url):
                    failures += 1
                    continue
                info = read_public_collection_feed(row.url, safe_mode=host._safe_mode)
                prepared.append(store.prepare(row.url, row.title, info, collection_url=source))
            except (OSError, ValueError, collections.CollectionError):
                failures += 1
            except Exception:  # noqa: BLE001 - provider errors fail one selected feed, never the whole batch
                failures += 1
        return prepared, failures, False, cancellation_token

    def _done(result: Any) -> None:
        prepared, failed, cancelled, token = result
        if cancelled or not membership.enabled() or (token is not None and token.is_cancelled()):
            host._announce("Cancelled. No podcasts were followed.")
            return
        if getattr(host, "_podcast_library_loading", False):
            host._announce("The library is loading. No podcasts were followed.")
            return
        result = membership.commit_follow(host, expected, tuple(prepared))
        if result is None:
            return
        added, skipped = result
        host._announce(
            f"Followed {added}; {failed} failed, {skipped} no longer eligible. "
            f"{len(pending) - len(selected)} new eligible podcasts were not selected."
        )

    host._task_manager.submit(
        "cast-collection-follow-batch",
        _work,
        on_success=lambda _op, result: life.deliver(host, generation, _done, result),
        on_failure=lambda _op, _error: life.deliver(
            host,
            generation,
            host._announce,
            "Could not finish the batch. No podcasts were followed.",
        ),
    )


def _export(host: Any, row: collections.Collection, snapshot: collections.Snapshot) -> None:
    from quill.core.storage import write_text_atomic

    wx = host._wx
    with wx.FileDialog(
        host.frame,
        "Export Collection Snapshot",
        defaultFile="collection.opml",
        wildcard="OPML (*.opml)|*.opml",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    ) as dialog:
        if life.modal(host, dialog, "Export Collection Snapshot") != wx.ID_OK:
            return
        if not life.alive(host) or not any(
            entry.url == row.url for entry in collections.load(app_data_dir())
        ):
            return
        path = Path(dialog.GetPath())
    try:
        write_text_atomic(path, collections.export_snapshot(snapshot, row.display_label))
    except OSError:
        host._announce("Could not export the collection.")
        return
    host._announce(
        f"Exported {len(snapshot.feeds)} public feeds. Their availability was not checked."
    )
