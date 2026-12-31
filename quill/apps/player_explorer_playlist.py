"""Accessible, explicit new-playlist workflow for Explorer-selected audio."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.media import explorer_playlist_export as export


def save_selection(host: Any, items: list, skipped: int, complete: Any) -> None:
    """Never change the active queue; publish only after a new path is explicitly chosen."""
    import wx

    from quill.apps.player_explorer import _scan_task
    from quill.core.media.playlist_files import OPEN_WILDCARD, SAVE_WILDCARD
    from quill.ui.dialog_contract import _install_context_help

    if not items:
        host._announce(f"No supported local audio found. {skipped} left out. Nothing changed.")
        complete(host)
        return
    choices = ["Create a new playlist", "Copy an existing local playlist and add these items"]
    with wx.SingleChoiceDialog(  # dialog_button_contract: exempt
        host.frame,
        "Add the selected audio to which kind of new playlist? Existing files are never replaced.",
        "Add to Playlist",
        choices,
    ) as dialog:
        dialog.SetHelpText(
            "Choose a blank playlist or copy a local template. Cancel changes nothing."
        )
        _install_context_help(dialog)
        if dialog.ShowModal() != wx.ID_OK:
            complete(host)
            return
        copy = dialog.GetSelection() == 1
    template = None
    if copy:
        with wx.FileDialog(
            host.frame,
            "Choose the original playlist to copy",
            wildcard=OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            picker.SetHelpText("Choose a local playlist to copy. The original is never edited.")
            _install_context_help(picker)
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                complete(host)
                return
            template = Path(picker.GetPath())

    def fail(error: BaseException) -> None:
        if isinstance(error, InterruptedError):
            host._announce("Add to Playlist cancelled. Nothing changed.")
        elif isinstance(error, ValueError):
            host._announce(f"{error}. Nothing changed.")
        else:
            host._announce("Could not prepare the playlist. Nothing changed.")
        complete(host)

    def prepared(combined: list) -> None:
        with wx.FileDialog(
            host.frame,
            "Choose a NEW M3U8 playlist file. An existing file will not be replaced.",
            wildcard=SAVE_WILDCARD,
            style=wx.FD_SAVE,
        ) as picker:
            picker.SetHelpText("Choose a new .m3u8 file name. Existing files cannot be replaced.")
            _install_context_help(picker)
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                complete(host)
                return
            destination = Path(picker.GetPath())

        # Do not offer cancellation once the small exclusive write is committed:
        # otherwise a racing cancellation could report nothing changed after creation.
        def saved(_op: str, path: Path) -> None:
            host._announce(
                f"Created {path.name} with {len(combined)} items. "
                f"{skipped} selected items left out. "
                "Original files and the current queue are unchanged."
            )
            complete(host)

        def failed(_op: str, error: BaseException) -> None:
            if isinstance(error, FileExistsError):
                host._announce("That playlist already exists. No existing file was changed.")
                complete(host)
            else:
                fail(error)

        try:
            host._task_manager.submit(
                "player-explorer-save-playlist",
                lambda **_kw: export.create(destination, combined),
                on_success=saved,
                on_failure=failed,
                safe_to_cancel=False,
            )
        except RuntimeError as error:
            fail(error)

    _scan_task(host, lambda cancelled: export.prepare(items, template, cancelled), prepared, fail)
