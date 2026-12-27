"""No live voices or audio devices are needed for the reply/turn policy."""

import pytest

from quill.core.ai.agent_voice_reply import (
    AgentVoiceChoices,
    LocalVoice,
    choose_local_voice,
    plan_agent_reply,
)
from quill.core.ai.agent_voice_turns import VoiceTurns, VoiceTurnState
from quill.core.announce.message import Channel
from quill.core.read_aloud import VoiceOption
from quill.core.settings import Settings


def test_agent_voice_off_keeps_screen_reader_and_never_cloud():
    settings = Settings(ai_voice_reply_mode="ai_voice")
    delivery = plan_agent_reply(
        "**Hello**",
        settings,
        AgentVoiceChoices(),
        {"sapi5": [VoiceOption("local", "Local")]},
        agent_engine="codex",
    )
    assert not delivery.reply.speaks and not delivery.reply.uses_cloud
    assert delivery.announcement and delivery.announcement.wants(Channel.SPEECH)
    assert settings.ai_voice_reply_mode == "ai_voice"


def test_role_engine_default_and_installed_fallback():
    available = {
        "sapi5": [VoiceOption("one", "One"), VoiceOption("missing", "Missing", installed=False)],
        "phonon": [VoiceOption("two", "Two")],
        "elevenlabs": [VoiceOption("cloud", "Cloud")],
    }
    one, two = LocalVoice("sapi5", "one"), LocalVoice("phonon", "two")
    choices = AgentVoiceChoices(
        True, one, {"codex": two}, {"reviewer": one, "other": LocalVoice("sapi5", "missing")}
    )
    assert choose_local_voice(choices, available, agent_engine="codex", role="reviewer") == one
    assert choose_local_voice(choices, available, agent_engine="codex", role="other") == two
    assert choose_local_voice(choices, available, agent_engine="copilot") == one
    assert choose_local_voice(AgentVoiceChoices(), available, agent_engine="x") == two
    assert (
        choose_local_voice(
            AgentVoiceChoices(), {"elevenlabs": available["elevenlabs"]}, agent_engine="x"
        )
        is None
    )


def test_local_reply_keeps_braille_without_double_speech():
    text = "# Heading\n\nA [link](https://example.invalid)\n\n```python\nprint(1)\n```"
    delivery = plan_agent_reply(
        text,
        Settings(),
        AgentVoiceChoices(enabled=True),
        {"sapi5": [VoiceOption("local", "Local")]},
        agent_engine="codex",
    )
    assert delivery.voice == LocalVoice("sapi5", "local")
    assert delivery.reply.speaks and not delivery.reply.uses_cloud
    assert "https://example.invalid" not in delivery.reply.spoken_text
    assert "Code block" in delivery.reply.spoken_text
    assert delivery.announcement and delivery.announcement.wants(Channel.BRAILLE)
    assert not delivery.announcement.wants(Channel.SPEECH)


def test_missing_local_voice_falls_back_to_screen_reader():
    delivery = plan_agent_reply(
        "Answer", Settings(), AgentVoiceChoices(enabled=True), {}, agent_engine="codex"
    )
    assert delivery.voice is None and delivery.reply.fallback_reason
    assert not delivery.reply.uses_cloud and not delivery.reply.speaks
    assert delivery.announcement and delivery.announcement.wants(Channel.SPEECH)


@pytest.mark.parametrize("seconds", [float("nan"), float("inf"), 0, 100])
def test_invalid_silence_threshold_refused(seconds):
    with pytest.raises(ValueError):
        VoiceTurns(seconds)


def test_silence_and_barge_in_do_not_reopen_capture_or_submit():
    turns = VoiceTurns()
    assert turns.start_listening() is None
    turns.enable()
    gen = turns.start_listening()
    assert gen is not None
    assert not turns.silence(gen, 10)
    turns.speech_heard(gen)
    assert not turns.silence(gen, 1.1)
    assert turns.silence(gen, 1.2)
    assert turns.state is VoiceTurnState.REVIEW
    assert turns.submitted()
    assert turns.begin_reply(gen)
    assert turns.hold()
    assert not turns.reply_done(gen)
    assert turns.state is VoiceTurnState.PAUSED
    assert turns.resume()
    assert turns.state is VoiceTurnState.READY
    turns.end()
    assert turns.start_listening() is None


def test_brief_and_recap_report_real_requests_and_redact_content():
    from quill.core.ai.agent_voice_brief import brief_models, recap_model
    from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session

    done = ConversationModel(Session(title="Completed"))
    done.start_turn("Repair secret")
    done.append(RecordKind.ANSWER, "Updated secret")
    done.finish("done")
    waiting = ConversationModel(Session(title="Review task"))
    waiting.start_turn("Review")
    waiting.open_request(RecordKind.APPROVAL, "Use secret?")

    def redact(text):
        return text.replace("secret", "hidden")

    brief = brief_models((done, waiting), redact=redact)
    assert brief.index("Review task") < brief.index("Completed")
    assert "Waiting for you: Use hidden?" in brief
    assert "secret" not in brief
    assert "What you asked: Repair hidden" in recap_model(done, redact=redact)


def test_recap_only_reports_actual_latest_turn_pending_and_undecided_changes():
    from quill.core.ai.agent_voice_brief import recap_model
    from quill.core.ai.conversation_model import (
        Change,
        ConversationModel,
        RecordKind,
        RecordState,
        Session,
    )

    model = ConversationModel(Session(title="Sample"))
    model.start_turn("First")
    model.append(RecordKind.FILE_CHANGE, "Old file", change=Change("old", "edit", ()))
    model.start_turn("Second")
    model.append(RecordKind.FILE_CHANGE, "New file", change=Change("new", "edit", ()))
    model.append(
        RecordKind.FILE_CHANGE, "Decided", change=Change("done", "edit", (), accepted=False)
    )
    request = model.append(RecordKind.APPROVAL, "Ask first", state=RecordState.PENDING)
    text = recap_model(model, redact=lambda value: value)
    assert "1 recorded file change decisions remain undecided." in text
    assert "1 recorded requests still need a decision." in text
    model.update(request.id, state=RecordState.DONE)
    assert "requests still need a decision" not in recap_model(model, redact=lambda value: value)
