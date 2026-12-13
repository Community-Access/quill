"""Exercise Radio's real transport dispatch with a delayed, offline chapter reader."""

from queue import Queue
from threading import Event, get_ident
from types import SimpleNamespace

import pytest

from quill.core import paths
from quill.core.podcasts.chapters import PodcastChapter
from quill.core.radio import chapter_lookup
from quill.core.radio import transport_commands as keys
from quill.stability import task_manager
from quill.ui.radio import local_media_playback, transport_keys


@pytest.fixture
def radio(tmp_path, monkeypatch):
    ui_thread = get_ident()
    callbacks = Queue()
    monkeypatch.setattr(task_manager, "call_ui_safely", callbacks.put)
    manager = task_manager.TaskManager(max_workers=2)
    station = SimpleNamespace(
        stream_url="https://example.invalid/audio",
        homepage="https://example.invalid/feed",
        is_recording=True,
    )
    path = tmp_path / "a book.mp3"
    path.touch()
    r = SimpleNamespace(
        position=10_000,
        seeks=[],
        said=[],
        reads=[],
        lookups=[],
        entered=Event(),
        resume=Event(),
        published=[],
        path=path,
        callbacks=callbacks,
        found=[PodcastChapter(0, "Intro"), PodcastChapter(90_000, "News")],
    )
    r.player = SimpleNamespace(
        state=SimpleNamespace(station=station),
        play_token=1,
        current_playback_url=lambda: r.path.as_uri(),
        is_seekable=lambda: True,
        chapters=lambda: r.published,
        position_ms=lambda: r.position,
        seek_to=lambda pos: r.seeks.append((pos, get_ident())) or True,
    )
    r.host = SimpleNamespace(_controller=r.player, _task_manager=manager, _announce=r.said.append)
    r.press = lambda cmd=keys.NEXT_CHAPTER: transport_keys.perform(r.host, cmd)
    r.deliver = lambda: callbacks.get(timeout=3)()

    def identify(*args):
        r.lookups.append((get_ident(), args))
        r.entered.set()
        if get_ident() != ui_thread:
            assert r.resume.wait(timeout=5)
        return "show", "episode"

    def read(path, **kwargs):
        r.reads.append((get_ident(), path, kwargs))
        return r.found, "from file"

    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(chapter_lookup, "identify_episode", identify)
    monkeypatch.setattr(chapter_lookup, "chapters_for_media", read)
    try:
        yield r
    finally:
        r.resume.set()
        manager.shutdown()


def test_repeat_keys_share_one_off_thread_lookup_and_use_current_position(radio):
    r = radio
    assert r.press()
    assert r.entered.wait(timeout=2)
    assert r.lookups[0][0] != get_ident()
    for _ in range(20):
        assert r.press()
    r.position = 95_000
    assert r.press(keys.PREVIOUS_CHAPTER)
    assert not r.seeks and not r.said
    r.resume.set()
    r.deliver()
    assert len(r.lookups) == 1
    assert r.reads == [
        (
            r.lookups[0][0],
            r.path,
            {
                "show_id": "show",
                "episode_guid": "episode",
                "media_url": r.player.state.station.stream_url,
            },
        )
    ]
    assert r.seeks == [(90_000, get_ident())]
    assert r.said == ["News, chapter 2 of 2."]
    r.position = 91_000
    assert r.press(keys.PREVIOUS_CHAPTER)
    assert r.seeks[-1] == (0, get_ident())
    assert len(r.lookups) == len(r.reads) == 1


@pytest.mark.parametrize("change", ["switch", "replay", "disposed", "published"])
def test_delayed_reply_does_not_touch_stale_player_or_window(radio, change):
    r = radio
    r.host._win = SimpleNamespace(IsBeingDeleted=lambda: False)
    assert r.press()
    assert r.entered.wait(timeout=2)
    assert not r.seeks
    if change == "switch":
        r.player.state.station.stream_url += "/different"
    elif change == "replay":
        r.player.play_token += 1
    elif change == "disposed":
        r.host._win.IsBeingDeleted = lambda: True
    else:
        r.published = r.found
    r.resume.set()
    r.deliver()
    assert not r.seeks and not r.said
    if change in ("switch", "replay"):
        assert r.press()
        r.deliver()
        assert r.seeks == [(90_000, get_ident())]
        assert len(r.reads) == 2


def test_playlist_fallback_once_per_gesture_even_when_empty(radio, monkeypatch):
    r = radio
    r.found = []
    steps = []
    monkeypatch.setattr(local_media_playback, "step", lambda host, step: steps.append(step) or True)
    assert r.press()
    assert r.press()
    assert not steps
    r.resume.set()
    r.deliver()
    assert steps == [1]
    assert r.press(keys.PREVIOUS_CHAPTER)
    assert steps == [1, -1]
    assert len(r.reads) == 1


def test_local_file_without_a_feed_or_manager_dispatched_once(radio):
    r = radio
    del r.host._task_manager
    r.player.state.station.homepage = ""
    assert r.press()
    r.deliver()
    assert not r.lookups
    assert r.reads[0][0] != get_ident()
    assert r.reads[0][1] == r.path
    assert r.seeks == [(90_000, get_ident())]


def test_failure_retries_without_skipping_playlist(radio, monkeypatch):
    r = radio
    r.resume.set()
    original = chapter_lookup.chapters_for_media

    def fail(*args, **kwargs):
        raise OSError("private path")

    monkeypatch.setattr(chapter_lookup, "chapters_for_media", fail)
    assert r.press()
    r.deliver()
    assert not r.seeks and r.said == ["Chapters could not be read. Try again."]
    monkeypatch.setattr(chapter_lookup, "chapters_for_media", original)
    assert r.press()
    r.deliver()
    assert r.seeks == [(90_000, get_ident())]


def test_chapter_list_shares_lookup_and_cannot_jump_into_a_new_track(radio, monkeypatch):
    from quill.ui.media import chapter_preview
    from quill.ui.radio import chapter_list_dialog

    r = radio
    dialogs = []
    probes = []

    def preview(path):
        probes.append((path, get_ident()))
        return SimpleNamespace(is_available=True)

    def dialog(parent, **kwargs):
        return SimpleNamespace(show=lambda: dialogs.append(kwargs))

    monkeypatch.setattr(chapter_preview, "ChapterPreviewPlayer", preview)
    monkeypatch.setattr(chapter_list_dialog, "ChapterListDialog", dialog)
    assert r.press()
    assert r.press(keys.CHAPTER_LIST)
    r.resume.set()
    r.deliver()
    assert r.press(keys.CHAPTER_LIST)
    r.deliver()
    assert len(r.reads) == len(dialogs) == len(probes) == 1
    assert probes[0][0] == r.path and probes[0][1] != get_ident()
    assert not r.seeks and dialogs[0]["current_index"] == 0
    jump = dialogs[0]["go_to_chapter"]
    assert jump(1)
    r.player.play_token += 1
    assert not jump(0)
    assert r.seeks == [(90_000, get_ident())]


def test_superseded_reply_cannot_replace_newer_cache(radio):
    r = radio
    assert r.press()
    assert r.entered.wait(timeout=2)
    r.player.play_token += 1
    r.player.state.station.homepage = ""
    assert r.press(keys.PREVIOUS_CHAPTER)
    r.deliver()
    assert r.seeks == [(0, get_ident())]
    r.resume.set()
    r.deliver()
    assert r.seeks == [(0, get_ident())]
    assert r.press()
    assert r.seeks[-1] == (90_000, get_ident())
    assert len(r.reads) == 2
