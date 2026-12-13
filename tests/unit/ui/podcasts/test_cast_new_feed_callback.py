"""Find This Show's New Feed must still refer to the active subscription."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import check_state, new_feed_finder
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import feed_check_dialog, feed_refresh, new_feed_dialog, preview_command

OLD = "https://example.org/old"
NEW = "https://example.org/new"
OTHER = "https://example.org/other"


@pytest.fixture
def pending(monkeypatch):
    show = PodcastShow("show", "Podcast", OLD)
    library = PodcastLibrary(shows=[show])
    host = SimpleNamespace(
        _podcast_library=library,
        _task_manager=Mock(),
        _feed_check_window=Mock(),
        _save_podcast_library=Mock(),
        _announce=Mock(),
        frame=object(),
    )
    monkeypatch.setattr(preview_command, "podcast_index_credentials", lambda: ("", ""))
    dialog = Mock()
    dialog.return_value.show.return_value = NEW
    monkeypatch.setattr(new_feed_dialog, "NewFeedDialog", dialog)
    refresh = Mock()
    monkeypatch.setattr(feed_refresh, "refresh_feed", refresh)
    feed_check_dialog._find_new_feed(host, show.id)
    task = host._task_manager.submit.call_args
    found = new_feed_finder.FindResult([new_feed_finder.Candidate("Podcast", NEW)], [])

    def finish():
        task.kwargs["on_success"](task.args[0], found)

    return SimpleNamespace(
        host=host,
        library=library,
        show=show,
        dialog=dialog,
        refresh=refresh,
        finish=finish,
        worker=task.args[1],
    )


def _unchanged(pending):
    pending.host._save_podcast_library.assert_not_called()
    pending.refresh.assert_not_called()
    pending.host._feed_check_window.refresh.assert_not_called()
    assert not pending.library.show_check_state


@pytest.mark.parametrize("during_dialog", [False, True])
@pytest.mark.parametrize("change", ["unfollow", "different_feed"])
def test_late_result_cannot_replace_removed_or_retargeted_subscription(
    pending, change, during_dialog
):
    def change_subscription():
        if change == "unfollow":
            pending.library.remove_show("show")
            pending.library.shows.append(PodcastShow("different-id", "Podcast", OLD))
        else:
            pending.show.feed_url = OTHER
        return NEW

    if during_dialog:
        pending.dialog.return_value.show.side_effect = change_subscription
    else:
        change_subscription()
    pending.finish()
    _unchanged(pending)
    assert pending.show.feed_url == (OLD if change == "unfollow" else OTHER)
    if change == "unfollow":
        assert pending.library.find_show("different-id").feed_url == OLD
    assert pending.dialog.call_count == int(during_dialog)
    assert "No feed was replaced" in pending.host._announce.call_args.args[0]


@pytest.mark.parametrize("during_dialog", [False, True])
def test_reloaded_show_keeps_current_folder_name_and_playback(pending, during_dialog):
    episode = PodcastEpisode(
        guid="ep", title="First", audio_url="https://example.org/1", position_ms=123000
    )
    current = replace(pending.show, title="Renamed", folder_id="moved", episodes=[episode])
    active = PodcastLibrary(shows=[current])

    def reload_library():
        pending.host._podcast_library = active
        return NEW

    if during_dialog:
        pending.dialog.return_value.show.side_effect = reload_library
    else:
        reload_library()
    pending.finish()
    assert pending.show.feed_url == OLD
    assert not pending.library.show_check_state
    assert current.feed_url == NEW
    assert current.title == "Renamed" and current.folder_id == "moved"
    assert current.episodes[0].position_ms == 123000
    assert check_state.take_rebase(active, current)
    pending.host._save_podcast_library.assert_called_once_with()
    pending.refresh.assert_called_once_with(pending.host, current.id)
    pending.host._feed_check_window.refresh.assert_called_once_with()
    assert "Renamed" in pending.host._announce.call_args.args[0]


def test_cancel_preserves_original(pending):
    pending.dialog.return_value.show.return_value = ""
    pending.finish()
    _unchanged(pending)
    assert pending.show.feed_url == OLD


def test_worker_uses_only_the_requested_search_fields(pending, monkeypatch):
    search = Mock()
    monkeypatch.setattr(new_feed_finder, "find_new_feed", search)
    pending.show.title, pending.show.feed_url = "Changed", OTHER
    pending.worker()
    query = search.call_args.args[0]
    assert (query.title, query.feed_url) == ("Podcast", OLD)
