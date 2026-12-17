"""The structured transcript: who spoke, when, and in which section.

One :class:`TranscriptDocument` replaces the four text conventions QUILL grew
for transcripts (appendix C.0 of the transcription plan): every app builds one
(:mod:`quill.core.transcription.build`) and every format renders one
(:mod:`quill.core.transcription.export`).

Shape (plan appendix C.4)::

    TranscriptDocument
      meta:     TranscriptMeta(title, show, source_url, audio_url, duration_ms,
                               language, automatic, engine, created)
      speakers: {id: Speaker(id, label="Speaker 1", name="", role="")}
      sections: (Section(title, start_ms, origin),)
      turns:    (Turn(speaker_id, start_ms, end_ms, paragraphs=(Paragraph,)),)
      extras:   TranscriptExtras(summary, actions, highlights, keywords)

Everything is frozen. Changing a transcript (renaming a speaker, adding
sections) returns a new document, so a reader holding the old one is never
surprised and an undo is just the previous value.

**Hiding never throws anything away** (C.6): speakers and times always live
here; only the renderer's options decide what is written.

Pure: no wx, no filesystem, no clock (``created`` is whatever the builder was
given).
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any

from quill.core.error_codes import CodedError

__all__ = [
    "ORIGINS",
    "SCHEMA_VERSION",
    "UNKNOWN_SPEAKER_ID",
    "Aside",
    "Paragraph",
    "Section",
    "Speaker",
    "TranscriptDocument",
    "TranscriptExtras",
    "TranscriptFormatError",
    "TranscriptMeta",
    "Turn",
]

#: Bumped whenever the JSON shape changes incompatibly. A cache written by
#: another version is refused rather than half-read; the caller rebuilds it.
SCHEMA_VERSION = 1

#: Where a section came from: the show's chapters, an AI topic pass, the
#: listener, or a fixed every-N-minutes split.
ORIGINS: tuple[str, ...] = ("chapter", "ai", "manual", "interval")

#: The speaker of a transcript that has no speaker information at all
#: (today's Transcribe a Recording). It is never in ``speakers`` and renders
#: with no label, rather than inventing a "Speaker 1" nobody identified.
UNKNOWN_SPEAKER_ID = ""


class TranscriptFormatError(CodedError):
    """A cached transcript could not be read back (wrong schema or damaged)."""

    code = "QUILL-TRANSCRIPTION-DOCUMENT-FORMAT"


@dataclass(frozen=True, slots=True)
class Speaker:
    """One voice. ``label`` is the number it was given, ``name`` who it is."""

    id: str
    label: str = "Speaker 1"
    name: str = ""
    role: str = ""

    @property
    def display_name(self) -> str:
        """The name if somebody set one, else the numbered label."""
        return self.name.strip() or self.label.strip()

    @property
    def described(self) -> str:
        """``Dana Lee, host`` or ``Speaker 3``: the speakers-list entry."""
        role = self.role.strip()
        return f"{self.display_name}, {role}" if role else self.display_name


@dataclass(frozen=True, slots=True)
class Section:
    """A heading in the transcript: a chapter, an AI topic, or the listener's."""

    title: str
    start_ms: int
    origin: str = "chapter"


@dataclass(frozen=True, slots=True)
class Aside:
    """A back-channel ("mm-hmm") folded into another speaker's paragraph.

    Kept so full verbatim can still write it; clean verbatim leaves it out.
    """

    speaker_id: str
    start_ms: int
    end_ms: int
    text: str


@dataclass(frozen=True, slots=True)
class Paragraph:
    """A stretch of one turn, broken at a pause. ``end_ms`` 0 means unknown."""

    start_ms: int
    end_ms: int
    text: str
    asides: tuple[Aside, ...] = ()


@dataclass(frozen=True, slots=True)
class Turn:
    """Everything one speaker said before somebody else spoke."""

    speaker_id: str
    start_ms: int
    end_ms: int
    paragraphs: tuple[Paragraph, ...] = ()

    @property
    def text(self) -> str:
        """The turn's words, paragraphs joined by a space."""
        return " ".join(p.text for p in self.paragraphs if p.text)


@dataclass(frozen=True, slots=True)
class TranscriptMeta:
    """What the transcript is of. ``duration_ms`` None means unknown."""

    title: str = ""
    show: str = ""
    source_url: str = ""
    audio_url: str = ""
    duration_ms: int | None = None
    language: str = ""  # BCP-47, e.g. "en-GB"
    automatic: bool = False
    engine: str = ""
    created: str = ""  # ISO 8601, set by whoever built it


@dataclass(frozen=True, slots=True)
class TranscriptExtras:
    """What an AI pass (or a publisher) added around the words."""

    summary: str = ""
    actions: tuple[str, ...] = ()
    highlights: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()


def _frozen_speakers(speakers: Mapping[str, Speaker]) -> Mapping[str, Speaker]:
    return MappingProxyType(dict(speakers))


@dataclass(frozen=True)
class TranscriptDocument:
    """A whole transcript. Build one with :mod:`.build`; never mutate it."""

    meta: TranscriptMeta = field(default_factory=TranscriptMeta)
    speakers: Mapping[str, Speaker] = field(default_factory=dict)
    sections: tuple[Section, ...] = ()
    turns: tuple[Turn, ...] = ()
    extras: TranscriptExtras = field(default_factory=TranscriptExtras)

    def __post_init__(self) -> None:
        object.__setattr__(self, "speakers", _frozen_speakers(self.speakers))
        object.__setattr__(self, "turns", tuple(self.turns))
        ordered = tuple(sorted(self.sections, key=lambda s: s.start_ms))
        object.__setattr__(self, "sections", ordered)

    # -- speakers -----------------------------------------------------------

    def speaker(self, speaker_id: str) -> Speaker:
        """The speaker with *speaker_id*; an unlabelled one when unknown."""
        found = self.speakers.get(speaker_id)
        return found if found is not None else Speaker(id=speaker_id, label="")

    def display_name(self, speaker_id: str) -> str:
        """The name to write for *speaker_id*, or "" for the unknown speaker."""
        return self.speaker(speaker_id).display_name

    def rename_speaker(
        self, speaker_id: str, name: str, *, role: str | None = None
    ) -> TranscriptDocument:
        """A copy with *speaker_id* called *name* everywhere ("" restores the label).

        Raises :class:`KeyError` for a speaker the transcript does not have.
        """
        current = self.speakers[speaker_id]
        renamed = replace(
            current,
            name=name.strip(),
            role=current.role if role is None else role.strip(),
        )
        speakers = dict(self.speakers)
        speakers[speaker_id] = renamed
        return replace(self, speakers=speakers)

    # -- sections -----------------------------------------------------------

    def section_index_at(self, ms: int) -> int | None:
        """The index of the section running at *ms*, or None before the first."""
        found: int | None = None
        for index, section in enumerate(self.sections):
            if section.start_ms <= ms:
                found = index
            else:
                break
        return found

    def section_at(self, ms: int) -> Section | None:
        """The section at or before *ms*, or None when there is none yet."""
        index = self.section_index_at(ms)
        return None if index is None else self.sections[index]

    # -- turns --------------------------------------------------------------

    @property
    def turn_count(self) -> int:
        return len(self.turns)

    def turn_index_at(self, ms: int) -> int | None:
        """The turn being spoken at *ms*.

        In a gap between turns, the one that last started; before the first
        turn, the first. None only for an empty transcript.
        """
        if not self.turns:
            return None
        found = 0
        for index, turn in enumerate(self.turns):
            if turn.start_ms <= ms:
                found = index
            else:
                break
        return found

    def turn_at(self, ms: int) -> Turn | None:
        index = self.turn_index_at(ms)
        return None if index is None else self.turns[index]

    def turn_index(self, turn: Turn) -> int:
        """Where *turn* is (0-based). Raises :class:`ValueError` if absent."""
        return self.turns.index(turn)

    def turns_in_section(self, index: int) -> range:
        """The turn indexes that fall in section *index*."""
        start = self.sections[index].start_ms
        end = self.sections[index + 1].start_ms if index + 1 < len(self.sections) else None
        picked = [
            i
            for i, turn in enumerate(self.turns)
            if turn.start_ms >= start and (end is None or turn.start_ms < end)
        ]
        return range(picked[0], picked[-1] + 1) if picked else range(0)

    def _valid(self, index: int) -> bool:
        return 0 <= index < len(self.turns)

    def next_speaker_change(self, index: int) -> int | None:
        """The next turn after *index* by a different speaker."""
        if not self._valid(index):
            return None
        speaker = self.turns[index].speaker_id
        for later in range(index + 1, len(self.turns)):
            if self.turns[later].speaker_id != speaker:
                return later
        return None

    def previous_speaker_change(self, index: int) -> int | None:
        """The start of the previous speaker's stretch before *index*."""
        if not self._valid(index):
            return None
        speaker = self.turns[index].speaker_id
        earlier = index - 1
        while earlier >= 0 and self.turns[earlier].speaker_id == speaker:
            earlier -= 1
        if earlier < 0:
            return None
        other = self.turns[earlier].speaker_id
        while earlier > 0 and self.turns[earlier - 1].speaker_id == other:
            earlier -= 1
        return earlier

    def next_turn_by_same_speaker(self, index: int) -> int | None:
        """ "What else did the guest say?": the same speaker's next turn."""
        if not self._valid(index):
            return None
        speaker = self.turns[index].speaker_id
        for later in range(index + 1, len(self.turns)):
            if self.turns[later].speaker_id == speaker:
                return later
        return None

    def previous_turn_by_same_speaker(self, index: int) -> int | None:
        if not self._valid(index):
            return None
        speaker = self.turns[index].speaker_id
        for earlier in range(index - 1, -1, -1):
            if self.turns[earlier].speaker_id == speaker:
                return earlier
        return None

    def speakers_in_order(self) -> Iterator[Speaker]:
        """The known speakers, in the order they were numbered."""
        return iter(self.speakers.values())

    # -- JSON ---------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA_VERSION,
            "meta": _meta_to_dict(self.meta),
            "speakers": [
                {"id": s.id, "label": s.label, "name": s.name, "role": s.role}
                for s in self.speakers.values()
            ],
            "sections": [
                {"title": s.title, "start_ms": s.start_ms, "origin": s.origin}
                for s in self.sections
            ],
            "turns": [_turn_to_dict(t) for t in self.turns],
            "extras": {
                "summary": self.extras.summary,
                "actions": list(self.extras.actions),
                "highlights": list(self.extras.highlights),
                "keywords": list(self.extras.keywords),
            },
        }

    def to_json(self) -> str:
        """A compact, stable JSON form for the transcript cache."""
        return json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: object) -> TranscriptDocument:
        if not isinstance(data, dict):
            raise TranscriptFormatError("A transcript cache must be a JSON object.")
        if data.get("schema") != SCHEMA_VERSION:
            raise TranscriptFormatError(
                f"This transcript cache uses schema {data.get('schema')!r}, "
                f"not {SCHEMA_VERSION}; it will be made again."
            )
        try:
            return _document_from_dict(data)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise TranscriptFormatError(f"The transcript cache is damaged: {error}") from error

    @classmethod
    def from_json(cls, text: str) -> TranscriptDocument:
        try:
            data = json.loads(text)
        except ValueError as error:
            raise TranscriptFormatError(f"The transcript cache is not JSON: {error}") from error
        return cls.from_dict(data)


def _meta_to_dict(meta: TranscriptMeta) -> dict[str, Any]:
    return {
        "title": meta.title,
        "show": meta.show,
        "source_url": meta.source_url,
        "audio_url": meta.audio_url,
        "duration_ms": meta.duration_ms,
        "language": meta.language,
        "automatic": meta.automatic,
        "engine": meta.engine,
        "created": meta.created,
    }


def _turn_to_dict(turn: Turn) -> dict[str, Any]:
    return {
        "speaker_id": turn.speaker_id,
        "start_ms": turn.start_ms,
        "end_ms": turn.end_ms,
        "paragraphs": [
            {
                "start_ms": p.start_ms,
                "end_ms": p.end_ms,
                "text": p.text,
                **(
                    {
                        "asides": [
                            {
                                "speaker_id": a.speaker_id,
                                "start_ms": a.start_ms,
                                "end_ms": a.end_ms,
                                "text": a.text,
                            }
                            for a in p.asides
                        ]
                    }
                    if p.asides
                    else {}
                ),
            }
            for p in turn.paragraphs
        ],
    }


def _str(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError(f"expected text, got {type(value).__name__}")
    return value


def _int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"expected a whole number, got {type(value).__name__}")
    return value


def _strings(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError("expected a list")
    return tuple(_str(item) for item in value)


def _document_from_dict(data: dict[str, Any]) -> TranscriptDocument:
    raw_meta = data["meta"]
    duration = raw_meta.get("duration_ms")
    meta = TranscriptMeta(
        title=_str(raw_meta.get("title", "")),
        show=_str(raw_meta.get("show", "")),
        source_url=_str(raw_meta.get("source_url", "")),
        audio_url=_str(raw_meta.get("audio_url", "")),
        duration_ms=None if duration is None else _int(duration),
        language=_str(raw_meta.get("language", "")),
        automatic=bool(raw_meta.get("automatic", False)),
        engine=_str(raw_meta.get("engine", "")),
        created=_str(raw_meta.get("created", "")),
    )
    speakers = {}
    for raw in data["speakers"]:
        speaker = Speaker(
            id=_str(raw["id"]),
            label=_str(raw.get("label", "")),
            name=_str(raw.get("name", "")),
            role=_str(raw.get("role", "")),
        )
        speakers[speaker.id] = speaker
    sections = tuple(
        Section(
            title=_str(raw["title"]),
            start_ms=_int(raw["start_ms"]),
            origin=_str(raw.get("origin", "chapter")),
        )
        for raw in data["sections"]
    )
    turns = tuple(
        Turn(
            speaker_id=_str(raw["speaker_id"]),
            start_ms=_int(raw["start_ms"]),
            end_ms=_int(raw["end_ms"]),
            paragraphs=tuple(
                Paragraph(
                    start_ms=_int(p["start_ms"]),
                    end_ms=_int(p["end_ms"]),
                    text=_str(p["text"]),
                    asides=tuple(
                        Aside(
                            speaker_id=_str(a["speaker_id"]),
                            start_ms=_int(a["start_ms"]),
                            end_ms=_int(a["end_ms"]),
                            text=_str(a["text"]),
                        )
                        for a in p.get("asides", [])
                    ),
                )
                for p in raw["paragraphs"]
            ),
        )
        for raw in data["turns"]
    )
    raw_extras = data.get("extras", {})
    extras = TranscriptExtras(
        summary=_str(raw_extras.get("summary", "")),
        actions=_strings(raw_extras.get("actions", [])),
        highlights=_strings(raw_extras.get("highlights", [])),
        keywords=_strings(raw_extras.get("keywords", [])),
    )
    return TranscriptDocument(
        meta=meta, speakers=speakers, sections=sections, turns=turns, extras=extras
    )
