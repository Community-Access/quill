"""Drive the Radio timer with fake playback, deferred tasks and no provider."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio import youtube_sponsorblock as sb
from quill.stability.task_manager import CancellationToken, CancelledError
from quill.ui.radio import youtube_sponsorblock_ui as ui


class Timer:
    def __init__(self, frame):
        self.running = False

    def Start(self, interval):
        assert interval == 1000
        self.running = True

    def Stop(self):
        self.running = False

    def IsRunning(self):
        return self.running


class Tasks:
    def __init__(self):
        self.jobs = []
        self.cancelled = []

    def submit(self, name, work, **callbacks):
        assert name == "radio-sponsorblock"
        job = SimpleNamespace(operation_id=str(len(self.jobs)), work=work, **callbacks)
        self.jobs.append(job)
        return job

    def cancel(self, operation):
        self.cancelled.append(operation)
        return False  # model completion racing with cancellation


@pytest.fixture
def radio(monkeypatch):
    import wx

    monkeypatch.setattr(wx, "Timer", Timer)
    monkeypatch.setattr(sb, "load", lambda: sb.SkipSettings(True, ("sponsor",)))
    lookup = Mock(return_value=[sb.Segment(2, 12, "sponsor")])
    monkeypatch.setattr(sb, "fetch_segments", lookup)
    controller = SimpleNamespace(
        is_seekable=lambda: True, position_ms=lambda: 5000, seek_to=Mock(return_value=True)
    )
    tasks = Tasks()
    bindings = {}
    frame = SimpleNamespace(Bind=lambda event, handler, *args: bindings.update({event: handler}))
    app = SimpleNamespace(
        frame=frame,
        _safe_mode=False,
        _radio_controller=controller,
        _announce=Mock(),
        _task_manager=tasks,
        lookup=lookup,
        jobs=tasks.jobs,
        seeks=controller.seek_to,
        playing="first",
    )
    monkeypatch.setattr(ui.SponsorBlockWatcher, "_playing_video", lambda self: app.playing)
    ui.start_if_on(app)
    app.tick = lambda: bindings[wx.EVT_TIMER](None)
    app.watcher = ui.watcher(app)
    return app


@pytest.mark.parametrize("late", ["success", "failure"])
def test_second_video_fetches_immediately_and_ignores_old_reply(radio, late):
    radio.tick()
    first = radio.jobs[0]
    radio.playing = "next"
    radio.tick()
    radio.tick()
    assert len(radio.jobs) == 2
    assert radio._task_manager.cancelled == [first.operation_id]
    next_job = radio.jobs[-1]
    next_job.on_success("1", next_job.work())
    radio.lookup.assert_called_once_with("next", ("sponsor",))
    if late == "success":
        first.on_success("0", [sb.Segment(2, 90, "sponsor")])
    else:
        first.on_failure("0", OSError("unavailable"))
    radio.tick()
    radio.tick()
    radio.seeks.assert_called_once_with(12000)
    radio._announce.assert_called_once_with("Skipped a sponsor segment.")


def test_return_to_first_video_cannot_accept_its_original_reply(radio):
    for radio.playing in ("first", "next", "first"):
        radio.tick()
    radio.jobs[0].on_success("0", [sb.Segment(2, 90, "sponsor")])
    radio.tick()
    radio.seeks.assert_not_called()
    radio.jobs[-1].on_success("2", radio.jobs[-1].work())
    radio.tick()
    radio.seeks.assert_called_once_with(12000)


@pytest.mark.parametrize("action", ["stop", "disable", "empty", "safe", "ended"])
def test_retired_queued_work_never_looks_up_or_applies_a_result(radio, action):
    radio.tick()
    old = radio.jobs[0]
    if action == "stop":
        radio.watcher.stop()
    elif action in ("disable", "empty"):
        radio.watcher.settings = sb.SkipSettings(action == "empty", ())
        radio.watcher.apply()
    elif action == "safe":
        radio._safe_mode = True
    else:
        radio.playing = ""
    radio.tick()  # includes a timer event delivered after Stop
    old.work()
    old.on_success("0", [sb.Segment(2, 90, "sponsor")])
    radio.tick()
    radio.lookup.assert_not_called()
    radio.seeks.assert_not_called()
    assert len(radio.jobs) == 1


def test_category_change_replaces_only_the_outdated_request(radio):
    radio.tick()
    radio.watcher.settings = sb.SkipSettings(True, ("intro",))
    radio.watcher.apply()
    radio.tick()
    radio.watcher.apply()
    radio.tick()
    assert len(radio.jobs) == 2
    radio.jobs[0].on_failure("0", OSError("late"))
    radio.jobs[1].work()
    radio.lookup.assert_called_once_with("first", ("intro",))


def test_cancellation_token_prevents_a_queued_lookup(radio):
    radio.tick()
    token = CancellationToken()
    token.cancel()

    with pytest.raises(CancelledError):
        radio.jobs[0].work(cancellation_token=token)
    radio.lookup.assert_not_called()


def test_change_between_timer_ticks_retires_the_original_video(radio):
    radio.tick()
    radio.playing = "next"
    radio.jobs[0].on_success("0", [sb.Segment(2, 90, "sponsor")])
    radio.playing = "first"
    radio.tick()
    radio.seeks.assert_not_called()
    assert len(radio.jobs) == 2


def test_destroyed_frame_drops_queued_work_and_late_results(radio):
    from quill.ui.surface_lifetime import lifetime_for

    radio.tick()
    lifetime_for(radio.frame).invalidate()
    radio.jobs[0].work()
    radio.jobs[0].on_success("0", [sb.Segment(2, 90, "sponsor")])
    radio.tick()
    radio.lookup.assert_not_called()
    radio.seeks.assert_not_called()
