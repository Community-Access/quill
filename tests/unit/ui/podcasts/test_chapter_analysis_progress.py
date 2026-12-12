"""Analyse Chapters through the playback and selected-episode entry points."""

from collections import deque
from threading import Event, get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts.chapter_scoring import ChapterAnswer
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.stability import task_manager
from quill.ui.podcasts import chapter_analysis, chapter_inference_ui
from quill.ui.podcasts.manager_verbs import ManagerVerbsMixin


@pytest.fixture
def analysis(monkeypatch):
    pending = deque()
    timers = []

    def later(delay, callback):
        timer = Mock(delay=delay, callback=callback)
        timers.append(timer)
        return timer

    class Tasks(task_manager.TaskManager):
        def submit(self, *args, **kwargs):
            self.job = super().submit(*args, **kwargs)
            return self.job

    def drain():
        while pending:
            pending.popleft()()

    monkeypatch.setattr(task_manager, "call_ui_safely", pending.append)
    monkeypatch.setattr(chapter_analysis, "local_audio_path", lambda *_args: None)
    monkeypatch.setattr(chapter_analysis, "_review", Mock())
    monkeypatch.setattr(chapter_analysis, "time", SimpleNamespace(monotonic=lambda: 10.0))
    episode = PodcastEpisode(guid="e", title="Test episode", audio_url="", duration_seconds=3600)
    show = PodcastShow("s", "Test show", "https://example.invalid/feed", episodes=[episode])
    host = SimpleNamespace(
        _task_manager=Tasks(max_workers=1),
        _cast_ui_lifetime=task_manager.UiLifetimeToken(),
        _podcast_controller=SimpleNamespace(state=SimpleNamespace(show_id="s", episode_guid="e")),
        _podcast_library=PodcastLibrary(shows=[show]),
        _wx=SimpleNamespace(
            CallLater=later, CallAfter=lambda fn, *args: pending.append(lambda: fn(*args))
        ),
        _safe_mode=True,
        said=[],
        timers=timers,
        drain=drain,
        started=Event(),
        finish=Event(),
        show=show,
        episode=episode,
    )
    host._announce = lambda text: host.said.append((get_ident(), text))

    def infer(*args, progress, **kwargs):
        assert get_ident() != ui_thread
        progress("Reading a transcript.")
        progress("Listening to the episode. This is the slow part.")
        host.started.set()
        assert host.finish.wait(10)
        return ChapterAnswer()

    ui_thread = get_ident()
    monkeypatch.setattr(chapter_inference_ui, "infer_chapters", infer)
    try:
        yield host
    finally:
        host.finish.set()
        host._task_manager.shutdown()


def test_playing_episode_marshals_and_coalesces_progress(analysis):
    host = analysis
    chapter_analysis.analyse_playing_episode(host)
    assert host.started.wait(5)
    assert len(host.said) == 1
    host.drain()
    assert len(host.said) == 1
    assert len(host.timers) == 1 and host.timers[0].delay == 20_000
    host.timers[0].callback()
    assert host.said[-1] == (get_ident(), "Listening to the episode. This is the slow part.")
    host.finish.set()
    host._task_manager.job.future.result(timeout=5)
    host.drain()
    chapter_analysis._review.assert_called_once()
    assert len(host.said) == 2
    assert all(thread == get_ident() for thread, _message in host.said)
    host.timers[-1].Stop.assert_called_once()


@pytest.mark.parametrize("closed", [False, True])
def test_episode_menu_does_not_deliver_late_progress_or_review(analysis, closed):
    host = analysis
    ManagerVerbsMixin._on_analyze_chapters(
        SimpleNamespace(_transport_host=host), host.show, host.episode
    )
    assert host.started.wait(5)
    host.drain()
    if closed:
        host._cast_ui_lifetime.invalidate()
    host.finish.set()
    host._task_manager.job.future.result(timeout=5)
    host.drain()
    for timer in host.timers:
        timer.callback()
    assert len(host.said) == 1
    assert chapter_analysis._review.call_count == int(not closed)


def test_inference_failure_stops_pending_progress_on_ui_thread(analysis, monkeypatch):
    from quill.ui.podcasts import failure_report

    host = analysis
    failures = []

    def failed(*args, **kwargs):
        raise RuntimeError("synthetic analysis failure")

    monkeypatch.setattr(chapter_inference_ui, "infer_chapters", failed)
    monkeypatch.setattr(
        failure_report, "report_failure", lambda _host, text: failures.append((get_ident(), text))
    )
    chapter_analysis.analyse_playing_episode(host)
    with pytest.raises(RuntimeError, match="synthetic analysis failure"):
        host._task_manager.job.future.result(timeout=5)
    assert not failures
    host.drain()
    assert failures == [(get_ident(), "Could not analyse this episode for chapters.")]
    host.timers[0].Stop.assert_called_once()
    host.timers[0].callback()
    assert len(host.said) == 1
    chapter_analysis._review.assert_not_called()
