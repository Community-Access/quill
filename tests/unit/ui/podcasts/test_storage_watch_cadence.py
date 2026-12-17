"""Exercise Cast's permission watcher without touching a live profile."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.stability.task_manager import UiLifetimeToken
from quill.ui.podcasts.storage_delete import DeletionGate


def _owner():
    return SimpleNamespace(
        _cast_ui_lifetime=UiLifetimeToken(),
        _podcast_library=PodcastLibrary(),
        _wx=Mock(),
        frame=SimpleNamespace(IsBeingDeleted=lambda: False),
    )


def test_permission_watcher_backs_off_between_passes_and_stops_after_completion():
    host = _owner()
    checks = Mock(side_effect=lambda: iter([True]))
    gate = DeletionGate(host, (), lambda _gate: None)
    gate.allow((), checks)
    for count in (1, 2):
        assert checks.call_count == count
        delay, callback = host._wx.CallLater.call_args.args
        assert delay >= 50
        if count == 2:
            gate.finished.set()
        callback()
    assert host._wx.CallLater.call_count == 2
    assert checks.call_count == 2


def test_permission_watcher_does_not_spin_without_a_delayed_scheduler():
    host = _owner()
    host._wx.CallLater = None
    gate = DeletionGate(host, (), lambda _gate: None)
    gate.allow((), lambda: iter([True]))
    assert gate.cancelled.is_set()
    assert gate.ready.is_set()
    host._wx.CallAfter.assert_not_called()


def test_watch_resumes_a_partial_scan_then_revokes_and_stops():
    host = _owner()
    checks = Mock(side_effect=lambda: iter([True] * 130 + [False]))
    gate = DeletionGate(host, (), lambda _gate: None)
    gate.allow((), checks)
    delay, resume = host._wx.CallLater.call_args.args
    assert 10 <= delay < 50
    resume()
    checks.assert_called_once()
    assert gate.cancelled.is_set()
    assert host._wx.CallLater.call_count == 1
