"""Quill Radio says what really happened (#3852: false success and silence).

Each test pins one member of the family:

* #3148 -- Update Radio Reading Services ends in a sentence on every failure,
  not only on ``RadioBrowserError``, and the submit has an ``on_failure``.
* #3528 / #3631 -- the YouTube stores raise (or report ``False``) when the data
  folder cannot be written, and Follow, Remove, the bell and Add say so.
* #3543 -- a channel's playlists page past the first 50.
* #3179 -- Stop on a Browse row never stops another row's audio.
* #3608 -- old daily/weekly series still appear; monthly-on-31st does not drift.
"""

from __future__ import annotations

import http.client
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from quill.core.radio import youtube_channels as yt


def _unwritable(*_args: Any, **_kwargs: Any) -> None:
    raise OSError("read-only data folder")


# --- #3148 ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "error",
    [
        http.client.IncompleteRead(b""),
        http.client.RemoteDisconnected("gone"),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad"),
        OSError("cache"),
    ],
)
def test_reading_services_summary_turns_every_failure_into_a_sentence(
    monkeypatch: pytest.MonkeyPatch, error: BaseException
) -> None:
    from quill.apps import radio as radio_app

    def _raise(*, safe_mode: bool = False) -> None:
        raise error

    monkeypatch.setattr(radio_app.reading_services, "refresh_reading_services", _raise)
    summary = radio_app.reading_services_refresh_summary(safe_mode=False)
    assert summary == "Could not update Radio Reading Services."


def test_reading_services_update_submits_with_an_on_failure() -> None:
    import inspect

    from quill.apps import radio as radio_app

    source = inspect.getsource(radio_app.RadioAppFrame.update_reading_services_directory)
    assert "on_failure=None" not in source
    assert "on_failure=_failed" in source


# --- #3528 / #3631 ------------------------------------------------------------


def test_channel_store_raises_when_it_cannot_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = yt.ChannelStore(tmp_path)
    monkeypatch.setattr(yt, "write_json_atomic", _unwritable)
    with pytest.raises(yt.YouTubeStoreWriteError):
        store.add("https://www.youtube.com/@example")
    with pytest.raises(yt.YouTubeStoreWriteError):
        store.remove("https://www.youtube.com/@example")


def test_saved_store_raises_when_it_cannot_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.radio import youtube_saved

    monkeypatch.setattr(youtube_saved, "write_json_atomic", _unwritable)
    with pytest.raises(yt.YouTubeStoreWriteError):
        youtube_saved.SavedStore(tmp_path).add(
            youtube_saved.VIDEO, "https://www.youtube.com/watch?v=abcdefghijk"
        )


def test_alert_signin_and_sponsorblock_saves_report_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.radio import youtube_channel_alerts as alerts
    from quill.core.radio import youtube_signin, youtube_sponsorblock

    store = alerts.AlertStore(tmp_path)
    assert store.set_notifying("https://www.youtube.com/@example", True) is True
    monkeypatch.setattr(alerts, "write_json_atomic", _unwritable)
    assert store.set_notifying("https://www.youtube.com/@example", False) is False

    monkeypatch.setattr(youtube_signin, "write_json_atomic", _unwritable)
    assert youtube_signin.save(youtube_signin.SignInSettings(enabled=True), tmp_path) is False

    monkeypatch.setattr(youtube_sponsorblock, "write_json_atomic", _unwritable)
    assert (
        youtube_sponsorblock.save(youtube_sponsorblock.SkipSettings(enabled=True), tmp_path)
        is False
    )


class _Tree:
    def GetItemText(self, _node: Any) -> str:  # noqa: N802 - wx's casing
        return "Example Channel  (channel)"


class _Dialog:
    def __init__(self) -> None:
        self._tree = _Tree()
        self.said: list[str] = []
        self.reloads = 0

    def _announce(self, message: str) -> None:
        self.said.append(message)


def _store_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(self: Any, *_a: Any, **_k: Any) -> None:
        raise yt.YouTubeStoreWriteError("Your followed channels could not be saved.")

    monkeypatch.setattr(yt.ChannelStore, "_write", _fail)
    monkeypatch.setattr(yt.ChannelStore, "all", lambda self: [])


def test_follow_says_it_was_not_followed_when_the_save_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui.radio import browse_youtube_menu as menu

    _store_fails(monkeypatch)
    monkeypatch.setattr(menu, "_reload", lambda dialog: pytest.fail("nothing changed"))
    dialog = _Dialog()
    menu.follow_channel(dialog, object(), ["https://www.youtube.com/@example"])
    assert dialog.said == ["Could not save Example Channel, so it was not followed."]


def test_unfollow_says_you_still_follow_when_the_save_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui.radio import browse_youtube_menu as menu

    _store_fails(monkeypatch)
    monkeypatch.setattr(menu, "_reload", lambda dialog: pytest.fail("nothing changed"))
    dialog = _Dialog()
    menu.unfollow_channel(dialog, object(), ["https://www.youtube.com/@example"])
    assert dialog.said == ["Could not save the change, so you are still following Example Channel."]


def test_the_bell_says_nothing_changed_when_the_save_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.radio import youtube_channel_alerts as alerts
    from quill.ui.radio import browse_youtube_menu as menu

    monkeypatch.setattr(alerts.AlertStore, "set_notifying", lambda self, url, on: False)
    monkeypatch.setattr(menu, "_followed_url", lambda args: args[0])
    dialog = _Dialog()
    menu.set_bell(dialog, object(), ["https://www.youtube.com/@example"], on=True)
    assert dialog.said == [
        "Could not save the notice setting for Example Channel, so nothing changed."
    ]


def test_removing_a_stored_row_says_it_is_still_there_when_the_save_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.ui.radio import browse_delete

    _store_fails(monkeypatch)
    monkeypatch.setattr(browse_delete, "confirm", lambda dialog, question: True)
    monkeypatch.setattr(browse_delete, "_label", lambda dialog, node: "Example Channel")
    monkeypatch.setattr(
        browse_delete, "reload_branch", lambda dialog, root: pytest.fail("nothing changed")
    )
    dialog = _Dialog()
    removed = browse_delete._remove_stored(
        dialog, object(), "youtubechannel", ["https://www.youtube.com/@example"]
    )
    assert removed is False
    assert dialog.said == ["Could not save the change, so Example Channel is still in YouTube."]


# --- #3543 ----------------------------------------------------------------------


def test_channel_playlists_offer_more_past_the_first_page(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.radio import browse_youtube_more as more
    from quill.core.radio.browse_nodes import split_id

    asked: list[int] = []

    def _playlists(url: str, *, page: int = 1, safe_mode: bool = False) -> list:
        asked.append(page)
        count = yt.PAGE_SIZE + 1 if page == 1 else 3
        return [(f"P{page}-{i}", f"https://y/pl?list={page}-{i}") for i in range(count)]

    monkeypatch.setattr(yt, "playlists", _playlists)
    first = more.playlist_folders("https://www.youtube.com/@x", page=1, safe_mode=False)
    assert len(first) == yt.PAGE_SIZE + 1
    assert first[-1].label == "More playlists..."
    kind, args = split_id(first[-1].node_id)
    assert kind == "ytchplaylists"
    second = more.HANDLERS[kind](args, safe_mode=False)
    assert [n.label for n in second] == ["P2-0", "P2-1", "P2-2"]
    assert asked == [1, 2]


def test_playlists_asks_for_one_row_past_the_page(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, int] = {}

    def _flat(url: str, *, limit: int, offset: int) -> tuple[str, list]:
        seen.update(limit=limit, offset=offset)
        return "", []

    monkeypatch.setattr(yt, "_flat_entries", _flat)
    yt.playlists("https://www.youtube.com/@x", page=3)
    assert seen == {"limit": yt.PAGE_SIZE + 1, "offset": 2 * yt.PAGE_SIZE}


# --- #3179 ----------------------------------------------------------------------


class _Controller:
    def __init__(self) -> None:
        self.stopped = 0

    def stop(self) -> None:
        self.stopped += 1


class _BrowseDialog(_Dialog):
    def __init__(self, playing: bool) -> None:
        super().__init__()
        self._controller = _Controller()
        self._playing = playing

    def _is_playing(self, _station: Any) -> bool:
        return self._playing


def test_stop_on_a_row_that_is_not_playing_leaves_the_audio_alone() -> None:
    from quill.ui.radio import browse_download_actions as downloads

    dialog = _BrowseDialog(playing=False)
    downloads.stop_playback(dialog, object())
    assert dialog._controller.stopped == 0
    assert dialog.said == ["This is not what is playing."]


def test_stop_on_the_playing_row_stops_it() -> None:
    from quill.ui.radio import browse_download_actions as downloads

    dialog = _BrowseDialog(playing=True)
    downloads.stop_playback(dialog, object())
    assert dialog._controller.stopped == 1
    assert dialog.said == ["Stopped."]


# --- #3608 ----------------------------------------------------------------------


def _event(start: datetime) -> Any:
    from quill.core.radio.ics import CalendarEvent

    return CalendarEvent(
        uid="s", summary="Show", start=start, end=start + timedelta(hours=1), categories=()
    )


def test_an_old_daily_series_still_fills_the_window() -> None:
    from quill.core.radio import ics_recurrence as rec

    out = rec.expand(
        _event(datetime(2025, 1, 1, 19, 0, tzinfo=UTC)),
        "FREQ=DAILY",
        window_start=datetime(2026, 11, 1, tzinfo=UTC),
        window_end=datetime(2026, 12, 1, tzinfo=UTC),
    )
    assert len(out) == 30
    assert out[0].start == datetime(2026, 11, 1, 19, 0, tzinfo=UTC)


def test_an_old_weekly_by_day_series_still_appears_and_counts_from_the_anchor() -> None:
    from quill.core.radio import ics_recurrence as rec

    anchor = datetime(2022, 1, 3, 19, 0, tzinfo=UTC)  # a Monday
    window = (datetime(2026, 11, 2, tzinfo=UTC), datetime(2026, 11, 9, tzinfo=UTC))
    out = rec.expand(
        _event(anchor), "FREQ=WEEKLY;BYDAY=MO,WE,FR", window_start=window[0], window_end=window[1]
    )
    assert [e.start.weekday() for e in out] == [0, 2, 4]
    # COUNT stays over the series: this one ended years ago.
    gone = rec.expand(
        _event(anchor),
        "FREQ=WEEKLY;BYDAY=MO,WE,FR;COUNT=30",
        window_start=window[0],
        window_end=window[1],
    )
    assert gone == []


def test_count_over_the_series_is_kept_by_the_jump() -> None:
    from quill.core.radio import ics_recurrence as rec

    anchor = datetime(2026, 1, 1, 19, 0, tzinfo=UTC)
    # COUNT=40 daily from Jan 1 ends on Feb 9.
    out = rec.expand(
        _event(anchor),
        "FREQ=DAILY;COUNT=40",
        window_start=datetime(2026, 2, 1, tzinfo=UTC),
        window_end=datetime(2026, 3, 1, tzinfo=UTC),
    )
    assert [e.start.day for e in out] == list(range(1, 10))


def test_monthly_on_the_31st_does_not_drift_to_the_28th() -> None:
    from quill.core.radio import ics_recurrence as rec

    out = rec.expand(
        _event(datetime(2026, 1, 31, 19, 0, tzinfo=UTC)),
        "FREQ=MONTHLY",
        window_start=datetime(2026, 1, 1, tzinfo=UTC),
        window_end=datetime(2026, 7, 1, tzinfo=UTC),
    )
    assert [e.start.day for e in out] == [31, 28, 31, 30, 31, 30]
