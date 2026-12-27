"""Legacy Ask retains exact native proposal authority and review focus."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.ui.assistant_pending_proposal import WAITING_APPROVAL, AssistantPendingProposalMixin
from quill.ui.assistant_voice_question import AssistantVoiceQuestionMixin


class ProposalHost(AssistantPendingProposalMixin):
    def __init__(self):
        self._model = ConversationModel()
        self._model.start_turn("Question")
        self.notes = []
        self.actions = []
        self.shown = []

    def _announce(self, note):
        self.notes.append(note)

    def _show_approval(self, show, label=""):
        self.shown.append((show, label))

    def _append(self, speaker, text):
        self._model.append(RecordKind.ANSWER, text, speaker=speaker)

    def _set_busy(self, busy):
        self._model.set_state(SessionState.WORKING if busy else SessionState.IDLE)

    def _focus_composer(self):
        pass

    def _run_command(self, tool):
        self.actions.append(tool)
        # A nested callback cannot reuse the consumed proposal.
        self._on_approve(None)

    _tool_titles = {"save": "Save"}


def test_actual_proposal_identity_approval_and_discard_are_one_shot():
    host = ProposalHost()
    assert host._park_proposal("run", "", "save", "Approve Save?")
    first = host._pending_proposal.record_id
    record = host._model.record(first)
    assert record.kind == RecordKind.APPROVAL
    assert record.state == RecordState.PENDING
    assert record.speaker == "Quill"
    assert host._model.messages()[-1] == ("Quill", "Approve Save?")
    assert host._model.session.state == SessionState.NEEDS_YOU
    assert not host._park_proposal("run", "", "different", "Another proposal")
    assert host._pending_proposal.record_id == first
    host._on_approve(None)
    host._on_approve(None)
    assert host.actions == ["save"]
    assert host._model.record(first).state == RecordState.DONE
    assert host._pending_proposal is None and host._pending is None

    host._model.start_turn("Another question")
    host._park_proposal("run", "", "save", "Approve Save?")
    second = host._pending_proposal.record_id
    assert second != first
    host._legacy_review_active = True
    host._on_approve(None)
    host._on_discard(None)
    assert host._model.record(second).state == RecordState.PENDING
    host._legacy_review_active = False
    host._on_discard(None)
    assert host.actions == ["save"]
    assert host._model.record(second).state == RecordState.DECLINED
    assert host._model.record(first).state == RecordState.DONE


def test_stale_tuple_or_model_record_never_grants_approval_and_close_withdraws():
    host = ProposalHost()
    host._park_proposal("run", "", "save", "Approve Save?")
    first = host._pending_proposal.record_id
    host._pending = ("run", "", "different")
    host._on_approve(None)
    assert not host.actions
    assert host._model.record(first).state == RecordState.PENDING
    host._on_discard(None)
    assert host._model.record(first).state == RecordState.DECLINED
    host._park_proposal("run", "", "save", "Approve Save?")
    second = host._pending_proposal.record_id
    host._model.resolve_request(second, accepted=False)
    host._on_approve(None)
    assert not host.actions
    host._on_discard(None)
    host._park_proposal("run", "", "save", "Approve Save?")
    third = host._pending_proposal.record_id
    old_model = host._model
    host._model = ConversationModel(old_model.session)
    host._on_approve(None)
    assert not host.actions
    host._on_discard(None)
    assert old_model.record(third).state == RecordState.DECLINED
    host._model = old_model
    host._park_proposal("run", "", "save", "Approve Save?")
    fourth = host._pending_proposal.record_id
    host._withdraw_proposal()
    assert host._pending is None and host._pending_proposal is None
    assert host._model.record(fourth).state == RecordState.DECLINED
    assert host._model.session.state == SessionState.STOPPED


def test_pending_legacy_proposal_refuses_new_voice_capture():
    notices = []
    voice = SimpleNamespace(
        input_available=lambda: True,
        start_recording=lambda: pytest.fail("A pending proposal must not start capture."),
    )
    host = SimpleNamespace(
        _voice=voice,
        _recording=False,
        _pending=("run", "", "save"),
        _announce=notices.append,
    )
    AssistantVoiceQuestionMixin._toggle_voice_question(host)
    assert notices == [WAITING_APPROVAL]


def test_actual_panel_pending_blocks_send_and_late_proposal_preserves_review(monkeypatch):
    from quill.ui import assistant_panel

    host = assistant_panel.AskQuillChatDialog.__new__(assistant_panel.AskQuillChatDialog)
    host._model = ConversationModel()
    host._model.start_turn("Save")
    host._pending = None
    host._pending_proposal = None
    host._closed = False
    host._legacy_review_active = True
    host._turn_in_flight = True
    host._initial_prompt = ""
    host._pending_context_note = ""
    host._pending_fallback_hint = ""
    host._tool_titles = {"save": "Save"}
    host._signal_sound = lambda _: None
    host._announce_incoming = lambda *args, **kwargs: None
    host._record_session_exchange = lambda _: None
    host._update_thinking = lambda _: None
    notices, enabled, focused, actions = [], [], [], []
    host._announce = notices.append
    host._show_approval = lambda *_args: None
    host._webview = SimpleNamespace(
        set_input_enabled=enabled.append,
        set_status=lambda _: None,
        focus=lambda: focused.append("composer"),
    )
    host.approve_button = SimpleNamespace(SetFocus=lambda: focused.append("approve"))
    host.discard_button = SimpleNamespace(SetFocus=lambda: focused.append("discard"))
    host._run_command = actions.append
    host._get_document = lambda: pytest.fail("A pending proposal must never launch a new request.")
    button = SimpleNamespace(Enable=lambda _: None)
    host.copy_button = host._action_insert_btn = host._action_replace_btn = (
        host._action_new_doc_btn
    ) = button
    host._last_response = ""
    monkeypatch.setattr(assistant_panel, "window_is_going", lambda _: False)

    host._apply("run", "", "save", "")
    proposal = host._pending_proposal
    assert proposal is not None
    assert host._model.record(proposal.record_id).state == RecordState.PENDING
    assert host._model.session.state == SessionState.NEEDS_YOU
    assert enabled[-1] is False
    assert not focused
    host._submit("A second question")
    assert notices[-1] == "Close the read-only review before sending another question."
    host._apply("run", "", "different", "")
    assert host._pending_proposal is proposal
    assert not actions
    host._on_discard(None)
    assert host._model.record(proposal.record_id).state == RecordState.PENDING
    assert not focused
    host._legacy_review_active = False
    host._submit("A second question while approval is visible")
    assert notices[-1] == WAITING_APPROVAL
    host._on_discard(None)
    assert host._model.record(proposal.record_id).state == RecordState.DECLINED
    assert enabled[-1] is True and focused == ["composer"]
    focused.clear()

    host._model.start_turn("Save again")
    host._apply("run", "", "save", "")
    assert focused == ["discard"]
    host._on_approve(None)
    assert actions == ["save"]
    assert focused[-1] == "composer"
