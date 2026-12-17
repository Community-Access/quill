"""DPI and client-width checks at new tab and Entries menu entry points."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.document import Document
from quill.ui.main_frame import MainFrame


def _splitter(scale, width):
    splitter = Mock()
    splitter.GetDPIScaleFactor.return_value = scale
    splitter.GetClientSize.return_value = SimpleNamespace(x=width)
    splitter.GetSashSize.return_value = 4
    return splitter


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_new_tab_minimum_tracks_client_width_and_monitor_scale(monkeypatch, scale):
    owner = MainFrame.__new__(MainFrame)
    wx = owner._wx = MagicMock()
    owner.notebook, owner.settings = Mock(), SimpleNamespace()
    owner._document_tabs = []
    for name in (
        "_apply_silent_accessible",
        "_bind_editor_events",
        "_prepare_tab_sources",
        "_restore_document_memory",
        "_load_inline_notes_for",
        "_refresh_sessions_menu",
    ):
        setattr(owner, name, Mock())
    monkeypatch.setattr("quill.ui.richedit_rtf_surface.create_richedit_rtf", Mock())
    splitter = _splitter(scale, 1600)
    wx.SplitterWindow.return_value = splitter
    owner._create_document_tab(Document(), select=False)
    splitter.SetMinimumPaneSize.assert_called_with(round(160 * scale))
    events = {call.args[0]: call.args[1] for call in splitter.Bind.call_args_list}
    event = Mock()
    splitter.GetClientSize.return_value.x = 244
    events[wx.EVT_SIZE](event)
    minimum = splitter.SetMinimumPaneSize.call_args.args[0]
    assert 0 < minimum < 120
    event.Skip.assert_called_once()
    splitter.GetClientSize.return_value.x = 1600
    splitter.GetDPIScaleFactor.return_value = 2.0
    events[wx.EVT_DPI_CHANGED](Mock())
    splitter.SetMinimumPaneSize.assert_called_with(320)
    splitter.SetSashPosition.assert_not_called()


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_entries_reopens_at_the_chosen_width_and_leaves_room_for_text(scale):
    owner = MainFrame.__new__(MainFrame)
    owner.frame, owner._entries_panel, owner._documents_panel = Mock(), Mock(), Mock()
    owner.frame.GetMenuBar.return_value = None
    splitter = owner._main_splitter = _splitter(scale, 1600)
    owner.toggle_entries_panel()
    assert splitter.SplitVertically.call_args.args[2] == round(220 * scale)
    splitter.GetSashPosition.return_value = round(280 * scale)
    owner.toggle_entries_panel()
    splitter.GetDPIScaleFactor.return_value = 1.5
    owner.toggle_entries_panel()
    assert splitter.SplitVertically.call_args.args[2] == 420
    splitter.GetSashPosition.return_value = 420
    owner.toggle_entries_panel()
    splitter.GetClientSize.return_value.x = 244
    owner.toggle_entries_panel()
    assert 0 < splitter.SplitVertically.call_args.args[2] < 200
    owner._documents_panel.SetFocus.assert_not_called()
    owner._entries_panel.panel.SetFocus.assert_not_called()
