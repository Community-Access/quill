"""Find speakers in Transcribe a Recording: the pipeline, with a fake diarizer.

The decoder, voice detector, engine and diarizer are all fakes, so nothing here
loads sherpa-onnx or a model. The real models are exercised in
``test_speaker_models_real.py`` (skipped where they are not downloaded).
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
    ONE_VOICE,
    SPEAKERS_FROM,
    SpeakerFindingError,
    label_transcript,
)
from quill.core.windows_dictation.file_transcribe import (
    FileJob,
    FileTranscriber,
    Segment,
    TranscriptionCancelled,
)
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


def _run(
    voices: Any = _VOICES,
    *,
    find_speakers: bool = True,
    cancelled: Any = lambda: False,
    progress: Any = None,
    stage: Any = None,
    seconds: float = 12.0,
    phrases: list[tuple[float, float, str]] | None = None,
) -> tuple[FileTranscript, dict[str, Any]]:
    np = _numpy()
    detector = _Phrases(_TALK if phrases is None else phrases)
    seen: dict[str, Any] = {}

    def engine(_job: FileJob) -> tuple[Any, str]:
        def recognise(samples: Any) -> str:
            markers = [int(v) for v in dict.fromkeys(np.asarray(samples)) if v]
            return " ".join(detector.words[m] for m in markers)

        return recognise, ""

    def diarizer(count: int) -> Any:
        seen["count"] = count

        def diarize(samples: Any, step: Any) -> Any:
            seen["samples"] = len(samples)
            for done in (1, 2):
                if step(done, 2):
                    return []
            if isinstance(voices, Exception):
                raise voices
            return voices

        return diarize

    transcriber = FileTranscriber(
        FileJob(Path("talk.mp3"), "moonshine", find_speakers=find_speakers, speaker_count=0),
        opener=lambda path: _source(seconds, path),
        segmenter=lambda: detector,
        engine=engine,
        diarizer=diarizer,
    )
    return transcriber.run(progress, cancelled, stage), seen


def test_two_voices_label_every_phrase_and_the_text_says_who_speaks() -> None:
    transcript, seen = _run()
    assert seen["samples"] == 12 * RATE  # the whole decoded recording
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
    transcript, _seen = _run()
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


def test_one_voice_gives_no_labels_and_says_so() -> None:
    transcript, _seen = _run([(0.0, 12.0, 0)])
    assert transcript.speakers == ()
    assert "Speaker" not in transcript.text()
    assert transcript.notice == ONE_VOICE
    assert ONE_VOICE.startswith("Find speakers found only one voice")
    assert all(p.speaker == "" for p in transcript.phrases)


def test_without_find_speakers_nothing_changes_and_no_diarizer_runs() -> None:
    plain, seen = _run(find_speakers=False)
    assert seen == {} and plain.speakers == () and plain.notice == ""
    assert plain.text().startswith("Welcome to the show.")


def test_missing_models_keep_the_words_and_say_how_to_get_them(monkeypatch) -> None:
    def missing(_count: int) -> Any:
        raise SpeakerFindingError(file_speakers.speakers_missing_sentence())

    np = _numpy()
    transcript = file_speakers.find_speakers(
        FileTranscript((Paragraph(0.0, "Hello.", (Phrase(0.0, 1.0, "Hello."),)),), 2.0, 1.0),
        [np.zeros(RATE, dtype=np.float32)],
        diarizer=missing,
    )
    assert transcript.text() == "Hello."
    assert "Speech Models" in transcript.notice and "Find speakers" in transcript.notice


def test_the_real_diarizer_says_when_its_models_are_not_here(monkeypatch) -> None:
    from quill.core.windows_dictation import post_passes

    monkeypatch.setattr(post_passes, "speaker_model_paths", lambda find=None: None)
    with pytest.raises(SpeakerFindingError, match="Speech Models"):
        file_speakers.real_diarizer()


def test_a_failing_diarizer_keeps_the_words_and_logs_the_error(caplog) -> None:
    with caplog.at_level("WARNING", logger=file_speakers.__name__):
        transcript, _seen = _run(RuntimeError("bad_alloc at 0x7ff3 in onnxruntime"))
    assert transcript.speakers == ()
    assert transcript.notice == file_speakers.STOPPED_WITH_ERROR
    assert "bad_alloc" not in transcript.notice  # raw error text is never said
    assert "speaker finding failed: RuntimeError" in caplog.text
    assert "bad_alloc" not in caplog.text  # no raw paths or input on disk
    assert transcript.text().startswith("Welcome to the show.")


def test_models_that_will_not_load_are_said_without_the_raw_error(monkeypatch) -> None:
    from quill.core.windows_dictation import local_recognizer, post_passes

    monkeypatch.setattr(post_passes, "speaker_model_paths", lambda find=None: ("s", "e"))
    monkeypatch.setattr(local_recognizer, "_import_sherpa", lambda: object())

    def broken(*_a: Any, **_k: Any) -> Any:
        raise RuntimeError("Protobuf parsing failed at C:\\models\\x.onnx")

    monkeypatch.setattr(post_passes, "build_diarizer", broken)
    with pytest.raises(SpeakerFindingError) as caught:
        file_speakers.real_diarizer()
    message = str(caught.value.args[0])
    assert "Protobuf" not in message and "Speech Models" in message


def test_stopping_while_speakers_are_found_cancels() -> None:
    finding = {"on": False}

    def stage(name: str) -> None:
        finding["on"] = name == FINDING_SPEAKERS

    with pytest.raises(TranscriptionCancelled):
        _run(cancelled=lambda: finding["on"], stage=stage)


def test_progress_has_a_finding_speakers_step_after_the_words() -> None:
    reported: list[float | None] = []
    stages: list[str] = []
    _run(progress=lambda fraction, _seconds: reported.append(fraction), stage=stages.append)
    assert stages == [FINDING_SPEAKERS]
    words = [f for f in reported if f is not None and f < SPEAKERS_FROM]
    speakers = [f for f in reported if f is not None and f >= SPEAKERS_FROM]
    assert words and speakers and max(words) <= SPEAKERS_FROM
    assert speakers == sorted(speakers) and max(speakers) <= 0.99
    assert reported.index(speakers[0]) > reported.index(words[-1])


def test_a_known_speaker_count_reaches_the_diarizer() -> None:
    np = _numpy()
    seen: dict[str, int] = {}

    def diarizer(count: int) -> Any:
        seen["count"] = count
        return lambda samples, step: []

    file_speakers.find_speakers(
        FileTranscript((Paragraph(0.0, "Hi.", (Phrase(0.0, 1.0, "Hi."),)),), 2.0, 1.0),
        [np.zeros(10, dtype=np.float32)],
        speakers=3,
        diarizer=diarizer,
    )
    assert seen["count"] == 3


def test_three_voices_return_in_first_appearance_order_and_keep_time() -> None:
    transcript, _ = _run([(0, 2.8, 9), (2.8, 5.3, 2), (5.3, 7.8, 4), (7.8, 12, 9)])
    plain, _ = _run(find_speakers=False)
    assert transcript.speakers == ("Speaker 1", "Speaker 2", "Speaker 3")
    assert [c.speaker for c in transcript.cues()] == [*transcript.speakers, "Speaker 1"]
    times = [(p.start, p.end) for p in transcript.phrases]
    assert times == [(p.start, p.end) for p in plain.phrases]
    assert [p.text for p in transcript.phrases] == [p.text for p in plain.phrases]


def test_stop_is_checked_after_a_native_engine_ignores_the_callback_result() -> None:
    transcript, _ = _run(find_speakers=False)
    stopped: list[bool] = []
    progress: list[float] = []

    def check() -> None:
        if stopped:
            raise TranscriptionCancelled("Stopped.")

    def ignored_stop(_samples, step):
        assert step(1, 3) is False
        stopped.append(True)
        assert step(2, 3) is True and step(3, 3) is True
        return _VOICES

    with pytest.raises(TranscriptionCancelled):
        file_speakers.find_speakers(
            transcript,
            [],
            diarizer=lambda _: ignored_stop,
            cancelled=lambda: bool(stopped),
            check=check,
            report=progress.append,
        )
    assert progress == [pytest.approx(1 / 3)]


def test_an_optional_speaker_buffer_failure_never_discards_recognized_words(monkeypatch) -> None:
    plain, _ = _run(find_speakers=False)
    blocks = [_numpy().zeros(10)]

    def no_memory(_blocks):
        raise MemoryError("example")

    monkeypatch.setattr(_numpy(), "concatenate", no_memory)
    result = file_speakers.find_speakers(plain, blocks, diarizer=lambda _: None)
    assert result.text() == plain.text() and not blocks
    assert result.notice == file_speakers.STOPPED_WITH_ERROR
