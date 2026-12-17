"""Copy Details on a failed download, wherever QUILL Cast shows one.

podcastfix.md item 10. Three places show a failed download, and all three
offer the same **Copy Details**:

* the episode row's Applications-key menu in the main window, while that
  row's download has failed (:func:`append_copy_details_item`);
* the same menu in the Podcast Manager;
* Help > Recent Problems, on a Download row -- the button and the row's own
  Applications-key menu -- which is where a failure from last night still is
  after a restart (:func:`register`).

The text itself is built by :mod:`quill.core.podcasts.failure_details`; this
module only gathers the facts, puts the block on the clipboard and says
"Details copied" once, through the host's announcement service.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core import problem_log
from quill.core.podcasts.failure_details import COPIED, FailureFacts, details_text

__all__ = [
    "LABEL",
    "append_copy_details_item",
    "cast_version",
    "copy_details",
    "facts_for_download",
    "facts_for_problem",
    "register",
]

#: The menu row. The access key is O because every other letter of "Copy
#: Details" is already claimed in the episode menu (GATE-14).
LABEL = "C&opy Details"
HELP = (
    "Copies what Cast said about this failed download, with the podcast, the "
    "episode, the server's name, the time, Cast's version and the kind of "
    "error, for an email to support. Never a full address or a password."
)


def cast_version() -> str:
    """QUILL Cast's version and build, ``2.0.0+1``."""
    try:
        from quill.core.release_catalog import installed_version

        return installed_version("cast")
    except Exception:  # noqa: BLE001 - a version is a courtesy, never a failure
        from quill.apps.podcasts_menu import APP_BUILD, APP_VERSION

        return f"{APP_VERSION}+{APP_BUILD}" if APP_BUILD else APP_VERSION


def facts_for_download(show: Any, episode: Any, item: Any) -> FailureFacts:
    """The facts of one failed transfer from the download queue."""
    return FailureFacts(
        message=str(getattr(item, "error_message", "") or ""),
        podcast=str(getattr(show, "title", "") or ""),
        episode=str(getattr(episode, "title", "") or ""),
        url=str(getattr(item, "url", "") or getattr(episode, "audio_url", "") or ""),
        when=str(getattr(item, "finished_at", "") or ""),
        kind=str(getattr(item, "error_kind", "") or ""),
        version=cast_version(),
    )


def facts_for_problem(library: Any, problem: problem_log.Problem) -> FailureFacts:
    """The facts of a Download row in Recent Problems.

    The row keeps the show id and episode guid as its target, so the titles
    and the host come from the library while the episode is still there; the
    row's own subject is the fallback when it is not.
    """
    show_id, _sep, guid = problem.target.partition(problem_log.TARGET_SEP)
    show = library.find_show(show_id) if library is not None and show_id else None
    episode = show.find_episode(guid) if show is not None and guid else None
    podcast = str(getattr(show, "title", "") or "")
    title = str(getattr(episode, "title", "") or "")
    if not podcast and not title:
        title, _sep, podcast = problem.subject.partition(" -- ")
    return FailureFacts(
        message=problem.reason,
        podcast=podcast,
        episode=title,
        url=str(getattr(episode, "audio_url", "") or ""),
        when=problem.when,
        version=cast_version(),
    )


def copy_details(facts: FailureFacts, announce: Callable[[str], None]) -> bool:
    """Put the block on the clipboard and say so once. False when it could not."""
    import wx

    text = details_text(facts)
    clipboard = wx.TheClipboard
    if not clipboard.Open():
        announce("Could not copy: the clipboard is in use by another program.")
        return False
    try:
        copied = bool(clipboard.SetData(wx.TextDataObject(text)))
        try:
            clipboard.Flush()  # kept after Cast closes, for the email
        except Exception:  # noqa: BLE001 - flushing is best effort
            pass
    finally:
        clipboard.Close()
    announce(COPIED if copied else "Could not copy the details.")
    return copied


def append_copy_details_item(
    menu: Any,
    show: Any,
    episode: Any,
    item: Any,
    announce: Callable[[str], None],
    *,
    wx_module: Any = None,
) -> Any:
    """Add Copy Details to an episode row's menu when its download failed.

    Nothing is added for any other row: a menu item that exists only to say
    "nothing failed" would be noise on every episode. *wx_module* is the
    host's own ``wx`` (``host._wx``), so a menu a test builds stays its own.
    """
    if item is None or getattr(item, "status", "") != "failed":
        return None
    if wx_module is None:
        import wx as wx_module

    wx = wx_module
    entry = menu.Append(wx.ID_ANY, LABEL)
    try:
        entry.SetHelp(HELP)
    except Exception:  # noqa: BLE001 - help text is best effort
        pass
    menu.Bind(
        wx.EVT_MENU,
        lambda _e: copy_details(facts_for_download(show, episode, item), announce),
        entry,
    )
    return entry


def register(host: Any) -> None:
    """Teach Recent Problems to copy a Download row's details."""
    from quill.ui import problems_dialog

    def _copy(problem: problem_log.Problem) -> FailureFacts:
        return facts_for_problem(getattr(host, "_podcast_library", None), problem)

    problems_dialog.register_details(
        problem_log.KIND_DOWNLOAD,
        lambda problem: copy_details(_copy(problem), host._announce),
    )
