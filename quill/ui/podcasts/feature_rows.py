"""Which menu rows a switched-off feature takes with it, in every Cast menu.

Customize Features used to shorten the menu bar and leave the context menus
alone, so somebody who had switched off Playlists still heard Add to Playlist
on every episode. This is the one place that says which row belongs to which
area, and every Cast menu asks it:

* a row whose area is **off** is absent;
* a row whose area is on but which cannot run right now stays, dimmed, with its
  reason -- as it always did;
* the listener's saved Quick Actions order is never touched, only walked, so a
  row comes back exactly where it was.

A switch never strands what somebody already has: a downloaded episode can
still be shown and removed with Downloads off, a podcast with a filter in force
still offers Episode Filters, and one signed in still offers Feed Credentials.

Two layers are asked. :func:`area_on` is the Customize Features switch *and*
the interface profile's presentation choice, which is what a menu shows.
:func:`feature_on` is the switch alone, for what a key does: an interface
profile changes presentation, never what works. QUILL's Podcast Manager has no
switches, so on it everything is on.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = [
    "EPISODE_ACTION_AREAS",
    "SHOW_ACTION_AREAS",
    "area_on",
    "command_on",
    "episode_actions_on",
    "feature_on",
    "show_actions_on",
    "tidy_bar",
    "tidy_separators",
    "tree_rows_on",
]

#: Quick Actions id -> area, for an episode. An id not here is always offered.
EPISODE_ACTION_AREAS: dict[str, str] = {
    "play_next": "queue",
    "add_to_queue": "queue",
    "download": "downloads",
    "show_notes": "notes",
    "episode_notes": "notes",
    "chapters": "transcripts",
    "analyze_chapters": "transcripts",
    "add_to_playlist": "playlists",
    "add_to_lineup": "lineups",
    "copy_link": "share",
    "share_moment": "share",
    "save_audio_as": "share",
    "show_in_explorer": "downloads",
    "copy_path": "downloads",
    "remove_download": "downloads",
    "filter_like_this": "filters",
    "toggle_filter_exempt": "filters",
    "file_to_inbox": "inbox",
}

#: The same, for a podcast.
SHOW_ACTION_AREAS: dict[str, str] = {
    "add_to_lineup": "lineups",
    "toggle_auto_queue": "queue",
    "toggle_inbox": "inbox",
    "download_all": "downloads",
    "episode_filters": "filters",
    "keep_episodes": "retention",
    "queue_expiry": "queue",
    "playback_speed": "speed",
    "copy_show_link": "share",
    "move_to_folder": "folders",
    "feed_credentials": "credentials",
}


#: The library tree's own rows, by the name of the handler each runs.
_TREE_HANDLER_AREAS: dict[str, str] = {
    "_on_library_move_to_folder": "folders",
    "_on_library_copy_to_folder": "folders",
    "_on_library_new_folder": "folders",
    "_on_library_download_all_episodes": "downloads",
    "_on_library_remove_all_downloads": "downloads",
    "_on_library_download_episode": "downloads",
    "_on_library_feed_credentials": "credentials",
    "_on_library_find_new_address": "feed_check",
    "_podcast_open_add_dialog": "directory",
}


def _ask(host: Any, area: str, names: tuple[str, ...]) -> bool:
    if not area:
        return True
    owner = getattr(host, "_transport_host", None) or host
    for name in names:
        asked = getattr(owner, name, None)
        if not callable(asked):
            continue
        try:
            return bool(asked(area))
        except Exception:  # noqa: BLE001 - a menu is never lost to a settings read
            continue
    return True


def area_on(host: Any, area: str) -> bool:
    """Whether menus show *area*'s rows; "" is always on."""
    return _ask(host, area, ("_cast_area_visible", "_cast_area_enabled"))


def feature_on(host: Any, area: str) -> bool:
    """Whether *area* is on in Customize Features, whatever a profile shows."""
    return _ask(host, area, ("_cast_area_enabled",))


def command_on(host: Any, command_id: str) -> bool:
    """Whether the feature that owns *command_id* is on in Customize Features."""
    from quill.core.podcasts.cast_features import area_for_command

    return feature_on(host, area_for_command(command_id) or "")


def _on(
    host: Any, actions: dict[str, Any], areas: dict[str, str], keep: tuple[str, ...]
) -> dict[str, Any]:
    return {
        action_id: action
        for action_id, action in actions.items()
        if action_id in keep or area_on(host, areas.get(action_id, ""))
    }


def episode_actions_on(
    host: Any, actions: dict[str, Any], *, downloaded: bool = False
) -> dict[str, Any]:
    """*actions* without the switched-off ones; a file already here keeps its way
    to be found and to be removed."""
    keep = ("show_in_explorer", "remove_download") if downloaded else ()
    return _on(host, actions, EPISODE_ACTION_AREAS, keep)


def show_actions_on(
    host: Any, actions: dict[str, Any], *, filtered: bool = False, signed_in: bool = False
) -> dict[str, Any]:
    """*actions* without the switched-off ones; a filter still in force and a
    saved sign-in keep the row that changes them."""
    keep = (("episode_filters",) if filtered else ()) + (("feed_credentials",) if signed_in else ())
    return _on(host, actions, SHOW_ACTION_AREAS, keep)


def tree_rows_on(
    host: Any, show: Any, rows: list[tuple[str, Callable[[], object]]]
) -> list[tuple[str, Callable[[], object]]]:
    """A tree row's own (label, handler) rows without the switched-off ones.

    *show* is the podcast the menu is for, if it is one: its downloaded files and
    its saved sign-in keep the rows that remove them.
    """
    keep: set[str] = set()
    if any(episode.downloaded_path for episode in getattr(show, "episodes", ())):
        keep.add("_on_library_remove_all_downloads")
    if getattr(show, "feed_username", ""):
        keep.add("_on_library_feed_credentials")
    kept = []
    for label, run in rows:
        name = str(getattr(run, "__name__", ""))
        if name in keep or area_on(host, _TREE_HANDLER_AREAS.get(name, "")):
            kept.append((label, run))
    return kept


def tidy_separators(menu: Any) -> None:
    """Take out a leading, trailing or doubled separator, in submenus too."""
    rows = getattr(menu, "GetMenuItems", None)
    if not callable(rows):  # a stand-in menu with nothing to tidy
        return
    previous: Any = None  # the separator just passed, if the last row was one
    started = False
    for item in list(rows()):
        separator = getattr(item, "IsSeparator", None)
        if not callable(separator):
            return
        if separator():
            if not started or previous is not None:
                menu.Delete(item)
            else:
                previous = item
            continue
        started, previous = True, None
        submenu = item.GetSubMenu()
        if submenu is not None:
            tidy_separators(submenu)
    if previous is not None:
        menu.Delete(previous)


def tidy_bar(menu_bar: Any) -> None:
    """:func:`tidy_separators` for every menu on *menu_bar*."""
    get_menu = getattr(menu_bar, "GetMenu", None)
    if not callable(get_menu):
        return
    for index in range(menu_bar.GetMenuCount()):
        tidy_separators(get_menu(index))
