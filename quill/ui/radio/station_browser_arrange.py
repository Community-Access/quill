"""Extracted arrangement commands; the host owns state and widgets."""

from __future__ import annotations


class StationBrowserArrangeMixin:
    def _station_arrange_menu(self, event) -> None:
        import wx

        if not self._station_arrangement_enabled():
            return
        menu = wx.Menu()
        for label, verb in (
            ("Pin or Unpin in View", "pin"),
            ("Hide or Restore Station", "hide"),
            ("Show or Hide Hidden Stations", "show"),
            ("Station Display Name...", "name"),
            ("Save View...", "save"),
            ("Switch View...", "switch"),
            ("Reset View", "reset"),
        ):
            item = menu.Append(wx.ID_ANY, label)
            menu.Bind(
                wx.EVT_MENU, lambda _e, action=verb: self._station_arrange_action(action), item
            )
        target = event.GetEventObject() if event is not None else self._results
        target.PopupMenu(menu)
        menu.Destroy()

    def _station_arrange_action(self, verb: str) -> None:
        from quill.ui.radio.station_arrange_ui import arrange_action

        arrange_action(self, verb)
