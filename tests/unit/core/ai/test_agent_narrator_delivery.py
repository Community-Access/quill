"""The local narrator is not a provider reply or a permission voice."""

from quill.core.ai.agent_voice_scope import (
    AGENT_ANSWER_ROLE,
    LOCAL_NARRATOR_ROLE,
    VoiceScope,
    deliver_narration,
    set_voice_choice,
    voice_choice,
)


def test_narrator_override_is_independent_and_explicit() -> None:
    agent = VoiceScope("by_role", AGENT_ANSWER_ROLE)
    narrator = VoiceScope("by_role", LOCAL_NARRATOR_ROLE)
    connection = VoiceScope("by_engine", "codex")
    raw = set_voice_choice("{}", agent, {"engine": "sapi5", "voice_id": "agent"})
    raw = set_voice_choice(raw, connection, {"engine": "phonon", "voice_id": "engine"})
    assert voice_choice(raw, narrator) is None
    raw = set_voice_choice(raw, narrator, {"engine": "kokoro", "voice_id": "narrator"})
    assert voice_choice(raw, agent)["voice_id"] == "agent"
    assert voice_choice(raw, narrator)["voice_id"] == "narrator"
    assert voice_choice(raw, connection)["voice_id"] == "engine"
    raw = set_voice_choice(raw, narrator, None)
    assert voice_choice(raw, narrator) is None
    assert voice_choice(raw, agent)["voice_id"] == "agent"
    assert voice_choice(raw, connection)["voice_id"] == "engine"


def test_unstarted_narrator_is_not_mistaken_for_delivery() -> None:
    spoken: list[str] = []
    assert not deliver_narration(lambda fallback: False, spoken.append)
    assert spoken == []
    assert deliver_narration(lambda fallback: True, spoken.append)
    assert spoken == []

    def fallback_only(fallback):
        fallback("Local brief")
        fallback("Duplicate")
        return False

    assert deliver_narration(fallback_only, spoken.append)
    assert spoken == ["Local brief"]


def test_local_recap_preserves_latest_turn_details_without_consuming_brief() -> None:
    from quill.core.ai.agent_voice_brief import BriefCursor, recap_model
    from quill.core.ai.conversation_model import Change, ConversationModel, RecordKind

    model = ConversationModel()
    model.start_turn("Earlier instruction")
    model.append(RecordKind.FILE_CHANGE, "Old unresolved", change=Change("old", "edit", ()))
    model.start_turn("Current instruction")
    model.append(RecordKind.FILE_CHANGE, "New unresolved", change=Change("new", "edit", ()))
    model.open_request(RecordKind.QUESTION, "Which path?")
    recap = recap_model(model, redact=str)
    assert "Current instruction" in recap
    assert "Earlier instruction" not in recap
    assert "1 recorded file change decisions remain undecided." in recap
    assert "1 recorded requests still need a decision." in recap
    cursor = BriefCursor()
    assert "Which path?" in cursor.prepare([model], redact=str).text
