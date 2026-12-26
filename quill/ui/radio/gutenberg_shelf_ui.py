"""Refresh Audiobook List, and the one question asked at launch.

Project Gutenberg's audiobook list is downloaded on request since Quill Radio
4.0.0 instead of shipping inside the station seed (the reasons are in
:mod:`quill.core.radio.gutenberg_shelf`, which also does all the work). This is
the app half: the command, its Station-menu row, the question asked once at
launch while the list is not downloaded yet, and the sentences said when a
download ends.

The rules, stated once:

* **The question is the consent.** Nothing is fetched until the listener
  presses Download, here or on the command, or Enter on the row the Gutenberg
  branch offers while the list is missing. Not now is remembered, so the
  question is asked at most once; the command and the row stay available.
* **Safe Mode asks nothing and fetches nothing.**
* **The work runs on the task manager,** never the UI thread, with the task's
  cancel token passed to the download.
* **One sentence when it ends,** through the app's announcement service (which
  brailles what it speaks): the count on success; on failure, why, and that the
  list already there was kept. A start line is said only when the listener
  asked, because a download they did not hear begin is a silence that reads as
  a dead key.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

COMMAND = "radio.refresh_audiobooks"
TITLE = "Refresh Audiobook List"
PROMPT_TITLE = "Download Audiobook List"
PROMPT_TEXT = (
    "Download the list of Project Gutenberg audiobooks so you can browse them in "
    "Browse Stations? It takes up to a minute in the background, and you can keep "
    "listening. If you choose Not now, you will not be asked again; Refresh "
    "Audiobook List on the Station menu downloads it at any time."
)

#: One download at a time, app-wide: the menu, the prompt and the branch row
#: all lead here, and two at once would only race to write the same file.
#: Read and written on the UI thread only.
_STATE = {"running": False}

#: How often, and how many times, the launch question waits for another modal
#: (the first-run welcome) to close before it gives up for this launch.
_RETRY_MS = 3000
_MAX_ATTEMPTS = 20


def register(app: Any) -> None:
    app.commands.try_register(COMMAND, TITLE, lambda: refresh_command(app), feature_id="core.radio")


def append_menu_item(host: Any, menu: Any, wx: Any) -> Any:
    """Append the row, bound to *host*; the id is pinned here."""
    item_id = wx.NewIdRef()
    item = menu.Append(item_id, host._menu_label("Refresh Aud&iobook List", COMMAND))
    item.SetHelp(
        "Downloads the current list of Project Gutenberg audiobooks for Browse "
        "Stations. It runs in the background; your list is kept if it fails."
    )
    host.frame.Bind(wx.EVT_MENU, lambda _e: refresh_command(host), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def _books(count: int) -> str:
    return "1 book" if count == 1 else f"{count:,} books"


def _says(outcome: Any) -> str:
    """The one sentence a finished download says (pure)."""
    if outcome.updated:
        verb = "updated" if outcome.previous else "downloaded"
        return f"Audiobook list {verb}: {_books(outcome.count)}."
    reason = str(outcome.reason).strip()
    reason = f" {reason}" if reason else ""
    if outcome.previous:
        return (
            f"The audiobook list could not be updated.{reason} "
            f"Your list of {_books(outcome.previous)} is unchanged."
        )
    return f"The audiobook list could not be downloaded.{reason}"


def refresh_command(
    host: Any, *, on_updated: Callable[[], None] | None = None, announce_start: bool = True
) -> bool:
    """Download the list in the background. True when a download was started."""
    if getattr(host, "_safe_mode", False):
        host._announce(
            "Quill Radio is in Safe Mode, which downloads nothing. "
            "Restart it normally to download the audiobook list."
        )
        return False
    manager = getattr(host, "_task_manager", None)
    if manager is None:
        host._announce("The audiobook list cannot be downloaded right now. Try again in a moment.")
        return False
    if _STATE["running"]:
        host._announce("The audiobook list is already downloading. You will hear when it finishes.")
        return False
    _STATE["running"] = True

    def _work(*, cancellation_token: Any = None, **_kwargs: Any) -> object:
        from quill.core.radio import gutenberg_shelf

        cancelled = getattr(cancellation_token, "is_cancelled", None)
        return gutenberg_shelf.refresh(
            safe_mode=False,
            cancelled=cancelled if callable(cancelled) else (lambda: False),
        )

    def _ok(_op: str, outcome: object) -> None:
        _STATE["running"] = False
        # Reload first: a reload that moves the tree's focus would otherwise
        # have the reader's focus speech cut the count off.
        if getattr(outcome, "updated", False) and on_updated is not None:
            on_updated()
        host._announce(_says(outcome))

    def _failed(_op: str, error: BaseException) -> None:
        _STATE["running"] = False
        logger.debug("audiobook list download failed", exc_info=error)
        from quill.core.radio import gutenberg_shelf

        shelf = gutenberg_shelf.load()
        if shelf is not None:
            host._announce(
                "The audiobook list could not be updated. "
                f"Your list of {_books(len(shelf.books))} is unchanged."
            )
        else:
            host._announce(
                "The audiobook list could not be downloaded. "
                "Try Refresh Audiobook List again later."
            )

    if announce_start:
        host._announce("Downloading the audiobook list.")
    try:
        task = manager.submit("radio-audiobook-list", _work, on_success=_ok, on_failure=_failed)
    except RuntimeError:  # a task manager shutting down
        _STATE["running"] = False
        if announce_start:
            host._announce(
                "The audiobook list cannot be downloaded right now. Try again in a moment."
            )
        return False

    def _cancelled(future: Any) -> None:
        # A task cancelled before it starts reaches neither callback.
        if future.cancelled():
            from quill.stability.wx_dispatch import call_ui_safely

            call_ui_safely(lambda: _STATE.update(running=False))

    future = getattr(task, "future", None)
    if future is not None:
        future.add_done_callback(_cancelled)
    return True


def refresh_from_tree(host: Any) -> None:
    """The Gutenberg branch's row: download, then show the books in place."""
    app = getattr(host, "_download_host", None) or host

    def _reload() -> None:
        if getattr(host, "_tree", None):
            from quill.ui.radio import browse_refresh

            browse_refresh.reload_source_branch(host, "gutenberg")

    refresh_command(app if hasattr(app, "_task_manager") else host, on_updated=_reload)


# -- the launch question ---------------------------------------------------------


def should_ask(host: Any) -> bool:
    """Whether this launch should ask (pure apart from reading two files)."""
    if getattr(host, "_safe_mode", False):
        return False
    from quill.core.radio import browse_sources, gutenberg_shelf

    enabled = getattr(getattr(host, "_radio_history", None), "browse_sources_enabled", None)
    if "gutenberg" not in {node_id for node_id, _label in browse_sources.visible_roots(enabled)}:
        return False  # a branch the listener turned off is never contacted
    return gutenberg_shelf.load() is None and not gutenberg_shelf.prompt_declined()


def _modal_open(wx: Any) -> bool:
    try:
        return any(
            isinstance(window, wx.Dialog) and window.IsModal() for window in wx.GetTopLevelWindows()
        )
    except Exception:  # noqa: BLE001 - unknown means "do not stack a modal"
        return True


def maybe_ask_at_launch(host: Any, *, attempt: int = 0) -> bool:
    """Ask once whether to download the list. True when the question was shown.

    Deferred from the launch tasks. It waits for the first-run welcome (or any
    other modal) to close rather than opening over it, and refuses over a
    window that is not on screen, as the welcome does. Never raises.
    """
    try:
        if not should_ask(host):
            return False
        import wx

        frame = getattr(host, "frame", None)
        is_shown = getattr(frame, "IsShown", None)
        if frame is None or (callable(is_shown) and not is_shown()):
            return False
        if _modal_open(wx):
            if attempt < _MAX_ATTEMPTS:
                wx.CallLater(_RETRY_MS, maybe_ask_at_launch, host, attempt=attempt + 1)
            return False
        if ask(host):
            refresh_command(host, announce_start=False)
        else:
            from quill.core.radio import gutenberg_shelf

            gutenberg_shelf.remember_declined()
        return True
    except Exception:  # noqa: BLE001 - a launch question must never break a launch
        logger.exception("audiobook list question failed")
        return False


def ask(host: Any) -> bool:
    """Show the question through the host's modal path. True for Download."""
    import wx

    from quill.ui.dialog_contract import apply_modal_ids

    dialog = wx.Dialog(getattr(host, "frame", None), title=PROMPT_TITLE)
    dialog.SetHelpText(
        "Quill Radio can list Project Gutenberg's audiobooks, human-read recordings "
        "of public-domain books, in Browse Stations. Download fetches the list now, "
        "in the background; Not now leaves it, and Refresh Audiobook List on the "
        "Station menu fetches it whenever you like."
    )
    root = wx.BoxSizer(wx.VERTICAL)
    message = wx.StaticText(dialog, label=PROMPT_TEXT)
    message.Wrap(dialog.FromDIP(360))
    root.Add(message, 0, wx.EXPAND | wx.ALL, dialog.FromDIP(10))
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.AddStretchSpacer()
    download = wx.Button(dialog, wx.ID_OK, "&Download")
    download.SetHelpText(
        "Fetches the list of audiobooks from Project Gutenberg now, in the "
        "background. You hear how many books arrived when it finishes."
    )
    download.SetDefault()
    not_now = wx.Button(dialog, wx.ID_CANCEL, "&Not now")
    not_now.SetHelpText(
        "Leaves the list for now and does not ask again. Refresh Audiobook List "
        "on the Station menu downloads it whenever you like."
    )
    from quill.ui.dialog_contract import bind_close_button

    bind_close_button(dialog, not_now, modeless=False)
    buttons.Add(download, 0, wx.RIGHT, dialog.FromDIP(6))
    buttons.Add(not_now)
    root.Add(buttons, 0, wx.EXPAND | wx.ALL, dialog.FromDIP(10))
    dialog.SetSizerAndFit(root)
    apply_modal_ids(
        dialog,
        affirmative_id=wx.ID_OK,
        affirmative_label="Download",
        cancel_id=wx.ID_CANCEL,
        cancel_label="Not now",
        escape_id=wx.ID_CANCEL,
    )
    dialog.CentreOnParent()
    download.SetFocus()
    try:
        return bool(host._show_modal_dialog(dialog, PROMPT_TITLE) == wx.ID_OK)
    finally:
        dialog.Destroy()


__all__ = [
    "COMMAND",
    "PROMPT_TEXT",
    "PROMPT_TITLE",
    "TITLE",
    "append_menu_item",
    "ask",
    "maybe_ask_at_launch",
    "refresh_command",
    "refresh_from_tree",
    "register",
    "should_ask",
]
