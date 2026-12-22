"""Edit the current Cast place's count and position announcements."""
from __future__ import annotations

from typing import Any

from quill.core.podcasts import places, place_views

TITLE = "Place View Details"


def configure(host: Any) -> None:
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

    library = host._podcast_library
    scope = host._current_place
    if not scope or places.place(scope, library) is None:
        raise ValueError("Choose a place first.")
    initial = place_views.state(library, scope)
    previous_focus = wx.Window.FindFocus()
    dialog = wx.Dialog(host.frame, title=TITLE)
    try:
        sizer = wx.BoxSizer(wx.VERTICAL)
        counts = wx.CheckBox(dialog, label="Announce &counts")
        counts.SetValue(initial.counts)
        counts.SetHelpText("Include the current item count in this place's name.")
        positions = wx.CheckBox(dialog, label="Announce &positions after moving")
        positions.SetValue(initial.positions)
        positions.SetHelpText("Include the new row position when an Arrange move finishes.")
        for control in (counts, positions):
            sizer.Add(control, 0, wx.ALL, 10)
        sizer.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 10)
        dialog.SetSizerAndFit(sizer)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        counts.SetFocus()
        if show_modal_dialog(dialog, TITLE) != wx.ID_OK:
            return
        changed = place_views.PlaceView(counts.GetValue(), positions.GetValue())
        if host._podcast_library is not library or host._current_place != scope:
            raise ValueError("The place changed. Open its view details again.")
        if changed == initial:
            return
        place_views.save(library, scope, changed)
        host._save_podcast_library()
        host._refresh_place_counts()
        host._content.set_heading(host._place_heading(scope))
        host._announce("View details saved.")
    finally:
        dialog.Destroy()
        if previous_focus is not None:
            previous_focus.SetFocus()
