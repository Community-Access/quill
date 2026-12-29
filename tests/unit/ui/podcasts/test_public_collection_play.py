"""Public collection Play is explicit, persistent download then verified local audio."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts.download_support import DownloadItem
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import public_collection_play as play
from quill.ui.podcasts import show_actions


class Queue:
    def __init__(self):
        self.items = {}
        self.cancelled = []

    def get(self, key):
        return self.items.get(key)

    def enqueue(self, item_id, **kwargs):
        item = DownloadItem(item_id, **kwargs)
        self.items[item_id] = item
        return item

    def cancel_item(self, key):
        self.cancelled.append(key)
        self.items[key]._cancel_event.set()
        self.items[key].status = "cancelled"


@pytest.fixture
def setup(tmp_path):
    episode = PodcastEpisode("e", "Episode", "https://example.org/audio.mp3")
    show = PodcastShow(
        "s",
        "Show",
        episodes=[episode],
        public_collection_only=True,
        public_collection_source_url="https://example.org/collection.opml",
        feed_url="https://example.org/feed.xml",
    )
    library = PodcastLibrary(shows=[show])
    controller = SimpleNamespace(state=SimpleNamespace(state=SimpleNamespace(name="STOPPED")))
    controller.stop = Mock(side_effect=lambda: play.cancel(controller))
    queue = Queue()
    host = SimpleNamespace(
        _podcast_library=library,
        _podcast_controller=controller,
        _podcast_download_queue=queue,
        _podcast_download_root=lambda: tmp_path,
        _announce=Mock(),
        _safe_mode=False,
    )
    return host, show, episode, queue


def finish(item, episode):
    frame = b"\xff\xfb\x90\x00" + b"\0" * 413
    item.destination.parent.mkdir(parents=True, exist_ok=True)
    item.destination.write_bytes(frame * 4)
    item.status = "completed"
    episode.downloaded_path = str(item.destination)


def test_selected_play_downloads_once_and_starts_only_verified_completion(setup, monkeypatch):
    host, show, episode, queue = setup
    starter = Mock(return_value=True)
    monkeypatch.setattr(show_actions, "start_episode_playback", starter)
    assert play.request(host, show, episode)
    item = queue.get("s:e")
    assert item.public_collection_only
    assert item.auth_header == "" and item.url == episode.audio_url
    assert item.destination.suffix == ".mp3"
    assert play.request(host, show, episode) and queue.get("s:e") is item
    starter.assert_not_called()
    finish(item, episode)
    play.complete(host, item)
    play.complete(host, item)
    starter.assert_called_once()
    assert starter.call_args.args[2:] == (show, episode)
    assert "Download complete" in host._announce.call_args.args[0]


def test_stop_cancels_owned_transfer_and_late_completion_cannot_play(setup, monkeypatch):
    host, show, episode, queue = setup
    starter = Mock()
    monkeypatch.setattr(show_actions, "start_episode_playback", starter)
    assert play.request(host, show, episode)
    item = queue.get("s:e")
    host._podcast_controller.stop()
    assert queue.cancelled == ["s:e"]
    finish(item, episode)
    play.complete(host, item)
    starter.assert_not_called()


def test_existing_user_download_remains_after_pending_play_cancelled(setup):
    host, show, episode, queue = setup
    show_actions.enqueue_episode_download(queue, host._podcast_download_root(), show, episode)
    item = queue.get("s:e")
    assert play.request(host, show, episode)
    host._podcast_controller.stop()
    assert queue.get("s:e") is item and not queue.cancelled


@pytest.mark.parametrize(
    "case",
    [
        "changed",
        "feed_changed",
        "cancelled",
        "replaced",
        "owner_closed",
        "unverified",
        "another_play",
    ],
)
def test_stale_or_unverified_completion_never_plays(setup, monkeypatch, case):
    host, show, episode, queue = setup
    starter = Mock()
    monkeypatch.setattr(show_actions, "start_episode_playback", starter)
    assert play.request(host, show, episode)
    item = queue.get("s:e")
    finish(item, episode)
    if case == "changed":
        episode.audio_url = "https://example.org/new.mp3"
    elif case == "feed_changed":
        show.feed_url = "https://example.org/replaced.xml"
    elif case == "another_play":
        host._podcast_controller.state.state.name = "PLAYING"
    elif case == "cancelled":
        item._cancel_event.set()
    elif case == "replaced":
        queue.items[item.item_id] = object()
    elif case == "owner_closed":
        host._podcast_manager_closed = True
    else:
        item.destination.write_bytes(b"#EXTM3U\nhttps://localhost/secret")
    play.complete(host, item)
    starter.assert_not_called()


def test_ordinary_and_automatic_routes_do_not_queue_collection_media(setup):
    host, show, episode, queue = setup
    assert (
        show_actions.start_episode_playback(
            host._podcast_controller, host._podcast_library, show, episode
        )
        is False
    )
    assert not queue.items
    host._safe_mode = True
    assert play.request(host, show, episode)
    assert not queue.items
    show.public_collection_only = False
    assert not play.request(host, show, episode)
    assert not queue.items


def test_visible_transfer_failure_retires_play(setup):
    host, show, episode, queue = setup
    assert play.request(host, show, episode)
    item = queue.get("s:e")
    item.status = "failed"
    play.status(host, item)
    assert host._podcast_controller._public_collection_pending_play is None
    assert "Could not download" in host._announce.call_args.args[0]


def test_completed_old_item_without_saved_file_cannot_be_a_pending_replay(setup, monkeypatch):
    host, show, episode, queue = setup
    show_actions.enqueue_episode_download(queue, host._podcast_download_root(), show, episode)
    item = queue.get("s:e")
    item.status = "completed"  # retained queue row, but no saved audio file
    monkeypatch.setattr(show_actions, "enqueue_episode_download", lambda *_a, **_kw: None)
    assert play.request(host, show, episode)
    assert getattr(host._podcast_controller, "_public_collection_pending_play", None) is None
    assert "Could not prepare" in host._announce.call_args.args[0]


def test_fast_completed_new_item_waits_for_backing_file_record(setup, monkeypatch):
    host, show, episode, queue = setup
    ordinary = show_actions.enqueue_episode_download

    def enqueue(*args, **kwargs):
        ordinary(*args, **kwargs)
        queue.get("s:e").status = "completed"

    monkeypatch.setattr(show_actions, "enqueue_episode_download", enqueue)
    starter = Mock(return_value=True)
    monkeypatch.setattr(show_actions, "start_episode_playback", starter)
    assert play.request(host, show, episode)
    assert "Download finished" in host._announce.call_args.args[0]
    starter.assert_not_called()
    item = queue.get("s:e")
    finish(item, episode)
    play.complete(host, item)
    starter.assert_called_once()


def test_visible_explicit_play_row_invokes_guarded_download_not_ordinary_player(setup):
    host, show, episode, queue = setup
    host._winamp_play_pair = Mock()
    assert play.label(show, episode) == "Download and &Play"
    play.row_play(host, show, episode)
    assert queue.get("s:e").public_collection_only
    host._winamp_play_pair.assert_not_called()
    assert "waiting to download" in play.pending_status(host._podcast_controller)
