"""Offline player button checks with real library and download files."""

import json
from queue import Queue
from threading import Event, get_ident
from types import SimpleNamespace

import pytest

from quill.apps.radio import RadioAppFrame
from quill.core import paths
from quill.core.podcasts import subscriptions
from quill.core.radio import download_prefs, downloadable
from quill.core.radio.models import RadioStation
from quill.stability import task_manager
from quill.ui.radio import download_command


@pytest.fixture
def player(tmp_path, monkeypatch):
    ui = get_ident()
    callbacks = Queue()
    manager = task_manager.TaskManager(max_workers=1)
    monkeypatch.setattr(task_manager, "call_ui_safely", callbacks.put)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    root = tmp_path / "downloads"
    prefs = download_prefs.DownloadPrefs(root=str(root))
    monkeypatch.setattr(download_prefs, "load", lambda _dir: prefs)
    episode = RadioStation(
        "Episode",
        "https://audio.example/episode.mp3",
        source="Subscribed Podcasts",
        homepage="https://audio.example/feed",
        is_recording=True,
    )
    library = subscriptions.library_path(tmp_path)

    def save(title):
        library.write_text(
            json.dumps({"shows": [{"id": "one", "feed_url": episode.homepage, "title": title}]}),
            encoding="utf-8",
        )

    save("Morning Show")
    path = (
        root
        / download_prefs.FOLDER_PODCASTS
        / "Morning Show"
        / downloadable.suggested_filename(episode)
    )
    path.parent.mkdir(parents=True)
    path.write_bytes(b"offline")
    r = SimpleNamespace(
        reads=[],
        entered=Event(),
        resume=Event(),
        queued=[],
        spoken=[],
        toggled=[],
        path=path,
        save=save,
        episode=episode,
        library=library,
        callbacks=callbacks,
    )
    read = subscriptions.load_library

    def delayed(*args, **kwargs):
        r.reads.append(get_ident())
        r.entered.set()
        if get_ident() != ui:
            assert r.resume.wait(timeout=5)
        return read(*args, **kwargs)

    monkeypatch.setattr(subscriptions, "load_library", delayed)
    monkeypatch.setattr(
        download_command,
        "download_station",
        lambda _host, station, group: r.queued.append((station, group)),
    )

    button = SimpleNamespace(label="Rec&ord", name="Record")
    button.GetLabel = lambda: button.label
    button.SetLabel = lambda value: setattr(button, "label", value)
    button.SetName = lambda value: setattr(button, "name", value)
    r.button = button
    r.controller = SimpleNamespace(state=SimpleNamespace(station=episode), play_token=1)
    r.recorder = SimpleNamespace(is_recording=False)
    app = SimpleNamespace(
        _radio_controller=r.controller,
        _radio_recorder=r.recorder,
        _task_manager=manager,
        _record_btn=button,
        _announce=r.spoken.append,
        radio_record_toggle=lambda: r.toggled.append(True),
    )
    r.app = app
    r.refresh = lambda: RadioAppFrame._refresh_record_button(app)
    r.click = lambda: RadioAppFrame._on_capture_button(app)
    r.deliver = lambda: callbacks.get(timeout=3)()
    try:
        yield r
    finally:
        r.resume.set()
        manager.shutdown()


def test_button_coalesces_slow_reads_reuses_titles_and_removes_only_the_saved_file(player):
    r = player
    r.refresh()
    assert r.entered.wait(timeout=2)
    assert r.reads[0] != get_ident()
    for _ in range(12):
        r.refresh()
    r.click()
    assert r.path.exists() and not r.queued and not r.toggled
    r.resume.set()
    r.deliver()
    assert r.button.name == "Remove Download"
    r.controller.play_token += 1
    r.refresh()
    r.deliver()
    r.click()
    r.deliver()
    assert r.button.name == "Download this episode"
    assert not r.path.exists()
    assert len(r.reads) == 1
    r.click()
    r.deliver()
    assert r.queued == [(r.episode, "Morning Show")]


def test_stale_episode_cannot_replace_stop_recording_or_record(player):
    r = player
    r.refresh()
    assert r.entered.wait(timeout=2)
    assert r.reads[0] != get_ident()
    r.recorder.is_recording = True
    r.refresh()
    assert r.button.name == "Stop Recording"
    r.click()
    assert r.toggled == [True]
    r.controller.state.station = RadioStation("Live", "https://live.example")
    r.recorder.is_recording = False
    r.refresh()
    r.resume.set()
    r.deliver()
    assert r.button.name == "Record"
    assert r.path.exists() and len(r.reads) == 1


def test_library_update_invalidates_filing_hint_and_other_sources_skip_it(player):
    r = player
    r.resume.set()
    r.refresh()
    assert r.entered.wait(timeout=2) and r.reads[0] != get_ident()
    r.deliver()
    r.save("Evening Programme")
    r.refresh()
    r.deliver()
    assert r.button.name == "Download this episode"
    r.click()
    r.deliver()
    assert r.queued == [(r.episode, "Evening Programme")]
    assert r.path.exists() and len(r.reads) == 2
    r.controller.state.station = RadioStation(
        "Book",
        "https://book.example/chapter",
        homepage="https://book.example",
        source="LibriVox",
        is_recording=True,
    )
    r.refresh()
    r.deliver()
    assert len(r.reads) == 2


def test_unavailable_recorder_and_replaced_button_can_retry(player):
    r = player
    r.app._radio_recorder = None
    r.refresh()
    assert r.entered.wait(timeout=2)
    r.app._record_btn = None
    r.resume.set()
    r.deliver()
    assert r.button.name == "Download this episode"
    r.app._record_btn = r.button
    r.refresh()
    r.deliver()
    assert r.button.name == "Remove Download"
    assert len(r.reads) == 1


def test_temporary_library_failure_does_not_cache_a_missing_title(player, monkeypatch):
    r = player
    r.resume.set()
    with monkeypatch.context() as patch:

        def unavailable(*_args, **_kwargs):
            raise PermissionError

        patch.setattr(subscriptions, "load_library", unavailable)
        r.refresh()
        r.deliver()
        assert r.button.name == "Download this episode"
    r.refresh()
    r.deliver()
    assert r.button.name == "Remove Download"
    assert len(r.reads) == 1
