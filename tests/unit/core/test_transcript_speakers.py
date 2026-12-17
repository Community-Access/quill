"""Speaker names in WebVTT and SubRip transcripts (transcription plan, section 11 item 2).

Cast used to strip ``<v Name>`` and keep nobody's name, and wrote ``Name: text``
into its own WebVTT. These hold the parser, the three writers and the guard that
keeps an ordinary sentence with a colon from becoming a person.
"""

from __future__ import annotations

import json

import pytest

from quill.core.podcasts.chapter_inference import parse_timed_cues
from quill.core.podcasts.transcript_speakers import apply_labels, label_of, split_voices
from quill.core.podcasts.transcripts import (
    TranscriptCue,
    cues_to_podcast_json,
    cues_to_srt,
    cues_to_text,
    cues_to_vtt,
    parse_transcript_cues,
)


def _vtt(*bodies: str) -> bytes:
    blocks = [
        f"00:00:{i:02d}.000 --> 00:00:{i + 1:02d}.000\n{body}" for i, body in enumerate(bodies)
    ]
    return ("WEBVTT\n\n" + "\n\n".join(blocks) + "\n").encode()


def _srt(*bodies: str) -> bytes:
    blocks = [
        f"{i + 1}\n00:00:{i:02d},000 --> 00:00:{i + 1:02d},000\n{body}"
        for i, body in enumerate(bodies)
    ]
    return ("\n\n".join(blocks) + "\n").encode()


# --------------------------------------------------------------------------- #
# voice spans


def test_a_voice_span_fills_the_speaker_and_leaves_the_text_clean() -> None:
    cues = parse_transcript_cues(_vtt("<v Dana Lee>Welcome <i>back</i>.</v>"), "text/vtt")
    assert (cues[0].speaker, cues[0].text) == ("Dana Lee", "Welcome back.")
    assert cues[0].spoken_label == "Dana Lee: Welcome back."


def test_a_voice_span_with_a_class_and_no_closing_tag() -> None:
    cues = parse_transcript_cues(_vtt("<v.host.loud Sam Ortiz>Hi <00:00:00.500>there"), "text/vtt")
    assert (cues[0].speaker, cues[0].text) == ("Sam Ortiz", "Hi there")


def test_a_voice_span_across_two_lines_of_one_cue() -> None:
    cues = parse_transcript_cues(_vtt("<v Dana>First line\nsecond line.</v>"), "text/vtt")
    assert (cues[0].speaker, cues[0].text) == ("Dana", "First line second line.")


def test_two_voices_in_one_cue_keep_the_second_name_in_the_text() -> None:
    # The first voice is the cue's speaker; the second keeps its name inline so
    # nobody's words are given to somebody else, and no timing is invented.
    assert split_voices("<v Alice>Hi.</v> <v Bob>Hello.</v>") == ("Alice", "Hi. Bob: Hello.")
    assert split_voices("<v Alice>Hi.\n<v Alice>Again.") == ("Alice", "Hi. Again.")


def test_entities_are_decoded_in_text_and_names() -> None:
    assert split_voices("<v Tom &amp; Jerry>1 &lt; 2 &amp; 3</v>") == ("Tom & Jerry", "1 < 2 & 3")


def test_a_cue_without_a_voice_has_no_speaker() -> None:
    cues = parse_transcript_cues(_vtt("Just words.", "<v Dana>Named."), "text/vtt")
    assert [c.speaker for c in cues] == ["", "Dana"]


def test_the_chapter_finders_parser_reads_voice_spans_too() -> None:
    # It reads the cached WebVTT, which now carries <v Name>; markup must never
    # reach the chapter finder or the AI that names chapters.
    cues = parse_timed_cues(_vtt("<v Dana>Welcome <i>back</i>.</v>", "Plain.").decode())
    assert [c.text for c in cues] == ["Dana: Welcome back.", "Plain."]


# --------------------------------------------------------------------------- #
# Name: labels


def test_srt_labels_become_speakers_and_carry_to_the_next_change() -> None:
    raw = _srt(
        "Dana Lee: Welcome back.", "Today we talk braille.", "Sam: Thanks.", "Speaker 3: Hi."
    )
    cues = parse_transcript_cues(raw, "application/x-subrip")
    assert [(c.speaker, c.text) for c in cues] == [
        ("Dana Lee", "Welcome back."),
        ("Dana Lee", "Today we talk braille."),
        ("Sam", "Thanks."),
        ("Speaker 3", "Hi."),
    ]


def test_vtt_labels_are_read_the_same_way() -> None:
    cues = parse_transcript_cues(_vtt("Dana: One.", "Sam: Two."), "text/vtt")
    assert [(c.speaker, c.text) for c in cues] == [("Dana", "One."), ("Sam", "Two.")]


@pytest.mark.parametrize(
    "text",
    [
        "Note: this episode was recorded in March.",
        "Editor's note: we got a date wrong.",
        "Warning: strong language.",
        "Here's the thing: it works.",
        "the host: lower case is not a name.",
        "So: where were we?",
        "Q: What is braille?",
        "A: A code.",
        "10:30 is when we start.",
        "See https://example.com for more.",
        "One Two Three Four Five: too many words.",
        "Dana:no space after the colon.",
        "Dana:",
        "Remember: back up your files.",
        "Update: the event moved.",
    ],
)
def test_ordinary_sentences_with_colons_are_not_labels(text: str) -> None:
    assert label_of(text) is None


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Dana Lee: Welcome.", "Dana Lee"),
        ("Speaker 2: Hello.", "Speaker 2"),
        ("Dr. Jane O'Brien-Smith: Hi.", "Dr. Jane O'Brien-Smith"),
        ("Zoë: Bonjour.", "Zoë"),
        ("李明: 你好。", "李明"),
    ],
)
def test_real_labels_are_read(text: str, name: str) -> None:
    found = label_of(text)
    assert found is not None and found[0] == name


def test_a_lone_label_in_a_transcript_is_a_sentence_not_a_speaker() -> None:
    # Sentence openers stay prose even on the first cue.
    raw = _srt("Listen Up: this one passes the shape test.", "And the rest is prose.")
    cues = parse_transcript_cues(raw, "application/x-subrip")
    assert [c.speaker for c in cues] == ["", ""]
    assert cues[0].text == "Listen Up: this one passes the shape test."


def test_a_lone_label_after_the_first_cue_is_still_a_sentence() -> None:
    # Only the first cue may introduce a single speaker; a lone name-shaped
    # label later on still needs a second label to be believed (rule 3).
    raw = _srt("Welcome back to the show.", "Dana Lee: a lone label later on.", "More prose.")
    cues = parse_transcript_cues(raw, "application/x-subrip")
    assert [c.speaker for c in cues] == ["", "", ""]
    assert cues[1].text == "Dana Lee: a lone label later on."


def test_denied_words_do_not_count_towards_the_two_labels() -> None:
    raw = _srt("Note: one.", "Warning: two.", "Dana: three.")
    cues = parse_transcript_cues(raw, "application/x-subrip")
    assert [c.speaker for c in cues] == ["", "", ""]
    assert cues[2].text == "Dana: three."


def test_a_voice_span_wins_over_a_label() -> None:
    assert apply_labels([("Dana", "Sam: hello."), ("", "Sam: hi."), ("", "Ann: yo.")]) == [
        ("Dana", "Sam: hello."),
        ("Sam", "hi."),
        ("Ann", "yo."),
    ]


# --------------------------------------------------------------------------- #
# writers and round trips

_CUES = [
    TranscriptCue(0, 1500, "Welcome back to the show.", "Dana Lee"),
    TranscriptCue(1500, 3000, "Today: braille displays & <tags>.", "Dana Lee"),
    TranscriptCue(3000, 4200, "Thanks for having me.", "Sam Ortiz"),
    TranscriptCue(4200, 5000, "Music plays.", ""),
    TranscriptCue(5000, 6000, "Back to you.", "Dana Lee"),
]


def test_vtt_writes_voice_spans_not_name_prefixes() -> None:
    vtt = cues_to_vtt(_CUES)
    assert "<v Dana Lee>Welcome back to the show.</v>" in vtt
    assert "<v Dana Lee>Today: braille displays &amp; &lt;tags&gt;.</v>" in vtt
    assert "\nMusic plays.\n" in vtt
    assert "Dana Lee: " not in vtt


def test_vtt_round_trip_keeps_every_speaker_and_word() -> None:
    assert parse_transcript_cues(cues_to_vtt(_CUES).encode(), "text/vtt") == _CUES


def test_srt_labels_only_at_a_speaker_change() -> None:
    srt = cues_to_srt(_CUES)
    assert "Dana Lee: Welcome back to the show." in srt
    assert "\nToday: braille displays & <tags>.\n" in srt
    assert "Sam Ortiz: Thanks for having me." in srt
    assert "Dana Lee: Back to you." in srt


def test_single_speaker_srt_round_trip() -> None:
    cues = [
        TranscriptCue(0, 1000, "Hello.", "Dana Lee"),
        TranscriptCue(1000, 2000, "Again.", "Dana Lee"),
    ]
    assert parse_transcript_cues(cues_to_srt(cues).encode(), "application/x-subrip") == cues


def test_srt_round_trip_keeps_speakers() -> None:
    # SubRip cannot say "nobody" after a name, and its parser drops anything in
    # angle brackets as markup (<i>, <font>), so those two cues stay out.
    cues = [c for c in _CUES if c.speaker and "<" not in c.text]
    parsed = parse_transcript_cues(cues_to_srt(cues).encode(), "application/x-subrip")
    assert parsed == cues


def test_podcast_json_shape() -> None:
    document = json.loads(cues_to_podcast_json(_CUES))
    assert document["version"] == "1.0.0"
    assert document["segments"][0] == {
        "speaker": "Dana Lee",
        "startTime": 0.0,
        "endTime": 1.5,
        "body": "Welcome back to the show.",
    }
    assert "speaker" not in document["segments"][3]


def test_podcast_json_round_trip() -> None:
    raw = cues_to_podcast_json([*_CUES, TranscriptCue(6000, 6500, "   ", "Dana Lee")])
    assert parse_transcript_cues(raw.encode(), "application/json") == _CUES


def test_flat_text_now_names_the_speakers_a_vtt_carried() -> None:
    cues = parse_transcript_cues(_vtt("<v Dana>One.", "<v Sam>Two."), "text/vtt")
    assert cues_to_text(cues) == "Dana: One.\nSam: Two."


# --------------------------------------------------------------------------- #
# keeping a transcription made elsewhere (Post This Episode to WordPress)


def test_cache_transcription_keeps_both_forms_with_speakers(monkeypatch, tmp_path) -> None:
    from quill.core.podcasts import transcripts
    from quill.core.speech.provider import TranscriptionResult, TranscriptionSegment

    monkeypatch.setattr(transcripts, "_cache_dir", lambda: tmp_path)
    result = TranscriptionResult(
        full_text="Hi. Hello.",
        segments=(
            TranscriptionSegment(0.0, 1.25, " Hi. ", "Speaker 1"),
            TranscriptionSegment(1.25, 2.0, "Hello.", "Speaker 2"),
            TranscriptionSegment(2.0, 2.5, "   "),
        ),
    )
    assert transcripts.cache_transcription("s", "g", result) is True
    assert transcripts.load_cached_transcript("s", "g") == "Speaker 1: Hi.\nSpeaker 2: Hello."
    cues = parse_transcript_cues(transcripts.load_cached_transcript_vtt("s", "g").encode(), "")
    assert cues == [
        TranscriptCue(0, 1250, "Hi.", "Speaker 1"),
        TranscriptCue(1250, 2000, "Hello.", "Speaker 2"),
    ]


def test_cache_transcription_without_timings_or_identity(monkeypatch, tmp_path) -> None:
    from quill.core.podcasts import transcripts
    from quill.core.speech.provider import TranscriptionResult

    monkeypatch.setattr(transcripts, "_cache_dir", lambda: tmp_path)
    flat = TranscriptionResult(full_text="Only words.")
    assert transcripts.cache_transcription("", "g", flat) is False
    assert transcripts.cache_transcription("s", "g", TranscriptionResult(full_text=" ")) is False
    assert transcripts.cache_transcription("s", "g", flat) is True
    assert transcripts.load_cached_transcript("s", "g") == "Only words."
    assert transcripts.load_cached_transcript_vtt("s", "g") == ""
