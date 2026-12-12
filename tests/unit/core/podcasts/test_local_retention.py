"""Automatic cleanup must leave an imported episode playable after a reload."""

from datetime import UTC, datetime, timedelta

import pytest

from quill.core.podcasts import expiration, retention
from quill.core.podcasts.models import PodcastEpisode, PodcastShow, QueueItem
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library


@pytest.mark.parametrize("route", ["expired", "keep", "played", "age", "capacity"])
@pytest.mark.parametrize("kind", ["local", "no_url", "download"])
def test_retention_only_reclaims_replaceable_audio(tmp_path, route, kind):
    now = datetime(2026, 12, 12, tzinfo=UTC)
    path = tmp_path / "lecture.mp3"
    path.write_bytes(b"only managed copy")
    episode = PodcastEpisode(
        guid="old",
        title="Lecture",
        published="2025-02-02",
        audio_url="" if kind == "no_url" else "https://example.org/lecture.mp3",
        downloaded_path=str(path),
    )
    show = PodcastShow(
        id="s",
        title="Lectures",
        is_local=kind == "local",
        feed_url="" if kind == "local" else "https://example.org/feed",
        episodes=[episode],
    )
    library = PodcastLibrary(shows=[show])
    if route == "expired":
        library.apply_show_override(show, queue_age_limit_days=1)
        library.queue.append(
            QueueItem(
                show_id=show.id,
                episode_guid=episode.guid,
                added_at=(now - timedelta(days=10)).isoformat(),
            )
        )
        assert expiration.expire_stale_queue_items(library, now=now)
        expiration.sweep_recently_expired(library, now=now + timedelta(days=9))
    elif route == "keep":
        newer = tmp_path / "new.mp3"
        newer.write_bytes(b"newer")
        show.episodes.append(
            PodcastEpisode(
                guid="new",
                title="Next",
                published="2026-05-05",
                downloaded_path=str(newer),
                audio_url="https://example.org/new.mp3",
            )
        )
        library.settings.retention = "keep_last_n"
        library.settings.retention_count = 1
        retention.apply_keep_last_n(show, library.settings)
        assert newer.read_bytes() == b"newer"
    elif route == "played":
        library.settings.delete_after_play = True
        retention.on_episode_played(library, show, episode)
    elif route == "age":
        library.settings.download_retention_days = 7
        retention.apply_age_limit(library, now=now)
    else:
        retention.enforce_storage_cap(library, cap_bytes=1)
    save_library(tmp_path, library)
    reloaded = load_library(tmp_path, strict=True).find_show("s").find_episode("old")
    if kind == "download":
        assert not path.exists() and not reloaded.downloaded_path
    else:
        assert path.read_bytes() == b"only managed copy"
        assert reloaded.downloaded_path == str(path)


@pytest.mark.parametrize("open_file", [True, False])
def test_finish_command_never_queues_removal_for_local_show(tmp_path, monkeypatch, open_file):
    from unittest.mock import Mock

    from quill.ui.podcasts import finish_bookkeeping as finish

    path = tmp_path / "personal.mp3"
    path.write_bytes(b"original")
    episode = PodcastEpisode(guid="g", title="Lecture", audio_url="", downloaded_path=str(path))
    show = PodcastShow(id="s", title="My audio", is_local=True, episodes=[episode])
    host = Mock()
    host._podcast_library = PodcastLibrary(shows=[show])
    host._podcast_library.settings.delete_after_play = True
    after = Mock()
    monkeypatch.setattr(finish.wx, "CallAfter", after)
    finish.record_finish(host, show, episode, file_still_open=open_file)
    after.assert_not_called()
    assert episode.played and episode.downloaded_path == str(path)
    assert path.read_bytes() == b"original"
