"""Add an Audiobook Collection: one command, the same in Quill Cast and Quill Radio.

The steps, each said plainly:

1. Read the list of collections (off the UI thread; Safe Mode reads nothing).
2. Offer it in a small window: a list of collections, each row its title, how
   many books and what it is. Enter or Add chooses; Escape or Cancel leaves.
3. Read that collection, work out which books are new, and ask first: "Add 48
   audiobooks from Children's Classics? 2 are already in your list. ..."
4. Subscribe to the new ones and say one line: "Added 48 audiobooks from
   Children's Classics. 2 were already in your list."

Everything that is not a window is in :mod:`quill.core.podcasts.audiobook_collections`.
The two apps differ only in where their podcast library lives, so each hands
in a *store*: Cast's is the library its window already holds
(:class:`OpenLibraryStore`); Radio reads and writes the shared file
(:class:`SharedFileStore`). Every announcement goes through the host's
``_announce``, which is the announcement service, so braille gets it too.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from quill.core.podcasts import audiobook_collections as collections_core
from quill.core.podcasts.audiobook_collections import (
    AudiobookCollection,
    CollectionFile,
    CollectionIndex,
)
from quill.core.podcasts.opml_import import ImportPlan
from quill.ui.dpi import dip_size

COMMAND_ID = "podcasts.add_audiobook_collection"
COMMAND_TITLE = "Add an Audiobook Collection"
MENU_LABEL = "Add an Audiobook Co&llection..."

_INTRO = (
    "Each collection is a set of free audiobooks from LibriVox, read by "
    "volunteers. Each book becomes one podcast, with one episode per chapter."
)
_FROM_CACHE = " The list could not be updated just now, so this is the copy saved earlier."
_WINDOW_HELP = (
    "Choose a collection of free LibriVox audiobooks. Each book becomes a podcast "
    "with one episode per chapter. Books already in your list are skipped. "
    "You are asked before anything is added."
)
_LIST_HELP = (
    "The audiobook collections. Each row says the collection's name, how many "
    "books it has, and what it is. Press Enter, or the Add button, to choose the "
    "selected collection. You are asked before anything is added."
)


class CollectionStore(Protocol):
    """Where the podcast library lives, for one app."""

    def plan(self, opml_text: str) -> ImportPlan: ...

    def add(
        self,
        plan: ImportPlan,
        done: Callable[[int, int], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        """Add the plan's books and save, then call *done(added, already)*."""


# -- the window -----------------------------------------------------------------


def choose_collection(host: Any, index: CollectionIndex) -> AudiobookCollection | None:
    """Show the collections and return the one chosen, or None on Cancel."""
    import wx

    from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids

    rows = list(index.collections)
    dialog = wx.Dialog(
        host.frame, title=COMMAND_TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
    )
    dialog.SetHelpText(_WINDOW_HELP)
    sizer = wx.BoxSizer(wx.VERTICAL)
    intro = wx.StaticText(dialog, label=_INTRO + (_FROM_CACHE if index.from_cache else ""))
    intro.Wrap(dialog.FromDIP(460))
    gap = dialog.FromDIP(8)
    sizer.Add(intro, 0, wx.EXPAND | wx.ALL, gap)
    sizer.Add(wx.StaticText(dialog, label="&Collections:"), 0, wx.LEFT | wx.RIGHT, gap)
    choices = wx.ListBox(dialog, choices=[row.label for row in rows], style=wx.LB_SINGLE)
    choices.SetHelpText(_LIST_HELP)
    choices.SetMinSize(dip_size(dialog, 460, 220))
    if rows:
        choices.SetSelection(0)
    apply_listbox_activation(choices, lambda _event: dialog.EndModal(wx.ID_OK))
    sizer.Add(choices, 1, wx.EXPAND | wx.ALL, gap)
    buttons = wx.StdDialogButtonSizer()
    add_button = wx.Button(dialog, wx.ID_OK, "Add")
    add_button.SetHelpText("Adds the selected collection. You are asked first.")
    add_button.SetDefault()
    cancel_button = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
    cancel_button.SetHelpText("Closes this window without adding anything.")
    buttons.AddButton(add_button)
    buttons.AddButton(cancel_button)
    buttons.Realize()
    sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, gap)
    dialog.SetSizerAndFit(sizer)
    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
    choices.SetFocus()
    try:
        if host._show_modal_dialog(dialog, COMMAND_TITLE) != wx.ID_OK:
            return None
        chosen = choices.GetSelection()
        return rows[chosen] if 0 <= chosen < len(rows) else None
    finally:
        dialog.Destroy()


def confirm_adding(host: Any, question: str) -> bool:
    """Ask before adding. Add (Enter) adds; Cancel, or Escape, adds nothing.

    OK and Cancel relabelled, not Yes and No: a Windows Yes/No box ignores
    Escape, and a listener who presses Escape out of habit would be stuck.
    """
    import wx

    dialog = wx.MessageDialog(
        host.frame, question, COMMAND_TITLE, wx.OK | wx.CANCEL | wx.ICON_QUESTION
    )
    dialog.SetOKCancelLabels("Add", "Cancel")
    try:
        return bool(host._show_modal_dialog(dialog, COMMAND_TITLE) == wx.ID_OK)
    finally:
        dialog.Destroy()


# -- the command ----------------------------------------------------------------


def _active(host: Any) -> bool:
    from quill.ui.surface_lifetime import window_is_going

    return not getattr(host, "_exit_requested", False) and not window_is_going(host.frame)


#: Said in place of the error itself: an address and an error number are for the
#: log (the exception chain keeps them), not for the ear or the braille line.
_TRY_AGAIN = " Check your internet connection and try again."
#: "Reading..." is said only when the wait is long enough to need it; a quick
#: answer goes straight to the next window, with nothing to talk over it.
_SLOW_MS = 1000


def _say_if_slow(host: Any, text: str) -> Callable[[], None]:
    """Say *text* if the work is still running in a second; returns the stopper."""
    try:
        import wx

        timer = wx.CallLater(_SLOW_MS, host._announce, text)
    except Exception:  # noqa: BLE001 - no event loop (tests): say nothing
        return lambda: None

    def _stop() -> None:
        if timer.IsRunning():
            timer.Stop()

    return _stop


def _say_after_focus(host: Any, text: str) -> None:
    """Said once the closing window's focus change has been spoken."""
    try:
        import wx

        wx.CallAfter(host._announce, text)
    except Exception:  # noqa: BLE001 - no wx: say it now
        host._announce(text)


def open_audiobook_collections(host: Any, store: CollectionStore) -> None:
    """The whole command. Never raises into the menu."""
    safe_mode = bool(getattr(host, "_safe_mode", False))
    if safe_mode:
        host._announce("Audiobook collections are off in Safe Mode.")
        return
    tasks = getattr(host, "_task_manager", None)
    if tasks is None:
        host._announce("The audiobook collections could not be opened. Try again later.")
        return

    def _index_ready(_op: str, index: CollectionIndex) -> None:
        stop()
        if not _active(host):
            return
        chosen = choose_collection(host, index)
        if chosen is not None:
            _read_collection(host, store, chosen)

    def _index_failed(_op: str, error: BaseException) -> None:
        stop()
        if _active(host):
            host._announce(f"The audiobook collections could not be read.{_TRY_AGAIN}")

    stop = _say_if_slow(host, "Reading the audiobook collections...")
    try:
        tasks.submit(
            "audiobook-collections-index",
            lambda **_kwargs: collections_core.load_index(safe_mode=safe_mode),
            on_success=_index_ready,
            on_failure=_index_failed,
        )
    except RuntimeError as error:
        _index_failed("", error)


def _read_collection(host: Any, store: CollectionStore, chosen: AudiobookCollection) -> None:
    safe_mode = bool(getattr(host, "_safe_mode", False))

    def _ready(_op: str, collection: CollectionFile) -> None:
        stop()
        if _active(host):
            offer_collection(host, store, collection)

    def _failed(_op: str, error: BaseException) -> None:
        stop()
        if _active(host):
            host._announce(f"{chosen.title} could not be read.{_TRY_AGAIN}")

    stop = _say_if_slow(host, f"Reading {chosen.title}...")
    try:
        host._task_manager.submit(
            "audiobook-collection-file",
            lambda **_kwargs: collections_core.load_collection(chosen, safe_mode=safe_mode),
            on_success=_ready,
            on_failure=_failed,
        )
    except RuntimeError as error:
        _failed("", error)


def offer_collection(host: Any, store: CollectionStore, collection: CollectionFile) -> None:
    """Plan, ask, add, and say what happened."""
    chosen = collection.collection
    try:
        plan = store.plan(collection.opml_text)
    except Exception:  # noqa: BLE001 - said, never raised into the menu
        host._announce("Your podcast list could not be read. Try again.")
        return
    if not plan.new:
        host._announce(collections_core.nothing_new_line(chosen, plan))
        return
    question = collections_core.confirm_question(chosen, plan)
    if collection.from_cache:
        question += " This is the copy saved earlier."
    if not confirm_adding(host, question):
        return

    def _done(added: int, already: int) -> None:
        if _active(host):
            _say_after_focus(host, collections_core.outcome_line(chosen, added, already))

    def _failed(error: BaseException) -> None:
        if _active(host):
            _say_after_focus(host, "The audiobooks could not be added. Try again.")

    store.add(plan, _done, _failed)


# -- the two stores -------------------------------------------------------------


class OpenLibraryStore:
    """Quill Cast: the library its window holds, saved the way the window saves."""

    def __init__(self, host: Any) -> None:
        self._host = host

    def plan(self, opml_text: str) -> ImportPlan:
        return collections_core.plan_collection(self._host._podcast_library, opml_text)

    def add(
        self,
        plan: ImportPlan,
        done: Callable[[int, int], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        host = self._host
        try:
            added = collections_core.add_planned(host._podcast_library, plan)
            host._save_podcast_library()
        except Exception as error:  # noqa: BLE001 - said, never raised into the menu
            failed(error)
            return
        done(len(added), len(plan.duplicates_in_library))
        if added:
            # Read the new books' chapters now, quietly; one sentence when done.
            from quill.ui.podcasts.new_feed_check import start_new_feed_check

            start_new_feed_check(
                host,
                [show.id for show in added],
                action="Audiobook feeds",
                after_import=True,
                quiet=True,
            )


class SharedFileStore:
    """Quill Radio: the podcast library file Radio and Cast share."""

    def __init__(self, host: Any) -> None:
        self._host = host

    @staticmethod
    def _load() -> Any:
        from quill.core.paths import app_data_dir
        from quill.core.podcasts.subscriptions import load_library

        return load_library(app_data_dir(), strict=True)

    def plan(self, opml_text: str) -> ImportPlan:
        return collections_core.plan_collection(self._load(), opml_text)

    def add(
        self,
        plan: ImportPlan,
        done: Callable[[int, int], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        from quill.core.paths import app_data_dir
        from quill.core.podcasts.subscriptions import PodcastLibraryReadError, save_library

        def _work(**_kwargs: Any) -> tuple[int, int]:
            # Cast may have saved while the question was open: read the file
            # fresh, add (the plan skips anything now followed), save, and if
            # another writer won the save, do it once more.
            for attempt in range(2):
                library = self._load()
                attempt_plan = ImportPlan(new=list(plan.new), folders=list(plan.folders))
                added = collections_core.add_planned(library, attempt_plan)
                already = len(plan.duplicates_in_library) + len(attempt_plan.duplicates_in_library)
                if not added:
                    return 0, already
                try:
                    save_library(app_data_dir(), library)
                except PodcastLibraryReadError:
                    if attempt:
                        raise
                else:
                    return len(added), already
            return 0, len(plan.duplicates_in_library)

        try:
            self._host._task_manager.submit(
                "audiobook-collection-save",
                _work,
                on_success=lambda _op, result: done(*result),
                on_failure=lambda _op, error: failed(error),
            )
        except RuntimeError as error:
            failed(error)


__all__ = [
    "COMMAND_ID",
    "COMMAND_TITLE",
    "MENU_LABEL",
    "CollectionStore",
    "OpenLibraryStore",
    "SharedFileStore",
    "choose_collection",
    "confirm_adding",
    "offer_collection",
    "open_audiobook_collections",
]
