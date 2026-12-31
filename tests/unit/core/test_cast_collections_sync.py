"""Portable followed-source metadata; never follow feeds or fetch caches."""

from types import SimpleNamespace

from quill.core.podcasts import followed_collections as collections
from quill.core.sync.cast_collections_sync import DIRECTORY, sync_collections
from quill.core.sync.places_config import PlacesConfig
from quill.core.sync.subscriptions_policy import SubscriptionPolicy
from quill.core.sync.subscriptions_sync import is_private
from quill.ui import sync_places_command as command


def _setup(tmp_path):
    one, two, shared = (tmp_path / name for name in ("one", "two", "shared"))
    for path in (one, two, shared):
        path.mkdir()
    return one, two, shared


def test_public_collection_fields_round_trip_and_deletion_is_not_subscription(tmp_path):
    one, two, shared = _setup(tmp_path)
    item = collections.Collection(
        "News",
        "https://publisher.example.org/index.opml",
        "Publisher",
        "News title",
        "My alias",
        "My folder",
        True,
        3,
    )
    # The collection registry permits this source, but public portable sync
    # conservatively keeps percent-escaped/ambiguous paths on their device.
    local = collections.Collection("Local source", "https://publisher.example.org/a%20b.opml")
    assert collections.change(one, item)
    assert collections.change(two, local)
    assert not sync_collections(one, shared)[1]
    assert not sync_collections(two, shared)[1]
    assert collections.load(two) == (local, item)
    assert not (two / "podcasts.json").exists()
    assert not (shared / "Listening Places").exists()
    assert all("a%20b" not in p.read_text() for p in (shared / DIRECTORY).glob("*.json"))
    assert collections.change(one, item, remove=True)
    assert not sync_collections(one, shared)[1]
    assert not sync_collections(two, shared)[1]
    assert collections.load(two) == (local,)


def test_conflict_holds_all_edits_until_explicit_local_choice(tmp_path):
    one, two, shared = _setup(tmp_path)
    item = collections.Collection("News", "https://publisher.example.org/index.opml")
    assert collections.change(one, item)
    assert not sync_collections(one, shared)[1]
    assert not sync_collections(two, shared)[1]
    assert collections.rename(one, item, "First edit")
    assert collections.rename(two, item, "Second edit")
    assert not sync_collections(one, shared)[1]
    before = {p.name: p.read_bytes() for p in (shared / DIRECTORY).glob("*.json")}
    details, trouble = sync_collections(two, shared)
    assert trouble and "conflict" in details
    assert collections.load(two)[0].custom_name == "Second edit"
    assert before == {p.name: p.read_bytes() for p in (shared / DIRECTORY).glob("*.json")}
    assert not sync_collections(two, shared, prefer_local=True)[1]
    assert not sync_collections(one, shared)[1]
    assert collections.load(one)[0].custom_name == "Second edit"


def test_manual_cast_sync_uses_existing_folder_without_position_or_subscription_sync(
    tmp_path, monkeypatch
):
    one, _, shared = _setup(tmp_path)
    assert collections.change(
        one, collections.Collection("News", "https://publisher.example.org/index.opml")
    )
    monkeypatch.setattr(command, "app_data_dir", lambda: one)
    config = PlacesConfig(
        enabled=True,
        remote_dir=str(shared),
        encrypted=False,
        interchange=False,
        share_collections=True,
    )
    assert not command._sync_once(config, "").problem
    assert not list(shared.iterdir())  # background/ordinary place sync does not send collections
    result = command.sync_now_with_open_library(SimpleNamespace(_startup_app_id="cast"), config, "")
    assert "Collections synced" in result
    assert (shared / DIRECTORY).is_dir()
    assert not (shared / "Listening Places").exists()


def test_transient_conflict_choice_is_never_saved_and_restricted_show_is_local():
    config = PlacesConfig(share_collections=True, collection_conflicts_keep_local=True)
    restored = PlacesConfig.from_dict(config.to_dict())
    assert restored.share_collections and not restored.collection_conflicts_keep_local
    show = SimpleNamespace(
        feed_url="https://publisher.example.org/feed.xml", public_collection_only=True
    )
    assert is_private(show) and SubscriptionPolicy().keeps_local(show)


def test_nonselected_collection_rows_are_not_replaced_by_unknown_fields(tmp_path):
    import json

    one, _, shared = _setup(tmp_path)
    assert collections.change(
        one, collections.Collection("News", "https://publisher.example.org/index.opml")
    )
    path = one / collections.REGISTRY
    raw = json.loads(path.read_text())
    raw["collections"][0]["future_field"] = {"preserve": True}
    path.write_text(json.dumps(raw))
    before = path.read_bytes()
    assert sync_collections(one, shared)[1]
    assert path.read_bytes() == before and not list(shared.iterdir())


def test_known_collection_becoming_nonportable_does_not_publish_tombstone(tmp_path):
    import json

    one, two, shared = _setup(tmp_path)
    item = collections.Collection("News", "https://publisher.example.org/index.opml")
    assert collections.change(one, item)
    assert not sync_collections(one, shared)[1]
    assert not sync_collections(two, shared)[1]
    path = one / collections.REGISTRY
    raw = json.loads(path.read_text())
    raw["collections"][0]["publisher"] = "private@example.org"
    path.write_text(json.dumps(raw))
    before = (
        path.read_bytes(),
        {p.name: p.read_bytes() for p in (shared / DIRECTORY).glob("*.json")},
    )
    assert sync_collections(one, shared)[1]
    assert before == (
        path.read_bytes(),
        {p.name: p.read_bytes() for p in (shared / DIRECTORY).glob("*.json")},
    )
    assert not sync_collections(two, shared)[1]
    assert collections.load(two) == (item,)
