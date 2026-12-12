"""Refresh from Radio after Cast edits the subscribed show during the fetch or save."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from quill.core.podcasts import feed_reader
from quill.core.podcasts import subscriptions as subs
from quill.core.podcasts.models import PodcastEpisode, PodcastFolder, PodcastShow
from quill.core.radio.browse_libraries import _browse_my_podcast_show

FEED = "https://example.org/one"


def episode(guid):
    return PodcastEpisode(guid=guid, title=guid, audio_url=f"https://example.org/{guid}.mp3")


@pytest.mark.parametrize("change", ["edit", "unfollow", "repeated", "changed_feed"])
def test_refresh_respects_another_writer(tmp_path, monkeypatch, change):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    old = PodcastShow(id="show", title="Show", feed_url=FEED, episodes=[episode("one")])
    subs.save_library(tmp_path, subs.PodcastLibrary(shows=[old]))
    save = subs.save_library
    attempts = []

    def racing_save(folder, library):
        attempts.append(folder)
        if len(attempts) == 1 or change == "repeated":
            cast = subs.load_library(tmp_path, strict=True)
            show = cast.find_show("show")
            if change == "unfollow":
                cast.shows.remove(show)
            elif change == "changed_feed":
                show.feed_url = "https://example.org/replacement"
            else:
                show.episodes[0].position_ms = 123000 + len(attempts)
                show.folder_id = "folder"
            if len(attempts) == 1:
                cast.folders.append(PodcastFolder("folder", "Kept"))
                cast.shows.append(
                    PodcastShow(id="second", title="Another", feed_url="https://example.org/two")
                )
            cast.settings.check_interval_minutes = 0
            save(tmp_path, cast)
        save(folder, library)

    monkeypatch.setattr(subs, "save_library", racing_save)
    calls = []

    def fetch(*args, **kwargs):
        calls.append(args)
        return SimpleNamespace(episodes=[episode("two"), episode("one")])

    monkeypatch.setattr(feed_reader, "fetch_and_parse_feed", fetch)
    with ThreadPoolExecutor(max_workers=1) as pool:
        task = pool.submit(_browse_my_podcast_show, [FEED], safe_mode=False)
        if change == "repeated":
            with pytest.raises(subs.PodcastLibraryReadError, match="Another window"):
                task.result(timeout=5)
        else:
            task.result(timeout=5)
    assert len(calls) == 1
    disk = subs.load_library(tmp_path, strict=True)
    assert disk.find_show("second") and disk.settings.check_interval_minutes == 0
    show = disk.find_show("show")
    if change == "unfollow":
        assert show is None
        assert len(attempts) == 1
    elif change == "changed_feed":
        assert len(attempts) == 1
        assert show.feed_url == "https://example.org/replacement"
        assert show.find_episode("two") is None
    else:
        assert len(attempts) == 2
        assert show.folder_id == "folder" and disk.folders[0].name == "Kept"
        assert show.find_episode("one").position_ms == (123002 if change == "repeated" else 123001)
        assert bool(show.find_episode("two")) == (change == "edit")


def test_browse_never_claims_a_refresh_on_an_unreadable_library(tmp_path, monkeypatch):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    path = subs.library_path(tmp_path)
    path.write_bytes(b"{")
    monkeypatch.setattr(
        feed_reader,
        "fetch_and_parse_feed",
        lambda *a, **k: SimpleNamespace(episodes=[episode("two")]),
    )
    with pytest.raises(subs.PodcastLibraryReadError):
        _browse_my_podcast_show([FEED], safe_mode=False)
    assert path.read_bytes() == b"{"
