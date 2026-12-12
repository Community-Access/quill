"""Cast download and Save Episode Audio As through ordinary command callbacks."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.apps.podcasts_routes import CastPlaceRoutesMixin
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import feed_refresh
from quill.ui.podcasts.manager_downloads import ManagerDownloadsMixin
from quill.ui.podcasts.manager_verbs import ManagerVerbsMixin
from tests.podcast_export_jobs import ExportJobs


class _Queue:
    def __init__(self):
        self.items = {}
        self.requests = []

    def enqueue(self, item_id, **kwargs):
        self.requests.append(item_id)
        self.items[item_id] = SimpleNamespace(
            item_id=item_id, status="queued", error_message="", **kwargs
        )

    def get(self, item_id):
        return self.items.get(item_id)

    def pause_item(self, item_id):
        self.items[item_id].status = "paused"

    def resume_item(self, item_id):
        self.items[item_id].status = "queued"


class _Host(CastPlaceRoutesMixin, ManagerDownloadsMixin, ManagerVerbsMixin):
    def __init__(self, root: Path):
        self._download_root = root
        self._download_queue = self._podcast_download_queue = _Queue()
        self.episode = PodcastEpisode(
            guid="g", title="One", audio_url="https://fixture.invalid/one.mp3"
        )
        self.show = PodcastShow(
            "a", "First", "https://fixture.invalid/rss", episodes=[self.episode]
        )
        self._podcast_library = PodcastLibrary(shows=[self.show])
        self._wx = Mock()
        self.frame = Mock(_export_audio_timers=[])
        self.frame.IsBeingDeleted.return_value = False
        self.spoken = []
        self._announce = self.spoken.append
        self._refresh_selected_episode_row = Mock()

    def _verb_selected_episode(self):
        return self.episode

    def _selected_episode(self):
        return self.show, self.episode

    def _podcast_download_root(self):
        return self._download_root


@pytest.mark.parametrize("first", ["manual", "auto", "export"])
def test_one_transfer_in_any_order_and_same_guid_in_another_show(tmp_path, first):
    host = _Host(tmp_path)
    queue = host._download_queue

    def auto():
        return feed_refresh._enqueue_prepared_auto_downloads(host, host.show, [host.episode])

    def export():
        host._on_save_episode_audio_as(host.show, host.episode)

    if first == "auto":
        assert auto() == 1
    elif first == "manual":
        host._on_download()
    else:
        export()
    host._on_download()
    assert auto() == 0
    if first != "export":
        export()
    assert queue.requests == ["a:g"]
    host._on_pause_resume_download(None)
    assert queue.items["a:g"].status == "paused"
    host._on_download()
    host._on_pause_resume_download(None)
    assert queue.items["a:g"].status == "queued"
    host.show = PodcastShow("b", "Second", "https://fixture.invalid/b", episodes=[host.episode])
    host._on_download()
    assert queue.requests == ["a:g", "b:g"]
    queue.items["a:g"].status = "failed"
    timer = host.frame._export_audio_timers[0]
    host.frame.Bind.call_args_list[0].args[1](SimpleNamespace(GetId=timer.GetId))
    assert "could not be downloaded" in host.spoken[-1]


def test_refresh_does_not_delete_old_audio_while_transfer_is_busy(tmp_path):
    from quill.ui.podcasts.refresh_audio_command import finish

    host = _Host(tmp_path)
    host._on_download()
    old = tmp_path / "old.mp3"
    old.write_bytes(b"previous")
    host.episode.downloaded_path = str(old)
    assert not finish(host, host.show, host.episode, "https://fixture.invalid/new.mp3", ask=False)
    assert old.read_bytes() == b"previous"
    assert host.episode.downloaded_path == str(old)
    assert host._download_queue.requests == ["a:g"]


def _save_host(root):
    host = _Host(root)
    host._task_manager = ExportJobs()
    source = root / "source.mp3"
    source.write_bytes(b"A" * (3 * 1024 * 1024 + 1))
    host.episode.downloaded_path = str(source)
    target = root / "export.mp3"
    host._wx.ID_OK = 1
    host._wx.FD_SAVE = 2
    host._wx.FD_OVERWRITE_PROMPT = 4
    host._wx.YES_NO, host._wx.NO_DEFAULT, host._wx.ICON_QUESTION = 8, 16, 32
    host._wx.YES = 1
    dialog = Mock(ShowModal=lambda: 1, GetPath=lambda: str(target))
    from contextlib import nullcontext

    host._wx.FileDialog.return_value = nullcontext(dialog)
    return host, source, target


def test_save_dispatches_copy_and_reports_only_after_completion(tmp_path):
    host, source, target = _save_host(tmp_path)
    host._on_save_episode_audio_as(host.show, host.episode)
    assert not target.exists() and len(host._task_manager.pending) == 1
    host._refresh_selected_episode_row.assert_not_called()
    assert not any("Saved" in phrase for phrase in host.spoken)
    host._task_manager.finish()
    assert target.read_bytes() == source.read_bytes()
    assert "Saved" in host.spoken[-1] and target.name in host.spoken[-1]
    host._refresh_selected_episode_row.assert_called_once()


@pytest.mark.parametrize("result", ["yes", "no", "changed", "cancel", "disk"])
def test_replace_only_after_approval_and_complete_unchanged_copy(tmp_path, monkeypatch, result):
    from quill.stability.task_manager import CancellationToken

    host, source, target = _save_host(tmp_path)
    target.write_bytes(b"previous")
    prompt = Mock(return_value=0 if result == "no" else host._wx.YES)
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", prompt)
    host._on_save_episode_audio_as(host.show, host.episode)
    assert target.read_bytes() == b"previous"
    host._task_manager.finish()
    prompt.assert_called_once()
    assert prompt.call_args.args[2] & host._wx.NO_DEFAULT
    assert target.read_bytes() == b"previous"
    token = CancellationToken()
    checks = 0

    def check():
        nonlocal checks
        checks += 1
        if checks == 3:
            if result == "changed":
                target.write_bytes(b"new user file")
            if result == "cancel":
                token.cancel()
            if result == "disk":
                raise OSError("disk full")
        token.raise_if_cancelled()

    if result != "no":
        host._task_manager.finish(SimpleNamespace(raise_if_cancelled=check))
    host._refresh_selected_episode_row.assert_called_once()
    if result == "yes":
        assert target.read_bytes() == source.read_bytes()
    elif result == "changed":
        assert target.read_bytes() == b"new user file"
        (saved,) = set(tmp_path.iterdir()) - {source, target}
        assert saved.read_bytes() == source.read_bytes() and saved.name in host.spoken[-1]
    else:
        assert target.read_bytes() == b"previous"
        assert not any("Saved" in phrase for phrase in host.spoken)
        assert set(tmp_path.iterdir()) == {source, target}
        if result == "cancel":
            assert "cancel" in host.spoken[-1].lower()
        if result == "disk":
            assert "disk full" in host.spoken[-1]


def test_same_file_cannot_replace_the_managed_source(tmp_path, monkeypatch):
    host, source, target = _save_host(tmp_path)
    host.episode.downloaded_path = str(target)
    source.rename(target)
    before = target.read_bytes()
    prompt = Mock(return_value=host._wx.YES)
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", prompt)
    host._on_save_episode_audio_as(host.show, host.episode)
    host._task_manager.finish()
    prompt.assert_not_called()
    assert target.read_bytes() == before
    assert "Could not save" in host.spoken[-1]


def test_destroyed_owner_cannot_prompt_or_refresh_a_closed_window(tmp_path, monkeypatch):
    host, _, target = _save_host(tmp_path)
    target.write_bytes(b"previous")
    prompt = Mock(return_value=host._wx.YES)
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", prompt)
    host._on_save_episode_audio_as(host.show, host.episode)
    host.frame.IsBeingDeleted.return_value = True
    host._task_manager.finish()
    prompt.assert_not_called()
    host._refresh_selected_episode_row.assert_not_called()
    assert target.read_bytes() == b"previous"


def test_new_destination_appears_mid_copy(tmp_path):
    host, source, target = _save_host(tmp_path)
    host._on_save_episode_audio_as(host.show, host.episode)
    checks = 0

    def concurrent_writer():
        nonlocal checks
        checks += 1
        if checks == 3:
            target.write_bytes(b"another export")

    host._task_manager.finish(SimpleNamespace(raise_if_cancelled=concurrent_writer))
    assert target.read_bytes() == b"another export"
    (saved,) = set(tmp_path.iterdir()) - {source, target}
    assert source.read_bytes() == saved.read_bytes() and saved.name in host.spoken[-1]


def test_wait_for_existing_transfer_then_refresh_exactly_once(tmp_path):
    host, source, target = _save_host(tmp_path)
    host.episode.downloaded_path = str(tmp_path / "removed.mp3")
    host._on_download()
    host._refresh_selected_episode_row.reset_mock()
    host._on_save_episode_audio_as(host.show, host.episode)
    item = host._download_queue.items["a:g"]
    assert host._download_queue.requests == ["a:g"]
    item.status = "completed"
    item.destination = source
    timer = host.frame._export_audio_timers[0]
    host.frame.Bind.call_args_list[0].args[1](SimpleNamespace(GetId=timer.GetId))
    assert not host.frame._export_audio_timers
    assert not target.exists()
    host._refresh_selected_episode_row.assert_not_called()
    host._task_manager.finish()
    host._refresh_selected_episode_row.assert_called_once()
    assert host.episode.downloaded_path == str(source)
    assert target.read_bytes() == source.read_bytes()


def test_manager_cross_show_commands_and_updates_use_the_owning_subscription(tmp_path):
    from quill.ui.podcasts.manager_dialog import PodcastManagerDialog

    host = object.__new__(PodcastManagerDialog)
    first = _Host(tmp_path)
    second = _Host(tmp_path)
    second.show.id = "b"
    host._current_show = None
    host._pair_shows = [first.show, second.show]
    host._current_episodes = [first.episode, second.episode]
    host._episodes = Mock()
    host._episodes.GetFirstSelected.return_value = 1
    host._download_queue = queue = _Queue()
    host._download_root = tmp_path
    host._announce = Mock()
    host._refresh_selected_episode_row = Mock()
    host._rewrite_episode_row = Mock()
    queue.items["a:g"] = SimpleNamespace(status="failed", error_message="No route")
    host._on_download(None)
    assert queue.requests == ["b:g"]
    host._on_pause_resume_download(None)
    assert queue.items["b:g"].status == "paused"
    assert host._episode_status_text(second.episode) == "Paused"
    assert host._episode_status_text(first.episode, first.show).startswith("Download failed")
    assert host._download_item_id(first.episode) == ""
    host._refresh_episode_row_for_item(SimpleNamespace(show_id="b", episode_guid="g"))
    host._rewrite_episode_row.assert_called_once_with(1, second.episode)
    host._on_pause_resume_download(None)
    assert queue.items["b:g"].status == "queued"
    assert queue.items["a:g"].status == "failed"
