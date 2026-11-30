"""Access Voice Radio: the disability-media station, one branch next to Double Tap."""

from __future__ import annotations

from quill.core.radio import access_voice, browse_sources, browse_visibility
from quill.core.radio.browse_flat import LOCAL_SOURCES


def test_the_station_and_its_low_data_stream() -> None:
    stations = access_voice.access_voice_stations()
    assert [s.name for s in stations] == [
        "Access Voice Radio",
        "Access Voice Radio (low data)",
    ]
    full, low = stations
    assert full.stream_url == "https://stream.accessvoiceradio.com/listen/access_voice/radio.mp3"
    assert low.stream_url == "https://stream.accessvoiceradio.com/listen/access_voice/lowdata.mp3"
    assert (full.codec, full.bitrate_kbps) == ("MP3", 192)
    assert (low.codec, low.bitrate_kbps) == ("MP3", 64)
    for station in stations:
        assert station.homepage == "https://accessvoiceradio.com/"
        assert station.source == "Access Voice Radio"
        assert "disability" in station.notes.lower()
        assert station.stream_url.startswith("https://")


def test_the_branch_sits_directly_under_double_tap_live() -> None:
    ids = [source_id for source_id, _label in browse_sources.ROOT_SOURCES]
    assert ids.index("accessvoice") == ids.index("doubletap") + 1
    assert ("accessvoice", "Access Voice Radio") in browse_sources.ROOT_SOURCES
    visible = [info.id for info in browse_visibility.BROWSE_SOURCES]
    assert visible.index("accessvoice") == visible.index("doubletap") + 1
    info = next(i for i in browse_visibility.BROWSE_SOURCES if i.id == "accessvoice")
    assert info.group == "Accessibility" and not info.network and info.default_on


def test_the_branch_needs_no_network_to_list() -> None:
    assert "accessvoice" in LOCAL_SOURCES
    nodes = browse_sources.browse("accessvoice", safe_mode=True)
    assert len(nodes) == 2 and not any(node.is_folder for node in nodes)
