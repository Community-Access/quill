from dataclasses import replace

import pytest

from quill.core.transcription import Aside, Paragraph, Speaker, TranscriptDocument, Turn, render
from quill.core.transcription.edit import (
    SpeakerEditError,
    merge_speakers,
    reassign_turn,
    rename_speaker,
    speaker_summary,
)

DOC = TranscriptDocument(
    speakers={"b": Speaker("b", "Speaker 2", "Jo"), "a": Speaker("a", "Speaker 1")},
    turns=tuple(
        Turn(w, i * 2000, i * 2000 + 1000, (Paragraph(i * 2000, i * 2000 + 1000, t),))
        for i, (w, t) in enumerate([("a", "First."), ("b", "Second."), ("a", "Third.")])
    ),
)


def test_rename():
    named = rename_speaker(DOC, "a", " Nia ")
    assert named is not DOC and DOC.display_name("a") == "Speaker 1"
    assert named.display_name("a") == "Nia"
    assert rename_speaker(named, "a", "Nia") == named
    assert rename_speaker(named, "a", " ") == DOC
    for fmt in ("md", "txt"):
        assert "Nia" in render(named, fmt)
    with pytest.raises(SpeakerEditError, match="Merge"):
        rename_speaker(named, "b", " nIA ")


def test_merge_and_save():
    merged = merge_speakers(rename_speaker(DOC, "a", "Nia"), "a", "b")
    assert merged == TranscriptDocument.from_json(merged.to_json())
    assert merged == TranscriptDocument.from_dict(merged.to_dict())
    assert list(merged.speakers) == ["a"]
    (turn,) = merged.turns
    assert (turn.start_ms, turn.end_ms) == (0, 5000)
    assert turn.paragraphs == tuple(t.paragraphs[0] for t in DOC.turns)
    assert turn.text == "First. Second. Third."
    assert speaker_summary(merged) == [("Nia", 1, 3000)]
    assert speaker_summary(DOC) == [("Speaker 1", 2, 2000), ("Jo", 1, 1000)]


def test_asides_and_reassign():
    first = DOC.turns[0]
    p = replace(first.paragraphs[0], asides=(Aside("b", 100, 150, "Hmm"),))
    doc = replace(DOC, turns=(replace(first, paragraphs=(p,)), *DOC.turns[1:]))
    assert speaker_summary(doc)[1].speaking_ms == 1050
    merged = merge_speakers(doc, "a", "b")
    assert merged.turns[0].paragraphs[0].asides[0].speaker_id == "a"
    edited = reassign_turn(doc, 1, "a")
    assert edited.turn_count == 1 and "b" in edited.speakers
    assert edited.turns[0].paragraphs[0] == p
    assert reassign_turn(doc, 0, "a") == doc
    assert speaker_summary(TranscriptDocument()) == []


@pytest.mark.parametrize(
    ("op", "args"),
    [
        (merge_speakers, ("a", "a")),
        (merge_speakers, ("a", "x")),
        (rename_speaker, ("x", "Hi")),
        (reassign_turn, (-1, "a")),
        (reassign_turn, (3, "a")),
        (reassign_turn, (1, "x")),
    ],
)
def test_errors(op, args):
    with pytest.raises(SpeakerEditError):
        op(DOC, *args)
