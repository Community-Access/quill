"""Edit > Copy Files, Copy All Files and Copy Files to a Drive or Folder.

Three commands of their own, beside Copy rather than instead of it (owner
decision, 2026-12-14): what they put on the clipboard is **only the audio
files** -- a ``wx.FileDataObject`` (``CF_HDROP``), no text and no composite
object -- so a paste in File Explorer, on a Victor Reader Stream's drive or on
a USB stick brings the episodes, and a paste into a text box brings nothing
it did not ask for.

* **Copy Files** (Alt+Shift+F) is what is selected: the episode rows selected
  in the list (several at once, after Ctrl+A or Shift+arrows); on a podcast
  row, every downloaded episode of that podcast; on a folder in the library
  tree, every downloaded episode of every podcast in it; on a playlist row,
  the playlist's.
* **Copy All Files** (Alt+Shift+A) is the whole list you are in, whatever is
  selected: every downloaded episode the list shows. In the Podcasts place
  (the library tree) that is your whole library; with one podcast open it is
  that podcast's episodes.
* **Copy Files to a Drive or Folder...** (Alt+Shift+D) copies what Copy Files
  would into a folder you choose -- a player's drive, a stick -- in the
  background, and says once when it is done.

Nothing is ever silently not copied: an episode that is not downloaded, or a
file that has gone from disk, is counted in the sentence
(:mod:`quill.core.podcasts.episode_files`), and when there is nothing at all
the sentence says why and what to do.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.podcasts import episode_files
from quill.core.podcasts.models import PodcastEpisode, PodcastShow

__all__ = [
    "COPY_ALL_KEY",
    "COPY_KEY",
    "COPY_TO_FOLDER_KEY",
    "all_pairs",
    "copy_all",
    "copy_files_to_folder",
    "copy_selection",
    "put_files_on_clipboard",
    "selection_pairs",
]

#: The defaults; the menu rows render whatever is actually bound.
COPY_KEY = "Alt+Shift+F"
COPY_ALL_KEY = "Alt+Shift+A"
COPY_TO_FOLDER_KEY = "Alt+Shift+D"

Pairs = list[tuple[PodcastShow | None, PodcastEpisode]]


# -- what is selected, and what the list holds ------------------------------------ #


def _library(host: Any) -> Any:
    return getattr(host, "_podcast_library", None) or getattr(host, "_library", None)


def _row_pairs(host: Any, index: int) -> tuple[Pairs, bool, str]:
    """One list row as (pairs, downloaded_only, what it is called)."""
    library = _library(host)
    kind, value = host._list_rows[index]
    if kind == "episode":
        if index < len(host._current_episodes):
            show = host._show_for_selected_episode(index)
            return [(show, host._current_episodes[index])], False, "this episode"
        return [], False, "this episode"
    if kind == "show":
        show = library.find_show(value)
        if show is None:
            return [], True, "this podcast"
        return list(episode_files.show_pairs([show])), True, show.title
    if kind == "playlist":
        from quill.core.podcasts.playlists import resolve_playlist

        playlist = next((p for p in library.playlists if p.id == value), None)
        if playlist is None:
            return [], True, "this playlist"
        return list(resolve_playlist(library, playlist)), True, playlist.name
    return [], True, "this row"


def _selected_indexes(host: Any) -> list[int]:
    control = host._episodes
    indexes = []
    index = control.GetFirstSelected()
    while index != -1:
        indexes.append(index)
        index = control.GetNextSelected(index)
    return indexes


def _tree_pairs(host: Any) -> tuple[Pairs, bool, str]:
    """The library tree's selected row, as (pairs, downloaded_only, name)."""
    library = _library(host)
    selected = host._selected_tree_data()
    if selected is None:
        return [], True, "the selected row"
    kind, key = selected
    if kind == "episode":
        pair = host._selected_episode()
        return ([pair] if pair is not None else []), False, "this episode"
    if kind in ("show", "review_show", "more"):
        show = library.find_show(key)
        if show is None:
            return [], True, "this row"
        return list(episode_files.show_pairs([show])), True, show.title
    if kind == "folder":
        from quill.ui.podcasts.manager_lookups import shows_in_folder_subtree

        folder = library.find_folder(key)
        shows = shows_in_folder_subtree(library, key)
        name = folder.name if folder is not None else "this folder"
        return list(episode_files.show_pairs(shows)), True, name
    if kind == "view":
        from quill.ui.podcasts.library_tree import _view_pairs

        return list(_view_pairs(library, key)), True, "this view"
    if kind == "group":
        shows = [show for show in library.shows if not show.folder_id]
        return list(episode_files.show_pairs(shows)), True, "podcasts in no folder"
    return [], True, "the selected row"


def _content_is_list(host: Any) -> bool:
    probe = getattr(host, "_content_is_list", None)
    return bool(probe()) if callable(probe) else hasattr(host, "_list_rows")


def selection_pairs(host: Any) -> tuple[Pairs, bool, str]:
    """What Copy acts on: (pairs, downloaded_only, what it is called)."""
    if not _content_is_list(host):
        return _tree_pairs(host)
    indexes = [i for i in _selected_indexes(host) if 0 <= i < len(host._list_rows)]
    if not indexes:
        return [], True, "the selected row"
    if len(indexes) == 1:
        return _row_pairs(host, indexes[0])
    pairs: Pairs = []
    only = True
    for index in indexes:
        rows, downloaded_only, _name = _row_pairs(host, index)
        pairs.extend(rows)
        only = only and downloaded_only
    return pairs, only, "the selected rows"


def all_pairs(host: Any) -> tuple[Pairs, str]:
    """What Copy All Files acts on: every row of the list you are in."""
    library = _library(host)
    if not _content_is_list(host):
        return list(episode_files.show_pairs(library.shows)), "your library"
    pairs: Pairs = []
    for index in range(len(host._list_rows)):
        rows, _downloaded_only, _name = _row_pairs(host, index)
        pairs.extend(rows)
    show = getattr(host, "_current_show", None)
    return pairs, (show.title if show is not None else "this list")


# -- the clipboard --------------------------------------------------------------- #


def put_files_on_clipboard(paths: list[Path] | tuple[Path, ...], *, wx: Any = None) -> bool:
    """The files, and nothing else, on the clipboard (``CF_HDROP``)."""
    if wx is None:
        import wx as wx_module

        wx = wx_module
    files = wx.FileDataObject()
    for path in paths:
        files.AddFile(str(path))
    try:
        if not wx.TheClipboard.Open():
            return False
        try:
            if not wx.TheClipboard.SetData(files):
                return False
            # Kept after Cast closes, so a paste later still finds the files.
            wx.TheClipboard.Flush()
        finally:
            wx.TheClipboard.Close()
    except Exception:  # noqa: BLE001 - a busy clipboard is a sentence, not a crash
        return False
    return True


def _copy(host: Any, pairs: Pairs, downloaded_only: bool, subject: str) -> int:
    gathered = episode_files.gather(pairs, downloaded_only=downloaded_only)
    if not gathered.paths:
        host._announce(episode_files.nothing_sentence(gathered, subject))
        return 0
    if not put_files_on_clipboard(gathered.paths, wx=getattr(host, "_wx", None)):
        host._announce("Could not copy: the clipboard is in use by another program.")
        return 0
    host._announce(episode_files.copied_sentence(gathered))
    return gathered.count


def copy_selection(host: Any) -> int:
    """Edit > Copy Files: the selected episodes' files. Returns how many were copied."""
    import wx

    if _focus_in_places(host, wx):
        return copy_all(host)
    pairs, downloaded_only, subject = selection_pairs(host)
    if not pairs and subject == "the selected row":
        host._announce("Nothing is selected. Copy All Files copies every downloaded episode here.")
        return 0
    return _copy(host, pairs, downloaded_only, subject)


def copy_all(host: Any) -> int:
    """Edit > Copy All Files: every downloaded file in the list you are in."""
    pairs, subject = all_pairs(host)
    return _copy(host, pairs, True, subject)


def _focus_in_places(host: Any, wx: Any) -> bool:
    """The Places list has focus: Copy Files means the place's whole list."""
    places = getattr(getattr(host, "_places", None), "box", None)
    try:
        return places is not None and wx.Window.FindFocus() is places
    except Exception:  # noqa: BLE001
        return False


# -- Copy Files to a Drive or Folder... --------------------------------------------------------- #


def _choose_folder(host: Any, count: int) -> Path | None:
    import wx

    from quill.ui.dialog_contract import show_modal_dialog

    title = "Copy Files to a Drive or Folder"
    dialog = wx.DirDialog(
        getattr(host, "frame", None),
        f"Copy {count:,} episode file{'s' if count != 1 else ''} to which folder? "
        "A player's drive or a USB stick is a folder too.",
        style=wx.DD_DEFAULT_STYLE,
    )
    try:
        if show_modal_dialog(dialog, title) != wx.ID_OK:
            return None
        return Path(dialog.GetPath())
    finally:
        dialog.Destroy()


def copy_files_to_folder(
    host: Any, *, choose: Callable[[Any, int], Path | None] | None = None
) -> bool:
    """Copy Files to a Drive or Folder...: the selection's files into a folder, in the background.

    Returns whether a copy started. Files already in the folder with the same
    size are left as they are, so copying a podcast again after a week sends
    only what is new.
    """
    pairs, downloaded_only, subject = selection_pairs(host)
    gathered = episode_files.gather(pairs, downloaded_only=downloaded_only)
    if not gathered.paths:
        if not pairs and subject == "the selected row":
            host._announce("Nothing is selected to copy.")
        else:
            host._announce(episode_files.nothing_sentence(gathered, subject))
        return False
    folder = (choose or _choose_folder)(host, gathered.count)
    if folder is None:
        return False
    paths = list(gathered.paths)
    host._announce(
        f"Copying {gathered.count:,} episode file{'s' if gathered.count != 1 else ''} "
        f"to {folder.name or folder}..."
    )

    def _work(cancellation_token: Any = None, **_kwargs: Any) -> Any:
        cancelled = getattr(cancellation_token, "is_cancelled", None)
        return episode_files.copy_into(
            paths, folder, cancelled=cancelled if callable(cancelled) else None
        )

    def _done(_operation_id: str, result: Any) -> None:
        host._announce(episode_files.folder_sentence(result, folder))

    def _failed(_operation_id: str, error: BaseException) -> None:
        host._announce(f"Could not copy the files to {folder}: {error}")

    manager = getattr(host, "_task_manager", None)
    if manager is None:
        _done("", _work())
        return True
    manager.submit("cast-copy-files-to-folder", _work, on_success=_done, on_failure=_failed)
    return True


def export_listening_queue(host: Any) -> bool:
    """Save the current Cast queue as an ordered XSPF playlist."""
    import wx

    from quill.core.listening_queue_export import QueueItem, queue_playlist_text
    from quill.core.storage import write_text_atomic
    from quill.ui.dialog_contract import show_modal_dialog

    library = _library(host)
    items: list[QueueItem] = []
    for queued in getattr(library, "queue", ()) or ():
        show = library.find_show(queued.show_id)
        episode = show.find_episode(queued.episode_guid) if show is not None else None
        if episode is None:
            continue
        items.append(
            QueueItem(
                title=episode.title,
                source_id=f"{show.id}:{episode.guid}",
                local_path=str(getattr(episode, "downloaded_path", "") or ""),
                downloadable_url=str(getattr(episode, "audio_url", "") or ""),
                public_identifier=f"cast:{show.id}:{episode.guid}",
                expires=bool(getattr(episode, "expired", False)),
            )
        )
    if not items:
        host._announce("The listening queue is empty.")
        return False
    dialog = wx.FileDialog(
        getattr(host, "frame", None),
        "Export Listening Queue",
        defaultFile="QUILL Listening Queue.xspf",
        wildcard="XSPF playlist (*.xspf)|*.xspf",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    )
    try:
        if show_modal_dialog(dialog, "Export Listening Queue") != wx.ID_OK:
            return False
        destination = Path(dialog.GetPath())
    finally:
        dialog.Destroy()
    if destination.suffix.lower() != ".xspf":
        destination = destination.with_suffix(".xspf")
    try:
        write_text_atomic(destination, queue_playlist_text(tuple(items)))
    except OSError as error:
        host._announce(f"Could not export the listening queue: {error}")
        return False
    host._announce(
        f"Exported {len(items)} queued item{'s' if len(items) != 1 else ''} to {destination}."
    )
    return True
