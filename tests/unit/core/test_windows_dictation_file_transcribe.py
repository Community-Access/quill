"""Transcribe a Recording's wx-free half: decoding, phrases, paragraphs, text.

Every heavy piece is a fake -- the decoder, the voice detector, the engines --
so these run anywhere, with no model, no sound file and no network. The real
recordings were checked end to end on 2026-10-05 (the design note, section 12).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation import audio_file, file_models, file_transcribe
from quill.core.windows_dictation.audio_file import RATE, AudioFileError, AudioSource, Resampler
from quill.core.windows_dictation.file_models import FileModel
from quill.core.windows_dictation.file_transcribe import (
    FileJob,
    FileTranscriber,
    FileTranscript,
    Paragraph,
    Segment,
    TranscriptionCancelled,
    done_sentence,
    plain,
    timestamp,
)

# --------------------------------------------------------------------------- #
# Fakes
# --------------------------------------------------------------------------- #


def _numpy() -> Any:
    """numpy, or a skip: it comes with the dictation extra, which CI does not
    install, and the tests that need no samples should still run there."""
    return pytest.importorskip("numpy")


def _source(seconds: float, path: Path = Path("talk.mp3")) -> AudioSource:
    """A recording of *seconds* of quiet, a second at a time."""
    np = _numpy()

    def blocks() -> Any:
        whole = int(seconds * RATE)
        for start in range(0, whole, RATE):
            yield np.zeros(min(RATE, whole - start), dtype=np.float32)

    return AudioSource(path, seconds, "fake", blocks)


class _Phrases:
    """A voice detector that 'finds' fixed phrases once enough sound has passed.

    *phrases* is ``(start_seconds, length_seconds, words)``; the words ride on
    the samples' first value so the fake engine can say them back.
    """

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
            samples = np.full(int(length * RATE), marker, dtype=np.float32)
            out.append(Segment(int(start * RATE), samples))
        return out

    def accept(self, samples: Any) -> list[Segment]:
        self.heard += len(samples)
        return self._due(False)

    def finish(self) -> list[Segment]:
        return self._due(True)


def _run(
    phrases: list[tuple[float, float, str]],
    *,
    seconds: float = 60.0,
    progress: Any = None,
    cancelled: Any = lambda: False,
    model: str = "moonshine",
    **job: Any,
) -> tuple[FileTranscript, list[Any]]:
    np = _numpy()  # skip here, not inside the transcriber's own loop
    detector = _Phrases(phrases)
    sent: list[Any] = []

    def engine(_job: FileJob) -> tuple[Any, str]:
        def recognise(samples: Any) -> str:
            sent.append(samples)
            markers = [int(value) for value in dict.fromkeys(np.asarray(samples)) if value]
            return " ".join(detector.words[marker] for marker in markers)

        return recognise, ""

    transcriber = FileTranscriber(
        FileJob(Path("talk.mp3"), model, **job),
        opener=lambda path: _source(seconds, path),
        segmenter=lambda: detector,
        engine=engine,
    )
    return transcriber.run(progress, cancelled), sent


# --------------------------------------------------------------------------- #
# The pipeline
# --------------------------------------------------------------------------- #


def test_phrases_become_tidy_sentences_in_one_paragraph() -> None:
    transcript, _sent = _run([
        (1.0, 2.0, "Can you send me the report by Friday?"),
        (3.5, 2.0, "the meeting moved to Thursday."),
    ])
    assert transcript.text() == (
        "Can you send me the report by Friday? The meeting moved to Thursday."
    )
    assert transcript.words == 13


def test_a_long_pause_starts_a_paragraph_with_its_time() -> None:
    transcript, _sent = _run(
        [(1.0, 2.0, "First thought."), (83.0, 2.0, "Second thought.")], seconds=90
    )
    assert transcript.text() == "First thought.\n\nSecond thought."
    assert transcript.text(timestamps=True) == (
        "[00:00:01] First thought.\n\n[00:01:23] Second thought."
    )


def test_two_minutes_of_unbroken_talk_is_broken_at_the_next_pause() -> None:
    phrases = [
        (float(start), 9.5, f"Part {index}.") for index, start in enumerate(range(0, 140, 10))
    ]
    transcript, _sent = _run(phrases, seconds=150)
    assert len(transcript.paragraphs) == 2


def test_a_breath_full_stop_is_taken_back_when_the_sentence_carries_on() -> None:
    transcript, _sent = _run([(1.0, 2.0, "I went to the store."), (3.2, 1.0, "And bought milk.")])
    assert transcript.text() == "I went to the store and bought milk."


def test_spoken_commands_are_words_unless_asked() -> None:
    phrases = [(1.0, 2.0, "Read this new paragraph aloud."), (3.5, 1.0, "Scratch that.")]
    plain_text, _sent = _run(phrases)
    assert "new paragraph" in plain_text.text()
    assert "Scratch that." in plain_text.text()


def test_obeyed_commands_write_marks_and_scratch_that() -> None:
    phrases = [
        (1.0, 2.0, "Dear Ann comma"),
        (3.5, 1.0, "this is wrong."),
        (5.0, 1.0, "scratch that"),
        (6.5, 1.0, "see you soon period"),
    ]
    transcript, _sent = _run(phrases, obey_commands=True)
    text = transcript.text()
    assert text.startswith("Dear Ann,")
    assert "wrong" not in text
    assert text.endswith("see you soon.")


def test_obeyed_editing_commands_keep_the_words_and_say_so() -> None:
    """#3572: nothing in a recording can act on an editing command, so its words
    are written, with a notice, instead of vanishing from the transcript."""
    phrases = [
        (1.0, 2.0, "The meeting opened."),
        (4.0, 1.0, "Select next."),
        (6.5, 1.0, "Undo."),
        (9.0, 1.0, "Select the second option"),
    ]
    transcript, _sent = _run(phrases, obey_commands=True)
    text = transcript.text().lower()
    assert "select next" in text
    assert "undo" in text
    assert "select the second option" in text
    assert "3 phrases sounded like editing commands" in transcript.notice


def test_scratch_that_is_still_honoured_without_a_notice() -> None:
    phrases = [(1.0, 2.0, "this is wrong."), (3.5, 1.0, "scratch that"), (5.0, 1.0, "Hello.")]
    transcript, _sent = _run(phrases, obey_commands=True)
    assert "wrong" not in transcript.text()
    assert "editing command" not in transcript.notice


def test_fillers_go_only_when_dictation_removes_them() -> None:
    phrases = [(1.0, 2.0, "Um, so the plan is ready.")]
    kept, _ = _run(phrases)
    gone, _ = _run(phrases, remove_fillers=True)
    assert "Um" in kept.text()
    assert "Um" not in gone.text() and "plan is ready" in gone.text()


def test_progress_is_a_rising_fraction_reported_at_most_once_a_percent() -> None:
    seen: list[float | None] = []
    _run([(1.0, 1.0, "Hello.")], seconds=300, progress=lambda fraction, _s: seen.append(fraction))
    fractions = [value for value in seen if value is not None]
    assert fractions == sorted(fractions)
    assert len(seen) <= 100
    assert fractions[-1] < 1.0


def test_cancel_stops_part_way() -> None:
    calls = {"n": 0}

    def cancelled() -> bool:
        calls["n"] += 1
        return calls["n"] > 3

    with pytest.raises(TranscriptionCancelled):
        _run([(1.0, 1.0, "Hello."), (50.0, 1.0, "Never reached.")], cancelled=cancelled)


def test_openai_gets_a_minute_or_so_at_a_time_never_across_a_paragraph() -> None:
    phrases = [(float(start), 9.0, f"Part {start}.") for start in range(0, 100, 10)]
    phrases.append((105.0, 5.0, "After the pause."))
    transcript, sent = _run(phrases, seconds=120, model="openai:gpt-transcribe")
    assert len(sent) == 3  # 0-60 s, 60-100 s, then the new paragraph
    assert all(len(piece) <= 61 * RATE for piece in sent)
    assert transcript.text().endswith("\n\nAfter the pause.")


def test_the_real_engine_is_asked_for_when_none_is_given(monkeypatch) -> None:
    asked: list[str] = []

    def local_engine(engine_id: str, language: str, task: str) -> tuple[Any, str]:
        asked.append(f"{engine_id}/{language}/{task}")
        return (lambda _samples: "Hello."), "notice"

    monkeypatch.setattr(file_transcribe, "local_engine", local_engine)
    transcriber = FileTranscriber(
        FileJob(Path("a.wav"), "parakeet", language="es"),
        opener=lambda path: _source(5, path),
        segmenter=lambda: _Phrases([(1.0, 1.0, "x")]),
    )
    transcript = transcriber.run()
    assert asked == ["parakeet/es/transcribe"]
    assert transcript.notice == "notice"


def test_silero_segmenter_feeds_whole_windows_and_flushes() -> None:
    np = _numpy()

    class Vad:
        def __init__(self) -> None:
            self.windows: list[int] = []
            self.flushed = False
            self.queue: list[Any] = []

        def accept_waveform(self, samples: Any) -> None:
            self.windows.append(len(samples))
            if len(self.windows) == 3:
                self.queue.append(type("S", (), {"start": 512, "samples": [0.1] * 512})())

        def empty(self) -> bool:
            return not self.queue

        @property
        def front(self) -> Any:
            return self.queue[0]

        def pop(self) -> None:
            self.queue.pop(0)

        def flush(self) -> None:
            self.flushed = True

    vad = Vad()
    from quill.core.windows_dictation.file_segments import _SileroSegmenter

    segmenter = _SileroSegmenter(vad)
    found = segmenter.accept(np.zeros(1600, dtype=np.float32))
    assert set(vad.windows) == {512} and len(vad.windows) == 3
    assert found[0].start == 512 and found[0].end == 1024
    segmenter.finish()
    assert vad.flushed and vad.windows[-1] == 512


def test_sentences_and_timestamps() -> None:
    transcript = FileTranscript((Paragraph(0, "One two three."),), 720.0, 185.0)
    assert done_sentence("meeting.mp3", transcript) == (
        "Transcribed meeting.mp3: 12 minutes, 3 words, in 3 minutes."
    )
    assert "no speech" in done_sentence("quiet.mp3", FileTranscript((), 30.0, 2.0))
    assert timestamp(3723.9) == "[01:02:03]"
    assert plain(file_transcribe.FileTranscribeError("A sentence.")) == "A sentence."


# --------------------------------------------------------------------------- #
# Reading files
# --------------------------------------------------------------------------- #


def test_resampling_in_pieces_matches_resampling_whole() -> None:
    np = _numpy()
    tone = np.sin(np.arange(44_100 * 2) / 44_100 * 2 * np.pi * 300).astype(np.float32)
    whole = Resampler(44_100).process(tone)
    pieces = Resampler(44_100)
    joined = np.concatenate([pieces.process(tone[i : i + 777]) for i in range(0, tone.size, 777)])
    assert abs(whole.size - 32_000) <= 2
    assert np.allclose(whole[: joined.size], joined[: whole.size], atol=1e-5)
    assert 0.9 < float(np.max(np.abs(whole[500:1500]))) < 1.1  # speech band kept


def test_16_khz_passes_straight_through() -> None:
    np = _numpy()
    samples = np.arange(10, dtype=np.float32)
    assert np.array_equal(Resampler(16_000).process(samples), samples)


def test_open_audio_tries_each_decoder_and_says_why_when_none_can(tmp_path) -> None:
    recording = tmp_path / "talk.m4a"
    recording.write_bytes(b"x")
    tried: list[str] = []

    def refuse(name: str) -> Any:
        def opener(path: Path) -> AudioSource:
            tried.append(name)
            raise RuntimeError(name)

        return opener

    with pytest.raises(AudioFileError) as raised:
        audio_file.open_audio(recording, openers=(refuse("one"), refuse("two")))
    assert tried == ["one", "two"]
    assert "MP3, M4A, AAC, WAV, Ogg, Opus, FLAC and WMA" in plain(raised.value)
    with pytest.raises(AudioFileError) as missing:
        audio_file.open_audio(tmp_path / "gone.mp3")
    assert "was not found" in plain(missing.value)


def test_m4a_goes_to_media_foundation_first_and_mp3_to_libsndfile(monkeypatch, tmp_path) -> None:
    order: list[str] = []

    def opener(name: str) -> Any:
        def open_it(path: Path) -> AudioSource:
            order.append(name)
            raise RuntimeError

        return open_it

    monkeypatch.setattr(audio_file, "_soundfile_source", opener("soundfile"))
    monkeypatch.setattr(audio_file, "_media_foundation_source", opener("mf"))
    monkeypatch.setattr(audio_file, "_ffmpeg_source", opener("ffmpeg"))
    for name in ("a.m4a", "b.mp3"):
        (tmp_path / name).write_bytes(b"x")
        with pytest.raises(AudioFileError):
            audio_file.open_audio(tmp_path / name)
    assert order == ["mf", "soundfile", "ffmpeg", "soundfile", "mf", "ffmpeg"]


def test_the_picker_offers_every_format() -> None:
    wildcard = audio_file.file_filter()
    for extension in ("*.mp3", "*.m4a", "*.aac", "*.wav", "*.ogg", "*.opus", "*.flac", "*.wma"):
        assert extension in wildcard


@pytest.mark.parametrize("failure", [False, True])
@pytest.mark.skipif(sys.platform != "win32", reason="Windows metadata reader")
def test_duration_uses_windows_metadata_when_optional_readers_are_missing(
    monkeypatch, tmp_path, failure: bool
) -> None:
    from quill.core.windows_dictation import media_foundation

    monkeypatch.setitem(sys.modules, "mutagen", None)
    monkeypatch.setitem(sys.modules, "soundfile", None)
    monkeypatch.setattr(media_foundation, "available", lambda: True)
    opened: list[str] = []
    closed: list[bool] = []

    class Header:
        duration = 254.25

        def __init__(self, path: str) -> None:
            opened.append(path)

        def __enter__(self) -> Header:
            if failure:
                raise media_foundation.MediaFoundationError("Could not read the header.")
            return self

        def __exit__(self, *_exc: object) -> None:
            closed.append(True)

        def blocks(self) -> Any:
            pytest.fail("Duration lookup must not decode audio.")

    monkeypatch.setattr(media_foundation, "MediaFoundationReader", Header)
    path = tmp_path / "talk.mp3"
    assert audio_file.duration_of(path) == (0.0 if failure else 254.25)
    assert opened == [str(path)]
    assert closed == ([] if failure else [True])


def test_unknown_duration_without_readers_on_non_windows(monkeypatch, tmp_path) -> None:
    from types import SimpleNamespace

    monkeypatch.setitem(sys.modules, "mutagen", None)
    monkeypatch.setitem(sys.modules, "soundfile", None)
    monkeypatch.setattr(audio_file, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setitem(sys.modules, "quill.core.windows_dictation.media_foundation", None)
    assert audio_file.duration_of(tmp_path / "talk.mp3") == 0.0


# --------------------------------------------------------------------------- #
# Which models, and how long
# --------------------------------------------------------------------------- #


@pytest.fixture
def downloaded(monkeypatch):
    from quill.core.windows_dictation import recording_models

    monkeypatch.setattr(recording_models, "bundled", lambda language: ("whisper", "moonshine"))
    from quill.core.windows_dictation import model_store, openai_models
    from quill.core.windows_dictation.model_catalog import downloadable

    have: list[str] = []
    problem = {"text": "OpenAI dictation needs your own OpenAI key."}
    monkeypatch.setattr(
        model_store, "installed_models", lambda: [downloadable(name) for name in have]
    )
    monkeypatch.setattr(openai_models, "cloud_problem", lambda **_k: problem["text"])
    return have, problem


def test_only_the_built_in_two_until_something_is_downloaded(downloaded) -> None:
    rows = file_models.file_models("en")
    assert [row.id for row in rows] == ["whisper", "moonshine"]
    assert file_models.default_model(rows).id == "whisper"


def test_downloaded_models_join_and_the_most_accurate_is_suggested(downloaded) -> None:
    have, _problem = downloaded
    have.extend(["whisper_small", "moonshine_base", "parakeet"])
    rows = file_models.file_models("en")
    assert [row.id for row in rows] == [
        "parakeet",
        "whisper_small",
        "moonshine_base",
        "whisper",
        "moonshine",
    ]
    assert file_models.default_model(rows).id == "parakeet"
    # Parakeet's real-speech cost is 3.2 times Moonshine tiny: Lightweight.
    assert rows[0].label.endswith("(downloaded; Lightweight)")


def test_spanish_lists_only_models_that_know_spanish(downloaded) -> None:
    have, _problem = downloaded
    have.extend(["parakeet_unified", "nemotron"])
    assert [row.id for row in file_models.file_models("es")] == ["nemotron", "whisper"]


def test_english_suggests_parakeet_unified_first(downloaded) -> None:
    # Unified: Open ASR average 5.91 against v3's 6.34 (NVIDIA's cards), and
    # the fewest mistakes in QUILL's 2026-10-22 real-speech test.
    have, _problem = downloaded
    have.extend(["parakeet", "whisper_large_v3", "parakeet_ultra", "parakeet_unified"])
    have.extend(["whisper_turbo", "whisper_medium", "nemotron"])
    rows = file_models.file_models("en")
    assert [row.id for row in rows] == [
        "parakeet_unified",
        "parakeet_ultra",
        "parakeet",
        "nemotron",
        "whisper_turbo",
        "whisper_large_v3",
        "whisper_medium",
        "whisper",
        "moonshine",
    ]
    assert file_models.default_model(rows).id == "parakeet_unified"


def test_other_languages_suggest_ultra_then_nemotron_then_turbo(downloaded) -> None:
    have, _problem = downloaded
    have.extend(["whisper_large_v3", "whisper_medium", "whisper_turbo", "nemotron"])
    have.extend(["parakeet_unified", "parakeet_ultra"])
    rows = file_models.file_models("es")
    assert [row.id for row in rows] == [
        "parakeet_ultra",
        "nemotron",
        "whisper_turbo",
        "whisper_large_v3",
        "whisper_medium",
        "whisper",
    ]
    assert file_models.default_model(rows).id == "parakeet_ultra"
    assert all(row.language == "es" for row in rows)
    # A computer that kept v3 and has no Ultra: v3 is still suggested first.
    have.remove("parakeet_ultra")
    have.append("parakeet")
    assert file_models.default_model(file_models.file_models("es")).id == "parakeet"


def test_superseded_whisper_never_ranks_above_turbo() -> None:
    for language in ("en", "es"):
        order = file_models.file_rank(language)
        turbo = order.index("whisper_turbo")
        assert order.index("whisper_large_v3") > turbo
        assert order.index("whisper_medium") > turbo
        assert order.index("parakeet") > order.index("parakeet_ultra")
    assert file_models.file_rank("en") is file_models.FILE_RANK
    assert file_models.file_rank("es") is file_models.FILE_RANK_OTHER
    assert set(file_models.FILE_RANK) == set(file_models.FILE_RANK_OTHER)


def test_openai_appears_only_with_a_key_and_never_its_live_model(downloaded) -> None:
    _have, problem = downloaded
    live = ["gpt-live-transcribe", "gpt-transcribe"]
    assert all(not row.cloud for row in file_models.file_models("en", live))
    problem["text"] = ""
    rows = file_models.file_models("en", live)
    cloud = [row for row in rows if row.cloud]
    assert [row.openai_model for row in cloud] == ["gpt-transcribe"]
    assert rows[-1].cloud  # after every local model
    assert not file_models.default_model(rows).cloud  # never suggested


def test_the_estimate_uses_the_measured_speeds() -> None:
    tiny = FileModel("moonshine", "Moonshine tiny (built in, fastest)", "", ("en",), 1.0)
    big = FileModel("parakeet", "NVIDIA Parakeet TDT 0.6B v3 (downloaded)", "", ("en",), 6.3)
    hour = 3600.0
    assert file_models.estimate_seconds(tiny, hour, weak=True) < file_models.estimate_seconds(
        big, hour, weak=True
    )
    assert file_models.estimate_seconds(big, hour, weak=False) < file_models.estimate_seconds(
        big, hour, weak=True
    )
    sentence = file_models.estimate_sentence(big, hour, weak=True)
    assert sentence.startswith("The recording is 1 hour long. With NVIDIA Parakeet TDT 0.6B v3,")
    assert "should take about" in sentence
    cloud = FileModel("openai:gpt-transcribe", "OpenAI gpt-transcribe", "", ("en",), None)
    assert file_models.estimate_seconds(cloud, hour, weak=True) is None
    assert "internet connection" in file_models.estimate_sentence(cloud, hour, weak=True)
    assert "no estimate" in file_models.estimate_sentence(tiny, 0, weak=True)


def test_spoken_lengths() -> None:
    assert file_models.spoken_length(1) == "1 second"
    assert file_models.spoken_length(45) == "45 seconds"
    assert file_models.spoken_length(60) == "1 minute"
    assert file_models.spoken_length(3900) == "1 hour 5 minutes"
    assert file_models.spoken_length(7200) == "2 hours"


def test_a_currency_sign_glued_to_the_word_before_gets_its_space() -> None:
    transcript, _sent = _run([(1.0, 2.0, "We spend about$12,000 a year, in US$.")])
    assert "about $12,000" in transcript.text()
    assert "US$" in transcript.text()


# --------------------------------------------------------------------------- #
# Phrase times (transcription plan, appendix B.1: kept, no longer thrown away)
# --------------------------------------------------------------------------- #

_FIXTURE = [
    (1.0, 2.0, "Um, so the plan is ready."),
    (3.4, 1.5, "and the budget is about$12,000."),
    (5.2, 1.0, "Dear Ann comma"),
    (6.5, 1.0, "this is wrong."),
    (7.8, 1.0, "scratch that"),
    (9.0, 1.2, "see you soon period"),
    (14.0, 2.0, "A new thought new paragraph here."),
    (16.4, 0.4, "I think so."),
    (16.9, 0.5, "But maybe not."),
]


@pytest.mark.parametrize(
    ("model", "job", "expected"),
    [
        (
            "moonshine",
            {},
            "[00:00:01] Um, so the plan is ready and the budget is about $12,000. Dear Ann "
            "comma this is wrong. Scratch that see you soon period\n\n[00:00:14] A new thought "
            "new paragraph here. I think so but maybe not.",
        ),
        (
            "moonshine",
            {"obey_commands": True, "remove_fillers": True},
            "[00:00:01] So the plan is ready and the budget is about $12,000. Dear Ann, see you "
            "soon.\n\n[00:00:14] A new thought.\n\nHere. I think so but maybe not.",
        ),
        (
            "openai:gpt-transcribe",
            {},
            "[00:00:01] Um, so the plan is ready. and the budget is about $12,000. Dear Ann "
            "comma this is wrong. scratch that see you soon period\n\n[00:00:14] A new thought "
            "new paragraph here. I think so. But maybe not.",
        ),
    ],
)
def test_keeping_phrase_times_leaves_the_visible_text_byte_for_byte(model, job, expected) -> None:
    """Recorded from the pipeline before phrases were kept (2026-12-15)."""
    transcript, _sent = _run(_FIXTURE, seconds=20, model=model, **job)
    assert transcript.text(timestamps=True) == expected
    assert [p.start for p in transcript.paragraphs] == [1.0, 14.0]


def test_each_phrase_keeps_its_start_and_end_in_order_within_the_recording() -> None:
    transcript, _sent = _run(_FIXTURE, seconds=20)
    phrases = transcript.phrases
    assert [(p.start, p.end) for p in phrases] == [
        (1.0, 3.0),
        (3.4, 4.9),
        (5.2, 6.2),
        (6.5, 7.5),
        (7.8, 8.8),
        (9.0, 10.2),
        (14.0, 16.0),
        (16.4, 16.8),
        (16.9, 17.4),
    ]
    starts = [p.start for p in phrases]
    assert starts == sorted(starts)
    assert all(0.0 <= p.start <= p.end <= transcript.audio_seconds for p in phrases)
    for paragraph in transcript.paragraphs:
        assert paragraph.phrases[0].start == paragraph.start
        assert paragraph.end == paragraph.phrases[-1].end


def test_a_phrase_is_its_tidied_piece_of_the_paragraph() -> None:
    transcript, _sent = _run(_FIXTURE, seconds=20, obey_commands=True, remove_fillers=True)
    first, second = transcript.paragraphs
    # Tidied: fillers gone, the currency spaced, "comma" written, scratched phrase gone.
    assert [p.text for p in first.phrases] == [
        "So the plan is ready",
        "and the budget is about $12,000.",
        "Dear Ann,",
        "see you soon.",
    ]
    # A breath's full stop taken back from the phrase before when the next carries on.
    assert [p.text for p in second.phrases][-2:] == ["I think so", "but maybe not."]
    for paragraph in transcript.paragraphs:
        assert " ".join(p.text for p in paragraph.phrases) == paragraph.text


def test_openai_joined_phrases_run_from_the_first_start_to_the_last_end() -> None:
    phrases = [(float(start), 9.0, f"Part {start}.") for start in range(0, 100, 10)]
    phrases.append((105.0, 5.0, "After the pause."))
    transcript, sent = _run(phrases, seconds=120, model="openai:gpt-transcribe")
    assert len(sent) == 3
    assert [(p.start, p.end) for p in transcript.phrases] == [
        (0.0, 59.0),
        (60.0, 99.0),
        (105.0, 110.0),
    ]
    assert [len(p.phrases) for p in transcript.paragraphs] == [2, 1]


def test_paragraph_boundaries_do_not_move() -> None:
    phrases = [
        (float(start), 9.5, f"Part {index}.") for index, start in enumerate(range(0, 140, 10))
    ]
    transcript, _sent = _run(phrases, seconds=150)
    assert [p.start for p in transcript.paragraphs] == [0.0, 120.0]
    # Each paragraph ends where its last phrase does, not where the next begins.
    assert transcript.spans() == ((0.0, 119.5), (120.0, 139.5))


def test_a_phrase_past_the_end_of_the_sound_is_clamped_to_it() -> None:
    transcript, _sent = _run([(1.0, 2.0, "Hello."), (9.5, 1.0, "Goodbye.")], seconds=10)
    assert transcript.phrases[-1].end == transcript.audio_seconds == 10.0


def test_cues_are_one_per_phrase_in_milliseconds() -> None:
    from quill.core.podcasts.transcripts import TranscriptCue

    transcript, _sent = _run(_FIXTURE[:2] + _FIXTURE[6:], seconds=20)
    assert transcript.cues() == (
        TranscriptCue(1000, 3000, "Um, so the plan is ready"),
        TranscriptCue(3400, 4900, "and the budget is about $12,000."),
        TranscriptCue(14000, 16000, "A new thought new paragraph here."),
        TranscriptCue(16400, 16800, "I think so"),
        TranscriptCue(16900, 17400, "but maybe not."),
    )
    assert all(cue.speaker == "" for cue in transcript.cues())


def test_a_hand_built_paragraph_still_works_and_spans_to_the_next() -> None:
    from quill.core.podcasts.transcripts import TranscriptCue

    transcript = FileTranscript((Paragraph(0, "One."), Paragraph(5.0, "Two.")), 9.0, 1.0)
    assert transcript.paragraphs[0].phrases == () and transcript.paragraphs[0].end is None
    assert transcript.phrases == ()
    assert transcript.text() == "One.\n\nTwo."
    assert transcript.spans() == ((0, 5.0), (5.0, 9.0))
    assert transcript.cues() == (TranscriptCue(0, 5000, "One."), TranscriptCue(5000, 9000, "Two."))


def test_a_later_piece_failing_keeps_the_words_already_recognised() -> None:
    # #4694 row 48: the transcript used to be built only at the very end.
    np = _numpy()
    detector = _Phrases([(1.0, 2.0, "First thought."), (83.0, 2.0, "Never heard.")])

    def engine(_job: FileJob) -> tuple[Any, str]:
        def recognise(samples: Any) -> str:
            markers = [int(value) for value in dict.fromkeys(np.asarray(samples)) if value]
            words = " ".join(detector.words[marker] for marker in markers)
            if "Never" in words:
                raise file_transcribe.FileTranscribeError("OpenAI could not be reached.")
            return words

        return recognise, ""

    transcriber = FileTranscriber(
        FileJob(Path("talk.mp3"), "moonshine"),
        opener=lambda path: _source(90, path),
        segmenter=lambda: detector,
        engine=engine,
    )
    with pytest.raises(file_transcribe.FileTranscribeError) as caught:
        transcriber.run()
    assert caught.value.partial is not None
    assert caught.value.partial.text() == "First thought."
