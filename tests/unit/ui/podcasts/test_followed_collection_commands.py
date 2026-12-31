"""The actual Cast command saves a collection only after a successful load."""

from types import SimpleNamespace

from quill.core.podcasts import followed_collections as collections
from quill.core.podcasts import public_collection_release
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import collection_membership as membership
from quill.ui.podcasts import followed_collection_commands as commands


def test_follow_collection_does_not_subscribe(monkeypatch, tmp_path):
    url = "https://directory.example.org/collection.opml"
    answers = iter([url])
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands, "_entry", lambda *_a: next(answers))
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
    saved = []
    host = SimpleNamespace(_announce=saved.append, _podcast_library=PodcastLibrary())
    callbacks = []
    monkeypatch.setattr(commands, "_load", lambda _host, _row, arrived: callbacks.append(arrived))
    commands.follow(host)
    assert not collections.load(tmp_path)
    snapshot = collections.Snapshot(
        (collections.Feed("Show", "https://one.example.org/rss"),), "", "", "News", ""
    )
    callbacks[0](snapshot)
    assert collections.load(tmp_path) == (collections.Collection("News", url, publisher="News"),)
    assert not host._podcast_library.shows
    assert "Following News" in saved[-1]


def test_follow_collection_busy_is_announced_and_an_explicit_retry_works(monkeypatch, tmp_path):
    from quill.core.file_lock import serialized_write

    url = "https://directory.example.org/collection.opml"
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands, "_entry", lambda *_a: url)
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
    callbacks, messages = [], []
    host = SimpleNamespace(_announce=messages.append, _podcast_library=PodcastLibrary())
    monkeypatch.setattr(commands, "_load", lambda _host, _row, arrived: callbacks.append(arrived))
    snapshot = collections.Snapshot(
        (collections.Feed("Show", "https://one.example.org/rss"),), "", "", "News", ""
    )
    commands.follow(host)
    with serialized_write(tmp_path / collections.REGISTRY):
        callbacks.pop()(snapshot)
        assert not collections.load(tmp_path)
        assert messages[-1] == "Collections are busy. Nothing was changed. Try following again."
    commands.follow(host)
    callbacks.pop()(snapshot)
    assert len(collections.load(tmp_path)) == 1
    assert "Following News" in messages[-1]
    assert not host._podcast_library.shows


def test_follow_all_gate_does_not_misrepresent_unavailable_subscription(monkeypatch):
    assert membership.enabled() and not public_collection_release.follow_enabled()
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", False)
    messages = []
    host = SimpleNamespace(_announce=messages.append)
    commands.follow_all(host, [])
    assert messages == ["Following public collection feeds is not enabled yet."]


def test_reviewed_batch_uses_sidecar_and_only_selected_new_feeds(monkeypatch, tmp_path):
    from quill.core.podcasts import public_collection_feed
    from quill.core.podcasts import public_collection_library as store
    from quill.core.podcasts.feed_reader import parse_feed
    from quill.core.podcasts.models import PodcastShow
    from quill.ui.podcasts import collection_membership as membership

    source = "https://directory.example.org/collection.opml"
    collections.change(tmp_path, collections.Collection("News", source))
    feeds = [
        (source, collections.Feed(f"Show {i}", f"https://audio.example.org/{i}")) for i in range(23)
    ]

    def read_feed(address, **_kwargs):
        index = address.rsplit("/", 1)[-1]
        return parse_feed(
            f"""<rss version='2.0'><channel><title>Show {index}</title>
        <item><title>Episode</title><guid>one</guid>
        <enclosure url='https://audio.example.org/media.mp3' type='audio/mpeg'/>
        </item></channel></rss>""".encode()
        )

    monkeypatch.setattr(public_collection_feed, "read_public_collection_feed", read_feed)
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", True)
    monkeypatch.setattr(commands, "_source_contains", lambda source, feed: True)
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands.life, "modal", lambda host, dlg, title: 1)
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(membership, "app_data_dir", lambda: tmp_path)
    messages, callbacks, stored, confirmed = [], [], [], []

    class Dialog:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return None

        def SetSelections(self, indexes):
            self.indexes = indexes

        def GetSelections(self):
            return self.indexes[:2]

    library = PodcastLibrary()
    library.add_show(PodcastShow(id="existing", title="Personal Name", feed_url=feeds[0][1].url))
    host = SimpleNamespace(
        _announce=messages.append,
        _safe_mode=False,
        frame=None,
        _podcast_library=library,
        _save_podcast_library=lambda: stored.append(True),
        _task_manager=SimpleNamespace(
            submit=lambda name, work, **opts: callbacks.append((work, opts))
        ),
        _wx=SimpleNamespace(
            ID_OK=1,
            YES=2,
            YES_NO=4,
            NO_DEFAULT=8,
            ICON_QUESTION=16,
            MultiChoiceDialog=lambda *_a: Dialog(),
            MessageBox=lambda message, *_a: confirmed.append(message) or 2,
            CallAfter=lambda callback, *args: callback(*args),
        ),
    )
    assert not public_collection_release.follow_enabled()
    commands.follow_all(host, [*feeds, feeds[1]])
    assert "other 20" in confirmed[0]
    work, opts = callbacks[0]
    opts["on_success"]("op", work())
    assert [show.title for show in library.shows] == ["Personal Name"]
    assert [show.title for show in store.load(tmp_path).shows] == ["Show 1", "Show 2"]
    assert not stored
    assert "Followed 2" in messages[-1] and "20 new eligible" in messages[-1]
    # Closing the independent gate before delivery cannot enroll a new feed.
    commands.follow_all(host, [*feeds, feeds[1]])
    work, opts = callbacks[-1]
    prepared = work()
    assert prepared[0]
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", False)
    opts["on_success"]("op", prepared)
    assert [show.title for show in store.load(tmp_path).shows] == ["Show 1", "Show 2"]
    assert not stored
    assert messages[-1] == "Cancelled. No podcasts were followed."


def test_disabled_follow_never_exposes_guarded_addresses_to_legacy_store(monkeypatch, tmp_path):
    import json

    from quill.core.podcasts import public_collection_feed
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscriptions import save_library
    from quill.ui.podcasts import feed_preview_dialog

    source = "https://publisher.example.org/collection.opml"
    address = "https://publisher.example.org/guarded.xml"
    enclosure = "https://publisher.example.org/guarded.mp3"
    ordinary = PodcastShow("ordinary", "Ordinary", feed_url="https://other.example.org/rss")
    library = PodcastLibrary(shows=[ordinary])
    save_library(tmp_path, library)
    path = tmp_path / "podcasts_library.json"
    before = path.read_bytes()
    pending, messages, allowed = [], [], []

    class Preview:
        def __init__(self, *_args, allow_follow, **_kwargs):
            allowed.append(allow_follow)

        def show(self):
            # Even a forged or stale affirmative response cannot enroll a feed.
            return True

    def read(address_, **_kwargs):
        assert address_ == address
        return SimpleNamespace(episodes=[SimpleNamespace(audio_url=enclosure)])

    monkeypatch.setattr(feed_preview_dialog, "FeedPreviewDialog", Preview)
    monkeypatch.setattr(public_collection_feed, "read_public_collection_feed", read)
    monkeypatch.setattr(commands.life, "alive", lambda _host: True)
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
    host = SimpleNamespace(
        frame=None,
        _safe_mode=False,
        _announce=messages.append,
        _podcast_library=library,
        _save_podcast_library=lambda: save_library(tmp_path, library),
        _wx=SimpleNamespace(CallAfter=lambda cb, *args: cb(*args)),
        _task_manager=SimpleNamespace(
            submit=lambda name, work, **opts: pending.append((name, work, opts))
        ),
    )
    feed = collections.Feed("Guarded show", address)
    assert membership.enabled() and not public_collection_release.follow_enabled()
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", False)
    commands._preview(host, feed, collection_url=source)
    name, work, opts = pending.pop()
    assert name == "cast-collection-preview"
    opts["on_success"](name, work())
    assert allowed == [False]
    commands.follow_all(host, [(source, feed)])
    assert not pending and messages[-1] == "Following public collection feeds is not enabled yet."
    assert not library.add_show(
        PodcastShow(
            "guarded",
            "Guarded",
            feed_url=address,
            public_collection_only=True,
            public_collection_source_url=source,
        )
    )
    assert library.shows == [ordinary]
    # Both old Cast and old Radio read this exact shared file. Their readers
    # may ignore provenance but neither gets the guarded addresses at all.
    assert path.read_bytes() == before
    legacy = json.loads(path.read_text(encoding="utf-8"))
    assert [row["feed_url"] for row in legacy["shows"]] == [ordinary.feed_url]
    assert all(url.encode() not in before for url in (source, address, enclosure))
    # Simulate the essential older writer behavior: it drops unknown guarded
    # fields as it reserializes each show. No guarded feed is visible to that
    # parser before OR after the write, while the ordinary record survives.
    old_fields = ("id", "title", "feed_url", "episodes")
    legacy["shows"] = [
        {key: value for key, value in row.items() if key in old_fields} for row in legacy["shows"]
    ]
    path.write_text(json.dumps(legacy), encoding="utf-8")
    from quill.core.podcasts.subscriptions import load_library

    after = load_library(tmp_path)
    assert [show.feed_url for show in after.shows] == [ordinary.feed_url]
    assert all(url.encode() not in path.read_bytes() for url in (source, address, enclosure))
