"""Exact existing broker and request rows, with fake native presenters and real futures."""

from __future__ import annotations

import threading
from queue import SimpleQueue
from types import SimpleNamespace

from quill.core.ai.approvals import ApprovalChoice, ApprovalRequest, UiApprovalBridge
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.ai.family_tools import FamilyTool
from quill.core.ai.parked_presentations import ParkedPresentations
from quill.ui.agent_approval import AgentApprovalsMixin
from quill.ui.agent_runtime_owner import AgentRuntimeOwner
from quill.ui.agent_window_activity import AgentWindowActivityMixin
from quill.ui.agent_window_questions import AgentQuestionsMixin


class Controller(AgentWindowActivityMixin, AgentApprovalsMixin, AgentQuestionsMixin):
    def __init__(self):
        self._model = ConversationModel()
        self._runtime_owner = AgentRuntimeOwner(lambda callback: callback())
        self._runtime_key = self._runtime_owner.register(
            self._model, close_idle=lambda: None, request_stop=lambda: None
        )
        self._parent = SimpleNamespace(_quill_agent_runtime_owner=self._runtime_owner)
        self._model.start_turn("Work")
        self._parked = ParkedPresentations()
        self._running = True
        self._hooks = SimpleNamespace(connection="copilot", announce=lambda _text: None)
        self.answer_button = SimpleNamespace(Enable=lambda *_: None, Disable=lambda: None)
        self.instruction = SimpleNamespace(IsEnabled=lambda: True, SetFocus=lambda: None)

    def GetParent(self):
        return self._parent

    def IsEnabled(self):
        return True

    def IsActive(self):
        return False  # another app/window owns focus

    def IsShown(self):
        return True

    def IsDescendant(self, _control):
        return False

    def IsBeingDeleted(self):
        return False

    def _notify_needs_you(self):
        pass

    def _notice_answered(self):
        pass

    def _say_in_front(self, _text):
        pass

    def _set_status(self, _text):
        pass

    def _agent_cue(self, *_args):
        pass


def test_permission_inactive_parks_exact_requests_and_stale_row_never_answers_other(monkeypatch):
    from quill.ui import agent_window

    actor = Controller()
    asked = []
    monkeypatch.setattr(
        agent_window,
        "ask_approval",
        lambda _parent, summary, **_kw: (asked.append(summary), ApprovalChoice.ONCE)[1],
    )
    tool = FamilyTool("doc.test", "Test", lambda _args: "never called")
    first = ApprovalRequest(tool, "First")
    second = ApprovalRequest(tool, "Second")
    actor._present(first)
    actor._present(second)
    first_item, second_item = actor.pending.waiting()
    identities = dict(actor._pending_model_ids)
    assert not asked and not first.answered and not second.answered
    actor.answer_pending(second_item)
    assert asked == ["Second"] and second.answered and not first.answered
    assert actor._model.record(identities[second_item.id]).state.value == "done"
    actor.answer_pending(second_item)  # stale selected row must not open First
    assert asked == ["Second"] and not first.answered
    actor.answer_question()
    assert asked == ["Second", "First"] and first.answered
    assert actor._model.record(identities[first_item.id]).state.value == "done"


def test_real_ask_user_bridge_parks_and_stop_releases_without_native_prompt(monkeypatch):
    from quill.ui import agent_window_questions as questions

    actor = Controller()
    posts = SimpleQueue()
    answers = []
    shown = []

    class Prompt:
        def FindWindow(self, _id):
            return None

        def GetSelection(self):
            return 1

        def Destroy(self):
            pass

    monkeypatch.setattr(questions.wx.Window, "FindFocus", lambda: None)
    monkeypatch.setattr(questions.wx, "SingleChoiceDialog", lambda *_: Prompt())
    monkeypatch.setattr(questions, "apply_modal_ids", lambda *_a, **_k: None)
    monkeypatch.setattr(questions, "focus_on", lambda *_: None)
    monkeypatch.setattr(
        questions,
        "show_modal_dialog",
        lambda _dialog, title, **_kwargs: (shown.append(title), questions.wx.ID_OK)[1],
    )
    bridge = UiApprovalBridge(
        posts.put,
        actor._present,
        present_user_input_deferred=actor._present_user_input_deferred,
    )

    def ask():
        answers.append(bridge.ask_user("Choose", ("First", "Second"), False))

    thread = threading.Thread(target=ask)
    thread.start()
    posts.get(timeout=5)()
    item = actor.pending.waiting()[0]
    record_id = actor._pending_model_ids[item.id]
    assert actor._model.record(record_id).kind is RecordKind.QUESTION
    assert not shown and thread.is_alive()
    actor.answer_pending(item)
    thread.join(5)
    assert not thread.is_alive()
    assert answers[0].answer == "Second" and not answers[0].was_freeform
    assert actor._model.record(record_id).state.value == "done"
    assert len(shown) == 1

    thread = threading.Thread(target=ask)
    thread.start()
    posts.get(timeout=5)()
    pending = actor.pending.waiting()[0]
    bridge.cancel()
    actor._pending_withdraw_all()
    actor._forget_questions()
    thread.join(5)
    assert not thread.is_alive() and answers[-1] is None
    actor.answer_pending(pending)
    assert len(shown) == 1


def test_document_review_parks_exact_future_and_does_not_apply_after_stop():
    from concurrent.futures import Future

    actor = Controller()
    future = Future()
    calls = []
    actor._present_document_review(lambda: (calls.append("reviewed"), True)[1], future)
    item = actor.pending.waiting()[0]
    assert not future.done() and not calls
    future.set_result(False)  # the real bridge's Stop default
    actor._pending_withdraw_all()
    actor._forget_questions()
    actor.answer_pending(item)
    assert not calls and future.result() is False


def test_actual_document_host_parked_review_requires_same_control_revision(monkeypatch):
    from quill.core.ai.approvals import UiThreadBridge
    from quill.core.ai.diff_review import build_diff_review
    from quill.ui import agent_task_host, ai_diff_review_dialog

    class Control:
        text = "first old last"
        selection = (6, 9)
        caret = 9

        def GetValue(self):
            return self.text

        def GetSelection(self):
            return self.selection

        def GetInsertionPoint(self):
            return self.caret

        def GetRange(self, start, end):
            return self.text[start:end]

        def GetLastPosition(self):
            return len(self.text)

    actor = Controller()
    posts = SimpleQueue()
    bridge = UiThreadBridge(posts.put)
    current = [Control()]
    captured = current[0]
    shown, writes, notes, outcomes = [], [], [], []
    mutate_during_dialog = [False]

    class Dialog:
        def __init__(self, _parent, **kwargs):
            self.apply = kwargs["on_apply"]

        def show_modal(self):
            shown.append(True)
            if mutate_during_dialog[0]:
                captured.text += " changed"
            self.apply("new")

    monkeypatch.setattr(ai_diff_review_dialog, "DiffReviewDialog", Dialog)
    monkeypatch.setattr(agent_task_host, "replace_as_one_undo", lambda *args: writes.append(args))
    host = agent_task_host.AgentTaskHost(
        bridge,
        control=lambda: current[0],
        parent=lambda: None,
        note=notes.append,
        run_command=lambda _command: None,
    )
    host.set_review_presenter(actor._present_document_review)
    review = build_diff_review("old", "new")

    def parked():
        worker = threading.Thread(target=lambda: outcomes.append(host.preview_diff(review)))
        worker.start()
        posts.get(timeout=5)()
        assert worker.is_alive()
        return worker, actor.pending.waiting()[0]

    worker, item = parked()
    current[0] = Control()  # identical content is not the same document
    actor.answer_pending(item)
    worker.join(5)
    assert outcomes == [False] and not shown and not writes
    current[0] = captured
    worker, item = parked()
    mutate_during_dialog[0] = True
    actor.answer_pending(item)
    worker.join(5)
    assert outcomes == [False, False] and len(shown) == 1 and not writes
    captured.text = "first old last"
    mutate_during_dialog[0] = False
    worker, item = parked()
    actor.answer_pending(item)
    worker.join(5)
    assert outcomes == [False, False, True]
    assert writes == [(captured, 6, 9, "new")]
    worker, item = parked()
    bridge.cancel()
    actor._pending_withdraw_all()
    actor._forget_questions()
    worker.join(5)
    actor.answer_pending(item)
    assert outcomes == [False, False, True, False] and len(shown) == 2


def test_refused_document_apply_does_not_announce_success():
    from quill.core.ai.diff_review import build_diff_review
    from quill.ui.ai_diff_review_dialog import DiffReviewDialog

    notes, statuses, closes = [], [], []
    dialog = SimpleNamespace(
        review=build_diff_review("old", "new"),
        hunk_list=SimpleNamespace(IsChecked=lambda _: True),
        _on_apply=lambda _: False,
        _announce=notes.append,
        status=SimpleNamespace(SetLabel=statuses.append),
        dialog=SimpleNamespace(EndModal=closes.append),
        _wx=SimpleNamespace(ID_CANCEL=1, ID_OK=2),
        applied=True,
    )
    DiffReviewDialog._on_apply_clicked(dialog, None)
    assert not dialog.applied and closes == [1]
    assert "no change was applied" in statuses[0] and "No change was applied" in notes[0]
