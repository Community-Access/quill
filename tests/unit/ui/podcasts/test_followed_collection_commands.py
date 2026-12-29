"""The actual Cast command saves a collection only after a successful load."""

from types import SimpleNamespace

from quill.core.podcasts import followed_collections as collections
from quill.core.podcasts.subscriptions import PodcastLibrary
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


def test_follow_all_gate_does_not_misrepresent_unavailable_subscription(monkeypatch):
    monkeypatch.setattr(commands, "PUBLIC_COLLECTION_FOLLOW_ENABLED", False)
    messages = []
    host = SimpleNamespace(_announce=messages.append)
    commands.follow_all(host, [])
    assert messages == ["Following public collection feeds is not enabled yet."]


def test_reviewed_batch_uses_provenance_and_only_selected_new_feeds(monkeypatch, tmp_path):
    import sys
    from types import SimpleNamespace

    from quill.core.podcasts.models import PodcastShow

    source = "https://directory.example.org/collection.opml"
    collections.change(tmp_path, collections.Collection("News", source))
    feeds = [
        (source, collections.Feed(f"Show {i}", f"https://audio.example.org/{i}")) for i in range(23)
    ]
    fake_module = SimpleNamespace(
        read_public_collection_feed=lambda address, **kw: address,
        public_collection_show=lambda address, title, info, collection_url: SimpleNamespace(
            id=address, title=title, feed_url=address, public_collection_source_url=collection_url
        ),
    )
    monkeypatch.setitem(sys.modules, "quill.core.podcasts.public_collection_feed", fake_module)
    monkeypatch.setattr(commands, "PUBLIC_COLLECTION_FOLLOW_ENABLED", True)
    monkeypatch.setattr(commands, "_source_contains", lambda source, feed: True)
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands.life, "modal", lambda host, dlg, title: 1)
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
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
    # Existing user podcast is never converted to collection-owned settings.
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
    commands.follow_all(host, [*feeds, feeds[1]])
    assert "other 20" in confirmed[0]
    work, opts = callbacks[0]
    opts["on_success"]("op", work())
    assert [show.title for show in library.shows] == ["Personal Name", "Show 1", "Show 2"]
    assert stored == [True]
    assert "Followed 2" in messages[-1] and "20 new eligible" in messages[-1]
