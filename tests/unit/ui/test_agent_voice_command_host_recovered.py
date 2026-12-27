from types import SimpleNamespace

import pytest

from quill.core.ai.agent_look_preferences import LookPreference
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState, Session
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent
from quill.ui.agent_voice_command_host import dispatch_local_command


def test_local_commands_only_and_real_pending_guard():
    notes, selected, briefs = [], [], []
    model = ConversationModel(Session(title="Sample"))
    view = SimpleNamespace(
        model=model,
        window=SimpleNamespace(),
        look=LookPreference(),
        _panels={"changes": object(), "terminal": object()},
        _announce=notes.append,
        use=selected.append,
    )

    def command(intent):
        return dispatch_local_command(view, intent, brief=lambda: briefs.append(True))

    assert command(VoiceIntent(VoiceCommand.STATUS))
    assert "idle" in notes[-1].casefold()
    assert command(VoiceIntent(VoiceCommand.BRIEF_ME))
    assert briefs == [True]
    assert command(VoiceIntent(VoiceCommand.SWITCH_LOOK, "terminal"))
    assert selected == [LookPreference("terminal")]
    for unsafe in (
        VoiceCommand.SEND,
        VoiceCommand.STEER,
        VoiceCommand.APPROVE_ONCE,
        VoiceCommand.CONFIRM_REVIEWED,
        VoiceCommand.DENY,
        VoiceCommand.STOP,
        VoiceCommand.UNDO_TURN,
        VoiceCommand.CHANGE_WORDS,
    ):
        assert not command(VoiceIntent(unsafe))
    model.append(RecordKind.APPROVAL, "Pending action", state=RecordState.PENDING)
    assert not command(VoiceIntent(VoiceCommand.STATUS))
    assert not command(VoiceIntent(VoiceCommand.SWITCH_LOOK, "changes"))
    assert selected == [LookPreference("terminal")]


def test_stop_is_only_current_working_task_and_never_a_waiting_permission():
    from quill.core.ai.conversation_model import SessionState
    from quill.ui.agent_voice_command_host import command_aliases

    calls = []
    model = ConversationModel(Session(title="Task"))
    window = SimpleNamespace(_running=True, IsActive=lambda: True)
    view = SimpleNamespace(model=model, window=window, _panels={"changes": object()})
    window._views = view
    model.set_state(SessionState.WORKING)
    stop = VoiceIntent(VoiceCommand.STOP)
    assert VoiceCommand.STOP in command_aliases(view, stop_task=True, continuous=False)
    assert VoiceCommand.STOP not in command_aliases(view, stop_task=False, continuous=True)
    assert VoiceCommand.HOLD not in command_aliases(view, stop_task=True, continuous=False)
    assert dispatch_local_command(view, stop, brief=lambda: None, stop_task=lambda: calls.append(1))
    window._views = object()
    assert not dispatch_local_command(
        view, stop, brief=lambda: None, stop_task=lambda: calls.append(2)
    )
    window._views = view
    model.append(RecordKind.APPROVAL, "Waiting", state=RecordState.PENDING)
    assert not dispatch_local_command(
        view, stop, brief=lambda: None, stop_task=lambda: calls.append(3)
    )
    assert calls == [1]


def test_next_question_is_exact_read_only_pending_record(monkeypatch):
    from quill.ui import ai_conversation_tools

    model = ConversationModel(Session(title="Task"))
    first = model.append(
        RecordKind.APPROVAL, "Review the proposed change.", state=RecordState.PENDING
    )
    seen = []
    view = SimpleNamespace(model=model, window=object(), _announce=seen.append)
    monkeypatch.setattr(
        ai_conversation_tools,
        "read_message_as_text",
        lambda window, message: seen.append((window, message)),
    )
    intent = VoiceIntent(VoiceCommand.NEXT_QUESTION)
    assert not dispatch_local_command(view, intent, brief=lambda: None)
    assert dispatch_local_command(view, intent, brief=lambda: None, expected_pending=first)
    assert seen[-1][0] is view.window
    assert model.record(first.id).state is RecordState.PENDING
    model.update(first.id, state=RecordState.DONE)
    second = model.append(RecordKind.QUESTION, "Another question", state=RecordState.PENDING)
    assert not dispatch_local_command(view, intent, brief=lambda: None, expected_pending=first)
    assert dispatch_local_command(view, intent, brief=lambda: None, expected_pending=second)


def test_pending_voice_review_requires_exact_target_and_captured_turn():
    from quill.core.ai.voice_capture import CaptureResult, CaptureRoute, ComposerTarget
    from quill.ui.agent_voice_command_host import command_context_current, finish_pending_review

    pending, identity = object(), object()
    expected = ComposerTarget(identity, 2, pending)
    calls = []
    panel = SimpleNamespace(
        _expected=expected,
        _result=None,
        _target=SimpleNamespace(target=lambda: expected),
        _command_context=1,
        command_context=lambda: 1,
        command=lambda intent: calls.append(intent) or True,
        _status=lambda _: None,
    )
    result = CaptureResult(
        CaptureRoute.COMMAND, "next question", VoiceIntent(VoiceCommand.NEXT_QUESTION)
    )
    panel.command_context = lambda: 2
    assert not command_context_current(panel)
    assert finish_pending_review(panel, result)
    assert not calls and panel._result.route is CaptureRoute.REVIEW
    panel.command_context = lambda: 1
    assert finish_pending_review(panel, result)
    assert len(calls) == 1 and panel._expected is None


@pytest.mark.parametrize("phrase", ["yes", "yes, allow that once", "yes, do it", "no"])
@pytest.mark.parametrize("same_target", [True, False])
def test_actual_pending_voice_review_never_answers_native_request(phrase, same_target):
    from quill.core.ai.voice_capture import CaptureRoute, ComposerTarget, VoiceCapture
    from quill.ui.agent_voice_command_host import finish_pending_review

    model = ConversationModel()
    pending = model.open_request(RecordKind.APPROVAL, "Actual waiting record")
    identity = object()
    target = ComposerTarget(identity, 1, pending)
    capture = VoiceCapture()
    generation = capture.start(target, voice_mode=True, send_on_release=True)
    assert generation is not None and capture.finish(generation, released=True)
    actual = target if same_target else ComposerTarget(identity, 2, pending)
    result = capture.final(generation, phrase, target=actual)
    assert result is not None and result.route is CaptureRoute.REVIEW
    commands, notes = [], []
    panel = SimpleNamespace(
        _expected=target,
        _result=None,
        _target=SimpleNamespace(target=lambda: actual),
        _command_context=1,
        command_context=lambda: 1,
        command=lambda intent: commands.append(intent) or True,
        _status=notes.append,
    )
    assert finish_pending_review(panel, result)
    assert panel._result.route is CaptureRoute.REVIEW and not commands
    assert model.record(pending.id).state is RecordState.PENDING
    assert notes == ["Waiting request unchanged. Use the keyboard to answer it."]
