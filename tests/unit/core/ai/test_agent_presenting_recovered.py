"""Presenting masks source before derivatives; original model is never mutated."""

from dataclasses import replace

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.announce.message import Announcement, Channel, Severity
from quill.stability.redaction import redact_presenting_text


def test_named_tokens_pem_and_nonsecret_text():
    text = (
        "ordinary text\npassword='short secret remainder'\n"
        "-----BEGIN PRIVATE KEY-----\nprivate body\n-----END PRIVATE KEY-----\n"
        "More ordinary text\n"
    )
    result = redact_presenting_text(text)
    assert "ordinary text" in result and "More ordinary text" in result
    assert "short secret" not in result and "remainder" not in result
    assert "private body" not in result and "PRIVATE KEY" not in result
    assert "a key, hidden" in result
    assert redact_presenting_text("-----BEGIN PRIVATE KEY-----\nsecret fragment") == (
        "a key, hidden\na key, hidden"
    )


def test_record_masks_compacted_derivatives_and_keeps_real_model():
    token = "sk-proj-" + "abc" * 40
    model = ConversationModel()
    original = model.append(RecordKind.ANSWER, f"Secret {token}", speaker="AI")
    derived = replace(original, summary=token[:12], speech_text=token[:12], braille_text=token[:12])
    assert Presenting(False).record(derived) is derived
    masked = Presenting(True).record(derived)
    for value in (masked.full_text, masked.summary, masked.speech_text, masked.braille_text):
        assert token[:12] not in value
        assert "a key, hidden" in value
    assert masked.id == original.id
    assert model.record(original.id).full_text == original.full_text


def test_announcement_masks_all_sinks_and_quiets_only_routine_sound():
    token = "sk-proj-" + "abc" * 40
    message = Announcement(
        f"Key {token}",
        braille_text=token[:13],
        sound_event="notification",
        context={"untrusted": token},
        dedupe_key=token,
    )
    masked = Presenting(True).announcement(message)
    assert token[:13] not in masked.text and token[:13] not in masked.braille
    assert masked.context == {} and token not in masked.dedupe_key
    assert Channel.SOUND not in masked.channels and masked.sound_event == ""
    assert Presenting(False).announcement(message) is message
    warning = Presenting(True).announcement(replace(message, severity=Severity.ERROR))
    assert Channel.SPEECH in warning.channels and Channel.SOUND in warning.channels
    assert warning.severity is Severity.ERROR
