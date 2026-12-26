"""Shared native look adapter: no live AI service, no audio calls."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.agent_look_preferences import ANSWER_LIST, CLASSIC, LookPreference
from quill.core.ai.answer_list import AnswerListProjection
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.ui.agent_answer_list_panel import _StableReport
from quill.ui.native_agent_views import NativeAgentViews


class FakeReport:
    def __init__(self):
        self.rows = []
        self.selected = -1
        self.operations = []

    def GetFirstSelected(self):
        return self.selected

    def GetFocusedItem(self):
        return -1

    def GetTopItem(self):
        return 0

    def GetCountPerPage(self):
        return 10

    def InsertItem(self, index, label):
        self.rows.insert(index, label)
        self.operations.append(("insert", index))

    def SetItem(self, index, _column, label):
        self.rows[index] = label
        self.operations.append(("replace", index))

    def DeleteAllItems(self):
        self.rows.clear()
        self.operations.append(("clear",))

    def DeleteItem(self, index):
        self.rows.pop(index)
        self.operations.append(("remove", index))


def test_projection_applies_48_updates_without_resetting_focused_record():
    model = ConversationModel()
    first = model.append(RecordKind.ANSWER, "First answer")
    report = FakeReport()
    list_view = _StableReport(report)
    projection = AnswerListProjection(model)
    list_view.apply(projection.refresh())
    report.selected = 0
    old_label = report.rows[0]
    report.operations.clear()
    for i in range(48):
        model.append(RecordKind.STEP, f"Step {i}")
        list_view.apply(projection.refresh(focused_id=first.id))
    second = model.append(RecordKind.ANSWER, "Another answer")
    list_view.apply(projection.refresh(focused_id=first.id))
    assert list_view.selected() == first.id
    assert list_view.ids[-1] == second.id
    assert report.rows[0] == old_label
    assert report.operations == [("insert", 1)]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_native_switch_preserves_draft_and_review(wx_session_app, tmp_path):
    frame = wx.Frame(None, title="Test conversation")
    panel = wx.Panel(frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    panel.SetSizer(sizer)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(panel, 1, wx.EXPAND)
    frame.SetSizer(outer)
    sizer.Add(wx.StaticText(panel, label="Conversation"))
    classic = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
    sizer.Add(classic, 1, wx.EXPAND)
    model = ConversationModel()
    holder = {}
    announcements = []

    def append_classic(row):
        old = classic.GetValue()
        classic.ChangeValue((old + "\n\n" if old else "") + row.classic_text)

    views = NativeAgentViews(
        model,
        append_classic,
        window=frame,
        parent=panel,
        sizer=sizer,
        classic=classic,
        composer=lambda: holder.get("composer"),
        announce=announcements.append,
        window_kind="ask",
        data_dir=tmp_path,
    )
    composer = wx.TextCtrl(panel, value="unsent draft")
    holder["composer"] = composer
    sizer.Add(composer, 0, wx.EXPAND)
    first = model.append(RecordKind.ANSWER, "First answer", classic_text="AI: First answer")
    frame.SetSize((800, 720))
    try:
        frame.Show()
        composer.SetFocus()
        composer.SetSelection(1, 4)
        wx.Yield()
        views.use(LookPreference(ANSWER_LIST), origin=composer)
        wx.Yield()
        assert composer.GetValue() == "unsent draft"
        assert composer.GetSelection() == (1, 4)
        views.answer.focus_messages()
        assert views.answer._messages.selected() == first.id
        views.answer.focus_review()
        views.answer.review.SetSelection(1, 4)
        old = views.answer.review.GetValue()
        for i in range(48):
            model.append(RecordKind.STEP, f"Step {i}")
        model.append(RecordKind.ANSWER, "Second answer", classic_text="AI: Second answer")
        wx.Yield()
        assert views.answer._messages.selected() == first.id
        assert views.answer.review.GetValue() == old
        assert views.answer.review.GetSelection() == (1, 4)
        assert not announcements
        views.use(LookPreference(CLASSIC), origin=views.answer.review)
        views.use(LookPreference(ANSWER_LIST, False), origin=classic)
        assert views.answer._messages.selected() == first.id
        assert composer.GetValue() == "unsent draft"
    finally:
        views.close()
        frame.Destroy()
        wx.Yield()
