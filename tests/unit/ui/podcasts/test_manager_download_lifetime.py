"""Exercise transfer completion before and after a Manager is dismissed."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui import main_frame_podcast_transfers as transfers
from quill.ui.podcasts.manager_dialog import PodcastManagerDialog


def test_download_outlives_the_manager_without_a_second_save(monkeypatch, tmp_path):
    episode = PodcastEpisode(guid="same", title="One", audio_url="https://example.test/one")
    other = PodcastEpisode(guid="same", title="Two", audio_url="https://example.test/two")
    library = PodcastLibrary(
        shows=[PodcastShow("a", "A", episodes=[episode]), PodcastShow("b", "B", episodes=[other])]
    )
    item = SimpleNamespace(show_id="a", episode_guid="same", destination=tmp_path / "one.mp3")
    pending = []
    manager = PodcastManagerDialog.__new__(PodcastManagerDialog)
    manager._wx = SimpleNamespace(
        CallAfter=lambda fn, *args: pending.append(lambda: fn(*args)), ID_CANCEL=0
    )
    manager.dialog = Mock()
    manager.dialog.IsBeingDeleted.return_value = False
    manager._library = library
    manager._current_episodes = [other, episode]
    manager._row_show = lambda row: library.shows[1 - row]
    manager._rewrite_episode_row = Mock()
    manager._on_library_changed = Mock()
    manager._announce = Mock()
    manager.on_download_status_changed(item)
    pending.pop()()
    manager._rewrite_episode_row.assert_called_once_with(1, episode)
    manager._rewrite_episode_row.reset_mock()
    owner = Mock(
        _podcast_library=library,
        _podcast_manager_dialog=manager,
        _cast_closing=False,
        _cast_closed=False,
    )
    monkeypatch.setattr(transfers, "post_cue", Mock())
    monkeypatch.setattr(transfers.playback_cache, "forget", Mock())
    monkeypatch.setattr("quill.ui.podcasts.download_run.step", Mock())
    monkeypatch.setattr("quill.ui.podcasts.manager_dialog.apply_modal_ids", Mock())
    monkeypatch.setattr("quill.ui.dialog_contract.show_modal_dialog", Mock())
    monkeypatch.setattr("quill.ui.podcasts.episode_cursor_ui.flush_cursor", Mock())
    saved = []
    owner._save_podcast_library.side_effect = lambda: saved.append(episode.downloaded_path)
    manager.on_download_status_changed(item)
    transfers.PodcastTransfersMixin._apply_podcast_download_completed(owner, item)
    assert len(pending) == 2
    manager.show()
    manager.dialog.Destroy.assert_called_once()
    owner._podcast_manager_dialog = Mock(_library=library)
    for fn in pending:
        fn()
    assert saved == [str(item.destination)]
    assert (
        owner._podcast_manager_dialog._library.find_show("a").find_episode("same").downloaded_path
        == saved[0]
    )
    assert not other.downloaded_path
    manager._on_library_changed.assert_not_called()
    manager._rewrite_episode_row.assert_not_called()
    owner._podcast_manager_dialog._rewrite_episode_row.assert_not_called()
