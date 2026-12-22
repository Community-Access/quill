"""Shared Radio result-view actions; they never change a station or favorite."""

from __future__ import annotations

from dataclasses import replace

from quill.core.arrange_presentation import NamedView
from quill.core.radio.arrange_station import station_view_key


def arrange_action(host, verb: str) -> None:
    import wx

    store = host._favorites
    if store.read_failed:
        host._announce("Station preferences must load first.")
        return
    before = store.station_views
    views = before
    view = views.active
    station = host._selected_station()
    if verb in ("pin", "hide", "name"):
        key = station_view_key(station) if station is not None else ""
        if not key or sum(station_view_key(s) == key for s in host._all_results) != 1:
            host._announce("Select one station with a unique identity.")
            return
        if verb == "pin":
            view = replace(view, presentation=view.presentation.toggle_pin(key))
        elif verb == "hide":
            view = replace(
                view,
                presentation=view.presentation.set_hidden(key, key not in view.presentation.hidden),
            )
        else:
            with wx.TextEntryDialog(
                host._win,
                "Name in this view (blank restores original):",
                "Station Display Name",
                value=dict(view.names).get(key, station.display_name),
            ) as dialog:
                if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                    return
                name = dialog.GetValue()
            if host._selected_station() is not station:
                host._announce("The station results changed. Try again.")
                return
            view = view.rename(key, name)
        views = replace(views, active=view)
    elif verb == "show":
        views = replace(views, active=replace(view, show_hidden=not view.show_hidden))
    elif verb == "reset":
        views = replace(views, active=NamedView())
    elif verb == "save":
        with wx.TextEntryDialog(host._win, "Name this station view:", "Save View") as dialog:
            if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            name = dialog.GetValue().strip()
        if not name:
            return
        if any(key.casefold() == name.casefold() for key, _ in views.saved):
            with wx.MessageDialog(
                host._win,
                "Replace this saved view?",
                "Replace View",
                style=wx.YES_NO | wx.NO_DEFAULT,
            ) as dialog:
                if dialog.ShowModal() != wx.ID_YES:  # dialog_button_contract: exempt
                    return
        views = views.save(name)
    elif verb == "switch":
        names = [name for name, _ in views.saved]
        if not names:
            host._announce("No saved views yet.")
            return
        with wx.SingleChoiceDialog(host._win, "Choose a view:", "Switch View", names) as dialog:
            if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            index = dialog.GetSelection()
        if not 0 <= index < len(names):
            return
        views = views.restore(names[index])
    valid = getattr(host, "_arrange_valid", None)
    if (
        host._favorites is not store
        or store.station_views != before
        or (callable(valid) and not valid())
    ):
        host._announce("The station arrangement changed. Try again.")
        return
    host._results_keep = host._selected_key()
    store.station_views = views
    host._on_favorites_changed()
    host._render_results()
    host._announce("Station view updated.")
