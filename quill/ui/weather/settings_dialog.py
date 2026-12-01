"""QUILL Weather settings dialog (PRD 13) -- the rich text-phase preferences:
units, Weather Now layout, alert filtering, refresh cadence, and Quick Weather
composition. Every control is native and labeled; OK normalizes and saves.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.weather.settings import (
    SEVERITY_FLOOR,
    TEMPERATURE_UNITS,
    WIND_UNITS,
    WeatherSettings,
)
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip, dip_size
from quill.ui.spin_value import spin_value

_SEVERITY_LABELS = {
    "all": "Show all alerts",
    "Minor": "Minor and above",
    "Moderate": "Moderate and above",
    "Severe": "Severe and above",
    "Extreme": "Extreme only",
}


#: What F1 says on each current-conditions check box in Settings.
DETAIL_HELP: dict[str, str] = {
    "show_feels_like": (
        "Include the feels-like temperature (heat index or wind chill) in Weather "
        "Now's current conditions. It appears only when the station reports one."
    ),
    "show_humidity": ("Include the relative humidity, as a percent, in current conditions."),
    "show_dew_point": (
        "Include the dew point in current conditions. The higher it is, the muggier the air feels."
    ),
    "show_wind": ("Include the wind direction, speed and any gusts in current conditions."),
    "show_cloud_cover": (
        "Include how much of the sky is covered by cloud, as a percent, in current conditions."
    ),
    "show_pressure": ("Include the barometric pressure in current conditions."),
    "show_visibility": ("Include how far you can see, in miles, in current conditions."),
    "show_precip_chance": ("Include today's chance of precipitation in current conditions."),
    "show_sunrise_sunset": ("Include today's sunrise and sunset times in current conditions."),
    "show_moon": (
        "Include the moon's phase, how much of it is lit, and moonrise and moonset in "
        "current conditions."
    ),
    "show_uv_index": ("Include today's ultraviolet index and how careful to be in the sun."),
    "show_air_quality": (
        "Include the air quality index and its category, such as Good or Unhealthy, "
        "in current conditions."
    ),
    "show_local_time": (
        "Start current conditions with the time where the weather is, the time where "
        "you are, and when the reading was checked."
    ),
    "show_rain_soon": (
        "Say when rain or snow is about to start at this place within the next few hours."
    ),
    "show_glance_ahead": (
        "Add a short summary of the next four hours: how the temperature, sky and "
        "rain chance are heading."
    ),
    "show_daylight_change": (
        "Say whether today has more or less daylight than yesterday, and by how much."
    ),
    "show_pollen": (
        "Include pollen counts. Pollen is available only for places in Europe; "
        "elsewhere this has no effect."
    ),
    "show_marine": (
        "Include sea conditions, such as wave height. Available only for coastal "
        "places that have marine data."
    ),
}


class WeatherSettingsDialog:
    def __init__(
        self,
        parent: object,
        *,
        settings: WeatherSettings,
        data_dir: Path,
        announce_cb: Callable[[str], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._settings = settings
        self._data_dir = data_dir
        self._announce = announce_cb or (lambda _m: None)
        self._saved = False

        self.dialog = wx.Dialog(
            parent, title="Weather Settings", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        # The ~35 controls scroll inside a panel, with Save and Cancel pinned
        # beneath it: on a small or high-DPI screen the buttons used to fall
        # off the bottom of an unscrollable dialog.
        outer = wx.BoxSizer(wx.VERTICAL)
        panel = wx.ScrolledWindow(self.dialog, style=wx.VSCROLL)
        panel.SetScrollRate(0, 12)
        self._body = panel
        root = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=8, hgap=10)
        grid.AddGrowableCol(1, 1)

        def label(text: str) -> None:
            grid.Add(self._wx.StaticText(panel, label=text), 0, wx.ALIGN_CENTER_VERTICAL)

        # units
        label("&Temperature unit:")
        self._temp = wx.Choice(panel, choices=["Fahrenheit", "Celsius"])
        set_accessible_name(self._temp, "Temperature unit")
        self._temp.SetHelpText(
            "The scale every temperature is shown and spoken in: Fahrenheit "
            "(the default) or Celsius. It applies everywhere -- current "
            "conditions, forecasts, and the Quick Weather line."
        )
        self._temp.SetSelection(TEMPERATURE_UNITS.index(settings.temperature_unit))
        grid.Add(self._temp, 0, wx.EXPAND)

        label("&Wind unit:")
        self._wind = wx.Choice(panel, choices=list(WIND_UNITS))
        set_accessible_name(self._wind, "Wind speed unit")
        self._wind.SetHelpText(
            "The unit wind speeds are shown and spoken in, wherever wind "
            "appears: current conditions, forecasts, and the Quick Weather "
            "line. Until you choose, it follows the country of your first "
            "saved place: metres per second in the Nordic, Baltic and several "
            "other countries, kilometres per hour in most of the rest, and "
            "miles per hour in the United States and United Kingdom."
        )
        self._wind.SetSelection(WIND_UNITS.index(settings.wind_unit))
        # Choosing a unit, even the one already showing, ends the country default.
        self._wind_touched = False
        self._wind.Bind(wx.EVT_CHOICE, self._on_wind_chosen)
        grid.Add(self._wind, 0, wx.EXPAND)

        # forecast
        label("&Forecast periods to show:")
        self._periods = wx.SpinCtrl(panel, min=1, max=14, initial=settings.forecast_period_count)
        set_accessible_name(self._periods, "Number of forecast periods to show")
        self._periods.SetHelpText(
            "How many forecast periods the Weather Center's Forecast list "
            "holds, 1 to 14. The National Weather Service issues two periods "
            "per day (Today, Tonight, and so on), so 14 covers the full "
            "week."
        )
        grid.Add(self._periods, 0)

        label("&Extended daily outlook (days, 0 = off):")
        self._daily_days = wx.SpinCtrl(panel, min=0, max=16, initial=settings.daily_outlook_days)
        set_accessible_name(
            self._daily_days, "Extended daily outlook length in days, 0 turns it off"
        )
        self._daily_days.SetHelpText(
            "How many days the Weather Center's extended Daily outlook "
            "covers, up to 16 -- one summary line per day, reaching past the "
            "week the period forecast covers. 0 removes the outlook section "
            "entirely."
        )
        grid.Add(self._daily_days, 0)

        label("Ho&urly forecast (hours, 0 = off):")
        self._hourly_hours = wx.SpinCtrl(panel, min=0, max=48, initial=settings.hourly_hours)
        set_accessible_name(self._hourly_hours, "Hourly forecast length in hours, 0 turns it off")
        self._hourly_hours.SetHelpText(
            "How many hours the Weather Center's Hourly forecast covers, up "
            "to 48 -- one line per hour with temperature, sky, and chance of rain. "
            "0 removes the hourly section entirely."
        )
        grid.Add(self._hourly_hours, 0)

        label("Alert &severity to show:")
        self._severity = wx.Choice(panel, choices=[_SEVERITY_LABELS[s] for s in SEVERITY_FLOOR])
        set_accessible_name(self._severity, "Minimum alert severity to show")
        self._severity.SetHelpText(
            "The least severe alert worth showing you. Show all alerts (the "
            "default) includes everything the weather service "
            "issues; each step up hides the tiers below it, so Extreme only "
            "keeps just the worst. Hidden alerts are left out of the "
            "Weather Center, and the alert watch does not speak, sound or show "
            "a notification for them."
        )
        self._severity.SetSelection(SEVERITY_FLOOR.index(settings.alert_severity_floor))
        grid.Add(self._severity, 0, wx.EXPAND)

        label("&Refresh every (minutes):")
        self._refresh = wx.SpinCtrl(panel, min=1, max=180, initial=settings.refresh_minutes)
        set_accessible_name(self._refresh, "Auto-refresh interval in minutes")
        self._refresh.SetHelpText(
            "How many minutes pass between automatic re-fetches of the "
            "weather data while the Weather Center is open, 1 to 180. A "
            "shorter interval is fresher; the default of 15 is plenty for "
            "observations that update about hourly. The refresh is quiet: it "
            "speaks only if the alerts change."
        )
        grid.Add(self._refresh, 0)

        root.Add(grid, 0, wx.EXPAND | wx.ALL, 12)

        # checkboxes
        self._detailed = self._check(
            root,
            "Show &detailed forecast text",
            settings.show_detailed_forecast,
            "Show the box under the Forecast list that holds the full detailed "
            "forecast for the highlighted period. Clear it to hide that box; the "
            "one-line forecast for each period stays.",
        )
        self._announce_open = self._check(
            root,
            "&Announce the summary when Weather Now opens",
            settings.announce_alert_count_on_open,
            "Say a short summary when Weather Now opens or you press Refresh: the place, "
            "how many alerts are active, and the temperature and sky.",
        )
        self._refresh_open = self._check(
            root,
            "Refresh auto&matically when Weather Now opens",
            settings.refresh_on_open,
            "Fetch fresh weather as soon as Weather Now opens. Clear it to open "
            "with nothing loaded until you press Refresh.",
        )

        root.Add(
            wx.StaticText(
                panel,
                label="Current-conditions details to include (temperature and sky always show):",
            ),
            0,
            wx.LEFT | wx.TOP,
            12,
        )
        self._detail_checks: dict[str, Any] = {}
        for attr, text in (
            ("show_feels_like", "Feels-like temperature"),
            ("show_humidity", "Humidity"),
            ("show_dew_point", "Dew point"),
            ("show_wind", "Wind and gusts"),
            ("show_cloud_cover", "Cloud cover"),
            ("show_pressure", "&Barometric pressure"),
            ("show_visibility", "Visibility"),
            ("show_precip_chance", "Chance of precipitation today"),
            ("show_sunrise_sunset", "Sunrise and sunset"),
            ("show_moon", "M&oon phase, moonrise and moonset"),
            ("show_uv_index", "Ultraviolet index"),
            ("show_air_quality", "Air &quality"),
            ("show_local_time", "Current local time at the location"),
            # No access keys on these, nor on most of the list above: every letter is
            # taken in this window (GATE-14), so the rest go without rather than share one.
            ("show_rain_soon", "Rain or snow starting soon"),
            ("show_glance_ahead", "The next four hours at a glance"),
            ("show_daylight_change", "Daylight today against yesterday"),
            ("show_pollen", "Pollen (Europe only)"),
            ("show_marine", "Sea conditions (coastal places only)"),
        ):
            self._detail_checks[attr] = self._check(
                root, text, getattr(settings, attr), DETAIL_HELP[attr]
            )

        root.Add(
            wx.StaticText(panel, label="Quick Weather line includes:"),
            0,
            wx.LEFT | wx.TOP,
            12,
        )
        self._q_feels = self._check(
            root,
            "Feels-li&ke temperature",
            settings.quick_include_feels_like,
            "Add the feels-like temperature to the Quick Weather line.",
        )
        self._q_wind = self._check(
            root,
            "Wi&nd",
            settings.quick_include_wind,
            "Add the wind direction, speed and gusts to the Quick Weather line.",
        )
        self._q_humidity = self._check(
            root,
            "Humidity",
            settings.quick_include_humidity,
            "Add the relative humidity to the Quick Weather line.",
        )
        self._q_alerts = self._check(
            root,
            "Active alert &count",
            settings.quick_include_alert_count,
            "Add how many alerts are active, and the most urgent one, to the "
            "Quick Weather line. The count follows Alert severity to show and "
            "Hide these alert events, as Weather Now does.",
        )
        self._q_age = self._check(
            root,
            "Data a&ge",
            settings.quick_include_data_age,
            "End the Quick Weather line with how old the reading is, such as "
            "12 minutes old, so you know how much to trust it.",
        )

        # -- alert sound --
        self._alert_sound = self._check(
            root,
            "Pla&y a sound when a new alert is announced",
            settings.alert_sound_enabled,
            "Play a sound as well when the alert watch announces a new alert. "
            "The alert is still shown and spoken when this is off.",
        )
        sound_row = wx.BoxSizer(wx.HORIZONTAL)
        sound_row.Add(
            wx.StaticText(panel, label="Alert sound:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self._alert_sound_path = wx.TextCtrl(panel, style=wx.TE_READONLY)
        set_accessible_name(self._alert_sound_path, "Chosen alert sound file")
        self._alert_sound_path.SetHelpText(
            "The sound file that plays when a new alert is announced -- "
            "read-only; use Choose to pick a different .wav file. It reads "
            "(default chime) when no file of your own is set."
        )
        self._alert_sound_path.SetValue(settings.alert_sound_path or "(default chime)")
        self._alert_sound_value = settings.alert_sound_path
        sound_row.Add(self._alert_sound_path, 1, wx.EXPAND | wx.RIGHT, 6)
        choose_btn = wx.Button(panel, label="C&hoose...")
        choose_btn.SetHelpText(
            "Pick your own alert sound: a .wav file from anywhere on this "
            "computer. It is not copied -- moving or deleting the file "
            "later falls back to the default chime."
        )
        play_btn = wx.Button(panel, label="&Play")
        play_btn.SetHelpText(
            "Hear the alert sound as it is currently set -- your chosen "
            "file or the default chime, repeated the number of times set "
            "below -- before you save. Press it again, or Escape, to stop it."
        )
        default_btn = wx.Button(panel, label="Use Defau&lt")
        default_btn.SetHelpText(
            "Forget the chosen sound file and go back to the built-in default chime."
        )
        for b in (choose_btn, play_btn, default_btn):
            sound_row.Add(b, 0, wx.RIGHT, 4)
        root.Add(sound_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 12)
        choose_btn.Bind(wx.EVT_BUTTON, lambda _e: self._choose_alert_sound())
        play_btn.Bind(wx.EVT_BUTTON, lambda _e: self._preview_alert_sound())
        default_btn.Bind(wx.EVT_BUTTON, lambda _e: self._reset_alert_sound())

        repeat_row = wx.BoxSizer(wx.HORIZONTAL)
        repeat_row.Add(
            wx.StaticText(panel, label="Play the alert sound this many t&imes:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self._alert_sound_repeat = wx.SpinCtrl(
            panel, min=1, max=10, initial=settings.alert_sound_repeat
        )
        set_accessible_name(self._alert_sound_repeat, "Number of times to play the alert sound")
        self._alert_sound_repeat.SetHelpText(
            "How many times the alert sound plays in a row when a new alert "
            "arrives, 1 to 10. The default is once; more repeats make an "
            "alert harder to miss from another room."
        )
        repeat_row.Add(self._alert_sound_repeat, 0)
        root.Add(repeat_row, 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)

        root.Add(
            wx.StaticText(
                panel,
                label="Hide these alert e&vents (one per line, exact event name):",
            ),
            0,
            wx.LEFT | wx.TOP,
            12,
        )
        self._muted = wx.TextCtrl(panel, style=wx.TE_MULTILINE)
        set_accessible_name(self._muted, "Alert events to hide, one per line")
        self._muted.SetHelpText(
            "Alert events you never want to see or hear, one exact event "
            "name per line -- for example Rip Current Statement. The name "
            "must match what the alert service issues, as shown in the "
            "Weather Center's alerts list. Hidden events are left out of the "
            "Weather Center and are not spoken, sounded or notified. Empty "
            "(the default) hides nothing."
        )
        self._muted.SetValue("\n".join(settings.muted_events))
        self._muted.SetMinSize(dip_size(self._muted, -1, 70))
        root.Add(self._muted, 1, wx.EXPAND | wx.ALL, 12)

        panel.SetSizer(root)
        root.Fit(panel)
        outer.Add(panel, 1, wx.EXPAND)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        btn_row.AddStretchSpacer()
        ok = wx.Button(self.dialog, wx.ID_OK, "Save")
        ok.SetHelpText(
            "Save every setting in this window and close it. Changes apply "
            "immediately -- an open Weather Center re-renders with the new "
            "preferences."
        )
        btn_row.Add(ok, 0, wx.RIGHT, 6)
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText("Close without changing any setting. Escape does the same.")
        btn_row.Add(cancel_btn)
        outer.Add(btn_row, 0, wx.EXPAND | wx.ALL, 12)

        self.dialog.SetSizer(outer)
        outer.Fit(self.dialog)
        # Cap the height at what the screen can show; the body then scrolls.
        cap = wx.Display(0).GetClientArea().GetHeight() * 4 // 5
        size = self.dialog.GetSize()
        if size.GetHeight() > cap:
            self.dialog.SetSize(size.GetWidth() + dip(self.dialog, 24), cap)
        ok.Bind(wx.EVT_BUTTON, lambda _e: self._save())

    def _check(self, sizer: Any, text: str, value: bool, help_text: str) -> Any:
        wx = self._wx
        box = wx.CheckBox(self._body, label=text)
        box.SetHelpText(help_text)
        box.SetValue(value)
        sizer.Add(box, 0, self._wx.LEFT | self._wx.TOP, 12)
        return box

    # -- alert sound --

    def _choose_alert_sound(self) -> None:
        wx = self._wx
        dlg = wx.FileDialog(
            self.dialog,
            "Choose an alert sound",
            wildcard="Sound files (*.wav)|*.wav|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        )
        try:
            if dlg.ShowModal() == wx.ID_OK:
                self._alert_sound_value = dlg.GetPath()
                self._alert_sound_path.SetValue(self._alert_sound_value)
                self._announce("Alert sound chosen.")
        finally:
            dlg.Destroy()

    def _reset_alert_sound(self) -> None:
        self._alert_sound_value = ""
        self._alert_sound_path.SetValue("(default chime)")
        self._announce("Using the default alert sound.")

    def _preview_alert_sound(self) -> None:
        """Play the currently-selected sound (or the default) so the user can
        hear it before saving; pressed again while it plays, stop it."""
        from quill.platform import alert_sound

        if self._stop_alert_preview():
            self._announce("Alert sound stopped.")  # focus stays on Play: nothing else says it
            return
        if alert_sound.is_playing():  # a real alert is sounding: never cut it off
            self._announce("An alert sound is playing. Try again when it ends.")
            return
        self._alert_preview = alert_sound.play_alert_sound(
            self._alert_sound_value, spin_value(self._alert_sound_repeat)
        )
        self._announce("Playing the alert sound.")

    def _stop_alert_preview(self) -> bool:
        """Stop this window's preview, repeats and all (FUX-08); True if it was playing.
        Escape and closing the window call it too (``preview_guard``)."""
        from quill.platform import alert_sound

        play, self._alert_preview = getattr(self, "_alert_preview", 0), 0
        return bool(play) and alert_sound.stop_alert_sound(play)

    def show(self) -> bool:
        """Modal; returns True if settings were saved."""
        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_OK,
            affirmative_label="Save",
            cancel_id=self._wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        from quill.ui.dialog_contract import show_modal_dialog
        from quill.ui.preview_guard import guard_preview

        guard_preview(
            self.dialog, self._stop_alert_preview, self._announce
        )  # after apply_modal_ids
        try:
            show_modal_dialog(self.dialog, "Weather Settings", announce=self._announce)
        finally:
            self.dialog.Destroy()
        return self._saved

    def _on_wind_chosen(self, _event: object) -> None:
        self._wind_touched = True

    def _save(self) -> None:
        from quill.core.weather import settings as settings_mod

        # Onto the file as it is now, not the copy this dialog was opened with:
        # Weather Center holds its copy for as long as it is open, and a tray
        # choice made meanwhile (Close to Tray, Start in Tray) must not be put
        # back by this save -- the latest choice wins (family settings audit).
        s = settings_mod.load_settings(self._data_dir)
        s.temperature_unit = TEMPERATURE_UNITS[self._temp.GetSelection()]
        s.wind_unit = WIND_UNITS[self._wind.GetSelection()]
        if self._wind_touched:
            s.wind_unit_chosen = True
        s.forecast_period_count = spin_value(self._periods)
        s.daily_outlook_days = spin_value(self._daily_days)
        s.hourly_hours = spin_value(self._hourly_hours)
        for attr, check in self._detail_checks.items():
            setattr(s, attr, check.GetValue())
        s.alert_severity_floor = SEVERITY_FLOOR[self._severity.GetSelection()]
        s.refresh_minutes = spin_value(self._refresh)
        s.show_detailed_forecast = self._detailed.GetValue()
        s.announce_alert_count_on_open = self._announce_open.GetValue()
        s.refresh_on_open = self._refresh_open.GetValue()
        s.quick_include_feels_like = self._q_feels.GetValue()
        s.quick_include_wind = self._q_wind.GetValue()
        s.quick_include_humidity = self._q_humidity.GetValue()
        s.quick_include_alert_count = self._q_alerts.GetValue()
        s.quick_include_data_age = self._q_age.GetValue()
        s.muted_events = [
            line.strip() for line in self._muted.GetValue().splitlines() if line.strip()
        ]
        s.alert_sound_enabled = self._alert_sound.GetValue()
        s.alert_sound_path = self._alert_sound_value
        s.alert_sound_repeat = spin_value(self._alert_sound_repeat)
        try:
            settings_mod.save_settings(self._data_dir, s)
        except OSError:
            # Said, and the window stays open with the choices in it (FUX-04):
            # an unwritten file must not end in silence or in "saved".
            self._announce(
                "Weather settings were not saved: the data folder could not be written. "
                "Your choices are still in this window."
            )
            return
        self._saved = True
        self._announce("Weather settings saved.")
        if self.dialog.IsModal():
            self.dialog.EndModal(self._wx.ID_OK)
