"""Protected projections never reuse unverified alternate fragments."""

from dataclasses import replace

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState
from quill.core.ai.presented_conversation import PresentedConversation, presented_reader

FRAGMENT = "isolated-opaque-secret-fragment"


def test_unchanged_canonical_answer_rebuilds_every_derivative():
    model = ConversationModel()
    source = model.append(
        RecordKind.ANSWER, "The ordinary answer is ready.", speaker="AI", classic_text=FRAGMENT
    )
    alternate = replace(source, summary=FRAGMENT, speech_text=FRAGMENT, braille_text=FRAGMENT)
    projected = Presenting(True).record(alternate)
    assert projected.full_text == source.full_text
    assert projected.summary == source.summary
    assert projected.speech_text == source.speech_text
    assert projected.braille_text == source.braille_text
    assert projected.classic_text == "AI: The ordinary answer is ready."
    assert FRAGMENT not in repr(projected)
    assert (
        projected.id,
        projected.turn,
        projected.state,
        projected.kind,
        projected.created_at,
    ) == (source.id, source.turn, source.state, source.kind, source.created_at)
    assert Presenting(False).record(alternate) is alternate
    assert model.record(source.id) is source


def test_actual_model_reader_and_foreign_ordinary_reader_remain_independent():
    model = ConversationModel()
    row = model.append(RecordKind.ANSWER, "Ordinary", speaker="AI", classic_text=FRAGMENT)
    safe = PresentedConversation(model, enabled=True)
    ordinary = presented_reader(model, enabled=False)
    foreign = ConversationModel()
    other = foreign.append(RecordKind.NOTE, "Other ordinary conversation", classic_text=FRAGMENT)
    assert ordinary is model
    assert safe.record(row.id).classic_text == "AI: Ordinary"
    assert FRAGMENT not in repr(safe.records)
    assert ordinary.record(row.id).classic_text == FRAGMENT
    assert foreign.record(other.id).classic_text == FRAGMENT
    assert safe.session.id == model.session.id
    assert not hasattr(safe, "append") and not hasattr(safe, "resolve_request")
    request = model.open_request(RecordKind.APPROVAL, "Read-only question")
    assert safe.record(request.id).state is RecordState.PENDING
    model.resolve_request(request.id, accepted=False)
    assert safe.record(request.id).state is RecordState.DECLINED
    assert model.record(row.id) is row


def test_missing_canonical_text_uses_generic_bounded_status_preserving_pending_and_visibility():
    model = ConversationModel()
    request = model.open_request(RecordKind.APPROVAL, "")
    unsafe = replace(request, summary=FRAGMENT, speech_text=FRAGMENT, braille_text=FRAGMENT)
    projected = Presenting(True).record(unsafe)
    assert projected.full_text == ""
    assert projected.id == request.id and projected.state is RecordState.PENDING
    assert projected.classic_text is None
    assert "hidden while presenting" in projected.summary
    assert "hidden while presenting" in projected.speech_text
    assert "hidden while presenting" in projected.braille_text
    assert FRAGMENT not in repr(projected)
    visible = Presenting(True).record(replace(unsafe, classic_text=FRAGMENT))
    assert visible.classic_text == "Approval details hidden while presenting."
    lengthy = model.append(RecordKind.NOTE, "Ordinary " * 100)
    safe = Presenting(True).record(lengthy)
    assert safe.full_text == lengthy.full_text and len(safe.summary) <= 240
    assert len(safe.braille_text) <= 120
