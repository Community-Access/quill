"""Metadata-only manual guarded Cast membership sync with inert receiving rows."""

import json
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import net_public
from quill.core.podcasts import public_collection_library as store
from quill.core.podcasts.feed_reader import FeedInfo
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, save_library
from quill.core.sync import guarded_membership_records as wire
from quill.core.sync.cast_guarded_membership_sync import DIRECTORY, FORMAT, sync_memberships
from quill.core.sync.places_config import PlacesConfig
from quill.ui import sync_places_command as command
from quill.ui.podcasts import collection_membership as membership

SOURCE = "https://publisher.example.org/list.opml"
FEED = "https://publisher.example.org/feed.xml"
AUDIO = "https://publisher.example.org/enclosure.mp3"


def _setup(tmp_path):
    one, two, shared = (tmp_path / name for name in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    return one, two, shared


def _prepared(title="Show", source=SOURCE, feed=FEED):
    return store.prepare(
        feed,
        title,
        FeedInfo(title, "", "", [PodcastEpisode("episode", "Episode", AUDIO)]),
        collection_url=source,
    )


def _enroll(path, title="Show"):
    show = _prepared(title)
    return store.follow_many(path, store.load(path), (show,))


def _wire(folder):
    return "\n".join(path.read_text() for path in (folder / DIRECTORY).glob("*.json"))


def test_two_devices_metadata_only_pending_then_explicit_refresh_and_recovery(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(net_public, "fetch", Mock(side_effect=AssertionError("No network in sync")))
    one, two, shared = _setup(tmp_path)
    original = _enroll(one)
    first = original.shows[0]
    ordinary = PodcastShow("ordinary", "Ordinary", feed_url="https://other.example.org/rss")
    save_library(two, PodcastLibrary(shows=[ordinary]))
    ordinary_before = (two / "podcasts_library.json").read_bytes()
    item = first.episodes[0]
    original = store.set_position(
        one, original, first.id, item.guid, audio_url=AUDIO, position_ms=12345, played=True
    )
    assert not sync_memberships(one, shared)[1]
    assert not sync_memberships(two, shared)[1]
    remote = store.load(two)
    pending = remote.shows[0]
    assert pending.id == first.id and pending.pending and not pending.episodes
    assert pending.public_collection_source_url == SOURCE and pending.feed_url == FEED
    content = _wire(shared)
    assert SOURCE in content and FEED in content and AUDIO not in content
    assert "12345" not in content and "played" not in content and "episodes" not in content
    assert not (two / store.DOWNLOAD_DIR).exists()
    assert (two / "podcasts_library.json").read_bytes() == ordinary_before
    # Explicit feed refresh is separate; local episode and progress never sync.
    remote = store.refresh(two, remote, _prepared())
    remote = store.set_position(
        two, remote, first.id, item.guid, audio_url=AUDIO, position_ms=9876, played=True
    )
    assert not sync_memberships(two, shared)[1]
    assert store.load(one).shows[0].episodes[0].position_ms == 12345
    store.unfollow(one, store.load(one), first.id)
    assert not sync_memberships(one, shared)[1]
    assert not sync_memberships(two, shared)[1]
    received = store.load(two)
    assert not received.shows and received.retired[0].episodes[0].position_ms == 9876
    assert (two / "podcasts_library.json").read_bytes() == ordinary_before
    # A later received re-enrollment is still pending, even with local archive.
    _enroll(one)
    assert not sync_memberships(one, shared)[1]
    assert not sync_memberships(two, shared)[1]
    received = store.load(two)
    assert received.shows[0].pending and not received.shows[0].episodes
    assert received.retired[0].episodes[0].position_ms == 9876
    reviewed = store.refresh(two, received, _prepared())
    assert reviewed.shows[0].episodes[0].position_ms == 9876 and not reviewed.retired
    net_public.fetch.assert_not_called()


def test_simultaneous_title_edit_holds_then_resolves_explicitly(tmp_path):
    one, two, shared = _setup(tmp_path)
    first = _enroll(one).shows[0]
    assert not sync_memberships(one, shared)[1]
    assert not sync_memberships(two, shared)[1]
    store.refresh(one, store.load(one), _prepared("First"))
    store.refresh(two, store.load(two), _prepared("Second"))
    assert not sync_memberships(one, shared)[1]
    before = (two / store.FILENAME).read_bytes(), _wire(shared)
    result, trouble = sync_memberships(two, shared)
    assert trouble and "conflicts" in result
    assert before == ((two / store.FILENAME).read_bytes(), _wire(shared))
    assert not sync_memberships(two, shared, prefer_local=True)[1]
    assert not sync_memberships(one, shared)[1]
    assert store.load(one).find_show(first.id).title == "Second"


def test_wire_rejects_extra_fields_private_urls_and_mixed_namespaces(tmp_path):
    one, _, shared = _setup(tmp_path)
    raw = {"category": wire.CATEGORY, "source_url": SOURCE, "address": FEED, "name": "Show"}
    assert wire.parse(raw) is not None
    for field in ("episodes", "audio_url", "position_ms", "permission"):
        assert wire.parse({**raw, field: AUDIO}) is None
    assert wire.parse({**raw, "source_url": "http://localhost/list"}) is None
    assert wire.parse({**raw, "address": FEED + "?token=x"}) is None
    assert wire.parse({**raw, "name": AUDIO}) is None
    directory = shared / DIRECTORY
    directory.mkdir()
    (directory / "0123456789abcdef.json").write_text(
        json.dumps({
            "format": FORMAT,
            "device": "0123456789abcdef",
            "records": [
                {
                    "key": "stations:" + "0" * 64,
                    "revision": 1,
                    "writer": "0123456789abcdef",
                    "row": None,
                }
            ],
        })
    )
    prior = _enroll(one)
    assert sync_memberships(one, shared)[1]
    assert store.load(one) == prior

    # A guarded membership cannot be smuggled into an ordinary Cast bookmark namespace.
    from quill.core.sync.cast_collection_merge import DIRECTORY as COLLECTION_DIRECTORY
    from quill.core.sync.cast_collection_merge import FORMAT as COLLECTION_FORMAT
    from quill.core.sync.cast_collection_merge import read_devices

    radio_dir = shared / COLLECTION_DIRECTORY
    radio_dir.mkdir()
    row = wire.parse(raw)
    (radio_dir / "0123456789abcdef.json").write_text(
        json.dumps({
            "format": COLLECTION_FORMAT,
            "device": "0123456789abcdef",
            "records": [{"key": row.key, "revision": 1, "writer": "0123456789abcdef", "row": raw}],
        })
    )
    with pytest.raises(ValueError, match="dedicated namespace"):
        read_devices(shared)


def test_private_schema_v1_upgrade_and_v2_refuses_pending_with_episodes(tmp_path):
    candidate = _prepared()
    raw = asdict(candidate)
    del raw["pending"]
    path = tmp_path / store.FILENAME
    path.write_text(
        json.dumps({
            "format": "quill-cast-guarded-subscriptions/1",
            "revision": 1,
            "guarded_subscriptions": [raw],
        })
    )
    original = store.load(tmp_path)
    assert original.shows == (candidate,) and not original.retired
    updated = store.unfollow(tmp_path, original, candidate.id)
    assert updated.retired == (candidate,) and not updated.shows
    encoded = json.loads(path.read_text())
    assert encoded["format"] == store.FORMAT
    assert not encoded.get("shows")  # legacy shared-library parser sees no feed rows
    invalid = {**asdict(candidate), "pending": True}
    encoded["guarded_subscriptions"] = [invalid]
    encoded["local_retired"] = []
    path.write_text(json.dumps(encoded))
    with pytest.raises(store.GuardedLibraryError):
        store.load(tmp_path)


def test_distinct_manual_cast_opt_in_never_background_or_other_app(tmp_path, monkeypatch):
    one, two, shared = _setup(tmp_path)
    _enroll(one)
    monkeypatch.setattr(command, "app_data_dir", lambda: one)
    monkeypatch.setattr(membership, "app_data_dir", lambda: one)
    monkeypatch.setattr(membership.life, "alive", lambda _host: True)
    config = PlacesConfig(
        enabled=True,
        remote_dir=str(shared),
        encrypted=False,
        interchange=False,
        share_guarded_memberships=True,
    )
    assert PlacesConfig.from_dict(config.to_dict()).share_guarded_memberships
    assert not command._sync_once(config, "").problem and not list(shared.iterdir())
    host = SimpleNamespace(_startup_app_id="cast", _announce=Mock())
    assert membership.enabled()
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", False)
    command.sync_now_with_open_library(host, config, "")
    assert not list(shared.iterdir())
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", True)
    command.sync_now_with_open_library(SimpleNamespace(_startup_app_id="radio"), config, "")
    assert not list(shared.iterdir())
    result = command.sync_now_with_open_library(host, config, "")
    assert "Guarded memberships synced" in result and (shared / DIRECTORY).exists()
    assert host._cast_guarded_membership_urls == {FEED}
    assert not (shared / "QUILL Cast Collections").exists()
    assert not (shared / "Listening Places").exists()
    assert not sync_memberships(two, shared)[1] and store.load(two).shows[0].pending
