"""Download progress in the Podcast Manager finds its row without a full scan.

Row 38 of #4705: every progress tick used to walk ``_current_episodes`` and
resolve each row's show. The row is now found through an index built once per
fill, and only that row is rewritten -- the list is never cleared, reselected
or refocused by a progress update.
"""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.ui.podcasts.manager_dialog import PodcastManagerDialog


def _manager(episodes, pair_shows, current=None):
    manager = object.__new__(PodcastManagerDialog)
    manager._current_show = current
    manager._pair_shows = pair_shows
    manager._current_episodes = episodes
    manager._episodes = Mock()
    manager._rewrite_episode_row = Mock()
    manager._podcast_manager_closed = False
    manager._wx = SimpleNamespace(CallAfter=lambda fn, *args: fn(*args))
    return manager


def _count_row_show(manager):
    calls = []
    original = manager._row_show

    def counting(row):
        calls.append(row)
        return original(row)

    manager._row_show = counting
    return calls


def test_progress_ticks_reuse_one_index_and_touch_only_their_row():
    show = PodcastShow("s", "Show", episodes=[])
    episodes = [
        PodcastEpisode(guid=f"g{i}", title=f"E{i}", audio_url=f"https://example.test/{i}")
        for i in range(400)
    ]
    manager = _manager(episodes, [], current=show)
    calls = _count_row_show(manager)

    item = SimpleNamespace(show_id="s", episode_guid="g350")
    manager.on_download_status_changed(item)
    built = len(calls)
    assert built == 400  # one pass to build the index
    for _ in range(50):
        manager.on_download_status_changed(item)
    # Each later tick checks only its own row.
    assert len(calls) - built == 50
    assert manager._rewrite_episode_row.call_count == 51
    manager._rewrite_episode_row.assert_called_with(350, episodes[350])
    # Progress never clears, reselects or refocuses the list.
    for name in ("DeleteAllItems", "Select", "Focus", "EnsureVisible", "SetFocus"):
        getattr(manager._episodes, name).assert_not_called()


def test_cross_show_same_guid_reaches_the_owning_row_and_refill_rebuilds():
    a = PodcastShow("a", "A", episodes=[])
    b = PodcastShow("b", "B", episodes=[])
    first = PodcastEpisode(guid="same", title="One", audio_url="https://example.test/1")
    second = PodcastEpisode(guid="same", title="Two", audio_url="https://example.test/2")
    manager = _manager([first, second], [a, b])

    manager._refresh_episode_row_for_item(SimpleNamespace(show_id="b", episode_guid="same"))
    manager._rewrite_episode_row.assert_called_once_with(1, second)

    # A refill assigns new lists; the old index must not be trusted.
    manager._current_episodes = [second, first]
    manager._pair_shows = [b, a]
    manager._rewrite_episode_row.reset_mock()
    manager._refresh_episode_row_for_item(SimpleNamespace(show_id="b", episode_guid="same"))
    manager._rewrite_episode_row.assert_called_once_with(0, second)

    # A transfer for an episode not in view rewrites nothing.
    manager._rewrite_episode_row.reset_mock()
    manager._refresh_episode_row_for_item(SimpleNamespace(show_id="c", episode_guid="same"))
    manager._rewrite_episode_row.assert_not_called()


def test_in_place_change_rebuilds_rather_than_rewriting_a_wrong_row():
    show = PodcastShow("s", "Show", episodes=[])
    one = PodcastEpisode(guid="one", title="One", audio_url="https://example.test/1")
    two = PodcastEpisode(guid="two", title="Two", audio_url="https://example.test/2")
    manager = _manager([one, two], [], current=show)
    manager._refresh_episode_row_for_item(SimpleNamespace(show_id="s", episode_guid="two"))
    manager._current_episodes.reverse()
    manager._rewrite_episode_row.reset_mock()
    manager._refresh_episode_row_for_item(SimpleNamespace(show_id="s", episode_guid="two"))
    manager._rewrite_episode_row.assert_called_once_with(0, two)


def test_closed_manager_ignores_late_progress():
    show = PodcastShow("s", "Show", episodes=[])
    episode = PodcastEpisode(guid="g", title="E", audio_url="https://example.test/e")
    manager = _manager([episode], [], current=show)
    manager._podcast_manager_closed = True
    manager.on_download_status_changed(SimpleNamespace(show_id="s", episode_guid="g"))
    manager._rewrite_episode_row.assert_not_called()
