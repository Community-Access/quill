from types import SimpleNamespace

import pytest

from quill.core.ai.agent_voice_conversation import LocalVoiceConversation
from quill.core.ai.agent_voice_turns import VoiceTurnState
from quill.core.ai.conversation_model import RecordKind, RecordState, SessionState
from quill.core.ai.hosted_chat import Conversation
from quill.core.ai.voice_capture import CaptureResult, CaptureRoute
from quill.core.ai.voice_commands import VoiceCommand, VoiceIntent


def rig(silence_seconds=1.2):
    chat = Conversation()
    state = SimpleNamespace(
        chat=chat,
        idle=True,
        scope=object(),
        listen=[],
        finish=[],
        cancel=[],
        sent=[],
        played=[],
        stopped=[],
        notes=[],
    )

    def capture(seconds, callback):
        state.listen.append((seconds, callback))
        return True

    def submit(text):
        state.sent.append(text)
        state.chat.model.set_state(SessionState.WORKING)
        return True

    def play(text, finished):
        state.played.append((text, finished))
        return True

    scope = state.scope
    state.loop = LocalVoiceConversation(
        model=lambda: state.chat.model,
        idle=lambda: state.idle,
        capture=capture,
        finish_capture=lambda: state.finish.append(True) or True,
        cancel_capture=lambda: state.cancel.append(True),
        submit=submit,
        play=play,
        stop_playback=lambda: state.stopped.append(True),
        report=state.notes.append,
        silence_seconds=silence_seconds,
        context_current=lambda: state.scope is scope,
    )
    return state


def dictate(state, text):
    state.listen[-1][1]()
    assert state.loop.turns.state is VoiceTurnState.REVIEW
    return state.loop.captured(
        CaptureResult(CaptureRoute.DRAFT, text, VoiceIntent(VoiceCommand.DICTATE, text)),
        unchanged=True,
    )


def complete(state, text, answer):
    state.chat.add("user", text)
    state.chat.add("assistant", answer)
    state.chat.model.set_state(SessionState.DONE)


def test_explicit_silence_submission_rearms_only_after_correlated_complete_playback():
    s = rig()
    assert not s.listen
    assert s.loop.start()
    assert s.listen[0][0] == 1.2
    assert dictate(s, "What is snow?")
    assert s.sent == ["What is snow?"] and len(s.listen) == 1
    complete(s, "What is snow?", "Frozen water.")
    assert s.loop.reply("Frozen water.")
    assert s.loop.turns.state is VoiceTurnState.SPEAKING
    assert len(s.listen) == 1
    s.played[-1][1](True)
    assert len(s.listen) == 2 and s.loop.turns.state is VoiceTurnState.LISTENING
    assert dictate(s, "Tell me more")
    complete(s, "Tell me more", "It forms crystals.")
    assert s.loop.reply("It forms crystals.")
    stale = s.played[-1][1]
    s.loop.end()
    stale(True)
    assert len(s.listen) == 2 and not s.loop.active


def test_unrelated_or_replaced_turn_and_pending_never_rearm():
    s = rig()
    assert s.loop.start() and dictate(s, "Question")
    complete(s, "Another", "Answer")
    assert not s.loop.reply("Answer")
    assert s.loop.turns.state is VoiceTurnState.PAUSED and not s.played
    assert s.loop.resume()
    assert dictate(s, "Next")
    s.chat = Conversation()
    s.loop.model_changed()
    assert s.loop.turns.state is VoiceTurnState.PAUSED
    assert not s.loop.resume()
    s.loop.end()
    assert s.loop.start()  # explicit fresh conversation, not stale resume
    s.chat.model.append(RecordKind.APPROVAL, "pending", state=RecordState.PENDING)
    s.loop.model_changed()
    assert s.loop.turns.state is VoiceTurnState.PAUSED
    assert s.sent == ["Question", "Next"]


def test_approval_or_send_command_and_stale_draft_are_never_auto_submitted():
    s = rig()
    for text, command in (
        ("send", VoiceCommand.SEND),
        ("yes do it", VoiceCommand.CONFIRM_REVIEWED),
    ):
        assert s.loop.start() if not s.loop.active else s.loop.resume()
        s.listen[-1][1]()
        result = CaptureResult(CaptureRoute.REVIEW, text, VoiceIntent(command))
        assert not s.loop.captured(result, unchanged=True)
        assert s.loop.turns.state is VoiceTurnState.PAUSED
    assert s.loop.resume()
    s.listen[-1][1]()
    assert not s.loop.captured(
        CaptureResult(CaptureRoute.DRAFT, "new", VoiceIntent(VoiceCommand.DICTATE, "new")),
        unchanged=False,
    )
    assert not s.sent


def test_playback_failure_and_nonempty_draft_stop_loop():
    s = rig()
    assert s.loop.start() and dictate(s, "First")
    complete(s, "First", "Answer")
    assert s.loop.reply("Answer")
    s.played[-1][1](False)
    assert s.loop.turns.state is VoiceTurnState.PAUSED and len(s.listen) == 1
    s.idle = False
    assert not s.loop.resume()


def test_nondefault_pause_hold_and_go_on_never_rearm_inactive_microphone():
    state = rig(2.7)
    assert not state.listen
    assert state.loop.start() and state.listen[-1][0] == 2.7
    stale_endpoint = state.listen[-1][1]
    # A key/manual stop works independently of the selected silence.
    assert state.loop.finish_now()
    assert state.loop.captured(
        CaptureResult(CaptureRoute.COMMAND, "Hold on", VoiceIntent(VoiceCommand.HOLD)),
        unchanged=True,
    )
    assert state.loop.turns.state is VoiceTurnState.PAUSED
    stale_endpoint()
    assert len(state.listen) == 1 and not state.sent
    # A late transcript "Go on" cannot restart a paused listener.
    resume = CaptureResult(CaptureRoute.COMMAND, "Go on", VoiceIntent(VoiceCommand.RESUME))
    assert not state.loop.captured(resume, unchanged=True)
    assert len(state.listen) == 1
    assert state.loop.resume()  # explicit key/menu action
    assert state.listen[-1][0] == 2.7
    state.listen[-1][1]()
    assert not state.loop.captured(resume, unchanged=True)
    assert state.loop.turns.state is VoiceTurnState.PAUSED
    assert len(state.listen) == 2 and not state.sent


@pytest.mark.parametrize("phase", ["listening", "review", "waiting", "speaking", "paused"])
@pytest.mark.parametrize("changed", ["scope", "model"])
def test_replaced_consent_never_submits_or_rearms(phase, changed):
    state = rig()
    assert state.loop.start()
    if phase == "review":
        assert state.loop.finish_now()
    elif phase in ("waiting", "speaking"):
        assert dictate(state, "Original question")
        if phase == "speaking":
            complete(state, "Original question", "Original answer")
            assert state.loop.reply("Original answer")
    elif phase == "paused":
        state.loop.pause()
    before_scope, before_chat = state.scope, state.chat
    if changed == "scope":
        state.scope = object()
    else:
        state.chat = Conversation()
    if phase == "listening":
        state.listen[-1][1]()
        assert not state.finish
    elif phase == "review":
        result = CaptureResult(
            CaptureRoute.DRAFT,
            "Recognized text",
            VoiceIntent(VoiceCommand.DICTATE, "Recognized text"),
        )
        assert not state.loop.captured(result, unchanged=True)
    elif phase == "waiting":
        assert not state.loop.reply("Another answer")
    elif phase == "speaking":
        state.played[-1][1](True)
    assert state.loop.turns.state is VoiceTurnState.PAUSED
    assert not state.loop.resume()
    state.scope, state.chat = before_scope, before_chat
    assert not state.loop.resume()  # observed invalidation is irreversible for this lease
    assert len(state.listen) == 1
    assert state.sent == (["Original question"] if phase in ("waiting", "speaking") else [])
    state.loop.end()
    assert not state.loop.active


def test_late_playback_cannot_rearm_after_another_turn_in_same_model():
    state = rig()
    assert state.loop.start() and dictate(state, "First question")
    complete(state, "First question", "First answer")
    assert state.loop.reply("First answer")
    complete(state, "New question", "New answer")
    state.played[-1][1](True)
    assert state.loop.turns.state is VoiceTurnState.PAUSED
    assert len(state.listen) == 1


def test_explicit_stop_during_playback_ignores_late_completion_until_resume():
    state = rig()
    assert state.loop.start() and dictate(state, "First")
    complete(state, "First", "Answer")
    assert state.loop.reply("Answer")
    callback = state.played[-1][1]
    assert len(state.listen) == 1
    state.loop.pause()
    assert state.stopped
    callback(True)
    assert len(state.listen) == 1
    assert state.loop.resume()
    assert len(state.listen) == 2
