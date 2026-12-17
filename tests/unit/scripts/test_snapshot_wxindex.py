"""Refresh the bundled directory only from a usable pair of replies (#2869)."""

import json

import pytest

from quill.core import storage
from quill.core.radio import wxindex_http, wxindex_snapshot
from scripts import snapshot_wxindex


@pytest.fixture
def directory(tmp_path, monkeypatch):
    path = tmp_path / "noaa_directory.json"
    path.write_bytes(b"previous snapshot")
    replies = {
        "states": '[{"state_slug":"AZ","state_name":"Arizona"}]',
        "all-known": '[{"callsign":"TEST","state_slug":"AZ","frequency":"162.55"}]',
    }

    def fetch(url):
        body = replies[url.rsplit("/", 1)[1]]
        if body is None:
            raise wxindex_http.WxIndexError("offline")
        return body

    monkeypatch.setattr(wxindex_http, "_default_fetch", fetch)
    monkeypatch.setattr(snapshot_wxindex, "snapshot_path", lambda: path)
    monkeypatch.setattr(wxindex_snapshot, "snapshot_path", lambda: path)
    return path, replies


@pytest.mark.parametrize("part", ["states", "all-known"])
@pytest.mark.parametrize("body", [None, "", "[]", "{}", "{", "[null]", '[{"error":"unavailable"}]'])
def test_incomplete_refresh_keeps_previous_bytes(directory, part, body, capsys):
    path, replies = directory
    replies[part] = body

    assert snapshot_wxindex.main() == 1
    assert path.read_bytes() == b"previous snapshot"
    out = capsys.readouterr()
    assert "Wrote" not in out.out
    assert "not updated" in out.err


@pytest.mark.parametrize("bad", [{"callsign": None}, {"callsign": "OTHER", "feeds": 1}])
def test_one_bad_row_cannot_replace_a_complete_snapshot(directory, bad):
    path, replies = directory
    replies["all-known"] = json.dumps([{"callsign": "TEST"}, bad])
    assert snapshot_wxindex.main() == 1
    assert path.read_bytes() == b"previous snapshot"


def test_interrupted_replace_keeps_previous_bytes_and_removes_temp(directory, monkeypatch):
    path, _ = directory

    def refuse(source, target):
        assert source.parent == path.parent and source != path
        assert target == path and path.read_bytes() == b"previous snapshot"
        raise PermissionError("busy")

    monkeypatch.setattr(storage, "_atomic_replace", refuse)
    assert snapshot_wxindex.main() == 1
    assert path.read_bytes() == b"previous snapshot"
    assert list(path.parent.iterdir()) == [path]


def test_successful_refresh_round_trips_through_radios_offline_reader(directory, capsys):
    path, replies = directory
    assert snapshot_wxindex.main() == 0
    assert "1 stations, 1 states" in capsys.readouterr().out
    assert json.loads(path.read_text(encoding="utf-8"))["stations"] == json.loads(
        replies["all-known"]
    )
    saved = wxindex_snapshot.load_snapshot()
    assert saved.generated_at
    assert saved.states[0].slug == "AZ"
    assert saved.stations[0].callsign == "TEST"
