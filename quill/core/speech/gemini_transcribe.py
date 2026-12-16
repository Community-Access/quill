"""Transcribing a recording with Google Gemini Transcribe 1, on the person's own key.

The engine behind "Google Gemini (your own key)" in the transcription plan
(section 5a and appendix D). Core only: wx-free and strict-typed; the window
that turns it on ("Set Up Cloud Transcription...") and its documentation come
later.

**What it uses.** Google's purpose-built transcription model,
``gemini-transcribe-1`` (Stable since 10 December 2026), through the
Interactions API. The key is the Gemini key already saved in Choose Your AI,
read with :func:`quill.core.assistant_ai.load_provider_api_key`; nothing new
is set up. The requests themselves are in
:mod:`quill.core.speech.gemini_transcribe_api`, with the shapes verified
against Google's guide.

**Without speakers** the whole recording goes in one request -- verbatim, with
word timestamps, up to 8 hours -- uploaded through the Files API when it is
more than a few megabytes, and run as a background job that QUILL polls when
it is long.

**With speakers** it is never sent more than 15 minutes at a time, because
past that Google's model silently merges speakers and drops words. The
recording is decoded, cut at silences QUILL's own voice detection finds into
pieces of 14 minutes or less that overlap by about five seconds
(:mod:`quill.core.speech.gemini_transcribe_pieces`), each piece is sent on its
own, and the words are shifted back into place, heard once across each
overlap, and given recording-wide speaker names
(:mod:`quill.core.speech.gemini_transcribe_words`). Gemini numbers speakers
afresh in every piece; matching them across a seam is a pluggable
:data:`~quill.core.speech.gemini_transcribe_words.SpeakerMatcher`, by word
identity in the overlap and optionally by voice with installed local models.

**What comes back** is :class:`GeminiTranscript`: phrase-sized
:class:`~quill.core.podcasts.transcripts.TranscriptCue` lines (start, end,
text, speaker), cut at pauses and sentence ends, which the shared transcript
builders take as they are, plus the timed words beneath them.

**Guarantees.** Refused in Safe Mode before anything is read or sent. The key
is only ever in a header. Every failure is one plain sentence (coded per
GATE-EC); an empty or declined answer is an error, never an empty
transcript. ``cancelled()`` is asked between every request and during every
wait, and ``progress(fraction, message)`` hears how far it has got. The
caller is responsible for consent: :data:`CONSENT_TEXT` is the wording, and
:func:`cost_sentence` says what a recording will cost before it is sent.
"""

from __future__ import annotations

import mimetypes
import shutil
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.speech.gemini_transcribe_api import (
    GEMINI_HOST,
    MODEL,
    GeminiBusy,
    GeminiCancelled,
    GeminiEmptyAnswer,
    GeminiKeyRejected,
    GeminiSafeMode,
    GeminiTimeout,
    GeminiTranscribeClient,
    GeminiTranscribeError,
    Progress,
    audio_part_inline,
    audio_part_uri,
    build_interaction_body,
    check_allowed,
)
from quill.core.speech.gemini_transcribe_pieces import (
    MAX_PIECE_MS,
    Piece,
    SilenceFinder,
    find_silences,
    plan_pieces,
    wav_duration_ms,
    write_piece,
)
from quill.core.speech.gemini_transcribe_words import (
    GeminiWord,
    SpeakerMatcher,
    group_into_cues,
    shift_words,
    stitch_pieces,
    words_from_interaction,
)

__all__ = [
    "CONSENT_TEXT",
    "GEMINI_HOST",
    "KIND",
    "MAX_RECORDING_MS",
    "MODEL",
    "USD_PER_HOUR",
    "GeminiBusy",
    "GeminiCancelled",
    "GeminiEmptyAnswer",
    "GeminiKeyRejected",
    "GeminiSafeMode",
    "GeminiTimeout",
    "GeminiTranscribeError",
    "GeminiTranscript",
    "cost_sentence",
    "estimate_cost_usd",
    "mime_type_for",
    "transcribe_file",
]

#: The provider kind, for the host-only kind list beside ``azure_mai``.
KIND = "gemini"

#: Google's ceiling for one request with word timestamps.
MAX_RECORDING_MS = 8 * 60 * 60 * 1000

#: About $0.11 for the audio plus the text it returns, on a paid key
#: (appendix D.4; re-check before release).
USD_PER_HOUR = 0.20

#: Recordings larger than this go through the Files API rather than inline.
INLINE_LIMIT_BYTES = 4 * 1024 * 1024

#: Longer than this, a request runs as a background job that QUILL polls.
BACKGROUND_AFTER_MS = 5 * 60 * 1000

#: Shown before a recording is sent (appendix D.7, item 8, verbatim).
CONSENT_TEXT = (
    "Google Gemini transcribes this recording on Google's servers using your Gemini "
    "key. If your key is on Google's free tier, Google may use the recording and "
    "transcript to improve its products, and people at Google may read them. Google "
    "asks that nothing sensitive, confidential, or personal be sent on the free tier. "
    "With billing turned on for your key, Google does not use them to improve its "
    "products, but keeps them for a limited time to check for misuse. For private "
    "recordings, choose a local engine."
)

#: The formats Google lists, by extension; anything else is decoded first.
_MIME_TYPES: dict[str, str] = {
    ".wav": "audio/wav",
    ".mp3": "audio/mp3",
    ".aiff": "audio/aiff",
    ".aif": "audio/aiff",
    ".aac": "audio/aac",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/ogg",
    ".flac": "audio/flac",
    ".m4a": "audio/m4a",
    ".webm": "audio/webm",
}


@dataclass(frozen=True, slots=True)
class GeminiTranscript:
    """One recording's transcript."""

    cues: tuple[TranscriptCue, ...]
    words: tuple[GeminiWord, ...]
    pieces: int
    speakers: tuple[str, ...]

    @property
    def text(self) -> str:
        return "\n".join(cue.spoken_label for cue in self.cues)


# -- Cost ------------------------------------------------------------------------


def estimate_cost_usd(duration_ms: int) -> float:
    """Approximate paid-key cost of a recording, in US dollars."""
    return max(0, duration_ms) / 3_600_000 * USD_PER_HOUR


def _spoken_duration(duration_ms: int) -> str:
    total_minutes = int(round(max(0, duration_ms) / 60_000))
    if total_minutes < 1:
        seconds = max(1, int(round(duration_ms / 1000)))
        return f"{seconds} second" + ("" if seconds == 1 else "s")
    hours, minutes = divmod(total_minutes, 60)
    parts: list[str] = []
    if hours:
        parts.append(f"{hours} hour" + ("" if hours == 1 else "s"))
    if minutes:
        parts.append(f"{minutes} minute" + ("" if minutes == 1 else "s"))
    return " ".join(parts)


def _spoken_money(usd: float) -> str:
    cents = int(round(usd * 100))
    if cents < 1:
        return "less than 1 cent"
    if cents < 100:
        return f"about {cents} cent" + ("" if cents == 1 else "s")
    return f"about ${cents / 100:.2f}"


def cost_sentence(duration_ms: int) -> str:
    """What a recording costs, said plainly: "This recording is 58 minutes: about
    19 cents with Google Gemini on a paid key, or nothing on the free tier."."""
    return (
        f"This recording is {_spoken_duration(duration_ms)}: "
        f"{_spoken_money(estimate_cost_usd(duration_ms))} with Google Gemini on a paid "
        "key, or nothing on the free tier."
    )


# -- Helpers ---------------------------------------------------------------------


def mime_type_for(path: Path) -> str | None:
    """The MIME type Google accepts for *path*, or None when it must be decoded."""
    known = _MIME_TYPES.get(path.suffix.lower())
    if known:
        return known
    guessed, _ = mimetypes.guess_type(path.name)
    return guessed if guessed in _MIME_TYPES.values() else None


def _load_key() -> str:
    from quill.core.assistant_ai import load_provider_api_key

    return load_provider_api_key("gemini") or ""


def _say(progress: Progress | None, fraction: float, message: str) -> None:
    if progress is not None:
        progress(max(0.0, min(1.0, fraction)), message)


def _send_audio(
    client: GeminiTranscribeClient,
    path: Path,
    mime_type: str,
    *,
    duration_ms: int,
    speakers: bool,
    languages: tuple[str, ...],
    vocabulary: tuple[str, ...],
    on_wait: Callable[[float], None] | None,
) -> dict[str, object]:
    """Send one file (whole recording or one piece) and return the finished answer."""
    uploaded = ""
    if path.stat().st_size > INLINE_LIMIT_BYTES:
        uploaded, uri = client.upload(path, mime_type)
        audio = audio_part_uri(uri, mime_type)
    else:
        audio = audio_part_inline(path.read_bytes(), mime_type)
    background = duration_ms <= 0 or duration_ms > BACKGROUND_AFTER_MS
    body = build_interaction_body(
        audio,
        speakers=speakers,
        language_codes=languages,
        vocabulary=vocabulary,
        background=background,
    )
    try:
        # Google's own guidance is real time or better; allow generously more.
        patience = 1800.0 + max(0, duration_ms) / 1000.0
        return client.run(body, on_wait=on_wait, give_up_after_s=patience)
    finally:
        if uploaded:
            client.delete_file(uploaded)


def _words_or_fail(answer: dict[str, object], duration_ms: int) -> list[GeminiWord]:
    _text, words = words_from_interaction(answer, duration_ms=duration_ms)
    if not words:
        raise GeminiEmptyAnswer(
            "Google Gemini sent back no transcript for this recording. It may have found "
            "no speech, or declined to transcribe it. Nothing was saved."
        )
    return words


def _decode(path: Path, work: Path) -> Path:
    from quill.core.speech.ffmpeg import TranscodeError, transcode_to_wav

    try:
        return transcode_to_wav(path, out_dir=work, timeout_seconds=3600.0)
    except TranscodeError as error:
        reason = str(error.args[0]) if error.args else ""
        raise GeminiTranscribeError(
            f"QUILL could not prepare this recording for Google Gemini. {reason}".strip()
        ) from None


def _probe_ms(path: Path) -> int:
    from quill.core.speech.ffmpeg import probe_duration_ms

    return probe_duration_ms(path)


# -- The entry point -------------------------------------------------------------


def transcribe_file(
    path: Path,
    *,
    speakers: bool = False,
    language: str = "",
    vocabulary: Sequence[str] = (),
    progress: Progress | None = None,
    cancelled: Callable[[], bool] | None = None,
    key: str | None = None,
    client: GeminiTranscribeClient | None = None,
    silence_finder: SilenceFinder | None = None,
    speaker_matcher: SpeakerMatcher | None = None,
    work_dir: Path | None = None,
) -> GeminiTranscript:
    """Transcribe *path* with Gemini Transcribe 1. Blocking: run it off the UI thread.

    *language* is a BCP-47 hint ("" or "auto" lets Google detect it);
    *vocabulary* is My Words (the first 1,000 terms are sent). *key* defaults
    to the saved Gemini key; *client*, *silence_finder* and *speaker_matcher*
    are seams for tests and for the later voice-matching step. Raises a
    :class:`GeminiTranscribeError` subclass with one plain sentence.
    """
    stop = cancelled or (lambda: False)
    check_allowed(stop)  # Safe Mode and Stop, before the key or the file is touched
    if client is None:
        client = GeminiTranscribeClient(key if key is not None else _load_key(), cancelled=stop)
    if not path.is_file():
        raise GeminiTranscribeError(f"The recording was not found: {path.name}")
    hint = language.strip()
    languages = () if hint.lower() in ("", "auto") else (hint,)
    terms = tuple(vocabulary)
    work = Path(tempfile.mkdtemp(prefix="quill_gemini_", dir=work_dir))
    try:
        if speakers:
            return _with_speakers(
                client, path, work, languages, terms, progress, silence_finder, speaker_matcher
            )
        return _whole(client, path, work, languages, terms, progress)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _whole(
    client: GeminiTranscribeClient,
    path: Path,
    work: Path,
    languages: tuple[str, ...],
    terms: tuple[str, ...],
    progress: Progress | None,
) -> GeminiTranscript:
    _say(progress, 0.0, "Preparing the recording for Google Gemini.")
    mime = mime_type_for(path)
    source = path
    if mime is None:
        source, mime = _decode(path, work), "audio/wav"
    duration = _probe_ms(source) if source is path else wav_duration_ms(source)
    if duration > MAX_RECORDING_MS:
        raise GeminiTranscribeError(
            "This recording is longer than 8 hours, the most Google Gemini transcribes in "
            "one request. Split it and transcribe the parts."
        )
    client.check()
    _say(progress, 0.05, "Sending the recording to Google Gemini.")

    def waited(seconds: float) -> None:
        expected = max(60.0, duration / 1000.0 / 10.0)
        _say(
            progress,
            0.1 + 0.85 * min(0.95, seconds / expected),
            f"Google Gemini is transcribing. {int(seconds)} seconds so far.",
        )

    answer = _send_audio(
        client,
        source,
        mime,
        duration_ms=duration,
        speakers=False,
        languages=languages,
        vocabulary=terms,
        on_wait=waited,
    )
    words = stitch_pieces(
        [(0, duration, 0, max(duration, 1), _words_or_fail(answer, duration))], speakers=False
    )
    _say(progress, 1.0, "Google Gemini finished the transcript.")
    return GeminiTranscript(tuple(group_into_cues(words)), tuple(words), 1, ())


def _with_speakers(
    client: GeminiTranscribeClient,
    path: Path,
    work: Path,
    languages: tuple[str, ...],
    terms: tuple[str, ...],
    progress: Progress | None,
    silence_finder: SilenceFinder | None,
    speaker_matcher: SpeakerMatcher | None,
) -> GeminiTranscript:
    _say(progress, 0.0, "Preparing the recording for Google Gemini.")
    decoded = _decode(path, work)
    duration = wav_duration_ms(decoded)
    if duration <= 0:
        raise GeminiEmptyAnswer("This recording has no audio to transcribe.")
    if duration > MAX_RECORDING_MS:
        raise GeminiTranscribeError("Google Gemini takes recordings up to 8 hours long.")
    client.check()
    pieces: list[Piece]
    if duration <= MAX_PIECE_MS:
        pieces = plan_pieces(duration, [])
    else:
        _say(progress, 0.02, "Finding the pauses to cut the recording at.")
        pieces = plan_pieces(duration, (silence_finder or find_silences)(decoded))
    total = len(pieces)
    results: list[tuple[int, int, int, int, Sequence[GeminiWord]]] = []
    for piece in pieces:
        client.check()
        share = 0.05 + 0.9 * piece.index / total
        label = f"Google Gemini is transcribing part {piece.index + 1} of {total}."
        _say(progress, share, label)
        piece_path = write_piece(decoded, piece, work / f"piece_{piece.index:03d}.wav")

        def waited(seconds: float, share: float = share, label: str = label) -> None:
            _say(progress, share + 0.9 / total * min(0.9, seconds / 120.0), label)

        answer = _send_audio(
            client,
            piece_path,
            "audio/wav",
            duration_ms=piece.length_ms,
            speakers=True,
            languages=languages,
            vocabulary=terms,
            on_wait=waited,
        )
        piece_path.unlink(missing_ok=True)
        words = shift_words(_words_or_fail(answer, piece.length_ms), piece.start_ms)
        results.append((
            piece.start_ms,
            piece.end_ms,
            piece.keep_from_ms,
            piece.keep_until_ms,
            words,
        ))
    words = stitch_pieces(results, speakers=True, matcher=speaker_matcher, audio_path=decoded)
    names = tuple(dict.fromkeys(w.speaker for w in words if w.speaker))
    _say(progress, 1.0, "Google Gemini finished the transcript.")
    return GeminiTranscript(tuple(group_into_cues(words)), tuple(words), total, names)
