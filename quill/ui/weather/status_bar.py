"""Quill Weather's focusable, arrow-navigable status-bar row.

The row follows the QUILL and QUILL Lite contract: F6 or Shift+F6 enters on the
last cell visited, arrows and Home/End move between real controls, Enter
performs the cell's action, and Escape, F6 or Shift+F6 returns to the control
that opened the visit. The buttons refuse keyboard focus while the visit is
closed, so Tab cannot enter the row; Tab or Shift+Tab from a cell closes the
visit and continues traversal in the app.

A native ``wx.StatusBar`` mirrors the row as one unclipped sentence. The row is
the keyboard and accessible-control surface; the native control is what a
screen reader's "read status bar" command looks for on Windows.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.ui.native_status_bar import native_status_text, sync_native_status_bar
from quill.ui.status_bar_role import mark_as_status_bar, mark_as_status_cell

__all__ = ["WeatherStatusBar", "WeatherStatusMixin", "clamp_index"]

_LABEL_CHARS = 20


@dataclass(frozen=True, slots=True)
class CellSpec:
    """One Weather status cell and its action."""

    key: str
    name: str
    text: Callable[[], str]
    activate: Callable[[], None]
    help_text: str


@dataclass(slots=True)
class _Cell:
    spec: CellSpec
    button: Any


def clamp_index(index: int, count: int) -> int:
    """Clamp *index* into ``0..count-1`` (or 0 for an empty row)."""
    if count <= 0:
        return 0
    return max(0, min(index, count - 1))


class WeatherStatusBar:
    """A real-cell status row owned by ``WeatherAppFrame``."""

    def __init__(self, host: object) -> None:
        self._host = host
        self._wx: Any = getattr(host, "_wx", None)
        self._panel: Any = None
        self._cells: list[_Cell] = []
        self._active_index = 0
        self._return_focus: Any = None
        self._inside_bar = False
        self._entering = False
        self._specs = self._build_specs()

    def _build_specs(self) -> list[CellSpec]:
        host = self._host
        return [
            CellSpec(
                key="location",
                name="Location",
                text=lambda: _location_text(host),
                activate=lambda: _call_host(host, "_focus_weather_status_location"),
                help_text=(
                    "The place whose weather is showing. Press Enter to focus the "
                    "Location chooser, or to add a place when none is saved."
                ),
            ),
            CellSpec(
                key="alerts",
                name="Alerts",
                text=lambda: _alert_text(host),
                activate=lambda: _open_alerts(host),
                help_text=(
                    "How many active alerts are in the report now. Press Enter to "
                    "open the active alerts window."
                ),
            ),
            CellSpec(
                key="monitoring",
                name="Monitoring",
                text=lambda: _monitoring_text(host),
                activate=lambda: _call_host(host, "_toggle_and_refresh"),
                help_text=(
                    "Whether background alert monitoring is on and where it watches. "
                    "Press Enter to start or stop it."
                ),
            ),
            CellSpec(
                key="ai",
                name="AI",
                text=lambda: _ai_text(host),
                activate=lambda: _call_host(host, "cmd_ai_choose"),
                help_text=("Which AI is in use. Press Enter to open Choose Your AI."),
            ),
        ]

    # -- construction -------------------------------------------------------

    def build(self, parent: Any) -> Any:
        """Build the row below Weather's report and return its panel."""
        wx = self._wx
        bar = self

        class _CellButton(wx.Button):
            def AcceptsFocus(self) -> bool:  # noqa: N802 - wx override
                return bar._inside_bar

            def AcceptsFocusFromKeyboard(self) -> bool:  # noqa: N802 - wx override
                return bar._inside_bar

        class _BarPanel(wx.Panel):
            def AcceptsFocus(self) -> bool:  # noqa: N802 - wx override
                return bar._inside_bar

            def AcceptsFocusFromKeyboard(self) -> bool:  # noqa: N802 - wx override
                return bar._inside_bar

        # Match QUILL and QUILL Lite: the rich row is display-only until F6
        # explicitly focuses a cell. A nested TAB_TRAVERSAL panel lets wxMSW
        # enter its descendants from the surrounding app's Tab route.
        panel = _BarPanel(parent, style=0)
        panel.SetName("Status bar")
        mark_as_status_bar(wx, panel)
        sizer = wx.BoxSizer(wx.HORIZONTAL)
        self._panel = panel
        self._cells = []
        for spec in self._specs:
            label, name = self._face(spec)
            button = _CellButton(panel, label=label, style=wx.BU_EXACTFIT | wx.WANTS_CHARS)
            button.SetName(name)
            mark_as_status_cell(wx, button)
            button.SetHelpText(spec.help_text)
            button.Bind(wx.EVT_LEFT_DOWN, self._on_cell_mouse_down)
            button.Bind(wx.EVT_BUTTON, lambda _e, item=spec: self._activate(item))
            button.Bind(wx.EVT_KEY_DOWN, lambda e, item=spec: self._on_key_down(e, item))
            button.Bind(wx.EVT_SET_FOCUS, lambda e, item=spec: self._on_cell_focus(e, item))
            button.Bind(wx.EVT_KILL_FOCUS, self._on_cell_blur)
            sizer.Add(button, 0, wx.ALL, 2)
            self._cells.append(_Cell(spec=spec, button=button))
        panel.SetSizer(sizer)
        self._set_tab_focus_enabled(False)
        self.refresh()
        return panel

    # -- values and native mirror ------------------------------------------

    def _value(self, spec: CellSpec) -> str:
        try:
            return str(spec.text() or "").strip()
        except Exception:  # noqa: BLE001 - a status cell must never break the app
            return ""

    def _face(self, spec: CellSpec) -> tuple[str, str]:
        value = self._value(spec)
        # ai_status_text() is already "AI: ...", so avoid "AI: AI: ...".
        if value.casefold() == spec.name.casefold() or value.lower().startswith(
            f"{spec.name.lower()}:"
        ):
            full = value
        else:
            full = f"{spec.name}: {value}" if value else spec.name
        name = full
        clipped = full
        if len(clipped) > _LABEL_CHARS:
            clipped = clipped[: _LABEL_CHARS - 3].rstrip() + "..."
        return clipped.replace("&", "&&"), name

    def refresh(self) -> None:
        """Repaint changed cells and mirror their full values to the native bar."""
        native: list[str] = []
        for cell in self._cells:
            try:
                label, name = self._face(cell.spec)
                if cell.button.GetLabel() != label:
                    cell.button.SetLabel(label)
                if cell.button.GetName() != name:
                    cell.button.SetName(name)
                native.append(name)
            except RuntimeError:
                continue
        panel = self._panel
        if panel is not None:
            try:
                panel.Layout()
            except RuntimeError:
                pass
        sync_native_status_bar(getattr(self._host, "frame", None), native_status_text(native))

    def is_shown(self) -> bool:
        return bool(self._panel is not None and self._panel.IsShown())

    def has_focus(self) -> bool:
        wx = self._wx
        if wx is None or not self._cells:
            return False
        focused = wx.Window.FindFocus()
        return any(cell.button is focused for cell in self._cells)

    # -- focus --------------------------------------------------------------

    def focus_bar(self, return_focus: object | None = None) -> None:
        """F6 or Shift+F6 entry; remember the control to return to."""
        if not self._cells or not self.is_shown():
            return
        self.refresh()
        if self.has_focus():
            self.leave_bar()
            return
        self._return_focus = return_focus
        if self._return_focus is None and self._wx is not None:
            self._return_focus = self._wx.Window.FindFocus()
        self._entering = True
        self._inside_bar = True
        self._set_tab_focus_enabled(True)
        self._focus_cell(self._active_index)

    def leave_bar(self) -> None:
        """F6, Shift+F6 or Escape: return quietly to the prior control."""
        self._inside_bar = False
        self._set_tab_focus_enabled(False)
        target = self._return_focus
        if target is not None:
            try:
                target.SetFocus()
                return
            except RuntimeError:
                pass
        _call_host(self._host, "_focus_initial_control")

    def _focus_cell(self, index: int) -> None:
        if not self._cells:
            return
        self._active_index = clamp_index(index, len(self._cells))
        self._cells[self._active_index].button.SetFocus()

    def _cell_index(self, spec: CellSpec) -> int:
        return next(
            (index for index, cell in enumerate(self._cells) if cell.spec.key == spec.key), 0
        )

    def _on_cell_focus(self, event: Any, spec: CellSpec) -> None:
        self._inside_bar = True
        self._set_tab_focus_enabled(True)
        self._active_index = self._cell_index(spec)
        entering = self._entering
        self._entering = False
        if entering:
            # Focus itself supplies the cell's name, role and value (GATE-13).
            # The row identity is the one fact the screen reader cannot infer.
            _call_host(self._host, "_announce", "Status bar")
        event.Skip()

    def _on_cell_mouse_down(self, event: Any) -> None:
        """A click opens the F6-style visit before wx attempts button focus."""
        if not self._inside_bar and self._wx is not None:
            self._return_focus = self._wx.Window.FindFocus()
        self._inside_bar = True
        self._set_tab_focus_enabled(True)
        event.Skip()

    def _on_cell_blur(self, event: Any) -> None:
        gaining = None
        get_window = getattr(event, "GetWindow", None)
        if callable(get_window):
            gaining = get_window()
        if gaining is not None and self._is_bar_window(gaining):
            event.Skip()
            return
        wx = self._wx
        call_after = getattr(wx, "CallAfter", None) if wx is not None else None
        if callable(call_after):
            call_after(self._close_visit_if_focus_left)
        else:
            self._close_visit_if_focus_left()
        event.Skip()

    def _close_visit_if_focus_left(self) -> None:
        wx = self._wx
        if wx is None:
            return
        focused = wx.Window.FindFocus()
        if not self._is_bar_window(focused):
            self._inside_bar = False
            self._set_tab_focus_enabled(False)

    def _is_bar_window(self, window: Any) -> bool:
        return window is self._panel or any(cell.button is window for cell in self._cells)

    def _set_tab_focus_enabled(self, enabled: bool) -> None:
        """Remove the row from wx's native focus graph while its visit is closed."""
        windows: list[Any] = [self._panel, *(cell.button for cell in self._cells)]
        for window in windows:
            if window is None:
                continue
            name = "EnableFocusFromKeyboard" if enabled else "DisableFocusFromKeyboard"
            method = getattr(window, name, None)
            if callable(method):
                method()

    # -- navigation and activation -----------------------------------------

    def _on_key_down(self, event: Any, spec: CellSpec) -> None:
        wx = self._wx
        code = event.GetKeyCode()
        index = self._cell_index(spec)
        if code in (wx.WXK_LEFT, wx.WXK_UP):
            self._focus_cell(index - 1)
            return
        if code in (wx.WXK_RIGHT, wx.WXK_DOWN):
            self._focus_cell(index + 1)
            return
        if code == wx.WXK_HOME:
            self._focus_cell(0)
            return
        if code == wx.WXK_END:
            self._focus_cell(len(self._cells) - 1)
            return
        if code == wx.WXK_TAB:
            # Tab never walks from cell to cell: arrows do that inside F6 mode.
            # Return to the control that opened the visit rather than asking a
            # display-only panel to participate in wx's traversal graph.
            self.leave_bar()
            return
        if code in (wx.WXK_ESCAPE, wx.WXK_F6):
            self.leave_bar()
            return
        if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER, wx.WXK_SPACE):
            self._activate(spec)
            return
        event.Skip()

    def _activate(self, spec: CellSpec) -> None:
        try:
            spec.activate()
        except Exception:  # noqa: BLE001 - one cell action must not close Weather
            _call_host(self._host, "_announce", f"Could not open {spec.name}.")


class WeatherStatusMixin:
    """Weather's small status-bar glue, kept out of the app shell module."""

    def _build_weather_status_bar(self, panel: Any, root: Any) -> None:
        import wx

        self._weather_status_bar = WeatherStatusBar(self)
        root.Add(self._weather_status_bar.build(panel), 0, wx.EXPAND | wx.ALL, 8)

    def _refresh_weather_status_cells(self) -> None:
        bar = getattr(self, "_weather_status_bar", None)
        if bar is not None:
            bar.refresh()

    def _refresh_ai_line(self) -> None:
        """The shared AI adapter refreshes Weather's AI status cell now."""
        self._refresh_weather_status_cells()

    def _focus_weather_status_location(self) -> None:
        """Location cell: focus the chooser, or offer Add Location."""
        if self._home_location() is None:  # type: ignore[attr-defined]
            self.open_weather_add_location()  # type: ignore[attr-defined]
            return
        self._home_choice.SetFocus()  # type: ignore[attr-defined]

    def _focus_weather_status_bar(self) -> None:
        bar = getattr(self, "_weather_status_bar", None)
        if bar is not None:
            bar.focus_bar(self._wx.Window.FindFocus())  # type: ignore[attr-defined]

    def _weather_app_tab_controls(self) -> list[Any]:
        """The normal app controls; the rich status row is intentionally absent."""
        controls: list[Any] = []
        line = getattr(getattr(self, "_first_task_line", None), "ctrl", None)
        if line is not None:
            controls.append(line)
        # Screen order. A control added to the home window must be added here
        # too, or Tab walks past it (Show weather was missed this way in 3.1).
        for name in (
            "_home_choice",
            "_home_view",
            "_home_alert_button",
            "_home_rain_details_button",
            "_home_copy_rain_button",
            "_home_report",
        ):
            control = getattr(self, name, None)
            if control is not None:
                controls.append(control)
        usable: list[Any] = []
        for control in controls:
            try:
                if control.IsShown() and control.IsEnabled():
                    usable.append(control)
            except RuntimeError:
                continue
        return usable

    def _handle_weather_app_tab(self, event: Any) -> bool:
        """Keep Tab in the app's ordinary controls, never in the rich row."""
        bar = getattr(self, "_weather_status_bar", None)
        if bar is not None and bar.has_focus():
            bar.leave_bar()
            return True
        controls = self._weather_app_tab_controls()
        if not controls:
            return False
        focused = self._wx.Window.FindFocus()  # type: ignore[attr-defined]
        step = -1 if event.ShiftDown() else 1
        try:
            index = controls.index(focused)
        except ValueError:
            index = len(controls) - 1 if step > 0 else 0
        target = controls[(index + step) % len(controls)]
        try:
            target.SetFocus()
        except RuntimeError:
            self._focus_initial_control()  # type: ignore[attr-defined]
        return True

    def _on_weather_char_hook(self, event: Any) -> None:
        wx = self._wx  # type: ignore[attr-defined]
        code = event.GetKeyCode()
        if code == wx.WXK_F6 and not event.AltDown() and not event.ControlDown():
            self._focus_weather_status_bar()
            return
        if (
            code == wx.WXK_TAB
            and not event.AltDown()
            and not event.ControlDown()
            and self._handle_weather_app_tab(event)
        ):
            return
        event.Skip()

    def _toggle_and_refresh(self) -> None:
        self.toggle_weather_monitoring()  # type: ignore[attr-defined]
        self._refresh_statusbar()  # type: ignore[attr-defined]


def _location_text(host: object) -> str:
    location = _call_value(host, "_home_location", None)
    return str(getattr(location, "label", "") or "No saved place")


def _alert_text(host: object) -> str:
    location = _call_value(host, "_home_location", None)
    if location is None:
        return "No saved place"
    report = getattr(host, "_home_result", None)
    if report is None or getattr(getattr(report, "location", None), "id", None) != getattr(
        location, "id", None
    ):
        return "Not checked"
    rendered_report = getattr(host, "_home_text_is_report", None)
    rendered_place = getattr(host, "_home_text_place", location.id)
    if rendered_report is False or rendered_place != location.id:
        return "Not checked"
    from quill.ui.weather.report_text import alert_status_problem

    if alert_status_problem(report):
        return "Unavailable"
    alert_ids = getattr(host, "_home_alert_ids", None)
    count = len(alert_ids) if alert_ids is not None else len(getattr(report, "alerts", ()) or ())
    return "None active" if count == 0 else f"{count} active"


def _monitoring_text(host: object) -> str:
    checker = getattr(host, "_weather_monitoring_active", None)
    if not callable(checker) or not checker():
        return "Off"
    locations = list(getattr(host, "_weather_monitor_locations", ()) or ())
    if len(locations) == 1:
        return "On (1 place)"
    if locations:
        return f"On for {len(locations)} places"
    return "On"


def _ai_text(host: object) -> str:
    method = getattr(host, "ai_status_text", None)
    try:
        return str(method()) if callable(method) else "Not chosen"
    except Exception:  # noqa: BLE001 - a status read is never fatal
        return "Not chosen"


def _open_alerts(host: object) -> None:
    method = getattr(host, "open_weather_center", None)
    if callable(method):
        method(focus_alerts=True)


def _call_host(host: object, name: str, *args: object) -> None:
    method = getattr(host, name, None)
    if callable(method):
        method(*args)


def _call_value(host: object, name: str, default: object) -> Any:
    method = getattr(host, name, None)
    if not callable(method):
        return default
    try:
        return method()
    except Exception:  # noqa: BLE001 - a readout must stay defensive
        return default
