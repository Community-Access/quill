"""Refresh schedules: five kinds, one next_due, one sentence (qc.md 5e)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, tzinfo
from zoneinfo import ZoneInfo

import pytest

from quill.core.podcasts import check_state, feed_health, schedule_policy
from quill.core.podcasts import refresh_schedule as rs
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.subscriptions import PodcastLibrary

NOW = datetime(2026, 10, 6, 9, 0, tzinfo=UTC)  # a Tuesday


def _listener(monkeypatch: pytest.MonkeyPatch, zone: tzinfo = UTC) -> None:
    # Use the same zone at both sides of the wall-clock boundary, even on
    # Windows or a CI worker running in UTC. Never change the system clock.
    def local(moment: datetime) -> datetime:
        if moment.tzinfo is None:
            return moment.replace(tzinfo=zone)
        return moment.astimezone(zone)

    monkeypatch.setattr(rs, "local_time", local)


def test_encode_and_decode_round_trip_every_kind() -> None:
    for schedule in (
        rs.Schedule(rs.MANUAL),
        rs.Schedule(rs.INTERVAL, 45),
        rs.Schedule(rs.TIMES, times=("06:00", "18:00"), days=(0, 1, 2, 3, 4)),
        rs.Schedule(rs.LEARNED),
        rs.Schedule(rs.LEARNED, pinned=(1, 6)),
        rs.Schedule(rs.PUBLISHER),
    ):
        assert rs.decode(rs.encode(schedule)) == schedule, schedule
    assert (
        rs.decode("") is None and rs.decode("junk") is None and rs.decode('{"kind": "x"}') is None
    )
    assert rs.decode(
        '{"kind": "times", "times": ["6:00", "25:00", "x"], "days": [1, 9]}'
    ) == rs.Schedule(rs.TIMES, times=("06:00",), days=(1,))
    decoded = rs.decode('{"kind": "interval", "minutes": 1}')
    assert decoded is not None and decoded.minutes == 5, "clamped to five minutes"


def test_the_legacy_interval_still_answers_so_nothing_changes_on_upgrade() -> None:
    assert rs.from_legacy(0) == rs.Schedule(rs.MANUAL)
    assert rs.from_legacy("60") == rs.Schedule(rs.INTERVAL, 60)
    assert rs.from_legacy("junk") == rs.Schedule(rs.MANUAL)


def test_describe_is_one_sentence_per_kind() -> None:
    assert rs.describe(rs.Schedule(rs.MANUAL)) == "Never checks on its own."
    assert rs.describe(rs.Schedule(rs.INTERVAL, 45)) == "Every 45 minutes."
    assert rs.describe(rs.Schedule(rs.INTERVAL, 180)) == "Every 3 hours."
    assert rs.describe(rs.Schedule(rs.INTERVAL, 1440)) == "Every day."
    assert rs.describe(rs.Schedule(rs.TIMES, times=("06:00", "18:00"), days=(0, 1, 2, 3, 4))) == (
        "At 06:00 and 18:00, weekdays."
    )
    assert rs.describe(rs.Schedule(rs.TIMES)) == "At set times, none chosen yet."
    assert rs.describe(rs.Schedule(rs.LEARNED)).startswith("Learning when")
    assert rs.describe(rs.Schedule(rs.LEARNED), pattern=rs.Pattern(1, 6)) == (
        "Usually Tuesdays about 6 a.m.; checking closely then."
    )
    assert rs.describe(rs.Schedule(rs.LEARNED, pinned=(1, 6))).startswith("Pinned to Tuesdays")
    assert rs.describe(rs.Schedule(rs.PUBLISHER), hint=rs.Hint(10080, "weekly")) == (
        "The publisher says weekly."
    )
    assert rs.describe(rs.Schedule(rs.PUBLISHER)).startswith("The publisher gives no hint")


def test_next_due_per_kind_against_a_fixed_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    _listener(monkeypatch)
    checked = NOW - timedelta(minutes=50)
    assert rs.next_due(rs.Schedule(rs.MANUAL), NOW, checked) is None
    assert rs.next_due(rs.Schedule(rs.INTERVAL, 60), NOW, None) == NOW, "never checked is due now"
    assert rs.next_due(rs.Schedule(rs.INTERVAL, 60), NOW, checked) == checked + timedelta(
        minutes=60
    )
    at_times = rs.Schedule(rs.TIMES, times=("06:00", "18:00"), days=(0, 1, 2, 3, 4))
    assert rs.next_due(at_times, NOW, checked) == datetime(2026, 10, 6, 18, 0, tzinfo=UTC)
    friday_evening = datetime(2026, 10, 9, 19, 0, tzinfo=UTC)
    assert rs.next_due(at_times, friday_evening, friday_evening) == datetime(
        2026, 10, 12, 6, 0, tzinfo=UTC
    ), "weekends are skipped"
    assert rs.next_due(rs.Schedule(rs.PUBLISHER), NOW, checked, hint=rs.Hint(120, "")) == (
        checked + timedelta(minutes=120)
    )
    assert rs.next_due(rs.Schedule(rs.PUBLISHER), NOW, checked) == checked + timedelta(days=1)


def test_learning_finds_the_usual_day_and_hour_and_checks_closely_then(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _listener(monkeypatch)
    published = [
        datetime(2026, 9, 1 + 7 * n, 6, 10, tzinfo=UTC) for n in range(5)
    ]  # Tuesdays, 6 a.m.
    pattern = rs.learn(published)
    assert pattern is not None and (pattern.weekday, pattern.hour) == (1, 6)
    assert rs.learn(published[:2]) is None, "fewer than three episodes is nothing learned"
    scattered = [datetime(2026, 9, 1 + n, 3 * n, 0, tzinfo=UTC) for n in range(6)]
    assert rs.learn(scattered) is None
    learned = rs.Schedule(rs.LEARNED)
    checked = NOW - timedelta(minutes=1)
    # Tuesday 9 a.m. is three hours after the usual time: hourly for the rest of the day.
    assert rs.next_due(learned, NOW, checked, published=published) == checked + timedelta(
        minutes=60
    )
    close = datetime(2026, 10, 6, 5, 30, tzinfo=UTC)
    assert rs.next_due(learned, close, close, published=published) == close + timedelta(minutes=15)
    other_day = datetime(2026, 10, 8, 9, 0, tzinfo=UTC)
    assert rs.next_due(learned, other_day, other_day, published=published) == other_day + timedelta(
        days=1
    )


def test_the_publishers_hint_is_read_from_the_feed() -> None:
    sy = (
        "<channel><sy:updatePeriod>weekly</sy:updatePeriod>"
        "<sy:updateFrequency>2</sy:updateFrequency>"
    )
    assert rs.parse_hint(sy) == rs.Hint(5040, "2 times weekly")
    assert rs.parse_hint("<sy:updatePeriod>daily</sy:updatePeriod>") == rs.Hint(1440, "daily")
    p20 = (
        '<podcast:updateFrequency rrule="FREQ=WEEKLY;BYDAY=MO">'
        "Every Monday</podcast:updateFrequency>"
    )
    assert rs.parse_hint(p20) == rs.Hint(10080, "Every Monday")
    assert (
        rs.parse_hint(
            '<podcast:updateFrequency rrule="FREQ=WEEKLY;BYDAY=MO,WE,FR">x'
            "</podcast:updateFrequency>"
        ).minutes
        == 3360
    )
    assert not rs.parse_hint("<channel>nothing</channel>").is_known
    assert rs.parse_published("Tue, 01 Sep 2026 06:10:00 +0000") == datetime(
        2026, 9, 1, 6, 10, tzinfo=UTC
    )
    assert rs.parse_published("2026-09-01T06:10:00Z") == datetime(2026, 9, 1, 6, 10, tzinfo=UTC)
    assert rs.parse_published("") is None and rs.parse_published("yesterday") is None


# -- resolved against a library ------------------------------------------------- #


def _library() -> tuple[PodcastLibrary, PodcastShow]:
    library = PodcastLibrary()
    show = PodcastShow(id="s1", title="The Daily", feed_url="http://x.invalid/1")
    for n in range(4):
        show.episodes.append(
            PodcastEpisode(
                guid=f"e{n}",
                title=f"Ep {n}",
                audio_url="http://x/a.mp3",
                published=(datetime(2026, 9, 1 + 7 * n, 6, 0, tzinfo=UTC)).isoformat(),
            )
        )
    library.add_show(show)
    return library, show


def test_the_policy_resolves_the_legacy_interval_until_a_schedule_is_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _listener(monkeypatch)
    library, show = _library()
    assert schedule_policy.schedule_for(library, show) == rs.Schedule(rs.MANUAL)
    library.settings.refresh_minutes = 60
    assert schedule_policy.schedule_for(library, show) == rs.Schedule(rs.INTERVAL, 60)
    schedule_policy.set_schedule(library, show, rs.Schedule(rs.LEARNED))
    assert schedule_policy.schedule_for(library, show).kind == rs.LEARNED
    assert schedule_policy.schedule_for(library, None) == rs.Schedule(rs.INTERVAL, 60), (
        "the default is untouched"
    )
    assert "Tuesdays about 6 a.m." in schedule_policy.describe_for(library, show)
    assert schedule_policy.next_check(library, show, now=NOW) == NOW, "never checked: due now"
    assert schedule_policy.is_due(library, show, now=NOW)
    summary = schedule_policy.summary(library)
    assert summary.startswith("1 podcast: 0 on the shared schedule, 1 learned.")
    assert "every hour" in summary


def test_next_check_words_say_when(monkeypatch: pytest.MonkeyPatch) -> None:
    _listener(monkeypatch)
    assert schedule_policy.next_check_words(None) == "never"
    assert schedule_policy.next_check_words(NOW, now=NOW) == "now"
    assert schedule_policy.next_check_words(NOW + timedelta(minutes=40), now=NOW) == "in 40 minutes"
    assert schedule_policy.next_check_words(NOW + timedelta(minutes=1), now=NOW) == "in 1 minute"
    assert schedule_policy.next_check_words(NOW + timedelta(days=5), now=NOW).startswith(
        "Sunday at "
    )


def test_a_paused_or_local_podcast_is_never_due() -> None:
    library, show = _library()
    library.settings.refresh_minutes = 60
    show.paused = True
    assert schedule_policy.next_check(library, show, now=NOW) is None
    show.paused = False
    show.feed_url = ""
    assert schedule_policy.next_check(library, show, now=NOW) is None


@pytest.mark.parametrize(
    ("last", "due"),
    [
        ("2026-03-07T12:00Z", "2026-03-08T10:00Z"),  # 06:00 after spring forward
        ("2026-10-31T12:00Z", "2026-11-01T11:00Z"),  # 06:00 after fall back
    ],
)
def test_feed_check_and_due_policy_use_the_offset_on_the_scheduled_day(
    monkeypatch: pytest.MonkeyPatch, last: str, due: str
) -> None:
    _listener(monkeypatch, ZoneInfo("America/New_York"))
    library, show = _library()
    schedule_policy.set_schedule(library, show, rs.Schedule(rs.TIMES, times=("06:00",)))
    checked = datetime.fromisoformat(last)
    check_state.record_success(library, show, now=checked)
    expected = datetime.fromisoformat(due)
    assert schedule_policy.next_check(library, show, now=checked) == expected
    assert feed_health.rows(library, now=checked)[0].next_check == "tomorrow at 06:00"
    assert not schedule_policy.is_due(library, show, now=expected - timedelta(seconds=1))
    assert schedule_policy.is_due(library, show, now=expected)


def test_set_time_uses_local_weekday_and_handles_missing_and_repeated_hours(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _listener(monkeypatch, ZoneInfo("America/New_York"))
    monday_utc = datetime.fromisoformat("2026-03-09T01:00Z")
    sunday = rs.Schedule(rs.TIMES, times=("22:00",), days=(6,))
    assert rs.next_due(sunday, monday_utc, monday_utc) == datetime.fromisoformat(
        "2026-03-09T02:00Z"
    )
    spring = datetime.fromisoformat("2026-03-08T05:00Z")
    missing = rs.Schedule(rs.TIMES, times=("02:30",))
    assert rs.next_due(missing, spring, spring) == datetime.fromisoformat("2026-03-08T07:30Z")
    both = rs.Schedule(rs.TIMES, times=("02:30", "03:15"))
    assert rs.next_due(both, spring, spring) == datetime.fromisoformat("2026-03-08T07:15Z")
    autumn = datetime.fromisoformat("2026-11-01T04:00Z")
    repeated = rs.Schedule(rs.TIMES, times=("01:30",))
    first = datetime.fromisoformat("2026-11-01T05:30Z")
    assert rs.next_due(repeated, autumn, autumn) == first
    assert rs.next_due(repeated, first, first) == datetime.fromisoformat("2026-11-02T06:30Z")


def test_learned_and_pinned_cadence_share_the_listeners_weekday_and_hour(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _listener(monkeypatch, ZoneInfo("America/New_York"))
    library, show = _library()
    dates = [
        "2026-02-23T03:00:00Z",
        "Sun, 01 Mar 2026 22:00:00 -0500",
        "Mon, 09 Mar 2026 02:00:00 +0000",
        "2026-03-16T03:00:00+01:00",
    ]
    for episode, published in zip(show.episodes, dates, strict=True):
        episode.published = published
    assert schedule_policy.pattern_for(show) == rs.Pattern(6, 22, 4)
    checked = datetime.fromisoformat("2026-03-23T02:00Z")
    check_state.record_success(library, show, now=checked)
    for pinned in (None, (6, 22)):
        schedule_policy.set_schedule(library, show, rs.Schedule(rs.LEARNED, pinned=pinned))
        assert schedule_policy.next_check(library, show, now=checked) == checked + timedelta(
            minutes=15
        )


@pytest.mark.parametrize(
    ("now", "due", "expected"),
    [
        ("2026-03-08T03:00Z", "2026-03-08T06:00Z", "tomorrow at 01:00"),
        ("2026-03-08T23:00Z", "2026-03-09T01:00Z", "today at 21:00"),
        ("2026-03-08T04:30Z", "2026-03-09T05:00Z", "Monday at 01:00"),
        ("2026-11-01T04:05Z", "2026-11-02T04:45Z", "today at 23:45"),
    ],
)
def test_next_check_words_follow_local_calendar_days(
    monkeypatch: pytest.MonkeyPatch, now: str, due: str, expected: str
) -> None:
    _listener(monkeypatch, ZoneInfo("America/New_York"))
    assert (
        schedule_policy.next_check_words(
            datetime.fromisoformat(due), now=datetime.fromisoformat(now)
        )
        == expected
    )


def test_feed_check_honors_the_machine_clock_without_a_zone_override() -> None:
    library, show = _library()
    schedule_policy.set_schedule(library, show, rs.Schedule(rs.TIMES, times=("16:30",)))
    checked = datetime(2026, 10, 6, 12).astimezone(UTC)
    check_state.record_success(library, show, now=checked)
    assert feed_health.rows(library, now=checked)[0].next_check == "today at 16:30"
    assert schedule_policy.next_check(library, show, now=checked) == datetime(
        2026, 10, 6, 16, 30
    ).astimezone(UTC)


def test_one_unrepresentable_local_feed_date_does_not_break_learning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _listener(monkeypatch, ZoneInfo("America/New_York"))
    valid = [datetime(2026, 9, 1 + 7 * n, 10, tzinfo=UTC) for n in range(3)]
    assert rs.learn([*valid, datetime.min.replace(tzinfo=UTC)]) == rs.Pattern(1, 6, 3)
