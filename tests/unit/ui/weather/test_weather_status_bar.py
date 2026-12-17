"""Quill Weather's status row: real cells, one F6 stop, and quiet navigation."""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace

import quill.ui.weather.report_text as report_text
from quill.apps.weather_home import WeatherHomeMixin
from quill.ui.weather import home_views
from quill.ui.weather.status_bar import WeatherStatusBar, WeatherStatusMixin, clamp_index


def _host(**overrides: object) -> SimpleNamespace:
    values: dict[str, object] = {
        "_wx": None,
        "_home_location": lambda: SimpleNamespace(label="Tucson", id="home"),
        "_home_result": None,
        "_weather_monitoring_active": lambda: False,
        "_weather_monitor_locations": [],
        "ai_status_text": lambda: "AI: ChatGPT plan",
        "cmd_ai_choose": lambda: None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _spec(bar: WeatherStatusBar, key: str):
    return next(spec for spec in bar._specs if spec.key == key)


def test_clamp_index_bounds() -> None:
    assert clamp_index(-2, 4) == 0
    assert clamp_index(9, 4) == 3
    assert clamp_index(3, 0) == 0


def test_expected_cells_include_ai_and_the_live_weather_states() -> None:
    bar = WeatherStatusBar(_host())
    assert [spec.key for spec in bar._specs] == [
        "location",
        "alerts",
        "monitoring",
        "ai",
    ]
    assert _spec(bar, "location").text() == "Tucson"
    assert _spec(bar, "alerts").text() == "Not checked"
    assert _spec(bar, "monitoring").text() == "Off"
    assert _spec(bar, "ai").text() == "AI: ChatGPT plan"
    assert bar._face(_spec(bar, "ai")) == ("AI: ChatGPT plan", "AI: ChatGPT plan")


def test_alert_and_monitoring_cells_follow_the_host() -> None:
    place = SimpleNamespace(label="Home", id="home")
    report = SimpleNamespace(location=place, alerts=[object(), object()])
    host = _host(
        _home_location=lambda: place,
        _home_result=report,
        _weather_monitoring_active=lambda: True,
        _weather_monitor_locations=[place, SimpleNamespace(label="Cabin", id="cabin")],
    )
    bar = WeatherStatusBar(host)
    assert _spec(bar, "alerts").text() == "2 active"
    assert _spec(bar, "monitoring").text() == "On for 2 places"


def test_alert_cell_uses_the_reported_filtered_alert_ids() -> None:
    place = SimpleNamespace(label="Home", id="home")
    report = SimpleNamespace(location=place, alerts=[object(), object()])
    host = _host(
        _home_location=lambda: place,
        _home_result=report,
        _home_alert_ids=("visible-alert",),
    )
    assert _spec(WeatherStatusBar(host), "alerts").text() == "1 active"


def test_ai_cell_enter_opens_choose_your_ai() -> None:
    called: list[bool] = []
    bar = WeatherStatusBar(_host(cmd_ai_choose=lambda: called.append(True)))
    bar._activate(_spec(bar, "ai"))
    assert called == [True]


class _Panel:
    def __init__(self) -> None:
        self.navigations: list[int] = []
        self.tab_focus_enabled = True

    def EnableFocusFromKeyboard(self) -> None:  # noqa: N802 - wx shape
        self.tab_focus_enabled = True

    def DisableFocusFromKeyboard(self) -> None:  # noqa: N802 - wx shape
        self.tab_focus_enabled = False

    def Navigate(self, flag: int) -> bool:  # noqa: N802 - wx shape
        self.navigations.append(flag)
        return True


class _Key:
    def __init__(self, code: int, *, shift: bool = False) -> None:
        self.code = code
        self.shift = shift
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx shape
        return self.code

    def ShiftDown(self) -> bool:  # noqa: N802 - wx shape
        return self.shift

    def Skip(self) -> None:  # noqa: N802 - wx shape
        self.skipped = True


def _keys() -> SimpleNamespace:
    return SimpleNamespace(
        WXK_LEFT=314,
        WXK_RIGHT=316,
        WXK_UP=315,
        WXK_DOWN=317,
        WXK_HOME=313,
        WXK_END=312,
        WXK_TAB=9,
        WXK_ESCAPE=27,
        WXK_F6=345,
        WXK_RETURN=13,
        WXK_NUMPAD_ENTER=370,
        WXK_SPACE=32,
        NavigationKeyEvent=SimpleNamespace(IsForward=1, IsBackward=0),
        Window=SimpleNamespace(FindFocus=lambda: "prior control"),
    )


def _nav_bar() -> tuple[WeatherStatusBar, _Panel, list[int]]:
    bar = WeatherStatusBar(_host())
    bar._wx = _keys()
    bar._panel = _Panel()
    bar._cells = [SimpleNamespace(spec=spec, button=_Panel()) for spec in bar._specs]
    focused: list[int] = []
    bar._focus_cell = lambda index: focused.append(index)  # type: ignore[method-assign]
    return bar, bar._panel, focused


def test_tab_leaves_the_bar_but_arrows_home_and_end_stay_inside() -> None:
    bar, panel, focused = _nav_bar()
    current = bar._specs[2]
    bar._on_key_down(_Key(316), current)  # Right
    bar._on_key_down(_Key(314), current)  # Left
    bar._on_key_down(_Key(317), current)  # Down
    bar._on_key_down(_Key(315), current)  # Up
    bar._on_key_down(_Key(313), current)  # Home
    bar._on_key_down(_Key(312), current)  # End
    assert focused == [3, 1, 3, 1, 0, 3]
    assert panel.navigations == []
    focus_calls: list[bool] = []
    bar._return_focus = SimpleNamespace(SetFocus=lambda: focus_calls.append(True))
    for shift in (False, True):
        bar._inside_bar = True
        key = _Key(9, shift=shift)
        bar._on_key_down(key, current)
        assert bar._inside_bar is False
        assert panel.tab_focus_enabled is False
        assert all(cell.button.tab_focus_enabled is False for cell in bar._cells)
        assert key.skipped is False
    assert focus_calls == [True, True]
    assert panel.navigations == []


def test_f6_enables_native_tab_focus_only_while_the_visit_is_open() -> None:
    bar, panel, _focused = _nav_bar()
    bar._set_tab_focus_enabled(False)
    assert panel.tab_focus_enabled is False
    assert all(cell.button.tab_focus_enabled is False for cell in bar._cells)
    bar._inside_bar = True
    bar._set_tab_focus_enabled(True)
    assert panel.tab_focus_enabled is True
    assert all(cell.button.tab_focus_enabled is True for cell in bar._cells)
    bar.leave_bar()
    assert panel.tab_focus_enabled is False
    assert all(cell.button.tab_focus_enabled is False for cell in bar._cells)


def test_mouse_entry_remembers_the_control_to_return_to() -> None:
    bar, _panel, _focused = _nav_bar()
    bar._return_focus = "stale control"
    skipped: list[bool] = []

    bar._on_cell_mouse_down(SimpleNamespace(Skip=lambda: skipped.append(True)))

    assert bar._return_focus == "prior control"
    assert bar._inside_bar is True
    assert skipped == [True]

    bar._on_cell_mouse_down(SimpleNamespace(Skip=lambda: skipped.append(True)))
    assert bar._return_focus == "prior control"
    assert skipped == [True, True]


def test_cells_refuse_normal_tab_focus_until_f6_opens_the_visit() -> None:
    class _FocusableButton:
        def __init__(self, inside: Callable[[], bool]) -> None:
            self._inside = inside

        def AcceptsFocusFromKeyboard(self) -> bool:  # noqa: N802 - wx shape
            return self._inside()

    bar = WeatherStatusBar(_host())
    button = _FocusableButton(lambda: bar._inside_bar)
    assert button.AcceptsFocusFromKeyboard() is False
    bar._inside_bar = True
    assert button.AcceptsFocusFromKeyboard() is True
    bar._inside_bar = False
    assert button.AcceptsFocusFromKeyboard() is False


def test_escape_f6_and_shift_f6_return_to_the_prior_control() -> None:
    bar, _panel, _focused = _nav_bar()
    focus_calls: list[bool] = []
    prior = SimpleNamespace(SetFocus=lambda: focus_calls.append(True))
    bar._return_focus = prior
    bar._on_key_down(_Key(27), bar._specs[0])
    bar._on_key_down(_Key(345), bar._specs[0])
    bar._on_key_down(_Key(345, shift=True), bar._specs[0])
    assert focus_calls == [True, True, True]


def test_f6_and_shift_f6_both_enter_from_the_weather_window() -> None:
    calls: list[bool] = []
    mixin = SimpleNamespace(
        _wx=_keys(),
        _focus_weather_status_bar=lambda: calls.append(True),
    )

    class _CharHook:
        def __init__(self, *, shift: bool) -> None:
            self.shift = shift
            self.skipped = False

        def GetKeyCode(self) -> int:  # noqa: N802 - wx shape
            return 345

        def AltDown(self) -> bool:  # noqa: N802 - wx shape
            return False

        def ControlDown(self) -> bool:  # noqa: N802 - wx shape
            return False

        def ShiftDown(self) -> bool:  # noqa: N802 - wx shape
            return self.shift

        def Skip(self) -> None:  # noqa: N802 - wx shape
            self.skipped = True

    plain = _CharHook(shift=False)
    reverse = _CharHook(shift=True)
    WeatherStatusMixin._on_weather_char_hook(mixin, plain)
    WeatherStatusMixin._on_weather_char_hook(mixin, reverse)
    assert calls == [True, True]
    assert plain.skipped is False
    assert reverse.skipped is False


def test_frame_char_hook_routes_tab_only_through_app_controls() -> None:
    class _Control:
        def __init__(self, *, shown: bool = True, enabled: bool = True) -> None:
            self.shown = shown
            self.enabled = enabled
            self.focused = False

        def IsShown(self) -> bool:  # noqa: N802 - wx shape
            return self.shown

        def IsEnabled(self) -> bool:  # noqa: N802 - wx shape
            return self.enabled

        def SetFocus(self) -> None:  # noqa: N802 - wx shape
            self.focused = True

    first = _Control()
    choice = _Control()
    report = _Control()
    hidden_status = _Control(shown=True)
    focused = [first]
    wx = _keys()
    wx.Window = SimpleNamespace(FindFocus=lambda: focused[0])
    controls = WeatherStatusMixin()
    controls._wx = wx  # type: ignore[attr-defined]
    controls._first_task_line = SimpleNamespace(ctrl=first)  # type: ignore[attr-defined]
    controls._home_choice = choice  # type: ignore[attr-defined]
    controls._home_report = report  # type: ignore[attr-defined]
    controls._weather_status_bar = SimpleNamespace(
        has_focus=lambda: False,
        leave_bar=lambda: None,
    )  # type: ignore[attr-defined]
    controls._focus_weather_status_bar = lambda: None  # type: ignore[attr-defined]

    event = SimpleNamespace(
        GetKeyCode=lambda: wx.WXK_TAB,
        ShiftDown=lambda: False,
        AltDown=lambda: False,
        ControlDown=lambda: False,
        Skip=lambda: (_ for _ in ()).throw(AssertionError("Tab must be consumed")),
    )
    controls._on_weather_char_hook(event)
    assert choice.focused is True
    focused[0] = choice
    controls._on_weather_char_hook(event)
    assert report.focused is True
    assert hidden_status.focused is False


def test_frame_char_hook_returns_from_status_without_native_tab() -> None:
    leaves: list[bool] = []
    wx = _keys()
    wx.Window = SimpleNamespace(FindFocus=lambda: object())
    controls = WeatherStatusMixin()
    controls._wx = wx  # type: ignore[attr-defined]
    controls._weather_status_bar = SimpleNamespace(
        has_focus=lambda: True,
        leave_bar=lambda: leaves.append(True),
    )  # type: ignore[attr-defined]
    controls._first_task_line = None  # type: ignore[attr-defined]
    controls._focus_weather_status_bar = lambda: None  # type: ignore[attr-defined]
    event = SimpleNamespace(
        GetKeyCode=lambda: wx.WXK_TAB,
        ShiftDown=lambda: False,
        AltDown=lambda: False,
        ControlDown=lambda: False,
        Skip=lambda: (_ for _ in ()).throw(AssertionError("Tab must be consumed")),
    )

    controls._on_weather_char_hook(event)

    assert leaves == [True]


def test_place_switch_refreshes_status_after_safe_mode_text_changes() -> None:
    events: list[str] = []
    place = SimpleNamespace(label="Cabin", id="cabin")
    host = SimpleNamespace(
        _safe_mode=True,
        _home_location=lambda: place,
        _refresh_weather_status_cells=lambda: events.append("status"),
        _home_set_text=lambda _text, **_kwargs: events.append("text"),
    )

    WeatherHomeMixin.home_refresh(host)

    assert events == ["text", "status"]


def test_rapid_place_switch_restores_cached_report_before_refresh_status(monkeypatch) -> None:
    place_a = SimpleNamespace(label="Home", id="home")
    place_b = SimpleNamespace(label="Cabin", id="cabin")
    selected = [place_b]
    report = SimpleNamespace(location=place_a)
    monkeypatch.setattr(report_text, "compose_view", lambda *_args: "Weather for Home.")
    monkeypatch.setattr(
        home_views,
        "_place_alerts",
        lambda _host: [
            SimpleNamespace(id="home-alert"),
        ],
    )
    monkeypatch.setattr(home_views, "update_alert_button", lambda *_args: None)
    monkeypatch.setattr(home_views.home_context, "probe", lambda *_args: None)
    submissions: list[str] = []
    status_text: list[str] = []
    host = SimpleNamespace(
        _safe_mode=False,
        _home_location=lambda: selected[0],
        _home_result=report,
        _home_view=SimpleNamespace(GetSelection=lambda: 0),
        _home_checked=None,
        _home_alert_ids=("home-alert",),
        _home_text_place="home",
        _home_text_is_report=True,
        _home_request=0,
        _home_settings=lambda: SimpleNamespace(),
        _weather_data_dir=lambda: ".",
        _task_manager=SimpleNamespace(submit=lambda *args, **kwargs: submissions.append(args[0])),
        _refresh_weather_status_cells=lambda: None,
    )

    def _set_text(
        text: str, *, place_id: str = "", is_report: bool = False, reset_caret: bool = False
    ) -> None:
        host._home_text_place = place_id
        host._home_text_is_report = is_report
        status_text.append(_spec(WeatherStatusBar(host), "alerts").text())
        if text:
            host._rendered_text = text

    host._home_set_text = _set_text
    host._home_redraw = lambda: WeatherHomeMixin._home_redraw(host)

    WeatherHomeMixin.home_refresh(host, automatic=True, say_place=False)
    assert host._home_text_place == "cabin"
    assert host._home_text_is_report is False
    assert status_text[-1] == "Not checked"

    selected[0] = place_a
    WeatherHomeMixin.home_refresh(host, automatic=True, say_place=False)
    assert host._home_text_place == "home"
    assert host._home_text_is_report is True
    assert host._rendered_text == "Weather for Home."
    assert status_text[-1] == "1 active"
    assert submissions == ["weather-home", "weather-home"]


def test_settings_redraw_updates_filtered_alert_ids_and_status(monkeypatch) -> None:
    place = SimpleNamespace(label="Home", id="home")
    report = SimpleNamespace(location=place)
    alert = SimpleNamespace(id="visible-alert")
    monkeypatch.setattr(
        report_text, "compose_view", lambda *_args: "Weather with one visible alert."
    )
    monkeypatch.setattr(home_views, "_place_alerts", lambda _host: [alert])
    button_alerts = []
    monkeypatch.setattr(
        home_views, "update_alert_button", lambda _host, alerts: button_alerts.extend(alerts)
    )
    monkeypatch.setattr(home_views.home_context, "probe", lambda *_args: None)
    calls: list[object] = []
    host = SimpleNamespace(
        _home_location=lambda: place,
        _home_result=report,
        _home_view=SimpleNamespace(GetSelection=lambda: 0),
        _safe_mode=False,
        _home_settings=lambda: SimpleNamespace(),
        _home_checked=None,
        _home_alert_ids=(),
        _home_set_text=lambda text, **kwargs: calls.append((text, kwargs)),
        _refresh_weather_status_cells=lambda: calls.append("status"),
    )

    WeatherHomeMixin._home_redraw(host)

    assert button_alerts == [alert]
    assert host._home_alert_ids == ("visible-alert",)
    assert calls == [
        (
            "Weather with one visible alert.",
            {"place_id": "home", "is_report": True, "reset_caret": False},
        ),
        "status",
    ]


def test_entering_announces_only_the_region() -> None:
    said: list[str] = []
    bar = WeatherStatusBar(_host(_announce=said.append))
    bar._cells = [SimpleNamespace(spec=spec, button=object()) for spec in bar._specs]
    skipped: list[bool] = []
    bar._entering = True
    bar._on_cell_focus(SimpleNamespace(Skip=lambda: skipped.append(True)), bar._specs[1])
    assert said == ["Status bar"]  # the focused button says "Alerts, ..." itself
    assert skipped == [True]
