"""Edit the current Cast place's count and position announcements."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import place_views, places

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
        finished = wx.CheckBox(dialog, label="Show &finished episodes")
        finished.SetValue(initial.finished)
        finished.SetHelpText("Include played episodes when the place includes them.")
        for control in (counts, positions, finished):
            sizer.Add(control, 0, wx.ALL, 10)
        sizer.Add(wx.StaticText(dialog, label="&Sort episodes:"), 0, wx.LEFT | wx.RIGHT, 10)
        sort = wx.Choice(
            dialog,
            choices=[
                "Library default",
                "Newest first",
                "Oldest first",
                "Title A to Z",
                "Title Z to A",
                "Longest first",
                "Shortest first",
                "Unplayed first",
                "Season and episode",
            ],
        )
        sort.SetName("Sort episodes")
        sort.SetSelection(place_views.SORTS.index(initial.sort))
        sort.SetHelpText("Choose how episodes in this place are sorted.")
        sizer.Add(sort, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(wx.StaticText(dialog, label="&Grouping:"), 0, wx.LEFT | wx.RIGHT, 10)
        group = wx.Choice(
            dialog,
            choices=[
                "Library default",
                "No grouping",
                "Group by show",
                "Group by folder",
                "Group by day",
            ],
        )
        group.SetName("Grouping")
        group.SetSelection(place_views.GROUPS.index(initial.grouping))
        group.SetHelpText(
            "Choose whether episodes are grouped by show, folder, or publication day."
        )
        sizer.Add(group, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(wx.StaticText(dialog, label="Published &date:"), 0, wx.LEFT | wx.RIGHT, 10)
        date = wx.Choice(dialog, choices=["Default", "Short or relative", "Long date"])
        date.SetName("Published date wording")
        date.SetSelection(place_views.DATE_STYLES.index(initial.date_style))
        date.SetHelpText("Choose the spoken and displayed publication date wording.")
        sizer.Add(date, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(wx.StaticText(dialog, label="&Length wording:"), 0, wx.LEFT | wx.RIGHT, 10)
        duration = wx.Choice(dialog, choices=["Default", "Short timecode", "Long words"])
        duration.SetName("Duration wording")
        duration.SetSelection(place_views.DURATION_STYLES.index(initial.duration_style))
        duration.SetHelpText("Choose a timecode or words for the episode duration.")
        sizer.Add(duration, 0, wx.EXPAND | wx.ALL, 10)
        if scope == "queue" or places.place(scope, library).kind != places.KIND_EPISODES:
            for control in (sort, group, finished):
                control.Disable()
        sizer.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 10)
        dialog.SetSizerAndFit(sizer)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        counts.SetFocus()
        if show_modal_dialog(dialog, TITLE) != wx.ID_OK:
            return
        changed = place_views.PlaceView(
            counts.GetValue(),
            positions.GetValue(),
            place_views.SORTS[sort.GetSelection()],
            place_views.GROUPS[group.GetSelection()],
            finished.GetValue(),
            place_views.DATE_STYLES[date.GetSelection()],
            place_views.DURATION_STYLES[duration.GetSelection()],
        )
        if host._podcast_library is not library or host._current_place != scope:
            raise ValueError("The place changed. Open its view details again.")
        if changed == initial:
            return
        place_views.save(library, scope, changed)
        host._save_podcast_library(refresh_now=True)
        host._refresh_place_counts()
        host._content.set_heading(host._place_heading(scope))
        host._announce("View details saved.")
    finally:
        dialog.Destroy()
        if previous_focus is not None:
            previous_focus.SetFocus()


def configure_columns(host: Any) -> None:
    from quill.core.podcasts.list_columns import EPISODES
    from quill.ui.media.list_columns_dialog import ListColumnsDialog
    from quill.ui.media.list_columns_view import layouts_for

    library = host._podcast_library
    scope = host._current_place
    if not scope or not host._content_is_list() or host._list_kind != "episodes":
        raise ValueError("Open an episode list in a place first.")
    initial = place_views.columns(library, scope, layouts_for("cast"))
    answer = ListColumnsDialog(
        host.frame,
        layouts=initial,
        surface_labels=[(EPISODES.id, "Episodes")],
        announce_cb=host._announce,
        title="Place Columns",
    ).show()
    if answer is None:
        return
    if host._podcast_library is not library or host._current_place != scope:
        raise ValueError("The place changed. Open its columns again.")
    if answer.to_dict()[EPISODES.id] == initial.to_dict()[EPISODES.id]:
        return
    place_views.save_columns(library, scope, answer)
    host._save_podcast_library(refresh_now=True)
    host._announce("Place columns saved.")


def configure_speech(host: Any, *, use_columns: bool = False) -> None:
    from quill.core.podcasts.list_columns import EPISODES
    from quill.ui.media.list_columns_dialog import ListColumnsDialog
    from quill.ui.media.list_columns_view import layouts_for

    library = host._podcast_library
    scope = host._current_place
    if not scope or not host._content_is_list() or host._list_kind != "episodes":
        raise ValueError("Open an episode list in a place first.")
    if use_columns:
        place_views.save_speech(library, scope, None)
        host._save_podcast_library(refresh_now=True)
        host._announce("Rows now follow the column order.")
        return
    if not getattr(host, "_cast_speech_supported", False):
        raise ValueError(
            "Independent row speech is unavailable in this build. Use Place Columns instead."
        )
    default = place_views.columns(library, scope, layouts_for("cast"))
    initial = place_views.speech_layout(library, scope, default)
    answer = ListColumnsDialog(
        host.frame,
        layouts=initial,
        surface_labels=[(EPISODES.id, "Spoken row")],
        announce_cb=host._announce,
        title="Place Row Speech",
    ).show()
    if answer is None:
        return
    if host._podcast_library is not library or host._current_place != scope:
        raise ValueError("The place changed. Open its row speech again.")
    place_views.save_speech(library, scope, answer)
    host._save_podcast_library(refresh_now=True)
    host._announce("Independent row speech saved.")
