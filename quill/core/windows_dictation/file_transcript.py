"""What Transcribe a Recording produces: phrases, paragraphs and the transcript.

The pipeline (:mod:`~quill.core.windows_dictation.file_transcribe`) cuts a
recording into phrases where its speakers pause, and each phrase knows where it
starts and ends. Those times are kept here, so a transcript is not only text
but a list of timed lines that clips, chapters and search can follow
(transcription plan, section 2 and appendix B.1).

* A :class:`Phrase` is one recognised phrase: ``start`` and ``end`` in seconds
  into the recording, in the order spoken, and its text *as written into the
  paragraph* -- after filler removal, My Words and Phrases and the composer's
  spacing and capitals. A paragraph's text is exactly its phrases' written
  pieces put back together, so the visible transcript is unchanged; a phrase
  sent to OpenAI as part of a joined minute is one phrase, from the first
  joined phrase's start to the last one's end.
* A :class:`Paragraph` is still ``Paragraph(start, text)`` for every caller;
  ``phrases`` is extra and empty when a paragraph was built by hand.
* :meth:`FileTranscript.cues` hands the phrases on as Cast's
  ``TranscriptCue`` (milliseconds), one per phrase.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.podcasts.transcripts import TranscriptCue

__all__ = ["FileTranscript", "Paragraph", "Phrase", "clamp_phrases", "timestamp"]


@dataclass(frozen=True, slots=True)
class Phrase:
    """One recognised phrase: seconds into the recording, and its written text."""

    start: float
    end: float
    text: str
    #: ``"Speaker 1"``... when speakers were found; ``""`` otherwise.
    speaker: str = ""


@dataclass(frozen=True, slots=True)
class Paragraph:
    start: float  # seconds into the recording
    text: str
    #: The phrases it was written from, in the order spoken (empty when built by hand).
    phrases: tuple[Phrase, ...] = field(default=())
    #: Who said it, when speakers were found (every phrase in it is theirs).
    speaker: str = ""

    @property
    def end(self) -> float | None:
        """Where its last phrase ends, or None when it has no phrases."""
        return self.phrases[-1].end if self.phrases else None


def timestamp(seconds: float) -> str:
    """``[00:01:23]``: hours, minutes and seconds into the recording."""
    whole = max(0, int(seconds))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"[{hours:02d}:{minutes:02d}:{secs:02d}]"


def _ms(seconds: float) -> int:
    return max(0, round(seconds * 1000))


@dataclass(frozen=True, slots=True)
class FileTranscript:
    """What came out, and how long it took."""

    paragraphs: tuple[Paragraph, ...]
    audio_seconds: float
    elapsed_seconds: float
    #: A sentence when a downloaded model gave way to the built-in one.
    notice: str = ""

    def text(self, timestamps: bool = False) -> str:
        """The paragraphs, a blank line apart. When speakers were found, a
        paragraph where the speaker changes starts ``Speaker 2:``; without
        them the text is exactly as before."""
        rows: list[str] = []
        previous = ""
        # A sole automatic label adds nothing to plain text. Retain it in
        # timed cues and always preserve an actual name, even for one voice.
        label = self.speakers != ("Speaker 1",)
        for paragraph in self.paragraphs:
            body = paragraph.text
            if label and paragraph.speaker and paragraph.speaker != previous:
                body = f"{paragraph.speaker}: {body}"
            previous = paragraph.speaker or previous
            rows.append(f"{timestamp(paragraph.start)} {body}" if timestamps else body)
        return "\n\n".join(rows)

    @property
    def speakers(self) -> tuple[str, ...]:
        """The speakers found, in the order first heard (empty when none were)."""
        return tuple(dict.fromkeys(p.speaker for p in self.paragraphs if p.speaker))

    @property
    def words(self) -> int:
        return sum(len(paragraph.text.split()) for paragraph in self.paragraphs)

    @property
    def phrases(self) -> tuple[Phrase, ...]:
        """Every phrase of every paragraph, in the order spoken."""
        return tuple(phrase for paragraph in self.paragraphs for phrase in paragraph.phrases)

    def spans(self) -> tuple[tuple[float, float], ...]:
        """``(start, end)`` in seconds for each paragraph.

        The end is where its last phrase ends; a paragraph built without
        phrases ends where the next one starts (or the recording does).
        """
        nexts = [p.start for p in self.paragraphs[1:]] + [float(self.audio_seconds)]
        return tuple(
            (p.start, max(p.start, p.end if p.end is not None else after))
            for p, after in zip(self.paragraphs, nexts, strict=True)
        )

    def cues(self) -> tuple[TranscriptCue, ...]:
        """One Cast ``TranscriptCue`` per phrase, in milliseconds, in the order spoken.

        A paragraph built without phrases becomes one cue over its :meth:`spans`.
        Each cue carries its phrase's speaker (``""`` when none were found).
        """
        from quill.core.podcasts.transcripts import TranscriptCue

        out: list[TranscriptCue] = []
        for paragraph, (start, end) in zip(self.paragraphs, self.spans(), strict=True):
            timed = paragraph.phrases or (Phrase(start, end, paragraph.text, paragraph.speaker),)
            out.extend(
                TranscriptCue(_ms(p.start), _ms(p.end), p.text, p.speaker or paragraph.speaker)
                for p in timed
            )
        return tuple(out)


def clamp_phrases(paragraphs: tuple[Paragraph, ...], audio: float) -> tuple[Paragraph, ...]:
    """*paragraphs* with no phrase ending past *audio* seconds (when it is known).

    The voice detector pads the recording's last window with quiet, so the
    final phrase can run a few milliseconds past the end of the sound.
    """
    if audio <= 0:
        return paragraphs

    def clamp(phrase: Phrase) -> Phrase:
        if phrase.end <= audio:
            return phrase
        return replace(phrase, start=min(phrase.start, audio), end=audio)

    return tuple(
        replace(paragraph, phrases=tuple(clamp(phrase) for phrase in paragraph.phrases))
        for paragraph in paragraphs
    )
