from types import SimpleNamespace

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
