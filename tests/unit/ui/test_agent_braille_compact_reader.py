"""Real compact row projection and native Braille reader navigation contracts."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.conversation_compact_views import (
    BrailleProjection,
    braille_rows,
    braille_status,
    whole_word_parts,
)
from quill.core.ai.conversation_model import (
    ConversationModel,
    EventKind,
    ModelEvent,
    RecordKind,
    RecordState,
    Session,
    SessionState,
)
from quill.ui import agent_braille_panel as braille
from quill.ui.agent_views_host import ViewPosition


def test_compact_rows_include_speaker_in_actual_word_boundary_width():
    model = ConversationModel(Session(engine="Local model"))
    answer = model.append(
        RecordKind.ANSWER,
        "First sentence. Second sentence has more words for reading.",
        speaker="AI",
    )
    rows = braille_rows(model, max_chars=18)
    assert rows[0].label.startswith("Local model:")
    assert all(len(row.label) <= 18 for row in rows)
    assert all(row.record_id == answer.id for row in rows)
    assert [row.part for row in rows] == list(range(len(rows)))
    assert " ".join(row.label for row in rows) == (
        "Local model: First sentence. Second sentence has more words for reading."
    )


def test_indivisible_token_never_truncated_and_sentence_boundaries_respected():
    token = "extraordinaryunbreakableidentifier"
    assert whole_word_parts(f"One short. {token} next.", 10) == (
        "One short.",
        token,
        "next.",
    )
    model = ConversationModel()
    record = model.append(RecordKind.ANSWER, f"One short. {token} next.", speaker="AI")
    rows = braille_rows(model, max_chars=10)
    assert any(row.label == token for row in rows)
    assert all(len(row.label) <= 10 or row.label == token for row in rows)
    assert all(row.record_id == record.id for row in rows)


def test_status_codes_and_actual_pending_step_counts():
    model = ConversationModel()
    cases = (
        (SessionState.IDLE, "IDLE", "Idle"),
        (SessionState.DONE, "OK", "Done"),
        (SessionState.STOPPED, "STOP", "Stopped"),
        (SessionState.AT_LIMIT, "LIMIT", "At a limit"),
    )
    for state, compact, full in cases:
        model.set_state(state)
        assert (braille_status(model).compact, braille_status(model).accessible) == (
            compact,
            full,
        )
    model.set_state(SessionState.WORKING)
    assert braille_status(model).compact == "W"
    model.append(RecordKind.STEP, "One")
    assert braille_status(model).compact == "W1"
    assert braille_status(model).accessible == "Working, 1 recorded step"
    model.append(RecordKind.STEP, "Two")
    assert braille_status(model).accessible == "Working, 2 recorded steps"
    model.set_state(SessionState.NEEDS_YOU)
    pending = model.append(RecordKind.QUESTION, "Which?", state=RecordState.PENDING)
    model.set_state(SessionState.NEEDS_YOU)
    assert braille_status(model).compact == "?1"
    assert braille_status(model).accessible == "Needs you, 1 request waiting"
    model.append(RecordKind.APPROVAL, "May I?", state=RecordState.PENDING)
    assert braille_status(model).accessible == "Needs you, 2 requests waiting"
    model.update(pending.id, state=RecordState.DONE)
    assert braille_status(model).accessible == "Needs you, 1 request waiting"


def test_projection_keeps_selected_part_across_background_append():
    model = ConversationModel()
    record = model.append(RecordKind.ANSWER, "One two three four five six.", speaker="AI")
    projection = BrailleProjection(model, max_chars=10)
    projection.refresh()
    selected = projection.rows[1]
    newest = model.append(RecordKind.ANSWER, "Brand new answer.")
    delta = projection.refresh(focused_id=selected.id)
    assert not delta.remove_ids and not delta.replace
    assert delta.reorder is None
    assert all(row.record_id == newest.id for row in delta.append)
    assert next(row for row in projection.rows if row.id == selected.id) == selected
    assert selected.record_id == record.id


class Text:
    def __init__(self):
        self.text = "W12"
        self.selection = (1, 3)
        self.caret = 3
        self.focus = True
        self.focus_calls = 0

    def SetFocus(self):
        self.focus_calls += 1

    def HasFocus(self):
        return self.focus

    def GetSelection(self):
        return self.selection

    def GetInsertionPoint(self):
        return self.caret

    def GetLastPosition(self):
        return len(self.text)

    def GetRange(self, start, end):
        return self.text[start:end]

    def GetValue(self):
        return self.text

    def ChangeValue(self, value):
        self.text = value
        self.SetInsertionPoint(0)

    def SetInsertionPoint(self, pos):
        self.caret = pos
        self.selection = (pos, pos)

    def SetSelection(self, start, end):
        self.selection = (start, end)
        self.caret = end


class Selection:
    def __init__(self, ids):
        self.ids = ids
        self.identity = ids[0]
        self.selected_ids = []

    def selected(self):
        return self.identity

    def select(self, identity):
        self.selected_ids.append(identity)
        if identity not in self.ids:
            return False
        self.identity = identity
        return True

    def apply(self, delta):
        self.ids = [row.id for row in delta.rows]


@pytest.fixture
def panel(monkeypatch):
    class Headless(braille.AgentBraillePanel):
        def __init__(self):
            self._model = ConversationModel()
            self._model.set_state(SessionState.WORKING)
            for i in range(12):
                self._model.append(RecordKind.STEP, f"Step {i}")
            self.record = self._model.append(
                RecordKind.ANSWER,
                "First long answer for compact reading.",
                speaker="AI",
            )
            self._projection = BrailleProjection(self._model, max_chars=12)
            self._projection.refresh()
            self._rows = Selection([row.id for row in self._projection.rows])
            self._rows.identity = self._projection.rows[1].id
            self.status, self.rows = Text(), Text()
            self.rows.focus = False
            self._reviewing = self._reviewing_status = False
            self._announce = self.announcements.append
            self.read = []

        announcements = []

        def __bool__(self):
            return True

    instance = Headless()
    instance.announcements = []
    instance._announce = instance.announcements.append
    monkeypatch.setattr(wx.Window, "FindFocus", lambda: instance.status)
    monkeypatch.setattr(
        braille, "read_message_as_text", lambda _owner, msg: instance.read.append(msg) or True
    )
    return instance


def test_status_restore_and_full_status_view_keep_selection_during_append(panel, monkeypatch):
    captured = panel.capture()
    assert captured == ViewPosition(pane="braille_status", caret=3, selection=(1, 3))
    previous = panel._rows.selected()

    def review(_owner, msg):
        panel.read.append(msg)
        panel._model.append(RecordKind.STEP, "More work")
        panel.status.focus = False
        panel.on_model_event(ModelEvent(EventKind.APPENDED))
        assert panel.status.GetValue() == "W12"
        panel.status.SetInsertionPoint(0)  # model native modal focus effects
        return True

    monkeypatch.setattr(braille, "read_message_as_text", review)
    panel.accessible_view()
    assert panel.read[-1].text == "Working, 12 recorded steps"
    assert panel.status.GetSelection() == (1, 3)
    assert panel._rows.selected() == previous
    assert not panel._rows.selected_ids
    panel.status.SetInsertionPoint(0)
    panel.restore(captured)
    assert panel.status.GetSelection() == (1, 3)


def test_stale_nonempty_anchor_cannot_select_latest_unrelated_row(panel):
    old = panel._rows.selected()
    panel._rows.ids.append("stale:braille:0")
    panel.restore(ViewPosition("stale", "braille:0"))
    assert panel._rows.selected() == old
    assert not panel._rows.selected_ids
    assert panel.rows.focus_calls == 0
    assert "no longer available" in panel.announcements[-1]


def test_exact_part_or_same_record_fallback_and_full_record(panel, monkeypatch):
    record = panel.record
    part = panel._projection.rows[1]
    assert part.record_id == record.id
    panel.restore(ViewPosition(record.id, f"braille:{part.part}"))
    assert panel._rows.selected() == part.id
    panel.restore(ViewPosition(record.id, "braille:999"))
    assert panel._rows.selected() == f"{record.id}:braille:0"

    monkeypatch.setattr(wx.Window, "FindFocus", lambda: panel.rows)
    panel.accessible_view()
    assert panel.read
    assert panel.read[-1].text == record.full_text


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
def test_native_status_f1_and_selected_part_keep_draft(wx_session_app, monkeypatch):
    from quill.ui.app_context_help import ensure_help_provider

    # The Full and Lite app startup installs this before creating controls.
    # A standalone test must not depend on an earlier test installing it.
    ensure_help_provider(wx)
    frame = wx.Frame(None)
    box = wx.BoxSizer(wx.VERTICAL)
    model = ConversationModel()
    model.set_state(SessionState.WORKING)
    for i in range(12):
        model.append(RecordKind.STEP, f"Step {i}")
    record = model.append(RecordKind.ANSWER, "A very long multi part answer.", speaker="AI")
    composer = wx.TextCtrl(frame, value="unsent draft")
    panel = braille.AgentBraillePanel(
        frame,
        model,
        composer=lambda: composer,
        announce=lambda _text: None,
        max_chars=10,
    )
    box.Add(panel, 1, wx.EXPAND)
    box.Add(composer)
    frame.SetSizer(box)
    frame.SetSize((900, 650))
    read = []
    monkeypatch.setattr(
        braille, "read_message_as_text", lambda _owner, msg: read.append(msg) or True
    )
    try:
        frame.Show()
        panel.status.SetFocus()
        wx.Yield()
        assert all(code in panel.status.GetHelpText() for code in ("IDLE", "STOP", "LIMIT", "OK"))
        panel.status.SetSelection(1, 3)
        position = panel.capture(panel.status)
        panel.accessible_view()
        assert panel.status.GetSelection() == (1, 3)
        assert "12 recorded steps" in read[-1].text
        panel.status.SetInsertionPoint(0)
        panel.restore(position)
        assert panel.status.GetSelection() == (1, 3)
        panel.restore(ViewPosition(record.id, "braille:1"))
        assert panel._rows.selected() == f"{record.id}:braille:1"
        composer.SetSelection(1, 4)
        assert composer.GetValue() == "unsent draft"
        assert composer.GetSelection() == (1, 4)
    finally:
        frame.Destroy()
