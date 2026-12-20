"""NOAA Weather Radio directory cache: machine-local, atomic, failure-safe (#4714 row 6).

Fake fetchers and tmp_path only; nothing touches the network.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.radio import wxindex, wxindex_http

_STATES = "https://api.wxindex.org/v1/states"
_ALL = "https://api.wxindex.org/v1/stations/all-known"
_GOOD_STATES = [{"state_slug": "virginia", "state_name": "Virginia"}]
_GOOD_STATIONS = [{"callsign": "KHB36", "frequency": "162.550", "feeds": []}]


def _fetcher(mapping: dict[str, str]):
    return lambda url: mapping[url]


@pytest.fixture
def cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(wxindex, "_cache_dir", lambda: tmp_path / "wxindex-cache")
    return tmp_path / "wxindex-cache"


def test_the_cache_lives_in_the_machine_local_folder(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(wxindex, "machine_local_dir", lambda: tmp_path / "machine")
    assert wxindex._cache_dir() == tmp_path / "machine" / "radio" / "wxindex-cache"
    assert not (tmp_path / "machine").exists()  # reading the path creates nothing


def test_refresh_writes_both_files_atomically_creating_the_folder(cache: Path) -> None:
    f = _fetcher({_STATES: json.dumps(_GOOD_STATES), _ALL: json.dumps(_GOOD_STATIONS)})
    result = wxindex.refresh_directory(fetcher=f)
    assert (result.state_count, result.station_count) == (1, 1)
    doc = json.loads((cache / "directory.json").read_text(encoding="utf-8"))
    assert doc["stations"] == _GOOD_STATIONS
    assert json.loads((cache / "states.json").read_text(encoding="utf-8")) == _GOOD_STATES
    assert not list(cache.glob("*.tmp"))


@pytest.mark.parametrize("bad", ["[]", "{}", '{"error": "busy"}', ""])
def test_a_bad_refresh_keeps_the_prior_valid_directory(cache: Path, bad: str) -> None:
    good = _fetcher({_STATES: json.dumps(_GOOD_STATES), _ALL: json.dumps(_GOOD_STATIONS)})
    wxindex.refresh_directory(fetcher=good)
    before = (cache / "directory.json").read_bytes()
    with pytest.raises(wxindex.WxIndexError) as caught:
        wxindex.refresh_directory(fetcher=_fetcher({_STATES: json.dumps(_GOOD_STATES), _ALL: bad}))
    assert not isinstance(caught.value, wxindex.WxIndexCacheError)
    assert (cache / "directory.json").read_bytes() == before


def test_a_cache_write_failure_is_reported_as_a_save_failure_not_a_fetch_failure(
    cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_a, **_k):
        raise PermissionError("read-only folder")

    monkeypatch.setattr(wxindex, "write_json_atomic", refuse)
    f = _fetcher({_STATES: json.dumps(_GOOD_STATES), _ALL: json.dumps(_GOOD_STATIONS)})
    with pytest.raises(wxindex.WxIndexCacheError) as caught:
        wxindex.refresh_directory(fetcher=f)
    assert "downloaded but could not be saved" in str(caught.value)
    assert caught.value.code == "QUILL-RADIO-WXINDEX-CACHE"


def test_a_fetch_failure_says_could_not_reach(cache: Path) -> None:
    def down(_url: str) -> str:
        raise wxindex.WxIndexError("Could not reach the NOAA Weather Radio directory: offline")

    with pytest.raises(wxindex.WxIndexError, match="Could not reach") as caught:
        wxindex.refresh_directory(fetcher=down)
    assert not isinstance(caught.value, wxindex.WxIndexCacheError)


def test_a_cache_folder_that_cannot_be_made_still_returns_the_live_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder", encoding="utf-8")
    monkeypatch.setattr(wxindex, "_cache_dir", lambda: blocker / "wxindex-cache")
    body = json.dumps(_GOOD_STATIONS)
    f = _fetcher({"https://api.wxindex.org/v1/states/virginia/stations": body})
    got = wxindex.stations_for_state("virginia", fetcher=f)
    assert [s.callsign for s in got] == ["KHB36"]


@pytest.mark.parametrize("content", [b"\xff\xfe\x00not utf-8", b"{not json", b""])
def test_an_unreadable_cache_file_is_no_cache(cache: Path, content: bytes) -> None:
    cache.mkdir(parents=True)
    (cache / "state-virginia.json").write_bytes(content)
    assert wxindex._read_cache("state-virginia.json") is None


def test_an_oversized_cache_file_is_not_read(cache: Path, monkeypatch) -> None:
    cache.mkdir(parents=True)
    (cache / "states.json").write_text(json.dumps(_GOOD_STATES), encoding="utf-8")
    monkeypatch.setattr(wxindex, "_MAX_CACHE_BYTES", 4)
    assert wxindex._read_cache("states.json") is None


def test_a_non_list_live_answer_falls_back_to_the_stale_cache(cache: Path) -> None:
    cache.mkdir(parents=True)
    (cache / "state-virginia.json").write_text(json.dumps(_GOOD_STATIONS), encoding="utf-8")
    f = _fetcher({"https://api.wxindex.org/v1/states/virginia/stations": '{"error": "x"}'})
    got = wxindex.stations_for_state("virginia", fetcher=f, max_age_seconds=0)
    assert [s.callsign for s in got] == ["KHB36"]
    stored = json.loads((cache / "state-virginia.json").read_text(encoding="utf-8"))
    assert stored == _GOOD_STATIONS  # the bad answer was not cached


def test_a_reply_that_is_not_utf8_is_a_wxindex_error(monkeypatch) -> None:
    class _Resp:
        headers: dict[str, str] = {}

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return None

    monkeypatch.setattr(wxindex_http.urllib.request, "urlopen", lambda *_a, **_k: _Resp())
    monkeypatch.setattr(wxindex_http, "read_bounded", lambda _resp, _cap: b"\xff\xfe[]")
    with pytest.raises(wxindex_http.WxIndexError, match="unreadable reply"):
        wxindex_http._default_fetch("https://api.wxindex.org/v1/states")
