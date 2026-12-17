"""Every sidebar destination shows what its name promises (2026-12-14).

Before this, Home, Collections, Smart Collections, Listen Later, Podcasts,
Radio and Recent all showed the whole library, and Archive showed everything
*but* the archived bookmarks. The rules are ``destinations.py``'s.
"""

from __future__ import annotations

import tempfile
from datetime import datetime, timedelta

import pytest

from quill.apps.beacon import destinations
from quill.apps.beacon.db import BeaconStore
from quill.apps.beacon.model import Beacon, Resource, SavedSearch

wx = pytest.importorskip("wx")


def _ms(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


def _library(store) -> None:
    """One bookmark per rule, each with a title naming why it is where it is."""
    now = datetime.now()
    old = now - timedelta(days=200)

    def add(title, rtype="web", *, added=old, opened=None, collections=(), **flags):
        res = Resource(title=title, type=rtype, primary_uri=f"https://x/{title}")
        b = Beacon(resource_id=res.resource_id, title=title, collections=list(collections))
        b.date_added = _ms(added)
        b.last_opened = _ms(opened) if opened else None
        for name, value in flags.items():
            setattr(b, name, value)
        store.put_beacon(b, resource=res)

    add("new this week", added=now)
    add("opened today", opened=now)
    add("opened last month", opened=now - timedelta(days=20))
    add("filed", collections=["Reading"])
    add("to hear", "podcastEpisode", collections=["Listen Later"])
    add("a show", "podcastShow")
    add("a station", "radioStation")
    add("archived one", archived=True)
    add("trashed one", trashed=True, added=now)
    store.put_saved_search(SavedSearch(name="Shows", query="type:show"))


@pytest.fixture
def store(tmp_path):
    s = BeaconStore(str(tmp_path / "dest.db"))
    _library(s)
    return s


EXPECTED = {
    "home": ["new this week", "opened today"],
    "collections": ["filed", "to hear"],
    "smart": ["a show"],
    "listen": ["to hear"],
    "podcasts": ["a show", "to hear"],
    "radio": ["a station"],
    "recent": ["opened last month", "opened today"],
    "archive": ["archived one"],
    "trash": ["trashed one"],
}


@pytest.mark.parametrize(("scope", "titles"), sorted(EXPECTED.items()))
def test_each_destination_shows_what_its_name_promises(store, scope, titles):
    found = destinations.results(store, scope, "", "title")
    assert sorted(b.title for b in found) == titles


def test_all_bookmarks_is_everything_but_the_trash(store):
    found = destinations.results(store, "all", "", "title")
    assert len(found) == 8 and "trashed one" not in {b.title for b in found}


def test_the_typed_search_narrows_a_destination_further(store):
    found = destinations.results(store, "podcasts", "type:episode", "title")
    assert [b.title for b in found] == ["to hear"]


def test_a_broken_smart_collection_does_not_empty_the_others(store):
    store.put_saved_search(SavedSearch(name="Broken", query='"'))
    found = destinations.results(store, "smart", "", "title")
    assert [b.title for b in found] == ["a show"]


# -- in the window ----------------------------------------------------------------------


@pytest.fixture
def frame(wx_session_app, wx_call_after, monkeypatch):
    monkeypatch.setenv("QUILLBEACON_DATA", tempfile.mkdtemp())
    wx_call_after(lambda *_a, **_k: None)
    from quill.apps.beacon.app import BeaconFrame

    monkeypatch.setattr(BeaconFrame, "_start_tray", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_start_capture_bridge", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_setup_auto_sync", lambda self: None)
    f = BeaconFrame()
    said: list[str] = []
    monkeypatch.setattr(f.announcer, "say", lambda msg, *a, **k: said.append(msg))
    f.said = said
    yield f
    f.Close()
    if f:
        f.Destroy()


def _choose(frame, label):
    from quill.apps.beacon import list_keys

    frame.dest_list.SetSelection(frame.dest_list.FindString(label))
    frame.said.clear()
    list_keys.select_destination(frame)


@pytest.mark.parametrize(
    ("label", "count"),
    [("Archive", 1), ("Podcasts", 2), ("Radio", 1), ("Listen Later", 1), ("Home", 2)],
)
def test_choosing_a_destination_shows_it_and_says_its_count_once(frame, label, count):
    _library(frame.store)
    _choose(frame, label)
    assert len(frame._results_cache) == count
    counts = [s for s in frame.said if "result" in s]
    assert counts == [f"{count} result{'s' if count != 1 else ''} (filtered)"]


def test_archive_no_longer_shows_the_unarchived(frame):
    _library(frame.store)
    _choose(frame, "Archive")
    assert [b.title for b in frame._results_cache] == ["archived one"]
