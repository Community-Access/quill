"""Hostile numbers and addresses in Radio's loaders (#4697 rows 1, 31, 34, 36).

Each test names a value a hand-edited file, a synced row or a remote catalog
can hold, and asserts that it costs its own field or row -- never the load.
"""

from __future__ import annotations

import json
import math

import pytest

from quill.core.radio import (
    youtube_comments,
    youtube_oauth,
    youtube_saved,
    youtube_search,
    youtube_video_info,
)
from quill.core.radio.find_streams_view import natural_key
from quill.core.radio.locus_sonus import parse_active_list
from quill.core.radio.playlist_formats import parse_playlist, parse_pls, sniff
from quill.core.radio.playlist_import import parse_m3u
from quill.core.radio.radio_garden import station_id
from quill.core.radio.recent_websites import from_json, storable
from quill.core.radio.resume import ResumeStore, stream_identity

HOSTILE = [math.inf, -math.inf, math.nan, 1e999]
BAD_ADDRESSES = ["https:///missing-host", "http://[abc", "http://host.example:99999999/x"]


# --- Row 1: YouTube loaders on inf and nan -----------------------------------------


@pytest.mark.parametrize("value", HOSTILE)
def test_youtube_number_helpers_read_inf_and_nan_as_zero(value: float) -> None:
    assert youtube_saved._as_int(value) == 0
    assert youtube_search._int(value) == 0
    assert youtube_comments._int(value) == 0
    assert youtube_video_info._int(value) == 0
    assert youtube_oauth._coerce_int(value) == 0


def test_youtube_number_helpers_keep_ordinary_numbers() -> None:
    assert youtube_saved._as_int(12.7) == 12
    assert youtube_search._int(5) == 5
    assert youtube_oauth._coerce_int("3600") == 3600
    assert youtube_oauth._coerce_int("inf") == 0


def test_a_saved_row_with_an_infinite_duration_keeps_every_row(tmp_path) -> None:
    rows = [
        {
            "kind": "video",
            "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa",
            "duration_ms": 1e999,
        },
        {"kind": "video", "url": "https://www.youtube.com/watch?v=bbbbbbbbbbb", "item_count": 3},
    ]
    (tmp_path / "radio-youtube-saved.json").write_text(json.dumps(rows), encoding="utf-8")
    items = youtube_saved.SavedStore(tmp_path).all()
    assert [i.duration_ms for i in items] == [0, 0]
    assert items[1].item_count == 3


@pytest.mark.parametrize("duration", [math.inf, 1e308])
def test_a_search_entry_with_an_unusable_duration_is_still_listed(duration) -> None:
    entry = {"title": "A talk", "id": "abc", "duration": duration, "playlist_count": math.nan}
    found = youtube_search.parse_entry(entry, youtube_search.VIDEO)
    assert found is not None and found.duration_ms == 0


def test_video_info_with_a_nan_start_time_reads_as_not_scheduled() -> None:
    info = youtube_video_info.parse_info({"release_timestamp": math.nan, "view_count": math.inf})
    assert info.starts_at == 0.0 and info.views == 0
    assert youtube_video_info.countdown(info.starts_at).startswith("Not started yet")


# --- Row 31: natural ordering and long digit runs ------------------------------------


def test_natural_key_survives_a_digit_run_past_the_int_limit() -> None:
    huge = "Station " + "9" * 5000
    assert sorted(["Station 10", huge, "Station 2"], key=natural_key) == [
        "Station 2",
        "Station 10",
        huge,
    ]


def test_natural_key_still_orders_by_value_and_ties_leading_zeros() -> None:
    assert sorted(["Track 10", "Track 2", "Track 1"], key=natural_key) == [
        "Track 1",
        "Track 2",
        "Track 10",
    ]
    assert natural_key("track 02") == natural_key("Track 2")


# --- Row 34: catalog URL readers skip malformed addresses -----------------------------


@pytest.mark.parametrize("bad", BAD_ADDRESSES)
def test_locus_sonus_skips_a_malformed_url_and_keeps_the_good_rows(bad: str) -> None:
    payload = json.dumps([
        {"url": bad, "name": "Broken"},
        {"url": "http://ok.example/stream", "name": "Good"},
    ])
    assert [row.name for row in parse_active_list(payload)] == ["Good"]


@pytest.mark.parametrize("bad", BAD_ADDRESSES)
def test_playlists_skip_a_malformed_url_and_keep_the_good_rows(bad: str) -> None:
    pls = f"[playlist]\nFile1={bad}\nFile2=http://ok.example/s\nTitle2=Good\nNumberOfEntries=2\n"
    assert [row.stream_url for row in parse_pls(pls)] == ["http://ok.example/s"]
    m3u = f"#EXTM3U\n{bad}\nhttp://ok.example/x\n"
    assert [row.stream_url for row in parse_m3u(m3u)] == ["http://ok.example/x"]
    assert [row.stream_url for row in parse_playlist(m3u)] == ["http://ok.example/x"]


def test_sniffing_a_malformed_address_does_not_raise() -> None:
    assert parse_playlist("not a playlist", url="http://[abc") == []
    assert isinstance(sniff("", url="http://[abc"), str)


def test_a_malformed_radio_garden_paste_is_not_a_station() -> None:
    assert station_id("http://[abc") == ""


# --- Row 36: the three source URL helpers ---------------------------------------------


@pytest.mark.parametrize("bad", [*BAD_ADDRESSES[1:], "http://h:abc/x"])  # [0] is playlist-only
def test_the_source_url_helpers_give_their_invalid_address_outcome(bad: str) -> None:
    from quill.core.radio.page_url import normalize_page_url

    assert stream_identity(bad) == ""
    assert normalize_page_url(bad) == ""
    assert storable(bad) is False


def test_an_out_of_range_port_does_not_take_another_streams_place(tmp_path) -> None:
    store = ResumeStore(tmp_path)
    store.remember("http://host.example/x.mp3", 90_000)
    assert store.position_for("http://host.example:99999999/x.mp3") is None


def test_one_malformed_history_entry_keeps_the_rest() -> None:
    assert from_json(["http://[bad", "https://ok.example/"]) == ("https://ok.example/",)
