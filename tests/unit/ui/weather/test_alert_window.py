"""The Weather Alert window (2026-12-01): an alert in its own words, in front,
focus in the text, Close and Escape close it, and several alerts are pages of
one window rather than a stack of windows."""

from __future__ import annotations

import time
from typing import Any

import pytest

from quill.core.weather.models import WeatherAlert
from quill.ui.weather import alert_window
from quill.ui.weather.alert_window import WeatherAlertWindow

wx = pytest.importorskip("wx")

DESCRIPTION = "* WHAT...Southwest winds 20 to 30 mph with gusts up to 45 mph."
INSTRUCTION = "Use extra caution when driving, especially if operating a high profile vehicle."


def _alert(i: str, event: str = "Wind Advisory") -> WeatherAlert:
    return WeatherAlert(
        id=i,
        event=event,
        severity="Moderate",
        description=DESCRIPTION,
        instruction=INSTRUCTION,
        area_description="Tucson Metro Area",
        ends="2026-12-02T11:00:00-07:00",
    )


@pytest.fixture
def window(wx_session_app: Any) -> Any:
    said: list[str] = []
    closed: list[bool] = []
    win = WeatherAlertWindow(
        wx, announce=lambda m, **_k: said.append(m), on_closed=lambda: closed.append(True)
    )
    win.said = said  # type: ignore[attr-defined]
    win.closed_calls = closed  # type: ignore[attr-defined]
    yield win
    if win.alive:
        win.frame.Destroy()


def test_one_alert_is_titled_by_its_event_and_shows_its_own_words(window: Any) -> None:
    window.add([_alert("a")], "Tucson")
    assert window.frame.GetTitle() == "Weather Alert: Wind Advisory"
    text = window.text.GetValue()
    assert DESCRIPTION in text and INSTRUCTION in text
    assert window.text.GetName() == "Alert text"
    assert not window.next_btn.IsEnabled() and not window.prev_btn.IsEnabled()


def test_the_text_is_a_large_read_only_multiline_field(window: Any) -> None:
    style = window.text.GetWindowStyleFlag()
    for flag in (wx.TE_MULTILINE, wx.TE_READONLY):
        assert style & flag
    # Plain EDIT, not RichEdit: JAWS shows RichEdit blank on a braille display.
    assert not style & wx.TE_RICH2
    size = window.text.GetMinSize()
    assert size.width >= window.text.GetCharWidth() * 60
    assert size.height >= window.text.GetCharHeight() * 15


def test_present_puts_focus_in_the_text_at_the_start(window: Any, monkeypatch) -> None:
    from quill.platform.windows import foreground

    taken: list[int] = []
    monkeypatch.setattr(foreground, "force_foreground_window", taken.append)
    window.add([_alert("a")], "Tucson")
    window.present()
    assert taken == [int(window.frame.GetHandle())]  # in front, even from the tray
    wx.SafeYield()
    assert window.frame.IsShown()
    assert window.text.GetInsertionPoint() == 0
    assert window.said == []  # the reader says the title and the field (GATE-13)


def _opened_long_ago(window: Any) -> None:
    window._opened_at = time.monotonic() - 60  # past the first batch


def test_one_poll_with_several_alerts_is_one_window_with_pages(window: Any) -> None:
    window.add([_alert("b", "Tornado Warning"), _alert("c", "Flood Watch")], "Tucson")
    assert window.frame.GetTitle() == "Weather Alert: Tornado Warning"  # no position twice
    assert window.text.GetName() == "Alert 1 of 2"
    assert window.next_btn.IsEnabled() and window.prev_btn.IsEnabled()
    window.go(1)
    assert window.frame.GetTitle() == "Weather Alert: Flood Watch"
    assert window.text.GetName() == "Alert 2 of 2"
    window.go(1)
    assert window.index == 0


def test_a_second_place_in_the_same_check_joins_quietly_at_the_end(window: Any) -> None:
    window.add([_alert("a")], "Tucson")
    window._opened_at = time.monotonic()
    window.text.SetInsertionPoint(20)
    fresh = window.add([_alert("b", "Flood Watch")], "Reno")
    window.present(newer=None)
    assert [p.alert.id for p in window.pages] == ["a", "b"] and window.index == 0
    assert [a.id for a in fresh] == ["b"]


def test_a_newer_alert_goes_first_without_moving_the_reader(window: Any) -> None:
    window.add([_alert("a")], "Tucson")
    _opened_long_ago(window)
    window.text.SetInsertionPoint(20)
    fresh = window.add([_alert("t", "Tornado Warning")], "Tucson")
    assert [p.alert.id for p in window.pages] == ["t", "a"]
    assert window.index == 1  # still the page being read
    assert window.text.GetInsertionPoint() == 20  # and the caret where it was
    assert window.text.GetName() == "Alert 2 of 2"
    assert window.newer_line(fresh) == (
        "New alert: Tornado Warning, alert 1 of 2. Previous, Alt+P, goes back to it."
    )


def test_an_alert_added_again_is_not_listed_twice(window: Any) -> None:
    window.add([_alert("a"), _alert("b", "Flood Watch")], "Tucson")
    _opened_long_ago(window)
    assert window.add([_alert("b", "Flood Watch")], "Tucson") == []
    assert [p.alert.id for p in window.pages] == ["a", "b"]


def test_escape_right_after_taking_the_foreground_is_ignored(window: Any) -> None:
    window.add([_alert("a")], "Tucson")
    window._presented_at = time.monotonic()
    window.frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, wx.ID_CANCEL))
    assert window.alive  # an Escape meant for another program
    window._presented_at -= 5
    window.frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, wx.ID_CANCEL))
    assert not window.alive


def test_the_close_button_closes_and_reports_it(window: Any) -> None:
    window.add([_alert("a")], "Tucson")
    assert window.close_btn.GetId() == wx.ID_CANCEL
    assert window.close_btn.GetLabel() == "Close"  # no access key (GATE-14)
    window.close_btn.ProcessEvent(wx.CommandEvent(wx.wxEVT_BUTTON, window.close_btn.GetId()))
    assert not window.alive and window.closed_calls == [True]


def test_escape_closes(window: Any) -> None:
    window.add([_alert("a")], "Tucson")
    window.frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, wx.ID_CANCEL))
    assert not window.alive


def test_every_control_has_f1_help(window: Any) -> None:
    for control in (
        window.text,
        window.prev_btn,
        window.next_btn,
        window.copy_btn,
        window.close_btn,
    ):
        assert control.GetHelpText()


def test_the_title_has_an_f1_purpose() -> None:
    from quill.core.weather import surface_help

    assert surface_help.is_known_title("Weather Alert")
    assert surface_help.is_known_title("Weather Alert: Wind Advisory")
    assert "own words" in surface_help.purpose_for_title("Weather Alert: Wind Advisory")


def test_page_title_and_name_helpers() -> None:
    pages = [alert_window.AlertPage(_alert("a"), "Tucson")]
    assert alert_window.page_title(pages * 2, 1) == "Weather Alert: Wind Advisory"
    assert alert_window.page_title([], 0) == "Weather Alert"
    assert alert_window.field_name(pages * 2, 1) == "Alert 2 of 2"
