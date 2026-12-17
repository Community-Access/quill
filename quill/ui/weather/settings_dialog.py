"""QUILL Weather settings dialog (PRD 13), in categories.

It was one long scrolling page of about forty controls, and a listener could
not tell which group a check box belonged to: "Feels-like temperature" appeared
twice -- once for the report's current conditions, once for the Quick Weather
line -- and nothing said which was which. Now it is laid out like a browser's
settings: a category list on the left (General, Report and Forecast, Current
Conditions, Quick Weather, Alerts, Alert Sound) and one page at a time on the
right. Each page is a group named for its category, so moving into it says
where you are; Ctrl+Tab and Ctrl+Shift+Tab (or Ctrl+Page Down / Page Up) move
between categories from anywhere. Every setting lives on exactly one page and
is saved exactly as before.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.weather.settings import (
    REPORT_STYLES,
    SEVERITY_FLOOR,
    STARTUP_VIEWS,
    TEMPERATURE_UNITS,
    WIND_UNITS,
    WeatherSettings,
)
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip, dip_size
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name
from quill.ui.weather.settings_text import (
    _SEVERITY_LABELS,
    CATEGORIES,
    DETAIL_HELP,
    DETAIL_ROWS,
    STARTUP_LABELS,
)

__all__ = ["DETAIL_HELP", "WeatherSettingsDialog"]


class WeatherSettingsDialog:
    def __init__(
        self,
        parent: object,
        *,
        settings: WeatherSettings,
        data_dir: Path,
        announce_cb: Callable[[str], None] | None = None,
        app_options: bool = False,
    ) -> None:
        """*app_options* adds what only the Quill Weather app has (what it
        shows when it starts); QUILL and Quill Radio leave it out."""
        import wx

        self._wx = wx
        self._settings = settings
        self._data_dir = data_dir
        self._announce = announce_cb or (lambda _m: None)
        self._saved = False
        self._app_options = app_options

        self.dialog = wx.Dialog(
            parent, title="Weather Settings", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        dlg = self.dialog
        outer = wx.BoxSizer(wx.VERTICAL)
        body = wx.BoxSizer(wx.HORIZONTAL)

        side = wx.BoxSizer(wx.VERTICAL)
        side.Add(wx.StaticText(dlg, label="&Categories:"), 0, wx.BOTTOM, dip(dlg, 4))
        self._categories = wx.ListBox(dlg, choices=[name for _key, name in CATEGORIES])
        set_spoken_name(self._categories, "Settings categories")
        self._categories.SetHelpText(
            "The groups of weather settings. Arrow to one and its settings appear "
            "to the right; Tab moves into them. Ctrl+Tab and Ctrl+Shift+Tab move "
            "between categories from anywhere in this window."
        )
        self._categories.SetMinSize(dip_size(dlg, 190, -1))
        side.Add(self._categories, 1, wx.EXPAND)
        body.Add(side, 0, wx.EXPAND | wx.ALL, dip(dlg, 12))

        self._pages: list[Any] = []
        self._page_sizer = wx.BoxSizer(wx.VERTICAL)
        for key, name in CATEGORIES:
            page = wx.ScrolledWindow(dlg, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
            page.SetScrollRate(0, 12)
            # A named group: moving into the page says its name first.
            group = wx.StaticBoxSizer(wx.VERTICAL, page, name)
            self._body = group.GetStaticBox()  # the parent of this page's controls
            getattr(self, f"_build_{key}")(group)
            page.SetSizer(group)
            self._page_sizer.Add(page, 1, wx.EXPAND)
            self._pages.append(page)
        body.Add(self._page_sizer, 1, wx.EXPAND | wx.TOP | wx.BOTTOM | wx.RIGHT, dip(dlg, 12))
        outer.Add(body, 1, wx.EXPAND)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        btn_row.AddStretchSpacer()
        ok = wx.Button(dlg, wx.ID_OK, "Save")
        ok.SetHelpText(
            "Save every setting, on every page of this window, and close it. "
            "Changes apply immediately: the weather report is drawn again with "
            "the new preferences."
        )
        btn_row.Add(ok, 0, wx.RIGHT, 6)
        cancel_btn = wx.Button(dlg, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText("Close without changing any setting. Escape does the same.")
        btn_row.Add(cancel_btn)
        outer.Add(btn_row, 0, wx.EXPAND | wx.ALL, 12)

        dlg.SetSizer(outer)
        self._categories.Bind(
            wx.EVT_LISTBOX, lambda _e: self._show_page(self._categories.GetSelection())
        )
        dlg.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        self._categories.SetSelection(0)
        self._show_page(0)
        dlg.SetSize(dip_size(dlg, 760, 560))
        # Never more than the screen can show (large text); a long page then scrolls.
        area = wx.Display(0).GetClientArea()
        width = min(dlg.GetSize().GetWidth(), area.GetWidth() * 9 // 10)
        dlg.SetSize(width, min(dlg.GetSize().GetHeight(), area.GetHeight() * 4 // 5))
        ok.Bind(wx.EVT_BUTTON, lambda _e: self._save())

    # -- pages ------------------------------------------------------------------

    def _caption(self, group: Any, label: str) -> Any:
        """A row holding *label*; build its control next, then add it to the row.

        The caption must be built **before** its control. wxMSW names a control
        from the static text built just before it, and a spin box's edit has no
        other name: built after, every spin here spoke the previous row's
        caption ("Report style") whatever set_spoken_name said (GATE-CTLLABEL).
        """
        wx = self._wx
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self._body, label=label), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        group.Add(row, 0, wx.ALL, 6)
        return row

    def _build_general(self, group: Any) -> None:
        wx, settings = self._wx, self._settings
        row = self._caption(group, "&Temperature unit:")
        self._temp = wx.Choice(self._body, choices=["Fahrenheit", "Celsius"])
        set_spoken_name(self._temp, "Temperature unit")
        self._temp.SetHelpText(
            "The scale every temperature is shown and spoken in: Fahrenheit "
            "(the default) or Celsius. It applies everywhere -- current "
            "conditions, forecasts, and the Quick Weather line."
        )
        self._temp.SetSelection(TEMPERATURE_UNITS.index(settings.temperature_unit))
        row.Add(self._temp, 0)

        row = self._caption(group, "&Wind unit:")
        self._wind = wx.Choice(self._body, choices=list(WIND_UNITS))
        set_spoken_name(self._wind, "Wind speed unit")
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
        row.Add(self._wind, 0)

        self._startup: Any = None
        if self._app_options:
            row = self._caption(group, "When Quill Weather starts, sh&ow:")
            self._startup = wx.Choice(
                self._body, choices=[STARTUP_LABELS[v] for v in STARTUP_VIEWS]
            )
            set_spoken_name(self._startup, "When Quill Weather starts, show")
            self._startup.SetHelpText(
                "What Quill Weather shows when it starts: the weather report for "
                "your primary place (the default), the Weather Center with its "
                "lists of alerts and forecast periods, or nothing at all -- it "
                "stays in the tray and keeps watching for alerts."
            )
            self._startup.SetSelection(STARTUP_VIEWS.index(settings.app_startup_view))
            row.Add(self._startup, 0)

        self._suggest_ask = self._check(
            group,
            "Ask before each Suggest My Location request",
            settings.suggest_location_ask_first,
            "Suggest My Location, in Add Weather Location, asks a location service "
            "where your internet address is, and offers that town as an approximate "
            "place you can add. With this checked it asks you first every time. "
            "Clear it, or choose Don't ask me again in that question, to skip it.",
        )

    def _build_report(self, group: Any) -> None:
        wx, settings = self._wx, self._settings
        # No access key: every letter of "Report style" is taken in this window (GATE-14).
        row = self._caption(group, "Report style:")
        self._style = wx.Choice(self._body, choices=["Sentences", "Compact, one figure to a line"])
        set_spoken_name(self._style, "Report style")
        self._style.SetHelpText(
            "How the weather report is written. Sentences, the default, reads as "
            "full sentences. Compact gives each section a heading and then one "
            "figure to a line, such as Temperature: 60 degrees Fahrenheit, which "
            "suits a 40-cell braille display. View > Compact Report switches it too."
        )
        self._style.SetSelection(REPORT_STYLES.index(settings.report_style))
        row.Add(self._style, 0)
        row = self._caption(group, "&Forecast periods to show:")
        self._periods = wx.SpinCtrl(
            self._body, min=1, max=14, initial=settings.forecast_period_count
        )
        set_spoken_name(self._periods, "Number of forecast periods to show")
        self._periods.SetHelpText(
            "How many forecast periods the report's Forecast holds, 1 to 14. "
            "The National Weather Service issues two periods per day (Today, "
            "Tonight, and so on), so 14 covers the full week."
        )
        row.Add(self._periods, 0)
        self._detailed = self._check(
            group,
            "Show &detailed forecast text",
            settings.show_detailed_forecast,
            "Give each forecast period its full detailed forecast. Clear it to "
            "keep one short line per period.",
        )
        row = self._caption(group, "Ho&urly forecast (hours, 0 = off):")
        self._hourly_hours = wx.SpinCtrl(self._body, min=0, max=48, initial=settings.hourly_hours)
        set_spoken_name(self._hourly_hours, "Hourly forecast length in hours, 0 turns it off")
        self._hourly_hours.SetHelpText(
            "How many hours the Hourly forecast covers, up to 48 -- one line per "
            "hour with temperature, sky, and chance of rain. 0 removes the "
            "hourly section entirely."
        )
        row.Add(self._hourly_hours, 0)
        row = self._caption(group, "&Extended daily outlook (days, 0 = off):")
        self._daily_days = wx.SpinCtrl(
            self._body, min=0, max=16, initial=settings.daily_outlook_days
        )
        set_spoken_name(self._daily_days, "Extended daily outlook length in days, 0 turns it off")
        self._daily_days.SetHelpText(
            "How many days the extended Daily outlook covers, up to 16 -- one "
            "summary line per day, reaching past the week the period forecast "
            "covers. 0 removes the outlook section entirely."
        )
        row.Add(self._daily_days, 0)
        row = self._caption(group, "&Refresh every (minutes):")
        self._refresh = wx.SpinCtrl(self._body, min=1, max=180, initial=settings.refresh_minutes)
        set_spoken_name(self._refresh, "Auto-refresh interval in minutes")
        self._refresh.SetHelpText(
            "How many minutes pass between automatic re-fetches of the weather "
            "while its window is open, 1 to 180. The default of 15 is plenty "
            "for observations that update about hourly. The refresh is quiet: "
            "it speaks only if the alerts change."
        )
        row.Add(self._refresh, 0)
        self._refresh_open = self._check(
            group,
            "Refresh auto&matically when the weather is opened",
            settings.refresh_on_open,
            "Fetch fresh weather as soon as the Weather Center opens. Clear it to "
            "open with nothing loaded until you press Refresh.",
        )
        self._announce_open = self._check(
            group,
            "&Announce a short summary when the weather loads",
            settings.announce_alert_count_on_open,
            "Say one short sentence when the weather loads or you refresh it: the "
            "place, the temperature and sky, and how many alerts are active. "
            "Never the whole report.",
        )

    def _build_current(self, group: Any) -> None:
        wx = self._wx
        group.Add(
            wx.StaticText(
                self._body,
                label="Details in the report's current conditions "
                "(temperature and sky always show):",
            ),
            0,
            wx.ALL,
            6,
        )
        self._detail_checks: dict[str, Any] = {}
        for attr, text in DETAIL_ROWS:
            self._detail_checks[attr] = self._check(
                group, text, getattr(self._settings, attr), DETAIL_HELP[attr]
            )

    def _build_quick(self, group: Any) -> None:
        wx, settings = self._wx, self._settings
        group.Add(
            wx.StaticText(
                self._body,
                label="The Quick Weather line (Ctrl+Shift+Q, spoken without a window) includes:",
            ),
            0,
            wx.ALL,
            6,
        )
        self._q_feels = self._check(
            group,
            "Feels-li&ke temperature",
            settings.quick_include_feels_like,
            "Add the feels-like temperature to the Quick Weather line.",
        )
        self._q_wind = self._check(
            group,
            "Wi&nd",
            settings.quick_include_wind,
            "Add the wind direction, speed and gusts to the Quick Weather line.",
        )
        self._q_humidity = self._check(
            group,
            "Humidity",
            settings.quick_include_humidity,
            "Add the relative humidity to the Quick Weather line.",
        )
        self._q_alerts = self._check(
            group,
            "Active alert count",
            settings.quick_include_alert_count,
            "Add how many alerts are active, and the most urgent one, to the "
            "Quick Weather line. The count follows Alert severity to show and "
            "Hide these alert events, as the report does.",
        )
        self._q_age = self._check(
            group,
            "Data a&ge",
            settings.quick_include_data_age,
            "End the Quick Weather line with how old the reading is, such as "
            "12 minutes old, so you know how much to trust it.",
        )

    def _build_alerts(self, group: Any) -> None:
        wx, settings = self._wx, self._settings
        row = self._caption(group, "Alert &severity to show:")
        self._severity = wx.Choice(
            self._body, choices=[_SEVERITY_LABELS[s] for s in SEVERITY_FLOOR]
        )
        set_spoken_name(self._severity, "Minimum alert severity to show")
        self._severity.SetHelpText(
            "The least severe alert worth showing you. Show all alerts (the "
            "default) includes everything the weather service "
            "issues; each step up hides the tiers below it, so Extreme only "
            "keeps just the worst. Hidden alerts are left out of the "
            "report, and the alert watch does not speak, sound or show "
            "a notification for them."
        )
        self._severity.SetSelection(SEVERITY_FLOOR.index(settings.alert_severity_floor))
        row.Add(self._severity, 0)
        group.Add(
            wx.StaticText(
                self._body, label="Hide these alert e&vents (one per line, exact event name):"
            ),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            6,
        )
        self._muted = wx.TextCtrl(self._body, style=wx.TE_MULTILINE)
        set_spoken_name(self._muted, "Alert events to hide, one per line")
        self._muted.SetHelpText(
            "Alert events you never want to see or hear, one exact event "
            "name per line -- for example Rip Current Statement. The name "
            "must match what the alert service issues, as the report shows "
            "it. Hidden events are left out of the report and are not "
            "spoken, sounded or notified. Empty (the default) hides nothing."
        )
        self._muted.SetValue("\n".join(settings.muted_events))
        self._muted.SetMinSize(dip_size(self._muted, -1, 120))
        group.Add(self._muted, 1, wx.EXPAND | wx.ALL, 6)

    def _build_sound(self, group: Any) -> None:
        wx, settings = self._wx, self._settings
        self._alert_sound = self._check(
            group,
            "Pla&y a sound when a new alert is announced",
            settings.alert_sound_enabled,
            "Play a sound as well when the alert watch announces a new alert. "
            "The alert is still shown and spoken when this is off.",
        )
        sound_row = wx.BoxSizer(wx.HORIZONTAL)
        sound_row.Add(
            wx.StaticText(self._body, label="Alert sound:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self._alert_sound_path = wx.TextCtrl(self._body, style=wx.TE_READONLY)
        set_spoken_name(self._alert_sound_path, "Chosen alert sound file")
        self._alert_sound_path.SetHelpText(
            "The sound file that plays when a new alert is announced -- "
            "read-only; use Choose to pick a different .wav file. It reads "
            "(default chime) when no file of your own is set."
        )
        self._alert_sound_path.SetValue(settings.alert_sound_path or "(default chime)")
        self._alert_sound_value = settings.alert_sound_path
        sound_row.Add(self._alert_sound_path, 1, wx.EXPAND)
        group.Add(sound_row, 0, wx.EXPAND | wx.ALL, 6)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        choose_btn = wx.Button(self._body, label="C&hoose...")
        choose_btn.SetHelpText(
            "Pick your own alert sound: a .wav file from anywhere on this "
            "computer. It is not copied -- moving or deleting the file "
            "later falls back to the default chime."
        )
        play_btn = wx.Button(self._body, label="&Play")
        play_btn.SetHelpText(
            "Hear the alert sound as it is currently set -- your chosen "
            "file or the default chime, repeated the number of times set "
            "below -- before you save. Press it again, or Escape, to stop it."
        )
        default_btn = wx.Button(self._body, label="Use Defau&lt")
        default_btn.SetHelpText(
            "Forget the chosen sound file and go back to the built-in default chime."
        )
        for b in (choose_btn, play_btn, default_btn):
            buttons.Add(b, 0, wx.RIGHT, 4)
        group.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        choose_btn.Bind(wx.EVT_BUTTON, lambda _e: self._choose_alert_sound())
        play_btn.Bind(wx.EVT_BUTTON, lambda _e: self._preview_alert_sound())
        default_btn.Bind(wx.EVT_BUTTON, lambda _e: self._reset_alert_sound())
        row = self._caption(group, "Play the alert sound this many t&imes:")
        self._alert_sound_repeat = wx.SpinCtrl(
            self._body, min=1, max=10, initial=settings.alert_sound_repeat
        )
        set_spoken_name(self._alert_sound_repeat, "Number of times to play the alert sound")
        self._alert_sound_repeat.SetHelpText(
            "How many times the alert sound plays in a row when a new alert "
            "arrives, 1 to 10. The default is once; more repeats make an "
            "alert harder to miss from another room."
        )
        row.Add(self._alert_sound_repeat, 0)

    def _check(self, sizer: Any, text: str, value: bool, help_text: str) -> Any:
        box = self._wx.CheckBox(self._body, label=text)
        box.SetHelpText(help_text)
        box.SetValue(value)
        sizer.Add(box, 0, self._wx.ALL, 6)
        return box

    # -- moving between categories ----------------------------------------------

    def _show_page(self, index: int) -> None:
        if not 0 <= index < len(self._pages):
            return
        for number, page in enumerate(self._pages):
            page.Show(number == index)
        self._page_sizer.Layout()
        self.dialog.Layout()
        self._current_page = index

    def _on_char_hook(self, event: Any) -> None:
        """Ctrl+Tab / Ctrl+Page Down: the next category; with Shift (or Page Up),
        the one before. Focus lands on that page's first control, so the reader
        says the page's group name and then the control -- nothing else is said."""
        wx = self._wx
        key = event.GetKeyCode()
        step = 0
        if event.ControlDown() and key == wx.WXK_TAB:
            step = -1 if event.ShiftDown() else 1
        elif event.ControlDown() and key in (wx.WXK_PAGEDOWN, wx.WXK_NUMPAD_PAGEDOWN):
            step = 1
        elif event.ControlDown() and key in (wx.WXK_PAGEUP, wx.WXK_NUMPAD_PAGEUP):
            step = -1
        if not step:
            event.Skip()
            return
        self.go_to_category((getattr(self, "_current_page", 0) + step) % len(self._pages))

    def go_to_category(self, index: int) -> None:
        """Show category *index* and put focus on its first control."""
        self._categories.SetSelection(index)
        self._show_page(index)
        for child in self._pages[index].GetChildren()[0].GetChildren():
            if child.IsShown() and child.AcceptsFocus():
                child.SetFocus()
                return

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
        self._wx.CallAfter(self._categories.SetFocus)  # the category list, like a browser's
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
        # choice made meanwhile (Close to Tray) must not be put back by this
        # save -- the latest choice wins (family settings audit).
        s = settings_mod.load_settings(self._data_dir)
        s.temperature_unit = TEMPERATURE_UNITS[self._temp.GetSelection()]
        s.wind_unit = WIND_UNITS[self._wind.GetSelection()]
        if self._wind_touched:
            s.wind_unit_chosen = True
        if self._startup is not None:
            s.app_startup_view = STARTUP_VIEWS[self._startup.GetSelection()]
        s.report_style = REPORT_STYLES[self._style.GetSelection()]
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
        s.suggest_location_ask_first = self._suggest_ask.GetValue()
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
