"""Quill Weather's home screen: the weather itself, for the place you choose.

The window used to open on three buttons -- Open Weather Center, Start/Stop
Monitoring, Add Location -- and the weather was one more window away. Now the
window *is* the report: a Location box of the saved places and one read-only
box that reads, line by line, the active alerts, the current conditions and
the forecasts (``ui/weather/report_text.py``). The verbs moved to the menu bar,
where every one of them shows its key.

Three decisions a listener will feel:

* **Switching places is instant and quiet.** Arrowing the Location box fetches
  off the UI thread; the screen reader already reads the place's name, so
  nothing more is said until the weather lands, and then only one short
  headline -- never the whole report. Ctrl+Page Down / Ctrl+Page Up and
  Alt+1..9 switch from anywhere, and say the place because nothing else will.
* **Looking is not choosing.** Viewing a place never moves the primary place
  (the one Quick Weather follows): Places > Make This the Primary Place does
  that, on purpose. Every saved place is watched for alerts either way.
* **The newest answer wins.** Only the latest request fills the box, so a slow
  answer for the place you arrowed past cannot replace the one you stopped on.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from quill.apps.weather_view import WeatherViewMixin
from quill.ui.dialog_contract import set_accessible_name

if TYPE_CHECKING:
    from quill.core.weather.models import WeatherReport

__all__ = ["MAX_PLACE_ROWS", "WeatherHomeMixin"]

#: Places with their own Alt+digit row in the Places menu (Ctrl+digit is the Window menu's).
MAX_PLACE_ROWS = 9

_SAFE_MODE_TEXT = (
    "Weather is a network service and is turned off in Safe Mode. "
    "Restart without Safe Mode to see the weather here."
)


class WeatherHomeMixin(WeatherViewMixin):
    """The home report on Quill Weather's frame, and its View menu. Host: ``WeatherAppFrame``."""

    frame: Any
    _safe_mode: bool
    _task_manager: Any

    # -- building ---------------------------------------------------------------

    def _build_home(self, panel: Any, root: Any) -> None:
        import wx

        from quill.ui.weather import home_views, reading_box
        from quill.ui.weather.center_auto_refresh import AutoRefresh

        self._home_row = wx.BoxSizer(wx.HORIZONTAL)
        self._home_place_label = wx.StaticText(panel, label="&Location:")
        self._home_row.Add(self._home_place_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._home_choice = wx.Choice(panel)
        set_accessible_name(self._home_choice, "Location")
        self._home_choice.SetHelpText(
            "Which saved place the report below is for. Arrow to another place "
            "and its weather loads at once; the primary place, the one Quick "
            "Weather follows, does not change. Ctrl+Page Down and Ctrl+Page Up "
            "switch places from anywhere in the window, and Delete removes the "
            "chosen place after asking."
        )
        self._home_row.Add(self._home_choice, 1, wx.EXPAND)
        root.Add(self._home_row, 0, wx.EXPAND | wx.ALL, 12)
        home_views.build(self, panel, root, wx)
        # A StaticText right before a read-only multi-line box is what names it
        # for a screen reader; the accessible name alone does not stick.
        self._home_report_label = wx.StaticText(panel, label="Weather &report:")
        root.Add(self._home_report_label, 0, wx.LEFT | wx.RIGHT, 12)
        self._home_report = wx.TextCtrl(panel, style=reading_box.style(wx))
        reading_box.fit(self._home_report)  # about 80 characters by 22 lines
        reading_box.size_window(self.frame)  # three quarters of the screen, centred
        set_accessible_name(self._home_report, "Weather report")
        self._home_report.SetHelpText(
            "Read the weather for the chosen place line by line. "
            "Show weather switches between current conditions and forecast views. "
            "Active alerts open separately. F5 refreshes the weather."
        )
        root.Add(self._home_report, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self._home_choice.Bind(wx.EVT_CHOICE, lambda _e: self._home_on_choice())
        self._home_choice.Bind(wx.EVT_KEY_DOWN, self._home_on_choice_key)
        self._home_auto = AutoRefresh(wx, self.frame, self._home_on_timer)
        self._home_places: list[Any] = []
        self._home_result: Any = None  # the last WeatherReport shown
        self._home_revision_previous: WeatherReport | None = None
        self._home_checked: datetime | None = None
        self._home_text_place = ""
        self._home_text_is_report = False
        self._home_alert_ids: tuple[str, ...] = ()
        self._home_request = 0
        self._home_reload_places(select_primary=True)

    # -- places -----------------------------------------------------------------

    def _home_store(self) -> Any:
        from quill.core.weather import locations as loc_store

        return loc_store.load_locations(self._weather_data_dir())  # type: ignore[attr-defined]

    def _home_settings(self) -> Any:
        from quill.core.weather import settings as settings_mod

        return settings_mod.load_settings(self._weather_data_dir())  # type: ignore[attr-defined]

    def _home_reload_places(self, *, select_primary: bool = False) -> bool:
        """Read the saved places again. True when the shown place changed."""
        from quill.ui.weather import center_follow as follow

        store = self._home_store()
        shown = self._home_location()
        self._home_places = list(store.locations)
        ids = [loc.id for loc in self._home_places]
        if select_primary or shown is None or shown.id not in ids:
            target = store.primary()
        else:
            target = next(loc for loc in self._home_places if loc.id == shown.id)
        index = ids.index(target.id) if target is not None else -1
        follow.sync_choice(self._home_choice, [loc.label for loc in self._home_places], index)
        has_places = bool(self._home_places)
        for ctrl in (self._home_place_label, self._home_choice):
            ctrl.Show(has_places)
        self._home_view_label.Show(has_places)
        self._home_view.Show(has_places)
        self._home_report_label.Show(has_places)
        self._home_report.Show(has_places)
        self._home_choice.GetParent().Layout()
        self._home_rebuild_place_rows()
        self._home_auto.restart(self._home_settings().refresh_minutes, has_places)
        refresh_status = getattr(self, "_refresh_weather_status_cells", None)
        if callable(refresh_status):
            refresh_status()
        changed = (shown.id if shown else None) != (target.id if target else None)
        if not has_places:
            self._home_result = None
        if changed:
            self._home_revision_previous = None
            self._home_weather_radio_pending = None
            self._home_alert_button.Hide()
            self._home_choice.GetParent().Layout()
        return changed

    def _home_location(self) -> Any:
        index = self._home_choice.GetSelection() if hasattr(self, "_home_choice") else -1
        places = getattr(self, "_home_places", [])
        return places[index] if 0 <= index < len(places) else None

    def _home_on_choice(self) -> None:
        """Arrowed in the Location box: the reader said the place, so only fetch."""
        self._home_rows_check()
        self.home_refresh(say_place=False)

    def _home_on_choice_key(self, event: Any) -> None:
        import wx

        if event.GetKeyCode() == wx.WXK_DELETE:
            self.home_remove_place()
        else:
            event.Skip()

    def home_show_place(self, index: int) -> None:
        """Alt+1..9 or a Places menu row: show that place, from anywhere."""
        if not self._home_places:
            self._home_say_no_place()
            return
        if not 0 <= index < len(self._home_places):
            self._announce(f"There is no place {index + 1}.")  # type: ignore[attr-defined]
            return
        self._home_choice.SetSelection(index)
        self._home_rows_check()
        import wx

        # In the Location box the reader says the new place itself.
        self.home_refresh(say_place=wx.Window.FindFocus() is not self._home_choice)

    def home_next_place(self, step: int = 1) -> None:
        """Ctrl+Page Down (step 1) / Ctrl+Page Up (step -1): the next saved place."""
        count = len(self._home_places)
        if count == 0:
            self._home_say_no_place()
            return
        if count == 1:
            self._announce(  # type: ignore[attr-defined]
                f"{self._home_places[0].label} is your only saved place."
            )
            return
        index = max(0, self._home_choice.GetSelection())
        self.home_show_place((index + step) % count)

    def _home_say_no_place(self) -> None:
        from quill.apps import weather_first_task

        self._announce(weather_first_task.line_text(self))  # type: ignore[attr-defined]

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

    # -- fetching ---------------------------------------------------------------

    def _home_on_timer(self) -> None:
        if self.frame.IsShown() and self._home_location() is not None:
            self.home_refresh(automatic=True)

    def home_refresh(self, *, automatic: bool = False, say_place: bool = True) -> None:
        """Fetch the shown place's weather off the UI thread (F5, a switch, the timer)."""
        location = self._home_location()
        if location is None:
            refresh_status = getattr(self, "_refresh_weather_status_cells", None)
            if callable(refresh_status):
                refresh_status()
            if not automatic:
                self._home_say_no_place()
            return
        if self._safe_mode:
            self._home_set_text(_SAFE_MODE_TEXT, place_id=location.id)
            refresh_status = getattr(self, "_refresh_weather_status_cells", None)
            if callable(refresh_status):
                refresh_status()
            return
        from quill.ui.weather import home_context, home_hazards, home_views

        view = home_views.selected_view(self)
        hazard_view = home_hazards.is_hazard(view)
        context_view = home_context.is_contextual(view)
        if context_view and not automatic:
            home_context.show(self, view, explicit=say_place)
            if say_place:
                return
        next_hour_view = view == "next_hour"
        if hazard_view and not automatic:
            home_hazards.select(self, view, force=say_place)
            if say_place:
                return
        if next_hour_view and not automatic:
            same_place = (
                self._home_result is not None and self._home_result.location.id == location.id
            )
            if same_place or say_place:
                home_views.render_next_hour(self, location, self._home_settings(), force=say_place)
                return
            home_views.update_alert_button(self, [])
            self._home_set_text(
                f"Getting next-hour precipitation for {location.label}...",
                place_id=location.id,
                is_report=True,
            )
        if not automatic and say_place:
            self._announce(f"Getting weather for {location.label}.")  # type: ignore[attr-defined]
        result_matches = (
            self._home_result is not None and self._home_result.location.id == location.id
        )
        text_has_result = (
            getattr(self, "_home_text_is_report", False)
            and getattr(self, "_home_text_place", "") == location.id
        )
        settings = self._home_settings()
        if result_matches and not text_has_result:
            self._home_redraw()
        elif not result_matches and not (next_hour_view or hazard_view or context_view):
            self._home_set_text(
                f"Getting weather for {location.label}...",
                place_id=location.id,
            )
        refresh_status = getattr(self, "_refresh_weather_status_cells", None)
        if callable(refresh_status):
            refresh_status()
        self._home_request += 1
        request = self._home_request
        data_dir = self._weather_data_dir()  # type: ignore[attr-defined]
        safe_mode = self._safe_mode

        def _work(**_kwargs: Any) -> object:
            from quill.core.weather import nws, report_extras

            try:
                return report_extras.fetch_report(location, settings, data_dir, safe_mode=safe_mode)
            except nws.WeatherError as exc:
                return exc

        def _ok(_op: str, result: object) -> None:
            import wx

            wx.CallAfter(self._home_landed, request, location, result, automatic)

        def _failed(_op: str, error: BaseException) -> None:
            import wx

            wx.CallAfter(self._home_landed, request, location, error, automatic)

        try:
            self._task_manager.submit("weather-home", _work, on_success=_ok, on_failure=_failed)
        except RuntimeError as error:  # the task manager is already shutting down
            self._home_landed(request, location, error, automatic)

    def _home_landed(self, request: int, location: Any, result: object, automatic: bool) -> None:
        """Show *result* if it answers the newest request; say one short sentence."""
        from quill.core.weather.models import WeatherReport
        from quill.ui.weather import report_text
        from quill.ui.weather.center_text import failed_status

        if request != self._home_request or not self._home_report:
            return  # a newer request is on its way (or the window is gone)
        if not isinstance(result, WeatherReport):
            shown = ""
            if self._home_result is not None:
                shown = self._home_result.location.label
            import re

            # The error's code is for a bug report, not for the ear.
            why = re.sub(r"\[QUILL-[A-Z0-9-]+\]\s*", "", str(result) or "it did not answer")
            said = failed_status(
                why, checked=self._home_checked, shown_place=shown, place=location.label
            ).replace("Refresh (Alt+R)", "Refresh (F5)")
            if self._home_result is None or self._home_result.location.id != location.id:
                # The box shows this sentence, not an earlier reading: say no such thing.
                said = failed_status(
                    why, checked=None, shown_place="", place=location.label
                ).replace("Refresh (Alt+R)", "Refresh (F5)")
                from quill.ui.weather import home_context, home_hazards, home_views

                view = home_views.selected_view(self)
                if view == "next_hour":
                    if not automatic:
                        home_views.render_next_hour(self, location, self._home_settings())
                elif not (home_hazards.is_hazard(view) or home_context.is_contextual(view)):
                    self._home_set_text(said, place_id=location.id)
            if not automatic:
                self._announce(said)  # type: ignore[attr-defined]
            refresh_status = getattr(self, "_refresh_weather_status_cells", None)
            if callable(refresh_status):
                refresh_status()
            return
        settings = self._home_settings()
        from quill.ui.weather import home_views

        home_views.record_alert_revision(self, result)
        self._home_result = result
        self._home_checked = datetime.now(UTC)
        previous_alert_ids = self._home_alert_ids
        self._home_redraw()
        if not automatic:
            from quill.ui.weather import home_views

            if home_views.selected_view(self) == "next_hour":
                home_views.render_next_hour(self, location, settings)
        alerts_changed = self._home_alert_ids != previous_alert_ids
        if not self.frame.IsShown():
            return  # in the tray the alert watch speaks, not the report
        if automatic and not (alerts_changed and self.frame.IsActive()):
            return  # quiet, and never over another window (Weather Center, Settings)
        if settings.announce_alert_count_on_open:
            self._announce(report_text.headline(location.label, result, settings))  # type: ignore[attr-defined]
        elif not automatic:
            self._announce("Updated.")  # type: ignore[attr-defined]  # F5 must end in something

    def _home_redraw(self, *, reset_caret: bool = False) -> None:
        """Show the current selection without moving focus out of its control."""
        from quill.ui.weather import home_views

        home_views.render(self, reset_caret=reset_caret)

    def _home_set_text(
        self, text: str, *, place_id: str = "", is_report: bool = False, reset_caret: bool = False
    ) -> None:
        box = self._home_report
        previous_place = self._home_text_place
        self._home_text_place = place_id
        self._home_text_is_report = is_report
        if not is_report:
            from quill.ui.weather import home_views

            home_views.update_alert_button(self, [])
        if box.GetValue() == text and not reset_caret:
            return
        same = bool(place_id) and place_id == previous_place and not reset_caret
        caret = box.GetInsertionPoint() if same else 0
        box.SetValue(text)
        caret = min(caret, box.GetLastPosition())
        box.SetInsertionPoint(caret)
        box.ShowPosition(caret)

    def _home_stale(self) -> bool:
        if self._home_result is None or self._home_checked is None:
            return True
        age = (datetime.now(UTC) - self._home_checked).total_seconds()
        return age >= self._home_settings().refresh_minutes * 60

    # -- the commands the menus and the palette reach ---------------------------

    def open_weather_center(self, *, focus_alerts: bool = False) -> None:
        """Weather Now selects current conditions; Active Alerts opens its own view."""
        from quill.ui.weather import home_views

        if not self.frame.IsShown() or self.frame.IsIconized():
            self._restore_from_tray()  # type: ignore[attr-defined]
        if self._home_location() is None:
            self._focus_initial_control()  # type: ignore[attr-defined]
            return
        if focus_alerts:
            home_views.open_alerts(self)
            return
        self._home_view.SetSelection(0)
        home_views.select_view(self)
        self._home_report.SetFocus()
        if self._home_stale():
            self.home_refresh(say_place=False)

    def weather_tropical_storms(self) -> None:
        """Retain the original command and chord, with a contextual report."""
        from quill.ui.weather.home_context import choose_context

        choose_context(self, "tropical")

    def open_weather_center_lists(self) -> None:
        """Places > Open in Weather Center: the same weather as lists with details."""
        from quill.ui.main_frame_weather import WeatherMixin

        WeatherMixin.open_weather_center(self)  # type: ignore[arg-type]

    def open_weather_add_location(self) -> None:
        from quill.ui.main_frame_weather import WeatherMixin

        before = len(self._home_places)
        WeatherMixin.open_weather_add_location(self)  # type: ignore[arg-type]
        self._home_reload_places()
        if len(self._home_places) > before:
            # Show the place just added: it is the one the listener came here for.
            self._home_choice.SetSelection(len(self._home_places) - 1)
            self._home_rows_check()
            self.home_refresh(say_place=False)
        self._refresh_statusbar()  # type: ignore[attr-defined]

    def open_weather_settings(self) -> None:
        from quill.core.weather import settings as settings_mod
        from quill.ui.weather.settings_dialog import WeatherSettingsDialog

        data_dir = self._weather_data_dir()  # type: ignore[attr-defined]
        saved = WeatherSettingsDialog(
            self.frame,
            settings=settings_mod.load_settings(data_dir),
            data_dir=data_dir,
            announce_cb=self._announce,  # type: ignore[attr-defined]
            app_options=True,
        ).show()
        if saved:
            self._home_auto.restart(self._home_settings().refresh_minutes, bool(self._home_places))
            self._sync_report_style_item()  # Report style is on View too
            self._home_redraw()

    def _home_on_activate(self) -> None:
        """The window came to the front: places may have changed elsewhere."""
        if self._home_reload_places():
            self.home_refresh(say_place=False)
        elif self._home_location() is not None and self._home_stale():
            self.home_refresh(automatic=True)

    def _home_start(self) -> None:
        """At launch: fetch the shown place, so the report is there when read."""
        if self._home_location() is None:
            return
        if self._safe_mode:
            self._home_set_text(_SAFE_MODE_TEXT, place_id=self._home_location().id)
            return
        self.home_refresh(automatic=not self.frame.IsShown(), say_place=False)

    # -- the Places menu --------------------------------------------------------

    def _home_relabel_weather_menu(self, menu_bar: Any) -> None:
        """Weather Now selects a pane instead of opening a second window."""
        for title in ("Weather Now...",):
            item_id = menu_bar.FindMenuItem("Weather", title)
            item = menu_bar.FindItemById(item_id) if item_id != -1 else None
            if item is not None:
                item.SetItemLabel(item.GetItemLabel().replace("...", "", 1))

    def _append_places_menu(self, menu_bar: Any) -> None:
        """The &Places menu: switch, refresh, make primary, remove, Weather Center."""
        import wx

        menu = wx.Menu()
        self._places_menu = menu
        self._place_row_ids = [wx.NewIdRef() for _ in range(MAX_PLACE_ROWS)]
        fixed = [
            ("&Next Place\tCtrl+PgDn", lambda: self.home_next_place(1)),
            ("P&revious Place\tCtrl+PgUp", lambda: self.home_next_place(-1)),
            (None, None),
            ("Re&fresh\tF5", lambda: self.home_refresh(say_place=True)),
            ("Make This the &Primary Place\tCtrl+Alt+Shift+Home", self.home_make_primary),
            ("Move This Place &Earlier", lambda: self.home_move_place(-1)),
            ("Move This Place &Later", lambda: self.home_move_place(1)),
            ("Re&move This Place...\tCtrl+Shift+Del", self.home_remove_place),
            (None, None),
            ("Open in Weather &Center...\tCtrl+Shift+C", self.open_weather_center_lists),
        ]
        self._places_fixed: list[tuple[Any, str]] = []
        for label, handler in fixed:
            if label is None:
                self._places_fixed.append((None, ""))
                continue
            item_id = wx.NewIdRef()
            self.frame.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
            self._places_fixed.append((item_id, label))
        for number, item_id in enumerate(self._place_row_ids):
            self.frame.Bind(wx.EVT_MENU, lambda _e, n=number: self.home_show_place(n), id=item_id)
        self._keep_menu_ids(  # type: ignore[attr-defined]
            *self._place_row_ids, *(i for i, _ in self._places_fixed if i is not None)
        )
        menu_bar.Append(menu, "&Places")

    def _home_rebuild_place_rows(self) -> None:
        """Lay the Places menu out again: the fixed commands, then a row per place."""
        menu = getattr(self, "_places_menu", None)
        if menu is None:
            return
        for item in list(menu.GetMenuItems()):
            menu.Delete(item)
        for item_id, label in self._places_fixed:
            if item_id is None:
                menu.AppendSeparator()
            else:
                menu.Append(item_id, label)
        places = getattr(self, "_home_places", [])[:MAX_PLACE_ROWS]
        if places:
            menu.AppendSeparator()
        primary = self._home_store().primary() if places else None
        for number, (item_id, place) in enumerate(zip(self._place_row_ids, places, strict=False)):
            note = " (primary)" if primary is not None and primary.id == place.id else ""
            label = f"&{number + 1} {place.label.replace('&', '&&')}{note}\tAlt+{number + 1}"
            menu.AppendCheckItem(item_id, label)
        self._home_rows_check()

    def _home_rows_check(self) -> None:
        """Mark the row of the place showing, and only that one (none past nine)."""
        menu = getattr(self, "_places_menu", None)
        if menu is None:
            return
        index = self._home_choice.GetSelection()
        for number, item_id in enumerate(self._place_row_ids):
            item = menu.FindItemById(item_id)
            if item is not None:
                item.Check(number == index)
