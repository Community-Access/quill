"""Actual Answer List keyboard dispatch to local bounded fork preview only."""

from types import SimpleNamespace

from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.ui import agent_answer_list_panel as panel


class Reader:
    review_fork_context = panel.AgentAnswerListPanel.review_fork_context
    _message_key = panel.AgentAnswerListPanel._message_key
    _set_message_help = panel.AgentAnswerListPanel._set_message_help

    def __init__(self, model, identity):
        self._model = model
        self.identity = identity
        self._review_only_exit = None
        self._restore_review = None
        self._fork_draft = None
        self._tab_to_review = True
        self.notes, self.selected, self.focused, self.help = [], [], [], []
        self._messages = SimpleNamespace(
            selected=lambda: self.identity, select=self.selected.append
        )
        self.messages = SimpleNamespace(SetHelpText=self.help.append)
        self._announce = self.notes.append
        self._show_review = lambda: None
        self.focus_messages = lambda: self.focused.append(True)
        self.open_message = self.copy_message = self.code_blocks = self.waiting_message = (
            self.changed_files
        ) = self.quote_message = lambda: None


def key_f(skipped):
    return SimpleNamespace(
        ControlDown=lambda: False,
        AltDown=lambda: False,
        ShiftDown=lambda: False,
        GetKeyCode=lambda: ord("F"),
        Skip=lambda: skipped.append(True),
    )


def test_fork_preview_key_uses_selected_completed_turn_and_excludes_later_turn(monkeypatch):
    model = ConversationModel()
    model.start_turn(
        "Earlier instruction", attachments=("private.txt",), mentions=("private mention",)
    )
    record = model.append(RecordKind.ANSWER, "Earlier answer", speaker="AI")
    model.finish("completed")
    model.start_turn("Later instruction")
    model.append(RecordKind.ANSWER, "Later answer", speaker="AI")
    model.finish("completed")
    reader = Reader(model, record.id)

    def forbidden(*_args):
        raise AssertionError("The public F key must not open an external fork.")

    reader._fork_draft = forbidden  # stale experimental callback cannot regain authority
    visible, skipped = [], []
    monkeypatch.setattr(
        panel, "read_message_as_text", lambda _parent, message: visible.append(message) or True
    )
    reader._set_message_help()
    assert "F reviews fork context" in reader.help[0]
    reader._message_key(key_f(skipped))
    assert not skipped and len(visible) == 1
    text = visible[0].text
    assert "Earlier instruction" in text and "Earlier answer" in text
    assert "Later instruction" not in text and "Later answer" not in text
    assert "private.txt" not in text and "private mention" not in text
    assert "Nothing is sent" in text and "not available here" in text
    assert reader.selected == [record.id] and reader.focused == [True]
    assert len(model.turns) == 2


def test_pending_stale_and_legacy_review_do_not_open_fork_preview(monkeypatch):
    model = ConversationModel()
    model.start_turn("Working")
    pending = model.open_request(RecordKind.APPROVAL, "Need approval")
    reader = Reader(model, pending.id)
    visible, skipped = [], []
    monkeypatch.setattr(
        panel, "read_message_as_text", lambda _parent, message: visible.append(message) or True
    )
    reader._message_key(key_f(skipped))
    assert reader.notes and not visible
    reader.identity = "stale"
    reader._message_key(key_f(skipped))
    assert len(reader.notes) == 2 and not visible
    reader._review_only_exit = lambda: None
    reader._message_key(key_f(skipped))
    assert skipped == [True] and not visible
    reader._set_message_help()
    assert "F reviews fork context" not in reader.help[-1]
