"""Side preview timers belong to the tab that queued them."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.document import Document
from quill.ui.main_frame import MainFrame


def _frame():
    frame = MainFrame.__new__(MainFrame)
    frame._wx = Mock()
    frame._wx.CallLater.side_effect = lambda _ms, fn, *args: SimpleNamespace(
        Stop=Mock(), IsRunning=lambda: True, deliver=lambda: fn(*args)
    )
    frame._vault_preview_text = lambda raw, *_: raw
    frame._preview_is_dark = lambda: False
    frame._fire_quillin_event = Mock()
    frame._discard_remote_download = Mock()
    frame.cue_document_closed = Mock()
    frame._refresh_sessions_menu = Mock()
    frame._select_tab = Mock()
    frame.notebook = Mock()
    frame._active_tab_index = 0
    frame._document_tabs = []
    for name in ("first", "second"):
        tab = SimpleNamespace(
            document=Document(path=Path(name + ".md")),
            editor=Mock(),
            preview=Mock(),
            splitter=Mock(),
        )
        tab.editor.GetValue.return_value = "# A heading"
        frame._document_tabs.append(tab)
    return frame


def test_close_stops_queued_preview_and_late_delivery_cannot_touch_controls():
    frame = _frame()
    closed, live = frame._document_tabs
    frame._refresh_side_preview()
    first = frame._side_preview_timer
    frame._close_tab(0)
    frame._refresh_side_preview()
    second = frame._side_preview_timer
    first.deliver()
    first.Stop.assert_called_once_with()
    closed.editor.GetValue.assert_not_called()
    closed.preview.update.assert_not_called()
    second.Stop.assert_not_called()
    second.deliver()
    live.preview.update.assert_called_once()
    live.editor.SetFocus.assert_not_called()
    live.preview.control.SetFocus.assert_not_called()


def test_closing_another_tab_keeps_queued_preview_and_session_clear_cancels_it():
    frame = _frame()
    tab = frame._document_tabs[0]
    frame._refresh_side_preview()
    timer = frame._side_preview_timer
    frame._close_tab(1)
    timer.Stop.assert_not_called()
    timer.deliver()
    tab.preview.update.assert_called_once()
    frame._refresh_side_preview()
    again = frame._side_preview_timer
    frame._clear_document_tabs()
    again.deliver()
    again.Stop.assert_called_once_with()
    tab.preview.update.assert_called_once()


def test_close_also_invalidates_queued_webview_rebuild():
    frame = _frame()
    tab = frame._document_tabs[0]
    tab.preview.update.side_effect = RuntimeError("unavailable")
    frame._refresh_side_preview()
    frame._side_preview_timer.deliver()
    callback, *args = frame._wx.CallAfter.call_args.args
    frame._close_tab(0)
    tab.splitter.reset_mock()
    callback(*args)
    assert not tab.splitter.mock_calls
