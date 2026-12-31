"""Station-menu "Export Favorites to Playlist..." action for Quill Radio (#1249).

Thin wx wiring over :func:`quill.core.radio.playlist_export.export_m3u`: a Save
file dialog, writing the playlist text, and announcing the result. Kept out of
radio.py so that at-budget module stays lean (mirrors :mod:`backup_ui`).

The host ``frame`` provides the app-shell contract already used across the radio
UI: ``frame.frame`` (the wx.Frame), ``frame._announce``, ``frame._show_message_box``,
and ``frame._radio_favorites``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui import modal_stack


def export_favorites_to_playlist(frame: Any) -> None:
    """Write the listener's favorite stations to an M3U playlist they choose."""
    import wx

    from quill.core.radio.playlist_export import export_m3u, portable_favorites, skipped_streams
    from quill.core.storage import write_text_atomic

    store = frame._radio_favorites
    favorites = store.favorites_in_display_order()
    playable = portable_favorites(favorites)
    if not playable:
        frame._show_message_box(
            "No favorites have a portable public stream address to export.",
            "Export Favorites",
            wx.OK | wx.ICON_INFORMATION,
        )
        return

    with wx.FileDialog(
        modal_stack.parent_window(frame),
        "Export favorites to a playlist",
        defaultFile="quill-radio-favorites.m3u",
        wildcard="M3U playlist (*.m3u)|*.m3u|All files (*.*)|*.*",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    ) as file_dialog:
        if file_dialog.ShowModal() != wx.ID_OK:
            return
        destination = Path(file_dialog.GetPath())

    try:
        write_text_atomic(destination, export_m3u(playable))
    except OSError as exc:
        frame._announce(f"Could not write the playlist: {exc}.")
        return
    plural = "station" if len(playable) == 1 else "stations"
    from quill.core.action_feedback import written_result
    from quill.ui.outcome_report import report_outcome

    report_outcome(
        frame,
        "Export Playlist",
        written_result(f"Exported {len(playable)} {plural}", destination)
        + skipped_streams(len(favorites) - len(playable))
        + " Public addresses only; playback not verified.",
        path=destination,
    )


def export_victor_playlist(frame: Any) -> None:
    """Review Favorites and save selected station addresses as XSPF."""
    import wx

    from quill.core.radio.playlist_export import (
        export_xspf,
        portable_favorites,
        selected_victor_favorites,
        victor_export_rows,
    )
    from quill.core.storage import write_text_atomic
    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
    from quill.ui.outcome_report import report_outcome

    rows = victor_export_rows(frame._radio_favorites.favorites_in_display_order(), public_only=True)
    if not rows:
        frame._announce("There are no favorites to export.")
        return
    labels = [
        f"{row.favorite.display_label} -- "
        f"{'available' if row.available else 'excluded'}: {row.description}"
        for row in rows
    ]
    with wx.MultiChoiceDialog(
        modal_stack.parent_window(frame),
        "Select stations to export. Excluded entries cannot be exported. "
        "Addresses are not checked for playback or device compatibility.",
        "Export for Victor Reader Stream",
        labels,
    ) as dialog:
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        dialog.SetSelections([index for index, row in enumerate(rows) if row.available])
        if show_modal_dialog(dialog, "Export for Victor Reader Stream") != wx.ID_OK:
            return
        selected = portable_favorites(selected_victor_favorites(rows, dialog.GetSelections()))
    if not selected:
        frame._announce("No exportable stations were selected. No file was written.")
        return

    with wx.FileDialog(
        modal_stack.parent_window(frame),
        "Save Victor Internet Radio playlist",
        defaultFile="quill-radio-victor.xspf",
        wildcard="XSPF playlist (*.xspf)|*.xspf",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    ) as dialog:
        if show_modal_dialog(dialog, "Save Victor Internet Radio playlist") != wx.ID_OK:
            return
        destination = Path(dialog.GetPath())
    if destination.suffix.lower() != ".xspf":
        frame._announce("Use a filename ending in .xspf. No file was written.")
        return
    try:
        write_text_atomic(destination, export_xspf(selected, title=destination.stem))
    except OSError as exc:
        frame._announce(
            f"Could not write the playlist: {exc}. Check the destination and try again."
        )
        return
    count = len(selected)
    report_outcome(
        frame,
        "Export Victor playlist",
        f"Exported {count} {'station' if count == 1 else 'stations'} to {destination}. "
        "On the Stream, use the Online Services menu to import a custom playlist "
        "from the SD card. Playback and device compatibility have not been verified.",
        path=destination,
    )
