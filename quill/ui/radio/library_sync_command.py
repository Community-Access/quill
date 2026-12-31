"""Review an explicitly selected public Radio library category, then sync it."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.quillville.restore_at_launch import join_names, open_family_apps
from quill.core.storage import StoreUnreadableError
from quill.core.sync.radio_library_local import LocalReview, apply_local, finish, prepare
from quill.core.sync.radio_library_merge import read_devices
from quill.ui import modal_stack
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.read_only_text import add_reading_field, reading_field, size_window_for_reading
from quill.ui.surface_lifetime import surface_tasks, window_is_going

TITLE = "Sync Public Radio Library"
_CATEGORIES = (
    ("stations", "Public favorite stations and their folders, aliases and pins"),
    ("playlists", "Followed public playlists; sources only, no cached stations"),
    ("receiver_entries", "Saved public HTTPS receiver addresses"),
    ("receivers", "Named public HTTPS receiver frequency presets"),
    ("guarded_stations", "Saved public playlist stations; source and address, guarded play only"),
)


def _review(host: Any, review: LocalReview) -> bool:
    import wx

    dialog = wx.Dialog(
        modal_stack.parent_window(host),
        title=TITLE,
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    root = wx.BoxSizer(wx.VERTICAL)
    root.Add(wx.StaticText(dialog, label="&Review the sync:"), 0, wx.ALL, 8)
    content = [
        "Only names, addresses and settings shown here are shared. Anyone with access "
        "to the chosen folder can read them. Confirm they are public. No account credentials, "
        "playback history, recording files or receiver permissions are shared.",
        "",
        *(review.plan.conflicts or ()),
        *(review.plan.changes or ("No additions, removals or edits are proposed.",)),
        "",
        "Apply and publish these changes, or cancel and keep this computer as it is.",
    ]
    field = reading_field(dialog, "\n".join(content), name="Review the sync")
    field.SetHelpText(
        "Read each proposed change, including address, alias and folder. A conflict states "
        "which edit would win. Cancel to review the changes on the other device "
        "before trying again."
    )
    add_reading_field(root, field, border=8)
    row = wx.BoxSizer(wx.HORIZONTAL)
    row.AddStretchSpacer()
    apply = wx.Button(dialog, wx.ID_OK, label="&Apply and Sync")
    apply.SetHelpText("Apply this reviewed category to Radio and write the shared device file.")
    cancel = wx.Button(dialog, wx.ID_CANCEL, label="Cancel")
    cancel.SetHelpText("Make no changes to your library or the shared folder.")
    bind_close_button(dialog, cancel, modeless=False)
    cancel.SetDefault()
    row.Add(apply, 0, wx.ALL, 4)
    row.Add(cancel, 0, wx.ALL, 4)
    root.Add(row, 0, wx.EXPAND | wx.ALL, 4)
    dialog.SetSizerAndFit(root)
    size_window_for_reading(dialog)
    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
    field.SetFocus()
    try:
        return show_modal_dialog(dialog, TITLE) == wx.ID_OK
    finally:
        dialog.Destroy()


def _other_apps(host: Any) -> bool:
    apps = open_family_apps(exclude="radio")
    if apps:
        host._announce(f"Close {join_names(apps)} before syncing your Radio library.")
        return True
    return False


def _host_ready(host: Any) -> bool:
    window = getattr(host, "frame", None)
    return not getattr(host, "_closing_in_progress", False) and (
        window is None or not window_is_going(window)
    )


def sync_radio_library(host: Any) -> None:
    """Explicit only; choose a folder and one category on every pass."""
    import wx

    if not _host_ready(host):
        return
    if getattr(host, "_safe_mode", False):
        host._announce("Public library sync is unavailable in Safe Mode.")
        return
    if getattr(host, "_radio_library_sync_busy", False):
        host._announce("Radio library sync is already running.")
        return
    if _other_apps(host):
        return
    with wx.SingleChoiceDialog(
        modal_stack.parent_window(host),
        "Choose one category to share. Nothing is sent before review.",
        TITLE,
        [label for _, label in _CATEGORIES],
    ) as choose:
        if show_modal_dialog(choose, TITLE) != wx.ID_OK:
            return
        selection = choose.GetSelection()
        if not 0 <= selection < len(_CATEGORIES):
            return
        category = _CATEGORIES[selection][0]
    with wx.DirDialog(
        modal_stack.parent_window(host),
        "Choose a separate shared folder, such as a folder in OneDrive or Dropbox",
        style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
    ) as choose_folder:
        if show_modal_dialog(choose_folder, TITLE) != wx.ID_OK:
            return
        folder = Path(choose_folder.GetPath())
    if not _host_ready(host):
        return
    data_dir = app_data_dir()
    tasks = surface_tasks(host._task_manager, lambda: getattr(host, "frame", None))
    host._radio_library_sync_busy = True
    host._announce("Preparing the public library sync review.")

    def done(message: str) -> None:
        host._radio_library_sync_busy = False
        if _host_ready(host):
            host._announce(message)

    def preview_work(**_kwargs: Any) -> LocalReview:
        return prepare(data_dir, folder, category)

    def failed(_task: str, _error: BaseException) -> None:
        done("The library or sharing folder could not be checked. Nothing was synced.")

    def preview_ready(_task: str, review: LocalReview) -> None:
        if not _host_ready(host):
            host._radio_library_sync_busy = False
            return
        if not _review(host, review):
            done("Public library sync cancelled. Nothing was changed.")
            return
        if not _host_ready(host) or _other_apps(host):
            host._radio_library_sync_busy = False
            return

        def verify_remote(**_kwargs: Any) -> bool:
            return read_devices(review.folder) == review.plan.previous

        def verified(_id: str, same: bool) -> None:
            if not _host_ready(host):
                host._radio_library_sync_busy = False
                return
            if not same or app_data_dir() != data_dir:
                done("The library or sharing folder changed. Review again before syncing.")
                return
            if _other_apps(host):
                host._radio_library_sync_busy = False
                return
            try:
                updated = apply_local(
                    data_dir, review, live_favorites=host._radio_favorites, check_remote=False
                )
            except (OSError, ValueError, StoreUnreadableError):
                done("The local library could not be updated safely. No shared file was written.")
                return
            if updated is not None:
                # Preserve the actual live object used by existing browse windows.
                live = host._radio_favorites
                live.favorites[:] = updated.favorites
                live.folders[:] = updated.folders
                live.views, live.station_views = updated.views, updated.station_views
                host._reload_favorites_tree()

            def write_shared(**_kwargs: Any) -> None:
                finish(review)

            def publish_failed(_id: str, _error: BaseException) -> None:
                done(
                    "The approved local changes were kept, but the shared file was not "
                    "confirmed. Review Sync Public Radio Library again when the folder is ready."
                )

            tasks.submit(
                "radio-library-publish",
                write_shared,
                on_success=lambda _id, _result: done("Public Radio library synced."),
                on_failure=publish_failed,
                safe_to_cancel=False,
            )

        tasks.submit(
            "radio-library-recheck",
            verify_remote,
            on_success=verified,
            on_failure=failed,
        )

    tasks.submit(
        "radio-library-review",
        preview_work,
        on_success=preview_ready,
        on_failure=failed,
    )


def append_menu_item(host: Any, menu: Any, wx: Any) -> None:
    entry = wx.NewIdRef()
    menu.Append(entry, "S&ync Public Radio Library...\tCtrl+Alt+F12")
    host.frame.Bind(wx.EVT_MENU, lambda _event: sync_radio_library(host), id=entry)
    host._keep_menu_ids(entry)
