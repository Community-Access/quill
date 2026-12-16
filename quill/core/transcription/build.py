"""Building a :class:`TranscriptDocument` from what the apps already have.

* :func:`from_cues` -- feed transcripts (VTT, SRT, Podcasting 2.0 JSON) and
  anything else that arrives as :class:`TranscriptCue` lines. Consecutive
  cues from one speaker merge into a turn; a long turn breaks into
  paragraphs at pauses, with a ceiling of about 90 seconds; back-channels
  ("yeah", "mm-hmm" under about a second, while somebody else is talking)
  are kept, folded in or dropped; unnamed speakers are numbered in the order
  they are first heard.
* :func:`from_file_transcript` -- Transcribe a Recording's result, with real
  speakers when Find speakers found them.
* :func:`from_paragraphs` -- today's Transcribe a Recording output
  (``file_transcribe.Paragraph(start, text)``): no speakers, so one turn per
  paragraph by the unknown speaker, which renders with no label.
* :func:`with_sections_from_chapters` -- headings from Cast's chapters.
* Speakers from a diarizer: :mod:`quill.core.transcription.speakers`.

Pure and wx-free.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from typing import Protocol

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription.document import (
    UNKNOWN_SPEAKER_ID,
    Aside,
    Paragraph,
    Section,
    Speaker,
    TranscriptDocument,
    TranscriptMeta,
    Turn,
)

__all__ = [
    "BACK_CHANNEL_CHOICES",
    "BACK_CHANNEL_WORDS",
    "BuildOptions",
    "from_cues",
    "from_file_transcript",
    "from_paragraphs",
    "is_back_channel_text",
    "with_sections_from_chapters",
]

BACK_CHANNEL_CHOICES: tuple[str, ...] = ("keep", "fold", "drop")

#: Words that, alone and brief, acknowledge rather than take the floor.
BACK_CHANNEL_WORDS: frozenset[str] = frozenset(
    {
        "yeah", "yes", "yep", "yup", "yah", "mm", "mmm", "mm-hmm", "mhm", "mm-hm",
        "hmm", "hm", "uh-huh", "uh huh", "uh", "um", "right", "okay", "ok", "sure",
        "wow", "oh", "ah", "aha", "exactly", "true", "totally", "absolutely",
        "really", "cool", "nice", "i see", "got it", "indeed", "definitely",
    }
)  # fmt: skip

_GENERIC_SPEAKER = re.compile(r"^\s*(?:speaker|spk|voice)[\s_-]*\d+\s*$", re.IGNORECASE)
_PUNCTUATION = re.compile(r"[^\w\s-]+")
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class BuildOptions:
    """How cues become turns and paragraphs."""

    #: keep: a back-channel is its own turn. fold: it is kept inside the
    #: speaker's paragraph as an aside (full verbatim writes it, clean does
    #: not) and does not break their turn. drop: it is removed.
    back_channels: str = "fold"
    back_channel_max_ms: int = 1000
    #: A paragraph is broken at the next cue once it runs this long. 0 never
    #: breaks a turn into paragraphs.
    paragraph_ceiling_ms: int = 90_000
    #: ...or earlier, at a silence at least this long, once it has run
    #: ``paragraph_min_ms``.
    paragraph_pause_ms: int = 1500
    paragraph_min_ms: int = 20_000
    back_channel_words: frozenset[str] = field(default=BACK_CHANNEL_WORDS)
    # For a reader, a chapter boundary starts a fresh turn even during a monologue.
    split_at_sections: bool = False

    def __post_init__(self) -> None:
        if self.back_channels not in BACK_CHANNEL_CHOICES:
            raise ValueError(
                f"back_channels must be one of {', '.join(BACK_CHANNEL_CHOICES)}, "
                f"not {self.back_channels!r}"
            )


def _normalise(text: str) -> str:
    return _SPACES.sub(" ", _PUNCTUATION.sub(" ", text.casefold())).strip()


def is_back_channel_text(text: str, words: frozenset[str] = BACK_CHANNEL_WORDS) -> bool:
    """Whether *text* is only acknowledgement ("Yeah.", "Mm-hmm, right.")."""
    phrase = _normalise(text)
    if not phrase:
        return False
    if phrase in words:
        return True
    tokens = phrase.replace(",", " ").split()
    return 0 < len(tokens) <= 3 and all(token in words for token in tokens)


def _clean_text(text: str) -> str:
    return _SPACES.sub(" ", text).strip()


def _end(cue: TranscriptCue) -> int:
    """The cue's end, or its start when the end is unknown or earlier."""
    return cue.end_ms if cue.end_ms > cue.start_ms else cue.start_ms


class _Speakers:
    """Numbers speakers in order of first appearance; keeps a name when real."""

    def __init__(self) -> None:
        self.by_key: dict[str, Speaker] = {}

    def id_for(self, raw: str) -> str:
        name = raw.strip()
        if not name:
            return UNKNOWN_SPEAKER_ID
        key = name.casefold()
        found = self.by_key.get(key)
        if found is None:
            number = len(self.by_key) + 1
            found = Speaker(
                id=f"s{number}",
                label=f"Speaker {number}",
                name="" if _GENERIC_SPEAKER.match(name) else name,
            )
            self.by_key[key] = found
        return found.id

    def mapping(self) -> dict[str, Speaker]:
        return {speaker.id: speaker for speaker in self.by_key.values()}


def _classify(cues: Sequence[TranscriptCue], options: BuildOptions) -> list[str]:
    """ "turn", "aside" or "drop" for each cue."""
    kinds: list[str] = []
    floor = ""  # who holds the floor (casefolded), as of the last turn cue
    for index, cue in enumerate(cues):
        speaker = cue.speaker.strip().casefold()
        following = cues[index + 1].speaker.strip().casefold() if index + 1 < len(cues) else None
        duration = cue.end_ms - cue.start_ms
        back_channel = (
            options.back_channels != "keep"
            and bool(speaker)
            and bool(floor)
            and speaker != floor
            and following != speaker
            and 0 < duration <= options.back_channel_max_ms
            and is_back_channel_text(cue.text, options.back_channel_words)
        )
        if back_channel:
            kinds.append("aside" if options.back_channels == "fold" else "drop")
            continue
        kinds.append("turn")
        floor = speaker
    return kinds


@dataclass
class _Draft:
    start_ms: int
    end_ms: int
    texts: list[str] = field(default_factory=list)
    asides: list[Aside] = field(default_factory=list)

    def freeze(self) -> Paragraph:
        return Paragraph(
            start_ms=self.start_ms,
            end_ms=self.end_ms,
            text=" ".join(self.texts),
            asides=tuple(self.asides),
        )


def _breaks(draft: _Draft, cue: TranscriptCue, options: BuildOptions) -> bool:
    if options.paragraph_ceiling_ms <= 0:
        return False
    running = cue.start_ms - draft.start_ms
    if running >= options.paragraph_ceiling_ms:
        return True
    gap = cue.start_ms - draft.end_ms
    return gap >= options.paragraph_pause_ms and running >= options.paragraph_min_ms


def from_cues(
    cues: Sequence[TranscriptCue],
    meta: TranscriptMeta | None = None,
    sections: Sequence[Section] | None = None,
    options: BuildOptions | None = None,
) -> TranscriptDocument:
    """A transcript from timed cues, merged into turns and paragraphs."""
    options = options or BuildOptions()
    cleaned = sorted(
        (replace(cue, text=_clean_text(cue.text)) for cue in cues if cue.text and cue.text.strip()),
        key=lambda cue: cue.start_ms,
    )
    kinds = _classify(cleaned, options)
    numbering = _Speakers()
    for cue, kind in zip(cleaned, kinds, strict=True):
        if kind != "drop":
            numbering.id_for(cue.speaker)

    turns: list[Turn] = []
    boundaries = sorted(s.start_ms for s in sections or ()) if options.split_at_sections else []
    speaker_id: str | None = None
    drafts: list[_Draft] = []

    def close() -> None:
        if speaker_id is None or not drafts:
            return
        paragraphs = tuple(draft.freeze() for draft in drafts)
        turns.append(
            Turn(
                speaker_id=speaker_id,
                start_ms=paragraphs[0].start_ms,
                end_ms=max(p.end_ms for p in paragraphs),
                paragraphs=paragraphs,
            )
        )

    for cue, kind in zip(cleaned, kinds, strict=True):
        if kind == "drop":
            continue
        cue_speaker = numbering.id_for(cue.speaker)
        if kind == "aside" and drafts:
            drafts[-1].asides.append(Aside(cue_speaker, cue.start_ms, _end(cue), cue.text))
            continue
        new_section = bool(boundaries and drafts) and (
            bisect_right(boundaries, cue.start_ms) != bisect_right(boundaries, drafts[0].start_ms)
        )
        if cue_speaker != speaker_id or new_section:
            close()
            speaker_id = cue_speaker
            drafts = [_Draft(cue.start_ms, _end(cue), [cue.text])]
            continue
        if _breaks(drafts[-1], cue, options):
            drafts.append(_Draft(cue.start_ms, _end(cue), [cue.text]))
        else:
            drafts[-1].texts.append(cue.text)
            drafts[-1].end_ms = max(drafts[-1].end_ms, _end(cue))
    close()

    return TranscriptDocument(
        meta=meta or TranscriptMeta(),
        speakers=numbering.mapping(),
        sections=tuple(sections or ()),
        turns=tuple(turns),
    )


class _ParagraphLike(Protocol):
    """``file_transcribe.Paragraph``: start in seconds, and the words."""

    @property
    def start(self) -> float: ...
    @property
    def text(self) -> str: ...


def from_paragraphs(
    paragraphs: Sequence[_ParagraphLike],
    meta: TranscriptMeta | None = None,
    sections: Sequence[Section] | None = None,
) -> TranscriptDocument:
    """Transcribe a Recording's paragraphs: one unlabelled turn each.

    A paragraph ends where the next begins; the last ends at the recording's
    length when that is known, else where it starts (unknown).
    """
    meta = meta or TranscriptMeta()
    kept = [(round(float(p.start) * 1000), _clean_text(p.text)) for p in paragraphs]
    kept = [(start, text) for start, text in kept if text]
    turns: list[Turn] = []
    for index, (start, text) in enumerate(kept):
        if index + 1 < len(kept):
            end = kept[index + 1][0]
        else:
            end = meta.duration_ms if meta.duration_ms else start
        end = max(end, start)
        turns.append(
            Turn(
                speaker_id=UNKNOWN_SPEAKER_ID,
                start_ms=start,
                end_ms=end,
                paragraphs=(Paragraph(start_ms=start, end_ms=end, text=text),),
            )
        )
    return TranscriptDocument(meta=meta, sections=tuple(sections or ()), turns=tuple(turns))


class _FileTranscriptLike(Protocol):
    """``file_transcript.FileTranscript``: its paragraphs, length and cues."""

    @property
    def paragraphs(self) -> Sequence[_ParagraphLike]: ...
    @property
    def audio_seconds(self) -> float: ...
    @property
    def speakers(self) -> Sequence[str]: ...
    def cues(self) -> Sequence[TranscriptCue]: ...


def from_file_transcript(
    transcript: _FileTranscriptLike,
    meta: TranscriptMeta | None = None,
    sections: Sequence[Section] | None = None,
) -> TranscriptDocument:
    """Transcribe a Recording's result as a transcript.

    With speakers found (Find speakers), every phrase is a cue carrying its
    "Speaker N", so the document has real speakers and turns
    (:func:`from_cues`); without them it is :func:`from_paragraphs`, as before.
    The recording's length fills ``meta.duration_ms`` when *meta* leaves it 0.
    """
    meta = meta or TranscriptMeta()
    if not meta.duration_ms and transcript.audio_seconds > 0:
        meta = replace(meta, duration_ms=round(transcript.audio_seconds * 1000))
    if transcript.speakers:
        return from_cues(transcript.cues(), meta=meta, sections=sections)
    return from_paragraphs(transcript.paragraphs, meta=meta, sections=sections)


class _ChapterLike(Protocol):
    """Cast's ``PodcastChapter`` (and ``ChapterRow``, ``PscChapter``)."""

    @property
    def start_ms(self) -> int: ...
    @property
    def title(self) -> str: ...


def with_sections_from_chapters(
    doc: TranscriptDocument, chapters: Iterable[_ChapterLike]
) -> TranscriptDocument:
    """*doc* with one section per chapter, replacing any it had.

    An untitled chapter becomes "Chapter N", so its heading still says
    something and the contents still has an entry for it.
    """
    ordered = sorted(chapters, key=lambda chapter: int(chapter.start_ms))
    sections = tuple(
        Section(
            title=_clean_text(chapter.title or "") or f"Chapter {number}",
            start_ms=max(0, int(chapter.start_ms)),
            origin="chapter",
        )
        for number, chapter in enumerate(ordered, start=1)
    )
    return replace(doc, sections=sections)
