"""Reopen synthetic Radio settings, local songs and previous stream results."""

import json
from types import SimpleNamespace

import pytest

from quill.core.radio import history, last_results, local_media
from quill.core.radio.page_links import PageStreamCandidate
from quill.ui.radio.find_streams_last import LastResultsMixin


@pytest.mark.parametrize(
    ("speed", "expected"),
    # The family scale (quill/core/media/speed_scale.py): a saved speed loads
    # bounded to 0.25 and libmpv's own limit of 100 -- not the listener's
    # Fastest speed, which is applied at play time -- and kept to two decimals,
    # so a key-reached 1.35 comes back exactly and 1.375 is held to 1.38.
    [
        ("nan", 1.0),
        ("-inf", 1.0),
        (-3, 0.25),
        (1e100, 100.0),
        (1.35, 1.35),
        (1.375, 1.38),
    ],
)
def test_reopen_audio_preferences_and_save_other_changes(tmp_path, speed, expected):
    path = tmp_path / "radio_history.json"
    raw = {
        "recording_speed": speed,
        "youtube_speed": speed,
        "eq_bass_db": "inf",
        "eq_mid_db": -20,
        "eq_treble_db": 3.25,
        "optilab_input_db": "-Infinity",
    }
    path.write_text(json.dumps(raw), encoding="utf-8")
    before = path.read_bytes()
    restored = history.load_history(tmp_path)
    assert path.read_bytes() == before
    assert restored.recording_speed == restored.youtube_speed == expected
    assert (restored.eq_bass_db, restored.eq_mid_db, restored.eq_treble_db) == (0, -12, 3.25)
    assert restored.optilab_input_db == 0
    restored.optilab_input_db = 80
    history.save_history(tmp_path, restored)
    again = history.load_history(tmp_path)
    assert again.recording_speed == expected and again.optilab_input_db == 18


def test_local_media_reopens_with_an_unavailable_duration(tmp_path):
    source = tmp_path / "radio-local-media.json"
    raw = {
        "schema_version": local_media.SCHEMA_VERSION,
        "playlists": [
            {
                "id": "one",
                "name": "My songs",
                "items": [
                    {"id": 1, "path": "a.mp3", "duration_seconds": float("inf"), "added_at": "nan"},
                    {"id": 2, "path": "b.mp3", "duration_seconds": 93},
                ],
            }
        ],
    }
    source.write_text(json.dumps(raw), encoding="utf-8")
    library = local_media.load_library(tmp_path)
    # This store normalizes current-schema rows on first load. Both tracks
    # must survive that write, and a second open must leave the file alone.
    canonical = source.read_bytes()
    reopened = local_media.load_library(tmp_path)
    assert source.read_bytes() == canonical
    assert local_media.serialize(reopened) == local_media.serialize(library)
    songs = library.playlists[0].items
    assert [(s.path, s.duration_seconds) for s in songs] == [("a.mp3", 0), ("b.mp3", 93)]
    assert songs[0].added_at == 0
    json.dumps(local_media.serialize(library), allow_nan=False)


def test_reopen_last_results_with_no_valid_saved_time(tmp_path):
    url = "https://example.org/music"
    candidate = PageStreamCandidate(url=url, reason="audio tag", label="Music")
    results = last_results.LastResults("https://example.org", [candidate], saved_at=float("nan"))
    source = tmp_path / last_results.FILE_NAME
    source.write_text(json.dumps(last_results.to_json(results)), encoding="utf-8")
    notices = []
    host = SimpleNamespace(
        _last=last_results.load(tmp_path),
        _scanning=False,
        _url_ctrl=SimpleNamespace(ChangeValue=lambda value: None),
        _status=SimpleNamespace(SetLabel=notices.append),
        _refill=lambda *args, **kwargs: None,
    )
    LastResultsMixin._on_reopen_last(host)
    assert host._candidates[0].url == url
    assert "time unknown" in notices[0].lower()
    assert "Nothing was scanned or played" in notices[0]
