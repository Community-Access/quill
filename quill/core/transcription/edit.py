"""Immutable speaker corrections. Timings belong to the recorded paragraphs."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import replace
from typing import NamedTuple

from quill.core.error_codes import CodedError
from quill.core.transcription.document import TranscriptDocument, Turn


class SpeakerEditError(CodedError):
    """The reader cannot make the requested correction."""

    code = "QUILL-TRANSCRIPTION-SPEAKER-EDIT"


class SpeakerSummary(NamedTuple):
    name: str
    turns: int
    speaking_ms: int


def _check(doc: TranscriptDocument, speaker_id: str) -> None:
    if speaker_id not in doc.speakers:
        raise SpeakerEditError("Choose a speaker in this transcript.")


def rename_speaker(doc: TranscriptDocument, speaker_id: str, name: str) -> TranscriptDocument:
    _check(doc, speaker_id)
    name = name.strip()
    if name and any(
        s.id != speaker_id and s.display_name.casefold() == name.casefold()
        for s in doc.speakers.values()
    ):
        raise SpeakerEditError("That name belongs to another speaker. Merge the speakers instead.")
    return doc.rename_speaker(speaker_id, name)


def _join(turns: list[Turn], doc: TranscriptDocument) -> tuple[Turn, ...]:
    """Keep paragraphs intact, including pauses inside the new turn."""
    joined: list[Turn] = []
    boundaries = [s.start_ms for s in doc.sections]
    for turn in turns:
        if (
            joined
            and joined[-1].speaker_id == turn.speaker_id
            and bisect_right(boundaries, joined[-1].start_ms)
            == bisect_right(boundaries, turn.start_ms)
        ):
            first = joined.pop()
            turn = replace(
                first,
                paragraphs=first.paragraphs + turn.paragraphs,
                end_ms=max(first.end_ms, turn.end_ms),
            )
        joined.append(turn)
    return tuple(joined)


def merge_speakers(doc: TranscriptDocument, keep_id: str, drop_id: str) -> TranscriptDocument:
    _check(doc, keep_id)
    _check(doc, drop_id)
    if keep_id == drop_id:
        raise SpeakerEditError("Choose two different speakers to merge.")
    speakers = dict(doc.speakers)
    del speakers[drop_id]
    turns = []
    for t in doc.turns:
        paragraphs = tuple(
            replace(
                p,
                asides=tuple(
                    replace(a, speaker_id=keep_id) if a.speaker_id == drop_id else a
                    for a in p.asides
                ),
            )
            if p.asides
            else p
            for p in t.paragraphs
        )
        turns.append(
            replace(
                t,
                speaker_id=keep_id if t.speaker_id == drop_id else t.speaker_id,
                paragraphs=paragraphs,
            )
        )
    return replace(doc, speakers=speakers, turns=_join(turns, doc))


def reassign_turn(doc: TranscriptDocument, turn_index: int, speaker_id: str) -> TranscriptDocument:
    _check(doc, speaker_id)
    if not 0 <= turn_index < doc.turn_count:
        raise SpeakerEditError("Choose a turn in this transcript.")
    turns = list(doc.turns)
    if turns[turn_index].speaker_id == speaker_id:
        return replace(doc)
    turns[turn_index] = replace(turns[turn_index], speaker_id=speaker_id)
    return replace(doc, turns=_join(turns, doc))


def speaker_summary(doc: TranscriptDocument) -> list[SpeakerSummary]:
    """In speech order. Count timed paragraphs and asides, excluding pauses between them."""
    counts: dict[str, int] = {}
    durations: dict[str, int] = {}
    for turn in doc.turns:
        who = turn.speaker_id
        if who in doc.speakers:
            counts[who] = counts.get(who, 0) + 1
        for p in turn.paragraphs:
            durations[who] = durations.get(who, 0) + max(0, p.end_ms - p.start_ms)
            for a in p.asides:
                if a.speaker_id in doc.speakers:
                    counts.setdefault(a.speaker_id, 0)
                    durations[a.speaker_id] = durations.get(a.speaker_id, 0) + max(
                        0, a.end_ms - a.start_ms
                    )
    return [
        SpeakerSummary(doc.display_name(who), count, durations.get(who, 0))
        for who, count in counts.items()
    ]
