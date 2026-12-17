"""Google Gemini Transcribe 1 as a file-transcription engine (plan 5a, appendix D).

No network: every request goes to a fake opener that plays Google's part, so
these tests pin the request shapes, the pieces with speakers on, the
stitching, and every failure sentence.
"""

from __future__ import annotations

import base64
import io
import json
import struct
import wave
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from quill.core.speech import gemini_transcribe as gt
from quill.core.speech import gemini_transcribe_api as api
from quill.core.speech import gemini_transcribe_pieces as gp
from quill.core.speech import gemini_transcribe_words as gw
from quill.core.speech.gemini_transcribe_api import HttpReply

KEY = "AIzaTESTKEY-123456"


# -- A fake Google -------------------------------------------------------------


class FakeGoogle:
    """Records every request and answers from a queue or a handler."""

    def __init__(self, handler: Any = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.queue: list[HttpReply] = []
        self.handler = handler

    def __call__(
        self, method: str, url: str, headers: Mapping[str, str], body: Any, timeout: float
    ) -> HttpReply:
        payload: Any = None
        if isinstance(body, bytes) and body[:1] == b"{":
            payload = json.loads(body)
        call = {"method": method, "url": url, "headers": dict(headers), "json": payload}
        call["body"] = body
        self.calls.append(call)
        if self.queue:
            return self.queue.pop(0)
        if self.handler is not None:
            return self.handler(call)
        return HttpReply(200, {}, b"{}")


def reply(status: int, payload: Any = None, headers: Mapping[str, str] | None = None) -> HttpReply:
    return HttpReply(status, dict(headers or {}), json.dumps(payload or {}).encode())


def done(text: str, words: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "id": "interactions/abc",
        "status": "completed",
        "steps": [
            {
                "type": "model_output",
                "content": [{"type": "text", "text": text, "annotations": words}],
            }
        ],
    }


def info(text: str, start: str, end: str, a: int, b: int, speaker: str = "") -> dict[str, Any]:
    out = {
        "type": "word_info",
        "text": text,
        "start_offset": start,
        "end_offset": end,
        "start_index": a,
        "end_index": b,
    }
    if speaker:
        out["speaker"] = speaker
    return out


def client(fake: FakeGoogle, **kwargs: Any) -> api.GeminiTranscribeClient:
    slept: list[float] = kwargs.pop("slept", [])
    return api.GeminiTranscribeClient(KEY, opener=fake, sleep=slept.append, **kwargs)


def write_wav(path: Path, samples: list[int], rate: int = 1000) -> Path:
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return path


@pytest.fixture(autouse=True)
def _no_safe_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)


# -- Request shape -------------------------------------------------------------


class TestRequestShape:
    def test_verbatim_word_times_and_no_speakers_by_default(self) -> None:
        config = api.build_transcription_config(speakers=False)
        assert config["mode"] == {"type": "verbatim", "timestamp_granularities": ["word"]}
        assert "language_codes" not in config and "custom_vocabulary" not in config

    def test_speakers_only_when_asked(self) -> None:
        config = api.build_transcription_config(speakers=True, language_codes=("en-US",))
        assert config["mode"]["diarization_mode"] == "speaker"
        assert config["language_codes"] == ["en-US"]

    def test_vocabulary_is_capped_at_a_thousand_and_deduplicated(self) -> None:
        terms = tuple(f"term {n}" for n in range(1500)) + ("Term 1",)
        config = api.build_transcription_config(speakers=False, vocabulary=terms)
        assert len(config["custom_vocabulary"]) == 1000
        assert config["custom_vocabulary"].count("term 1") == 1

    def test_body_and_background(self) -> None:
        audio = api.audio_part_uri("https://x/files/1", "audio/wav")
        body = api.build_interaction_body(audio, speakers=False, background=True)
        assert body["model"] == "gemini-transcribe-1"
        assert body["input"] == [
            {"type": "audio", "uri": "https://x/files/1", "mime_type": "audio/wav"}
        ]
        assert body["background"] is True and body["store"] is True
        assert "transcription_config" in body["generation_config"]
        assert api.build_interaction_body(audio, speakers=False)["store"] is False

    def test_key_goes_in_the_header_never_the_address(self) -> None:
        fake = FakeGoogle()
        fake.queue.append(reply(200, done("Hi.", [info("Hi", "0.1s", "0.3s", 0, 2)])))
        audio = api.audio_part_inline(b"RIFF", "audio/wav")
        client(fake).run(api.build_interaction_body(audio, speakers=False))
        call = fake.calls[0]
        assert call["method"] == "POST"
        assert call["url"] == "https://generativelanguage.googleapis.com/v1beta/interactions"
        assert call["headers"]["x-goog-api-key"] == KEY
        assert KEY not in call["url"]
        assert call["json"]["input"][0]["data"] == base64.b64encode(b"RIFF").decode()

    def test_upload_uses_the_resumable_files_api(self, tmp_path: Path) -> None:
        audio = tmp_path / "a.wav"
        audio.write_bytes(b"0" * 100)
        session = "https://generativelanguage.googleapis.com/upload/v1beta/files?upload_id=xyz"
        fake = FakeGoogle()
        fake.queue += [
            reply(200, {}, {"X-Goog-Upload-URL": session}),
            reply(
                200,
                {"file": {"name": "files/f1", "uri": "https://g/files/f1", "state": "PROCESSING"}},
            ),
            reply(200, {"name": "files/f1", "uri": "https://g/files/f1", "state": "ACTIVE"}),
        ]
        name, uri = client(fake).upload(audio, "audio/wav")
        assert (name, uri) == ("files/f1", "https://g/files/f1")
        start, send, poll = fake.calls
        assert start["url"].endswith("/upload/v1beta/files")
        assert start["headers"]["X-Goog-Upload-Command"] == "start"
        assert start["headers"]["X-Goog-Upload-Header-Content-Length"] == "100"
        assert send["url"] == session and send["body"] == audio
        assert "x-goog-api-key" not in send["headers"]  # the session address is enough
        assert send["headers"]["X-Goog-Upload-Command"] == "upload, finalize"
        assert poll["url"].endswith("/v1beta/files/f1")

    def test_an_upload_address_off_google_is_refused(self, tmp_path: Path) -> None:
        audio = tmp_path / "a.wav"
        audio.write_bytes(b"0")
        fake = FakeGoogle()
        fake.queue.append(reply(200, {}, {"X-Goog-Upload-URL": "https://evil.example/up"}))
        with pytest.raises(api.GeminiTranscribeError):
            client(fake).upload(audio, "audio/wav")
        assert len(fake.calls) == 1


# -- Pieces ----------------------------------------------------------------------


MIN = 60_000


class TestPieces:
    def test_short_recording_is_one_piece(self) -> None:
        assert gp.plan_pieces(10 * MIN, []) == [gp.Piece(0, 0, 10 * MIN, 0, 10 * MIN)]

    def test_no_piece_is_longer_than_fourteen_minutes(self) -> None:
        for duration in (14 * MIN + 1, 29 * MIN, 3 * 60 * MIN + 17):
            pieces = gp.plan_pieces(duration, [])
            assert all(p.length_ms <= 14 * MIN for p in pieces)
            assert all(p.length_ms <= gp.GOOGLE_SPEAKER_LIMIT_MS for p in pieces)
            assert pieces[0].start_ms == 0 and pieces[-1].end_ms == duration

    def test_cuts_go_in_silences(self) -> None:
        silences = [
            (5 * MIN, 5 * MIN + 400),
            (12 * MIN, 12 * MIN + 2000),
            (13 * MIN, 13 * MIN + 500),
        ]
        pieces = gp.plan_pieces(25 * MIN, silences)
        # The longest silence in the last third of the first piece's room.
        assert pieces[0].keep_until_ms == 12 * MIN + 1000
        assert pieces[1].keep_from_ms == 12 * MIN + 1000

    def test_pieces_overlap_by_about_five_seconds_and_keep_spans_tile(self) -> None:
        pieces = gp.plan_pieces(50 * MIN, [(n * MIN, n * MIN + 800) for n in range(1, 50)])
        for first, second in zip(pieces, pieces[1:], strict=False):
            assert first.end_ms - second.start_ms == gp.OVERLAP_MS
            assert first.keep_until_ms == second.keep_from_ms
            assert second.start_ms < second.keep_from_ms < first.end_ms

    def test_breaths_are_not_cut_points(self) -> None:
        pieces = gp.plan_pieces(20 * MIN, [(13 * MIN, 13 * MIN + 100)])
        assert pieces[0].keep_until_ms == 14 * MIN - gp.OVERLAP_MS // 2

    def test_silences_found_by_voice_detection(self, tmp_path: Path) -> None:
        loud = [8000 if n % 2 else -8000 for n in range(16000)]
        samples = loud + [0] * 16000 + loud  # one second of silence in the middle
        wav = write_wav(tmp_path / "s.wav", samples, rate=16000)
        silences = gp.find_silences(wav)
        assert len(silences) == 1
        start, end = silences[0]
        assert 950 <= start <= 1050 and 1950 <= end <= 2050

    def test_a_noisy_floor_is_read_against_itself(self) -> None:
        values = [3000.0] * 50 + [900.0] * 20 + [3000.0] * 50
        assert gp.silences_from_rms(values, 30) == [(1500, 2100)]

    def test_write_piece_copies_its_span(self, tmp_path: Path) -> None:
        wav = write_wav(tmp_path / "s.wav", list(range(3000)))
        out = gp.write_piece(wav, gp.Piece(0, 1000, 2000, 1000, 2000), tmp_path / "p.wav")
        with wave.open(str(out), "rb") as piece:
            frames = piece.readframes(piece.getnframes())
        assert struct.unpack("<1000h", frames)[0] == 1000


# -- Words -----------------------------------------------------------------------


class TestWords:
    def test_offsets(self) -> None:
        assert gw.parse_offset_ms("1.250s") == 1250
        assert gw.parse_offset_ms({"seconds": 2, "nanos": 500_000_000}) == 2500
        assert gw.parse_offset_ms(0.1) == 100
        assert gw.parse_offset_ms("junk") == 0

    def test_utf8_byte_offsets_become_character_offsets(self) -> None:
        text = "Café über naïve 東京."
        encoded = text.encode()

        def span(word: str) -> tuple[int, int]:
            a = encoded.index(word.encode())
            return a, a + len(word.encode())

        words = [
            info(w, f"{n}s", f"{n}.5s", *span(w))
            for n, w in enumerate(["Café", "über", "naïve", "東京"])
        ]
        _text, parsed = gw.words_from_interaction(done(text, words))
        assert [w.display for w in parsed] == ["Café ", "über ", "naïve ", "東京."]
        assert gw.group_into_cues(parsed)[0].text == text

    def test_byte_index_inside_a_character_rounds_outward(self) -> None:
        table = gw.utf8_char_table("aé")
        assert gw.utf8_char_index(table, 2) == 1
        assert gw.utf8_char_index(table, 2, round_up=True) == 2

    def test_shift(self) -> None:
        word = gw.GeminiWord(100, 200, "a", "a ")
        assert gw.shift_words([word], 60_000)[0].start_ms == 60_100

    def test_cues_break_at_pauses_sentences_and_speakers(self) -> None:
        def w(start: int, text: str, speaker: str = "S1") -> gw.GeminiWord:
            return gw.GeminiWord(start, start + 200, text.strip(" .?"), text, speaker)

        words = [
            w(0, "Hello "),
            w(300, "there "),
            w(600, "my "),
            w(900, "friend. "),
            w(1200, "Next "),
            w(1500, "bit "),
            w(3000, "after "),
            w(3300, "pause "),
            w(3600, "yes ", "S2"),
        ]
        cues = gw.group_into_cues(words)
        assert [c.text for c in cues] == [
            "Hello there my friend.",
            "Next bit",
            "after pause",
            "yes",
        ]
        assert cues[-1].speaker == "S2" and cues[0].start_ms == 0 and cues[0].end_ms == 1100


class TestStitching:
    def _word(self, start: int, text: str, speaker: str) -> gw.GeminiWord:
        return gw.GeminiWord(start, start + 300, text, text + " ", speaker)

    def test_overlap_words_are_kept_once(self) -> None:
        first = [self._word(t, f"w{t}", "spk:0") for t in range(0, 12_000, 1000)]
        second = [self._word(t, f"w{t}", "spk:0") for t in range(8000, 20_000, 1000)]
        words = gw.stitch_pieces(
            [(0, 12_500, 0, 10_000, first), (7500, 20_000, 10_000, 20_000, second)],
            speakers=False,
        )
        assert [w.text for w in words] == [f"w{t}" for t in range(0, 20_000, 1000)]
        assert all(w.speaker == "" for w in words)

    def test_speakers_are_matched_across_pieces(self) -> None:
        # Piece one: A is spk:0, B is spk:1. Piece two numbers them the other way.
        first = [
            self._word(t, f"w{t}", "spk:0" if t < 9000 else "spk:1") for t in range(0, 13_000, 1000)
        ]
        second = [
            self._word(t, f"w{t}", "spk:1" if t < 9000 else "spk:0")
            for t in range(8000, 20_000, 1000)
        ]
        words = gw.stitch_pieces(
            [(0, 13_000, 0, 10_500, first), (8000, 20_000, 10_500, 20_000, second)],
            speakers=True,
        )
        by_time = {w.start_ms: w.speaker for w in words}
        assert by_time[0] == by_time[8000] == "Speaker 1"
        assert by_time[9000] == by_time[19_000] == "Speaker 2"
        assert len(words) == 20

    def test_matcher_is_a_seam(self) -> None:
        seen: list[gw.SeamEvidence] = []

        def voice(evidence: gw.SeamEvidence) -> dict[str, str]:
            seen.append(evidence)
            return {"spk:7": "Speaker 1"}

        first = [self._word(0, "a", "spk:0")]
        second = [self._word(9000, "b", "spk:7")]
        words = gw.stitch_pieces(
            [(0, 6000, 0, 5000, first), (4000, 10_000, 5000, 10_000, second)],
            speakers=True,
            matcher=voice,
            audio_path=Path("x.wav"),
        )
        assert [w.speaker for w in words] == ["Speaker 1", "Speaker 1"]
        assert seen[0].known_speakers == ("Speaker 1",) and seen[0].audio_path == Path("x.wav")
        assert seen[0].new_labels == ("spk:7",)

    def test_an_unmatched_speaker_is_new(self) -> None:
        first = [self._word(0, "a", "spk:0")]
        second = [self._word(9000, "b", "spk:0")]
        words = gw.stitch_pieces(
            [(0, 6000, 0, 5000, first), (4000, 10_000, 5000, 10_000, second)], speakers=True
        )
        assert [w.speaker for w in words] == ["Speaker 1", "Speaker 2"]


# -- Errors, retries, Safe Mode, cancellation --------------------------------------


def _body() -> dict[str, Any]:
    return api.build_interaction_body(api.audio_part_inline(b"x", "audio/wav"), speakers=False)


class TestErrors:
    def test_429_is_retried_with_exponential_back_off(self) -> None:
        fake = FakeGoogle()
        busy = reply(429, {"error": {"status": "RESOURCE_EXHAUSTED"}})
        fake.queue += [busy, busy, busy, reply(200, done("Hi.", [info("Hi", "0s", "1s", 0, 2)]))]
        slept: list[float] = []
        answer = client(fake, slept=slept).run(_body())
        assert answer["status"] == "completed"
        assert sum(slept) == pytest.approx(2 + 4 + 8)

    def test_retry_after_is_honoured_and_capped(self) -> None:
        fake = FakeGoogle()
        fake.queue += [reply(503, {}, {"Retry-After": "500"}), reply(200, done("a", []))]
        slept: list[float] = []
        client(fake, slept=slept).run(_body())
        assert sum(slept) == pytest.approx(60)

    def test_busy_for_good_is_a_sentence(self) -> None:
        fake = FakeGoogle(lambda call: reply(429, {"error": {"status": "RESOURCE_EXHAUSTED"}}))
        with pytest.raises(api.GeminiBusy) as caught:
            client(fake, max_attempts=3).run(_body())
        assert len(fake.calls) == 3
        assert "300 requests a day" in caught.value.sentence

    def test_an_invalid_key_is_a_sentence_without_the_key(self) -> None:
        fake = FakeGoogle()
        bad = {
            "error": {
                "message": f"API key not valid: {KEY}",
                "status": "INVALID_ARGUMENT",
                "details": [{"reason": "API_KEY_INVALID"}],
            }
        }
        fake.queue.append(reply(400, bad))
        with pytest.raises(api.GeminiKeyRejected) as caught:
            client(fake).run(_body())
        assert KEY not in str(caught.value)
        assert "Choose Your AI" in caught.value.sentence

    def test_other_refusals_quote_google_without_the_key(self) -> None:
        error = api.failure_for(400, json.dumps({"error": {"message": f"bad {KEY}"}}).encode(), KEY)
        assert KEY not in str(error) and "[your key]" in str(error)

    def test_an_empty_answer_is_an_error_never_silence(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(gt, "_probe_ms", lambda _p: 1000)
        wav = write_wav(tmp_path / "a.wav", [0] * 1000)
        fake = FakeGoogle()
        fake.queue.append(reply(200, done("", [])))
        with pytest.raises(gt.GeminiEmptyAnswer):
            gt.transcribe_file(wav, client=client(fake), work_dir=tmp_path)

    def test_a_failed_job_is_an_error(self) -> None:
        fake = FakeGoogle()
        fake.queue.append(
            reply(200, {"id": "i1", "status": "failed", "error": {"message": "blocked"}})
        )
        with pytest.raises(api.GeminiTranscribeError, match="blocked"):
            client(fake).run(_body())

    def test_timeouts(self) -> None:
        def slow(*_args: Any) -> HttpReply:
            raise TimeoutError

        with pytest.raises(api.GeminiTimeout):
            api.GeminiTranscribeClient(KEY, opener=slow).run(_body())

    def test_unreachable(self) -> None:
        from urllib.error import URLError

        def down(*_args: Any) -> HttpReply:
            raise URLError("no route")

        with pytest.raises(api.GeminiTranscribeError, match="could not be reached"):
            api.GeminiTranscribeClient(KEY, opener=down).run(_body())

    def test_no_key(self) -> None:
        with pytest.raises(api.GeminiTranscribeError, match="No Google Gemini key"):
            api.GeminiTranscribeClient("  ")

    def test_safe_mode_refuses_before_anything(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("QUILL_SAFE_MODE", "1")
        fake = FakeGoogle()
        wav = write_wav(tmp_path / "a.wav", [0] * 10)
        with pytest.raises(gt.GeminiSafeMode):
            gt.transcribe_file(wav, client=client(fake))
        with pytest.raises(gt.GeminiSafeMode):
            client(fake).run(_body())
        assert fake.calls == []

    def test_every_error_is_coded_uniquely(self) -> None:
        classes = [
            api.GeminiTranscribeError,
            api.GeminiKeyRejected,
            api.GeminiBusy,
            api.GeminiEmptyAnswer,
            api.GeminiTimeout,
            api.GeminiCancelled,
            api.GeminiSafeMode,
        ]
        codes = [c.code for c in classes]
        assert len(set(codes)) == len(codes)
        assert all(code.startswith("QUILL-SPEECH-GEMINI-") for code in codes)


class TestPolling:
    def test_background_job_is_polled_cancelled_on_stop(self) -> None:
        stop = {"now": False}
        fake = FakeGoogle(
            lambda call: reply(200, {"id": "interactions/j1", "status": "in_progress"})
        )
        waits: list[float] = []

        def sleep(seconds: float) -> None:
            if len(fake.calls) >= 3:
                stop["now"] = True

        c = api.GeminiTranscribeClient(KEY, opener=fake, sleep=sleep, cancelled=lambda: stop["now"])
        body = api.build_interaction_body(
            api.audio_part_inline(b"x", "audio/wav"), speakers=False, background=True
        )
        with pytest.raises(api.GeminiCancelled):
            c.run(body, on_wait=waits.append)
        urls = [(call["method"], call["url"]) for call in fake.calls]
        assert (
            "POST",
            "https://generativelanguage.googleapis.com/v1beta/interactions/j1/cancel",
        ) in urls
        assert (
            "DELETE",
            "https://generativelanguage.googleapis.com/v1beta/interactions/j1",
        ) in urls
        assert ("GET", "https://generativelanguage.googleapis.com/v1beta/interactions/j1") in urls

    def test_background_job_completes_and_is_deleted(self) -> None:
        fake = FakeGoogle()
        fake.queue += [
            reply(200, {"id": "j2", "status": "in_progress"}),
            reply(200, {"id": "j2", "status": "in_progress"}),
            reply(200, {**done("Hi.", [info("Hi", "0s", "1s", 0, 2)]), "id": "j2"}),
        ]
        waits: list[float] = []
        ticks = iter(range(0, 1000, 5))
        c = client(fake, clock=lambda: float(next(ticks)))
        body = api.build_interaction_body(
            api.audio_part_inline(b"x", "audio/wav"), speakers=False, background=True
        )
        assert c.run(body, on_wait=waits.append)["status"] == "completed"
        assert len(waits) == 2 and waits == sorted(waits)
        assert fake.calls[-1]["method"] == "DELETE"

    def test_giving_up_is_a_timeout(self) -> None:
        fake = FakeGoogle(lambda call: reply(200, {"id": "j3", "status": "in_progress"}))
        ticks = iter(range(0, 100_000, 400))
        c = client(fake, clock=lambda: float(next(ticks)))
        body = api.build_interaction_body(
            api.audio_part_inline(b"x", "audio/wav"), speakers=False, background=True
        )
        with pytest.raises(api.GeminiTimeout):
            c.run(body, give_up_after_s=1000)


# -- The whole engine ---------------------------------------------------------------


def _fake_piece_google(call: dict[str, Any]) -> HttpReply:
    """Answers a piece: one word a second, its sample values telling the time.

    The test recording's samples hold the decisecond they are in, so the
    piece's first sample says where in the recording it starts. Speaker A
    talks in even minutes and B in odd ones; Google labels them afresh, and
    the other way round, in every second piece.
    """
    if call["method"] != "POST":
        return reply(200, {})
    data = base64.b64decode(call["json"]["input"][0]["data"])
    with wave.open(io.BytesIO(data), "rb") as wav:
        frames = wav.readframes(wav.getnframes())
        rate = wav.getframerate()
        count = wav.getnframes()
    start_ms = struct.unpack("<h", frames[:2])[0] * 100
    end_ms = start_ms + count * 1000 // rate
    flip = (start_ms // 60_000) % 2 == 1
    text_parts: list[str] = []
    annotations: list[dict[str, Any]] = []
    offset = 0
    for second in range(-(-start_ms // 1000), (end_ms - 500) // 1000 + 1):
        word = f"w{second}"
        speaker_b = (second // 60) % 2 == 1
        label = "spk:1" if speaker_b != flip else "spk:0"
        rel = second * 1000 - start_ms
        annotations.append(
            info(
                word,
                f"{(rel + 100) / 1000}s",
                f"{(rel + 400) / 1000}s",
                offset,
                offset + len(word),
                label,
            )
        )
        text_parts.append(word)
        offset += len(word) + 1
    return reply(200, done(" ".join(text_parts), annotations))


class TestTranscribeFile:
    def test_whole_file_without_speakers(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        wav = write_wav(tmp_path / "a.wav", [0] * 2000)
        monkeypatch.setattr(gt, "_probe_ms", lambda _p: 2000)
        fake = FakeGoogle()
        fake.queue.append(
            reply(
                200,
                done(
                    "Hello world.",
                    [info("Hello", "0.1s", "0.5s", 0, 5), info("world", "0.6s", "1.0s", 6, 11)],
                ),
            )
        )
        heard: list[tuple[float, str]] = []
        result = gt.transcribe_file(
            wav,
            client=client(fake),
            progress=lambda f, m: heard.append((f, m)),
            language="en-GB",
            vocabulary=["QUILL"],
        )
        assert [c.text for c in result.cues] == ["Hello world."]
        assert result.cues[0].speaker == "" and result.pieces == 1
        config = fake.calls[0]["json"]["generation_config"]["transcription_config"]
        assert config["language_codes"] == ["en-GB"] and config["custom_vocabulary"] == ["QUILL"]
        assert "diarization_mode" not in config["mode"]
        fractions = [f for f, _ in heard]
        assert fractions == sorted(fractions) and fractions[-1] == 1.0

    def test_large_files_are_uploaded_and_then_deleted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        wav = write_wav(tmp_path / "a.wav", [0] * 2000)
        monkeypatch.setattr(gt, "_probe_ms", lambda _p: 2000)
        monkeypatch.setattr(gt, "INLINE_LIMIT_BYTES", 10)
        fake = FakeGoogle()
        fake.queue += [
            reply(
                200, {}, {"x-goog-upload-url": "https://generativelanguage.googleapis.com/up?id=1"}
            ),
            reply(
                200, {"file": {"name": "files/z", "uri": "https://g/files/z", "state": "ACTIVE"}}
            ),
            reply(200, done("Hi.", [info("Hi", "0s", "1s", 0, 2)])),
        ]
        gt.transcribe_file(wav, client=client(fake))
        assert fake.calls[2]["json"]["input"][0]["uri"] == "https://g/files/z"
        assert fake.calls[-1]["method"] == "DELETE" and fake.calls[-1]["url"].endswith("/files/z")

    def test_speakers_over_forty_minutes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        minutes = 40
        samples = [n // 100 for n in range(minutes * 60 * 1000)]  # decisecond stamps
        source = write_wav(tmp_path / "talk.wav", samples)
        monkeypatch.setattr(gt, "_decode", lambda path, work: path)
        silences = [(m * MIN - 600, m * MIN + 600) for m in range(1, minutes)]
        fake = FakeGoogle(_fake_piece_google)
        heard: list[float] = []
        result = gt.transcribe_file(
            source,
            speakers=True,
            client=client(fake),
            silence_finder=lambda _p: silences,
            progress=lambda f, _m: heard.append(f),
            work_dir=tmp_path,
        )
        posts = [c for c in fake.calls if c["method"] == "POST"]
        assert result.pieces == len(posts) == 4
        for call in posts:  # never more than 14 minutes with speakers on
            data = base64.b64decode(call["json"]["input"][0]["data"])
            with wave.open(io.BytesIO(data), "rb") as wav:
                assert wav.getnframes() / wav.getframerate() <= 14 * 60
            assert (
                call["json"]["generation_config"]["transcription_config"]["mode"][
                    "diarization_mode"
                ]
                == "speaker"
            )
        words = [w.text for w in result.words]
        assert words == [f"w{s}" for s in range(minutes * 60)]  # each word once, in order
        for word in result.words:
            second = int(word.text[1:])
            assert word.start_ms == second * 1000 + 100
            expected = "Speaker 2" if (second // 60) % 2 else "Speaker 1"
            assert word.speaker == expected, word
        assert result.speakers == ("Speaker 1", "Speaker 2")
        assert heard == sorted(heard) and heard[-1] == 1.0
        assert all(cue.speaker for cue in result.cues)

    def test_cancelled_before_start(self, tmp_path: Path) -> None:
        wav = write_wav(tmp_path / "a.wav", [0] * 10)
        fake = FakeGoogle()
        with pytest.raises(gt.GeminiCancelled):
            gt.transcribe_file(wav, client=client(fake), cancelled=lambda: True)
        assert fake.calls == []

    def test_too_long_without_speakers(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        wav = write_wav(tmp_path / "a.wav", [0] * 10)
        monkeypatch.setattr(gt, "_probe_ms", lambda _p: 9 * 60 * MIN)
        with pytest.raises(gt.GeminiTranscribeError, match="8 hours"):
            gt.transcribe_file(wav, client=client(FakeGoogle()))


# -- Consent and cost -----------------------------------------------------------------


class TestConsentAndCost:
    def test_consent_text_is_appendix_d7_verbatim(self) -> None:
        assert gt.CONSENT_TEXT.startswith(
            "Google Gemini transcribes this recording on Google's servers using your Gemini key."
        )
        assert "people at Google may read them" in gt.CONSENT_TEXT
        assert gt.CONSENT_TEXT.endswith("For private recordings, choose a local engine.")

    def test_cost_sentences(self) -> None:
        assert gt.cost_sentence(58 * MIN) == (
            "This recording is 58 minutes: about 19 cents with Google Gemini on a paid key, "
            "or nothing on the free tier."
        )
        assert "1 hour 30 minutes: about 30 cents" in gt.cost_sentence(90 * MIN)
        assert "8 hours: about $1.60" in gt.cost_sentence(8 * 60 * MIN)
        assert "20 seconds: less than 1 cent with" in gt.cost_sentence(20_000)

    def test_mime_types(self) -> None:
        assert gt.mime_type_for(Path("a.MP3")) == "audio/mp3"
        assert gt.mime_type_for(Path("a.flac")) == "audio/flac"
        assert gt.mime_type_for(Path("a.wma")) is None
