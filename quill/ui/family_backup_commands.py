"""Back Up Family Settings and Restore Family Settings, from any app's own first menu.

A listener who moved to a new computer did not know how to bring Quill Radio's
schedules and settings along (2026-12). The commands existed only in
QuillVille's Tools menu, and QuillVille is optional, so most people never meet
them. Every QUILL app now carries the same two rows in its File menu (Radio's
Station menu, Cast's Podcasts menu and Studio's Studio menu, which are those
apps' File menus).

**The family's settings, not the one app's.** Every app writes the same file
QuillVille does (:mod:`quill.core.quillville.backup`): the settings of every
QUILL app on this computer, in one ordinary zip. Somebody moving computers wants
all of it, cannot be expected to know which app keeps which file (Radio's
settings live in the same ``settings.json`` as QUILL's), and should not have to
repeat the job in six apps; and one kind of file means a backup made in any app,
or in QuillVille, restores in any other.

**Restore asks first and writes nothing until Yes.** It names the apps whose
settings the backup changes, stops while another QUILL app is open, and asks.
Because the app asking is itself open, Yes makes the restore ready rather than
writing it (:mod:`quill.core.quillville.restore_at_launch`): it is written the
next time a QUILL app starts with no other open, and that launch says what it
restored.

Every window here is the system's own (the file chooser and message boxes),
shown through the hardened modal path; the outcome of a backup is announced
through the host's own announcer, which brailles what it speaks (GATE-BRAILLE),
and the restore's instructions are a message box, which the screen reader
reads by itself (GATE-13).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

__all__ = [
    "BACKUP_TITLE",
    "RESTORE_TITLE",
    "append_family_backup_rows",
    "back_up_family_settings",
    "family_backup_handlers",
    "hold_running_marker",
    "restore_family_settings",
]

BACKUP_TITLE = "Back Up Family Settings"
RESTORE_TITLE = "Restore Family Settings"
_WILDCARD = "Family settings backups (*.zip)|*.zip"

ShowModal = Callable[[Any, str], int]


def _modal(show_modal: ShowModal | None) -> ShowModal:
    return show_modal if show_modal is not None else show_modal_dialog


def _choose(parent: Any, title: str, *, save: bool, show_modal: ShowModal) -> Path | None:
    style = wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT if save else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
    default_name = f"QUILL family settings {datetime.now().date().isoformat()}.zip" if save else ""
    dialog = wx.FileDialog(
        parent, message=title, defaultFile=default_name, wildcard=_WILDCARD, style=style
    )
    try:
        if show_modal(dialog, title) != wx.ID_OK:
            return None
        return Path(dialog.GetPath())
    finally:
        dialog.Destroy()


def _message(
    parent: Any, text: str, title: str, *, show_modal: ShowModal, question: bool = False
) -> int:
    """A message box (or a Yes/No question, No the default) on the modal path."""
    style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING if question else wx.OK | wx.ICON_INFORMATION
    dialog = wx.MessageDialog(parent, text, title, style)
    try:
        if question:
            apply_modal_ids(dialog, affirmative_id=wx.ID_YES, escape_id=wx.ID_NO)
        else:
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        return int(show_modal(dialog, title))
    finally:
        dialog.Destroy()


def back_up_family_settings(
    parent: Any,
    *,
    announce: Callable[[str], None],
    show_modal: ShowModal | None = None,
    sources: Any = None,
) -> Any:
    """File > Back Up Family Settings: choose where, write the zip, say what went in.

    Returns the :class:`~quill.core.quillville.backup.BackupResult`, or None when
    the person cancelled. The files are small settings files, so this runs where
    it is asked, behind a busy cursor, rather than as a background task. When
    something large was left out, or there are accounts to sign in to again on
    the new computer, the summary is a message box rather than an announcement.
    """
    modal = _modal(show_modal)
    target = _choose(parent, BACKUP_TITLE, save=True, show_modal=modal)
    if target is None:
        return None
    if target.suffix.lower() != ".zip":
        target = target.with_name(target.name + ".zip")
    from quill.core.quillville.backup import backup_family_settings

    with wx.BusyCursor():
        result = backup_family_settings(
            target, stamped=datetime.now().isoformat(timespec="seconds"), sources=sources
        )
    if result.ok and (result.left_out or result.sign_in_again):
        # Folders to copy by hand and accounts to sign in to are a list to read
        # and come back to, not one breath of speech: a message box, which the
        # screen reader reads by itself (GATE-13), and nothing announced over it.
        _message(parent, result.message, BACKUP_TITLE, show_modal=modal)
    else:
        announce(result.message)
    return result


def restore_family_settings(
    parent: Any,
    *,
    app_key: str,
    app_name: str,
    show_modal: ShowModal | None = None,
    open_apps: Callable[[], list[str]] | None = None,
    stage_folder: Path | None = None,
) -> Any:
    """File > Restore Family Settings: which apps, the others closed, Yes, then ready.

    Returns the :class:`~quill.core.quillville.restore_at_launch.PendingRestore`
    made ready, or None when nothing was (cancelled, not a backup, another app
    open, or No). Nothing in any data folder is written here.
    """
    from quill.core.quillville.backup import sign_in_sentence
    from quill.core.quillville.restore_at_launch import (
        join_names,
        open_family_apps,
        ready_message,
        review_restore_source,
        stage_restore,
    )

    modal = _modal(show_modal)
    source = _choose(parent, RESTORE_TITLE, save=False, show_modal=modal)
    if source is None:
        return None
    approved = review_restore_source(source)
    if approved is None:
        _message(
            parent,
            f"{source.name} is not a QUILL family settings backup, or it holds no settings "
            "this version can restore. Nothing was changed.",
            RESTORE_TITLE,
            show_modal=modal,
        )
        return None
    open_now = open_apps() if open_apps is not None else open_family_apps(exclude=app_key)
    if open_now:
        _message(
            parent,
            f"Close {join_names(open_now)} first, then restore. An app that is open "
            "writes its own settings back when it closes, over the restored ones. "
            "Nothing was changed.",
            RESTORE_TITLE,
            show_modal=modal,
        )
        return None
    names = [name for _key, name in approved.contents.apps]
    question = (
        f"This backup has the settings of {join_names(names)}. Restoring replaces "
        "their settings on this computer with the backup's.\n\n"
        "Nothing is written yet. If you choose Yes, close "
        f"{app_name}, and any other QUILL app that is open; the settings are put back "
        "the next time a QUILL app starts while no other QUILL app is open.\n\n"
        f"{sign_in_sentence(approved.contents.sign_in_again)}\n\nRestore these settings?"
    )
    if _message(parent, question, RESTORE_TITLE, show_modal=modal, question=True) != wx.ID_YES:
        return None
    pending = stage_restore(source, folder=stage_folder, approved=approved)
    if pending is None:
        _message(
            parent,
            "The restore could not be made ready, so nothing was changed. Try again, "
            "or use Restore Family Settings in QuillVille's Tools menu.",
            RESTORE_TITLE,
            show_modal=modal,
        )
        return None
    _message(parent, ready_message(app_name, names), RESTORE_TITLE, show_modal=modal)
    return pending


def family_backup_handlers(
    parent: Any,
    *,
    app_key: str,
    app_name: str,
    announce: Callable[[str], None],
    show_modal: ShowModal | None = None,
) -> tuple[Callable[[], Any], Callable[[], Any]]:
    """``(back up, restore)`` for an app whose menu is built from a table of its own."""

    def back_up() -> Any:
        return back_up_family_settings(parent, announce=announce, show_modal=show_modal)

    def restore() -> Any:
        return restore_family_settings(
            parent, app_key=app_key, app_name=app_name, show_modal=show_modal
        )

    return back_up, restore


def hold_running_marker(app_key: str) -> Any:
    """The named mutex that says *app_key* is open. Keep what this returns until exit.

    For an app with no single-instance guard, so Restore can name it as open. It
    never stops a second copy from starting.
    """
    from quill.core.quillville.local import running_mutex_prefix

    return wx.SingleInstanceChecker(f"{running_mutex_prefix(app_key)}-{wx.GetUserId()}")


def append_family_backup_rows(
    host: Any,
    menu: Any,
    *,
    app_key: str,
    app_name: str,
    backup_label: str = "Back Up Family Settings...",
    restore_label: str = "Restore Family Settings...",
    backup_key: str = "Ctrl+Shift+F10",
    restore_key: str = "Ctrl+Shift+F11",
    from_keymap: bool = False,
) -> tuple[Any, Any]:
    """Append the two rows to *menu* for an app frame host and bind them.

    *host* is the family's app-shell contract: ``.frame``, ``._announce``,
    ``._show_modal_dialog`` and ``._keep_menu_ids`` (Quill Radio, QUILL Cast,
    QUILL Player). Each app passes labels whose access keys are free in its menu.
    *from_keymap* shows the keys bound now (``<app_key>.family_backup`` and
    ``<app_key>.family_restore`` in ``APP_KEYMAPS``) instead of the two given.
    """
    backup_id, restore_id = wx.NewIdRef(), wx.NewIdRef()
    backup_row, restore_row = f"{backup_label}\t{backup_key}", f"{restore_label}\t{restore_key}"
    if from_keymap:
        backup_row = host._menu_label(backup_label, f"{app_key}.family_backup")
        restore_row = host._menu_label(restore_label, f"{app_key}.family_restore")
    menu.Append(backup_id, backup_row)
    menu.Append(restore_id, restore_row)
    back_up, restore = family_backup_handlers(
        host.frame,
        app_key=app_key,
        app_name=app_name,
        # Looked up when the row is used, as every other menu row is.
        announce=lambda text: host._announce(text),
        show_modal=lambda *args, **kwargs: host._show_modal_dialog(*args, **kwargs),
    )
    host.frame.Bind(wx.EVT_MENU, lambda _e: back_up(), id=backup_id)
    host.frame.Bind(wx.EVT_MENU, lambda _e: restore(), id=restore_id)
    host._keep_menu_ids(backup_id, restore_id)
    return backup_id, restore_id
