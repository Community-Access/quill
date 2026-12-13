"""Earshot R3 on the episode menu: the file is fetched again, the listening kept."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import refresh_audio_command


def _host(tmp_path: Path, show: PodcastShow, episode: PodcastEpisode) -> SimpleNamespace:
    show.episodes = [episode]
    said: list[str] = []
    return SimpleNamespace(
        _announce=said.append,
        said=said,
        _save_podcast_library=lambda: None,
        _podcast_download_queue=SimpleNamespace(get=lambda key: None),
        _podcast_download_root=lambda: tmp_path,
        _podcast_library=PodcastLibrary(shows=[show]),
    )


def test_a_moved_episode_is_fetched_again_and_keeps_its_place(tmp_path: Path, monkeypatch) -> None:
    queued: list[str] = []
    monkeypatch.setattr(
        "quill.ui.podcasts.show_actions.enqueue_episode_download",
        lambda _q, _root, _show, episode, **_k: queued.append(episode.audio_url),
    )
    old_file = tmp_path / "old.mp3"
    old_file.write_bytes(b"x")
    show = PodcastShow(id="s", title="Show", feed_url="https://feed.example/rss")
    episode = PodcastEpisode(
        guid="g", title="Ep", audio_url="https://old.example/a.mp3", position_ms=90_000
    )
    episode.downloaded_path = str(old_file)
    host = _host(tmp_path, show, episode)
    assert refresh_audio_command.finish(host, show, episode, "https://new.example/a.mp3", ask=False)
    assert queued == ["https://new.example/a.mp3"]
    assert episode.position_ms == 90_000 and episode.downloaded_path == ""
    assert not old_file.exists()
    assert host.said[-1] == "Downloading Ep from its new address."


def test_an_episode_the_feed_dropped_is_left_alone(tmp_path: Path) -> None:
    show = PodcastShow(id="s", title="Show", feed_url="https://feed.example/rss")
    episode = PodcastEpisode(guid="g", title="Ep", audio_url="https://old.example/a.mp3")
    host = _host(tmp_path, show, episode)
    assert not refresh_audio_command.finish(host, show, episode, "", ask=False)
    assert "no longer lists Ep" in host.said[-1]


def test_the_redownload_is_visible_under_the_shared_transfer_id(
    tmp_path: Path, monkeypatch
) -> None:
    """Refresh uses the same ID as Download All, Save As and auto-download (#3809)."""
    ids: list[object] = []
    monkeypatch.setattr(
        "quill.ui.podcasts.show_actions.enqueue_episode_download",
        lambda _q, _root, _show, _episode, **k: ids.append(k.get("item_id")),
    )
    show = PodcastShow(id="s", title="Show", feed_url="https://feed.example/rss")
    episode = PodcastEpisode(guid="g", title="Ep", audio_url="https://old.example/a.mp3")
    host = _host(tmp_path, show, episode)
    assert refresh_audio_command.finish(host, show, episode, "https://new.example/a.mp3", ask=False)
    assert ids == ["s:g"]


def _pending_refresh(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from quill.core.podcasts import feed_auth, feed_reader

    old = tmp_path / "old.mp3"
    old.write_bytes(b"original")
    episode = PodcastEpisode(
        "g", "Episode", "https://fixture.invalid/old", downloaded_path=str(old)
    )
    show = PodcastShow("s", "Show", "https://fixture.invalid/feed", episodes=[episode])
    host = _host(tmp_path, show, episode)
    host.frame = object()
    host._selected_episode = lambda: (show, episode)
    host._safe_mode = False
    host._task_manager = Mock()
    host._save_podcast_library = Mock()
    monkeypatch.setattr(feed_auth, "auth_for_url", lambda *_: ("", ""))
    host.fetch = Mock(
        return_value=SimpleNamespace(
            episodes=[SimpleNamespace(guid="g", audio_url="https://fixture.invalid/fresh")]
        )
    )
    monkeypatch.setattr(feed_reader, "fetch_and_parse_feed", host.fetch)
    host.enqueue = Mock()
    monkeypatch.setattr("quill.ui.podcasts.show_actions.enqueue_episode_download", host.enqueue)
    refresh_audio_command.refresh_episode_audio(host)
    job = host._task_manager.submit.call_args
    return host, show, episode, old, job.args[1], job.kwargs["on_success"]


@pytest.mark.parametrize("when", ["fetch", "prompt"])
@pytest.mark.parametrize(
    "change", ["unfollow", "removed", "replaced", "feed", "audio", "copy", "hash"]
)
def test_refresh_rechecks_live_target_before_removing_or_downloading(
    tmp_path, monkeypatch, when, change
):
    from copy import copy
    from unittest.mock import Mock

    import wx

    host, show, episode, old, fetch, done = _pending_refresh(tmp_path, monkeypatch)
    new = tmp_path / "new.mp3"
    new.write_bytes(b"newer copy")
    original_feed = show.feed_url

    def change_library():
        if change == "unfollow":
            host._podcast_library.shows.clear()
        elif change == "removed":
            show.episodes.clear()
        elif change == "replaced":
            show.episodes[:] = [copy(episode)]
        elif change == "feed":
            show.feed_url = "https://new-site.invalid/rss"
        elif change == "audio":
            episode.audio_url = "https://new-site.invalid/new"
        elif change == "copy":
            episode.downloaded_path = str(new)
        elif change == "hash":
            episode.content_hash = "updated"

    def confirm(*_args, **_kwargs):
        if when == "prompt":
            change_library()
        return wx.YES

    prompt = Mock(side_effect=confirm)
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", prompt)
    if when == "fetch":
        change_library()
    done("fetch", fetch())
    assert host.fetch.call_args.args == (original_feed,)
    assert prompt.call_count == int(when == "prompt")
    assert old.read_bytes() == b"original" and new.read_bytes() == b"newer copy"
    assert episode.downloaded_path == str(new if change == "copy" else old)
    assert episode.audio_url != "https://fixture.invalid/fresh"
    host._save_podcast_library.assert_not_called()
    host.enqueue.assert_not_called()
    assert "changed" in host.said[-1]


def test_refresh_accepts_unrelated_progress_and_targets_the_original_episode(tmp_path, monkeypatch):
    import wx

    host, show, episode, old, fetch, done = _pending_refresh(tmp_path, monkeypatch)
    other = PodcastEpisode("other", "Other", "https://fixture.invalid/other")
    show.episodes.insert(0, other)
    host._selected_episode = lambda: (show, other)
    episode.position_ms = 37000
    episode.played = True
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", lambda *_a, **_k: wx.YES)
    done("fetch", fetch())
    host._save_podcast_library.assert_called_once()
    assert host.enqueue.call_args.args[3] is episode
    assert episode.position_ms == 37000 and episode.played
    assert episode.audio_url == "https://fixture.invalid/fresh" and not old.exists()
    assert other.audio_url == "https://fixture.invalid/other"


@pytest.mark.parametrize("stop", ["close", "safe", "generation"])
def test_refresh_does_not_act_after_shutdown_or_safe_mode(tmp_path, monkeypatch, stop):
    from unittest.mock import Mock

    host, _, _, old, fetch, done = _pending_refresh(tmp_path, monkeypatch)
    prompt = Mock()
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", prompt)
    if stop == "close":
        host._cast_closing = True
    elif stop == "safe":
        host._safe_mode = True
    else:
        host._podcast_feed_generation = 1
    done("fetch", fetch())
    if stop == "safe":
        assert host.fetch.call_args.kwargs["safe_mode"] is True
    prompt.assert_not_called()
    assert old.read_bytes() == b"original"
    host._save_podcast_library.assert_not_called()
    host.enqueue.assert_not_called()
