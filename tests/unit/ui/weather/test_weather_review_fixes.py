"""Eleven Weather bugs found while the 3.0.0 documentation was written (3920-3931).

Each test names the bug it pins. They were written to fail on the code that
shipped before the fixes: a setting that did nothing, a chord claimed twice, a
range cut without a word.
"""

from __future__ import annotations

import ast
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from quill.core.weather import alert_delivery, history, monitor, render
from quill.core.weather.alert_rules import AlertChoices
from quill.core.weather.models import (
    CurrentConditions,
    ForecastPeriod,
    WeatherAlert,
    WeatherLocation,
    WeatherReport,
)
from quill.core.weather.settings import WeatherSettings
from tests.wx_session import shared_wx_app

ROOT = Path(__file__).resolve().parents[4]


def _alert(event: str, severity: str, ident: str = "") -> WeatherAlert:
    return WeatherAlert(
        id=ident or event, event=event, severity=severity, urgency="Expected", headline=event
    )


def _report(alerts: list[WeatherAlert], observed: str = "") -> WeatherReport:
    return WeatherReport(
        location=WeatherLocation("Home", 32.2, -110.9),
        current=CurrentConditions(
            text_description="Sunny", temperature_f=70.0, observed_at=observed
        ),
        alerts=alerts,
    )


# -- 3922: the start summary ---------------------------------------------------


@pytest.mark.parametrize(
    ("fast", "phrase"),
    [
        (60, "every minute"),
        (120, "every 2 minutes"),
        (45, "every 45 seconds"),
    ],
)
def test_3922_the_start_summary_says_minutes_in_words(fast: int, phrase: str) -> None:
    config = monitor.MonitorConfig(interval_minutes=10, fast_interval_seconds=fast)
    said = config.cadence_phrase()
    assert phrase in said
    assert "minute(s)" not in said


# -- 3925 and 3926: the Quick Weather line -------------------------------------


def test_3925_quick_weather_says_how_old_the_reading_is() -> None:
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    observed = (now - timedelta(minutes=25)).isoformat()
    line = render.quick_weather_line(_report([], observed), WeatherSettings(), now=now)
    assert "25 minutes old" in line


def test_3925_quick_weather_leaves_the_age_out_when_the_box_is_clear() -> None:
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    observed = (now - timedelta(minutes=25)).isoformat()
    settings = WeatherSettings(quick_include_data_age=False)
    assert "old" not in render.quick_weather_line(_report([], observed), settings, now=now)


def test_3925_a_fresh_reading_is_just_now() -> None:
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    line = render.quick_weather_line(_report([], now.isoformat()), WeatherSettings(), now=now)
    assert "from just now" in line


def test_3926_quick_weather_counts_the_alerts_weather_now_shows() -> None:
    alerts = [_alert("Tornado Warning", "Extreme"), _alert("Wind Advisory", "Minor")]
    settings = WeatherSettings(alert_severity_floor="Severe")
    line = render.quick_weather_line(_report(alerts), settings)
    assert "There is 1 active alert." in line
    assert "Tornado Warning" in line
    assert "Wind Advisory" not in line


def test_3926_a_hidden_event_is_not_counted_or_named() -> None:
    alerts = [_alert("Special Weather Statement", "Moderate"), _alert("Flood Watch", "Moderate")]
    settings = WeatherSettings(muted_events=["Special Weather Statement"])
    line = render.quick_weather_line(_report(alerts), settings)
    assert "There is 1 active alert." in line
    assert "Flood Watch" in line


def test_3926_when_everything_is_filtered_there_are_no_active_alerts() -> None:
    settings = WeatherSettings(alert_severity_floor="Extreme")
    line = render.quick_weather_line(_report([_alert("Wind Advisory", "Minor")]), settings)
    assert "There are no active alerts." in line


# -- 3927: the Settings alert filters apply to speech and sound too ------------


def _plan(passes) -> alert_delivery.PollPlan:
    from quill.core.weather.monitor import MonitorState, apply_poll

    state = MonitorState()
    apply_poll(state, [])  # a quiet baseline
    current = [_alert("Tornado Warning", "Extreme", "a"), _alert("Wind Advisory", "Minor", "b")]
    update = apply_poll(state, current)
    return alert_delivery.plan_poll(
        update, current, state, "home", AlertChoices(), None, "", passes
    )


def test_3927_without_settings_filters_both_alerts_are_spoken() -> None:
    plan = _plan(None)
    assert {d.alert.id for d in plan.speak} == {"a", "b"}


def test_3927_an_alert_the_settings_filter_hides_is_not_spoken_or_sounded() -> None:
    settings = WeatherSettings(alert_severity_floor="Severe")
    plan = _plan(lambda a: settings.alert_passes(a.severity, a.event))
    assert [d.alert.id for d in plan.speak] == ["a"]
    assert [d.alert.id for d in plan.sounds] == ["a"]
    assert [d.alert.id for d in plan.hidden] == ["b"]
    assert plan.hidden[0].reason == "your Settings alert filters"


def test_3927_a_hidden_event_name_is_not_spoken() -> None:
    settings = WeatherSettings(muted_events=["tornado warning"])
    plan = _plan(lambda a: settings.alert_passes(a.severity, a.event))
    assert [d.alert.id for d in plan.speak] == ["b"]


def test_3927_hidden_ids_follow_the_filter_too() -> None:
    settings = WeatherSettings(alert_severity_floor="Severe")
    current = [_alert("Wind Advisory", "Minor", "b")]
    hidden = alert_delivery.hidden_ids(
        current,
        "home",
        AlertChoices(),
        None,
        "",
        lambda a: settings.alert_passes(a.severity, a.event),
    )
    assert hidden == {"b"}


# -- 3928: the hourly help says what a row holds -------------------------------


def test_3928_no_hourly_help_promises_wind() -> None:
    for name in ("weather_center_dialog.py", "settings_dialog.py"):
        text = (ROOT / "quill" / "ui" / "weather" / name).read_text(encoding="utf-8")
        flat = " ".join(text.split())
        assert "temperature, sky, and wind" not in flat, name


# -- 3929: nothing says Weather is US-only --------------------------------------


def test_3929_the_getting_started_line_does_not_say_us_only() -> None:
    from quill.apps import weather_first_task
    from quill.ui.weather.center_text import NO_LOCATIONS

    assert "US place" not in NO_LOCATIONS
    assert "US place" not in weather_first_task.ADD_LOCATION.does
    assert "anywhere in the world" in NO_LOCATIONS


def test_3929_the_feed_status_intro_names_more_than_the_us_service() -> None:
    from quill.core.weather import surface_help

    text = (ROOT / "quill" / "ui" / "weather" / "feed_status_dialog.py").read_text(encoding="utf-8")
    flat = " ".join(text.split())
    assert "reach the National Weather Service," not in flat
    assert "MeteoAlarm" in flat
    assert "reach the National Weather Service, and the last" not in " ".join(
        str(surface_help.__dict__.get("CONTROL_HELP", "")).split()
    )


# -- 3930: a long History range says it was shortened ---------------------------


def test_3930_a_range_over_a_year_says_so() -> None:
    today = date(2026, 11, 30)
    note = history.range_trim_note(date(2020, 1, 1), date(2024, 12, 31), today)
    assert "at most 366 days" in note
    assert "2020-01-01 to 2020-12-31" in note


def test_3930_a_range_inside_a_year_is_not_annotated() -> None:
    today = date(2026, 11, 30)
    assert history.range_trim_note(date(2024, 1, 1), date(2024, 6, 30), today) == ""


def test_3930_dates_outside_1940_to_today_are_said_too() -> None:
    today = date(2026, 11, 30)
    note = history.range_trim_note(date(1930, 1, 1), date(1940, 1, 10), today)
    assert "1940" in note
    assert history.range_trim_note(date(2026, 11, 1), date(2027, 3, 1), today) != ""


def test_3930_the_lookup_summary_leads_with_the_note(tmp_path: Path) -> None:
    from quill.core.weather import history_service

    class _Result:
        days: list = []
        failed: list = []
        sources: list = []

        def failures(self):
            return []

    query = history_service.Query(
        kind="range", start=date(2020, 1, 1), end=date(2024, 12, 31), years=1
    )
    seen: dict = {}

    def fake_fetch(lat, lon, wanted, **_kw):
        seen["wanted"] = wanted
        return _Result()

    original = history.fetch_days
    history.fetch_days = fake_fetch  # type: ignore[assignment]
    try:
        lookup = history_service.look_up(
            query,
            latitude=1.0,
            longitude=2.0,
            place="Home",
            unit="F",
            data_dir=tmp_path,
            today=date(2026, 11, 30),
            now=0.0,
        )
    finally:
        history.fetch_days = original  # type: ignore[assignment]
    assert len(seen["wanted"]) == 366
    assert lookup.summary.startswith("A range can be at most 366 days")


# -- 3920: no chord claimed twice in Quill Weather's menu bar --------------------


def _accelerators(menu_bar) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []

    def walk(menu) -> None:
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
                continue
            label = item.GetItemLabel()
            if "\t" in label:
                title, _tab, chord = label.partition("\t")
                found.append((chord.strip().lower(), title))

    for index in range(menu_bar.GetMenuCount()):
        walk(menu_bar.GetMenu(index))
    return found


def test_3920_quill_weather_menu_bar_claims_no_chord_twice(
    quill_data_dir, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps.weather import WeatherAppFrame

    app = shared_wx_app()
    frame = WeatherAppFrame(safe_mode=True)
    try:
        chords = _accelerators(frame.frame.GetMenuBar())
    finally:
        WeatherAppFrame._weather_app_shutdown(frame)
        frame.frame.Destroy()
        app.Destroy()
    seen: dict[str, str] = {}
    clashes = []
    for chord, title in chords:
        if chord in seen:
            clashes.append(f"{chord}: {seen[chord]} and {title}")
        seen[chord] = title
    assert clashes == []
    assert any("hide key" in title.lower() for _c, title in chords)


def test_3920_alert_feed_status_does_not_take_the_show_and_hide_chord() -> None:
    from quill.core.app_keymaps import APP_KEYMAPS

    assert APP_KEYMAPS["weather"]["weather.feed_status"] != "Ctrl+Alt+Shift+H"


# -- 3931: every Settings check box has authored F1 help --------------------------


def test_3931_every_settings_check_box_gets_help_where_it_is_built() -> None:
    path = ROOT / "quill" / "ui" / "weather" / "settings_dialog.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    checked = 0
    for func in ast.walk(tree):
        if not isinstance(func, ast.FunctionDef):
            continue
        builds = [
            n
            for n in ast.walk(func)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "CheckBox"
        ]
        if not builds:
            continue
        checked += len(builds)
        helps = [
            n
            for n in ast.walk(func)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "SetHelpText"
        ]
        assert helps, f"{func.name} builds a CheckBox and never calls SetHelpText"
    assert checked >= 1


def test_3931_a_check_box_carries_its_help_text(tmp_path: Path) -> None:
    from quill.ui.weather.settings_dialog import DETAIL_HELP, WeatherSettingsDialog

    shared_wx_app()
    dlg = WeatherSettingsDialog(None, settings=WeatherSettings(), data_dir=tmp_path)
    try:
        for attr, box in dlg._detail_checks.items():
            assert box.GetHelpText() == DETAIL_HELP[attr]
            assert box.GetHelpText().strip()
        for box in (
            dlg._detailed,
            dlg._announce_open,
            dlg._refresh_open,
            dlg._q_age,
            dlg._alert_sound,
        ):
            assert box.GetHelpText().strip()
    finally:
        dlg.dialog.Destroy()


# -- 3923 and 3924: Settings that now do what they say ----------------------------


class _Tasks:
    def __init__(self) -> None:
        self.submitted: list = []

    def submit(self, _name, _work, *, on_success=None, on_failure=None):
        self.submitted.append(on_success)


@pytest.fixture
def center(tmp_path):
    from quill.ui.weather.weather_center_dialog import WeatherCenterDialog

    shared_wx_app()
    said: list[str] = []
    tasks = _Tasks()
    dlg = WeatherCenterDialog(
        None, data_dir=tmp_path, task_manager=tasks, safe_mode=False, announce_cb=said.append
    )
    dlg.said = said
    dlg.tasks = tasks
    yield dlg
    dlg._auto.stop()
    dlg.dialog.Destroy()


def test_3923_refresh_every_starts_a_timer_at_that_interval(center) -> None:
    center._store.locations.append(WeatherLocation("Home", 32.2, -110.9, id="h"))
    center._settings.refresh_minutes = 3
    center._restart_auto_refresh()
    assert center._auto.is_running()
    assert center._auto.interval_ms() == 3 * 60_000


def test_3923_no_places_means_no_timer(center) -> None:
    center._restart_auto_refresh()
    assert not center._auto.is_running()


def test_3923_an_automatic_refresh_is_quiet(center, monkeypatch) -> None:
    place = WeatherLocation("Home", 32.2, -110.9, id="h")
    monkeypatch.setattr(center, "_current_location", lambda: place)
    center._on_auto_refresh()
    assert len(center.tasks.submitted) == 1  # it fetched
    assert center.said == []  # and said nothing while it did


def test_3923_the_button_still_announces_loading(center, monkeypatch) -> None:
    place = WeatherLocation("Home", 32.2, -110.9, id="h")
    monkeypatch.setattr(center, "_current_location", lambda: place)
    center._refresh()
    assert any("Loading weather for Home" in s for s in center.said)


def test_3924_the_detail_box_follows_the_setting(center) -> None:
    report = WeatherReport(
        location=WeatherLocation("Home", 32.2, -110.9),
        periods=[ForecastPeriod("Today", 80, "F", "Sunny", detailed_forecast="Sunny all day")],
        office="TWC",
    )
    center._render_report(report.location, report)
    assert center._period_detail.IsShown()
    center._settings.show_detailed_forecast = False
    center._render_report(report.location, report, fetched=False)
    assert not center._period_detail.IsShown()
    assert not center._period_detail_label.IsShown()
