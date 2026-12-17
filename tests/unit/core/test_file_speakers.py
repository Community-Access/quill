"""Find speakers in Transcribe a Recording: labelling, and the words without a model.

The speakers-first pipeline itself (Nemotron-3, before the words) is tested in
``test_speakers_first.py`` with a fake session; here the labelling rule, and
what happens when Find speakers is on but its model is not here. The earlier
pair that ran after the words was retired on 2026-12-17 (speaker-finding T11):
its files on disk are never used, even when present.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.transcription import from_file_transcript
from quill.core.windows_dictation import file_speakers
from quill.core.windows_dictation.audio_file import RATE, AudioSource
from quill.core.windows_dictation.file_speakers import (
    FINDING_SPEAKERS,
    label_transcript,
    speakers_missing_sentence,
)
from quill.core.windows_dictation.file_transcribe import FileJob, FileTranscriber, Segment
from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase


def _numpy() -> Any:
    return pytest.importorskip("numpy")


def _source(seconds: float, path: Path) -> AudioSource:
    np = _numpy()

    def blocks() -> Any:
        whole = int(seconds * RATE)
        for start in range(0, whole, RATE):
            yield np.full(min(RATE, whole - start), 0.25, dtype=np.float32)

    return AudioSource(path, seconds, "fake", blocks)


class _Phrases:
    """Fixed phrases ``(start, length, words)``, found once their sound has passed."""

    def __init__(self, phrases: list[tuple[float, float, str]]) -> None:
        self._phrases = list(phrases)
        self.heard = 0
        self.words: dict[int, str] = {}

    def _due(self, final: bool) -> list[Segment]:
        np = _numpy()
        out = []
        while self._phrases:
            start, length, words = self._phrases[0]
            if not final and (start + length) * RATE > self.heard:
                break
            self._phrases.pop(0)
            marker = len(self.words) + 1
            self.words[marker] = words
            out.append(Segment(int(start * RATE), np.full(int(length * RATE), marker, "float32")))
        return out

    def accept(self, samples: Any) -> list[Segment]:
        self.heard += len(samples)
        return self._due(False)

    def finish(self) -> list[Segment]:
        return self._due(True)


#: A conversation: two people, with the second answering inside the first's paragraph.
_TALK = [
    (0.5, 2.0, "Welcome to the show."),
    (3.0, 2.0, "Thanks for having me."),
    (5.5, 2.0, "Tell us about your book."),
    (8.0, 3.0, "It is about screen readers."),
]
#: Who spoke when: voice 4 first, then voice 9 (the diarizer's own numbers).
_VOICES = [(0.0, 2.8, 4), (2.8, 5.3, 9), (5.3, 7.8, 4), (7.8, 12.0, 9)]


def _plain(*, find_speakers: bool, stage: Any = None, first: Any = None) -> FileTranscript:
    np = _numpy()
    detector = _Phrases(_TALK)

    def engine(_job: FileJob) -> tuple[Any, str]:
        def recognise(samples: Any) -> str:
            markers = [int(v) for v in dict.fromkeys(np.asarray(samples)) if v]
            return " ".join(detector.words[m] for m in markers)

        return recognise, ""

    transcriber = FileTranscriber(
        FileJob(Path("talk.mp3"), "moonshine", find_speakers=find_speakers),
        opener=lambda path: _source(12.0, path),
        segmenter=lambda: detector,
        engine=engine,
        speakers_first=first or (lambda *_a: None),
    )
    return transcriber.run(None, lambda: False, stage)


def _labelled(voices: Any = _VOICES) -> FileTranscript:
    return label_transcript(_plain(find_speakers=False), voices)


def test_two_voices_label_every_phrase_and_the_text_says_who_speaks() -> None:
    transcript = _labelled()
    assert transcript.speakers == ("Speaker 1", "Speaker 2")
    assert [p.speaker for p in transcript.phrases] == [
        "Speaker 1",
        "Speaker 2",
        "Speaker 1",
        "Speaker 2",
    ]
    assert transcript.text() == (
        "Speaker 1: Welcome to the show.\n\n"
        "Speaker 2: Thanks for having me.\n\n"
        "Speaker 1: Tell us about your book.\n\n"
        "Speaker 2: It is about screen readers."
    )
    timed = transcript.text(timestamps=True).splitlines()[0]
    assert timed == "[00:00:00] Speaker 1: Welcome to the show."


def test_cues_carry_the_speaker_and_the_document_has_real_speakers() -> None:
    transcript = _labelled()
    cues = transcript.cues()
    assert [c.speaker for c in cues] == ["Speaker 1", "Speaker 2", "Speaker 1", "Speaker 2"]
    doc = from_file_transcript(transcript)
    assert [s.label for s in doc.speakers.values()] == ["Speaker 1", "Speaker 2"]
    assert [t.speaker_id for t in doc.turns] == ["s1", "s2", "s1", "s2"]
    assert doc.meta.duration_ms == 12_000


def test_a_speaker_keeps_the_label_off_their_following_paragraphs() -> None:
    paragraphs = (
        Paragraph(0.0, "One.", (Phrase(0.0, 1.0, "One."),)),
        Paragraph(4.0, "Two.", (Phrase(4.0, 5.0, "Two."),)),
        Paragraph(8.0, "three.", (Phrase(8.0, 9.0, "three."),)),
    )
    labelled = label_transcript(
        FileTranscript(paragraphs, 10.0, 1.0), [(0.0, 6.0, 0), (7.0, 10.0, 1)]
    )
    assert labelled.text() == "Speaker 1: One.\n\nTwo.\n\nSpeaker 2: three."


def test_a_paragraph_is_split_where_the_speaker_changes() -> None:
    phrases = (Phrase(0.0, 2.0, "Are you ready?"), Phrase(2.5, 3.5, "yes, I am."))
    transcript = FileTranscript((Paragraph(0.0, "Are you ready? yes, I am.", phrases),), 4.0, 1.0)
    labelled = label_transcript(transcript, [(0.0, 2.2, 3), (2.2, 4.0, 5)])
    assert [p.text for p in labelled.paragraphs] == ["Are you ready?", "Yes, I am."]
    assert [p.start for p in labelled.paragraphs] == [0.0, 2.5]


def test_a_quick_reply_is_kept_exactly_with_no_cleanup() -> None:
    """The earlier pair's cleanup gave a short phrase between two of another
    voice to that voice; Nemotron hears a quick "yes" correctly, so it stays."""
    phrases = (
        Phrase(0.0, 3.0, "Did you finish it?"),
        Phrase(3.2, 3.6, "yes."),
        Phrase(4.0, 7.0, "Then send it to me."),
    )
    transcript = FileTranscript((Paragraph(0.0, "x", phrases),), 8.0, 1.0)
    labelled = label_transcript(transcript, [(0.0, 3.1, 0), (3.1, 3.8, 1), (3.8, 8.0, 0)])
    assert [p.speaker for p in labelled.phrases] == ["Speaker 1", "Speaker 2", "Speaker 1"]


def test_one_voice_gives_no_labels() -> None:
    transcript = _labelled([(0.0, 12.0, 0)])
    assert transcript.speakers == ()
    assert "Speaker" not in transcript.text()


def test_three_voices_return_in_first_appearance_order_and_keep_time() -> None:
    transcript = _labelled([(0, 2.8, 9), (2.8, 5.3, 2), (5.3, 7.8, 4), (7.8, 12, 9)])
    plain = _plain(find_speakers=False)
    assert transcript.speakers == ("Speaker 1", "Speaker 2", "Speaker 3")
    assert [c.speaker for c in transcript.cues()] == [*transcript.speakers, "Speaker 1"]
    times = [(p.start, p.end) for p in transcript.phrases]
    assert times == [(p.start, p.end) for p in plain.phrases]


def test_without_find_speakers_nothing_changes() -> None:
    plain = _plain(find_speakers=False)
    assert plain.speakers == () and plain.notice == ""
    assert plain.text().startswith("Welcome to the show.")


def test_without_its_model_the_words_are_kept_and_the_notice_offers_nemotron() -> None:
    stages: list[str] = []
    transcript = _plain(find_speakers=True, stage=stages.append)
    assert transcript.text().startswith("Welcome to the show.")
    assert transcript.speakers == ()
    assert transcript.notice == speakers_missing_sentence()
    assert "121 MB" in transcript.notice and "Speech Models" in transcript.notice
    assert FINDING_SPEAKERS not in stages  # no speaker step ran at all


def test_the_earlier_pair_is_never_used_even_when_its_files_are_here(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression (T11): Find speakers without Nemotron offers Nemotron and
    never runs the retired pair, even on a computer that still has it."""
    from quill.core.windows_dictation import model_store
    from quill.core.windows_dictation.model_catalog_speakers import EARLIER_SPEAKER_FINDING
    from quill.core.windows_dictation.post_passes import speakers_ready
    from quill.core.windows_dictation.speakers_first import begin_speakers_first

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    folder = model_store.model_folder(EARLIER_SPEAKER_FINDING)
    folder.mkdir(parents=True)
    for item in EARLIER_SPEAKER_FINDING.files:
        (folder / item.name).write_bytes(b"\0" * item.size)
    assert model_store.installed(EARLIER_SPEAKER_FINDING)  # whole, on disk
    assert not speakers_ready()

    def never(*_a: Any, **_k: Any) -> Any:
        pytest.fail("no speaker model may run without Nemotron")

    job = FileJob(Path("talk.mp3"), "moonshine", find_speakers=True)
    assert begin_speakers_first(job, None, opener=never, run=never) is None
    transcript = _plain(
        find_speakers=True,
        first=lambda *a: begin_speakers_first(*a, opener=never, run=never),
    )
    assert transcript.speakers == () and transcript.notice == speakers_missing_sentence()


def test_the_missing_sentence_names_nemotrons_size_and_both_ways_to_get_it() -> None:
    sentence = speakers_missing_sentence()
    assert sentence.startswith("Speakers were not found:")
    assert "Find speakers in Transcribe a Recording" in sentence
    assert "Dictation Settings, Speech Models" in sentence


def test_the_nemotron_diarizer_gives_spans_and_says_when_it_is_missing(monkeypatch) -> None:
    """The Gemini overlap matcher's local check runs on Nemotron, never the earlier pair."""
    from types import SimpleNamespace

    from quill.core.transcription import sortformer
    from quill.core.windows_dictation import speakers_nemotron

    monkeypatch.setattr(speakers_nemotron, "nemotron_ready", lambda: False)
    with pytest.raises(RuntimeError, match="Nemotron"):
        file_speakers.nemotron_diarizer()
    np = _numpy()
    probs = np.zeros((200, 8), np.float32)
    probs[:100, 2] = probs[100:, 5] = 0.9
    opened: list[object] = []
    monkeypatch.setattr(speakers_nemotron, "nemotron_ready", lambda: True)
    monkeypatch.setattr(sortformer, "open_session", lambda folder: opened.append(folder) or "s")
    monkeypatch.setattr(
        sortformer,
        "diarize",
        lambda samples, session, *, should_stop: (
            None if should_stop() else SimpleNamespace(probs=probs)
        ),
    )
    diarize = file_speakers.nemotron_diarizer()
    voices = diarize(np.zeros(2 * RATE, np.float32), lambda _d, _t: False)
    assert [slot for _s, _e, slot in voices] == [2, 5] and len(opened) == 1
    assert diarize(np.zeros(RATE, np.float32), lambda _d, _t: True) == []
