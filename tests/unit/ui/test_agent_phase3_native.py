"""Native Phase 3 readers share one model and never execute a change."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.conversation_model import (
    Change,
    ConversationModel,
    EventKind,
    ModelEvent,
    RecordKind,
    RecordState,
)
from quill.core.ai.diff_review import DiffHunk
from quill.ui.agent_braille_panel import AgentBraillePanel
from quill.ui.agent_changes_panel import AgentChangesPanel
from quill.ui.agent_document_panel import AgentDocumentPanel
from quill.ui.agent_guided_panel import AgentGuidedPanel
from quill.ui.agent_outline_panel import AgentOutlinePanel


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_native_phase3_panels_keep_selected_record_and_draft(wx_session_app, tmp_path):
    sample = tmp_path / "doc.md"
    sample.write_text("before", encoding="utf-8")
    frame = wx.Frame(None, title="Phase 3")
    panel = wx.Panel(frame)
    layout = wx.BoxSizer(wx.VERTICAL)
    panel.SetSizer(layout)
    composer = wx.TextCtrl(panel, value="Unsent draft", style=wx.TE_MULTILINE)
    model = ConversationModel()
    model.start_turn("Ask")
    first = model.append(RecordKind.ANSWER, "First answer.")
    pending = model.append(RecordKind.APPROVAL, "May I edit?", state=RecordState.PENDING)
    hunk = DiffHunk(0, "changed", ("before",), ("after",), 1)
    changed = model.append(
        RecordKind.FILE_CHANGE, "Review proposal", change=Change("doc.md", "edit", (hunk,))
    )
    announcements = []
    readers = [
        kind(panel, model, composer=lambda: composer, announce=announcements.append)
        for kind in (
            AgentOutlinePanel,
            AgentDocumentPanel,
            AgentChangesPanel,
            AgentBraillePanel,
            AgentGuidedPanel,
        )
    ]
    outline, document, changes, braille, guided = readers
    # wxMSW screen readers derive the tree's native accessible name from the
    # actual preceding caption, not just the wx window name.
    children = list(outline.GetChildren())
    index = children.index(outline.tree)
    assert index > 0 and isinstance(children[index - 1], wx.StaticText)
    assert children[index - 1].GetLabel() == "Conversation outline"
    items = list(outline.GetSizer().GetChildren())
    assert items[0].GetWindow() is children[index - 1]
    assert items[1].GetWindow() is outline.tree
    del braille  # exercised through shared replay below
    for reader in readers:
        layout.Add(reader, 1, wx.EXPAND)
        reader.Hide()
    layout.Add(composer, 0, wx.EXPAND)
    frame.SetSize((800, 720))
    frame.Show()
    frame.Raise()
    replay = ModelEvent(EventKind.APPENDED, tuple(record.id for record in model.records))
    try:
        for reader in readers:
            reader.Show()
            panel.Layout()
            reader.on_model_event(replay)
            reader.focus_messages()
            wx.Yield()
            assert reader.reading_control.GetName()
            assert composer.GetValue() == "Unsent draft"
            reader.Hide()
        outline.Show()
        panel.Layout()
        outline.select_message(pending.id)
        outline.focus_messages()
        wx.Yield()

        def relay(event):
            outline.on_model_event(event)

        detach = model.subscribe(relay)
        try:
            model.update(pending.id, state=RecordState.DONE)
            assert "waiting" in outline.tree.GetItemText(outline.tree.GetSelection())
            composer.SetFocus()
            wx.Yield()
            outline._after_blur()
            assert "settled" in outline.tree.GetItemText(outline.tree.GetSelection())
        finally:
            detach()
        outline.Hide()
        document.Show()
        panel.Layout()
        document.select_message(first.id)
        document.text.SetSelection(
            document.text.GetInsertionPoint(), document.text.GetInsertionPoint() + 5
        )
        previous = document.text.GetSelection()
        for i in range(48):
            model.append(RecordKind.STEP, f"Step {i}")
            document.on_model_event(replay)
        assert document.text.GetSelection() == previous
        document.Hide()
        changes.Show()
        changes.on_model_event(replay)
        changes.focus_messages()
        assert changes._file_rows.select(changed.id)
        changes._refresh_hunks()
        assert changes._hunk_rows.ids
        assert model.change_for(changed.id).accepted is None
        assert model.record(pending.id).state is RecordState.DONE
        old = model.change_for(changed.id)
        changes.Hide()
        guided.Show()
        guided.on_model_event(replay)
        guided.focus_messages()
        assert model.change_for(changed.id) == old
        assert sample.read_text(encoding="utf-8") == "before"
        assert composer.GetValue() == "Unsent draft"
    finally:
        frame.Destroy()
        wx.Yield()


def test_guided_is_unavailable_without_explicit_supervision_capability(monkeypatch):
    from types import SimpleNamespace

    from quill.core.ai.agent_look_preferences import CLASSIC, GUIDED, LookPreference
    from quill.ui import agent_look_panels
    from quill.ui.agent_look_chooser import look_choices
    from quill.ui.native_agent_views import NativeAgentViews

    current = LookPreference(CLASSIC)
    assert GUIDED not in {choice.look for choice, _ in look_choices(current)}
    assert GUIDED in {choice.look for choice, _ in look_choices(current, guided_available=True)}
    built = []

    def construct(*args, **kwargs):
        built.append(True)
        return object()

    for name in (
        "AgentOutlinePanel",
        "AgentDocumentPanel",
        "AgentChangesPanel",
        "AgentBraillePanel",
    ):
        monkeypatch.setattr(agent_look_panels, name, construct)

    def never(*args, **kwargs):
        raise AssertionError("Guided must not be constructed without supervision.")

    monkeypatch.setattr(agent_look_panels, "AgentGuidedPanel", never)
    panels = agent_look_panels.phase3_panels(
        None, ConversationModel(), composer=lambda: None, announce=lambda _: None
    )
    assert len(built) == 4 and GUIDED not in panels
    # Direct requests and persisted preferences take the same host membership
    # guard; no focus, prompt, or save callback is even reached when unavailable.
    fake = SimpleNamespace(_panels=panels, look=current)
    NativeAgentViews.use(fake, LookPreference(GUIDED))
    assert fake.look == current
