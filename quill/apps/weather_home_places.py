"""Saved place commands for the Quill Weather home window."""

from __future__ import annotations


class WeatherHomePlacesMixin:
    def home_make_primary(self) -> None:
        """Places > Make This the Primary Place: the one Quick Weather follows."""
        from quill.core.weather import locations as loc_store

        location = self._home_location()
        if location is None:
            self._home_say_no_place()
            return
        store = self._home_store()
        primary = store.primary()
        if primary is not None and primary.id == location.id:
            self._announce(f"{location.label} is already your primary place.")  # type: ignore[attr-defined]
            return
        store.set_primary(location.id)
        try:
            loc_store.save_locations(self._weather_data_dir(), store)  # type: ignore[attr-defined]
        except OSError:
            self._announce("The primary place could not be saved.")  # type: ignore[attr-defined]
            return
        self._home_rebuild_place_rows()
        self._announce(  # type: ignore[attr-defined]
            f"{location.label} is now your primary place. Quick Weather follows it."
        )

    def home_move_place(self, step: int) -> None:
        """Move the selected place within the saved order and keep it selected."""
        from quill.core.weather import locations as loc_store

        location = self._home_location()
        if location is None:
            self._home_say_no_place()
            return
        store = self._home_store()
        if not store.move(location.id, delta=step):
            edge = "first" if step < 0 else "last"
            self._announce(f"{location.label} is already {edge} in your saved places.")  # type: ignore[attr-defined]
            return
        try:
            loc_store.save_locations(self._weather_data_dir(), store)  # type: ignore[attr-defined]
        except OSError:
            self._announce("The new place order could not be saved.")  # type: ignore[attr-defined]
            return
        self._home_reload_places()
        position = self._home_choice.GetSelection() + 1
        self._announce(f"{location.label} is now place {position} of {len(self._home_places)}.")  # type: ignore[attr-defined]

    def home_remove_place(self) -> None:
        """Delete in the Location box, or Places > Remove This Place: asks first."""
        import wx

        from quill.core.weather import locations as loc_store
        from quill.ui.weather import center_follow as follow

        location = self._home_location()
        if location is None:
            self._announce("There is no place to remove.")  # type: ignore[attr-defined]
            return
        had_focus = wx.Window.FindFocus() in (self._home_choice, self._home_report)
        if not follow.confirm_remove(wx, self.frame, location.label, self._announce):  # type: ignore[attr-defined]
            return
        store = self._home_store()
        store.remove(location.id)
        loc_store.save_locations(self._weather_data_dir(), store)  # type: ignore[attr-defined]
        self._home_request += 1  # a fetch still coming for it must not refill the box
        self._home_reload_places()
        if self._home_places:
            self._announce(f"Removed {location.label}.")  # type: ignore[attr-defined]
            self.home_refresh(say_place=False)
        else:
            self._announce(f"Removed {location.label}.")  # type: ignore[attr-defined]
            self._refresh_statusbar()  # type: ignore[attr-defined]
            if had_focus:  # the box it was in is hidden now: the Getting started line
                self._focus_initial_control()  # type: ignore[attr-defined]
