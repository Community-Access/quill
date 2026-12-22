"""Keyboard-accessible browsing of regional and location-specific alerts."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.weather import alert_browser as browser
from quill.core.weather import alert_text, geocoding, meteoalarm
from quill.core.weather.models import WeatherAlert
from quill.core.weather.settings import load_settings, save_settings
from quill.ui.app_context_help import ensure_help_provider, install
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    set_accessible_name,
    show_modal_dialog,
)
from quill.ui.surface_lifetime import surface_tasks
from quill.ui.weather import reading_box
from quill.ui.weather.center_text import _alert_list_label
from quill.ui.weather.text_report_dialog import TextReportDialog

_SCOPE_NWS = 0
_SCOPE_STATE = 1
_SCOPE_CANADA = 2
_SCOPE_EUROPE = 3
_SCOPE_PLACE = 4
_SCOPES = [
    "All National Weather Service areas",
    "U.S. state or territory",
    "Canada",
    "MeteoAlarm country or Norway",
    "Search for a place",
]
_SEVERITIES = ["Any severity", "Extreme", "Severe", "Moderate", "Minor", "Unknown"]


class AlertBrowserDialog:
    def __init__(
        self, parent: Any, *, data_dir: Path, task_manager: Any, announce: Callable[..., None]
    ) -> None:
        import wx

        self._wx = wx
        self._data_dir = data_dir
        self._announce = announce
        self._request = 0
        self._operation_id: str | None = None
        self._result: browser.AlertResults | None = None
        self._visible: list[WeatherAlert] = []
        self._shown_scope: tuple[int, str] | None = None
        self._stale = False
        self._failure = ""
        self._defaults = load_settings(data_dir)
        self._hazard_name = self._defaults.alert_browser_hazard
        self._countries = sorted(
            {**meteoalarm.COUNTRY_FEEDS, "NO": "norway"}.items(), key=lambda item: item[1]
        )
        ensure_help_provider(wx)
        dialog = self.dialog = wx.Dialog(
            parent, title="Weather Alert Browser", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        dialog.SetHelpText(
            "Choose an alert region or search a place. Load Alerts checks its sources. "
            "Filter results by severity, hazard, area or issuer. Press Enter on a result "
            "to open the issuer's full alert and instructions."
        )
        self._tasks = surface_tasks(task_manager, lambda: self.dialog)
        root = wx.BoxSizer(wx.VERTICAL)

        def add_control(label: str, control: Any, *, stretch: int = 0) -> None:
            set_accessible_name(control, label.replace("&", ""))
            root.Add(control, stretch, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        root.Add(wx.StaticText(dialog, label="&Scope"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._scope = wx.Choice(dialog, choices=_SCOPES)
        self._scope.SetSelection(_SCOPE_NWS)
        self._scope.SetHelpText(
            "Choose an authority, country, or location search. Then select Load Alerts."
        )
        add_control("&Scope", self._scope)
        self._input_label = wx.StaticText(dialog, label="State code or &place")
        root.Add(self._input_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._input = wx.TextCtrl(dialog, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self._input, "State code or place")
        self._input.SetHelpText(
            "Enter a two-letter U.S. state or territory code, or search for a city, "
            "postal code, address, named place, forecast zone, or latitude and longitude."
        )
        root.Add(self._input, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self._country_label = wx.StaticText(dialog, label="&Country")
        root.Add(self._country_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._country = wx.Choice(
            dialog, choices=[slug.replace("-", " ").title() for _code, slug in self._countries]
        )
        self._country.SetSelection(0)
        self._country.SetHelpText(
            "Choose a country that publishes alerts through MeteoAlarm or MET Norway."
        )
        set_accessible_name(self._country, "MeteoAlarm country or Norway")
        root.Add(self._country, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        load = wx.Button(dialog, label="&Load Alerts")
        load.SetHelpText("Check the selected scope and report when and where the data was checked.")
        root.Add(load, 0, wx.LEFT | wx.BOTTOM, 8)
        root.Add(wx.StaticText(dialog, label="Check &status"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._status = wx.TextCtrl(dialog, style=wx.TE_READONLY)
        self._status.SetHelpText(
            "Read the source, checked time, matching count, and any coverage or provider problem."
        )
        add_control("Check &status", self._status)
        self._status.ChangeValue("Choose a scope and select Load Alerts.")
        root.Add(wx.StaticText(dialog, label="Se&verity"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._severity = wx.Choice(dialog, choices=_SEVERITIES)
        severity = self._defaults.alert_browser_severity
        self._severity.SetSelection(_SEVERITIES.index(severity) if severity else 0)
        self._severity.SetHelpText("Show alerts at the selected severity, or keep every severity.")
        add_control("Se&verity", self._severity)
        root.Add(
            wx.StaticText(dialog, label="&Filter by hazard, area or issuer"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            8,
        )
        self._filter = wx.TextCtrl(dialog, style=wx.TE_PROCESS_ENTER)
        self._filter.SetMaxLength(160)
        self._filter.ChangeValue(self._defaults.alert_browser_filter)
        self._filter.SetHelpText("Match words in the hazard, headline, area or issuing authority.")
        add_control("&Filter by hazard, area or issuer", self._filter)

        root.Add(wx.StaticText(dialog, label="&Hazard type"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._hazards = wx.Choice(dialog, choices=["All hazards"])
        self._hazards.SetSelection(0)
        self._hazards.SetHelpText("Limit results to a hazard category or an official event type.")
        add_control("&Hazard type", self._hazards)
        root.Add(wx.StaticText(dialog, label="&Results"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._rows = wx.ListBox(dialog)
        self._rows.SetHelpText("Use the arrow keys to select an alert. Enter opens the full alert.")
        add_control("&Results", self._rows, stretch=1)

        root.Add(
            wx.StaticText(dialog, label="Selected alert s&ummary"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            8,
        )
        self._preview = wx.TextCtrl(dialog, style=reading_box.style(wx))
        self._preview.SetMinSize((-1, dialog.FromDIP(95)))
        self._preview.SetHelpText(
            "Read the selected alert's headline and affected area. "
            "Open Full Alert has the instructions."
        )
        add_control("Selected alert s&ummary", self._preview)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._open = wx.Button(dialog, label="&Open Full Alert")
        self._open.Disable()
        self._open.SetHelpText(
            "Open the selected alert's official text. Enter on a result does the same."
        )
        self._digest = wx.Button(dialog, label="Hazard Su&mmary")
        self._digest.Disable()
        self._digest.SetHelpText(
            "Read alert and area counts and the earliest known end for each matching hazard."
        )
        save = wx.Button(dialog, label="Save &Filters as Default")
        save.SetHelpText("Use these browser filters the next time Weather Alert Browser opens.")
        close = wx.Button(dialog, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close the browser and return to Weather. Escape does the same.")
        for button in (self._open, self._digest, save):
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer()
        buttons.Add(close)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)

        self._scope.Bind(wx.EVT_CHOICE, lambda _event: self._scope_changed())
        self._country.Bind(wx.EVT_CHOICE, lambda _event: self._clear_pending())
        self._input.Bind(wx.EVT_TEXT_ENTER, lambda _event: self._load())
        load.Bind(wx.EVT_BUTTON, lambda _event: self._load())
        self._filter.Bind(wx.EVT_TEXT_ENTER, lambda _event: self._refresh_rows(announce=True))
        self._filter.Bind(wx.EVT_TEXT, lambda _event: self._refresh_rows())
        self._severity.Bind(wx.EVT_CHOICE, lambda _event: self._refresh_rows(announce=True))
        self._hazards.Bind(wx.EVT_CHOICE, lambda _event: self._hazard_changed())
        self._digest.Bind(wx.EVT_BUTTON, lambda _event: self._show_digest())
        save.Bind(wx.EVT_BUTTON, lambda _event: self._save_filters())
        self._rows.Bind(wx.EVT_LISTBOX, lambda _event: self._preview_selected())
        self._rows.Bind(wx.EVT_LISTBOX_DCLICK, lambda _event: self._open_selected())
        dialog.Bind(wx.EVT_CHAR_HOOK, self._row_key)
        self._open.Bind(wx.EVT_BUTTON, lambda _event: self._open_selected())
        apply_modal_ids(dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        bind_close_button(dialog, close, modeless=False)
        dialog.SetSizer(root)
        dialog.SetMinSize(dialog.FromDIP((620, 565)))
        dialog.SetSize(dialog.FromDIP((760, 680)))
        self._scope_changed()
        dialog.CentreOnParent()
        install(dialog, wx)

    def show(self) -> None:
        try:
            self._scope.SetFocus()
            show_modal_dialog(self.dialog, "Weather Alert Browser", announce=self._announce)
        finally:
            self._cancel_pending()
            self.dialog.Destroy()

    def _cancel_pending(self) -> None:
        self._request += 1
        if self._operation_id is not None:
            self._tasks.cancel(self._operation_id)
            self._operation_id = None

    def _clear_pending(self) -> None:
        self._cancel_pending()
        self._result = None
        self._shown_scope = None
        self._failure = ""
        self._refresh_rows()

    def _scope_changed(self) -> None:
        self._clear_pending()
        scope = self._scope.GetSelection()
        for control in (self._input_label, self._input):
            control.Show(scope in (_SCOPE_STATE, _SCOPE_PLACE))
        for control in (self._country_label, self._country):
            control.Show(scope == _SCOPE_EUROPE)
        self.dialog.Layout()

    def _status_text(self, text: str, *, speak: bool = False) -> None:
        self._status.ChangeValue(text)
        self._status.SetInsertionPoint(0)
        if speak:
            self._announce(text)

    def _submit(
        self, work: Callable[[], Any], done: Callable[[Any], None], *, failed: Callable[[], None]
    ) -> None:
        self._cancel_pending()
        ticket = self._request

        def ready(_op: str, result: Any) -> None:
            if ticket == self._request:
                self._operation_id = None
                done(result)

        def error(_op: str, _error: BaseException) -> None:
            if ticket == self._request:
                self._operation_id = None
                failed()

        try:
            task = self._tasks.submit(
                "weather-alert-browser", lambda **_kw: work(), on_success=ready, on_failure=error
            )
            self._operation_id = task.operation_id
        except RuntimeError:
            error("", RuntimeError())

    def _load(self) -> None:
        scope = self._scope.GetSelection()
        value = self._input.GetValue().strip() if scope in (_SCOPE_STATE, _SCOPE_PLACE) else ""
        if scope == _SCOPE_STATE and (
            len(value) != 2 or not value.isascii() or not value.isalpha()
        ):
            self._status_text(
                "Enter a two-letter U.S. state or territory code, such as AZ.", speak=True
            )
            self._input.SetFocus()
            return
        if scope == _SCOPE_PLACE and not value:
            self._status_text("Enter a city, postal code, address or named place.", speak=True)
            self._input.SetFocus()
            return
        if scope == _SCOPE_EUROPE:
            value, slug = self._countries[self._country.GetSelection()]
            name = slug.replace("-", " ").title()
        key = (scope, value.casefold())
        self._cancel_pending()
        if key != self._shown_scope:
            self._result = None
            self._refresh_rows()
        self._status_text("Checking alert sources…", speak=True)
        if scope == _SCOPE_PLACE:
            self._submit(
                lambda: geocoding.search(value),
                lambda matches: self._choose_place(key, matches),
                failed=lambda: self._load_failed(
                    "Location search is unavailable. Try Load Alerts again."
                ),
            )
        elif scope == _SCOPE_EUROPE:
            self._load_result(key, lambda: browser.europe(value, name, self._data_dir))
        else:
            source = browser.CANADA if scope == _SCOPE_CANADA else browser.NWS
            self._load_result(key, lambda: browser.regional(source, value))

    def _choose_place(self, key: tuple[int, str], matches: list[geocoding.GeocodeResult]) -> None:
        if not matches:
            self._load_failed("No matching place. Try a city and country or a postal code.")
            return
        wx = self._wx
        match = matches[0]
        if len(matches) > 1:
            pick = wx.SingleChoiceDialog(
                self.dialog,
                "Choose the place to check.",
                "Choose Alert Location",
                [place.display_name for place in matches],
            )
            try:
                if pick.ShowModal() != wx.ID_OK:
                    self._load_failed("Location selection canceled.")
                    return
                match = matches[pick.GetSelection()]
            finally:
                pick.Destroy()
        self._status_text(f"Checking alert sources for {match.display_name}.", speak=True)
        self._load_result(key, lambda: browser.for_place(match, self._data_dir))

    def _load_result(self, key: tuple[int, str], work: Callable[[], browser.AlertResults]) -> None:
        def arrived(result: browser.AlertResults) -> None:
            if result.problem and not result.alerts and self._result is not None:
                self._load_failed(result.problem)
                return
            self._result = result
            self._shown_scope = key
            self._stale = False
            choices = ["All hazards", *browser.hazard_options(result.alerts)]
            self._failure = ""
            selected = self._hazard_name
            self._hazards.Set(choices)
            self._hazards.SetSelection(choices.index(selected) if selected in choices else 0)
            self._refresh_rows(announce=True)

        self._submit(
            work,
            arrived,
            failed=lambda: self._load_failed(
                "The alert feed could not be checked. Try Load Alerts again."
            ),
        )

    def _load_failed(self, text: str) -> None:
        if self._result is not None:
            self._stale = True
            self._failure = text
            self._refresh_rows(announce=True)
        else:
            self._status_text(text, speak=True)

    def _refresh_rows(self, *, announce: bool = False) -> None:
        previous = self._selected()
        result = self._result
        selected_severity = self._severity.GetSelection()
        severity = _SEVERITIES[selected_severity] if selected_severity > 0 else ""
        hazard = self._hazards.GetStringSelection() if self._hazards.GetSelection() > 0 else ""
        self._visible = (
            browser.filtered(result.alerts, self._filter.GetValue(), severity, hazard=hazard)
            if result
            else []
        )
        self._rows.Set([_alert_list_label(alert) for alert in self._visible])
        if self._visible:
            index = next(
                (
                    i
                    for i, alert in enumerate(self._visible)
                    if previous and previous.id == alert.id
                ),
                0,
            )
            self._rows.SetSelection(index)
        self._preview_selected()
        self._digest.Enable(bool(self._visible))
        if result:
            source = f" Source: {result.source}." if result.source else ""
            checked = result.checked.astimezone().strftime("%b %d, %I:%M %p %Z")
            if result.problem and not self._visible:
                count = "No verified matches."
            elif result.alerts and not self._visible:
                count = "No active alerts match these filters."
            elif not self._visible:
                count = "No active alerts."
            else:
                total = len(self._visible)
                count = f"{total} matching active alert{'s' if total != 1 else ''}."
            lead = "Earlier results. " if self._stale else ""
            details = " ".join(part for part in (result.problem, self._failure) if part)
            status = f"{lead}{result.area}. {count}{source} Checked {checked}. {details}"
            self._status_text(status.strip(), speak=announce)
        else:
            self._status_text("Choose a scope and select Load Alerts.")

    def _hazard_changed(self) -> None:
        self._hazard_name = (
            self._hazards.GetStringSelection() if self._hazards.GetSelection() > 0 else ""
        )
        self._refresh_rows(announce=True)

    def _save_filters(self) -> None:
        settings = load_settings(self._data_dir)
        index = self._severity.GetSelection()
        settings.alert_browser_severity = _SEVERITIES[index] if index > 0 else ""
        settings.alert_browser_hazard = self._hazard_name
        settings.alert_browser_filter = self._filter.GetValue()
        try:
            save_settings(self._data_dir, settings)
        except OSError:
            self._announce("The alert browser filters could not be saved.")
            return
        self._announce("Saved the default alert browser filters.")

    def _show_digest(self) -> None:
        text = browser.hazard_digest(self._visible)
        if not text or self._result is None:
            return
        TextReportDialog(
            self.dialog,
            intro=self._status.GetValue(),
            text=text,
            box_name="Hazard summary",
            box_help="Each line summarizes one matching hazard.",
            credits=self._result.source,
            announce_cb=self._announce,
            title="Weather Hazard Summary",
        ).show()

    def _selected(self) -> WeatherAlert | None:
        index = self._rows.GetSelection()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def _preview_selected(self) -> None:
        alert = self._selected()
        self._open.Enable(alert is not None)
        brief = "\n".join(filter(None, (alert.headline, alert.area_description))) if alert else ""
        self._preview.ChangeValue(brief)
        self._preview.SetInsertionPoint(0)

    def _row_key(self, event: Any) -> None:
        if self._rows.HasFocus() and event.GetKeyCode() in (
            self._wx.WXK_RETURN,
            self._wx.WXK_NUMPAD_ENTER,
        ):
            self._open_selected()
        else:
            event.Skip()

    def _open_selected(self) -> None:
        alert, result = self._selected(), self._result
        if alert is None or result is None:
            return

        def show(full: WeatherAlert | None) -> None:
            if full is None:
                self._announce(
                    "The issuer no longer lists this warning as active. Load Alerts to check again."
                )
                return
            text = alert_text.window_text(full)
            if full is alert and alert.id in result.detail_rows:
                text = f"Full alert text is unavailable. The feed summary follows.\n\n{text}"
            TextReportDialog(
                self.dialog,
                intro=full.event,
                text=text,
                box_name="Official alert details",
                box_help="Read the original alert and instructions with the arrow keys.",
                title="Official Weather Alert Details",
                credits=result.source,
                announce_cb=self._announce,
            ).show()

        row = result.detail_rows.get(alert.id)
        if row is None:
            show(alert)
            return
        self._announce("Opening the issuer's full alert.")
        self._submit(
            lambda: browser.european_detail(row, self._data_dir, source=result.source),
            show,
            failed=lambda: show(alert),
        )
