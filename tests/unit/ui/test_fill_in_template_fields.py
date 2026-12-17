"""Fill In must preserve authored text on both sides of the six-field cutoff."""

import pytest
import wx

from quill.ui import fill_in_dialog


@pytest.mark.parametrize(("count", "scale"), [(2, 1), (6, 2), (8, 2)])
def test_template_labels_and_height_survive_scaling(wx_session_app, monkeypatch, count, scale):
    labels = ["Q&A", "R&D", "Three", "Four", "Five", "Six", "Seven", "Eight"][:count]
    template = " ".join("${field:" + label + "=answer}" for label in labels)
    monkeypatch.setattr(fill_in_dialog, "dip", lambda window, value: value * scale)
    focus = []
    original = fill_in_dialog.FillInDialog._focus

    def track_focus(self, index):
        focus.append(index)
        original(self, index)

    monkeypatch.setattr(fill_in_dialog.FillInDialog, "_focus", track_focus)

    def show(dialog, _title):
        assert tuple(dialog.GetMinSize()) == (420 * scale, min(140 + 46 * count, 480) * scale)
        scrollers = [c for c in dialog.GetChildren() if isinstance(c, wx.ScrolledWindow)]
        assert len(scrollers) == int(count > 6)
        host = scrollers[0] if scrollers else dialog
        if scrollers:
            assert host.GetScrollPixelsPerUnit()[1] > 0
        captions = [c.GetLabelText() for c in host.GetChildren() if isinstance(c, wx.StaticText)]
        fields = [c for c in host.GetChildren() if isinstance(c, wx.TextCtrl)]
        assert captions == [label + ":" for label in labels]
        assert [c.GetName() for c in fields] == labels
        assert focus == [0]
        fields[0].SetValue("Reply")
        event = wx.CommandEvent(wx.EVT_TEXT_ENTER.typeId, fields[0].GetId())
        event.SetEventObject(fields[0])
        fields[0].GetEventHandler().ProcessEvent(event)
        assert focus == [0, 1]
        assert dialog.GetEscapeId() == wx.ID_CANCEL
        return wx.ID_OK

    result = fill_in_dialog.prompt_for_fields(None, template, show)
    assert result == " ".join(["Reply"] + ["answer"] * (count - 1))
