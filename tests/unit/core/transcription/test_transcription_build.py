"""Builders: cues into turns and paragraphs, back-channels, numbering, chapters."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from transcription_fixture import CHAPTERS, CUES, META

from quill.core.podcasts.chapters import PodcastChapter
from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription import (
    UNKNOWN_SPEAKER_ID,
    BuildOptions,
    Section,
    TranscriptDocument,
    TranscriptMeta,
    from_cues,
    from_paragraphs,
    with_sections_from_chapters,
)
from quill.core.transcription.build import is_back_channel_text
from quill.core.windows_dictation.file_transcribe import Paragraph as FileParagraph


def _cue(start: int, end: int, text: str, speaker: str = "") -> TranscriptCue:
    return TranscriptCue(start, end, text, speaker)


# -- merging ----------------------------------------------------------------


def test_consecutive_same_speaker_cues_merge_into_one_turn() -> None:
    doc = from_cues([
        _cue(0, 1000, "One.", "A"),
        _cue(1000, 2000, "Two.", "A"),
        _cue(2000, 3000, "Three.", "B"),
    ])
    assert len(doc.turns) == 2
    assert doc.turns[0].text == "One. Two."
    assert (doc.turns[0].start_ms, doc.turns[0].end_ms) == (0, 2000)
    assert doc.turns[1].text == "Three."


def test_a_speaker_returning_starts_a_new_turn() -> None:
    doc = from_cues(
        [_cue(0, 3000, "Hello there.", "A"), _cue(3000, 6000, "Hi, how are you?", "B"),
         _cue(6000, 9000, "Fine thanks.", "A")]
    )  # fmt: skip
    assert [doc.display_name(t.speaker_id) for t in doc.turns] == ["A", "B", "A"]
    assert doc.turns[0].speaker_id == doc.turns[2].speaker_id


def test_speaker_names_match_case_insensitively() -> None:
    doc = from_cues([_cue(0, 1, "One.", "Dana"), _cue(1, 2, "Two.", "DANA")])
    assert len(doc.turns) == 1
    assert doc.display_name(doc.turns[0].speaker_id) == "Dana"


def test_cue_text_is_tidied_and_empty_cues_skipped() -> None:
    doc = from_cues([_cue(0, 1, "  One\n  line.  ", "A"), _cue(1, 2, "   ", "A")])
    assert doc.turns[0].text == "One line."
    assert len(doc.turns[0].paragraphs) == 1


def test_cues_out_of_order_are_sorted() -> None:
    doc = from_cues([_cue(5000, 6000, "Second.", "A"), _cue(0, 1000, "First.", "A")])
    assert doc.turns[0].text == "First. Second."


def test_meta_and_sections_are_carried() -> None:
    doc = from_cues(CUES, META, sections=[Section("Only", 0, "manual")])
    assert doc.meta == META
    assert doc.sections == (Section("Only", 0, "manual"),)


# -- speaker numbering ------------------------------------------------------


def test_speakers_are_numbered_in_order_of_first_appearance() -> None:
    doc = from_cues(CUES)
    assert [(s.id, s.label, s.name) for s in doc.speakers.values()] == [
        ("s1", "Speaker 1", "Dana Lee"),
        ("s2", "Speaker 2", "Sam Ortiz"),
        ("s3", "Speaker 3", ""),
    ]


@pytest.mark.parametrize("raw", ["SPEAKER_2", "Speaker 7", "spk_0", "voice-3", "speaker 12"])
def test_generic_diarizer_names_are_not_kept_as_names(raw: str) -> None:
    doc = from_cues([_cue(0, 1, "Hello.", "Ana"), _cue(1, 2, "Hi.", raw)])
    second = doc.speaker(doc.turns[1].speaker_id)
    assert second.name == ""
    assert second.display_name == "Speaker 2"  # by appearance, not by the raw number


def test_cues_without_speakers_make_one_unknown_speaker() -> None:
    doc = from_cues([_cue(0, 1000, "One."), _cue(1000, 2000, "Two.")])
    assert doc.speakers == {}
    assert len(doc.turns) == 1
    assert doc.turns[0].speaker_id == UNKNOWN_SPEAKER_ID
    assert doc.display_name(UNKNOWN_SPEAKER_ID) == ""


def test_one_speaker() -> None:
    doc = from_cues([_cue(0, 1000, "Just me.", "Solo")])
    assert len(doc.speakers) == 1
    assert doc.turn_count == 1


# -- paragraphs -------------------------------------------------------------


def test_a_long_turn_breaks_at_a_pause_after_the_minimum() -> None:
    cues = [
        _cue(0, 15_000, "First.", "A"),
        _cue(17_000, 25_000, "Pause too early to break.", "A"),  # 17 s in, < 20 s minimum
        _cue(27_000, 30_000, "After a pause, past the minimum.", "A"),
        _cue(30_100, 31_000, "No pause.", "A"),
    ]
    doc = from_cues(cues)
    texts = [p.text for p in doc.turns[0].paragraphs]
    assert texts == [
        "First. Pause too early to break.",
        "After a pause, past the minimum. No pause.",
    ]
    assert doc.turns[0].paragraphs[1].start_ms == 27_000


def test_the_ceiling_breaks_a_turn_with_no_pauses() -> None:
    cues = [_cue(i * 10_000, (i + 1) * 10_000, f"Part {i}.", "A") for i in range(20)]
    doc = from_cues(cues)
    starts = [p.start_ms for p in doc.turns[0].paragraphs]
    assert starts == [0, 90_000, 180_000]
    assert all(p.end_ms - p.start_ms <= 90_000 for p in doc.turns[0].paragraphs)


def test_the_ceiling_is_configurable_and_zero_never_splits() -> None:
    cues = [_cue(i * 10_000, (i + 1) * 10_000, f"Part {i}.", "A") for i in range(20)]
    assert (
        len(from_cues(cues, options=BuildOptions(paragraph_ceiling_ms=30_000)).turns[0].paragraphs)
        == 7
    )
    assert (
        len(from_cues(cues, options=BuildOptions(paragraph_ceiling_ms=0)).turns[0].paragraphs) == 1
    )


def test_fixture_has_one_continuation_paragraph() -> None:
    doc = from_cues(CUES)
    sam = doc.turns[3]
    assert [p.text for p in sam.paragraphs] == [
        "Headings, every time. If the author used real headings, H takes you through.",
        "The second thing is paragraphs.",
    ]


def test_unknown_cue_ends_are_treated_as_their_starts() -> None:
    doc = from_cues([_cue(1000, 0, "No end.", "A"), _cue(2000, 2000, "Zero length.", "A")])
    turn = doc.turns[0]
    assert (turn.start_ms, turn.end_ms) == (1000, 2000)
    assert turn.paragraphs[0].end_ms == 2000


# -- back-channels ----------------------------------------------------------


@pytest.mark.parametrize(
    "text", ["Yeah.", "mm-hmm", "Mm-hmm, right.", "Uh-huh", "OK", "Right right", "I see."]
)
def test_back_channel_words(text: str) -> None:
    assert is_back_channel_text(text)


@pytest.mark.parametrize("text", ["", "Yeah, I think so too.", "No.", "Yeah yeah yeah yeah"])
def test_not_back_channels(text: str) -> None:
    assert not is_back_channel_text(text)


def _interrupted() -> list[TranscriptCue]:
    return [
        _cue(0, 5000, "So the first thing is headings.", "A"),
        _cue(5000, 5600, "Mm-hmm.", "B"),
        _cue(5600, 9000, "And the second is paragraphs.", "A"),
        _cue(9000, 12_000, "Can I ask something?", "B"),
    ]


def test_back_channel_folds_by_default() -> None:
    doc = from_cues(_interrupted())
    assert len(doc.turns) == 2
    first = doc.turns[0]
    assert first.text == "So the first thing is headings. And the second is paragraphs."
    aside = first.paragraphs[0].asides[0]
    assert (doc.display_name(aside.speaker_id), aside.text) == ("B", "Mm-hmm.")


def test_back_channel_keep_makes_its_own_turn() -> None:
    doc = from_cues(_interrupted(), options=BuildOptions(back_channels="keep"))
    assert [t.text for t in doc.turns] == [
        "So the first thing is headings.",
        "Mm-hmm.",
        "And the second is paragraphs.",
        "Can I ask something?",
    ]


def test_back_channel_drop_removes_it() -> None:
    doc = from_cues(_interrupted(), options=BuildOptions(back_channels="drop"))
    assert len(doc.turns) == 2
    assert doc.turns[0].paragraphs[0].asides == ()


def test_dropped_back_channel_speaker_is_not_numbered() -> None:
    cues = [_cue(0, 5000, "Talking.", "A"), _cue(5000, 5500, "Yeah.", "C"),
            _cue(5500, 9000, "Still talking.", "A"), _cue(9000, 9900, "More.", "B")]  # fmt: skip
    doc = from_cues(cues, options=BuildOptions(back_channels="drop"))
    assert [s.display_name for s in doc.speakers.values()] == ["A", "B"]
    assert doc.speaker(doc.turns[1].speaker_id).label == "Speaker 2"


def test_a_long_yeah_is_not_a_back_channel() -> None:
    cues = _interrupted()
    cues[1] = _cue(5000, 6500, "Mm-hmm.", "B")
    assert len(from_cues(cues).turns) == 4


def test_back_channel_threshold_is_configurable() -> None:
    cues = _interrupted()
    cues[1] = _cue(5000, 6500, "Mm-hmm.", "B")
    assert len(from_cues(cues, options=BuildOptions(back_channel_max_ms=2000)).turns) == 2


def test_yeah_that_takes_the_floor_is_a_turn() -> None:
    cues = [_cue(0, 5000, "Any questions?", "A"), _cue(5000, 5500, "Yeah.", "B"),
            _cue(5500, 9000, "What about braille?", "B")]  # fmt: skip
    doc = from_cues(cues)
    assert [t.text for t in doc.turns] == ["Any questions?", "Yeah. What about braille?"]


def test_yeah_with_unknown_duration_is_kept() -> None:
    cues = _interrupted()
    cues[1] = _cue(5000, 0, "Mm-hmm.", "B")
    assert len(from_cues(cues).turns) == 4


def test_first_cue_is_never_a_back_channel() -> None:
    doc = from_cues([_cue(0, 500, "Yeah.", "B"), _cue(500, 3000, "Go on.", "A")])
    assert [t.text for t in doc.turns] == ["Yeah.", "Go on."]


def test_invalid_back_channel_choice() -> None:
    with pytest.raises(ValueError):
        BuildOptions(back_channels="sometimes")


# -- empty ------------------------------------------------------------------


def test_empty_cues_make_an_empty_document() -> None:
    doc = from_cues([])
    assert doc == TranscriptDocument()


# -- from_paragraphs --------------------------------------------------------


def test_from_paragraphs_one_unlabelled_turn_each() -> None:
    paragraphs = [FileParagraph(0.0, "Hello."), FileParagraph(12.5, "  Second\nparagraph. "),
                  FileParagraph(30.0, "   ")]  # fmt: skip
    doc = from_paragraphs(paragraphs, TranscriptMeta(duration_ms=40_000))
    assert doc.speakers == {}
    assert [(t.start_ms, t.end_ms, t.text) for t in doc.turns] == [
        (0, 12_500, "Hello."),
        (12_500, 40_000, "Second paragraph."),
    ]
    assert all(t.speaker_id == UNKNOWN_SPEAKER_ID for t in doc.turns)


def test_from_paragraphs_unknown_duration() -> None:
    doc = from_paragraphs([FileParagraph(3.0, "Only.")])
    assert (doc.turns[0].start_ms, doc.turns[0].end_ms) == (3000, 3000)


def test_from_paragraphs_empty() -> None:
    assert from_paragraphs([]).turns == ()


# -- chapters ---------------------------------------------------------------


def test_sections_from_cast_chapters() -> None:
    doc = with_sections_from_chapters(from_cues(CUES), CHAPTERS)
    assert doc.sections == (
        Section("Welcome", 0, "chapter"),
        Section("Long documents", 222_000, "chapter"),
        Section("Listener questions", 1_865_000, "chapter"),
    )


def test_chapters_replace_sections_sort_and_name_untitled_ones() -> None:
    doc = from_cues(CUES, sections=[Section("Old", 0, "ai")])
    chapters = [
        PodcastChapter(start_ms=60_000, title="  "),
        PodcastChapter(start_ms=0, title="Start"),
    ]
    doc = with_sections_from_chapters(doc, chapters)
    assert [(s.title, s.start_ms) for s in doc.sections] == [("Start", 0), ("Chapter 2", 60_000)]


def test_any_chapter_shaped_object_works() -> None:
    @dataclass
    class Row:
        start_ms: int
        title: str

    doc = with_sections_from_chapters(TranscriptDocument(), [Row(5, "Five")])
    assert doc.sections == (Section("Five", 5, "chapter"),)


def test_no_chapters_clears_sections() -> None:
    doc = from_cues(CUES, sections=[Section("Old", 0)])
    assert with_sections_from_chapters(doc, []).sections == ()
