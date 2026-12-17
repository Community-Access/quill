"""Quick Nav must resolve the typed text before accepting a result."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from quill.ui import main_frame


class _List:
    def __init__(self):
        self.selection = -1
        self.events = {}
        self.rows = []

    def Set(self, rows):
        self.rows = rows
        self.selection = -1

    def SetSelection(self, index):
        self.selection = index

    def GetSelection(self):
        return self.selection

    def Bind(self, key, callback):
        self.events[key] = callback


@pytest.mark.parametrize(
    "action", ["enter", "go", "activate", "cancel", "none", "empty", "keep", "category"]
)
def test_quick_nav_accepts_only_current_results(monkeypatch, action):
    frame = main_frame.MainFrame.__new__(main_frame.MainFrame)
    frame.frame = object()
    frame.settings = SimpleNamespace(quick_nav_debounce_ms=200)
    frame.editor = Mock()
    frame.editor.GetValue.return_value = "# Apple\n# Berry\n# Berry tart\nLink"
    frame._quick_nav_panel_context = lambda: {"headings_by_level": {1: [0, 8, 16]}, "links": [29]}
    frame._jump_to = Mock()
    frame._set_status = Mock()
    wx = Mock(DEFAULT_DIALOG_STYLE=1, RESIZE_BORDER=2, ALL=1, EXPAND=2, ID_OK=1, ID_CANCEL=0)
    frame._wx = wx
    wx.CallAfter.side_effect = lambda callback: callback()
    search = wx.TextCtrl.return_value
    search.GetValue.return_value = ""
    category, results = _List(), _List()
    wx.ListBox.side_effect = [category, results]
    for name in ("dip_size", "set_accessible_name", "set_spoken_name", "apply_modal_ids"):
        monkeypatch.setattr(main_frame, name, Mock())

    def show(dialog, _label):
        assert len(results.rows) == 4
        search.GetValue.return_value = {"empty": "absent", "category": "Link"}.get(action, "Berry")
        search.Bind.call_args.args[1](None)
        assert len(results.rows) == 4  # debounce still pending
        if action == "cancel":
            return wx.ID_CANCEL
        if action == "keep":
            results.SetSelection(2)
        elif action == "none":
            results.SetSelection(-1)
        elif action == "category":
            category.SetSelection(2)
            category.events[wx.EVT_LISTBOX](None)
        elif action == "activate":
            results.events[wx.EVT_LISTBOX_DCLICK](None)
            dialog.EndModal.assert_called_once_with(wx.ID_OK)
        return wx.ID_OK

    frame._show_modal_dialog = show
    frame.open_quick_nav()
    if action in ("none", "empty", "cancel"):
        frame._jump_to.assert_not_called()
    else:
        expected = {"keep": 16, "category": 29}.get(action, 8)
        assert frame._jump_to.call_args.args[0] == expected
    assert frame._quick_nav_dialog is None
    frame.editor.SetFocus.assert_called_once_with()
    wx.CallLater.return_value.Stop.assert_called_once_with()
    search.GetValue.reset_mock()
    wx.CallLater.call_args.args[1]()  # queued timer arriving after close
    search.GetValue.assert_not_called()


def test_large_index_filters_once_after_a_burst_and_keeps_selection_on_accept(monkeypatch):
    from quill.ui import quick_nav_results as nav

    calls = Mock(wraps=nav.filter_nav_items)
    monkeypatch.setattr(nav, "filter_nav_items", calls)
    rows = [nav.NavItem("Heading 1", f"Chapter {n}", n) for n in range(10000)]
    search = Mock()
    search.GetValue.return_value = ""
    categories, results = _List(), _List()
    categories.SetSelection(0)
    wx = Mock()
    matches = nav.QuickNavResults(rows, search, categories, [None], results, SimpleNamespace(), wx)
    matches.refresh()
    for query in ("9", "99", "999"):
        search.GetValue.return_value = query
        matches.schedule(None)
    assert calls.call_count == 1
    wx.CallLater.call_args.args[1]()
    results.SetSelection(1)
    assert matches.accept() is rows[1999]
    assert calls.call_count == 2
    matches.close()


@pytest.mark.parametrize("confirm", [True, False])
def test_native_quick_nav_writes_current_result_or_cancels(wx_session_app, confirm):
    """Exercise the real dialog while the filter timer still belongs to the old list."""
    import wx

    frame = main_frame.MainFrame.__new__(main_frame.MainFrame)
    frame._wx = wx
    frame.frame = wx.Frame(None, title="Quick Nav test")
    frame.settings = SimpleNamespace(quick_nav_debounce_ms=60000)
    frame.editor = wx.TextCtrl(frame.frame, value="# Apple\n# Berry", style=wx.TE_MULTILINE)
    frame._quick_nav_panel_context = lambda: {"headings_by_level": {1: [0, 8]}}
    frame._jump_to = Mock()
    frame._set_status = Mock()
    ready = []

    def show(dialog, _label):
        errors = []

        def submit():
            try:
                controls = dialog.GetChildren()
                search = next(c for c in controls if isinstance(c, wx.TextCtrl))
                results = [c for c in controls if isinstance(c, wx.ListBox)][-1]
                search.SetValue("Berry")
                ready.append((results.GetCount(), results.GetSelection()))
                button = dialog.GetDefaultItem().GetId() if confirm else dialog.GetEscapeId()
                event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button)
                control = dialog.FindWindowById(button, dialog)
                event.SetEventObject(control)
                control.ProcessWindowEvent(event)
            except Exception as exc:
                errors.append(exc)
                dialog.EndModal(wx.ID_ABORT)

        # wxMSW can still report IsModal while the button event unwinds.
        # Only a real timeout should abort an otherwise successful selection.
        watchdog = wx.CallLater(15000, lambda: dialog.IsModal() and dialog.EndModal(wx.ID_ABORT))
        try:
            wx.CallAfter(submit)
            result = dialog.ShowModal()
        finally:
            watchdog.Stop()
        if errors:
            raise errors[0]
        assert result == (wx.ID_OK if confirm else wx.ID_CANCEL)
        return result

    frame._show_modal_dialog = show
    try:
        frame.frame.Show()
        with patch.object(frame.editor, "SetFocus", wraps=frame.editor.SetFocus) as focus:
            frame.open_quick_nav()
            focus.assert_called_once_with()
        assert ready == [(2, 0)]
        assert frame._quick_nav_dialog is None
        if confirm:
            assert frame._jump_to.call_args.args[0] == 8
        else:
            frame._jump_to.assert_not_called()
    finally:
        frame.frame.Destroy()
