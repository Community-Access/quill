"""The rows every Cast context menu shares, beyond the Quick Actions table.

The Applications key (or Shift+F10, or a right-click) on an episode or a
podcast used to offer different things depending on *where* the row was: the
library tree's episode menu had Play and Download and nothing else, while the
same episode in a list had thirty verbs. This module is the one place the
rows the menus share are built, so a verb is offered the same way wherever
its row is:

* **Every row runs the main menu's handler** -- the Edit menu's Copy, the
  Quick Actions table's Mark as Played, Refresh All Now's ``check_all_feeds``.
  A row that resolves through :func:`run_action` asks the table for the action
  by id at the moment it runs, so the menu and the table cannot become two
  implementations.
* **Every row shows its key** when it has one (``host._menu_label`` for the
  commands the keymap knows, so a rebound key shows the new one).
* **A row that cannot run is dimmed, with why** (``Row.enabled`` /
  ``Row.reason``), never silently missing.
* **No access key twice in one menu** (:func:`unique_menu_keys`), applied
  after the menu is assembled, since the Quick Actions order is the
  listener's and can put any two rows next to each other.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core import dimmed_reason
from quill.core.menu_text import unique_access_keys
from quill.ui.podcasts.feature_rows import area_on, tidy_separators

__all__ = [
    "Row",
    "append_rows",
    "popup_tree_menu",
    "cancel_download",
    "episode_rows",
    "go_to_podcast",
    "in_flight",
    "reveal_show_folder",
    "run_action",
    "show_rows",
    "tree_episode_rows",
    "tree_show_rows",
    "unique_menu_keys",
]


@dataclass(slots=True)
class Row:
    """A context-menu row's handler, with whether it can run and why not."""

    run: Callable[[], object]
    enabled: bool = True
    reason: str = ""

    def __call__(self) -> object:
        return self.run()


def _label(host: Any, title: str, command_id: str, fallback_key: str = "") -> str:
    """*title* with the key the keymap binds *command_id* to (else *fallback_key*)."""
    menu_label = getattr(host, "_menu_label", None)
    if callable(menu_label):
        try:
            labelled = str(menu_label(title, command_id))
        except Exception:  # noqa: BLE001 - a label never costs the menu
            labelled = title
        if "\t" in labelled:
            return labelled
    return f"{title}\t{fallback_key}" if fallback_key else title


#: The default; the keymap's own binding wins (app_keymaps_cast.py).
_START_OVER_KEY = "Alt+Shift+B"

#: Table rows QUILL Cast also answers as commands: (command id, default key).
_TABLE_COMMANDS: dict[str, tuple[str, str]] = {
    "start_over": ("podcasts.start_over", _START_OVER_KEY),
}


def command_chords(host: Any) -> dict[str, str]:
    """The key each such table row answers on this host (its keymap's, if rebound)."""
    chords: dict[str, str] = {}
    for action_id, (command_id, fallback) in _TABLE_COMMANDS.items():
        label = _label(host, "x", command_id, fallback)
        if "\t" in label:
            chords[action_id] = label.split("\t", 1)[1]
    return chords


def run_action(host: Any, kind: str, show: Any, episode: Any, action_id: str) -> None:
    """Run one Quick Actions table action by id: the table's own implementation."""
    from quill.ui.podcasts.manager_menus import episode_actions, show_actions

    table = episode_actions(host, show, episode) if kind == "episode" else show_actions(host, show)
    resolved = table.get(action_id)
    if resolved is None:
        return
    if not resolved.enabled:
        host._announce(resolved.unavailable_sentence())
        return
    resolved.run()


def _table(host: Any, kind: str, show: Any, episode: Any = None) -> dict[str, Any]:
    """The resolved table, or {} for a host without the Manager-shaped names."""
    from quill.ui.podcasts.manager_menus import episode_actions, show_actions

    try:
        return dict(
            episode_actions(host, show, episode) if kind == "episode" else show_actions(host, show)
        )
    except AttributeError:
        return {}


def _from_table(
    host: Any,
    kind: str,
    show: Any,
    episode: Any,
    ids: tuple[str, ...],
    keys: dict[str, str] | None = None,
) -> list[tuple[str, Row]]:
    table = _table(host, kind, show, episode)
    keys = {**command_chords(host), **(keys or {})}
    rows: list[tuple[str, Row]] = []
    for action_id in ids:
        resolved = table.get(action_id)
        if resolved is None:
            continue
        label = resolved.label
        key = (keys or {}).get(action_id, "")
        if key and "\t" not in label:
            label = f"{label}\t{key}"
        rows.append((
            label,
            Row(
                lambda a=action_id: run_action(host, kind, show, episode, a),
                enabled=resolved.enabled,
                reason=resolved.unavailable_sentence() if not resolved.enabled else "",
            ),
        ))
    return rows


# -- the verbs this module owns -------------------------------------------------- #


def in_flight(host: Any, show: Any, episode: Any) -> Any:
    """The episode's download when it is waiting, running or paused, else None."""
    from quill.ui.podcasts.manager_lookups import download_id

    queue = getattr(host, "_podcast_download_queue", None) or getattr(host, "_download_queue", None)
    lookup = getattr(queue, "get", None)
    item = lookup(download_id(show, episode)) if callable(lookup) else None
    return item if getattr(item, "status", None) in ("queued", "downloading", "paused") else None


def cancel_download(host: Any, show: Any, episode: Any) -> bool:
    """Cancel Download: stop the episode's download and drop its partial file."""
    from quill.ui.podcasts.manager_lookups import download_id

    item = in_flight(host, show, episode)
    if item is None:
        host._announce(f"{episode.title} is not downloading.")
        return False
    queue = getattr(host, "_podcast_download_queue", None) or getattr(host, "_download_queue", None)
    queue.cancel_item(download_id(show, episode))
    host._announce(f"Cancelled the download of {episode.title}.")
    refresh = getattr(host, "_refresh_selected_episode_row", None)
    if callable(refresh):
        refresh()
    return True


def go_to_podcast(host: Any, show: Any) -> None:
    """Go to Podcast: the episode's own podcast, from a list or the tree."""
    is_list = getattr(host, "_content_is_list", None)
    if callable(is_list) and not is_list():
        tree = host._shows_tree
        parent = tree.GetItemParent(tree.GetSelection())
        if parent.IsOk():
            tree.SelectItem(parent)
            tree.EnsureVisible(parent)
            return
    host._open_show_in_place(show)


def reveal_show_folder(host: Any, show: Any) -> bool:
    """Show Download Folder in File Explorer: where this podcast's files are."""
    from quill.core.file_manager import reveal_in_file_manager

    folders = [
        Path(episode.downloaded_path).parent
        for episode in show.episodes
        if episode.downloaded_path and Path(episode.downloaded_path).parent.is_dir()
    ]
    if not folders:
        host._announce(f"Nothing of {show.title} is downloaded yet, so it has no folder to show.")
        return False
    try:
        reveal_in_file_manager(folders[0])
    except OSError as error:
        host._announce(f"Could not open File Explorer: {error}")
        return False
    host._announce(f"Showing {show.title}'s download folder in File Explorer.")
    return True


def _downloaded(show: Any) -> bool:
    return any(episode.downloaded_path and not episode.hidden for episode in show.episodes)


def _copy_rows(host: Any, *, enabled: bool, reason: str, many: str = "") -> list[tuple[str, Row]]:
    from quill.ui.podcasts.copy_files import (
        COPY_KEY,
        COPY_TO_FOLDER_KEY,
        copy_files_to_folder,
        copy_selection,
    )

    title = f"&Copy {many}" if many else "&Copy Files"
    return [
        (
            _label(host, title, "podcasts.copy_files", COPY_KEY),
            Row(lambda: copy_selection(host), enabled=enabled, reason=reason),
        ),
        (
            _label(
                host,
                "Copy Files to a D&rive or Folder...",
                "podcasts.copy_files_to_folder",
                COPY_TO_FOLDER_KEY,
            ),
            Row(lambda: copy_files_to_folder(host), enabled=enabled, reason=reason),
        ),
    ]


# -- an episode ---------------------------------------------------------------------- #


def episode_rows(host: Any, show: Any, episode: Any, *, cross_show: bool) -> list[tuple[str, Row]]:
    """The rows an episode's menu has beyond the transport and the table.

    Cancel Download (while it is downloading), Copy Files and Copy Files to a
    Drive or Folder (dimmed until it is downloaded), and Go to Podcast in a list that
    mixes podcasts (*cross_show*).
    """
    from quill.ui.podcasts.queue_row_context import episode_queue_rows

    rows = episode_queue_rows(host, show, episode)
    from quill.ui.podcasts.main_chapter_controls import (
        COMMANDS,
        chapter_area_enabled,
        chapter_controls_key,
        run_for_episode,
    )

    if chapter_area_enabled(host) and hasattr(host, "podcast_next_chapter"):
        key = (show.id, episode.guid)
        enabled = chapter_controls_key(host) == key
        for label, command in COMMANDS[:2]:
            rows.append((
                label,
                Row(
                    lambda cmd=command: run_for_episode(host, cmd, key),
                    enabled=enabled,
                    reason="Play this episode with chapters to use chapter navigation.",
                ),
            ))
    if in_flight(host, show, episode) is not None:
        rows.append(("Cance&l Download", Row(lambda: cancel_download(host, show, episode))))
    downloaded = bool(getattr(episode, "downloaded_path", ""))
    if downloaded or area_on(host, "downloads"):  # a file already here is never stranded
        rows += _copy_rows(
            host,
            enabled=downloaded,
            reason=dimmed_reason.explain("Copy Files", dimmed_reason.not_downloaded("copy")),
        )
    if cross_show:
        rows.append(("&Go to Podcast", Row(lambda: go_to_podcast(host, show))))
    return rows


#: The table's episode verbs the tree's episode menu adds to its own transport.
_TREE_EPISODE_ACTIONS = (
    "play_next",
    "add_to_queue",
    "toggle_played",
    "show_notes",
    "chapters",
    "episode_notes",
    "add_to_playlist",
    "copy_link",
    "show_in_explorer",
    "hide",
    "start_over",
)


def tree_episode_rows(host: Any, show: Any, episode: Any) -> list[tuple[str, Row]]:
    """The library tree's episode menu, after its Play, Stop and Download rows."""
    from quill.ui.podcasts.episode_transcribe import rows as transcript_rows

    rows = transcript_rows(host, show, episode) + episode_rows(
        host, show, episode, cross_show=False
    )
    rows.append(("&Go to Podcast", Row(lambda: go_to_podcast(host, show))))
    return rows + _from_table(host, "episode", show, episode, _TREE_EPISODE_ACTIONS)


# -- a podcast ------------------------------------------------------------------------ #


def show_rows(host: Any, show: Any) -> list[tuple[str, Row]]:
    """The rows a podcast's menu has beyond the table: Refresh All, the files."""
    from quill.ui.podcasts.show_downloads import remove_all_downloads_prompt

    has_files = _downloaded(show)
    reason = f"Nothing of {show.title} is downloaded."
    rows: list[tuple[str, Row]] = []
    if not getattr(host, "_safe_mode", False):
        rows.append((
            _label(host, "Refresh &All Podcasts", "media.refresh_podcasts", "Ctrl+F5"),
            Row(lambda: host._on_check_all_feeds()),
        ))
    if not has_files and not area_on(host, "downloads"):
        return rows
    rows += _copy_rows(host, enabled=has_files, reason=reason)
    rows.append((
        "Show Download Folder in File &Explorer",
        Row(lambda: reveal_show_folder(host, show), enabled=has_files, reason=reason),
    ))

    def _remove_all() -> None:
        if remove_all_downloads_prompt(
            host.frame, host._podcast_library, show, announce=host._announce
        ):
            host._save_podcast_library()

    rows.append(("Remove All Down&loads...", Row(_remove_all, enabled=has_files, reason=reason)))
    return rows


#: The table's podcast verbs the tree's podcast menu adds, and their keys there.
_TREE_SHOW_ACTIONS = (
    "play_in_order",
    "mark_all_played",
    "show_hidden",
    "copy_show_link",
    "toggle_auto_queue",
    "toggle_notify",
    "episode_filters",
    "show_settings",
)
_TREE_SHOW_KEYS = {"show_settings": "Ctrl+Alt+,"}


def tree_show_rows(host: Any, show: Any) -> list[tuple[str, Row]]:
    """The library tree's podcast menu, after its own folder and order rows."""
    rows = [
        (label, row)
        for label, row in show_rows(host, show)
        if not label.startswith("Remove All Down")  # the tree has its own row for it
    ]
    rows.append((
        "&Resume Updates for This Podcast" if show.paused else "&Pause Updates for This Podcast",
        Row(lambda: host._on_toggle_show_paused(show)),
    ))
    if area_on(host, "feed_timer"):
        rows.append(("Change Sc&hedule...", Row(lambda: host.change_show_schedule(show))))
    return rows + _from_table(host, "show", show, None, _TREE_SHOW_ACTIONS, _TREE_SHOW_KEYS)


# -- one menu, one key each ------------------------------------------------------------ #


def unique_menu_keys(menu: Any) -> None:
    """Re-letter *menu*'s rows so no access key is claimed twice (GATE-14)."""
    rows = getattr(menu, "GetMenuItems", None)
    if not callable(rows):  # a stand-in menu with nothing to re-letter
        return
    items = [item for item in rows() if not item.IsSeparator()]
    labels = [item.GetItemLabel() for item in items]
    for item, old, new in zip(items, labels, unique_access_keys(labels), strict=True):
        if new != old:
            item.SetItemLabel(new)


def append_rows(host: Any, menu: Any, rows: list[tuple[str, Any]]) -> None:
    """Append (label, handler) rows to a wx menu; a ``Row`` may be dimmed, with why."""
    wx = getattr(host, "_wx", None)
    if wx is None:
        import wx
    for label, handler in rows:
        if not label:
            menu.AppendSeparator()
            continue
        item = menu.Append(wx.ID_ANY, label)
        if not getattr(handler, "enabled", True):
            item.Enable(False)
            reason = str(getattr(handler, "reason", "") or "")
            if reason:
                item.SetHelp(reason)
        menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), item)


def popup_tree_menu(host: Any, entries: list[tuple[str, Any]]) -> None:
    """The library tree's context menu, from its (label, handler) entries."""
    import wx

    menu = wx.Menu()
    try:
        append_rows(host, menu, entries)
        selected = host._selected_tree_data()
        if selected and selected[0] in (
            "show",
            "folder",
            "episode",
            "inbox_folder",
            "inbox_browse_folder",
        ):
            from quill.ui.podcasts.arrange import append_menu

            append_menu(host, menu, "tree")
        tidy_separators(menu)
        unique_menu_keys(menu)
        host._shows_tree.PopupMenu(menu)
    finally:
        menu.Destroy()
