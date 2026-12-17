"""Giving words to a diarizer's voices by overlap: the one shared rule."""

from __future__ import annotations

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription import (
    Paragraph,
    TranscriptDocument,
    TranscriptMeta,
    Turn,
    assign_speakers,
    cues_with_speakers,
    from_cues,
    from_paragraphs,
    speaker_numbers,
)
from quill.core.transcription.speakers import as_voice_spans
from quill.core.windows_dictation import post_passes
from quill.core.windows_dictation.file_transcribe import Paragraph as FileParagraph

VOICES = [(0.0, 3.6, 7), (3.6, 9.0, 4), (9.0, 12.0, 7)]


def test_speaker_numbers_by_overlap_and_first_appearance() -> None:
    spans = [(0.0, 3.5), (3.8, 8.0), (9.5, 11.0), (20.0, 21.0)]
    assert speaker_numbers(spans, VOICES) == [1, 2, 1, None]


def test_ties_go_to_the_voice_heard_first() -> None:
    voices = [(0.0, 2.0, 5), (2.0, 4.0, 9)]
    assert speaker_numbers([(1.0, 3.0)], voices) == [1]


def test_unsorted_voices_are_numbered_by_time() -> None:
    voices = [(5.0, 6.0, 0), (0.0, 1.0, 1)]
    assert speaker_numbers([(0.0, 1.0), (5.0, 6.0)], voices) == [1, 2]


def test_no_voices() -> None:
    assert speaker_numbers([(0.0, 1.0)], []) == [None]


def test_label_spans_keeps_its_old_behaviour() -> None:
    turns = [post_passes.Turn(s, e, k) for s, e, k in VOICES]
    labels = post_passes.label_spans([(0.0, 3.5), (3.8, 8.0), (9.5, 11.0), (20.0, 21.0)], turns)
    assert labels == ["Speaker 1", "Speaker 2", "Speaker 1", ""]


def test_as_voice_spans_reads_post_passes_turns() -> None:
    assert as_voice_spans([post_passes.Turn(0.0, 1.0, 3)]) == [(0.0, 1.0, 3)]


def test_cues_with_speakers() -> None:
    cues = [
        TranscriptCue(0, 3000, "Hello."),
        TranscriptCue(4000, 8000, "Hi there."),
        TranscriptCue(20_000, 21_000, "Nobody's voice.", "Kept"),
    ]
    labelled = cues_with_speakers(cues, VOICES)
    assert [c.speaker for c in labelled] == ["Speaker 1", "Speaker 2", "Kept"]
    doc = from_cues(labelled)
    assert [doc.display_name(t.speaker_id) for t in doc.turns] == ["Speaker 1", "Speaker 2", "Kept"]
    assert all(doc.speaker(t.speaker_id).name == "" for t in doc.turns[:2])


def test_assign_speakers_regroups_paragraphs_into_turns() -> None:
    doc = from_paragraphs(
        [FileParagraph(0.0, "One."), FileParagraph(1.0, "Two."),
         FileParagraph(4.0, "Three."), FileParagraph(9.5, "Four.")],
        TranscriptMeta(duration_ms=12_000),
    )  # fmt: skip
    result = assign_speakers(doc, VOICES)
    assert [(result.display_name(t.speaker_id), t.text) for t in result.turns] == [
        ("Speaker 1", "One. Two."),
        ("Speaker 2", "Three."),
        ("Speaker 1", "Four."),
    ]
    assert len(result.turns[0].paragraphs) == 2
    assert result.meta == doc.meta


def test_assign_speakers_numbers_by_transcript_order() -> None:
    doc = from_paragraphs(
        [FileParagraph(4.0, "First words."), FileParagraph(10.0, "Then.")],
        TranscriptMeta(duration_ms=12_000),
    )
    result = assign_speakers(doc, VOICES)
    # Voice 4 is the second voice heard overall but speaks first here.
    assert [result.display_name(t.speaker_id) for t in result.turns] == ["Speaker 1", "Speaker 2"]


def test_uncovered_paragraph_stays_with_the_speaker_before_it() -> None:
    doc = TranscriptDocument(
        turns=(
            Turn("", 0, 2000, (Paragraph(0, 2000, "Covered."),)),
            Turn("", 50_000, 51_000, (Paragraph(50_000, 51_000, "Uncovered."),)),
        )
    )
    result = assign_speakers(doc, VOICES)
    assert len(result.turns) == 1
    assert result.turns[0].text == "Covered. Uncovered."


def test_uncovered_first_paragraph_takes_the_first_known_speaker() -> None:
    doc = TranscriptDocument(
        turns=(
            Turn("", 50_000, 50_500, (Paragraph(50_000, 50_500, "Early."),)),
            Turn("", 60_000, 61_000, (Paragraph(60_000, 61_000, "Known."),)),
        )
    )
    result = assign_speakers(doc, [(59.0, 62.0, 2)])
    assert len(result.turns) == 1
    assert result.display_name(result.turns[0].speaker_id) == "Speaker 1"


def test_assign_speakers_with_nothing_to_do_returns_the_document() -> None:
    doc = from_paragraphs([FileParagraph(0.0, "One.")])
    assert assign_speakers(doc, []) is doc
    assert assign_speakers(TranscriptDocument(), VOICES) == TranscriptDocument()
    far = [(100.0, 101.0, 1)]
    assert assign_speakers(doc, far) is doc
