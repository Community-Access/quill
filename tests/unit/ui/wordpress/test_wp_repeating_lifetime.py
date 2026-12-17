"""The embedded and standalone WordPress timer share the same owner lifecycle."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import wx

from quill.ui.main_frame_wordpress import QuillWordPressHost


@pytest.mark.parametrize("owner_closes", [False, True])
@pytest.mark.parametrize("standalone", [False, True])
def test_stop_is_scoped_and_leaves_no_late_work(monkeypatch, owner_closes, standalone):
    from quill.apps.quillpress import QuillPressHost

    other = Mock()
    listeners = [(wx.EVT_WINDOW_DESTROY, other, None)]

    def bind(kind, handler, source=None):
        listeners.append((kind, handler, source))

    def unbind(kind, handler, source=None):
        listeners.remove((kind, handler, source))
        return True

    owner = SimpleNamespace(Bind=bind, Unbind=unbind)
    monkeypatch.setattr(wx, "Timer", lambda _: Mock())
    shell = SimpleNamespace(frame=owner)
    host = QuillPressHost(shell) if standalone else QuillWordPressHost(shell)
    for _ in range(3):
        callback = Mock()
        stop = host.start_repeating(5, callback)
        _, tick, timer = next(row for row in listeners if row[0] == wx.EVT_TIMER)
        _, destroy, _ = next(
            row for row in listeners if row[0] == wx.EVT_WINDOW_DESTROY and row[1] is not other
        )
        event = Mock()
        event.GetEventObject.return_value = object()
        destroy(event)
        timer.Stop.assert_not_called()
        tick(None)
        if owner_closes:
            event.GetEventObject.return_value = owner
            destroy(event)
            assert event.Skip.call_count == 2
        stop()
        stop()
        tick(None)
        callback.assert_called_once_with()
        timer.Stop.assert_called_once_with()
        assert listeners == [(wx.EVT_WINDOW_DESTROY, other, None)]


@pytest.mark.parametrize("standalone", [False, True])
def test_native_timer_is_scoped_to_the_page_and_stops_on_disposal(wx_session_app, standalone):
    from quill.apps.quillpress import QuillPressHost

    frame = wx.Frame(None, title="Media library test")
    owner = wx.Panel(frame)
    shell = SimpleNamespace(frame=owner)
    host = QuillPressHost(shell) if standalone else QuillWordPressHost(shell)
    other = Mock()
    owner.Bind(wx.EVT_WINDOW_DESTROY, other)
    try:
        for _ in range(3):
            callback = Mock()
            with patch.object(owner, "Bind", wraps=owner.Bind) as registered:
                stop = host.start_repeating(60, callback)
            timer = next(
                call.args[2] for call in registered.call_args_list if call.args[0] == wx.EVT_TIMER
            )
            try:
                assert timer.IsRunning()
                timer.Notify()  # let wx create and route its native event
                callback.assert_called_once_with()
                stop()
                stop()
                assert not timer.IsRunning()
                timer.Notify()
                callback.assert_called_once_with()
            finally:
                stop()

        with patch.object(owner, "Bind", wraps=owner.Bind) as registered:
            stop = host.start_repeating(60, Mock())
        timer = next(
            call.args[2] for call in registered.call_args_list if call.args[0] == wx.EVT_TIMER
        )
        owner.Destroy()
        other.assert_called_once()
        assert not timer.IsRunning()
        stop()
    finally:
        frame.Destroy()
