"""The browse tree's right-click menu, built away from the window.

Extracted from ``browse_tree_dialog`` when **Download...** arrived and that
module hit its GATE-11 ceiling -- and it belongs out here anyway: what a row
offers is a question about the *row*, not about the tree widget.

**What each row offers is now decided in core** by
:mod:`quill.core.radio.row_actions`, which is wx-free and unit-tested without
a window; this module only maps action ids to handlers and builds the popup.
That split is what let the menu stop treating a podcast show, an audiobook,
a followed channel and a Yorkshire oldies station as the same object -- and a
podcast found while browsing can finally be *subscribed to*, which is the one
thing the old menu could not do at all.

The menu is assembled per row rather than shown-and-greyed, with one exception
that matters: a row that cannot be downloaded simply has no *Download...* item,
but asking for one another way still says why. A missing item and a refusal are
different messages and both are needed -- an item that is always present and
usually disabled teaches people to stop reading the menu.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.radio import row_actions
from quill.core.radio.browse_nodes import split_id
from quill.core.radio.spotify_search import open_link_label
from quill.ui.radio import browse_download_actions as downloads
from quill.ui.radio import browse_places as places
from quill.ui.radio import browse_transcript, source_options_menu
from quill.ui.radio import browse_youtube_menu as yt_menu
from quill.ui.radio.browse_row_state import folder_state as _folder_state
from quill.ui.radio.browse_row_state import has_reminder as _has_reminder

if TYPE_CHECKING:
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscription_curation import ShowCuration


def _handlers(dialog: Any, node: Any, data: dict, kind: str, args: list[str]) -> dict:
    """Action id -> what to run. Only ids that appear get used."""
    station = data.get("station")
    host = getattr(dialog, "_download_host", dialog)
    from quill.ui.radio import download_command, station_website_button

    handlers: dict[str, Callable[[], None]] = {
        row_actions.PLAY: dialog._play_selected,
        row_actions.STOP: dialog._play_selected,
        row_actions.FAVORITE_ADD: dialog._toggle_favorite,
        row_actions.FAVORITE_REMOVE: dialog._toggle_favorite,
        row_actions.FAVORITE_FOLDER: lambda: dialog._favorite_folder(node),
        row_actions.OPEN_FOLDER: lambda: dialog._tree.Expand(node),
        row_actions.CLOSE_FOLDER: lambda: dialog._tree.Collapse(node),
        row_actions.REFRESH: dialog._refresh_selected,
    }
    if station is not None:
        handlers[row_actions.PAUSE] = dialog._controller.toggle_play_pause
        # Stop is its own item on a downloaded row, so it must stop rather
        # than toggle: _play_selected would start playback on a stopped row
        # that is offering Stop only because the file is local.
        handlers[row_actions.STOP] = lambda: downloads.stop_playback(dialog, station)
        handlers[row_actions.REMOVE_DOWNLOAD] = lambda: downloads.remove_download(
            dialog, node, station
        )
        handlers[row_actions.COPY_LINK] = lambda: dialog._copy_text(station.stream_url)
        handlers[row_actions.DETAILS] = lambda: _speak_details(dialog, station)
        handlers[row_actions.OPEN_SITE] = lambda: dialog._open_url(
            station_website_button.website_for(host, station)
        )
        handlers[row_actions.EDIT_WEBSITE] = lambda: station_website_button.edit_website(
            host, station, parent=getattr(dialog, "_win", None) or dialog
        )
        handlers[row_actions.DOWNLOAD] = lambda: download_command.download_station(
            # The show's name rides along so a podcast episode files under
            # Podcasts\<Show>\ like Download All's do -- without it the
            # single download landed bare in the root (group="" skips the
            # per-show folder in download_prefs.plan_destination).
            host,
            station,
            group=downloads.show_group(dialog, node, station),
        )
        if dialog._on_report_bad_station is not None:
            handlers[row_actions.REPORT_BAD] = lambda: dialog._on_report_bad_station(station)
    # The playback verbs on the row that IS playing. Routed through the same
    # dispatcher the keys and the player buttons use, so a menu item and its
    # keystroke can never do different things -- and a verb the thing playing
    # cannot do says why instead of doing nothing.
    from quill.ui.radio import transport_keys

    for action_id in (
        row_actions.PLAYING_PREVIOUS_CHAPTER,
        row_actions.PLAYING_NEXT_CHAPTER,
        row_actions.PLAYING_CHAPTER_LIST,
        row_actions.PLAYING_WHERE,
        row_actions.PLAYING_SPEED_UP,
        row_actions.PLAYING_SPEED_DOWN,
        row_actions.PLAYING_SPEED_RESET,
    ):
        handlers[action_id] = lambda aid=action_id: transport_keys.perform(dialog, aid)
    handlers[row_actions.TOGGLE_CAPTIONS] = lambda: places.toggle_captions(host)
    handlers[row_actions.FAVORITE_PLACE_ADD] = lambda: places.save_place(dialog, node, kind, args)
    handlers[row_actions.FAVORITE_PLACE_REMOVE] = lambda: places.forget_place(dialog, node)
    handlers[row_actions.DOWNLOAD_ALL] = lambda: downloads.download_all(dialog, node, host)
    handlers[row_actions.SOURCE_OPTIONS] = lambda: source_options_menu.show(dialog, kind)
    handlers[row_actions.CLOSE_SEARCH_RESULTS] = lambda: _close_search_results(dialog)
    handlers[row_actions.HIDE_SOURCE] = lambda: _hide_source(dialog, kind)
    handlers[row_actions.RESET_SOURCES] = lambda: _reset_sources(dialog)
    handlers[row_actions.SUBSCRIBE_PODCAST] = lambda: _subscribe(dialog, node, kind, args)
    handlers[row_actions.UNSUBSCRIBE_PODCAST] = lambda: unsubscribe(dialog, node, kind, args)
    handlers[row_actions.COPY_FEED] = lambda: _copy_feed(dialog, kind, args)
    handlers[row_actions.UNFOLLOW_CHANNEL] = lambda: yt_menu.unfollow_channel(dialog, node, args)
    handlers[row_actions.REMOVE_SAVED] = lambda: yt_menu.remove_saved(dialog, node, args)
    handlers[row_actions.VIEW_TRANSCRIPT] = lambda: browse_transcript.view(
        dialog, kind, args, station
    )
    from quill.ui.radio import browse_show_notes

    handlers[row_actions.VIEW_SHOW_NOTES] = lambda: browse_show_notes.view(dialog, station)
    handlers.update(yt_menu.add_handlers(dialog))
    handlers.update(yt_menu.channel_handlers(dialog, node, args, station))
    # The subscription-library verbs (folders, OPML, Mark All as Played) live
    # in browse_podcast_actions -- one concern, one module (GATE-11).
    from quill.ui.radio import browse_podcast_actions as podcast_acts

    handlers[row_actions.NEW_PODCAST_FOLDER] = lambda: podcast_acts.new_podcast_folder(
        dialog, kind, args
    )
    handlers[row_actions.RENAME_PODCAST_FOLDER] = lambda: podcast_acts.rename_podcast_folder(
        dialog, args
    )
    handlers[row_actions.DELETE_PODCAST_FOLDER] = lambda: podcast_acts.delete_podcast_folder(
        dialog, args
    )
    handlers[row_actions.MOVE_SHOW_TO_FOLDER] = lambda: podcast_acts.move_show_to_folder(
        dialog, args
    )
    handlers[row_actions.MARK_ALL_PLAYED] = lambda: podcast_acts.mark_all_played(dialog, args)
    handlers[row_actions.TOGGLE_ALERT] = lambda: podcast_acts.toggle_alert(dialog, args)
    handlers[row_actions.IMPORT_OPML] = lambda: podcast_acts.import_opml(dialog)
    handlers[row_actions.EXPORT_OPML] = lambda: podcast_acts.export_opml(dialog)
    handlers[row_actions.REFRESH_ALL_PODCASTS] = lambda: podcast_acts.refresh_all_feeds(dialog)
    from quill.ui.radio import item_note_dialog, row_reminders_wiring

    handlers[row_actions.SET_REMINDER] = lambda: row_reminders_wiring.set_reminder(
        dialog, host, station
    )
    handlers[row_actions.REMOVE_REMINDER] = lambda: row_reminders_wiring.remove_reminder(
        dialog, station
    )
    # Why it takes the row rather than the station: see edit_row_note.
    handlers[row_actions.EDIT_NOTE] = lambda: item_note_dialog.edit_row_note(dialog, data, station)
    from quill.ui.radio import station_tags_dialog as tags_dialog

    handlers[row_actions.EDIT_TAGS] = lambda: tags_dialog.edit_row_tags(dialog, data, station)
    from quill.ui.radio import lineups_commands

    handlers[row_actions.LINEUP_ADD] = lambda: lineups_commands.add_station(host, station)
    handlers[row_actions.ADD_PODCAST_URL] = lambda: podcast_acts.add_podcast_by_url_prompt(dialog)
    handlers[row_actions.DOWNLOAD_ALL_EPISODES] = lambda: podcast_acts.download_all_episodes(
        dialog, args
    )
    handlers[row_actions.REMOVE_DOWNLOADS] = lambda: podcast_acts.remove_all_downloads(dialog, args)
    if station is not None:
        handlers[row_actions.MARK_EPISODE_PLAYED] = lambda: podcast_acts.mark_episode_played(
            dialog, station, played=True
        )
        handlers[row_actions.MARK_EPISODE_UNPLAYED] = lambda: podcast_acts.mark_episode_played(
            dialog, station, played=False
        )
        podcast_acts.register_cast_handoffs(handlers, dialog, station)
        handlers[row_actions.RENAME_FAVORITE] = lambda: _rename_favorite(dialog, station)
        if hasattr(host, "open_record_station_dialog"):
            handlers[row_actions.RECORD_STATION] = lambda: host.open_record_station_dialog(
                station=station
            )
            handlers[row_actions.SCHEDULE_RECORDING] = lambda: host._radio_open_schedule_recording(
                station=station
            )
    if hasattr(host, "open_internet_radio"):
        handlers[row_actions.SEARCH_SOURCE] = lambda: host.open_internet_radio(
            focus_search=True,
            source_facet=row_actions.SEARCHABLE_SOURCES.get(kind, ""),
        )
    return handlers


def _rename_favorite(dialog: Any, station: Any) -> None:
    """Rename Favorite... on a saved row: the manager's own prompt, in place."""
    from quill.ui.radio import favorite_actions

    key = str(getattr(station, "station_uuid", "") or "") or str(
        getattr(station, "stream_url", "") or ""
    )
    favorite = dialog._favorites.find(key)
    if favorite is None:
        dialog._announce("That station is not in your favorites.")
        return
    if favorite_actions.rename_favorite(
        dialog._win, dialog._favorites, favorite, announce=dialog._announce
    ):
        dialog._on_favorites_changed()


def _speak_details(dialog: Any, station: Any) -> None:
    """Say the row's source, stream, format and country out loud.

    The details panel shows the same text -- but it is hideable (View > Show
    Station Details), and when it is hidden there was no way to hear any of
    this. Speaking it is the version that works either way.
    """
    from quill.ui.radio.station_tags_dialog import details_for

    dialog._announce(details_for(dialog, station).replace(chr(10), ". "))


def target_node(dialog: Any, event: Any) -> Any:
    """The row the menu is *about*, however the listener asked for it.

    ``EVT_TREE_ITEM_MENU`` names its item by hit-testing the mouse. Press
    Shift+F10 or the Applications key and there is no mouse over a row, so wx
    hands back an invalid item -- and the menu that should have opened silently
    did not (reported 2026-08-16: "shift+f10 on a podcast did not show a
    context menu"). Keyboard context menus mean *the selected row*, which is
    the row the listener is on. Right-click still hit-tests, so both routes
    land on the row the user pointed at.
    """
    wx = dialog._wx
    tree = dialog._tree
    node = event.GetItem() if hasattr(event, "GetItem") else None
    if node is not None and node.IsOk():
        return node
    # EVT_CONTEXT_MENU carries a screen position -- or (-1, -1) from the
    # keyboard, which is the signal to use the selection rather than hit-test.
    position = event.GetPosition() if hasattr(event, "GetPosition") else None
    if position is not None and position != wx.DefaultPosition and position.x >= 0:
        hit, _flags = tree.HitTest(tree.ScreenToClient(position))
        if hit is not None and hit.IsOk():
            return hit
    selected = tree.GetSelection()
    return selected if selected is not None and selected.IsOk() else None


def show_for_event(dialog: Any, event: Any) -> None:
    # PopupMenu pumps events; without this a second context-menu event (the
    # keyboard fallback firing after the tree's own) would stack a second menu.
    if getattr(dialog, "_context_menu_open", False):
        return
    node = target_node(dialog, event)
    if node is None:
        return
    dialog._tree.SelectItem(node)
    data = dialog._node_data(node)
    if data is None:
        return
    node_id = str(data.get("node_id") or "")
    if data.get("is_action"):
        # An action row has no menu of its own -- it *is* one verb. The three
        # YouTube adds are the exception: they are a set, and somebody who
        # right-clicked "Add a Video..." looking for "Add a Playlist..." should
        # find it rather than nothing at all.
        if node_id in yt_menu.ADD_IDS:
            _popup(dialog, row_actions.youtube_add_actions(), yt_menu.add_handlers(dialog))
        return
    kind, args = split_id(node_id)
    # Local Media rows have verbs of their own (Play Next, Rename Playlist...).
    from quill.ui.radio import local_media_browse

    if local_media_browse.show_menu(dialog, node, data, kind, args):
        return
    station = data.get("station")
    from quill.ui.radio import browse_podcast_actions, download_command

    host = getattr(dialog, "_download_host", dialog)
    from quill.ui.radio import station_website_button

    website = station_website_button.website_for(host, station) if station is not None else ""
    entries = row_actions.actions_for(
        kind,
        station=station,
        playing=bool(station is not None and dialog._is_playing(station)),
        saved=bool(station is not None and dialog._favorites.contains(station)),
        can_download=bool(station is not None and download_command.can_download(station)),
        can_report=dialog._on_report_bad_station is not None,
        open_site_label=open_link_label(station) if station is not None else "Open &Website",
        has_homepage=bool(website),
        is_folder=dialog._is_folder_data(data),
        resolve_lazily=bool(data.get("resolve_lazily")),
        folder_state=_folder_state(dialog, node, kind, args)
        if dialog._is_folder_data(data)
        else None,
        # Record verbs need the frame (recorder, scheduler); an embedded test
        # dialog without one simply offers no record items.
        can_record=hasattr(host, "open_record_station_dialog"),
        episode_played=browse_podcast_actions.episode_played(station),
        # A saved copy changes the transport verbs and turns Download into
        # Remove Download (row_actions.transport_actions explains why).
        downloaded=downloads.is_downloaded(dialog, node, station),
        # The player's own facts, for the row that IS playing: chapters and
        # captions exist or they do not, and a menu must not offer either as a
        # possibility to be discovered by pressing it.
        has_chapters=places.playing_has(dialog, station, "chapters"),
        has_captions=places.playing_has(dialog, station, "captions"),
        # Whether this row already has one, so the menu offers Remove rather
        # than a second Set (7.1).
        has_reminder=_has_reminder(station),
    )
    # The listener's own order (Quick Actions). It can only reorder what this
    # row already offers, never add an action the row cannot perform.
    from quill.ui.radio.quick_actions_command import order_row_actions

    context = "node" if dialog._is_folder_data(data) else "station"
    entries = order_row_actions(host, entries, context)
    if not entries:
        return

    handlers = _handlers(dialog, node, data, kind, args)
    from quill.ui.radio import browse_station_arrange

    if browse_station_arrange.adapter(dialog) is not None:
        entries = [*entries, row_actions.RowAction("arrange_station_view", "Arrange Stations...")]
        handlers["arrange_station_view"] = lambda: browse_station_arrange.menu(dialog)
    _popup(dialog, entries, handlers)


def _popup(dialog: Any, entries: list, handlers: dict) -> None:
    """Build and show the popup for *entries*, binding only what has a handler."""
    wx = dialog._wx
    if not entries:
        return
    menu = wx.Menu()
    id_refs = []
    for action in entries:
        handler = handlers.get(action.id)
        if handler is None:
            continue
        item_id = wx.NewIdRef()
        id_refs.append(item_id)
        item = menu.Append(item_id, row_actions.menu_label(action))
        if not action.enabled:
            item.Enable(False)
            # Why it is dimmed, on the item itself (11.2): the status bar
            # shows this and the readers that voice menu help speak it, so a
            # greyed row is no longer a dead end you cannot see around.
            try:
                item.SetHelp(action.unavailable_sentence())
            except Exception:  # noqa: BLE001 - help text is best-effort
                pass
        menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
    # A SEPARATE attribute: assigning dialog._menu_id_refs here would drop the
    # menu-bar Close id ref pinned in it, re-exposing the id-reuse bug where
    # a random menu item closes the window.
    dialog._context_menu_id_refs = id_refs  # pinned while the popup can fire
    dialog._context_menu_open = True
    try:
        dialog._tree.PopupMenu(menu)
    finally:
        dialog._context_menu_open = False
        menu.Destroy()


# --- the actions that needed somewhere to live --------------------------------


@dataclass
class _Removal:
    show: PodcastShow
    position: int
    curation: ShowCuration

    def restore(self, data_dir: Path) -> None:
        from quill.core.podcasts import subscription_curation, subscriptions
        from quill.core.podcasts.opml_import import normalize_feed_url

        library = subscriptions.load_library(data_dir, strict=True)
        show = self.show
        key = normalize_feed_url(show.feed_url)
        if any(
            s.id == show.id or (s.feed_url and normalize_feed_url(s.feed_url) == key)
            for s in library.shows
        ):
            # The shared Undo runner speaks this instead of a false success.
            raise ValueError("This show is already in your library. Its current copy was kept")
        if show.folder_id and library.find_folder(show.folder_id) is None:
            show.folder_id = None
        library.shows.insert(min(self.position, len(library.shows)), show)
        subscription_curation.restore(library, show.id, self.curation)
        subscriptions.save_library(data_dir, library)


def _resolve_feed(
    kind: str, key: str, cached: str, safe_mode: bool, follow: bool
) -> tuple[str, str, str]:
    """Worker only. Directory failures must not poison the window's cache."""
    from quill.core.podcasts import apple_podcasts as apple

    if kind == "appleshow":
        if follow:
            try:
                info = apple.resolve_show_details(key, safe_mode=safe_mode)
            except Exception:  # noqa: BLE001 - a feed-only lookup may still work
                info = apple.ShowDetails()
            if info.feed_url:
                return info.feed_url, info.artwork_url, info.homepage
        try:
            return cached or apple.resolve_feed_url(key, safe_mode=safe_mode), "", ""
        except Exception:  # noqa: BLE001 - do not expose lookup details in a task failure
            return "", "", ""
    if follow and kind == "pishow":
        from quill.core.podcasts import podcast_index_catalog as catalog

        try:
            facts = catalog.show_facts(key, safe_mode=safe_mode)
        except Exception:  # noqa: BLE001 - artwork is optional, the row already has its feed
            facts = None
        if facts is not None:
            return key, facts.artwork_url, facts.homepage
    return key, "", ""


def _feed_action(dialog: Any, kind: str, args: list[str], action: str, title: str = "") -> None:
    from quill.core.paths import app_data_dir
    from quill.core.podcasts import subscription_curation, subscriptions
    from quill.core.radio.podcast_follow import UnfollowResult, follow_feed
    from quill.ui import undo_last_ui
    from quill.ui.radio import browse_reveal
    from quill.ui.surface_lifetime import lifetime_for

    key = args[0] if args else ""
    if not key or kind not in row_actions.PODCAST_SHOW_KINDS:
        dialog._announce("That show's feed address could not be found.")
        return
    follow = action == row_actions.SUBSCRIBE_PODCAST
    copying = action == row_actions.COPY_FEED
    pending = vars(dialog).setdefault("_pending_feed_actions", set())
    identity = kind, key
    if identity in pending:
        dialog._announce("Still checking this podcast.")
        return
    cached = (getattr(dialog, "_apple_feed_cache", None) or {}).get(key, "")
    if copying and (kind != "appleshow" or cached):
        dialog._copy_text(cached if kind == "appleshow" else key)
        return
    safe_mode = dialog._safe_mode
    data_dir = app_data_dir()
    token = lifetime_for(dialog._surface)
    selection = dialog._tree.GetSelection()
    pending.add(identity)
    if follow:
        dialog._announce("Subscribing...")

    def _work(**kwargs: Any) -> tuple[str, str, _Removal | None]:
        if not token.is_alive:
            return "", "", None
        # Capture the exact revision to remove from before a slow lookup. A
        # concurrent resubscription must win, never retry a destructive edit.
        library = None if follow or copying else subscriptions.load_library(data_dir, strict=True)
        feed, artwork, homepage = _resolve_feed(kind, key, cached, safe_mode, follow)
        if not feed or not token.is_alive:
            return "", "That show's feed address could not be found.", None
        cancellation = kwargs.get("cancellation_token")
        if cancellation is not None:
            cancellation.raise_if_cancelled()
        if copying:
            return feed, "", None
        if follow:
            result = follow_feed(
                data_dir, feed_url=feed, title=title, homepage=homepage, artwork_url=artwork
            )
            return feed, result.spoken, None
        assert library is not None
        show = library.find_show_by_feed_url(feed)
        if show is None:
            return feed, UnfollowResult(False, "").spoken, None
        if not show.id or sum(s.id == show.id for s in library.shows) != 1:
            raise ValueError("Ambiguous podcast identity")
        removed = _Removal(
            show, library.shows.index(show), subscription_curation.capture(library, show.id)
        )
        library.remove_show(show.id)
        subscriptions.save_library(data_dir, library)
        return feed, UnfollowResult(True, show.title or feed).spoken, removed

    def _ok(_op: str, outcome: tuple[str, str, _Removal | None]) -> None:
        pending.discard(identity)
        if not token.is_alive or not dialog._tree:
            return
        feed, spoken, removed = outcome
        if feed and kind == "appleshow":
            if getattr(dialog, "_apple_feed_cache", None) is None:
                dialog._apple_feed_cache = {}
            dialog._apple_feed_cache[key] = feed
        if feed and copying:
            dialog._copy_text(feed)
            return
        # Reloading deletes the old branch. Do not dislodge a new selection.
        stayed = dialog._tree.GetSelection() == selection
        if removed is not None:

            def _undo() -> None:
                removed.restore(data_dir)
                if token.is_alive and dialog._tree:
                    browse_reveal.refetch_subscriptions(dialog)

            if undo_last_ui.remember(
                "Unsubscribe",
                removed.show.title or feed,
                f"{len(removed.show.episodes)} episode(s)",
                _undo,
            ):
                spoken = undo_last_ui.offer(spoken)
        if removed is not None or (feed and follow):
            if not stayed or not browse_reveal.refetch_subscriptions(dialog):
                spoken += " Refresh Podcasts to update the list."
        dialog._announce(spoken)

    def _failed(_op: str, _error: object) -> None:
        pending.discard(identity)
        if token.is_alive and dialog._tree:
            dialog._announce(
                "That show's feed address could not be found."
                if copying
                else "Could not update the podcast library. Refresh and try again."
            )

    try:
        dialog._task_manager.submit("radio-browse-feed", _work, on_success=_ok, on_failure=_failed)
    except RuntimeError as error:
        _failed("", error)


def _subscribe(dialog: Any, node: Any, kind: str, args: list[str]) -> None:
    title = dialog._tree.GetItemText(node).split("  (")[0]
    _feed_action(dialog, kind, args, row_actions.SUBSCRIBE_PODCAST, title)


def unsubscribe(dialog: Any, node: Any, kind: str, args: list[str]) -> None:
    _feed_action(dialog, kind, args, row_actions.UNSUBSCRIBE_PODCAST)


def _copy_feed(dialog: Any, kind: str, args: list[str]) -> None:
    _feed_action(dialog, kind, args, row_actions.COPY_FEED)


def _close_search_results(dialog: Any) -> None:
    """Take the Search Results branch out of the tree.

    Nothing is lost and nothing is asked: the branch is the answer to a search,
    the search itself is remembered in Find, and Escape in the Find box already
    does exactly this. The same call backs the Delete key (see
    ``browse_delete``), so the key and the menu item can never disagree.
    """
    from quill.ui.radio import browse_search_all

    if browse_search_all.clear_results(dialog):
        dialog._announce("Search results closed.")
    else:
        dialog._announce("There are no search results to close.")


def _hide_source(dialog: Any, kind: str) -> None:
    """Hide This Source: drop the branch from the tree, in place.

    Same setting Choose Browse Sources edits (persisted through the dialog's
    ``on_visible_sources_changed``), so the two surfaces can never disagree.
    """
    from quill.core.radio import browse_visibility

    if not browse_visibility.is_enabled(dialog._visible_sources, kind):
        return
    updated = browse_visibility.toggle(dialog._visible_sources, kind)
    _apply_visible_sources(
        dialog,
        updated,
        f"{browse_visibility.label(kind)} hidden. Reset Sources to Default on any "
        "source's menu, or Choose Browse Sources, brings it back.",
    )


def _reset_sources(dialog: Any) -> None:
    """Reset Sources to Default: the standard branch set, hidden ones back."""
    from quill.core.radio import browse_visibility

    _apply_visible_sources(
        dialog,
        browse_visibility.default_enabled(),
        "Browse sources reset to the standard set.",
    )


def _apply_visible_sources(dialog: Any, updated: tuple, spoken: str) -> None:
    dialog._visible_sources = updated
    callback = getattr(dialog, "_on_visible_sources_changed", None)
    if callback is not None:
        callback(updated)
    dialog._rebuild_sources()
    dialog._announce(spoken)
