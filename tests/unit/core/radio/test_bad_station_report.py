"""The pre-filled bad-station report builder (#1218)."""

from __future__ import annotations

import pytest

from quill.core.radio.bad_station_report import build_bad_station_report
from quill.core.radio.models import RadioStation


def _station(**kw: object) -> RadioStation:
    base: dict[str, object] = {"name": "WAAI 100.9", "stream_url": "http://x/waai"}
    base.update(kw)
    return RadioStation(**base)  # type: ignore[arg-type]


def test_summary_names_the_station() -> None:
    summary, _ = build_bad_station_report(_station(country="United States"))
    assert summary == "Bad station: WAAI 100.9 (United States)"


def test_body_leads_with_the_problem_and_names_the_station() -> None:
    _, body = build_bad_station_report(_station())
    assert body.startswith("This station would not play.")
    assert "Station: WAAI 100.9" in body
    assert "will not play" in body


def test_body_retains_station_details_but_withholds_addresses() -> None:
    _, body = build_bad_station_report(
        _station(
            station_uuid="abc-123",
            source="Radio Browser",
            codec="MP3",
            bitrate_kbps=128,
            homepage="http://waai.example",
        )
    )
    assert "http://x/waai" not in body
    assert "Stream URL: (withheld for privacy)" in body
    assert "Station UUID: abc-123" in body
    assert "Source: Radio Browser" in body
    assert "Format: MP3 128 kbps" in body
    assert "waai.example" not in body


def test_sparse_station_omits_empty_fields() -> None:
    _, body = build_bad_station_report(_station())
    # No UUID/source/format/homepage lines when the station lacks them.
    assert "Station UUID" not in body
    assert "Source:" not in body
    assert "Format:" not in body
    assert "Homepage:" not in body


def test_unresolved_stream_url_is_flagged_not_blank() -> None:
    _, body = build_bad_station_report(_station(stream_url=""))
    assert "Stream URL: (none resolved)" in body


def test_body_carries_no_pii() -> None:
    # The block is clipboard/URL-safe: station metadata only, nothing about the
    # user or their machine (that is added downstream by the report flow).
    _, body = build_bad_station_report(_station(station_uuid="abc-123"))
    lowered = body.lower()
    assert "email" not in lowered
    assert "appdata" not in lowered


@pytest.mark.parametrize("field", ["name", "country", "source", "codec", "station_uuid"])
def test_address_in_display_metadata_never_reaches_prefill(field: str) -> None:
    address = "https://listen.invalid/episode/preview?edition=evening#chapter"
    station = _station(**{field: f"Evening Live {address}"})
    summary, body = build_bad_station_report(station)
    for text in (summary, body):
        assert "listen.invalid" not in text
        assert "preview" not in text
        assert "edition" not in text
        assert "chapter" not in text


def test_local_address_and_path_are_omitted_even_without_a_directory_name() -> None:
    station = _station(
        name="Summer Mix",
        stream_url="library/album/audio.ogg",
        homepage="library/album/index",
        station_uuid="browse:library/album/audio",
    )
    summary, body = build_bad_station_report(station)
    assert "Summer Mix" in summary
    assert "album" not in body
    assert station.stream_url == "library/album/audio.ogg"


def test_report_lines_use_outbound_redaction() -> None:
    summary, body = build_bad_station_report(
        _station(name="Jazz\nNight", country="West", source="local@example.invalid")
    )
    assert summary == "Bad station: Jazz Night (West)"
    assert "example.invalid" not in body
