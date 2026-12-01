"""Alerts in effect when the watch starts (2026-12-01).

Quill Weather started at 06:24 while a Wind Advisory had been in effect since
02:16, and the only notice was "1 active alert right now". The baseline now
splits the active alerts: one never told in an earlier session is delivered like
a new alert; one already told is *named* in the start summary. Pure logic here;
the window and the wx glue are tested in tests/unit/ui.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone

from quill.core.weather import alert_delivery, alert_text, monitor
from quill.core.weather import alert_rules as ar
from quill.core.weather.models import WeatherAlert

WIND = WeatherAlert(
    id="wind",
    event="Wind Advisory",
    severity="Moderate",
    urgency="Expected",
    certainty="Likely",
    headline="Wind Advisory issued December 1 at 2:16AM MST until December 2 at 11:00AM MST",
    description=(
        "* WHAT...Southwest winds 20 to 30 mph with gusts up to 45 mph.\n\n"
        "* WHERE...Tucson Metro Area.\n\n"
        "* WHEN...Until 11 AM MST Wednesday."
    ),
    instruction="Use extra caution when driving, especially if operating a high profile vehicle.",
    area_description="Tucson Metro Area; South Central Pinal County",
    sent="2026-12-01T02:16:00-07:00",
    effective="2026-12-01T02:16:00-07:00",
    expires="2026-12-01T18:00:00-07:00",
    ends="2026-12-02T11:00:00-07:00",
    sender_name="NWS Tucson AZ",
)
#: A fixed "now" well before the Wind Advisory ends, so the weekday is said.
SUNDAY = datetime(2026, 11, 29, 9, 0, tzinfo=timezone(timedelta(hours=-7)))
TORNADO = WeatherAlert(id="tor", event="Tornado Warning", severity="Extreme", urgency="Immediate")


# -- apply_poll -----------------------------------------------------------------


def test_a_baseline_reports_the_alerts_no_earlier_session_told() -> None:
    state = monitor.MonitorState()
    update = monitor.apply_poll(state, [WIND, TORNADO], told_before={"wind"})
    assert update.is_baseline
    assert [a.id for a in update.new_alerts] == ["tor"]
    assert state.known_alert_ids == {"wind", "tor"}


def test_a_baseline_without_the_record_reports_nothing_new_as_before() -> None:
    update = monitor.apply_poll(monitor.MonitorState(), [WIND])
    assert update.is_baseline and update.new_alerts == []


def test_never_told_alerts_come_most_severe_first() -> None:
    update = monitor.apply_poll(monitor.MonitorState(), [WIND, TORNADO], told_before=set())
    assert [a.id for a in update.new_alerts] == ["tor", "wind"]


# -- plan_poll ------------------------------------------------------------------


def _plan(
    current: list[WeatherAlert], told: set[str], *, silenced: str = "", passes=None
) -> alert_delivery.PollPlan:
    state = monitor.MonitorState()
    update = monitor.apply_poll(state, current, told_before=told)
    return alert_delivery.plan_poll(
        update, current, state, "home", ar.AlertChoices(), time(12), silenced, passes
    )


def test_a_never_told_alert_is_planned_like_a_new_one() -> None:
    plan = _plan([WIND], set())
    assert [d.alert.id for d in plan.speak] == ["wind"]
    assert [a.id for a in plan.told_alerts] == ["wind"]


def test_an_already_told_alert_is_only_named() -> None:
    plan = _plan([WIND], {"wind"})
    assert plan.speak == [] and plan.sound_only == []
    assert [a.id for a in plan.told_alerts] == ["wind"] and plan.active_told == 1


def test_a_hidden_never_told_alert_is_neither_delivered_nor_named() -> None:
    plan = _plan([WIND], set(), passes=lambda a: a.event != "Wind Advisory")
    assert plan.speak == [] and plan.sound_only == []
    assert plan.told_alerts == [] and plan.active_told == 0
    assert [d.alert.id for d in plan.hidden] == ["wind"]


def test_a_silenced_place_holds_a_never_told_advisory_back() -> None:
    plan = _plan([WIND], set(), silenced="a snooze")
    assert plan.speak == []


# -- the start summary names alerts ---------------------------------------------


def test_the_summary_names_an_active_alert_and_when_it_ends() -> None:
    names = alert_text.named_phrases([WIND], now=SUNDAY)
    assert names == ["Wind Advisory until 11 AM Wednesday"]
    said = monitor.start_summary_multi(
        {"Tucson": 1}, monitor.MonitorConfig(), named={"Tucson": names}
    )
    assert said.startswith(
        "Weather monitoring on for Tucson. Active: Wind Advisory until 11 AM Wednesday. Checking"
    )
    assert "1 active alert" not in said


def test_today_and_tomorrow_are_said_as_such_in_the_alerts_own_time() -> None:
    tuesday_night = datetime(2026, 12, 1, 23, 0, tzinfo=timezone(timedelta(hours=-7)))
    assert alert_text.until_phrase(WIND, tuesday_night) == "until 11 AM tomorrow"
    wednesday = datetime(2026, 12, 2, 6, 0, tzinfo=timezone(timedelta(hours=-7)))
    assert alert_text.until_phrase(WIND, wednesday) == "until 11 AM today"


def test_several_places_name_each_alerting_place() -> None:
    said = monitor.start_summary_multi(
        {"Tucson": 1, "Boston": 0, "Reno": 2},
        monitor.MonitorConfig(),
        named={"Tucson": ["Wind Advisory until 11 AM Wednesday"], "Reno": ["A", "B"]},
    )
    assert "3 places: Tucson, Boston, and Reno." in said
    assert "Active at Tucson: Wind Advisory until 11 AM Wednesday." in said
    assert "Active at Reno: A and B." in said
    assert "Boston:" not in said


def test_more_than_three_are_counted_after_the_first_three() -> None:
    alerts = [WeatherAlert(id=str(i), event=f"E{i}") for i in range(5)]
    names = alert_text.named_phrases(alerts)
    assert names[-1] == "and 2 more" and len(names) == 4
    said = monitor.start_summary_multi({"Home": 5}, monitor.MonitorConfig(), named={"Home": names})
    assert "Active: E0; E1; E2; and 2 more." in said


def test_a_failed_place_still_names_the_others() -> None:
    said = monitor.start_summary_multi(
        {"Tucson": 1},
        monitor.MonitorConfig(),
        {"Cabin": ""},
        named={"Tucson": ["Wind Advisory until 11 AM Wednesday"]},
    )
    assert "Active at Tucson: Wind Advisory until 11 AM Wednesday." in said
    assert "Could not check Cabin" in said


# -- the window's text --------------------------------------------------------------


def test_the_window_text_is_the_alert_in_its_own_words() -> None:
    text = alert_text.window_text(WIND, "Tucson")
    # What a listener reads first: the event, the place, the headline, when it ends.
    assert text.startswith(
        "Wind Advisory\nWatched place: Tucson\n\n" + WIND.headline + "\n"
        "Ends: Wednesday, December 2 at 11 AM\n\n" + WIND.description
    )
    assert "Instructions:\n" + WIND.instruction in text
    assert text.index(WIND.instruction) < text.index("Area: Tucson Metro Area;")
    assert "Severity Moderate, urgency Expected, certainty Likely." in text
    assert "Issued: Tuesday, December 1 at 2:16 AM" in text
    assert "Effective:" not in text  # the same moment as Issued, not said twice
    assert "Message expires: Tuesday, December 1 at 6 PM" in text
    assert text.endswith("Sent by NWS Tucson AZ.")
    assert "\n\n\n" not in text


def test_a_wrapped_negative_number_is_joined_not_taken_for_a_bullet() -> None:
    assert alert_text.reflow("Wind chills as low as\n-15 degrees.") == (
        "Wind chills as low as -15 degrees."
    )


def test_hard_wrapped_lines_are_joined_without_losing_a_word() -> None:
    wrapped = (
        "Southwest winds 20 to 30 mph\nwith gusts up to 45 mph.\n\n* WHERE...Tucson\n* WHEN...Now"
    )
    assert alert_text.reflow(wrapped) == (
        "Southwest winds 20 to 30 mph with gusts up to 45 mph.\n\n* WHERE...Tucson\n* WHEN...Now"
    )


def test_a_missing_time_is_left_out_rather_than_shown_wrong() -> None:
    text = alert_text.window_text(TORNADO)
    assert "Issued" not in text and "expires" not in text
    assert alert_text.until_phrase(TORNADO) == ""
    assert alert_text.summary_phrase(TORNADO) == "Tornado Warning"
