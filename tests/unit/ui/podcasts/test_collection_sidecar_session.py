"""Offline proof that collection membership/playback never enters shared Cast state."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import public_collection_download
from quill.core.podcasts import public_collection_library as store
from quill.core.podcasts.feed_reader import parse_feed
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, save_library
from quill.ui.podcasts import collection_episode_session as session
from quill.ui.podcasts import collection_membership as membership
from quill.ui.podcasts import collection_tree
from quill.ui.podcasts import followed_collection_commands as commands

SOURCE = "https://example.org/collection.opml"
FEED = "https://example.org/feed.xml"
AUDIO = "https://example.org/audio.mp3"


def feed_info(title="Public"):
    return parse_feed(
        f"""<rss version='2.0'><channel><title>{title}</title>
    <item><title>Episode</title><guid>one</guid><enclosure url='{AUDIO}' type='audio/mpeg'/></item>
    </channel></rss>""".encode()
    )


def write_mp3(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = b"\xff\xfb\x90\x00" + b"\0" * 413
    path.write_bytes(frame * 4)


@pytest.fixture
def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", True)
    monkeypatch.setattr(membership, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(session, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(commands, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(membership.life, "alive", lambda _host: True)
    library = PodcastLibrary(
        shows=[PodcastShow("ordinary", "Ordinary", feed_url="https://ordinary.example/feed")]
    )
    save_library(tmp_path, library)
    shared = (tmp_path / "podcasts_library.json").read_bytes()
    show = store.prepare(FEED, "Public", feed_info(), collection_url=SOURCE)
    callbacks = []
    host = SimpleNamespace(
        frame=None,
        _safe_mode=False,
        _announce=Mock(),
        _podcast_library=library,
        _save_podcast_library=Mock(),
        _wx=SimpleNamespace(CallAfter=lambda fn, *a: fn(*a)),
        _task_manager=SimpleNamespace(
            submit=lambda label, work, **opts: callbacks.append((work, opts))
        ),
    )
    return tmp_path, host, show, callbacks, shared


def test_individual_follow_commits_sidecar_not_shared_after_explicit_preview(setup, monkeypatch):
    root, host, show, callbacks, shared = setup
    from quill.core.podcasts import followed_collections as core
    from quill.core.podcasts import public_collection_feed
    from quill.ui.podcasts import feed_preview_dialog

    class Preview:
        def __init__(self, *_a, allow_follow, collection_follow, **_kw):
            assert allow_follow and collection_follow

        def show(self):
            return True

    monkeypatch.setattr(commands, "_source_contains", lambda *_a: True)
    monkeypatch.setattr(feed_preview_dialog, "FeedPreviewDialog", Preview)
    monkeypatch.setattr(
        public_collection_feed, "read_public_collection_feed", lambda *_a, **_kw: feed_info()
    )
    commands._preview(host, core.Feed("Public", FEED), collection_url=SOURCE)
    work, opts = callbacks.pop()
    assert not store.load(root).shows
    opts["on_success"]("op", work())
    assert store.load(root).find_show(show.id) == show
    assert (root / "podcasts_library.json").read_bytes() == shared
    host._save_podcast_library.assert_not_called()


def test_my_collection_podcasts_available_when_publisher_list_empty(setup, monkeypatch):
    root, host, show, _callbacks, _shared = setup
    store.follow_many(root, store.load(root), (show,))
    host._cast_collection_registry = ()
    root_node = collection_tree.plan(host)
    my = next(node for node in root_node.children if node.id == "my:collections")
    seen = Mock()
    monkeypatch.setattr(membership, "open_my", seen)
    assert collection_tree.activate(host, (my.kind, my.id))
    seen.assert_called_once_with(host)


def test_follow_conflict_does_not_rebase_or_promote(setup, monkeypatch):
    root, host, show, _callbacks, shared = setup
    expected = store.load(root)
    other = store.prepare(
        "https://example.org/other.xml", "Other", feed_info("Other"), collection_url=SOURCE
    )
    store.follow_many(root, expected, (other,))
    monkeypatch.setattr(commands, "_source_contains", lambda *_a: True)
    assert membership.commit_follow(host, expected, (show,)) is None
    assert store.load(root).shows == (other,)
    assert (root / "podcasts_library.json").read_bytes() == shared


def test_explicit_download_and_play_passes_only_verified_local_path(setup, monkeypatch):
    root, host, show, callbacks, shared = setup
    store.follow_many(root, store.load(root), (show,))
    item = show.episodes[0]
    path = store.download_path(root, show, item)
    player = Mock()
    make = Mock(return_value=player)
    active = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())

    def download(url, target, **kwargs):
        assert url == AUDIO and target == path
        assert not kwargs["cancel_event"].is_set()
        write_mp3(target)
        return "completed"

    monkeypatch.setattr(public_collection_download, "download_public_mp3", download)
    active.download_or_play(item.guid, play=True, create_player=make)
    make.assert_not_called()
    work, opts = callbacks.pop()
    opts["on_success"]("op", work())
    assert player.play_episode.call_args.kwargs["source"] == str(path)
    assert AUDIO not in str(player.play_episode.call_args)
    active.checkpoint(show.id, item.guid, 4321)
    assert store.load(root).find_show(show.id).find_episode(item.guid).position_ms == 4321
    active.finished(show.id, item.guid)
    assert store.load(root).find_show(show.id).find_episode(item.guid).played
    assert player.play_episode.call_count == 1
    assert (root / "podcasts_library.json").read_bytes() == shared
    host._save_podcast_library.assert_not_called()
    active.close()
    player.shutdown.assert_called_once()


def test_stop_and_stale_completion_never_open_local_player(setup, monkeypatch):
    root, host, show, callbacks, _shared = setup
    store.follow_many(root, store.load(root), (show,))
    item = show.episodes[0]
    active = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    make = Mock()
    active.download_or_play(item.guid, play=True, create_player=make)
    work, opts = callbacks.pop()
    active.stop()
    assert work()[0] == "cancelled"
    opts["on_success"]("op", ("completed", SimpleNamespace(is_set=lambda: False)))
    make.assert_not_called()


def test_local_path_unverified_or_unfollowed_never_plays(setup):
    root, host, show, callbacks, _shared = setup
    saved = store.follow_many(root, store.load(root), (show,))
    item = show.episodes[0]
    path = store.download_path(root, show, item)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"#EXTM3U\nhttp://localhost/private")
    active = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    make = Mock()
    active.download_or_play(item.guid, play=True, create_player=make)
    make.assert_not_called()
    _work, opts = callbacks.pop()
    store.unfollow(root, saved, show.id)
    opts["on_success"]("op", ("completed", SimpleNamespace(is_set=lambda: False)))
    make.assert_not_called()


def test_refresh_is_explicit_and_preserves_membership_and_positions(setup, monkeypatch):
    root, host, show, callbacks, shared = setup
    saved = store.follow_many(root, store.load(root), (show,))
    item = show.episodes[0]
    store.set_position(
        root, saved, show.id, item.guid, audio_url=AUDIO, position_ms=1234, played=False
    )
    from quill.core.podcasts import public_collection_feed

    feed = Mock(return_value=feed_info("Updated"))
    monkeypatch.setattr(public_collection_feed, "read_public_collection_feed", feed)
    active = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    feed.assert_not_called()
    active.refresh()
    work, opts = callbacks.pop()
    opts["on_success"]("op", work())
    updated = store.load(root).find_show(show.id)
    assert updated.title == "Updated" and updated.episodes[0].position_ms == 1234
    assert (root / "podcasts_library.json").read_bytes() == shared


def test_exact_sidecar_unfollow_leaves_overlapping_ordinary_show_unchanged(setup, monkeypatch):
    root, host, show, _callbacks, _shared = setup
    from quill.core.podcasts import followed_collections as core
    from quill.ui.podcasts import collection_tree_actions as actions

    store.follow_many(root, store.load(root), (show,))
    host._podcast_library.add_show(PodcastShow("overlap", "Ordinary overlap", feed_url=FEED))
    publisher = core.Collection("Publisher", SOURCE)
    feed = core.Feed("Public", FEED)
    host._cast_collection_registry = (publisher,)
    host._cast_collection_snapshots = {SOURCE: core.Snapshot((feed,), "", "Cached")}
    branch = collection_tree.plan(host).children[0]
    row = branch.children[0]
    monkeypatch.setattr(actions, "_confirm", lambda *_a: True)
    menu = dict(collection_tree.context_entries(host, (row.kind, row.id)))
    assert "&Unfollow Collection Podcast..." in menu
    menu["&Unfollow Collection Podcast..."]()
    assert not store.load(root).shows
    assert host._podcast_library.find_show("overlap") is not None
    host._save_podcast_library.assert_not_called()


def test_competing_ordinary_play_cancels_pending_guarded_download(setup):
    root, host, show, callbacks, _shared = setup
    from quill.ui.podcasts.collection_episodes_dialog import stop_for_competing_playback

    store.follow_many(root, store.load(root), (show,))
    working = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    host._guarded_collection_dialog = SimpleNamespace(session=working)
    make = Mock()
    working.download_or_play(show.episodes[0].guid, play=True, create_player=make)
    work, opts = callbacks.pop()
    stop_for_competing_playback(host)
    assert work()[0] == "cancelled"
    opts["on_success"]("op", ("completed", SimpleNamespace(is_set=lambda: False)))
    make.assert_not_called()


def test_corrupt_sidecar_cannot_be_overwritten_by_follow(setup, monkeypatch):
    root, host, show, _callbacks, shared = setup
    path = root / store.FILENAME
    path.write_bytes(b"{invalid-sidecar")
    before = path.read_bytes()
    assert membership.snapshot(host) is None
    assert path.read_bytes() == before
    assert (root / "podcasts_library.json").read_bytes() == shared


def test_task_manager_cancel_after_download_finishes_prevents_play(setup, monkeypatch):
    root, host, show, callbacks, _shared = setup
    from quill.stability.task_manager import CancellationToken

    store.follow_many(root, store.load(root), (show,))
    active = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    make = Mock()

    def download(_url, target, **_kwargs):
        write_mp3(target)
        return "completed"

    monkeypatch.setattr(public_collection_download, "download_public_mp3", download)
    active.download_or_play(show.episodes[0].guid, play=True, create_player=make)
    work, opts = callbacks.pop()
    token = CancellationToken()
    result = work(cancellation_token=token)
    token.cancel()
    opts["on_success"]("op", result)
    make.assert_not_called()


def test_manual_queue_plays_local_only_and_consumes_only_on_finish(setup):
    from quill.core.podcasts import public_collection_queue as queue

    root, host, show, callbacks, shared = setup
    store.follow_many(root, store.load(root), (show,))
    episode = show.episodes[0]
    path = store.download_path(root, show, episode)
    write_mp3(path)
    saved = queue.add_local(root, queue.load(root), show.id, episode.guid)
    entry = saved.entries[0]
    working = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    player = Mock()
    make = Mock(return_value=player)
    working.play_queue_entry(entry, make)
    assert player.play_episode.call_args.kwargs["source"] == str(path)
    assert not callbacks
    working.stop()
    assert queue.load(root) == saved  # stop keeps this row for next time
    working.play_queue_entry(entry, make)
    working.finished(show.id, episode.guid)
    assert not queue.load(root).entries
    assert not callbacks and make.call_count == 2  # no automatic next or download
    assert (root / "podcasts_library.json").read_bytes() == shared
    working.close()


def test_manual_queue_missing_file_and_removed_row_never_start_download(setup):
    from quill.core.podcasts import public_collection_queue as queue

    root, host, show, callbacks, _shared = setup
    store.follow_many(root, store.load(root), (show,))
    episode = show.episodes[0]
    path = store.download_path(root, show, episode)
    write_mp3(path)
    saved = queue.add_local(root, queue.load(root), show.id, episode.guid)
    entry = saved.entries[0]
    working = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    make = Mock()
    path.unlink()
    working.play_queue_entry(entry, make)
    write_mp3(path)
    queue.remove(root, saved, entry.key)
    working.play_queue_entry(entry, make)
    make.assert_not_called()
    assert not callbacks


def test_queue_child_opens_only_manual_local_collection_window(setup, monkeypatch):
    _root, host, _show, _callbacks, _shared = setup
    from quill.ui.podcasts import collection_queue_dialog

    host._cast_collection_registry = ()
    planned = collection_tree.plan(host)
    child = next(row for row in planned.children if row.id == "queue:collections")
    seen = Mock()
    monkeypatch.setattr(collection_queue_dialog, "open_queue", seen)
    assert collection_tree.activate(host, (child.kind, child.id))
    seen.assert_called_once_with(host)


def test_queue_cas_conflict_after_playback_preserves_new_order(setup):
    from quill.core.podcasts import public_collection_queue as queue

    root, host, show, _callbacks, _shared = setup
    store.follow_many(root, store.load(root), (show,))
    episode = show.episodes[0]
    write_mp3(store.download_path(root, show, episode))
    saved = queue.add_local(root, queue.load(root), show.id, episode.guid)
    working = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    working.play_queue_entry(saved.entries[0], Mock(return_value=Mock()))
    queue.remove(root, saved, saved.entries[0].key)
    changed = queue.add_local(root, queue.load(root), show.id, episode.guid)
    working.finished(show.id, episode.guid)
    assert queue.load(root) == changed
    working.close()


def test_queue_player_error_followed_by_late_finish_never_consumes_row(setup):
    from quill.core.podcasts import public_collection_queue as queue

    root, host, show, _callbacks, _shared = setup
    store.follow_many(root, store.load(root), (show,))
    episode = show.episodes[0]
    write_mp3(store.download_path(root, show, episode))
    saved = queue.add_local(root, queue.load(root), show.id, episode.guid)
    working = session.CollectionEpisodeSession(host, show.id, Mock(), Mock())
    working.play_queue_entry(saved.entries[0], Mock(return_value=Mock()))
    working.player_failed(working.play_token)
    working.finished(show.id, episode.guid)
    assert queue.load(root) == saved
    assert not store.load(root).find_show(show.id).episodes[0].played
    working.close()


def test_pending_sync_requires_explicit_publisher_verification_before_feed(setup, monkeypatch):
    root, host, show, callbacks, shared = setup
    from quill.core.podcasts import followed_collections, public_collection_feed
    from quill.ui.podcasts import collection_tree_actions

    pending = store.pending_show(SOURCE, FEED, show.title)
    store._commit(root, store.load(root), (pending,))
    consent = Mock(return_value=False)
    publisher = Mock(
        return_value=followed_collections.Snapshot(
            (followed_collections.Feed("Public", FEED),),
            "now",
            "Cached",
            fresh=False,
        )
    )
    feed = Mock(return_value=feed_info())
    monkeypatch.setattr(collection_tree_actions, "_confirm", consent)
    monkeypatch.setattr(followed_collections, "refresh", publisher)
    monkeypatch.setattr(public_collection_feed, "read_public_collection_feed", feed)
    active = session.CollectionEpisodeSession(host, pending.id, Mock(), Mock())
    assert not callbacks
    active.refresh()
    consent.assert_called_once()
    assert not callbacks
    publisher.assert_not_called()
    feed.assert_not_called()

    consent.return_value = True
    active.refresh()
    work, opts = callbacks.pop()
    opts["on_success"]("op", work())
    publisher.assert_called_once()
    feed.assert_not_called()  # cached fallback is not proof for an incoming membership
    assert store.load(root).find_show(pending.id).pending

    publisher.return_value = followed_collections.Snapshot(
        (followed_collections.Feed("Other", "https://example.org/other.xml"),),
        "now",
        "Fresh",
        fresh=True,
    )
    active.refresh()
    work, opts = callbacks.pop()
    opts["on_success"]("op", work())
    feed.assert_not_called()
    assert store.load(root).find_show(pending.id).pending

    publisher.return_value = followed_collections.Snapshot(
        (followed_collections.Feed("Public", FEED),),
        "now",
        "Fresh",
        fresh=True,
    )
    active.refresh()
    work, opts = callbacks.pop()
    opts["on_success"]("op", work())
    feed.assert_called_once()
    result = store.load(root).find_show(pending.id)
    assert not result.pending and len(result.episodes) == 1
    assert (root / "podcasts_library.json").read_bytes() == shared
