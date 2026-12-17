"""TranscriptDocument: speakers, renaming, navigation helpers and JSON."""

from __future__ import annotations

import json

import pytest
from transcription_fixture import sample

from quill.core.transcription import (
    SCHEMA_VERSION,
    UNKNOWN_SPEAKER_ID,
    Aside,
    Paragraph,
    Section,
    Speaker,
    TranscriptDocument,
    TranscriptExtras,
    TranscriptFormatError,
    TranscriptMeta,
    Turn,
)
from quill.core.transcription.document import ORIGINS


def _turn(speaker: str, start: int, text: str = "words") -> Turn:
    return Turn(speaker, start, start + 1000, (Paragraph(start, start + 1000, text),))


def _doc(*speakers: str) -> TranscriptDocument:
    """Turns by *speakers*, one second apart, starting at zero."""
    turns = tuple(_turn(s, i * 1000) for i, s in enumerate(speakers))
    known = {s: Speaker(s, label=f"Speaker {s}") for s in speakers if s}
    return TranscriptDocument(speakers=known, turns=turns)


# -- speakers ---------------------------------------------------------------


def test_display_name_is_the_name_when_set_else_the_label() -> None:
    assert Speaker("s1", label="Speaker 1").display_name == "Speaker 1"
    assert Speaker("s1", label="Speaker 1", name="Dana Lee").display_name == "Dana Lee"
    assert Speaker("s1", label="Speaker 1", name="   ").display_name == "Speaker 1"


def test_default_label_is_speaker_1() -> None:
    assert Speaker("s1").label == "Speaker 1"


def test_described_adds_the_role() -> None:
    assert Speaker("s1", name="Dana Lee", role="host").described == "Dana Lee, host"
    assert Speaker("s3", label="Speaker 3").described == "Speaker 3"


def test_unknown_speaker_has_no_label() -> None:
    doc = TranscriptDocument(turns=(_turn(UNKNOWN_SPEAKER_ID, 0),))
    assert doc.display_name(UNKNOWN_SPEAKER_ID) == ""
    assert doc.speaker("nobody").display_name == ""


def test_rename_returns_a_new_document_and_leaves_the_old_one() -> None:
    doc = sample()
    renamed = doc.rename_speaker("s3", "Alex Kim", role="caller")
    assert renamed is not doc
    assert renamed.display_name("s3") == "Alex Kim"
    assert renamed.speaker("s3").role == "caller"
    assert renamed.speaker("s3").label == "Speaker 3"
    assert doc.display_name("s3") == "Speaker 3"


def test_rename_keeps_the_role_unless_given_and_empty_name_restores_label() -> None:
    doc = sample()
    renamed = doc.rename_speaker("s1", "Dana L.")
    assert renamed.speaker("s1").role == "host"
    assert renamed.rename_speaker("s1", "").display_name("s1") == "Speaker 1"


def test_rename_unknown_speaker_raises() -> None:
    with pytest.raises(KeyError):
        sample().rename_speaker("s99", "Nobody")


def test_speakers_mapping_is_read_only() -> None:
    doc = sample()
    with pytest.raises(TypeError):
        doc.speakers["s9"] = Speaker("s9")  # type: ignore[index]


def test_sections_are_kept_in_time_order() -> None:
    doc = TranscriptDocument(sections=(Section("B", 500), Section("A", 0)))
    assert [s.title for s in doc.sections] == ["A", "B"]


def test_origins_are_the_four_from_the_plan() -> None:
    assert ORIGINS == ("chapter", "ai", "manual", "interval")


# -- sections and turns by time ---------------------------------------------


def test_section_at_a_time() -> None:
    doc = sample()
    assert doc.section_at(0) is not None and doc.section_at(0).title == "Welcome"  # type: ignore[union-attr]
    assert doc.section_index_at(221_999) == 0
    assert doc.section_index_at(222_000) == 1
    assert doc.section_index_at(10**9) == 2


def test_section_at_before_the_first_section_and_with_none() -> None:
    doc = TranscriptDocument(sections=(Section("Later", 60_000),))
    assert doc.section_at(1000) is None
    assert TranscriptDocument().section_index_at(0) is None


def test_turn_at_a_time() -> None:
    doc = sample()
    assert doc.turn_count == 6
    assert doc.turn_index_at(0) == 0
    assert doc.turn_index_at(10_000) == 1
    assert doc.turn_index_at(150_000) == 1  # in the gap: the turn that last started
    assert doc.turn_index_at(250_000) == 3
    turn = doc.turn_at(280_000)
    assert turn is not None and doc.display_name(turn.speaker_id) == "Sam Ortiz"


def test_turn_at_before_the_first_turn_is_the_first() -> None:
    doc = TranscriptDocument(turns=(_turn("a", 5000),))
    assert doc.turn_index_at(0) == 0


def test_turn_at_in_an_empty_transcript_is_none() -> None:
    assert TranscriptDocument().turn_index_at(0) is None
    assert TranscriptDocument().turn_at(0) is None
    assert TranscriptDocument().turn_count == 0


def test_turn_index_of_a_turn() -> None:
    doc = sample()
    assert doc.turn_index(doc.turns[4]) == 4
    with pytest.raises(ValueError):
        doc.turn_index(_turn("zz", 1))


def test_turns_in_section() -> None:
    doc = sample()
    assert list(doc.turns_in_section(0)) == [0, 1]
    assert list(doc.turns_in_section(1)) == [2, 3, 4]
    assert list(doc.turns_in_section(2)) == [5]


def test_turns_in_an_empty_section() -> None:
    doc = TranscriptDocument(sections=(Section("A", 0), Section("B", 10)), turns=(_turn("a", 20),))
    assert list(doc.turns_in_section(0)) == []


# -- speaker movement -------------------------------------------------------


def test_next_and_previous_speaker_change() -> None:
    doc = _doc("a", "a", "b", "b", "c")
    assert doc.next_speaker_change(0) == 2
    assert doc.next_speaker_change(2) == 4
    assert doc.next_speaker_change(4) is None
    # Back to the start of the previous speaker's stretch.
    assert doc.previous_speaker_change(4) == 2
    assert doc.previous_speaker_change(3) == 0
    assert doc.previous_speaker_change(1) is None


def test_same_speaker_next_and_previous_turn() -> None:
    doc = _doc("a", "b", "c", "b", "a")
    assert doc.next_turn_by_same_speaker(1) == 3
    assert doc.next_turn_by_same_speaker(3) is None
    assert doc.previous_turn_by_same_speaker(4) == 0
    assert doc.previous_turn_by_same_speaker(0) is None


def test_movement_from_an_invalid_index_is_none() -> None:
    doc = _doc("a", "b")
    for move in (
        doc.next_speaker_change,
        doc.previous_speaker_change,
        doc.next_turn_by_same_speaker,
        doc.previous_turn_by_same_speaker,
    ):
        assert move(-1) is None
        assert move(2) is None
    assert TranscriptDocument().next_speaker_change(0) is None


def test_one_speaker_has_no_speaker_change() -> None:
    doc = _doc("a", "a", "a")
    assert doc.next_speaker_change(0) is None
    assert doc.previous_speaker_change(2) is None
    assert doc.next_turn_by_same_speaker(0) == 1


def test_turn_text_joins_paragraphs() -> None:
    turn = Turn("a", 0, 10, (Paragraph(0, 5, "One."), Paragraph(5, 10, "Two.")))
    assert turn.text == "One. Two."


# -- JSON -------------------------------------------------------------------


def test_json_round_trip_of_the_fixture() -> None:
    doc = sample()
    text = doc.to_json()
    assert json.loads(text)["schema"] == SCHEMA_VERSION
    assert TranscriptDocument.from_json(text) == doc


def test_json_round_trip_keeps_asides_unknown_duration_and_every_field() -> None:
    doc = TranscriptDocument(
        meta=TranscriptMeta(title="T", duration_ms=None, automatic=True, language="es-ES"),
        speakers={"s1": Speaker("s1", "Speaker 1", "Ana", "host")},
        sections=(Section("Intro", 0, "ai"),),
        turns=(
            Turn(
                "s1",
                0,
                9,
                (Paragraph(0, 9, "Hola.", (Aside("s2", 3, 4, "Sí."),)),),
            ),
        ),
        extras=TranscriptExtras("Sum", ("a",), ("h",), ("k1", "k2")),
    )
    again = TranscriptDocument.from_json(doc.to_json())
    assert again == doc
    assert again.meta.duration_ms is None
    assert again.turns[0].paragraphs[0].asides[0].text == "Sí."


def test_json_round_trip_of_an_empty_document() -> None:
    assert TranscriptDocument.from_json(TranscriptDocument().to_json()) == TranscriptDocument()


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        '{"schema": 999}',
        '{"schema": 1}',
        '{"schema": 1, "meta": {}, "speakers": [], "sections": [], "turns": [{"speaker_id": 3}]}',
        '{"schema": 1, "meta": {"title": 5}, "speakers": [], "sections": [], "turns": []}',
        '{"schema": 1, "meta": {}, "speakers": [], "sections": [{"title": "x", "start_ms": true}],'
        ' "turns": []}',
    ],
)
def test_damaged_or_foreign_cache_raises_a_coded_error(text: str) -> None:
    with pytest.raises(TranscriptFormatError) as caught:
        TranscriptDocument.from_json(text)
    assert "QUILL-TRANSCRIPTION-DOCUMENT-FORMAT" in str(caught.value)
