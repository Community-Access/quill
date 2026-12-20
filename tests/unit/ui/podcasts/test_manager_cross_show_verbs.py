"""Cross-show rows in the Podcast Manager act on their own show (#4703 Row 27).

A pinned view, Inbox folder or playlist has no current show; Play used to
read ``_current_show`` and silently did nothing there. Download announced
"Downloading" even when nothing was queued because the transfer already ran.
"""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.ui.podcasts.manager_dialog import PodcastManagerDialog


def _cross_show_manager():
    a = PodcastShow("a", "A", episodes=[])
    b = PodcastShow("b", "B", episodes=[])
    one = PodcastEpisode(guid="same", title="One", audio_url="https://example.test/1")
    two = PodcastEpisode(guid="same", title="Two", audio_url="https://example.test/2")
    two.position_ms = 4200
    manager = object.__new__(PodcastManagerDialog)
    manager._current_show = None
    manager._pair_shows = [a, b]
    manager._current_episodes = [one, two]
    manager._episodes = Mock()
    manager._episodes.GetFirstSelected.return_value = 1
    manager._announce = Mock()
    manager._refresh_selected_episode_row = Mock()
    return manager, a, b, one, two


def test_play_button_in_a_cross_show_view_plays_the_row_from_its_own_show():
    manager, _a, b, _one, two = _cross_show_manager()
    manager._controller = SimpleNamespace(state=SimpleNamespace(title=""))
    manager._update_now_playing = Mock()
    manager._play_episode = Mock()

    manager._on_play_pause(None)

    manager._play_episode.assert_called_once_with(b, two, resume_ms=4200)


def test_play_with_nothing_selected_does_nothing():
    manager, *_rest = _cross_show_manager()
    manager._episodes.GetFirstSelected.return_value = -1
    manager._play_episode = Mock()
    manager._play_selected()
    manager._play_episode.assert_not_called()


def test_download_of_an_active_transfer_says_nothing_was_queued(tmp_path, monkeypatch):
    manager, _a, _b, _one, two = _cross_show_manager()
    items = {"b:same": SimpleNamespace(status="downloading")}
    manager._download_queue = SimpleNamespace(get=items.get)
    manager._download_root = tmp_path
    enqueue = Mock()
    monkeypatch.setattr("quill.ui.podcasts.show_actions.enqueue_episode_download", enqueue)

    manager._on_download(None)

    enqueue.assert_not_called()
    manager._announce.assert_called_once_with("Two is already in the download queue")


def test_download_queues_the_selected_rows_own_show(tmp_path, monkeypatch):
    manager, _a, b, _one, two = _cross_show_manager()
    manager._download_queue = SimpleNamespace(get=lambda _item_id: None)
    manager._download_root = tmp_path
    enqueue = Mock()
    monkeypatch.setattr("quill.ui.podcasts.show_actions.enqueue_episode_download", enqueue)

    manager._on_download(None)

    enqueue.assert_called_once()
    assert enqueue.call_args.args[2] is b
    assert enqueue.call_args.args[3] is two
    assert enqueue.call_args.kwargs["item_id"] == "b:same"
    manager._announce.assert_called_once_with("Downloading Two")
