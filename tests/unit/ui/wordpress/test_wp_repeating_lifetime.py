"""The embedded and standalone WordPress timer share the same owner lifecycle."""

from types import SimpleNamespace
from unittest.mock import Mock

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
